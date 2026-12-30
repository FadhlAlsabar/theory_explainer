"""
Cinema Assembly, Look-Dev Post-Processing & Audio Mastering for theory-explainer.

Combines one or more MP4 segments with:
  1. Frame-locked 60fps normalization + subtle black breath pads (zero speech overlap across xfade).
  2. Smooth xfade=fade + acrossfade transitions (for multi-clip cuts).
  3. Subtle highlight-only planar-RGB optical bloom (preserving sharp MathTex) + cinema vignette.
  4. Warm studio vocal EQ + sidechain-ducked 48kHz Openverse documentary score (or offline rhythmic fallback) + true-peak-safe alimiter.

Usage:
  python master_film.py --inputs s01.mp4 s02.mp4 --output output/final_1080p60.mp4
  python master_film.py --manifest cut.json --output output/final_1080p60.mp4 --bloom 0.05 --mood classic --music-source openverse --music-db -25.5
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

from check_env import inject_discovered_paths
from lib.audio import build_master_audio_filter, resolve_music_bed
from lib.openverse import write_audio_credits
from lib.stage import load_style_config


def _probe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def _probe_video_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    if out and out != "N/A":
        return float(out)
    return _probe_dur(path)


def _has_audio(path: Path) -> bool:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return bool(out)


def _load_segments(manifest: Path | None, inputs: list[Path]) -> list[dict]:
    if manifest is not None:
        raw = json.loads(manifest.read_text(encoding="utf-8"))
        entries = raw.get("segments", raw.get("scenes", raw)) if isinstance(raw, dict) else raw
        base = manifest.parent
        segs = []
        for idx, item in enumerate(entries):
            src_val = item.get("src") or item.get("path") or item.get("file")
            src = Path(src_val)
            if not src.is_absolute():
                src = (base / src).resolve()
            segs.append({
                "id": item.get("id", f"seg_{idx:02d}"),
                "src": src,
                "owner": item.get("owner", "main"),
                "label": item.get("label", src.stem),
                **({"ss": float(item["ss"])} if "ss" in item else {}),
                **({"to": float(item["to"])} if "to" in item else {}),
            })
        return segs

    return [{"id": f"seg_{i:02d}", "src": p.resolve(), "owner": "main", "label": p.stem} for i, p in enumerate(inputs)]


def _prepare_segments(segs: list[dict], work_dir: Path, fps: int, pad_dur: float, target_w: int = 1920, target_h: int = 1080) -> list[dict]:
    work_dir.mkdir(parents=True, exist_ok=True)
    prepared = []
    n = len(segs)
    for idx, seg in enumerate(segs):
        src = Path(seg["src"])
        if not src.exists():
            raise FileNotFoundError(f"Missing segment source: {src}")
        out = work_dir / f"prep_{idx:03d}.mkv"

        if "ss" in seg and "to" in seg:
            raw_dur = float(seg["to"]) - float(seg["ss"])
        else:
            raw_dur = _probe_video_dur(src)

        pad_head = pad_dur if (n > 1 and idx > 0) else 0.0
        pad_tail = pad_dur if (n > 1 and idx < n - 1) else 0.0
        exact_frames = int(round((raw_dur + pad_head + pad_tail) * float(fps)))
        exact_dur = exact_frames / float(fps)

        vf_parts = [f"scale={target_w}:{target_h}:flags=lanczos", f"fps={fps}", "format=yuv420p"]
        if pad_head > 0:
            vf_parts.append(f"tpad=start_duration={pad_head:.4f}:start_mode=add:color=black")
        if pad_tail > 0:
            vf_parts.append(f"tpad=stop_duration={pad_tail + 0.10:.4f}:stop_mode=add:color=black")
        vf_parts.append(f"trim=duration={exact_dur:.6f},setpts=PTS-STARTPTS")
        vf = ",".join(vf_parts)

        has_a = _has_audio(src)
        if has_a:
            af_parts = ["aformat=sample_rates=48000:channel_layouts=stereo"]
            if pad_head > 0:
                ms = int(round(pad_head * 1000))
                af_parts.append(f"adelay={ms}|{ms}")
            af_parts.append("apad")
            af_parts.append(f"atrim=0:{exact_dur:.6f},asetpts=PTS-STARTPTS")
            af = ",".join(af_parts)

        cmd = ["ffmpeg", "-y", "-v", "error"]
        if "ss" in seg:
            cmd += ["-ss", f"{seg['ss']:.3f}"]
        if "to" in seg:
            cmd += ["-to", f"{seg['to']:.3f}"]
        cmd += ["-i", str(src)]
        if not has_a:
            cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                    "-filter_complex", f"[0:v]{vf}[vo];[1:a]atrim=0:{exact_dur:.6f},asetpts=PTS-STARTPTS[ao]",
                    "-map", "[vo]", "-map", "[ao]"]
        else:
            cmd += ["-vf", vf, "-af", af]
        cmd += [
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-r", str(fps),
            "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
            str(out),
        ]
        print(f"  [prep {idx + 1:02d}/{n}] {seg['id']} -> {exact_dur:.2f}s ({target_w}x{target_h})", flush=True)
        subprocess.run(cmd, check=True)
        prepared.append({**seg, "prep_path": out, "prep_dur": exact_dur})
    return prepared


def master_segments(
    segs: list[dict],
    output: Path,
    work_dir: Path,
    fps: int = 60,
    xfade_dur: float = 0.30,
    pad_dur: float = 0.16,
    bloom_opacity: float = 0.05,
    music_db: float | None = -25.5,
    crf: int = 17,
    manifest_out: Path | None = None,
    is_4k: bool = False,
    shutter: bool = False,
    custom_music: Path | None = None,
    mood: str = "classic",
    music_source: str = "openverse",
    music_query: str | None = None,
    credits_out: Path | None = None,
) -> Path:
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    target_w, target_h = (3840, 2160) if is_4k else (1920, 1080)
    half_w, half_h = target_w // 2, target_h // 2
    prepped = _prepare_segments(segs, work_dir, fps, pad_dur, target_w=target_w, target_h=target_h)
    n = len(prepped)

    offsets: list[float] = []
    cue_sheet: list[dict] = []
    timeline_pos = 0.0
    for i, p in enumerate(prepped):
        start_t = timeline_pos
        if i < n - 1:
            off = timeline_pos + p["prep_dur"] - xfade_dur
            offsets.append(off)
            timeline_pos = off
        else:
            timeline_pos += p["prep_dur"]
        cue_sheet.append({
            "index": i, "id": p["id"], "owner": p["owner"], "label": p["label"],
            "source": str(p["src"]), "start_s": round(start_t, 2), "clip_dur_s": round(p["prep_dur"], 2),
        })
    est_total = timeline_pos

    fc_lines: list[str] = []
    if n == 1:
        fc_lines.append("[0:v]null[v_joined]")
        fc_lines.append("[0:a]anull[a_joined]")
    else:
        v_prev = "[0:v]"
        for i in range(1, n):
            v_out = "[v_joined]" if i == n - 1 else f"[vx{i}]"
            fc_lines.append(f"{v_prev}[{i}:v]xfade=transition=fade:duration={xfade_dur:.3f}:offset={offsets[i - 1]:.3f}{v_out}")
            v_prev = v_out
        a_prev = "[0:a]"
        for i in range(1, n):
            a_out = "[a_joined]" if i == n - 1 else f"[ax{i}]"
            fc_lines.append(f"{a_prev}[{i}:a]acrossfade=d={xfade_dur:.3f}:c1=tri:c2=tri{a_out}")
            a_prev = a_out

    v_src_lbl = "[v_joined]"
    if shutter:
        fc_lines.append("[v_joined]tmix=frames=2:weights='3 1'[v_shut]")
        v_src_lbl = "[v_shut]"

    if bloom_opacity and bloom_opacity > 0.0:
        fc_lines.append(f"{v_src_lbl}format=gbrp,split=2[v_sharp][v_hi]")
        fc_lines.append(
            f"[v_hi]scale={half_w}:{half_h}:flags=bilinear,"
            "lutrgb=r='if(gt(val,115),min(255,(val-115)*1.45),0)':"
            "g='if(gt(val,115),min(255,(val-115)*1.45),0)':"
            "b='if(gt(val,115),min(255,(val-115)*1.45),0)',"
            f"gblur=sigma=6:steps=2,scale={target_w}:{target_h}:flags=bilinear[v_bloom]"
        )
        fc_lines.append(
            f"[v_sharp][v_bloom]blend=all_mode=screen:all_opacity={bloom_opacity:.3f},"
            "vignette=angle=PI/7.5:mode=forward,format=yuv420p[v_final]"
        )
    else:
        fc_lines.append(f"{v_src_lbl}vignette=angle=PI/7.5:mode=forward,format=yuv420p[v_final]")

    extra_inputs: list[Path] = []
    cmd_extra_flags: list[str] = []
    music_credits: list[dict] = []
    eff_music_source = (music_source or "openverse").strip().lower()
    if music_db is not None and eff_music_source != "none":
        print(f"Resolving music bed (source={eff_music_source}, mood={mood}, dur={est_total:.1f}s)...", flush=True)
        music_path, music_credits = resolve_music_bed(
            est_total,
            work_dir,
            mood=mood,
            music_source=eff_music_source,
            custom_music=custom_music,
            music_query=music_query,
        )
        extra_inputs.append(music_path)
        cmd_extra_flags = ["-stream_loop", "-1"]
        score_idx = n
        fc_lines.extend(build_master_audio_filter("[a_joined]", f"[{score_idx}:a]", est_total, music_db=music_db))
    else:
        fc_lines.extend(build_master_audio_filter("[a_joined]", None, est_total, music_db=None))

    fc_text = ";".join(fc_lines)
    fc_script = work_dir / "master_filter.txt"
    fc_script.write_text(";\n".join(fc_lines), encoding="utf-8")

    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in prepped:
        cmd += ["-i", str(p["prep_path"])]
    for ex in extra_inputs:
        cmd += [*cmd_extra_flags, "-i", str(ex)]
    cmd += [
        "-filter_complex", fc_text,
        "-map", "[v_final]", "-map", "[a_final]",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-r", str(fps), "-g", str(fps), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(output),
    ]
    print(f"Encoding mastered {output.name}...", flush=True)
    subprocess.run(cmd, check=True)

    final_dur = _probe_dur(output)
    c_dir = Path(credits_out).resolve() if credits_out is not None else output.parent
    if music_credits:
        jp, tp = write_audio_credits(music_credits, c_dir, slug=output.stem)
        print(f"Openverse credits written: {tp} ({jp})", flush=True)
    elif custom_music is not None:
        cm_dir = Path(custom_music).resolve().parent
        for cname in ("CREDITS.txt", "audio_credits.json"):
            src_c = cm_dir / cname
            if src_c.exists():
                dst_c = c_dir / cname
                if src_c.resolve() != dst_c.resolve():
                    import shutil as _shutil
                    c_dir.mkdir(parents=True, exist_ok=True)
                    _shutil.copy2(src_c, dst_c)
                    print(f"Copied music credits: {dst_c}", flush=True)
    if manifest_out is not None:
        meta = {
            "final_video": str(output), "duration_s": round(final_dur, 3),
            "size_mb": round(output.stat().st_size / 1e6, 2),
            "xfade_s": xfade_dur, "resolution": f"{target_w}x{target_h}",
            "shutter": shutter, "mood": mood, "music_source": eff_music_source,
            "music_credits": music_credits, "cue_sheet": cue_sheet,
        }
        manifest_out.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Master complete: {output} ({final_dur:.2f}s, {output.stat().st_size / 1e6:.2f} MB)", flush=True)
    return output


def main() -> int:
    style = load_style_config()
    ap = argparse.ArgumentParser(description="Cinema-grade xfade, optical bloom, optional shutter/4K, Openverse documentary score & Real SFX mastering.")
    ap.add_argument("--manifest", type=Path, default=None, help="JSON cut manifest (list or {segments: [...]})")
    ap.add_argument("--inputs", nargs="*", type=Path, default=[], help="Ordered input MP4 segments")
    ap.add_argument("--output", type=Path, required=True, help="Final mastered MP4 path")
    ap.add_argument("--work-dir", type=Path, default=None, help="Optional scratch directory for intermediates")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--xfade", type=float, default=0.30)
    ap.add_argument("--pad", type=float, default=0.16)
    ap.add_argument("--bloom", type=float, default=float(style.get("bloom_opacity", 0.05)))
    ap.add_argument("--no-bloom", action="store_true")
    ap.add_argument("--music-db", type=float, default=float(style.get("music_db", -25.5)))
    ap.add_argument("--music", type=Path, default=None, help="Custom royalty-free background track (.mp3/.wav, looped cleanly)")
    ap.add_argument("--mood", default=str(style.get("mood", "classic")), choices=["classic", "ember", "cyber", "thermal"])
    ap.add_argument("--music-source", default=str(style.get("music_source", "openverse")), choices=["openverse", "documentary", "piano", "none"])
    ap.add_argument("--music-query", default=None, help="Optional Openverse music search query")
    ap.add_argument("--credits-out", type=Path, default=None, help="Directory to write audio_credits.json and CREDITS.txt")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--shutter", action="store_true", help="Enable subtle weighted 2-frame motion blur for whip-heavy cuts")
    ap.add_argument("--4k", dest="is_4k", action="store_true", help="Master final video at 3840x2160 (default 1920x1080)")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--manifest-out", type=Path, default=None, help="Write cue-sheet JSON here")
    a = ap.parse_args()

    inject_discovered_paths()
    segs = _load_segments(a.manifest, a.inputs)
    if not segs:
        print("ERROR: Provide --manifest or --inputs.", file=sys.stderr)
        return 1

    bloom = 0.0 if a.no_bloom else a.bloom
    music_db = None if (a.no_music or a.music_source == "none") else a.music_db

    if a.work_dir is not None:
        master_segments(
            segs, a.output, a.work_dir, a.fps, a.xfade, a.pad, bloom, music_db, a.crf, a.manifest_out,
            is_4k=a.is_4k, shutter=a.shutter, custom_music=a.music,
            mood=a.mood, music_source=a.music_source, music_query=a.music_query, credits_out=a.credits_out,
        )
    else:
        with tempfile.TemporaryDirectory() as tmp:
            master_segments(
                segs, a.output, Path(tmp), a.fps, a.xfade, a.pad, bloom, music_db, a.crf, a.manifest_out,
                is_4k=a.is_4k, shutter=a.shutter, custom_music=a.music,
                mood=a.mood, music_source=a.music_source, music_query=a.music_query, credits_out=a.credits_out,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
