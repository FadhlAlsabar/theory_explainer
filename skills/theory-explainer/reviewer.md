# Independent Video Reviewer & Fix-Loop Guide

Every `theory-explainer` film must pass an **independent, zero-bias quality review** before final sign-off—catch geometry drift, broken formulas, stale highlights, static diagrams, and sync mistakes *while fixes are fast*, not after a full 1080p60 render.

## 1. Two-Tier Review Architecture

1. **Automated Pre-Review Auditor (`scripts/review_scenes.py`)**:
   Run before draft renders and after every edit batch:
   ```powershell
   python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
   ```
   Fix **all `[ERROR]` findings** (and inspect every `[WARN]`, such as legacy `make_flow_dots`, `hold=False`, uncleaned `DecimalNumber` updaters, or raw math inside `Text(...)`).

2. **Independent Visual, Physics & Math Reviewer Pass**:
   After draft renders (`inspect_film.py`)—and once more on the final mastered film—run an independent review using a fresh subagent (`invoke_subagent`) or an explicit reviewer checklist pass.
   Provide the reviewer with:
   - The original source material / prompt requirements (equations, scope, stopping page/section)
   - `narration.py` and scene files (`s[0-9][0-9]_*.py`)
   - `qa/<scene>/report.txt` + `qa/<scene>/sheet_00.png` (and `sheet_01.png` / zoomed `--at <t>` frames for any suspected alignment issue)

## 2. The 7-Dimension Forensic Review Rubric

### Dimension 1 — Path & Flow Alignment (Strict Geometry Lock)
Inspect every moving particle, wave, signal packet, pointer arrow, and bracket in contact sheets (zoom with `--at <t>` if any dot looks suspect):
- **Check**: Do current/electron/fluid particles (`make_path_flow`), traveling/standing waves (`make_path_wave`), and signal packets (`make_signal_packets`) stay strictly **on top of** their target wire, curve, or L-channel centerline?
- **Common Bugs**:
  - Dots interpolated linearly between 2 points cut across curved/L-shaped wires instead of following bends. -> Replace with `make_path_flow(wire_mobj)` or `make_signal_packets(channel_mobj)`.
  - Flow direction reversed vs arrow / power sign ($P > 0$ flowing backward). -> Flip `reverse=True/False` to match physical direction.
  - Wave ends detached from terminal buses or jittering vertically beyond card borders. -> Use `make_path_wave(..., taper=True)` and tune `amplitude`.
  - Floating orphaned dots or stale highlight overlays left behind after `FadeOut(wire)`. -> Call `clear_updaters()` on flow/wave/packet mobjects before removing, and call `release_focus(self)` if a cross-beat cue remained open.

### Dimension 2 — Living Physical Motion (Authenticity Over Static Slides)
- **Check**: Wherever the domain involves movement, transfer, oscillation, or change (electric current in a conductor, AC voltage waves, signal/data packets inside a channel, magnetic flux, mechanical force vectors, rotating phasors, dynamic curves), is that behavior visibly alive on screen?
- **Common Bugs**:
  - Plain static arrows pretending to represent dynamic current or signal transmission. -> Add `make_path_flow` (charge carriers/wake dots), `make_path_wave` (AC waveform/standing wave), or `make_signal_packets` (data/control pulses).
  - Unmotivated random decoration (floating background dots, colored glow wash) behind text, or generic forced edge animations that add visual noise rather than meaning. -> Keep the screen behind text pure `#000000` black; put physical motion **inside** the subject diagrams, and use edge/bottom accents only when they genuinely serve the topic!

### Dimension 3 — Mathematical, Physical & Narration Accuracy
- **Check**: Compare every `MathTex` formula, index, sign, conjugate asterisk (`*`), matrix entry, unit, and diagram label against the source PDF/notes and first-principles physics/math.
- **Check**: Verify source-material typos explicitly caught/corrected are consistent between visuals and spoken narration, and verify screen notation matches the exact symbols the narrator speaks.

### Dimension 4 — Sustained Topic-Locked Highlight Timing
- **Check**: On sequential contact-sheet frames (`sheet_00.png`), does a symbol's highlight (`cue_mark` / `cue_focus` with `hold=True`) turn on when mentioned and **stay visible across consecutive frames** until narration finishes that symbol and hands off to the next?
- **Common Bugs**:
  - Sub-second flash (`hold=False` or premature FadeOut) disappearing while the narrator is still explaining the symbol.
  - Wrong `cues` trigger word causing highlight to miss the spoken word and trigger at `fallback_frac`. -> Match exact normalized word tokens from `.words.json` / `narration.py`.

### Dimension 5 — Pure `#000000` Canvas, Restrained Lighting & Earned Edge Accents
- **Check**: `corner_bg_rgb = [0, 0, 0]`, **zero** background stars/dots/motes and **zero** colored background glare/haze (`--bloom 0.05`) behind text or formulas.
- **Check (Optional Edge Accent Discipline)**: Any bottom wave or edge micro-animation is **optional and earned**: verify it stays strictly at the outer/bottom margin (never behind content) AND actually adds distinct character to the video. If it feels generic or distracting for that piece, remove it and leave pure `#000000` black + living subject diagrams.
- **Check**: Zero text/equation/label collisions (`buff >= 0.25`) and `EDGE CLIPPING RUNS: none` (`|x| <= 6.4`, `|y| <= 3.5`).

### Dimension 6 — Bilingual Purity & Scope Completeness
- **Check**: In `THEORY_LANG=en`, zero Arabic glyphs appear on screen (`bi_text` and `make_header` used everywhere).
- **Check**: Every requested derivation step, analogy, numerical example, and recap node is present, and playback stops cleanly at any user-mandated boundary (e.g., exact chapter/page cutoff).

### Dimension 7 — Audio & Stream Telemetry
- **Check**: `DEAD_total = 0s`, `BLACK RUNS = none`, `BEAT1 AUDIO (0-16.5s) > -55 dB`, `AUDIO I` within `-24..-14 LUFS`, `SILENCES = none`, `3D < 10%` of total runtime, `1920x1080 @ 60 fps`, `aac 48000 Hz stereo`.

## 3. Defect Output Format & Mandatory Fix-Loop

Report every finding using this exact structure:

```text
[CRITICAL | MAJOR | MINOR] <scene_file>:<line> (@ ~<timestamp>s) — <CATEGORY>
  Observed: <what the rendered contact sheet / audit / formula actually shows>
  Fix:      <exact code/narration/layout correction needed>
```

**Shipping Rule**:
- **Zero `[CRITICAL]` and zero `[MAJOR]` defects allowed.**
- After fixing any `[CRITICAL]`/`[MAJOR]` finding:
  1. Re-run `scripts/review_scenes.py --project-dir . --langs <langs>`.
  2. Re-render every modified scene with `--disable_caching`.
  3. Re-run `inspect_film.py` and visually re-verify the fixed timestamps (`sheet_00.png` / `--at <t>`) until the reviewer returns **`VERDICT: PASS (0 critical, 0 major)`**.
