---
name: theory-explainer
description: >-
  Turn any math, physics, CS, or engineering concept into a crisp cinema-grade
  1080p60 explainer video in English and/or Arabic (Fusha with natural English
  technical terms). Uses ManimCE on a pure #000000 background (zero dots or clutter
  behind content; optional minimal edge/bottom accent only when it elevates the topic),
  path-locked living physical motion (flow carriers, traveling waves, signal
  packets strictly locked onto wire/channel paths), topic-locked WordBoundary
  highlights holding across each symbol's full explanation, mandatory
  independent video review & fix-loop (reviewer.md), sparing 3D (<10%
  runtime), expressive Edge-TTS prosody, 8Hz QA, and restrained --bloom 0.05
  mastering. Use when the user asks to explain a theory or create an animated
  explainer (e.g. /theory-explainer, "make a 3Blue1Brown video", or فيديو تعليمي).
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

1. **Pure `#000000` Canvas — Zero Clutter Behind Content, Optional Edge Accent Only If Earned**: Keep the screen behind all text, equations, and narration strictly pure `#000000` black (`corner_bg_rgb = [0, 0, 0]`). **Never** place floating dots, stars, bokeh motes, or colored light washes behind explanations. Do **not** force a bottom undulating wave onto every video; judge per video: either leave a clean **pure `#000000` black canvas** with only the explanation & living subject diagrams, OR add a **subtle, tasteful edge/bottom accent** (a minimal wave, slim progress rail, edge pulse, or other topic-appropriate micro-motion tucked strictly at the outer/bottom border—never behind text) ONLY if it adds something distinctive without distracting. If it adds no distinct value, omit it completely.
2. **Living Physical Motion (Path-Locked Dynamics)**: Bring every technical diagram *physically to life* on top of its actual geometry—never leave currents, waves, data links, forces, or dynamic fields as frozen static lines:
   - Lock electric current / fluid / charge-carrier motion strictly onto the exact `Line`/`Arc`/`CubicBezier`/group wire via **`make_path_flow(...)`** (supports wake tails, micro-agitation `jitter`, and live speed `rate_tracker`).
   - Overlay AC/EM/mechanical waves anchored to curve/wire terminals via **`make_path_wave(...)`** (traveling or standing).
   - Animate information/control/data packets around straight or 90°-bent channels cleanly via **`make_signal_packets(...)`**.
   - Think creatively per domain (rotating phasors, sliding operating dots on 2D/3D curves, flexing vectors)—and always call `clear_updaters()` before removing animated mobjects.
3. **Restrained Lighting & Low Optical Bloom (`--bloom 0.05`)**: Default optical bloom is `0.05` (subtle crispness with zero colored RGB glare). Use `make_card(...)` (`fill_opacity ~ 0.055`, `stroke_width <= 1.35`) and crisp `MathTex`; keep optional `make_glow_sprite(...)` subdued (`opacity <= 0.28`) and strictly tied to physical highlights—never decorative fog.
4. **Sustained Topic-Locked Highlighting (`cue_mark` / `cue_focus`)**: Every spoken formula term, variable, or diagram element stays highlighted **from the moment the narrator names it until finishing the explanation of that symbol**, then hands off smoothly to the next symbol (e.g., highlight stays locked on `V` while discussing voltage, then switches to `I` and holds until finishing current), and releases cleanly when the beat ends. Never use brief sub-second flash-and-vanish cues (`hold=False`) for primary explained symbols.
5. **Intuition Before Symbols & Source Fidelity**: Hook with concrete physical intuition first; derive equations only after the viewer sees what the variables mean. Respect requested durations (even 20–25+ min deep derivations), stop cleanly at any requested section/page boundary, and note/correct any typos found in source lecture handouts.
6. **One Codebase, Two Languages (`THEORY_LANG` + `bi_text`)**: Never duplicate scene scripts for English vs Arabic. Write **one** `narration.py` (`SCRIPTS[key] = {"emotion": ..., "en": ..., "ar_fusha": ...}`) and **one** set of scene files (`s01_*.py`..`s0N_*.py`) using `bi_text(ar, en)`, `make_header(...)`, `speak(...)`, and bilingual `cue_mark` dicts (`{"en": [...], "ar_fusha": [...]}`). Pin shared voiceover caches (`m_en/voiceovers`, `m_ar/voiceovers` via `configure_stage(..., project_dir=...)`).
7. **Mandatory Pre-Render Audit & Independent Video Review (`reviewer.md`)**: Always run `scripts/review_scenes.py` before rendering, and execute an independent post-draft review pass (checking path/flow alignment, equations, highlight hold duration, physics liveliness, pure-black restraint, completeness, and audio) to eliminate all `[CRITICAL]` and `[MAJOR]` bugs before `1080p60` delivery.
8. **ManimCE & Windows Reliability Guardrails**: Always pass `--disable_caching` (to prevent Manim Beat-1 audio drop), isolate parallel `1080p60` render batches into separate `--media_dir` folders (`m_en_h1`..`m_en_h4`), gate `DecimalNumber` updaters on `abs(val - prev) > 1e-3` + `clear_updaters()` before `FadeOut`, rely on `master_film.py`'s inline `-filter_complex` (FFmpeg 9.1+ safe), and keep 3D/Blender hero shots `< 10%` of total runtime.

## 6-Stage Token-Efficient Pipeline

### 1. Plan & Script (`narration.py` + `scenes_manifest.json`)
- Break short explainers into **3–7 modular scenes** (`45–90s` each) or full chapters into **8–12 modular scenes** (`90–180s` each) inside a clean project directory.
- Write `narration.py` with spoken natural lines (no raw LaTeX/ASCII symbols in prose; write `"p sub i times log base 2 of 1 over p sub i"` instead of `p_i * log_2(1/p_i)`):
  - **`en`**: Expressive human storytelling (`voice_key="en-human"` -> `en-US-AndrewMultilingualNeural`).
  - **`ar_fusha`**: Fully diacritized Modern Standard Arabic (الفصحى المشكولة بالحركات) blending English technical terms in Latin script (`voice_key="ar-fusha"` -> `ar-JO-TaimNeural`).
- Register scenes in `scenes_manifest.json`: `{"scenes": [{"file": "s01_hook.py", "scene": "S01Hook"}, ...]}`.

### 2. Prewarm Audio & Static Audit (`review_scenes.py`)
```powershell
python "<skill_dir>/scripts/build_video.py" --prewarm narration.py --langs en,ar_fusha --workers 8
python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
```
Resolve every `[ERROR]` (and verify every `[WARN]`: raw math in `Text`, legacy `make_flow_dots`, transient `hold=False`, uncleaned `DecimalNumber` updaters) before rendering.

### 3. Draft Renders & Automated Forensic Inspection
Render `-ql --disable_caching` drafts and inspect scenes with **`scripts/inspect_film.py`**:
```powershell
python -m manim -ql --disable_caching --media_dir m_en_d s01_hook.py S01Hook
python "<skill_dir>/scripts/inspect_film.py" m_en_d/videos/s01_hook/480p15/S01Hook.mp4 --out qa/s01
```
Read **`qa/s01/report.txt`** and inspect **`qa/s01/sheet_00.png`** via `read_file`. Confirm pure `#000000` background with zero clutter behind text, living subject motion (or an earned subtle edge accent) keeping `DEAD_total = 0s`, sustained symbol highlights holding across beats, and Beat-1 audio `> -55 dB`. Enforce every check in [eval.md](./eval.md).

### 4. Independent Video Review & Defect Fix-Loop (`reviewer.md`)
Follow [reviewer.md](./reviewer.md) (via a fresh reviewer subagent or dedicated review pass):
- Audit all 7 dimensions: **Path/Flow Alignment**, **Living Physical Motion**, **Equations & Narration Accuracy**, **Sustained Highlight Sync**, **Pure-Black Restraint & Safe Frame**, **Bilingual Purity & Scope Completeness**, and **Audio/Stream Telemetry**.
- Fix every `[CRITICAL]` and `[MAJOR]` finding (e.g., off-path flow dots, static wires/channels, wrong subscripts/signs, brief non-held highlights, layout collisions), re-render touched scenes (`--disable_caching`), and re-verify contact sheets / zoomed `--at <t>` frames until `VERDICT: PASS (0 critical, 0 major)`.

### 5. Render at `1080p60`
Use `build_video.py` directly (or isolated `--media_dir` parallel batches `m_en_h1`..`m_en_h4` with `--disable_caching`):
```powershell
python "<skill_dir>/scripts/build_video.py" --manifest scenes_manifest.json --langs en,ar_fusha --quality h --fps 60 --slug topic
```
Verify Beat-1 opening audio (`> -55 dB`) on rendered clips.

### 6. Cinema Mastering & Final Review (`master_film.py`)
Master with `--bloom 0.05`, `0.30s` crossfades, inline `-filter_complex`, warm vocal EQ, and sidechain-ducked 48 kHz felt-piano score, then run final `inspect_film.py` + `ffprobe` + contact-sheet `read_file` verification.

## Optional Studio Swarm Mode (3 Acts + Director)
For flagship productions when `/swarm` is requested:
1. Spawn `@act1` (3D Physics/Volumetric angle), `@act2` (Intuition/Geometric Proofs angle), `@act3` (Look-Dev/Applications angle), and `@director` (QA + Reviewer + Editorial Merge).
2. `@director` runs `review_scenes.py`, `inspect_film.py`, and the [reviewer.md](./reviewer.md) rubric on all 3 cuts, requires fixes until zero `[CRITICAL]`/`[MAJOR]` defects remain, then masters the final film with `master_film.py`.

## Reference Map
- **API, Path-Locked Living Motion, Sustained `cue_mark`, Audit CLI, `style.json`**: [reference.md](./reference.md)
- **Independent Video Reviewer Playbook & 7-Dimension Defect Rubric**: [reviewer.md](./reviewer.md)
- **Automated Metrics & Contact-Sheet QA Rubric**: [eval.md](./eval.md)
