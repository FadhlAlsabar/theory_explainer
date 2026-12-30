"""
Single-codebase bilingual (English & Arabic Fusha) ManimCE builder for theory-explainer.

Supports:
  - Prewarming all Edge-TTS clips + WordBoundary maps in parallel (`--prewarm narration.py`)
  - Rendering modular scenes once per language (`--langs en,ar_fusha`) via THEORY_LANG
  - Short per-language media dirs (`m_en`, `m_ar`) to avoid Windows path limits
  - Fast stream-copy concatenation OR full cinema mastering (`--master`)
  - Final ffprobe stream verification

Usage:
  python build_video.py --prewarm narration.py --langs en,ar_fusha
  python build_video.py --manifest scenes_manifest.json --langs en,ar_fusha --slug entropy --master
  python build_video.py --output output/demo.mp4 s01_hook.py:S01Hook
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

from check_env import inject_discovered_paths
from lib.tts import prewarm_scripts
from master_film import master_segments


def find_rendered_mp4(media_dir: Path, scene_file: Path, scene_class: str) -> Path | None:
    videos_root = media_dir / "videos" / scene_file.stem
    if not videos_root.exists():
        return None
    matches = sorted(
        videos_root.rglob(f"{scene_class}.mp4"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    matches = [m for m in matches if "partial_movie_files" not in m.parts]
    return matches[0] if matches else None


def _has_audio_stream(mp4_path: Path) -> bool:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", str(mp4_path)],
        text=True,
    ).strip()
    return bool(out)


def _normalize_clip(src_mp4: Path, dst_mp4: Path, fps: int) -> None:
    if _has_audio_stream(src_mp4):
        cmd = [
            "ffmpeg", "-y", "-i", str(src_mp4),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps),
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(dst_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-i", str(src_mp4),
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-shortest",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps),
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(dst_mp4),
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _concat_clips(clips: list[Path], output_path: Path, fps: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        norm_files: list[Path] = []
        for idx, src in enumerate(clips):
            norm = tmp_dir / f"seg_{idx:03d}.mp4"
            _normalize_clip(src, norm, fps)
            norm_files.append(norm)

        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "\n".join("file '{}'".format(p.as_posix().replace("'", r"'\''")) for p in norm_files),
            encoding="utf-8",
        )
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
             "-c", "copy", "-movflags", "+faststart", str(output_path)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def _probe_verify(mp4_path: Path) -> None:
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4_path)],
        text=True,
    )
    info = json.loads(raw)
    fmt = info.get("format", {})
    streams = info.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
    print("\n=== Video Verified (ffprobe) ===")
    print(f"  Output:     {mp4_path}")
    print(f"  Duration:   {float(fmt.get('duration', 0)):.2f}s")
    print(f"  Size:       {int(fmt.get('size', 0)) / (1024 * 1024):.2f} MB")
    print(f"  Video:      {v_stream.get('codec_name')} {v_stream.get('width')}x{v_stream.get('height')} @ {v_stream.get('r_frame_rate')}")
    print(f"  Audio:      {a_stream.get('codec_name')} @ {a_stream.get('sample_rate')} Hz (ch={a_stream.get('channels')})")


def _parse_scenes(manifest: Path | None, positional: list[str]) -> list[tuple[Path, str]]:
    if manifest is not None:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        base = manifest.parent
        return [((base / e["file"]).resolve(), e["scene"]) for e in data["scenes"]]
    pairs = []
    for item in positional:
        if ":" not in item:
            raise ValueError(f"Expected <file.py>:<SceneClass>, got: {item}")
        file_part, scene_part = item.rsplit(":", 1)
        pairs.append((Path(file_part).resolve(), scene_part))
    return pairs


def _check_beat1_audio(mp4_path: Path) -> tuple[float | None, float | None]:
    """Verify Beat-1 opening audio (0-16.5s) is present and not muted by Manim partial cache."""
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp4_path), "-t", "16.5", "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace",
    )
    mean_m = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", proc.stderr)
    max_m = re.search(r"max_volume:\s*(-?[\d.]+)\s*dB", proc.stderr)
    mean_db = float(mean_m.group(1)) if mean_m else None
    max_db = float(max_m.group(1)) if max_m else None
    print(f"  [beat1-audio] {mp4_path.name}: mean={mean_db} dB max={max_db} dB", flush=True)
    if mean_db is not None and mean_db < -65.0:
        print(
            f"ERROR: Silent Beat 1 detected in {mp4_path.name} ({mean_db} dB). Re-render with --disable_caching.",
            file=sys.stderr,
        )
        raise RuntimeError(f"Silent Beat 1 audio in {mp4_path.name} ({mean_db} dB)")
    return mean_db, max_db


def _norm_lang(lang: str) -> str:
    return "ar_fusha" if lang.strip().lower() in {"ar", "ar_fusha", "ar-fusha", "arabic"} else "en"


def _run_prewarm(narration_file: Path, langs: list[str], workers: int) -> int:
    spec = importlib.util.spec_from_file_location("narration_mod", str(narration_file.resolve()))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load narration module: {narration_file}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    scripts = getattr(mod, "SCRIPTS", None)
    if not isinstance(scripts, dict):
        raise RuntimeError(f"{narration_file} must expose a SCRIPTS dict")
    summary = prewarm_scripts(scripts, langs=langs, cache_root=narration_file.resolve().parent, workers=workers)
    for lang_k, st in summary.items():
        print(f"[prewarm] {lang_k}: beats={st['beats']} fails={st['fails']} empty_wb={st['empty_wb']} dur={st['duration_s']}s")
    return 0 if all(st["fails"] == 0 for st in summary.values()) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Build & verify bilingual 1080p60 ManimCE explainer videos.")
    ap.add_argument("scenes", nargs="*", help="Positional <file.py>:<SceneClass> pairs")
    ap.add_argument("--manifest", type=Path, default=None, help="JSON manifest {scenes: [{file, scene}]}")
    ap.add_argument("--prewarm", type=Path, default=None, help="Pre-synthesize Edge-TTS audio & WordBoundary maps from narration.py")
    ap.add_argument("--workers", type=int, default=6, help="Parallel TTS prewarm workers (default: 6)")
    ap.add_argument("--langs", default="en", help="Comma-separated languages, e.g. 'en,ar_fusha' (default: en)")
    ap.add_argument("--voice-lang", default=None, help="Optional voiceover language override (e.g. 'ar_fusha' with --langs en for English visuals + Arabic voice)")
    ap.add_argument("--output", type=Path, default=None, help="Explicit output MP4 path (single-language mode)")
    ap.add_argument("--output-dir", type=Path, default=Path("output"), help="Output directory when building 1+ languages")
    ap.add_argument("--slug", default="explainer", help="Filename stem prefix when using --output-dir")
    ap.add_argument("--quality", choices=["l", "m", "h", "k"], default="h")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--master", action="store_true", help="Apply optical bloom, vignette, and sidechain Openverse/documentary mastering")
    ap.add_argument("--bloom", type=float, default=0.05)
    ap.add_argument("--music-db", type=float, default=-25.5)
    ap.add_argument("--music", type=Path, default=None, help="Custom royalty-free background music track (.mp3/.wav)")
    ap.add_argument("--mood", default="classic", choices=["classic", "ember", "cyber", "thermal"])
    ap.add_argument("--music-source", default="openverse", choices=["openverse", "documentary", "piano", "none"])
    ap.add_argument("--music-query", default=None, help="Optional Openverse music search query")
    ap.add_argument("--shutter", action="store_true", help="Enable subtle 2-frame weighted shutter motion blur during mastering")
    ap.add_argument("--4k", dest="is_4k", action="store_true", help="Render & master at 4K (3840x2160) instead of 1080p")
    ap.add_argument("--allow-cache", action="store_true", help="Allow Manim partial movie cache (disabled by default to avoid Beat-1 audio drop)")
    args = ap.parse_args()

    inject_discovered_paths()
    langs = [_norm_lang(x) for x in args.langs.split(",") if x.strip()]
    voice_lang = _norm_lang(args.voice_lang) if args.voice_lang else None

    if args.prewarm is not None:
        pw_langs = [voice_lang] if (voice_lang and args.voice_lang) else langs
        rc = _run_prewarm(args.prewarm, pw_langs, args.workers)
        if not args.manifest and not args.scenes:
            return rc

    scene_pairs = _parse_scenes(args.manifest, args.scenes)
    if not scene_pairs:
        print("ERROR: Provide --manifest, --prewarm, or <file.py>:<SceneClass> arguments.", file=sys.stderr)
        return 1

    eff_quality = "k" if args.is_4k else args.quality
    for lang in langs:
        short_tag = "ar" if (voice_lang or lang) == "ar_fusha" else "en"
        media_dir = Path(f"m_{short_tag}").resolve()
        env = os.environ.copy()
        env["THEORY_LANG"] = lang
        if voice_lang is not None:
            env["THEORY_VOICE_LANG"] = voice_lang

        rendered_mp4s: list[Path] = []
        print(f"\n=== Rendering Language Pass: {lang} (THEORY_LANG={lang}) ===", flush=True)
        for scene_file, scene_class in scene_pairs:
            cmd = [
                sys.executable, "-m", "manim", f"-q{eff_quality}",
                "--fps", str(args.fps),
                *([] if args.allow_cache else ["--disable_caching"]),
                "--media_dir", str(media_dir),
                str(scene_file), scene_class,
            ]
            print(f"  Rendering {scene_class} ({scene_file.name})...", flush=True)
            subprocess.run(cmd, check=True, env=env)
            mp4 = find_rendered_mp4(media_dir, scene_file, scene_class)
            if mp4 is None or not mp4.exists():
                print(f"ERROR: Missing rendered MP4 for {scene_class}", file=sys.stderr)
                return 1
            _check_beat1_audio(mp4)
            rendered_mp4s.append(mp4)

        if args.output is not None and len(langs) == 1:
            out_path = args.output.resolve()
        else:
            q_label = "4k60" if args.is_4k else ("1080p60" if eff_quality == "h" and args.fps == 60 else f"q{eff_quality}")
            out_path = (args.output_dir / f"{args.slug}_{lang}_{q_label}.mp4").resolve()

        if args.master:
            segs = [{"id": f"{i:02d}_{p.stem}", "src": p, "owner": short_tag, "label": p.stem}
                    for i, p in enumerate(rendered_mp4s)]
            with tempfile.TemporaryDirectory() as tmp:
                master_segments(
                    segs, out_path, Path(tmp), fps=args.fps,
                    bloom_opacity=args.bloom, music_db=args.music_db,
                    is_4k=args.is_4k, shutter=args.shutter, custom_music=args.music,
                    mood=args.mood, music_source=args.music_source, music_query=args.music_query,
                )
        else:
            _concat_clips(rendered_mp4s, out_path, args.fps)

        _probe_verify(out_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
