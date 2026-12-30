# Changelog

All notable versions of **Theory Explainer** are preserved as annotated Git tags and [GitHub Releases](https://github.com/FadhlAlsabar/theory_explainer/releases).

## [v2.2.0] — 2026-12-30
### Added
- **Openverse Documentary Music Library (`lib/openverse.py`, `scripts/fetch_audio.py`)**: Stdlib-only Openverse client with vetted mood-matched CC0/CC-BY cinematic documentary catalog (`classic`, `ember`, `cyber`, `thermal`), 7-day cached live API search, optional OAuth2 app registration (`register`), atomic `ffprobe`-verified downloads, and auto-generated `audio_credits.json` + `CREDITS.txt`.
- **Bundled 12-Cue Real CC0 SFX Pack (`assets/sfx/`)**: Studio-cleaned `48 kHz` stereo recordings sourced from Freesound CC0 (`whoosh`, `swell`, `chalk`, `scribble`, `tick`, `click_soft`, `chime`, `spark`, `pop`, `pulse_hit`, `noise_burst`, `page_turn`) with `manifest.json` provenance (`~1.59 MB` total, zero clipping).
- **Rhythmic Documentary Fallback Score (`generate_documentary_score`)**: Mood-tailored 16-bar seamless crossfaded ambient-pulse loop (warm evolving pads, muted pulse kick, brushed shaker, sub-bass root, and keys motif) used automatically when offline.
- **Expressive Fully Diacritized Arabic Voice (`lib/tts.py`)**: Switched default Arabic voice to `ar-KW-FahedNeural`, added 14-preset `AR_EMOTION_PROSODY` tuned for natural expressive delivery, `measure_tashkeel_ratio()` diacritics density checker (`>= 0.55` floor, `~0.80` target), and automatic Edge-TTS truncation & empty-`WordBoundary` guards inside `synthesize_cached_voiceover()`.
- **Split Visual / Voice Language Mode (`lib/stage.py`, `scripts/build_video.py`)**: Added `get_theory_voice_lang()`, `THEORY_VOICE_LANG`, and `--voice-lang` (e.g. `THEORY_LANG=en` + `--voice-lang ar_fusha`) so English visuals can pair cleanly with Arabic voiceover and `WordBoundary` cues.
- **Silent-Motion Visual Discovery Windows (`lib/motion.py`)**: Added `silent_motion_beat()` for 3–5 intentional `2.0–4.0s` windows per chapter where narration finishes cleanly while meaningful motion continues unfolding over quiet `-25.5 dB` music.
- **Explicit First-Appearance Symbol & Variable Definitions**: Codified mandatory plain-meaning + role explanations (chosen constant, input, output, matrix, probability, derived) for every letter/symbol/variable (`k`, `n`, `r`, `C`, `D`, `G`, `H`, etc.) on first appearance across all docs, extended `studio_contract.json` `symbol_table` with `role` and `first_beat`, added `[MAJOR] UNEXPLAINED_SYMBOL` in `reviewer.md`, and implemented `audit_contract_symbols()` (`UNEXPLAINED_SYMBOL_CONTRACT`) in `review_scenes.py`.
### Changed
- **Quiet Vocal-Pocket Sidechain Mastering (`build_master_audio_filter`)**: Shared mastering chain across `master_film.py`, `build_video.py`, and `lib/audio.py` with `-2.8 dB @ 2.4 kHz` music carve, smooth `threshold=0.018:ratio=3.4:attack=25:release=650` ducking, quiet **`-25.5 dB`** default music level, sibling `CREDITS.txt` & `audio_credits.json` preservation when using `--music`, O(1) RAM `-stream_loop -1` looping, and `alimiter=limit=0.68:level=false` for strict `<= -3.0 dBTP` AAC headroom.
- **Auto Micro-Varispeed (`play_sfx(..., varispeed="auto")`)**: Deterministic per-cue pitch/speed rotation (`-2.5%..+3.0%`) prevents repetitive foley without requiring manual arguments.
- **Upgraded Static Audits & Pedagogical Rules (`scripts/review_scenes.py`, Docs)**: Enforced diacritic-stripped `AR_FILLER_HYPE_PROSE`, `VERBOSE_MATH_RECITATION` (visual-first summarized math & bitstring narration), `LOW_ARABIC_TASHKEEL`, `AR_RAW_LATIN_OR_DIGIT`, `UNEXPLAINED_SYMBOL_CONTRACT`, `FLASH_PULSE_FOCUS`, `ENUMERATED_LIST`, and `ENUMERATED_NARRATION`; codified zero bullet/numbered lists, steady non-flashing focus modes (`dim_shade` OR `bright_frame`), step-by-step exam problem solving, and Python-verified external worked examples.

## [v2.0.0] — 2026-12-26
### Added
- **Connected Wide-Canvas & Dim-and-Spotlight (`lib/motion.py`)**: `spotlight_focus` (dims sibling connected diagrams while preserving hollow shapes & translucency) and `tuck_and_reveal` (`MoveToTarget`-based lift/shrink/dim so 5–10 related steps coexist cleanly without slide wipes).
- **Pen-Free Handwritten Derivations & Worked Examples Only (`lib/handwriting.py`)**: Vectorized **`PlaypenSans.ttf`** strokes (`show_pen=False`, proper handwritten `1`, upright serif `I`, dotted lowercase `i`/`j`) inside a 2-column `ScrollingBlackboard` (`columns=2`), aligned on `=` and synced token-by-token via Edge-TTS `WordBoundary`.
- **Showcase Video & README Assets (`docs/`)**: Complete `51s` narrated all-details overview video (`720p30` MP4), animated `preview.gif`, and 3 crisp preview stills (`hero_preview.png`, `pipeline_preview.png`, `install_preview.png`).
- **Windows Apostrophe Manifest Fix (`lib/stage.py`)**: Idempotent `@staticmethod` patch for ManimCE 0.22.1 concat manifests on Windows user paths containing `'`.
### Changed
- **Token-Lean Docs & Cleaned Assets**: Trimmed `SKILL.md` from `83` lines (`10.7 KB`) to `58` lines (`6.6 KB`, ~39% smaller), removed unused fonts and raw photo cutouts, keeping only `PlaypenSans.ttf` and pre-baked `fallback_strokes.json`.
- **Selective Connected Layout Rule**: Keep linked diagrams/steps neatly parked left, right, or top; use natural 3Blue1Brown animations and continuous carries whenever transitioning to a fresh idea.
- **Standalone Vector Builder (`scripts/build_hand_vectors.py`)**: Runs cleanly without requiring `hand.json`.

## [v1.4.0] — 2026-12-25
### Added
- Pen-on-blackboard derivations (`lib/pen.py`), 3Blue1Brown translucent shading instead of pointing arrows, payoff-first opening hook, finale synthesis map (`make_chapter_map`), calm `en-US-BrianMultilingualNeural` English narration, `AI_HYPE_PROSE` audit guard, and autonomous `<10%` 3D discretion (`91dbda6`, `be68122`, `7df8541`).

## [v1.3.0] — 2026-12-16 to 2026-12-19
### Added
- Curiosity-driven Socratic storytelling, visual questioning, and varied voice prosody presets (`1cdbba7`).
- GSAP-inspired 3B1B motion engine: `expo.in` curve tracers, `slow_mo`, `cubic_bezier`, `stagger_play`, `flip_layout`, and interactive `ValueTracker` sliders (`5911a13`).
- Mandatory language confirmation gate (Arabic, English, or Both) before starting (`e678a99`).

## [v1.2.0] — 2026-12-15
### Added
- One-take continuous carry craft (`carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `carry_bracket_swap`), 8 Hz continuity oracle (`inspect_film.py`), and reference video deconstructor (`analyze_ref.py`) (`9e57dd3`).
- Default 6-role 2D-first Studio Swarm (`@director`, `@writer`, `@reviewer`, `@sound` + competing `@act1`–`@act3`) with tiered models and bounded 2-round roast (`27eb490`, `e49ff49`).

## [v1.1.0] — 2026-12-13
### Added
- Path-locked living physics (`make_path_flow`, `make_path_wave`, `make_signal_packets`), sustained `WordBoundary` `cue_mark`, 8-dimension reviewer loop, and restrained pure `#000000` obsidian look (`c632f25`).

## [v1.0.0] — 2026-12-12
### Added
- Initial bilingual (`EN` + `Arabic Fusha`) ManimCE motion-graphics skill with free Edge-TTS synthesis, mastering pipeline, and optional `<10%` Blender 3D cap (`c057747`–`be2f2d3`).
