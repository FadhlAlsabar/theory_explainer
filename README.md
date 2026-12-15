# Theory Explainer

Turn any math, physics, computer science, or engineering theory into a crisp continuous-take `1080p60` (or optional `4K60`) narrated explainer video in **English**, **Arabic (Fusha)**, or **both from one codebase** using Claude, Gemini, or your favorite coding agent.

## Problem

AI explainers often fall apart into disconnected slide decks with robotic voices, off-path animations, broken equations, and distracting visual noise. Deep technical intuition demands continuous visual carries where every beat grows out of the last, living physical motion locked onto true geometry, pure `#000000` obsidian restraint, and sustained highlights locked to every spoken term.

## What theory explainer can do

`/theory-explainer` renders crisp 16:9 `1080p60` (or `--4k`) videos from a single bilingual codebase across 3 modes:

1. **Continuous Cinema 2D (default):** Pure `#000000` obsidian canvas (plus 4 opt-in obsidian accent moods: `classic`, `ember`, `cyber`, `thermal`), continuous carry transitions (`carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `carry_bracket_swap`), measured expo/spring curves, and restrained `MovingCameraScene` zooms (`>= 90%` of runtime).
2. **Path-Locked Living Physical Motion:** Charge/current carriers (`make_path_flow`), traveling/standing AC waves (`make_path_wave`), and 90°-bending information packets (`make_signal_packets`) locked strictly onto the actual wire, curve, or channel geometry—with zero clip-art or confetti.
3. **3D & Blender Accents (< 10%) & Optional Studio Swarm:** Sparing hero reveals via `EdgeThreeDVoiceoverScene` or optional headless Blender (`< 10%` runtime), plus multi-agent Studio Swarm (`@act1`, `@act2`, `@act3`, `@director`).

Every video includes automatically:

- **Sustained topic-locked visual pointers (`cue_mark` / `cue_focus`):** Highlights, underlines, circles, arrows, and braces driven by `WordBoundary` timestamps that hold onto each explained symbol until narration moves on.
- **Single-codebase bilingual narration (`THEORY_LANG`, `bi_text`, `make_header`):** Natural English (`en-US-AndrewMultilingualNeural`) and fully diacritized Arabic Fusha blending English technical terms (`ar-JO-TaimNeural`), generated free with Edge-TTS and emotion prosody presets.
- **Continuity Oracle, Cadence Check & Independent Reviewer (`review_scenes.py` + `inspect_film.py` + `reviewer.md`):** Measures per-boundary carry scores (`>= 0.50`), beat cadence contrast (`>= 2.5–3x`), smart stillness (`1.5–3.5s` calm reading holds vs `>= 3.5s` accidental freezes), `>= 16pt` legibility, Beat-1 audio, and 8-dimension defect checks via single-image contact sheets.
- **Reference Deconstructor (`analyze_ref.py`) & Hybrid Mastering (`master_film.py`):** Deconstructs any reference clip (or YouTube URL via optional `yt-dlp`) for pacing, stillness, and accent palette; masters with `--bloom 0.05`, optional `--shutter` motion blur, optional `--4k`, `--music <track>` or built-in sidechain-ducked felt piano, shared-room `>= 260 Hz` high-passed SFX with micro-varispeed, and `-3.0 dBTP` peak headroom.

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
- **[FFmpeg](https://ffmpeg.org) & FFprobe** for crossfades, optical bloom, optional shutter blur, Beat-1/LUFS checks, and mastering.
- **Optional:** LaTeX + `dvisvgm` (MiKTeX / TeX Live) for full `MathTex` equations, **[Blender](https://www.blender.org)** for sparing `< 10%` 3D hero shots, and **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** for downloading reference URLs in `analyze_ref.py`.

## How to use theory explainer

1. **Install.** Add the skill globally once.
2. **Prompt.** Give your agent any theory, lecture notes, paper, codebase, or reference video:

   ```text
   /theory-explainer explain Shannon entropy in English and Arabic with deep intuition
   ```

3. **Concept, Script, Prewarm & Audit.** On open-ended topics, pick from 3 distinct visual carry concepts. The agent writes one shared scene codebase + one `narration.py` dictionary (`en` and `ar_fusha`), prewarms MP3s + `.words.json` maps (`--prewarm`), and clears `scripts/review_scenes.py` (`0` errors, no slide wipes or `<16pt` type).
4. **Draft Oracle & Independent Review (`reviewer.md`).** Renders fast `480p15` drafts (`--disable_caching`), checks 8 Hz motion, continuity carry score (`>= 0.50`), and cadence contrast (`scripts/inspect_film.py`), and runs the 8-dimension reviewer fix-loop until `0` `[CRITICAL]` / `[MAJOR]` defects remain.
5. **Render & Master (`1080p60` or `--4k`).** Renders final batches and masters with `--bloom 0.05` + sidechain-ducked audio (`--shutter` / `--music` / `--4k` optional), then verifies final contact sheets + `ffprobe` streams.

## Make it yours

Override obsidian `mood` (`classic`, `ember`, `cyber`, `thermal`), `custom_sfx_dir`, `bloom_opacity`, optional `bottom_wave`, `music_db`, or default voices in `~/.config/theory-explainer/style.json`. Every key is documented in [`reference.md`](skills/theory-explainer/reference.md).

## What's inside

- [`SKILL.md`](skills/theory-explainer/SKILL.md) — Core bilingual craft rules, continuous carries, 6-stage pipeline, and optional Studio Swarm mode.
- [`references/onetake-craft.md`](skills/theory-explainer/references/onetake-craft.md) — 3-concept pitch, continuous carry transitions, cadence contrast, and reference deconstruction.
- [`reference.md`](skills/theory-explainer/reference.md) — `lib/motion.py` + `lib/stage.py` API, obsidian moods, path-locked motion, sustained `cue_mark`, and `style.json` schema.
- [`reviewer.md`](skills/theory-explainer/reviewer.md) — 8-dimension Independent Video Reviewer rubric and mandatory defect fix-loop.
- [`eval.md`](skills/theory-explainer/eval.md) — Continuity oracle, smart stillness, cadence contrast, AST gates, and contact-sheet inspection rubric.
- [`lib/`](skills/theory-explainer/lib) — Reusable ManimCE modules (`motion.py`, `tts.py`, `stage.py`, `audio.py`).
- [`scripts/`](skills/theory-explainer/scripts) — Setup (`check_env.py`), reference analyzer (`analyze_ref.py`), AST auditor (`review_scenes.py`), bilingual builder (`build_video.py`), 8 Hz continuity/Beat-1 inspector (`inspect_film.py`), and cinema mastering pipeline (`master_film.py`).

## License

MIT.
