# Theory Explainer Reference

Everything needed to author continuous-take, physically alive bilingual scenes in one file pass.

## 1. Motion, Curves & Camera (`lib/motion.py`)

Import from `lib` (add `<skill_dir>` to `sys.path`, then `from lib import ...`):

| Helper | Purpose |
| :--- | :--- |
| `snap_expo_out(t)` / `whip_expo_in_out(t)` / `ease_out_cubic(t)` | Measured curves (`snap_expo_out` hits `t80 ~= 0.23` for snappy arrivals; `whip_expo_in_out` drives camera glides and morphs). |
| `gsap_ease(spec)` / `expo_in` / `slow_mo` / `cubic_bezier` / `remap` | GSAP-compatible easing vocabulary (`"expo.in"` x-axis creep -> exponential takeoff, `"power1..4.inOut"`, `"slow(0.5, 0.7)"`, `"back.out"`, `"elastic.out"`, `"cubic-bezier(...)"`) + `mapRange` utility. |
| `make_curve_tracer(...)` / `play_curve_trace(...)` | Reactive 3B1B curve + glowing dot + optional drop lines & tangent vector; animate with `ease="expo.in"` for slow start into steep takeoff (call `tracer["cleanup"]()`). |
| `animate_along_path(...)` / `draw_stroke_segment(...)` | Glide/auto-rotate along any curve tangent (`MotionPath`), or animate a traveling/progressive stroke slice (`DrawSVG`). |
| `stagger_play(...)` / `flip_layout(...)` / `make_interactive_slider(...)` | Center/edge/index staggers, surviving-object FLIP layout morphs, and `#000000` interactive `ValueTracker` sliders (call `slider["cleanup"]()`). |
| `spring_rate(stiffness=180.0, damping=18.0)` | Normalized damped harmonic spring curve returning `0 -> 1` with natural physical settle. |
| `carry_morph(scene, src, dst, run_time=0.85, fade_out_others=None)` | Morphs surviving `src` directly into `dst` (zero fade-to-black swap). |
| `carry_iris(scene, anchor, next_group, run_time=0.95, keep_anchor=False)` | Grows `next_group` outward from `anchor`'s center (`GrowFromPoint` + `snap_expo_out`). |
| `carry_zoom_through(scene, target, next_group, zoom_scale=0.16, run_time=1.05)` | Pushes `MovingCameraScene` into `target`, swaps into `next_group`, and settles frame cleanly. |
| `carry_gather_seal(scene, cast_group, final_mobj, run_time=1.0)` | Collapses active diagram elements cleanly into the concluding law/badge. |
| `carry_bracket_swap(scene, left_br, right_br, old_expr, new_expr)` | Holds parentheses/brackets anchored while swapping interior expressions. |
| `spotlight_focus(scene, active, peers, dim_opacity=0.22)` | **Steady Focus Mode A** for **connected** diagrams/steps parked left, right, or top on one wide canvas: smoothly dims `peers` (preserving hollow shapes) while holding `active` steadily readable (`scale_focus=1.0`, zero flash or pop-forward jump). |
| `tuck_and_reveal(scene, existing, incoming, tuck_shift=UP*1.4, tuck_scale=0.82, tuck_opacity=0.32)` | Lifts/shrinks/dims *related* prior blocks upward or aside while revealing the next step cleanly in the freed space (pairs with natural carries when topics shift). |
| `camera_glide(scene, target_pos, width=None, run_time=0.95)` / `camera_snap_to(scene, mobj, pad=1.35)` | Restrained 3B1B camera moves (**zero** shake, **zero** float, **zero** metronome oscillation). |

## 2. Studio Stage Library (`lib/stage.py`)

| Helper | Purpose |
| :--- | :--- |
| `configure_stage(scene, default_lang="en", voice_lang=None, mood=None, custom_sfx_dir=None, sfx_mode=None, bottom_wave=False, project_dir=None)` | Sets pure `#000000` canvas, loads bundled 12-cue Real CC0 SFX (`sfx_mode="real"` default or `"synth"`, overridden by `custom_sfx_dir`), binds `en-human` / `ar-fusha` via `voice_lang` or `THEORY_VOICE_LANG` (supports English visuals + Arabic voice!), pins shared `voiceovers/`, and stores `scene._stage_palette`. |
| `get_theory_lang()` / `get_theory_voice_lang()` | Reads `THEORY_LANG` (visuals) and optional `THEORY_VOICE_LANG` (audio override; defaults to `THEORY_LANG`). |
| `AR_EMOTION_PROSODY` / `measure_tashkeel_ratio(text)` / `EdgeThreeDVoiceoverScene` | Expressive 14-preset prosody tuned for fully diacritized `ar-KW-FahedNeural`, diacritics density checker (`>= 0.55` floor, `~0.80` target), and 3D hero scene mixin. |
| `silent_motion_beat(scene, *animations, run_time=2.8, settle_wait=0.35)` | Intentional Silent-Motion Visual Discovery Window (`2.0–4.0s`) after voice finishes so viewers watch motion unfold over quiet `-25.5 dB` piano and deduce the insight. |
| `get_palette(mood=None)` / `OBSIDIAN_MOODS` | Returns pure `#000000` background + cohesive accent tokens for `"classic"`, `"ember"`, `"cyber"`, or `"thermal"`. |
| `make_path_flow(path_mobj, ...)` / `make_path_wave(path_mobj, ...)` / `make_signal_packets(path_mobj, ...)` | Physical carriers, standing/traveling normal waves, and packet pulses locked strictly onto the target path geometry (always `clear_updaters()` before removing). |
| `speak(scene, scripts, key, emotion=None, post_wait=0.55)` | Plays `scripts[key][voice_lang]` with `AR_EMOTION_PROSODY` (`-6%` to `-12%` lively diacritized Arabic) or `EMOTION_PROSODY` (`-11%` to `-14%` calm English; defaults `en-US-BrianMultilingualNeural` / `ar-KW-FahedNeural`, built-in Edge-TTS truncation & empty-WB guard) & `WordBoundary` sync. |
| `cue_mark(scene, tracker, cues, mobj, style="shade", hold=True, focus_mode=None, peers=None, brighten=False, ...)` / `cue_focus` / `release_focus` | Locks a **steady, non-flashing** visual highlight onto explained symbols across full spoken duration (zero `Indicate` / `ShowPassingFlash` / pop-forward pulses). Choose **strictly one mode**: `focus_mode="dim_shade"` (auto with `peers`: dim background/peers + steady borderless soft shade) OR `focus_mode="bright_frame"` (background un-dimmed + steady frame, optional steady `brighten=True`). |
| `is_en()` / `bi_text(ar_str, en_str)` / `make_header(numeral, ar_title, en_title)` | Single-codebase bilingual text router (`Text` in EN, Pango RTL `MarkupText` in AR) so English renders never leak Arabic glyphs. |
| `make_card(...)` / `make_glow_sprite(...)` / `make_axes(...)` / `make_bottom_wave(...)` | Restrained obsidian card (`0.055` fill), dithered Gaussian bloom PNG (`<= 0.28` opacity), thin axes (`~15%` tip headroom), and optional edge wave. |
| `play_sfx(scene, name, gain_db=0.0, varispeed="auto")` | Plays any of the 12 Real CC0 SFX cues (`pop`, `whoosh`, `tick`, `chime`, `chalk`, `noise_burst`, `swell`, `pulse_hit`, `click_soft`, `scribble`, `spark`, `page_turn`) or extra WAVs in `custom_sfx_dir`; `"auto"` rotates deterministic micro-varispeed (`-2.5%..+3.0%`) per cue to break robotic repetition. |
| `safe_math(...)` / `fit_to_safe_frame(...)` / `make_arabic_text(...)` / `make_rtl_eq_row(...)` | Safe `MathTex` + `substrings_to_isolate`, `16:9` safe-box clamp (`\|x\|<=6.4`, `\|y\|<=3.5`), and Pango RTL helpers. |

## 3. Sustained Topic-Locked Highlighting Pattern

```python
eq = MathTex("V", "=", "I", r"\cdot", "Z", font_size=54)
with speak(self, SCRIPTS, "ohms_law") as tr:
    # Mode A (steady dim + soft shade, zero flashing/pop-forward):
    cue_mark(self, tr, {"en": ["voltage"], "ar_fusha": ["الفولتية", "الجهد"]}, eq[0], peers=[eq[2], eq[4]], focus_mode="dim_shade", color=CYAN, fallback_frac=0.12)
    # Or Mode B (un-dimmed background + steady highlight frame):
    cue_mark(self, tr, {"en": ["current"], "ar_fusha": ["التيار"]}, eq[2], focus_mode="bright_frame", brighten=True, color=GOLD, fallback_frac=0.55)
```

## 4. Audit, Reference Analysis & Mastering CLIs

- **Pre-Render AST Audit (`review_scenes.py`)**: Checks `SCRIPTS` completeness, raw LaTeX in TTS, `SLIDE_WIPE_RESET`, `TINY_FONT` (`<16pt`), `CUE_PARITY_MISMATCH`, banned scatter dots/glow washes, unaligned `make_flow_dots`, transient `hold=False`, `DecimalNumber` cleanup, raw math in `Text`, `VISIBLE_PEN_NIB` (`show_pen=True` / `make_pen_nib`), `FLASH_PULSE_FOCUS` (`Indicate`/`Flash`/`ShowPassingFlash`/`Circumscribe`/`Wiggle`), `ENUMERATED_LIST` (`1.`, `1)`, `•`, `Step 1:`), `ENUMERATED_NARRATION`, `MONOTONE_LECTURE` (0 curiosity questions), `FLAT_EMOTION_DELIVERY` (single-emotion prose), `AI_HYPE_PROSE`, `AR_FILLER_HYPE_PROSE` (checked on diacritic-stripped Arabic!), `VERBOSE_MATH_RECITATION`, `LOW_ARABIC_TASHKEEL` (`< 0.55` diacritics density), `AR_RAW_LATIN_OR_DIGIT` (raw digits/Latin words in Arabic TTS), and `UNEXPLAINED_SYMBOL_CONTRACT` (missing/empty `symbol_table`, missing plain meaning, or invalid `first_beat` in `writer/studio_contract.json`).
- **Reference Deconstructor (`analyze_ref.py`)**: `python "<skill_dir>/scripts/analyze_ref.py" ref.mp4 --out ana/` (supports YouTube URLs if `yt-dlp` is installed; extracts stillness %, cut cadence ratio, motion percentiles, top accent hexes, and `ref_sheet_00.png`).
- **Openverse Audio Library & Real CC0 SFX (`lib/openverse.py`, `scripts/fetch_audio.py`)**:
  - `python "<skill_dir>/scripts/fetch_audio.py" music --mood classic --out sound/` — fetches mood-matched CC0/CC-BY documentary music (vetted direct-CDN catalog, zero anonymous search quota cost), builds seamless `music_bed.wav`, and writes `audio_credits.json` + `CREDITS.txt`.
  - `python "<skill_dir>/scripts/fetch_audio.py" sfx --query "relay switch click" --name relay_click --out sound/sfx/` — searches Freesound CC0 via Openverse (7-day cache; set `OPENVERSE_CLIENT_ID`/`OPENVERSE_CLIENT_SECRET` via `register` for 10k/day searches) and studio-cleans to `48 kHz` stereo WAV.
  - `python "<skill_dir>/scripts/fetch_audio.py" pack --out sound/sfx/` — copies all 12 bundled Real CC0 SFX WAVs + `manifest.json` + credits into a project.
- **Build & Master Flags (`build_video.py` / `master_film.py`)**:
  - Defaults: `1080p60`, `--bloom 0.05`, Openverse documentary music (`--music-source openverse`, `--mood classic`, quiet **`--music-db -25.5`**, offline rhythmic `documentary` fallback), vocal-pocket carve (`-2.8 dB @ 2.4 kHz`), `-3.0 dBTP` ceiling (`alimiter=limit=0.68:level=false`), auto-written `CREDITS.txt` + `audio_credits.json` (also preserved when `--music` points next to existing `CREDITS.txt`).
  - Opt-in overrides: `--voice-lang ar_fusha` (English visuals + Arabic voice), `--mood classic|ember|cyber|thermal`, `--music-source openverse|documentary|piano|none`, `--music-query "..."`, `--music path/to/track.mp3`, `--4k` (`3840x2160`), `--shutter` (2-frame weighted motion blur).

## 5. Pen-Free Handwritten Derivations (`lib/handwriting.py`) & Chapter Map Bookends (`lib/pen.py`)

Use **3Blue1Brown style** for core explanations/intuition; reserve `lib/handwriting.py` strictly for **derivations and worked numerical examples**:

| Helper | Purpose |
| :--- | :--- |
| `load_user_hand(...)` / `resolve_user_hand_dir(...)` | Loads pre-baked `PlaypenSans.ttf` centerline strokes (`fallback_strokes.json`, proper handwritten `1`, upright serif `I`, dotted `j`; override via `style.json["hand_dir"]`). |
| `make_hand_text(text, height=0.19, ...)` | Neat compact blackboard handwriting with `{cyan}...{/}`, `{gold}...{/}`, `{mint}...{/}`, `{coral}...{/}`, `{violet}...{/}` tags and inline `$...$` math. |
| `make_hand_math(expr, height=0.21, ...)` | Compact LaTeX-subset handwritten math (`\frac`, `\sqrt`, `\sum`, `\int`, `\begin{bmatrix}`, `\parallel`, `\angle`, primes, Greek, `°`) aligned with `._eq_x` and ordered `._hand_tokens`. |
| `write_hand(scene, mob, ...)` / `write_hand_synced(scene, tr, mob, token_cues)` | Pure stroke-by-stroke writing **without a pen icon (`show_pen=False`)**, synced token-by-token (`I`, `=`, `V`, `frac_bar`, `R`) to Edge-TTS `WordBoundary`. |
| `ScrollingBlackboard(scene, layout="top_pinned"\|"split_right"\|"custom"\|"full", columns=1\|2, pinned_mob=...)` | Pure `#000000` draft board beneath a black occlusion curtain (`z_index=10` — call `hdr.set_z_index(15)` on headers above `layout="custom"`) + divider; keep `&`, `:`, raw `->`, and raw subscripts out of `write_line()` (use `write_math()`). `columns=2` keeps ALL steps visible before scrolling (`write_line`, `write_math`, `next_column`, `scroll_up`, `box_result`, `underline`, `clear_board`). |
| `make_sketch_line` / `box` / `circle` / `underline` | Deterministic Rough.js-style hand-drawn geometry on `#000000` (seeded wobble, optional double-stroke). |
| `pen_draw(scene, mobj, show_pen=False)` / `pen_derive_steps(...)` | Legacy stroke-by-stroke reveal for general `MathTex`/sketches (`show_pen=False` default). |
| `make_chapter_map(...)` / `zoom_back_to_chapter_map` | **Finale connected synthesis map**: open smoothly with a real-world payoff hook, then zoom out at the end to merge every branch and recap the core concept simply. |

## 6. User Customization (`~/.config/theory-explainer/style.json`)

```json
{
  "bg_color": "#000000",
  "mood": "classic",
  "bottom_wave": false,
  "wave_color": "#64748B",
  "custom_sfx_dir": "",
  "sfx_mode": "real",
  "music_source": "openverse",
  "voice_en": "en-human",
  "voice_ar": "ar-fusha",
  "bloom_opacity": 0.05,
  "music_db": -25.5
}
```
