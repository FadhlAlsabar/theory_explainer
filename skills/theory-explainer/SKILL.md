---
name: theory-explainer
description: >-
  Turn any math, physics, CS, or engineering concept into a cinema-grade 1080p60
  (or 4K60) 3Blue1Brown-style explainer video in English and/or Arabic (Fusha).
  Uses a 6-role Studio Swarm by default (single-agent on request) on pure
  #000000 with dense wide-canvas choreography, dim-and-spotlight focus,
  continuous carries, path-locked physics, pen-free PlaypenSans handwritten
  derivations/examples only, WordBoundary highlights, <10% 3D, and --bloom 0.05.
  Use for /theory-explainer, "make a 3Blue1Brown video", or فيديو تعليمي.
---

# Theory Explainer

Cinema-grade `16:9` animated explainers in **English**, **Arabic (Fusha + English terms)**, or **both from one shared codebase**.

## Preflight
- **0. Confirm Language First (Mandatory)**: Unless already specified, ask **Arabic (Fusha)**, **English**, or **Both** before planning, prewarming, or spawning a swarm. Pass only chosen language(s) to `--langs`.
- **1. Check Env (once/project)**: `python "<skill_dir>/scripts/check_env.py"`

## Core Rules
1. **3Blue1Brown-First on Pure `#000000`**: Keep conceptual intuition, curves, phasors, circuits, fields, and interactive sliders in classic 3B1B style (`MathTex`, `corner_bg_rgb=[0,0,0]`, zero scatter dots/haze). Moods: `classic`, `ember`, `cyber`, `thermal` via `get_palette(mood)`.
2. **Connected Wide-Canvas & Natural 3B1B Flow**: When ideas/steps are **connected**, keep related diagrams and prior steps together cleanly on the wide `16:9` frame (parked left, right, or top — compact so 5–10 linked steps coexist) using **`spotlight_focus(scene, active, peers, dim_opacity=0.22)`**, **`tuck_and_reveal(scene, existing, incoming)`**, or **`flip_layout`**. Never force unrelated clutter onto one canvas — use natural 3B1B animations and smooth continuous carries (`carry_morph`, `carry_iris`, `carry_zoom_through`, `camera_glide`) whenever moving to a fresh idea.
3. **Continuous Carries**: Never use `FadeOut(*self.mobjects)` slide wipes. Carry surviving anchors via `carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, or `carry_bracket_swap`.
4. **Measured GSAP Motion & Reading Holds**: Use `gsap_ease` (`expo.in`, `slow_mo`, `cubic_bezier`, `spring_rate`), `make_curve_tracer`, `stagger_play`, `flip_layout`, `make_interactive_slider`, and restrained `camera_glide` (no shake/drift). Maintain `>= 2.5–3x` cadence contrast and `1.5–3.5s` reading holds (`0` freezes `>= 3.5s`).
5. **Living Path-Locked Physics & Zero Clip-Art**: Drive motion directly on true geometry via `make_path_flow`, `make_path_wave`, and `make_signal_packets` (always `clear_updaters()` before removing). Never use stock clip-art/confetti; keep text `>= 16pt`.
6. **Pen-Free Handwritten Derivations & Worked Examples Only (`lib/handwriting.py`)**: Keep 3B1B visuals for intuition, and switch to neat vectorized **`PlaypenSans.ttf`** (`show_pen=False`, proper `1`, serif `I`, dotted `j`) **only for derivations & worked examples** inside `ScrollingBlackboard` (`layout="top_pinned"|"split_right"`, `columns=2`, `height=0.17–0.21`), synced token-by-token (`write_hand_synced`) and aligned on `=`. Frame results with `board.box_result` or `cue_mark(..., style="shade", hold=True)`.
7. **Bilingual Parity, Sustained Cues & `<10%` 3D**: Drive EN + AR from one `narration.py` + `bi_text` + `make_header` codebase; hold `cue_mark(..., hold=True)` via `WordBoundary` sync (`en-US-BrianMultilingualNeural` / `ar-JO-TaimNeural`). Optional `<10%` 3D hero slot only when spatial depth earns it.
8. **Curiosity Arc, Payoff Hook & Finale Map**: Open directly on a real-world problem/payoff (no upfront all-chapters dump). Advance `Question -> Naive Test -> Friction -> Intuition -> Formula` with varied emotion presets (`board`, `inquisitive`, `curious`, `skeptical`, `wonder`, `revelation`). Merge branches at the finale via `make_chapter_map`.
9. **Sound Restraint, Mastering & QA**: `--bloom 0.05`, fewer SFX than beats (`>=260 Hz` + micro-varispeed), ducked felt-piano (`-20.5 dB`), `-3.0 dBTP` ceiling, `--disable_caching` on every render, clean `review_scenes.py`, inspect `inspect_film.py` contact sheets, and pass `reviewer.md` (`0 critical, 0 major`).

## 6-Stage Pipeline
1. **Optional Ref / 3 Concepts**: `analyze_ref.py <ref> --out ana/` if given a reference. Pitch 3 visual concepts only for open-ended prompts.
2. **Script & Manifest**: 3–7 scenes (`s01_*.py`..`s0N_*.py`, `narration.py`, `scenes_manifest.json`) with anchor handoffs and plain spoken English (zero raw LaTeX/AI hype).
3. **Prewarm & AST Audit**:
   ```powershell
   python "<skill_dir>/scripts/build_video.py" --prewarm narration.py --langs en,ar_fusha --workers 8
   python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
   ```
4. **Draft & Continuity Oracle**:
   ```powershell
   python -m manim -ql --disable_caching --media_dir m_en_d s01_hook.py S01Hook
   python "<skill_dir>/scripts/inspect_film.py" m_en_d/videos/s01_hook/480p15/S01Hook.mp4 --out qa/s01
   ```
   Read `qa/s01/report.txt` + `sheet_00.png` (`FREEZE_total=0s`, `mean_carry>=0.50`, `#000000` corners, Beat-1 `>-55 dB`).
5. **Independent Review**: Run [reviewer.md](./reviewer.md) (`0 critical, 0 major`; max 2 roast rounds per swarm act).
6. **Final Master**: `python "<skill_dir>/scripts/build_video.py" --manifest scenes_manifest.json --langs en,ar_fusha --slug topic --master` (opt-in `--4k`, `--shutter`, `--music`).

## Studio Swarm (Default)
Use `swarm` unless asked for *"single-agent"* / *"fast"*: **`@director`**, **`@reviewer`**, and competing acts (**`@act1`–`@act3`** `<=15m`; **`@act1`–`@act2`** `>15m`) on flagship model; **`@writer`**, **`@sound`**, optional **`@monitor`** on lighter model. `@writer` locks `writer/studio_contract.json`; acts isolate `actN/` on 2D (`>=90%`), draft at `480p15`, pass 2-round roast; only winning scenes render at `1080p60` EN+AR and `@sound` masters `final/`. See [references/studio-swarm.md](./references/studio-swarm.md).

## Reference Map (Load On Demand)
- [reference.md](./reference.md) — `lib/` API, `spotlight_focus`, `tuck_and_reveal`, `ScrollingBlackboard`, CLI flags, `style.json`
- [references/studio-swarm.md](./references/studio-swarm.md) — 6-role roster, contract schema, choreography
- [references/onetake-craft.md](./references/onetake-craft.md) — Socratic inquiry, dense wide-canvas patterns, continuous carries
- [references/gsap-motion.md](./references/gsap-motion.md) — GSAP eases, curve tracers, staggers, FLIP, sliders
- [references/pen-and-chapter-map.md](./references/pen-and-chapter-map.md) — Neat handwritten derivations (`PlaypenSans`), payoff hook, finale map
- [reviewer.md](./reviewer.md) · [eval.md](./eval.md) — 8-dimension QA & pass thresholds
