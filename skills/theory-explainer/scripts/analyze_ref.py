"""
Lightweight reference video analyzer for theory-explainer (pure FFmpeg + NumPy + Pillow,
zero OpenCV). Accepts a local MP4/MOV/WEBM or an optional YouTube/HTTP URL (via yt-dlp
when installed) and extracts pacing, stillness %, boundary cadence, motion energy,
background tone, top accent hex colors, and a contact sheet.

Usage:
  python analyze_ref.py ref.mp4 --out ana/
  python analyze_ref.py "https://youtube.com/watch?v=..." --out ana/
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from check_env import inject_discovered_paths


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, **kw)


def _download_url(url: str, outdir: Path) -> Path:
    yt = shutil.which("yt-dlp")
    if not yt:
        raise RuntimeError(
            "yt-dlp is not installed, so reference URLs cannot be downloaded.\n"
            "Install yt-dlp (`pip install yt-dlp` or `winget install yt-dlp.yt-dlp`) or pass a local .mp4 file."
        )
    out_tpl = str(outdir / "ref_download.%(ext)s")
    cmd = [
        yt,
        "-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720][ext=mp4]/b[height<=720]",
        "--merge-output-format", "mp4",
        "-o", out_tpl,
        url,
    ]
    proc = _run(cmd, text=True, errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"yt-dlp failed for {url}:\n{proc.stderr[-600:]}")
    matches = sorted(outdir.glob("ref_download.*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not matches:
        raise RuntimeError("yt-dlp exited cleanly but no downloaded file was found.")
    return matches[0]


def _get_font(sz: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for f in [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, sz)
            except Exception:
                continue
    return ImageFont.load_default()


def _extract_top_accents(rgb: np.ndarray, k: int = 5) -> list[str]:
    """Quantize saturated pixels from sampled frames to find top accent hex colors."""
    step = max(1, len(rgb) // 36)
    samp = rgb[::step].reshape(-1, 3).astype(np.float32) / 255.0
    mx = samp.max(axis=1)
    mn = samp.min(axis=1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    vivid = samp[(mx > 0.22) & (sat > 0.28)]
    if len(vivid) < 20:
        vivid = samp[mx > 0.18]
    if len(vivid) == 0:
        return []
    bins = np.clip((vivid * 7.99).astype(int), 0, 7)
    keys = bins[:, 0] * 64 + bins[:, 1] * 8 + bins[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    order = np.argsort(-counts)
    hexes: list[str] = []
    for idx in order[:k]:
        code = int(vals[idx])
        r = int(((code // 64) + 0.5) / 8.0 * 255)
        g = int((((code % 64) // 8) + 0.5) / 8.0 * 255)
        b = int(((code % 8) + 0.5) / 8.0 * 255)
        hx = f"#{r:02X}{g:02X}{b:02X}"
        if hx not in hexes:
            hexes.append(hx)
    return hexes


def analyze_reference(video_path: Path, outdir: Path, every: float = 2.0, cols: int = 5, thumb: int = 360) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    p_res = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video_path)], text=True)
    if p_res.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {p_res.stderr}")
    info = json.loads(p_res.stdout)
    dur = float(info["format"]["duration"])
    v_stream = next((s for s in info["streams"] if s["codec_type"] == "video"), {})

    fps_sample, w, h = 8, 240, 135
    raw = _run([
        "ffmpeg", "-v", "error", "-i", str(video_path),
        "-vf", f"fps={fps_sample},scale={w}:{h},format=rgb24",
        "-f", "rawvideo", "-",
    ]).stdout
    n = len(raw) // (w * h * 3)
    if n < 2:
        raise RuntimeError(f"Video too short or unreadable ({n} frames decoded)")
    rgb = np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3)
    gray = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)

    ad = np.abs(np.diff(gray, axis=0))
    diffs = np.zeros(n, dtype=np.float32)
    diffs[1:] = ad.mean(axis=(1, 2))
    pct_moved = np.zeros(n, dtype=np.float32)
    pct_moved[1:] = (ad > 4.0).mean(axis=(1, 2)) * 100.0

    stillness_pct = round(float(((diffs[1:] < 0.12) & (pct_moved[1:] < 0.25)).mean() * 100.0), 1)
    med = float(np.median(diffs[1:])) if n > 2 else 0.5
    cut_thresh = max(6.5, med * 4.0)
    cut_times: list[float] = []
    for i in range(2, n - 1):
        if diffs[i] > cut_thresh and diffs[i] >= diffs[i - 1] and diffs[i] >= diffs[i + 1]:
            t = round(i / fps_sample, 2)
            if not cut_times or t - cut_times[-1] >= 0.45:
                cut_times.append(t)

    bounds = [0.0] + cut_times + [dur]
    shot_lengths = [round(bounds[i + 1] - bounds[i], 2) for i in range(len(bounds) - 1) if bounds[i + 1] - bounds[i] > 0.1]
    cadence_ratio = round(max(shot_lengths) / max(0.1, min(shot_lengths)), 2) if len(shot_lengths) >= 2 else 1.0

    corners = np.concatenate([
        rgb[:, :4, :4, :].reshape(n, -1, 3),
        rgb[:, :4, -4:, :].reshape(n, -1, 3),
        rgb[:, -4:, :4, :].reshape(n, -1, 3),
        rgb[:, -4:, -4:, :].reshape(n, -1, 3),
    ], axis=1)
    bg_rgb = np.median(corners.reshape(-1, 3), axis=0).round().astype(int).tolist()
    accents = _extract_top_accents(rgb, k=5)

    for fn in os.listdir(outdir):
        if fn.startswith("ref_f_") and fn.endswith(".jpg"):
            os.remove(outdir / fn)
    _run([
        "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
        "-vf", f"fps=1/{every:.4f},scale=1280:-2", "-q:v", "3", str(outdir / "ref_f_%04d.jpg"),
    ])
    frame_files = sorted(outdir.glob("ref_f_*.jpg"))[:25]
    th = int(thumb * 9 / 16)
    rows = max(1, (len(frame_files) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * (thumb + 8) + 8, rows * (th + 28) + 8), (24, 26, 32))
    draw = ImageDraw.Draw(sheet)
    fnt = _get_font(16)
    for i, fp in enumerate(frame_files):
        x, y = 8 + (i % cols) * (thumb + 8), 8 + (i // cols) * (th + 28)
        im = Image.open(fp).convert("RGB").resize((thumb, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        t_val = (i + 0.5) * every
        draw.text((x + 4, y + th + 4), f"{t_val:.1f}s", fill=(230, 235, 240), font=fnt)
    sheet_path = outdir / "ref_sheet_00.png"
    sheet.save(sheet_path)

    report = {
        "source": str(video_path),
        "duration_s": round(dur, 2),
        "video": f"{v_stream.get('width')}x{v_stream.get('height')} @ {v_stream.get('r_frame_rate')}",
        "stillness_pct": stillness_pct,
        "motion_p50": round(float(np.percentile(diffs[1:], 50)), 3),
        "motion_p90": round(float(np.percentile(diffs[1:], 90)), 3),
        "motion_p99": round(float(np.percentile(diffs[1:], 99)), 3),
        "cuts_count": len(cut_times),
        "cut_times_s": cut_times,
        "shot_lengths_s": shot_lengths,
        "cadence_ratio": cadence_ratio,
        "corner_bg_rgb": bg_rgb,
        "top_accents": accents,
        "sheet": str(sheet_path),
    }
    (outdir / "ref_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    summary = "\n".join([
        f"REF SOURCE:    {report['source']}",
        f"DURATION/SPEC: {report['duration_s']}s | {report['video']}",
        f"STILLNESS:     {report['stillness_pct']}% of frames dead/calm still",
        f"MOTION ENERGY: p50={report['motion_p50']}  p90={report['motion_p90']}  p99={report['motion_p99']}",
        f"BOUNDARIES:    {report['cuts_count']} transitions -> shot lengths {report['shot_lengths_s']} (cadence ratio {report['cadence_ratio']}x)",
        f"PALETTE:       corner_bg={report['corner_bg_rgb']} | accents={', '.join(accents) or 'none'}",
        f"SHEET:         {sheet_path}",
    ])
    (outdir / "ref_report.txt").write_text(summary, encoding="utf-8")
    print(summary)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Analyze a reference video (local file or yt-dlp URL) for pacing, stillness, and palette.")
    ap.add_argument("target", help="Local video path OR HTTP/YouTube URL")
    ap.add_argument("--out", type=Path, default=Path("ana"), help="Output folder (default: ana/)")
    ap.add_argument("--every", type=float, default=2.0, help="Seconds between reference contact-sheet tiles (default: 2.0)")
    args = ap.parse_args()

    inject_discovered_paths()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.target.startswith(("http://", "https://")):
        video_path = _download_url(args.target, args.out)
    else:
        video_path = Path(args.target).resolve()
        if not video_path.exists():
            raise FileNotFoundError(f"Reference video not found: {video_path}")

    analyze_reference(video_path, args.out, every=args.every)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
