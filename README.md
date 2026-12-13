# Theory Explainer

Turn any math, physics, computer science, or engineering theory into a crisp cinema-grade `1080p60` narrated explainer video in **English**, **Arabic (Fusha)**, or **both from one codebase** using Claude, Gemini, or your favorite coding agent.

## Problem

AI explainers often default to static slide decks with robotic voices, off-path animations, broken equations, and distracting visual noise. Deep technical intuition demands living physical motion locked onto true geometry, clean obsidian restraint, expressive narration, and sustained visual cues that hold across each symbol's full explanation.

## What theory explainer can do

`/theory-explainer` renders crisp 16:9 `1080p60` videos from a single bilingual codebase across 3 modes:

1. **Cinema 2D (default):** Pure `#000000` canvas behind all text and equations (zero background dots or distracting glow wash; optional minimal edge/bottom accent only when it elevates the topic), crisp `MathTex`, living `ValueTracker` dynamics, and smooth `MovingCameraScene` pans (`>= 90%` of runtime).
2. **Path-Locked Living Physical Motion:** Animated current/charge carriers (`make_path_flow` with wake tails and micro-agitation), traveling or standing AC waves (`make_path_wave`), and 90°-bending information/signal packets (`make_signal_packets`) locked strictly onto the actual wire, curve, or channel geometry.
3. **3D & Blender Accents (< 10%) & Optional Studio Swarm:** Sparing hero shots using `EdgeThreeDVoiceoverScene` or optional headless Blender (`< 10%` runtime), plus multi-agent Studio Swarm (`@act1`, `@act2`, `@act3`, `@director`).

Every video includes automatically:

- **Sustained topic-locked visual pointers (`cue_mark` / `cue_focus`):** Highlights, underlines, circles, arrows, and braces driven by `WordBoundary` timestamps that **lock onto each explained symbol for the full duration you discuss it**, hand off smoothly to the next symbol, and release cleanly at beat end.
- **Single-codebase bilingual narration (`THEORY_LANG`, `bi_text`, `make_header`):** Natural English (`en-US-AndrewMultilingualNeural`) and fully diacritized Arabic Fusha blending English technical terms (`ar-JO-TaimNeural`), generated free with Edge-TTS and emotion prosody presets.
- **Restrained cinema mastering & procedural audio:** Highlight-only optical bloom (`--bloom 0.05` default), subtle vignette, warm vocal EQ, tactile Foley SFX, sidechain-ducked 48 kHz felt-piano score, and FFmpeg 9.1+ inline `-filter_complex` compatibility.
- **Automated AST audit, Independent Reviewer & 8 Hz QA (`review_scenes.py` + `reviewer.md` + `inspect_film.py`):** Pre-render static audit catching missing bilingual keys, leaked glyphs, background dot loops, unaligned flow primitives, transient cues, and uncleaned updaters; Beat-1 audio protection (`--disable_caching` + `volumedetect`); 7-dimension independent reviewer & fix-loop; and 8 Hz motion/clipping contact sheets.

## How to install theory explainer

Paste this into Antigravity, Claude Code, or your coding agent:

```text
Install the /theory-explainer skill globally from https://github.com/FadhlAlsabar/theory_explainer
```

Or install it with `npx`:

```sh
npx skills add FadhlAlsabar/theory_explainer --skill theory-explainer --global --yes
```

Prerequisites checked automatically by `scripts/check_env.py`:

- **[Python](https://www.python.org) 3.10+** with packages in `requirements.txt` (`manim`, `edge-tts`, `mutagen`, `numpy`, `scipy`, `pillow`).
- **[FFmpeg](https://ffmpeg.org) & FFprobe** for crossfades, restrained optical bloom, Beat-1/LUFS checks, and mastering.
- **Optional: LaTeX + `dvisvgm`** (MiKTeX / TeX Live) for full `MathTex` equations (cleanly falls back to `Text` if missing), and **[Blender](https://www.blender.org)** for sparing `< 10%` 3D hero shots.

## How to use theory explainer

1. **Install.** Add the skill globally once.
2. **Prompt.** Give your agent any theory, lecture notes, paper, or derivation:

   ```text
   /theory-explainer explain Shannon entropy in English and Arabic with deep intuition
   ```

3. **Script, Prewarm & Audit.** Write one shared scene codebase + one `narration.py` dictionary (`en` and `ar_fusha`), prewarm MP3s + `.words.json` maps (`--prewarm`), and clear `scripts/review_scenes.py` (`0` errors).
4. **Draft QA & Independent Review (`reviewer.md`).** Render drafts (`--disable_caching`), run 8 Hz forensic QA (`scripts/inspect_film.py`), and run the 7-dimension reviewer fix-loop until `0` `[CRITICAL]` / `[MAJOR]` issues remain (including strict path/flow alignment, equations, and sustained highlight holds).
5. **Render & Master (`1080p60`).** Render isolated `1080p60` batches, master with `--bloom 0.05` + sidechain-ducked felt piano, and verify final contact sheets + `ffprobe` streams (`1920x1080 @ 60 fps`, `48 kHz stereo AAC`).

## Make it yours

Override colors, fonts, bloom strength (`0.05` default), optional edge wave (`false` default), music level, or default voices in `~/.config/theory-explainer/style.json`. Every key is documented in [`reference.md`](skills/theory-explainer/reference.md).

## What's inside

- [`SKILL.md`](skills/theory-explainer/SKILL.md) — Core bilingual craft rules, path-locked living motion guidelines, 6-stage pipeline, and optional Studio Swarm mode.
- [`reference.md`](skills/theory-explainer/reference.md) — `THEORY_LANG` + `bi_text`, `make_path_flow` / `make_path_wave` / `make_signal_packets`, sustained `cue_mark` / `cue_focus` patterns, and `style.json` schema.
- [`reviewer.md`](skills/theory-explainer/reviewer.md) — 7-dimension Independent Video Reviewer rubric and mandatory defect fix-loop.
- [`eval.md`](skills/theory-explainer/eval.md) — Hard automated QA gates, static AST gates, and contact-sheet inspection rubric.
- [`lib/`](skills/theory-explainer/lib) — Reusable ManimCE modules (`tts.py`, `stage.py`, `audio.py`).
- [`scripts/`](skills/theory-explainer/scripts) — Setup (`check_env.py`), AST auditor (`review_scenes.py`), bilingual `1080p60` builder (`build_video.py`), 8 Hz forensic + Beat-1 inspector (`inspect_film.py`), and FFmpeg mastering pipeline (`master_film.py`).

## License

MIT.
