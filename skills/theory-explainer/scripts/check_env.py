"""
Preflight environment verification for theory-explainer.

Auto-discovers Windows WinGet FFmpeg and MiKTeX directories in addition to PATH,
checks required Python libraries and CLI tools, and prints a readiness report.
"""

from __future__ import annotations

import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path


def discover_windows_tool_dirs() -> list[Path]:
    """Return candidate bin directories for FFmpeg and MiKTeX on Windows."""
    if os.name != "nt":
        return []
    candidates: list[Path] = []
    local_app = os.environ.get("LOCALAPPDATA", "")
    prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")

    if local_app:
        candidates.extend(
            [
                Path(local_app) / "Microsoft" / "WinGet" / "Links",
                Path(local_app) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64",
            ]
        )
        winget_pkgs = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
        if winget_pkgs.exists():
            for ffmpeg_dir in winget_pkgs.glob("Gyan.FFmpeg*"):
                for bin_dir in ffmpeg_dir.rglob("bin"):
                    if (bin_dir / "ffmpeg.exe").exists():
                        candidates.append(bin_dir)

    candidates.extend(
        [
            Path(prog_files) / "MiKTeX" / "miktex" / "bin" / "x64",
            Path(r"C:\ProgramData\chocolatey\bin"),
        ]
    )
    blender_root = Path(prog_files) / "Blender Foundation"
    if blender_root.exists():
        for bdir in sorted(blender_root.glob("Blender*"), reverse=True):
            if (bdir / "blender.exe").exists():
                candidates.append(bdir)
    return [p for p in candidates if p.exists()]


def inject_discovered_paths() -> list[Path]:
    """Prepend discovered Windows tool directories to PATH if missing."""
    current = os.environ.get("PATH", "")
    current_parts = {p.lower() for p in current.split(os.pathsep) if p}
    added: list[Path] = []
    for d in discover_windows_tool_dirs():
        if str(d).lower() not in current_parts:
            current = f"{d}{os.pathsep}{current}"
            current_parts.add(str(d).lower())
            added.append(d)
    os.environ["PATH"] = current
    return added


def _cmd_version(cmd: list[str]) -> tuple[bool, str]:
    exe = shutil.which(cmd[0])
    if not exe:
        return False, "NOT FOUND"
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=10)
        first = out.strip().splitlines()[0] if out.strip() else "ok"
        return True, f"{first} ({exe})"
    except Exception as exc:
        return False, f"ERROR: {exc}"


def _py_pkg_status(module_name: str) -> tuple[bool, str]:
    try:
        mod = importlib.import_module(module_name)
        ver = getattr(mod, "__version__", "installed")
        return True, str(ver)
    except Exception:
        return False, "NOT INSTALLED"


def main() -> int:
    added = inject_discovered_paths()
    print("=== theory-explainer Environment Check ===")
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    if added:
        print(f"Injected tool dirs: {', '.join(str(p) for p in added)}")

    checks = [
        ("manim (Python)", _py_pkg_status("manim"), True),
        ("edge_tts (Python)", _py_pkg_status("edge_tts"), True),
        ("mutagen (Python)", _py_pkg_status("mutagen"), True),
        ("numpy (Python)", _py_pkg_status("numpy"), True),
        ("scipy (Python)", _py_pkg_status("scipy"), True),
        ("PIL / Pillow", _py_pkg_status("PIL"), True),
        ("ffmpeg (CLI)", _cmd_version(["ffmpeg", "-version"]), True),
        ("ffprobe (CLI)", _cmd_version(["ffprobe", "-version"]), True),
        ("latex (CLI)", _cmd_version(["latex", "--version"]), False),
        ("dvisvgm (CLI)", _cmd_version(["dvisvgm", "--version"]), False),
        ("blender (optional)", _cmd_version(["blender", "--version"]), False),
        ("yt-dlp (optional)", _cmd_version(["yt-dlp", "--version"]), False),
    ]

    all_required_ok = True
    for label, (ok, info), required in checks:
        tag = "OK" if ok else ("MISSING [REQUIRED]" if required else "MISSING [OPTIONAL]")
        print(f"  [{tag:18}] {label:20} -> {info}")
        if required and not ok:
            all_required_ok = False

    if not (_cmd_version(["latex", "--version"])[0] and _cmd_version(["dvisvgm", "--version"])[0]):
        print("\nNote: LaTeX/dvisvgm missing -> lib/stage.py safe_math() will fall back to Text.")
    else:
        print("\nLaTeX + dvisvgm ready -> full MathTex equation rendering enabled.")

    # Non-blocking audio library status (Real CC0 SFX pack + Openverse API auth mode)
    skill_dir = Path(__file__).resolve().parents[1]
    sfx_dir = skill_dir / "assets" / "sfx"
    sfx_wavs = list(sfx_dir.glob("*.wav")) if sfx_dir.exists() else []
    sfx_tag = "OK" if len(sfx_wavs) >= 12 else ("PARTIAL" if sfx_wavs else "MISSING [OPTIONAL]")
    print(f"  [{sfx_tag:18}] {'Real SFX pack':20} -> {len(sfx_wavs)} WAVs ({sfx_dir})")

    has_ov_oauth = bool(os.environ.get("OPENVERSE_CLIENT_ID") and os.environ.get("OPENVERSE_CLIENT_SECRET"))
    ov_mode = "OAuth2 configured (10k searches/day)" if has_ov_oauth else "Anonymous/curated mode (direct CDN + 10 searches/day)"
    print(f"  [{'OK':18}] {'Openverse API':20} -> {ov_mode}")

    return 0 if all_required_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
