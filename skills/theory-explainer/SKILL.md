---
name: theory-explainer
description: >-
  Turn any math, physics, CS, or engineering concept into a cinema-grade 1080p60
  (or 4K60) 3Blue1Brown-style explainer video in English and/or Arabic (Fusha).
  Uses a 6-role Studio Swarm by default (single-agent on request) on pure
  #000000 with dense wide-canvas choreography, zero bullet/numbered lists,
  unhurried teaching pace, steady non-flashing focus (dim-and-shade OR
  bright-frame), continuous carries, path-locked physics, pen-free PlaypenSans
  handwritten derivations/examples only, WordBoundary highlights, <10% 3D, and
  --bloom 0.05. Use for /theory-explainer, "make a 3Blue1Brown video", or فيديو تعليمي.
---

# Theory Explainer

Cinema-grade `16:9` animated explainers in **English**, **Arabic (Fusha + English terms)**, or **both from one shared codebase**.

## Preflight
- **0. Confirm Language First (Mandatory)**: Unless already specified, ask **Arabic (Fusha)**, **English**, **English visuals + Arabic voice** (`THEORY_LANG=en`, `THEORY_VOICE_LANG=ar_fusha`), or **Both** before planning, prewarming, or spawning a swarm. Pass only chosen language(s) to `--langs` (and `--voice-lang ar_fusha` when only the spoken voice should be Arabic).
- **1. Check Env (once/project)**: `python "<skill_dir>/scripts/check_env.py"`

## Core Rules
1. **3Blue1Brown-First on Pure `#000000`**: Keep conceptual intuition, curves, phasors, circuits, fields, and interactive sliders in classic 3B1B style (`MathTex`, `corner_bg_rgb=[0,0,0]`, zero scatter dots/haze). Moods: `classic`, `ember`, `cyber`, `thermal` via `get_palette(mood)`.
2. **Connected Wide-Canvas, Zero Bullet/Numbered Lists & Steady Focus**: Never use bullet points, numbered lists (`1.`, `1)`, `•`, `Step 1:`), or slide-style enumerations in either on-screen explanations or narration — teach continuously through visual cause-and-effect and flowing prose. When ideas/steps are **connected**, keep related diagrams and prior steps together cleanly on the wide `16:9` frame (parked left, right, or top — compact so 5–10 linked steps coexist) using **`tuck_and_reveal(scene, existing, incoming)`** or **`flip_layout`**. For highlighting/focus, pick **ONE steady, non-pulsing mode** per moment — **either** (A) dim peers/background + steady soft shade (`cue_mark(..., peers=..., focus_mode="dim_shade")` / `spotlight_focus`), **or** (B) keep the background un-dimmed + steadily brighten & frame the active target (`cue_mark(..., focus_mode="bright_frame")`). **NEVER** use periodic 3–4s bright flashes, `Indicate`, `Flash`, `ShowPassingFlash`, `Circumscribe`, or pop-forward pulses! Never force unrelated clutter onto one canvas — use natural continuous carries (`carry_morph`, `carry_iris`, `carry_zoom_through`, `camera_glide`) when moving to a fresh idea.
3. **Continuous Carries**: Never use `FadeOut(*self.mobjects)` slide wipes. Carry surviving anchors via `carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, or `carry_bracket_swap`.
4. **Unhurried Teaching Pace, Measured GSAP Motion & Silent-Motion Visual Discovery Windows**: Slow, deliberate narration (`-6%` to `-12%` expressive `AR_EMOTION_PROSODY` for Arabic, `-11%` to `-14%` `EMOTION_PROSODY` for English), unhurried reveals (`0.9–1.4s`), **3–5 intentional Silent-Motion Discovery Windows (`silent_motion_beat`, `2.0–4.0s`) per chapter** where voice finishes cleanly while motion keeps unfolding over quiet `-25.5 dB` piano so viewers watch and deduce the insight, and generous **steady `2.0–8.0s` reading holds** (`0` accidental freezes `>= 8.0s`). **Never** inject fake periodic 3–4s flashes or light sweeps. Use `gsap_ease` (`expo.in`, `slow_mo`, `cubic_bezier`, `spring_rate`), `make_curve_tracer`, `stagger_play`, `flip_layout`, `make_interactive_slider`, and restrained `camera_glide` (no shake/drift).
5. **Living Path-Locked Physics & Zero Clip-Art**: Drive motion directly on true geometry via `make_path_flow`, `make_path_wave`, and `make_signal_packets` (always `clear_updaters()` before removing). Never use stock clip-art/confetti; keep text `>= 16pt`.
6. **Pen-Free Handwritten Derivations, Exam Solving & External Worked Examples (`lib/handwriting.py`)**: Keep 3B1B visuals for intuition, and switch to neat vectorized **`PlaypenSans.ttf`** (`show_pen=False`, proper `1`, serif `I`, dotted `j`) **only for derivations & worked examples** inside `ScrollingBlackboard` (`layout="top_pinned"|"split_right"|"custom"`, `columns=2`, `height=0.17–0.21`; keep `&`, `:`, raw `->`, and raw subscripts out of `write_line()` — use `write_math()`; set `hdr.set_z_index(15)` above the `layout="custom"` mask), synced token-by-token (`write_hand_synced`) and aligned on `=`. For university lectures, explicitly teach *how* to solve exam problem types step by step, verify slide errata transparently, and add Python-verified external worked problems. Frame results with `board.box_result` or `cue_mark(..., style="shade", hold=True)`.
7. **Bilingual Parity, Fully Diacritized Expressive Calm Arabic, Visual-First Summarized Math, Steady Sustained Cues & `<10%` 3D**: Drive EN + AR (or English visuals + Arabic voice via `THEORY_LANG=en` + `THEORY_VOICE_LANG=ar_fusha`) from one `narration.py` + `bi_text` + `make_header` codebase; hold steady, non-flashing `cue_mark(..., hold=True)` via `WordBoundary` sync (`dim_shade` OR `bright_frame`, zero flashing/scaling; `en-US-BrianMultilingualNeural` / `ar-KW-FahedNeural` with automatic Edge-TTS truncation & empty-WB guard). In Arabic narration, write **full accurate Arabic diacritics (التشكيل: `measure_tashkeel_ratio >= 0.55`, target `~0.80`)** with lively varied **`AR_EMOTION_PROSODY`** so speech is expressive and interactive, keep scientific terms exact, simplify surrounding prose, remove filler/stacked praise/poetic flair/literal EN→AR translationese, and use **zero raw digits or Latin words** (`LOW_ARABIC_TASHKEEL`, `AR_RAW_LATIN_OR_DIGIT`). **Never recite long bitstrings (`11011100111`), full matrix rows, long decimal lists, or repetitive multi-term arithmetic/log sums symbol-by-symbol aloud** (EN or AR): let the screen + steady `cue_mark` show the full expression while narration states only the opening 2–3 entries/first term or points directly to the highlighted result. Optional `<10%` 3D hero slot (`EdgeThreeDVoiceoverScene`) only when spatial depth earns it.
8. **Curiosity Arc, Payoff Hook, Explicit Symbol/Variable Definitions & Finale Map**: Open directly on a real-world problem/payoff (no upfront all-chapters dump). Advance `Question -> Naive Test -> Friction -> Intuition -> Formula` with varied emotion presets (`board`, `inquisitive`, `curious`, `skeptical`, `wonder`, `revelation`). **Never drop a letter, symbol, or variable (`k`, `n`, `r`, `C`, `D`, `G`, `H`, `p`, etc.) assuming the viewer already knows it**: on its very first appearance, explicitly explain **what it means in plain words AND its role** (chosen constant, input, output, matrix, probability, or derived value) both in narration and in a brief on-screen label (e.g., *"the letter `k` here is a fixed number we choose — the original data bits; `r` is the added parity bits"*), and add a quick 2–3 word reminder when recalling it in later chapters. Merge branches at the finale via `make_chapter_map`.
9. **Openverse Music, Real CC0 SFX, Quiet `-25.5 dB` Mastering & QA**: `--bloom 0.05`, bundled 12-cue Real CC0 SFX (`assets/sfx/` + `fetch_audio.py`, fewer SFX than beats, auto micro-varispeed), Openverse mood-matched documentary music (`--music-source openverse`, offline rhythmic `documentary` fallback, `CREDITS.txt` auto-generated & preserved with `--music`), vocal-pocket ducked quiet **`-25.5 dB`** (`~20 dB` below speech during silent windows, `release=650ms`), `-3.0 dBTP` ceiling (`alimiter=limit=0.68:level=false`), `--disable_caching` on every render, clean `review_scenes.py`, inspect `inspect_film.py` contact sheets, and pass `reviewer.md` (`0 critical, 0 major`).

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
6. **Final Master**: `python "<skill_dir>/scripts/build_video.py" --manifest scenes_manifest.json --langs en,ar_fusha --slug topic --master` (defaults: Openverse documentary music + `--music-db -25.5` + Real CC0 SFX + `--bloom 0.05`; opt-in `--voice-lang ar_fusha`, `--mood`, `--music-source openverse|documentary|piano|none`, `--music-query`, `--music`, `--4k`, `--shutter`).

## Studio Swarm (Default)
Use `swarm` unless asked for *"single-agent"* / *"fast"*: **`@director`**, **`@reviewer`**, **`@writer`** (use flagship reasoning model such as `Gemini Neon (XHigh)` for long diacritized Arabic scripts & exam-heavy math), and competing acts (**`@act1`–`@act3`** `<=15m`; **`@act1`–`@act2`** `>15m`) on flagship/capable models; **`@sound`**, optional **`@monitor`** on lighter model. `@writer` locks `writer/studio_contract.json`; acts isolate per-scene `actN/m_draft_sXX` & `m_1080p_sXX` dirs (prevents MiKTeX `.dvi` locks!) on 2D (`>=90%`), draft at `480p15`, pass 2-round roast; only winning scenes render at `1080p60` and `@sound` masters `final/` at `--music-db -25.5`. See [references/studio-swarm.md](./references/studio-swarm.md).

## Reference Map (Load On Demand)
- [reference.md](./reference.md) — `lib/` API, `spotlight_focus`, `tuck_and_reveal`, `ScrollingBlackboard`, CLI flags, `style.json`
- [references/studio-swarm.md](./references/studio-swarm.md) — 6-role roster, contract schema, choreography
- [references/onetake-craft.md](./references/onetake-craft.md) — Socratic inquiry, dense wide-canvas patterns, continuous carries
- [references/gsap-motion.md](./references/gsap-motion.md) — GSAP eases, curve tracers, staggers, FLIP, sliders
- [references/pen-and-chapter-map.md](./references/pen-and-chapter-map.md) — Neat handwritten derivations (`PlaypenSans`), payoff hook, finale map
- [reviewer.md](./reviewer.md) · [eval.md](./eval.md) — 8-dimension QA & pass thresholds
