# Visual & Audio QA Rubric

Every scene and final mastered film must clear all automated gates, static audits, and independent reviewer sign-off before shipping.

## 1. Automated Pre-Render & Forensic Gates

Run before rendering and after drafts / final mastering:

```powershell
python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
python "<skill_dir>/scripts/inspect_film.py" path/to/video.mp4 --out qa/scene_name --every 4.0
```

| Check | Pass Threshold | What Failure Means |
| :--- | :--- | :--- |
| **Static AST Audit (`review_scenes.py`)** | `0` errors (`0` warnings recommended) | Missing bilingual keys, leaked Arabic text in EN, background scatter dots, unaligned `make_flow_dots`, transient `hold=False`, or uncleaned updaters. |
| **Dead Frozen Holds** | `0.00s` (`>= 1.5s` with diff `< 0.08`) | Scene stopped moving; add living subject/diagram dynamics (path flow, wave, phasor, active curve/camera motion) or an earned subtle edge accent. |
| **Black Runs** | `0` unintended runs (`>= 0.35s` luma `< 12`) | Blank transition gap or missing fade-in. |
| **Edge Clipping** | `0` runs (`> 1.5%` bright pixels on 2px border) | `MathTex` or cards extend past safe frame (`\|x\| > 6.4`, `\|y\| > 3.5`); apply `fit_to_safe_frame`. |
| **Corner Canvas RGB** | `[0, 0, 0]` (`<= 3` per channel) | Unwanted grey wash or vignette clamping dark corners too bright. |
| **3D / Blender Share** | `< 10%` of total runtime | Trim excess 3D scenes back to crisp 2D vector geometry to protect legibility and render speed. |
| **Audio Loudness & Silences** | `-24` to `-14 LUFS`, `0` silences `>= 1.5s` (`-45dB`) | Dead gap in voiceover or un-ducked music bed. |
| **Beat-1 Opening Audio** | `beat1_mean_db > -55 dB` (`0–16.5s`) | Manim partial caching dropped `add_sound` on Animation 0; re-render with `--disable_caching`. |
| **Stream Spec (`ffprobe`)** | `h264`, `1920x1080`, `60/1 fps`, `aac 48000 Hz stereo` | Mismatched segment frame rate or missing audio track. |

## 2. Independent Visual & Engineering Review (`reviewer.md`)

Inspect **`sheet_00.png`** (and `sheet_01.png` for long films) **instead of reading dozens of individual frames**. Only read an individual `kf_*.jpg` (or run `inspect_film.py --at <t>`) when a contact-sheet tile shows `DEAD` or `EDGE`, or needs zoomed path-alignment verification.

Before clearing the film (`VERDICT: PASS`), the independent reviewer must confirm all 7 checks in [reviewer.md](./reviewer.md):
- **Path-Locked Living Motion & Alignment**: Flow carriers (`make_path_flow`), waves (`make_path_wave`), and signal packets (`make_signal_packets`) stay strictly centered on their wires, curves, and 90° elbows with zero drift or wrap-around artifacts, and physical diagrams vividly animate current, wave, or information transfer.
- **Pure `#000000` Canvas & Earned Minimal Edge Accents**: Zero floating background dots/stars/motes and zero colored glow glare (`--bloom 0.05`) behind text or equations. Any edge/bottom accent (such as `make_bottom_wave` or a minimal progress mark) is strictly optional—if present, confirm it stays at the edge/bottom and genuinely serves the video rather than distracting; otherwise prefer pure `#000000` black + living subject diagrams.
- **Sustained Topic-Locked Symbol Highlights**: Active symbol highlight (`shade` / `underline` / `circle` / `arrow` / `bracket`) stays visibly locked onto the discussed variable across consecutive frames until narration moves to the next symbol or finishes that beat.
- **Equation & Content Accuracy**: Formulas, signs, conjugates, subscripts, and boundaries match source notes and spoken words with zero omitted concepts.
- **Zero Collisions & Clean Typography**: Equations, braces, arrows, and tick marks have clean padding (`buff >= 0.25`), zero raw LaTeX backslashes, zero leaked other-language glyphs, and zero clipped boundaries.
- **Zero Remaining Severe Defects**: `0` `[CRITICAL]` and `0` `[MAJOR]` defects open in the reviewer defect log.
