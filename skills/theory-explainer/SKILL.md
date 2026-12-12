---
name: theory-explainer
description: >-
  Turn any math, physics, CS, or engineering concept into a cinema-grade
  Pixar x 3Blue1Brown 1080p60 explainer video in English and/or Arabic (Fusha
  with natural English technical terms). Uses ManimCE, sparing 3D/Blender
  hero shots (<10% runtime), WordBoundary-synced pointers, dithered Gaussian
  blooms, expressive Edge-TTS prosody, 8Hz QA, and optical-bloom mastering.
  Use when the user asks to explain a theory or create an animated explainer
  (e.g. /theory-explainer, "make a 3Blue1Brown/Pixar video", or فيديو تعليمي).
---

# Theory Explainer

Create cinema-grade `16:9` animated explainers in **English**, **Arabic (Fusha + English terms)**, or **both from one shared codebase** with minimal token overhead.

## Preflight

Run once before creating a new project directory:

```powershell
python "<skill_dir>/scripts/check_env.py"
```

Verify FFmpeg, FFprobe, `manim`, `edge_tts`, `mutagen`, `numpy`, `scipy`, `pillow`, and LaTeX (`latex` + `dvisvgm`).

## Core Rules (Read Once, Apply Everywhere)

1. **Intuition Before Symbols**: Hook with concrete physical/visual intuition first; derive equations only after the viewer sees what the variables mean. Keep every formula and diagram label in English `MathTex` (`#000000` canvas, cohesive palette in `lib/stage.py`).
2. **One Codebase, Two Languages (`THEORY_LANG`)**: Never duplicate scene scripts for English vs Arabic! Write **one** `narration.py` dictionary (`SCRIPTS[key] = {"emotion": ..., "en": ..., "ar_fusha": ...}`) and **one** set of modular scene files (`s01_*.py`..`s0N_*.py`) using `speak(self, key)` and `cue_mark(...)`. Toggle language solely via `THEORY_LANG=en` or `THEORY_LANG=ar_fusha`.
3. **Word-Synced Visual Pointing (`WordBoundary`)**: Every spoken formula term, number, axis feature, or example gets a timed visual highlight via `cue_mark(...)` (`shade`, `underline`, `circle`, `arrow`, `bracket`, `trace`, `pop`). Never guess timings blindly.
4. **Zero Static Beats & Zero Onion-Ring Glows**: Keep visuals alive (`ValueTracker`, `always_redraw`, subtle orbital/camera drift, living particles) so no beat freezes `> 1.5s`. Use `make_glow_sprite(...)` radial Gaussian PNGs—never stacked concentric translucent circles.
5. **Short Windows Paths**: Name scenes `s01_*.py`..`s0N_*.py` and pass short `--media_dir m_en` / `m_ar` so Manim `partial_movie_files` never exceed `260` characters.
6. **Sparing 3D & Blender Budget (`< 10%` Runtime)**: Keep combined Manim `ThreeDScene` and optional Blender hero shots strictly **under `10%` of total video runtime** (1–2 brief physical/geometric hero reveals max). Keep `>= 90%` in razor-sharp 2D `MovingCameraScene` + `MathTex` + dithered Gaussian glows for clarity, speed, and token efficiency.

## 5-Stage Token-Efficient Pipeline

### 1. Plan & Script (`narration.py` + `scenes_manifest.json`)
- Break the topic into **3–7 modular scenes** (`45–90s` each) inside a clean project directory.
- Write `narration.py` with spoken natural lines (no raw LaTeX/ASCII symbols in prose; write `"p sub i times log base 2 of 1 over p sub i"` instead of `p_i * log_2(1/p_i)`):
  - **`en`**: Expressive human storytelling (`voice_key="en-human"` -> `en-US-AndrewMultilingualNeural`).
  - **`ar_fusha`**: Fully diacritized Modern Standard Arabic (الفصحى المشكولة بالحركات) naturally blending English technical terms in Latin script (e.g., *entropy*، *probability*، *bit*) (`voice_key="ar-fusha"` -> `ar-JO-TaimNeural`).
- Register scenes cleanly in `scenes_manifest.json`: `{"scenes": [{"file": "s01_hook.py", "scene": "S01Hook"}, ...]}`.

### 2. Prewarm Audio Once (Before Rendering)
Call `prewarm_scripts(SCRIPTS, langs=["en", "ar_fusha"], cache_dir=...)` once so all MP3s and `.words.json` `WordBoundary` sidecars are cached and verified before running Manim:
```powershell
python "<skill_dir>/scripts/build_video.py" --prewarm narration.py --langs en,ar_fusha
```

### 3. Draft QA & Token-Efficient Contact-Sheet Inspection
Render `-ql` drafts and inspect each scene with **`scripts/inspect_film.py`** (`--every 4.0`):
```powershell
python -m manim -ql --media_dir m_en s01_hook.py S01Hook
python "<skill_dir>/scripts/inspect_film.py" m_en/videos/s01_hook/480p15/S01Hook.mp4 --out qa/s01
```
Read **`qa/s01/report.txt`** and inspect **ONLY `qa/s01/sheet_00.png`** via `read_file` (do not read 8+ separate frame files per scene unless zooming into a flagged `DEAD` / `EDGE` frame). Enforce every check in [eval.md](./eval.md).

### 4. Render Both Languages at `1080p60`
Run `build_video.py` once to render one or both languages (`--langs en,ar_fusha`) with zero code edits:
```powershell
python "<skill_dir>/scripts/build_video.py" --manifest scenes_manifest.json --langs en,ar_fusha --quality h --fps 60 --slug entropy
```

### 5. Cinema Mastering (`master_film.py`)
Add `--master` to `build_video.py` (or run `master_film.py` directly on a cut manifest) to apply `0.30s` crossfades, highlight-only planar-RGB optical bloom (`0.15`), subtle vignette, warm vocal EQ, and a sidechain-ducked 48 kHz felt-piano score, then run final `inspect_film.py` + `ffprobe` verification.

## Optional Studio Swarm Mode (3 Acts + Director)
For flagship productions when `/swarm` is requested:
1. Spawn `@act1` (3D Physics/Volumetric angle), `@act2` (Intuition/Geometric Proofs angle), `@act3` (Look-Dev/Applications angle), and `@director` (QA + Editorial Merge).
2. Each builder renders modular `1080p60` scenes with dry `en-human` (or bilingual) narration and zero baked music.
3. `@director` runs `inspect_film.py` on all 3 cuts, roasts every `DEAD` / `EDGE` / cramped beat, requires fixes until zero flaws remain, then selects the strongest scenes + custom bridge clips and masters one final film with `master_film.py`.

## Reference Map
- **API, Palette, Look-Dev, Arabic RTL, `cue_mark`, `style.json`**: [reference.md](./reference.md)
- **Automated Metrics & Contact-Sheet QA Rubric**: [eval.md](./eval.md)
