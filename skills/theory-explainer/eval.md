# Visual & Audio QA Rubric

Every scene and final mastered film must clear all automated gates, static audits, continuity/cadence checks, and independent reviewer sign-off before shipping.

## 1. Automated Pre-Render & Forensic Gates

Run before rendering and after drafts / final mastering:

```powershell
python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
python "<skill_dir>/scripts/inspect_film.py" path/to/video.mp4 --out qa/scene_name --every 4.0
```

| Check | Pass Threshold | What Failure Means |
| :--- | :--- | :--- |
| **Static AST Audit (`review_scenes.py`)** | `0` errors (`0` warnings recommended) | Missing bilingual keys, `CUE_PARITY_MISMATCH`, `SLIDE_WIPE_RESET`, `TINY_FONT` (`< 16pt`), leaked glyphs, background scatter dots, unaligned flow, transient `hold=False`, uncleaned updaters, `VISIBLE_PEN_NIB`, `FLASH_PULSE_FOCUS`, `ENUMERATED_LIST`, `ENUMERATED_NARRATION`, `MONOTONE_LECTURE`, `FLAT_EMOTION_DELIVERY`, `AI_HYPE_PROSE`, `AR_FILLER_HYPE_PROSE`, `VERBOSE_MATH_RECITATION`, `LOW_ARABIC_TASHKEEL`, `AR_RAW_LATIN_OR_DIGIT`, or `UNEXPLAINED_SYMBOL_CONTRACT`. |
| **Smart Stillness (`FREEZE` vs `CALM`)** | `0.00s` accidental freezes (`>= 8.0s`); steady `2.0–8.0s` `CALM` reading holds are healthy and encouraged | Unmotivated dead screen (`>= 8.0s`). **NEVER** insert periodic 3–4s flashes, header glints, or `Indicate` pulses to artificially add motion! |
| **Continuity Oracle (`mean_carry`)** | `mean_carry >= 0.50` across cut boundaries; minimize `SLIDE_SWAP` | Beats replace each other instead of growing from a surviving anchor (`carry_morph`, `carry_iris`, `carry_zoom_through`). |
| **Cadence Contrast** | `uniform_cadence = False` (`cadence_ratio >= 2.5x` across `4+` beats) | Metronome equal-length beats; vary quick reveals with calm reading holds. |
| **Black Runs & Edge Clipping** | `0` black runs (`>= 0.35s`), `0` edge clipping runs | Blank transition gap or `MathTex`/cards touching frame border (`\|x\| > 6.4`, `\|y\| > 3.5`). |
| **Corner Canvas RGB** | `[0, 0, 0]` (`<= 3` per channel) | Unwanted grey wash or glowing haze clamping corners off pure black. |
| **3D / Blender Share** | `< 10%` of total runtime (per act AND final cut; only inside allocated `hero_3d_slot`) | Trim unallocated or excess 3D scenes back to crisp 2D vector geometry. |
| **Audio Loudness, Quiet Music, Ceiling, Credits & Beat-1** | `-24` to `-14 LUFS`, peak `<= -3.0 dBFS`, quiet `--music-db -25.5` (`~15–22 dB` below speech in pauses), `beat1_mean_db > -55 dB`, `0` silences `>= 1.5s`, `CREDITS.txt` if Openverse CC-BY | Hot clipping audio, intrusive music bed, silent Beat-1 Manim cache bug (`--disable_caching`), missing attribution file, or dead voice gap. |
| **Stream Spec (`ffprobe`)** | `h264`, `1920x1080` (or `3840x2160` w/ `--4k`), `60/1 fps`, `aac 48000 Hz stereo` | Mismatched segment frame rate or missing audio track. |

## 2. Independent Visual & Engineering Review (`reviewer.md`)

Inspect **`sheet_00.png`** (and `sheet_01.png` for long films) **instead of reading dozens of individual frames**. Zoom with `inspect_film.py --at <t>` only on tiles tagged `FREEZE`, `SWAP`, or `EDGE`, or suspected alignment bugs.

Before returning `VERDICT: PASS`, the independent reviewer confirms all checks in [reviewer.md](./reviewer.md):
- **Continuous Carries & Path-Locked Motion**: Zero slide-swap wipes inside scenes; `make_path_flow` / `make_path_wave` / `make_signal_packets` stay centered on geometry.
- **Anti-Clip-Art & Legibility**: No stock clip-art/confetti; every word/formula `>= 16pt` and still during reading windows.
- **Pure `#000000` Canvas & Earned Minimal Edge Accents**: Zero background scatter dots or colored fog behind text (`--bloom 0.05`).
- **3B1B-First, Zero Bullet/Numbered Lists, Unhurried Pacing & Pen-Free Handwritten Derivations**: Opening delivers real-world value without dumping all chapters upfront; **zero bullet points or numbered lists** (`1.`, `1)`, `•`, `Step 1:`) in slides or narration; **unhurried calm pace** dwelling cleanly on concepts (`-11%` to `-14%`, `post_wait=0.55s`, steady `2.0–8.0s` reading holds); core intuition stays 3Blue1Brown — keeping **connected** diagrams/prior steps neatly parked left, right, or top via `tuck_and_reveal` & steady focus (and transitioning naturally with smooth carries when moving to a fresh idea, never forcing unrelated clutter); **derivations & worked examples** use neat pen-free `PlaypenSans.ttf` (`lib/handwriting.py`, `show_pen=False`) inside `ScrollingBlackboard` (`columns=2` or upward scroll beneath a pinned diagram, `board.box_result` / steady `cue_mark(..., hold=True)`); finale merges branches via `make_chapter_map`; narration clears `MONOTONE_LECTURE`, `FLAT_EMOTION_DELIVERY`, `AI_HYPE_PROSE`, `AR_FILLER_HYPE_PROSE`, `VERBOSE_MATH_RECITATION`, `LOW_ARABIC_TASHKEEL`, `AR_RAW_LATIN_OR_DIGIT`, `ENUMERATED_LIST`, `ENUMERATED_NARRATION`, `FLASH_PULSE_FOCUS`, and `VISIBLE_PEN_NIB` (fully diacritized expressive Arabic on `ar-KW-FahedNeural`, `tashkeel >= 0.55`, exact scientific terms, zero filler/poetic flair/literal EN→AR translationese, visual-first summarized math, and 3–5 intentional `silent_motion_beat` discovery windows per chapter).
- **Steady Non-Flashing Topic-Locked Focus, Explicit Symbol Definitions & Math Accuracy**: Every letter/symbol/variable (`k`, `n`, `r`, `C`, `D`, `G`, `H`, etc.) is explicitly explained on its very first appearance (plain meaning + role: chosen constant, input, output, matrix, probability, or derived value) both spoken and labeled on screen, with brief reminders on later callbacks (zero `[MAJOR] UNEXPLAINED_SYMBOL`); every focus cue uses **either** Mode A (`dim_shade`: dim peers + steady borderless soft shade) **or** Mode B (`bright_frame`: un-dimmed background + steady frame/optional steady brighten), with **zero periodic 3–4s flashes or pop-forward pulses**; signs, subscripts, and EN/AR parity are exact with `0` `[CRITICAL]` / `[MAJOR]` defects.
