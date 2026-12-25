# Changelog

All notable versions of **Theory Explainer** are preserved as annotated Git tags and [GitHub Releases](https://github.com/FadhlAlsabar/theory_explainer/releases).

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
