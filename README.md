# Theory Explainer

Turn any math, physics, computer science, or engineering theory into a Pixar × 3Blue1Brown narrated explainer video in **English** or **Arabic (Fusha)** using Claude, Gemini, or your favorite coding agent.

## Problem

AI explainers default to static slide decks with robotic voices and broken equations. Great technical intuition needs living geometry, volumetric depth, expressive narration, and visual cues locked to every spoken term.

## What theory explainer can do

`/theory-explainer` renders crisp 16:9 `1080p60` videos from a single bilingual codebase across 3 visual modes:

1. **Cinema 2D (default):** Pitch-black `#000000` canvas, `MathTex` equations, living `ValueTracker` curves, and `MovingCameraScene` pans (`>= 90%` of runtime for maximum clarity).
2. **3D & Blender Accents (< 10%):** Sparing hero shots using `ThreeDScene` or optional headless Blender (`< 10%` of runtime) plus Gaussian glow sprites.
3. **Studio Swarm (multi-agent):** Runs `@act1`, `@act2`, and `@act3` in parallel while a `@director` audits every frame at 8 Hz, roasts weak beats until fixed, and cuts one unified master.

Every video includes automatically:

- **Word-synced visual pointers** (`WordBoundary` timestamps driving highlights, underlines, arrows, circles, braces, and curve traces right as you say each term).
- **Single-codebase bilingual narration** in natural English (`en-US-AndrewMultilingualNeural`) or fully diacritized Arabic Fusha blending English technical terms (`ar-JO-TaimNeural`), generated free with Edge-TTS and prosody emotion presets.
- **Cinema mastering & procedural audio** featuring highlight-only planar-RGB optical bloom, subtle vignette, tactile Foley SFX, and a sidechain-ducked felt-piano score.
- **Automated 8 Hz QA** catching dead holds, edge clipping, background drift, audio silences, and visual overlaps via single-image contact sheets.

## How to install theory explainer

Paste this into Antigravity, Claude Code, or your coding agent:

```text
Install the /theory-explainer skill globally from https://github.com/FadhlAlsabar/theory-explainer
```

Or install it with `npx`:

```sh
npx skills add FadhlAlsabar/theory-explainer --skill theory-explainer --global --yes
```

Prerequisites checked automatically by `scripts/check_env.py`:

- **[Python](https://www.python.org) 3.10+** with packages in `requirements.txt` (`manim`, `edge-tts`, `mutagen`, `numpy`, `scipy`, `pillow`).
- **[FFmpeg](https://ffmpeg.org) & FFprobe** for crossfades, optical bloom, loudness checks, and mastering.
- **Optional: LaTeX + `dvisvgm`** (MiKTeX / TeX Live) for full `MathTex` equations (cleanly falls back to `Text` if missing), and **[Blender](https://www.blender.org)** for sparing `< 10%` 3D hero shots.

## How to use theory explainer

1. **Install.** Add the skill globally once.
2. **Prompt.** Give your agent any theory, paper, or derivation:

   ```text
   /theory-explainer explain Shannon entropy in English and Arabic with deep intuition
   ```

3. **Build & QA.** The agent writes one shared scene codebase + one `narration.py` dictionary (`en` and `ar_fusha`), prewarms all audio & `.words.json` maps, runs 8 Hz motion/clipping checks, and inspects one contact sheet per scene before rendering `1080p60`.
4. **Master.** One command renders both languages, adds optical bloom + sidechain-ducked felt piano, and verifies `1920x1080 @ 60 fps` + `48 kHz stereo AAC` streams via `ffprobe`.

## Make it yours

Override colors, fonts, bloom strength, music level, or default voices in `~/.config/theory-explainer/style.json`. Every key is documented in [`reference.md`](skills/theory-explainer/reference.md).

## What's inside

- [`SKILL.md`](skills/theory-explainer/SKILL.md) — Core bilingual workflow, Pixar × 3Blue1Brown craft rules, and optional Studio Swarm mode.
- [`reference.md`](skills/theory-explainer/reference.md) — `THEORY_LANG` routing, `cue_mark()` visual pointers, dithered Gaussian glow sprites, `MathTex` + Arabic RTL helpers, and `style.json` schema.
- [`eval.md`](skills/theory-explainer/eval.md) — Hard automated QA gates and token-efficient contact-sheet inspection rubric.
- [`lib/`](skills/theory-explainer/lib) — Reusable ManimCE modules (`tts.py`, `stage.py`, `audio.py`).
- [`scripts/`](skills/theory-explainer/scripts) — Setup, bilingual `1080p60` builder, 8 Hz film inspector, and cinema mastering pipeline.

## License

MIT.
