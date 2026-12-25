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

### Dimension 3 — Living Physical Motion, Cadence Contrast & Anti-Clip-Art
- **Check**: Are dynamic domains visibly alive while still allowing calm `1.5–3.5s` reading holds on dense equations (`FREEZE_total = 0s` for `>= 3.5s`), with `>= 3x` shot-length contrast (`uniform_cadence = False`) and restrained 3B1B camera moves (zero shake, zero metronome alternating pans)?
- **Check**: **Zero** stock clip-art vocabulary (gears, coins, keys, film strips, confetti bursts) substituting for the actual subject diagram.

### Dimension 4 — Mathematical, Physical, Curiosity & Voice Accuracy
- **Check**: Compare every `MathTex` formula, index, sign, conjugate (`*`), matrix entry, unit, and diagram label against source material and spoken narration.
- **Check**: Reject robotic or hyped lecturing: verify the opening delivers a smooth **real-world payoff hook** (no upfront all-chapters overview dump), visuals stage a question/naive test before equations appear, core intuition stays **3Blue1Brown-first** on a balanced `#000000` canvas — keeping **connected** diagrams/steps neatly parked left, right, or top via `spotlight_focus` and `tuck_and_reveal` while transitioning naturally with smooth 3B1B carries when ideas shift (never forcing unrelated clutter onto one screen) — **derivations & worked examples only** write step-by-step using neat **pen-free `PlaypenSans.ttf` handwriting (`lib/handwriting.py`, `show_pen=False`)** inside **`ScrollingBlackboard`** (`columns=2` or upward scroll beneath a pinned diagram; token-by-token `write_hand_synced`, `board.box_result`, `cue_mark(..., style="shade", hold=True)`), the **finale** merges branches via `make_chapter_map`, and prose clears `MONOTONE_LECTURE`, `FLAT_EMOTION_DELIVERY`, `AI_HYPE_PROSE`, and `VISIBLE_PEN_NIB` (calm `en-US-BrianMultilingualNeural`).

### Dimension 5 — Sustained Topic-Locked Highlight Timing & Legibility
- **Check**: Does `cue_mark` (`hold=True`) stay locked onto each explained symbol across consecutive frames until narration advances? Is every text/equation `>= 16pt`, completely still during reading holds, with `buff >= 0.25` padding and `EDGE CLIPPING RUNS: none`?

### Dimension 6 — Pure `#000000` Canvas & Restrained Lighting
- **Check**: `corner_bg_rgb = [0, 0, 0]`, **zero** background dots/motes or colored glow glare (`--bloom 0.05`), and any edge/bottom accent strictly opt-in and earned.

### Dimension 7 — Bilingual Purity & Scope Completeness
- **Check**: Zero Arabic glyphs in `THEORY_LANG=en` (`bi_text` / `make_header`), valid `CUE_PARITY_MISMATCH` pass between EN & AR, and complete coverage up to any requested boundary.

### Dimension 8 — Audio, Sound Restraint & Stream Telemetry
- **Check**: `BEAT1 AUDIO > -55 dB`, `AUDIO I` within `-24..-14 LUFS`, peak `<= -3.0 dBFS`, `SILENCES = none`, fewer SFX than beats (no robotic lockstep ticks), `3D < 10%` enforced on **both every individual act and the final merged cut** (reject any 3D/Blender scene not allocated in `writer/studio_contract.json`), `1920x1080` (or `3840x2160` w/ `--4k`) `@ 60 fps`, `aac 48000 Hz stereo`.

## 3. Defect Output Format & Mandatory Fix-Loop

```text
[CRITICAL | MAJOR | MINOR] <scene_file>:<line> (@ ~<timestamp>s) — <CATEGORY>
  Observed: <what the rendered contact sheet / report / formula actually shows>
  Fix:      <exact code/narration/layout correction needed>
```

**Shipping Rule**: `0` `[CRITICAL]` and `0` `[MAJOR]` defects allowed (`VERDICT: PASS (0 critical, 0 major)`). Re-run `review_scenes.py`, re-render touched scenes (`--disable_caching`), and re-inspect `inspect_film.py` contact sheets until clean. In Studio Swarm mode, acts have a **2-round roast cap** (polish `[MINOR]` notes within the 2 rounds; `[CRITICAL]` always blocks shipping even beyond 2 rounds).
