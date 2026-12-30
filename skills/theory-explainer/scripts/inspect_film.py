"""
Forensic & visual QA inspector for theory-explainer videos.

Checks stream metadata, 8Hz motion energy (flagging DEAD holds >=8.0s and healthy
2.0-8.0s calm reading holds), black runs, corner background RGB, edge clipping, EBU R128
audio loudness/silences, and generates token-efficient contact sheets.

Usage:
  python inspect_film.py <video.mp4> [--out DIR] [--every 4.0] [--cols 5] [--thumb 384]
                         [--freeze 1.5] [--at 12.5,30]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from check_env import inject_discovered_paths


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, **kw)


def probe(path: str) -> dict:
    r = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {r.stderr}")
    return json.loads(r.stdout)


def analyze_video(path: str, fps: int = 8, w: int = 240, h: int = 135) -> dict:
    """Decode low-res RGB frames to compute motion, black runs, bg RGB, and edge clipping."""
    cmd = [
        "ffmpeg", "-v", "error", "-i", path,
        "-vf", f"fps={fps},scale={w}:{h},format=rgb24",
        "-f", "rawvideo", "-",
    ]
    raw = _run(cmd).stdout
    n = len(raw) // (w * h * 3)
    if n == 0:
        raise RuntimeError(f"Decoded 0 frames from {path}")
    rgb = np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3)
    gray = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)

    diffs = np.zeros(n, dtype=np.float32)
    pct_moved = np.zeros(n, dtype=np.float32)
    if n > 1:
        ad = np.abs(np.diff(gray, axis=0))
        diffs[1:] = ad.mean(axis=(1, 2))
        pct_moved[1:] = (ad > 4.0).mean(axis=(1, 2)) * 100.0

    luma_mean = gray.mean(axis=(1, 2))
    luma_p99 = np.percentile(gray.reshape(n, -1), 99, axis=1)
    luma_max = gray.reshape(n, -1).max(axis=1)

    corners = np.concatenate(
        [
            rgb[:, :4, :4, :].reshape(n, -1, 3),
            rgb[:, :4, -4:, :].reshape(n, -1, 3),
            rgb[:, -4:, :4, :].reshape(n, -1, 3),
            rgb[:, -4:, -4:, :].reshape(n, -1, 3),
        ],
        axis=1,
    )
    bg_rgb = np.median(corners.reshape(-1, 3), axis=0).round().astype(int).tolist()

    border = np.concatenate(
        [
            gray[:, :2, :].reshape(n, -1),
            gray[:, -2:, :].reshape(n, -1),
            gray[:, :, :2].reshape(n, -1),
            gray[:, :, -2:].reshape(n, -1),
        ],
        axis=1,
    )
    edge_clip_frac = (border > 55.0).mean(axis=1) * 100.0

    return {
        "n": n, "fps": fps, "rgb": rgb, "gray": gray, "diffs": diffs, "pct_moved": pct_moved,
        "luma_mean": luma_mean, "luma_p99": luma_p99, "luma_max": luma_max,
        "bg_rgb": bg_rgb, "edge_clip_frac": edge_clip_frac,
    }


def analyze_continuity_and_cadence(va: dict) -> dict:
    """
    Detect visual transition boundaries, compute per-boundary foreground carry scores
    (0.00 = full slide swap, >= 0.50 = visual element carried across boundary), and
    measure beat cadence ratio across intervals.
    """
    fps = va["fps"]
    gray = va["gray"]
    diffs = va["diffs"]
    luma = va["luma_mean"]
    n = va["n"]
    dur = round(n / fps, 2)
    if n < fps * 2:
        return {
            "boundaries": [], "mean_carry_score": 1.0, "slide_swaps": [],
            "beat_intervals_s": [dur], "cadence_ratio": 1.0, "uniform_cadence": False,
        }

    med_diff = float(np.median(diffs[1:])) if n > 2 else 0.5
    spike_thresh = max(4.2, med_diff * 3.8)
    raw_idx = [
        i for i in range(int(0.8 * fps), n - int(0.8 * fps))
        if (diffs[i] >= spike_thresh and diffs[i] >= diffs[i - 1] and diffs[i] >= diffs[i + 1])
        or (luma[i] < 1.8 and luma[max(0, i - int(0.4 * fps))] > 5.0 and luma[min(n - 1, i + int(0.4 * fps))] > 5.0)
    ]

    merged_idx: list[int] = []
    for idx in raw_idx:
        if not merged_idx or (idx - merged_idx[-1]) / fps >= 1.2:
            merged_idx.append(idx)

    win = max(2, int(0.45 * fps))
    boundaries: list[dict] = []
    for b_idx in merged_idx:
        pre_i = max(0, b_idx - win)
        post_i = min(n - 1, b_idx + win)
        fg_pre = gray[pre_i] > 18.0
        fg_post = gray[post_i] > 18.0
        c_pre = int(fg_pre.sum())
        c_post = int(fg_post.sum())
        if c_pre < 25 or c_post < 25:
            carry = 0.0
        else:
            overlap = int((fg_pre & fg_post).sum())
            carry = min(1.0, overlap / max(1, min(c_pre, c_post)))
        t_b = round(b_idx / fps, 2)
        boundaries.append({"t_s": t_b, "carry_score": round(float(carry), 2)})

    slide_swaps = [b for b in boundaries if b["carry_score"] < 0.50]
    mean_carry = round(sum(b["carry_score"] for b in boundaries) / len(boundaries), 2) if boundaries else 1.0

    marks = [0.0] + [b["t_s"] for b in boundaries] + [dur]
    intervals = [round(marks[i + 1] - marks[i], 2) for i in range(len(marks) - 1) if marks[i + 1] - marks[i] >= 0.4]
    cadence_ratio = round(max(intervals) / max(0.1, min(intervals)), 2) if len(intervals) >= 2 else 1.0
    uniform_cadence = len(intervals) >= 4 and cadence_ratio < 2.5

    return {
        "boundaries": boundaries,
        "mean_carry_score": mean_carry,
        "slide_swaps": slide_swaps,
        "beat_intervals_s": intervals,
        "cadence_ratio": cadence_ratio,
        "uniform_cadence": uniform_cadence,
    }


def runs_true(mask, fps: int, min_len: float) -> list[tuple[float, float, float]]:
    out, start = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            dur = (i - start) / fps
            if dur >= min_len:
                out.append((round(start / fps, 2), round(i / fps, 2), round(dur, 2)))
            start = None
    return out


def audio_checks(path: str) -> dict:
    r = _run(
        ["ffmpeg", "-v", "info", "-i", path, "-af", "silencedetect=n=-45dB:d=1.5,ebur128=framelog=quiet", "-f", "null", "-"],
        text=True, errors="replace",
    )
    err = r.stderr
    sil = []
    starts = re.findall(r"silence_start: ([\d.]+)", err)
    ends = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", err)
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else ("end", "?")
        sil.append((round(float(s), 2), e[0], e[1]))
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", err)
    b1 = _run(
        ["ffmpeg", "-v", "info", "-i", path, "-t", "16.5", "-af", "volumedetect", "-f", "null", "-"],
        text=True, errors="replace",
    )
    b1_mean = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", b1.stderr)
    b1_max = re.search(r"max_volume:\s*(-?[\d.]+)\s*dB", b1.stderr)
    return {
        "silences": sil,
        "integrated_lufs": float(lufs[-1]) if lufs else None,
        "lra": float(lra[-1]) if lra else None,
        "true_peak": float(peak[-1]) if peak else None,
        "beat1_mean_db": float(b1_mean.group(1)) if b1_mean else None,
        "beat1_max_db": float(b1_max.group(1)) if b1_max else None,
    }


def grab(path: str, t: float, out: str, w: int = 1280) -> str:
    _run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale={w}:-2", "-q:v", "2", out])
    return out


def grab_regular(path: str, every: float, outdir: str, w: int = 1280) -> tuple[list[str], list[float]]:
    pat = os.path.join(outdir, "reg_%04d.jpg")
    _run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps=1/{every:.4f},scale={w}:-2", "-q:v", "3", pat])
    files = sorted(
        os.path.join(outdir, fn) for fn in os.listdir(outdir)
        if fn.startswith("reg_") and fn.endswith(".jpg")
    )
    times = [round((k + 0.5) * every, 2) for k in range(len(files))]
    return files, times


def get_font(sz: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for f in candidates:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, sz)
            except Exception:
                continue
    return ImageFont.load_default()


def contact_sheets(
    files: list[str],
    times: list[float],
    outdir: str,
    cols: int = 5,
    thumb: int = 384,
    per_sheet: int = 25,
    freezes: Sequence = (),
    calm: Sequence = (),
    clip: Sequence = (),
    swaps: Sequence = (),
) -> list[str]:
    fnt = get_font(18)
    th = int(thumb * 9 / 16)
    sheets = []
    for s in range(0, len(files), per_sheet):
        chunk = list(zip(files[s: s + per_sheet], times[s: s + per_sheet]))
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (thumb + 8) + 8, rows * (th + 30) + 8), (32, 34, 40))
        d = ImageDraw.Draw(sheet)
        for i, (f, t) in enumerate(chunk):
            x, y = 8 + (i % cols) * (thumb + 8), 8 + (i // cols) * (th + 30)
            try:
                im = Image.open(f).convert("RGB").resize((thumb, th), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y))
            except Exception:
                d.rectangle([x, y, x + thumb, y + th], fill=(120, 0, 0))
            is_freeze = any(a <= t <= b for a, b, _ in freezes)
            is_calm = any(a <= t <= b for a, b, _ in calm)
            is_clip = any(a <= t <= b for a, b, _ in clip)
            is_swap = any(abs(t - sw["t_s"]) <= 1.2 for sw in swaps)
            tag = ""
            col = (230, 235, 240)
            if is_freeze:
                tag += " FREEZE"
                col = (255, 75, 75)
            elif is_calm:
                tag += " CALM"
                col = (140, 210, 255)
            if is_swap:
                tag += " SWAP"
                if not is_freeze:
                    col = (255, 195, 65)
            if is_clip:
                tag += " EDGE"
                if not is_freeze:
                    col = (255, 130, 220)
            d.text((x + 3, y + th + 4), f"{int(t // 60)}:{t % 60:05.2f} ({t:.1f}s){tag}", fill=col, font=fnt)
        p = os.path.join(outdir, f"sheet_{s // per_sheet:02d}.png")
        sheet.save(p)
        sheets.append(p)
    return sheets


def main() -> int:
    ap = argparse.ArgumentParser(description="Forensic 8Hz motion/continuity/clipping/loudness QA + contact sheets.")
    ap.add_argument("video", help="Path to MP4 video to inspect")
    ap.add_argument("--out", help="Output QA folder (default: qa/<video_stem>)")
    ap.add_argument("--every", type=float, default=4.0, help="Seconds between regular keyframes (default: 4.0)")
    ap.add_argument("--cols", type=int, default=5, help="Contact-sheet columns (default: 5)")
    ap.add_argument("--thumb", type=int, default=384, help="Thumbnail width in pixels (default: 384)")
    ap.add_argument("--calm-hold", type=float, default=2.0, help="Min seconds to log calm steady reading holds (default: 2.0)")
    ap.add_argument("--max-hold", type=float, default=8.0, help="Seconds before flagging accidental FREEZE (default: 8.0; steady 2.0-8.0s reading holds are healthy)")
    ap.add_argument("--dead-thresh", type=float, default=0.08)
    ap.add_argument("--slow-thresh", type=float, default=0.35)
    ap.add_argument("--at", default="", help="Extra comma-separated timestamps (seconds) to grab")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--no-frames", action="store_true")
    a = ap.parse_args()

    inject_discovered_paths()
    v = os.path.abspath(a.video)
    stem = os.path.splitext(os.path.basename(v))[0]
    out = a.out or os.path.join("qa", stem)
    os.makedirs(out, exist_ok=True)

    info = probe(v)
    dur = float(info["format"]["duration"])
    streams = []
    has_audio = False
    for s in info["streams"]:
        if s["codec_type"] == "video":
            streams.append(
                f"video {s['codec_name']} {s['width']}x{s['height']} @ {s.get('r_frame_rate')} "
                f"pix={s.get('pix_fmt')} frames={s.get('nb_frames')}"
            )
        elif s["codec_type"] == "audio":
            has_audio = True
            streams.append(
                f"audio {s['codec_name']} {s.get('sample_rate')} Hz ch={s.get('channels')} {s.get('channel_layout')}"
            )

    va = analyze_video(v)
    diffs, fps = va["diffs"], va["fps"]
    dead_mask = (diffs < a.dead_thresh) & (va["pct_moved"] < 0.15)
    dead_mask[0] = False
    slow_mask = (diffs < a.slow_thresh) & (va["pct_moved"] < 0.8)
    slow_mask[0] = False

    freezes = runs_true(dead_mask, fps, a.max_hold)
    all_dead_runs = runs_true(dead_mask, fps, a.calm_hold)
    calm_holds = [r for r in all_dead_runs if r[2] < a.max_hold]
    slow = runs_true(slow_mask, fps, a.calm_hold)
    black = runs_true(va["luma_max"] < 12.0, fps, 0.35)
    edge_clip = runs_true(va["edge_clip_frac"] > 1.5, fps, 0.5)
    oracle = analyze_continuity_and_cadence(va)

    n_sec = int(np.ceil(va["n"] / fps))
    per_sec = [round(float(diffs[int(i * fps): int((i + 1) * fps)].mean()), 2) for i in range(n_sec)]
    aud = None if (a.no_audio or not has_audio) else audio_checks(v)

    rep = {
        "file": v,
        "duration": round(dur, 2),
        "size_mb": round(int(info["format"]["size"]) / 1e6, 2),
        "streams": streams,
        "corner_bg_rgb": va["bg_rgb"],
        "mean_luma": round(float(va["luma_mean"].mean()), 2),
        "p99_luma_median": round(float(np.median(va["luma_p99"])), 1),
        "mean_motion": round(float(diffs.mean()), 3),
        "accidental_freezes": freezes,
        "freeze_total_s": round(sum(x[2] for x in freezes), 2),
        "calm_reading_holds": calm_holds,
        "calm_total_s": round(sum(x[2] for x in calm_holds), 2),
        "slow_holds": slow,
        "slow_total_s": round(sum(x[2] for x in slow), 2),
        "black_runs": black,
        "edge_clip_runs": edge_clip,
        "continuity_oracle": oracle,
        "motion_per_sec": per_sec,
        "audio": aud,
    }

    sheets: list[str] = []
    if not a.no_frames:
        for fn in os.listdir(out):
            if fn.startswith("reg_") and fn.endswith(".jpg"):
                os.remove(os.path.join(out, fn))
        reg_files, reg_times = grab_regular(v, a.every, out)
        pairs = list(zip(reg_times, reg_files))
        extras = [round((a0 + b0) / 2, 2) for a0, b0, _ in freezes + edge_clip]
        extras += [sw["t_s"] for sw in oracle["slide_swaps"]]
        extras += [float(x) for x in a.at.split(",") if x.strip()]
        for t in sorted(set(round(min(max(0.1, x), dur - 0.05), 2) for x in extras)):
            if all(abs(t - rt) > 0.6 for rt, _ in pairs):
                f = grab(v, t, os.path.join(out, f"kf_{t:07.2f}s.jpg"))
                pairs.append((t, f))
        pairs.sort(key=lambda x: x[0])
        sheets = contact_sheets(
            [p[1] for p in pairs], [p[0] for p in pairs], out, a.cols, a.thumb,
            freezes=freezes, calm=calm_holds, clip=edge_clip, swaps=oracle["slide_swaps"],
        )
        rep["sheets"] = sheets

    Path(out, "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")

    lines = [
        f"FILE {v}",
        f"duration {dur:.2f}s  size {rep['size_mb']} MB  corner_bg_rgb={rep['corner_bg_rgb']}  luma_mean={rep['mean_luma']}  luma_p99={rep['p99_luma_median']}",
        *streams,
        f"mean_motion={rep['mean_motion']}  FREEZE_total={rep['freeze_total_s']}s  CALM_reading={rep['calm_total_s']}s",
        f"ACCIDENTAL FREEZES (>={a.max_hold:.1f}s, diff<{a.dead_thresh}):",
    ]
    lines += [f"  {s:7.2f}-{e:7.2f}  ({d:.2f}s)" for s, e, d in freezes] or ["  none"]
    lines += [f"CALM READING HOLDS ({a.calm_hold:.1f}-{a.max_hold:.1f}s, healthy steady dwelling during explanations):"]
    lines += [f"  {s:7.2f}-{e:7.2f}  ({d:.2f}s)" for s, e, d in calm_holds] or ["  none"]
    lines += [
        f"CONTINUITY & CADENCE ORACLE: mean_carry={oracle['mean_carry_score']}  "
        f"cadence_ratio={oracle['cadence_ratio']}x  uniform_cadence={oracle['uniform_cadence']}"
    ]
    if oracle["slide_swaps"]:
        lines += [f"  SLIDE_SWAP (<0.50 carry) @ {sw['t_s']:.2f}s (carry={sw['carry_score']})" for sw in oracle["slide_swaps"]]
    else:
        lines += ["  slide_swaps: none (continuous anchor carries verified)"]
    lines += ["BLACK RUNS (>=0.35s):"] + ([f"  {s:7.2f}-{e:7.2f}  ({d:.2f}s)" for s, e, d in black] or ["  none"])
    lines += ["EDGE CLIPPING RUNS (bright >1.5% border):"] + ([f"  {s:7.2f}-{e:7.2f}  ({d:.2f}s)" for s, e, d in edge_clip] or ["  none"])
    if aud:
        b1_str = f"BEAT1 AUDIO (0-16.5s): mean={aud.get('beat1_mean_db')} dB  max={aud.get('beat1_max_db')} dB"
        if aud.get("beat1_mean_db") is not None and aud["beat1_mean_db"] < -65.0:
            b1_str += "  [SILENT BEAT 1 WARNING!]"
        lines += [
            f"AUDIO I={aud['integrated_lufs']} LUFS  LRA={aud['lra']} LU  peak={aud['true_peak']} dBFS",
            b1_str,
            "SILENCES (>=1.5s @-45dB): " + (", ".join(f"{s}->{e}({d}s)" for s, e, d in aud["silences"]) or "none"),
        ]
    elif not has_audio:
        lines += ["AUDIO: MISSING!"]
    lines += ["SHEETS:"] + [f"  {s}" for s in sheets]
    txt = "\n".join(lines)
    Path(out, "report.txt").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
