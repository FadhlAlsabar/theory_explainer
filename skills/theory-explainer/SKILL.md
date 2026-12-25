---
name: theory-explainer
description: >-
  Turn any math, physics, CS, or engineering concept into a crisp cinema-grade
  1080p60 explainer video in English and/or Arabic (Fusha with natural English
  technical terms). Runs by default as a 6-role Pixar x 3Blue1Brown Studio
  Swarm (@director, @writer, @reviewer, @sound + competing 2D-first acts:
  @act1-@act3 <= 15m, @act1-@act2 > 15m via the swarm tool; single-agent mode
  on request), using ManimCE on pure #000000 canvas, continuous carries,
  path-locked motion, WordBoundary highlights, sparing < 10% 3D hero slot,
  and --bloom 0.05 mastering. Use for /theory-explainer,
  "make a 3Blue1Brown video", or فيديو تعليمي.
---

# Theory Explainer

Create cinema-grade `16:9` animated explainers in **English**, **Arabic (Fusha + English terms)**, or **both from one shared codebase** with minimal token overhead.

## Preflight

- **0. Confirm Language First (Mandatory)**: Before running any preflight checks, scripting, or spawning a Studio Swarm, ask the user whether they want the video in **Arabic (Fusha)**, **English**, or **Both**—unless they already explicitly specified the language in their prompt. Pass only the chosen language(s) to `--langs` and `studio_contract.json`.
- **1. Check Environment**: Run once per new project: `python "<skill_dir>/scripts/check_env.py"` (verifies ManimCE, Edge-TTS, Mutagen, NumPy, SciPy, Pillow, FFmpeg/FFprobe, LaTeX/`dvisvgm`, optional Blender & `yt-dlp`).

## Core Rules (Read Once, Apply Everywhere)

1. **Pure `#000000` Canvas & Opt-In Obsidian Moods**: Keep the canvas behind text and formulas strictly pure `#000000` black (`corner_bg_rgb = [0, 0, 0]`, zero background dots/stars/bokeh or colored glow wash). Select among 4 obsidian accent moods (`classic`, `ember`, `cyber`, `thermal`) via `get_palette(mood)` when helpful; optional edge/bottom accents (`bottom_wave`) are opt-in only if earned.
2. **Continuous Takes (Never Replace a Beat — Carry It)**: Inside every scene, eliminate `FadeOut(*self.mobjects)` slide resets—carry a surviving anchor into each next beat (`carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `carry_bracket_swap` in `lib/motion.py`). Across modular scenes, match closing/opening anchors so crossfades flow like one continuous take.
3. **Measured Motion, GSAP Eases & Interactive Probes**: Use `gsap_ease` (`expo.in` curve takeoffs, `slow(0.5, 0.7)` inflection hovers, `power3.inOut`, `cubic_bezier`, `spring_rate`), reactive `make_curve_tracer` / `make_interactive_slider`, directional `stagger_play`, `flip_layout`, and restrained `camera_glide` (**no** shake or handheld drift). Keep `>= 3x` cadence contrast and `1.5–3.5s` reading holds (`0` freezes `>= 3.5s`).
4. **Living Path-Locked Physics & Anti-Clip-Art**: Bring technical diagrams physically alive directly on their geometry via `make_path_flow(...)`, `make_path_wave(...)`, and `make_signal_packets(...)` (always `clear_updaters()` before removing). Never use stock clip-art icons or confetti bursts; keep text/equations `>= 16pt` and still during reading windows.
5. **Sustained Topic-Locked Highlights & Bilingual Single Codebase (`THEORY_LANG`)**: Hold `cue_mark` (`hold=True`) across each explained symbol's full spoken duration using `WordBoundary` sync (`en-human` & diacritized `ar-fusha` blending English technical terms), driven from one shared `narration.py` + `bi_text` + `make_header` codebase with EN/AR cue parity. Optionally include `< 10%` 3D/Blender (`ThreeDScene`/Blender) autonomously whenever spatial depth clarifies intuition (no user prompt needed).
6. **Restrained Mastering & Sound Discipline**: Default `--bloom 0.05`, fewer SFX than beats (shared room `>= 260 Hz` high-passed SFX with micro-varispeed or CC0 `custom_sfx_dir`), sidechain-ducked felt-piano (or `--music <track>`), and `-3.0 dBTP` headroom (`--4k` & `--shutter` opt-in).
7. **Mandatory Pre-Render Audit, Continuity Oracle & Reviewer Loop**: Always pass `--disable_caching` (to protect Beat-1 audio), clear `review_scenes.py`, inspect 8 Hz motion/continuity (`inspect_film.py`), and complete [reviewer.md](./reviewer.md) (`0` critical, `0` major).
8. **Curiosity-Driven Inquiry & Expressive Human Voice**: Open from a real problem or intriguing result unpacked to first principles; advance question-by-question (`Question -> Naive Attempt -> Friction -> Intuition -> Formula`) with visual puzzles (`?` probes, live failing tests) and calm natural prosody (`board`, `inquisitive`, `curious`, `skeptical`, `wonder`, `revelation`)—never dry or hyped AI lecturing.
9. **Pen Derivations, Payoff Hook & Finale Synthesis Map**: Write derivations/examples stroke-by-stroke on `#000000` with a minimal pen nib (**no hand image, no pointing arrows — use 3B1B `cue_mark(..., style="shade", hold=True)` shading**) at a calm pace (`lib/pen.py`); open smoothly with a **real-world payoff hook** (never dump all chapters upfront), and pull out **at the finale** to merge all connected branches (`make_chapter_map`) and recap the concept simply; keep English plain (`en-US-BrianMultilingualNeural`, zero `AI_HYPE_PROSE`).

## 6-Stage Token-Efficient Pipeline

### 1. Optional Reference & 3-Concept Round
- **If user gave a reference video/URL**: Run `python "<skill_dir>/scripts/analyze_ref.py" <ref> --out ana/` and read `ana/ref_report.txt` + `ana/ref_sheet_00.png`.
- **If prompt is open-ended** (no fixed PDF/handout structure and no "just make it"): Pitch **3 distinct visual concepts** (central visual idea, hook frame, carry thread, obsidian mood, what it rules out — see [references/onetake-craft.md](./references/onetake-craft.md)) and let the user pick; otherwise proceed straight to scripting.

### 2. Modular Script & Manifest (`narration.py` + `scenes_manifest.json`)
Plan 3–7 scenes (`45–90s`, or 8–12 for deep chapters) using short filenames (`s01_*.py`..`s0N_*.py`) and anchor handoffs. Keep spoken TTS lines natural (no raw LaTeX tokens); keep `MathTex` clean (`substrings_to_isolate`, never split `_`/`^`).

### 3. Audio Prewarm & Static AST Audit (`review_scenes.py`)
```powershell
python "<skill_dir>/scripts/build_video.py" --prewarm narration.py --langs en,ar_fusha --workers 8
python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
```
Fix all `[ERROR]` findings and resolve `[WARN]` flags (`SLIDE_WIPE_RESET`, `TINY_FONT`, `RAW_MATH_IN_TEXT`, `TRANSIENT_CUE`, `UNCLEANED_DECIMAL_UPDATER`, `MONOTONE_LECTURE`, `FLAT_EMOTION_DELIVERY`, `AI_HYPE_PROSE`).

### 4. Draft Renders & Continuity Oracle (`inspect_film.py`)
```powershell
python -m manim -ql --disable_caching --media_dir m_en_d s01_hook.py S01Hook
python "<skill_dir>/scripts/inspect_film.py" m_en_d/videos/s01_hook/480p15/S01Hook.mp4 --out qa/s01
```
Read `qa/s01/report.txt` + `qa/s01/sheet_00.png` via `read_file`. Check `FREEZE_total = 0s`, `mean_carry >= 0.50`, `cadence_ratio`, `#000000` corners, Beat-1 audio `> -55 dB`, and all [eval.md](./eval.md) gates.

### 5. Independent Video Review & Defect Fix-Loop (`reviewer.md`)
Run a fresh reviewer pass across all 8 dimensions in [reviewer.md](./reviewer.md). Re-render any fixed scene (`--disable_caching`) until `VERDICT: PASS (0 critical, 0 major)`.

### 6. Final `1080p60` (or `--4k`) Render & Mastering (`build_video.py` / `master_film.py`)
```powershell
python "<skill_dir>/scripts/build_video.py" --manifest scenes_manifest.json --langs en,ar_fusha --slug topic --master
```
Verify Beat-1 audio, final `inspect_film.py` contact sheet, and `ffprobe` streams before delivery.

## Default Production Mode — Studio Swarm (`swarm` tool)

By default, invoke the **`swarm` tool** as a 6-role mini Pixar × 3Blue1Brown studio (unless the user asks for *"single-agent"*, *"fast"*, or *"no swarm"*, in which case follow Stages 1–6 directly):

1. **Spawn Tiered 6-Role Roster (`swarm{action:"models"|"title"|"add"}`)**: Confirm the user's language choice first (**Step 0**), then query `models`. Spawn **`@director`**, **`@reviewer`**, and competing full-film acts (**`@act1`..`@act3`** for `<= 15m`; **`@act1`..`@act2`** for `> 15m`) on the flagship model (omit `model`), plus **`@writer`**, **`@sound`**, and optional **`@monitor`** (`swarm_monitor`) on a lighter model unless overridden. Load `swarm_pane` if available (`plan.json` + `open_board`). Follow [references/studio-swarm.md](./references/studio-swarm.md).
2. **Contract-First & 2D-First Isolation**: `@writer` locks `writer/studio_contract.json` (shared chapters, symbols, carry anchors, and at most one `<= 10%` 3D hero slot) while `@sound` pre-builds `sound/sfx/`. Each act owns `act1/`, `act2/`, or `act3/` on `#000000` 2D (`>= 90%`), prewarms EN+AR audio (`--prewarm`), passes `review_scenes.py`, and renders fast `480p15` primary drafts (`--disable_caching`).
3. **Parallel QA & Bounded 2-Round Roast**: `@reviewer` (8-dimension QA + per-act `< 10%` 3D gate in [reviewer.md](./reviewer.md)) and `@director` (framing/carry roast) send one combined `[roast]` per act, capped at 2 revision rounds unless a `[CRITICAL]` defect remains, until `0 critical, 0 major`.
4. **Winning-Scenes-Only `1080p60` Bilingual Cut & Master**: `@director` locks `director/editorial_manifest.json` + bridges; only winning acts render their **selected winning scenes** at `1080p60` (or `--4k`) in BOTH EN + AR; `@sound` masters `final/` via `master_film.py`; `@reviewer` verifies `VERDICT: PASS (0 critical, 0 major)`.

## Reference Map
- **6-Role Studio Swarm Roster, Contract & Choreography**: [references/studio-swarm.md](./references/studio-swarm.md)
- **Curiosity-Driven Inquiry, Continuous Carries & Reference Analysis**: [references/onetake-craft.md](./references/onetake-craft.md)
- **GSAP-Inspired Curves, Path Tracers, Staggers & Interactive Sliders**: [references/gsap-motion.md](./references/gsap-motion.md)
- **Pen-on-Blackboard Derivations, Payoff Hook, Finale Synthesis Map & Calm Voice**: [references/pen-and-chapter-map.md](./references/pen-and-chapter-map.md)
- **Stage API, Measured Curves, Moods, `cue_mark`, Audit CLI & `style.json`**: [reference.md](./reference.md)
- **Independent Reviewer & QA Rubric**: [reviewer.md](./reviewer.md) · [eval.md](./eval.md)
