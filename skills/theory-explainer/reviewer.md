# Independent Video Reviewer & Fix-Loop Guide

Every `theory-explainer` film must pass an **independent quality review** before final sign-off—catch geometry drift, slide-swap wipes, illegible text, broken formulas, stale highlights, and sync mistakes *while fixes are fast*, before full `1080p60`/`4K` rendering.

## 1. Two-Tier Review Architecture

1. **Automated Pre-Review Auditor (`scripts/review_scenes.py`)**:
   ```powershell
   python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
   ```
   Fix **all `[ERROR]` findings** and inspect every `[WARN]` (`SLIDE_WIPE_RESET`, `TINY_FONT`, `RAW_MATH_IN_TEXT`, `UNALIGNED_FLOW_PRIMITIVE`, `TRANSIENT_CUE`, `UNCLEANED_DECIMAL_UPDATER`).

2. **Independent Visual, Continuity & Math Reviewer Pass**:
   After draft renders + `inspect_film.py` (and once more on the final mastered cut), hand the reviewer:
   - Source prompt / derivation notes (equations, scope, stopping boundary)
   - `narration.py` and scene files (`s[0-9][0-9]_*.py`)
   - `qa/<scene>/report.txt` + `qa/<scene>/sheet_00.png` (and `--at <t>` zooms on any `FREEZE`/`SWAP`/`EDGE` tile)

## 2. The 8-Dimension Forensic Review Rubric

### Dimension 1 — Continuous Carries & Anchor Handoffs
- **Check**: Inside every scene, does every transition carry a surviving element (`carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `carry_bracket_swap`) with `SLIDE_SWAP` boundaries absent (`mean_carry >= 0.50`)? Across modular scenes, do closing/opening anchors hand off cleanly?
- **Bug Fix**: Replace `FadeOut(*self.mobjects)` slide wipes with a surviving anchor transform or camera zoom.

### Dimension 2 — Path & Flow Alignment (Strict Geometry Lock)
- **Check**: Do `make_path_flow`, `make_path_wave`, and `make_signal_packets` stay strictly centered along their exact wire/curve/90°-elbow geometry, with `clear_updaters()` called before removal?

### Dimension 3 — Unhurried Pacing, Steady Reading Holds & Anti-Clip-Art
- **Check**: Does the lesson move at a calm, unhurried teaching pace (dwelling on dense equations with steady `2.0–8.0s` reading holds, `FREEZE_total = 0s` for `>= 8.0s`), with **3–5 intentional Silent-Motion Visual Discovery Windows (`silent_motion_beat`, `2.0–4.0s`) per chapter** where narration finishes and living animation continues over quiet music so viewers deduce the pattern, and restrained 3B1B camera moves (zero shake, zero metronome alternating pans)?
- **Check**: Reject any periodic 3–4s light flashes, header-bar anti-freeze glints, `Indicate` pop-forward pulses, `ShowPassingFlash`, or `Circumscribe` bursts as `[MAJOR] FLASH_PULSE_FOCUS`.
- **Check**: **Zero** stock clip-art vocabulary (gears, coins, keys, film strips, confetti bursts) substituting for the actual subject diagram.

### Dimension 4 — Mathematical, Physical, Curiosity, No-Lists & Voice Accuracy
- **Check**: Compare every `MathTex` formula, index, sign, conjugate (`*`), matrix entry, unit, and diagram label against source material and spoken narration.
- **Check**: Reject any letter, symbol, or variable (`k`, `n`, `r`, `C`, `D`, `G`, `H`, `p`, etc.) introduced without explicitly explaining **its plain meaning AND role** (chosen constant, input, output, matrix, probability, or derived value) both in narration and on screen at its first appearance as **`[MAJOR] UNEXPLAINED_SYMBOL`**. Check that later chapter callbacks include a brief 2–3 word reminder.
- **Check**: Reject bulleted or numbered lists (`1.`, `1)`, `•`, `Step 1:`, checklist-style *"first... second... third..."* narration) in explanations — concepts must flow continuously through visuals and connected prose (`ENUMERATED_LIST`, `ENUMERATED_NARRATION`).
- **Check**: Reject robotic or hyped lecturing: verify the opening delivers a smooth **real-world payoff hook** (no upfront all-chapters overview dump), visuals stage a question/naive test before equations appear, core intuition stays **3Blue1Brown-first** on a balanced `#000000` canvas — keeping **connected** diagrams/steps neatly parked left, right, or top via `tuck_and_reveal` and steady focus while transitioning naturally with smooth 3B1B carries when ideas shift (never forcing unrelated clutter onto one screen) — **derivations & worked examples only** write step-by-step using neat **pen-free `PlaypenSans.ttf` handwriting (`lib/handwriting.py`, `show_pen=False`)** inside **`ScrollingBlackboard`** (`columns=2` or upward scroll beneath a pinned diagram; token-by-token `write_hand_synced`, `board.box_result`, steady `cue_mark(..., hold=True)`), the **finale** merges branches via `make_chapter_map`, and prose clears `MONOTONE_LECTURE`, `FLAT_EMOTION_DELIVERY`, `AI_HYPE_PROSE`, `AR_FILLER_HYPE_PROSE`, `VERBOSE_MATH_RECITATION`, `LOW_ARABIC_TASHKEEL`, `AR_RAW_LATIN_OR_DIGIT`, and `VISIBLE_PEN_NIB` (calm unhurried `en-US-BrianMultilingualNeural` / fully diacritized expressive `ar-KW-FahedNeural`). Also verify PlaypenSans `write_line()` contains no dropped `&`/`:` or raw `->`/subscripts and `ScrollingBlackboard(layout="custom")` keeps headers at `z_index=15`.

### Dimension 5 — Steady Non-Flashing Topic-Locked Focus & Legibility
- **Check**: Does every focus cue pick **strictly ONE steady mode** — **either** Mode A (dimmed peers/background + steady borderless soft shade, `focus_mode="dim_shade"`) **or** Mode B (un-dimmed background + steady highlight frame / optional steady brighten, `focus_mode="bright_frame"`) — staying completely steady with **zero** periodic bright light popping out or stepping forward? Is every text/equation `>= 16pt`, completely still during reading holds, with `buff >= 0.25` padding and `EDGE CLIPPING RUNS: none`?

### Dimension 6 — Pure `#000000` Canvas & Restrained Lighting
- **Check**: `corner_bg_rgb = [0, 0, 0]`, **zero** background dots/motes or colored glow glare (`--bloom 0.05`), and any edge/bottom accent strictly opt-in and earned.

### Dimension 7 — Bilingual Purity & Scope Completeness
- **Check**: Zero Arabic glyphs in `THEORY_LANG=en` (`bi_text` / `make_header`; note English-visuals + Arabic-voice mode `THEORY_LANG=en`, `THEORY_VOICE_LANG=ar_fusha` is valid when requested!), valid `CUE_PARITY_MISMATCH` pass between EN & AR, and complete coverage up to any requested boundary. In Arabic narration (`ar-KW-FahedNeural`), verify **full accurate tashkeel (`>= 0.55` floor, `~0.80` target)**, zero raw digits/Latin words, exact scientific terms preserved while surrounding prose is simple/calm/filler-free (linted on diacritic-stripped text!), and transparent clarification of any source slide typos plus Python-verified external worked examples. In both EN and AR, reject symbol-by-symbol recitation of long bitstrings, full matrix rows, long decimal lists, or repetitive multi-term arithmetic expansions (`VERBOSE_MATH_RECITATION`).

### Dimension 8 — Audio, Sound Restraint & Stream Telemetry
- **Check**: `BEAT1 AUDIO > -55 dB`, `AUDIO I` within `-24..-14 LUFS`, peak `<= -3.0 dBFS`, quiet background music (`--music-db -25.5` default, `~15–22 dB` quieter than speech in pauses), `SILENCES = none`, fewer SFX than beats (no robotic lockstep ticks; Real CC0 SFX preferred with auto varispeed), Openverse `CREDITS.txt` + `audio_credits.json` present whenever CC-BY music/SFX are used, `3D < 10%` enforced on the final cut (only inside allocated `hero_3d_slot`), `1920x1080` (or `3840x2160` w/ `--4k`) `@ 60 fps`, `aac 48000 Hz stereo`.

## 3. Defect Output Format & Mandatory Fix-Loop

```text
[CRITICAL | MAJOR | MINOR] <scene_file>:<line> (@ ~<timestamp>s) — <CATEGORY>
  Observed: <what the rendered contact sheet / report / formula actually shows>
  Fix:      <exact code/narration/layout correction needed>
```

**Shipping Rule**: `0` `[CRITICAL]` and `0` `[MAJOR]` defects allowed (`VERDICT: PASS (0 critical, 0 major)`). Re-run `review_scenes.py`, re-render touched scenes (`--disable_caching`), and re-inspect `inspect_film.py` contact sheets until clean. In Studio Swarm mode, acts have a **2-round roast cap** (polish `[MINOR]` notes within the 2 rounds; `[CRITICAL]` always blocks shipping even beyond 2 rounds).
