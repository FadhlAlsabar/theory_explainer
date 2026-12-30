"""
Openverse Audio & Real CC0 SFX CLI for theory-explainer.

Subcommands:
  music     Fetch Openverse documentary music & build a seamless loopable `music_bed.wav` + credits
  sfx       Search, download & studio-clean a topic-specific CC0 Real SFX WAV from Openverse
  pack      Copy/verify the bundled 12-cue Real CC0 SFX pack into a project's sound/sfx/
  register  Register a free Openverse OAuth2 app (raises anonymous 10/day search limit to 10k/day)

Usage:
  python fetch_audio.py music --mood classic --out sound/
  python fetch_audio.py music --mood cyber --query "minimal ambient synth" --live --out sound/
  python fetch_audio.py sfx --query "electric relay switch" --name relay_click --out sound/sfx/
  python fetch_audio.py pack --out sound/sfx/
  python fetch_audio.py register --name my-explainer --description "Educational videos" --email me@example.com
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

from check_env import inject_discovered_paths
from lib.audio import BUNDLED_SFX_DIR, REAL_SFX_CUES, fetch_real_sfx, generate_documentary_score, prepare_music_bed
from lib.openverse import register_openverse_app, select_openverse_music, write_audio_credits


def _cmd_music(args: argparse.Namespace) -> int:
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    bed_wav = out_dir / "music_bed.wav"
    picked = select_openverse_music(
        mood=args.mood,
        query=args.query,
        count=args.count,
        prefer_live=args.live,
        seed=args.seed,
    )
    if picked:
        paths = [p for p, _ in picked]
        prepare_music_bed(paths, duration_s=args.duration, out_wav=bed_wav, target_lufs=args.target_lufs)
        credits = []
        for _, meta in picked:
            c = dict(meta)
            c["role"] = f"music:{args.mood}"
            credits.append(c)
        jp, tp = write_audio_credits(credits, out_dir, slug=args.slug or out_dir.parent.name)
        print(f"Prepared Openverse music bed: {bed_wav} ({len(picked)} track(s))")
        for c in credits:
            print(f"  - {c['title']} ({c['license'].upper()}, {c['source']})")
        print(f"Credits written: {tp} and {jp}")
        return 0

    print("[fetch_audio] Openverse unavailable; generating offline documentary pulse score.", file=sys.stderr)
    generate_documentary_score(args.duration, bed_wav, mood=args.mood)
    print(f"Prepared offline documentary score: {bed_wav}")
    return 0


def _cmd_sfx(args: argparse.Namespace) -> int:
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    wav_path, credit = fetch_real_sfx(
        args.query,
        args.name,
        out_dir,
        max_dur_s=args.max_dur,
        highpass_hz=args.hp,
        target_peak_dbfs=args.peak,
        extract_best_window=args.best_window,
    )
    credits_dir = out_dir.parent if out_dir.name == "sfx" else out_dir
    jp, tp = write_audio_credits([credit], credits_dir, slug=args.slug or credits_dir.name)
    print(f"Saved Real CC0 SFX: {wav_path}")
    print(f"  Source: {credit.get('title')} by {credit.get('creator')} ({credit.get('license', '').upper()})")
    print(f"Credits updated: {tp} ({jp})")
    return 0


def _cmd_pack(args: argparse.Namespace) -> int:
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    copied = []
    for cue in REAL_SFX_CUES:
        src = BUNDLED_SFX_DIR / f"{cue}.wav"
        if src.exists():
            dst = out_dir / f"{cue}.wav"
            shutil.copy2(src, dst)
            copied.append(dst.name)
    manifest_src = BUNDLED_SFX_DIR / "manifest.json"
    credits_items = []
    if manifest_src.exists():
        shutil.copy2(manifest_src, out_dir / "manifest.json")
        manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
        for cue, info in manifest.get("cues", {}).items():
            credits_items.append({
                "id": info.get("source_id"),
                "role": f"sfx:{cue}",
                "title": info.get("source_title"),
                "creator": info.get("creator"),
                "license": info.get("license", "cc0"),
                "license_version": "1.0",
                "source": "freesound",
                "foreign_landing_url": info.get("foreign_landing_url"),
            })
    credits_dir = out_dir.parent if out_dir.name == "sfx" else out_dir
    if credits_items:
        write_audio_credits(credits_items, credits_dir, slug=args.slug or credits_dir.name)
    print(f"Copied {len(copied)} Real CC0 SFX WAVs to {out_dir}: {', '.join(copied)}")
    return 0 if copied else 1


def _cmd_register(args: argparse.Namespace) -> int:
    resp = register_openverse_app(args.name, args.description, args.email)
    print(json.dumps(resp, indent=2))
    print("\nNext: verify the confirmation email, then export:")
    print('  $env:OPENVERSE_CLIENT_ID = "<client_id>"')
    print('  $env:OPENVERSE_CLIENT_SECRET = "<client_secret>"')
    return 0


def main() -> int:
    inject_discovered_paths()
    ap = argparse.ArgumentParser(description="Fetch Openverse documentary music and Real CC0 SFX for theory-explainer.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_m = sub.add_parser("music", help="Download Openverse music and build seamless music_bed.wav")
    p_m.add_argument("--mood", default="classic", choices=["classic", "ember", "cyber", "thermal"])
    p_m.add_argument("--query", default=None, help="Custom Openverse music search query")
    p_m.add_argument("--count", type=int, default=1, help="Number of tracks to crossfade (1-3)")
    p_m.add_argument("--duration", type=float, default=120.0, help="Target film duration (seconds)")
    p_m.add_argument("--target-lufs", type=float, default=-16.0)
    p_m.add_argument("--live", action="store_true", help="Force live Openverse API search (cached 7 days)")
    p_m.add_argument("--seed", type=int, default=0, help="Rotate curated mood track selection")
    p_m.add_argument("--out", type=Path, default=Path("sound"))
    p_m.add_argument("--slug", default=None)
    p_m.set_defaults(func=_cmd_music)

    p_s = sub.add_parser("sfx", help="Fetch and studio-clean a CC0 Real SFX from Openverse (Freesound)")
    p_s.add_argument("--query", required=True, help="SFX search query (e.g. 'relay switch click')")
    p_s.add_argument("--name", required=True, help="Output cue stem name (creates <out>/<name>.wav)")
    p_s.add_argument("--out", type=Path, default=Path("sound/sfx"))
    p_s.add_argument("--max-dur", type=float, default=1.6)
    p_s.add_argument("--hp", type=float, default=260.0, help="High-pass cutoff Hz")
    p_s.add_argument("--peak", type=float, default=-13.5, help="Target peak dBFS")
    p_s.add_argument("--best-window", action="store_true", help="Extract steadier active window from long recordings")
    p_s.add_argument("--slug", default=None)
    p_s.set_defaults(func=_cmd_sfx)

    p_p = sub.add_parser("pack", help="Copy bundled 12-cue Real CC0 SFX pack into a project folder")
    p_p.add_argument("--out", type=Path, default=Path("sound/sfx"))
    p_p.add_argument("--slug", default=None)
    p_p.set_defaults(func=_cmd_pack)

    p_r = sub.add_parser("register", help="Register a free Openverse API OAuth2 app")
    p_r.add_argument("--name", required=True)
    p_r.add_argument("--description", required=True)
    p_r.add_argument("--email", required=True)
    p_r.set_defaults(func=_cmd_register)

    args = ap.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
