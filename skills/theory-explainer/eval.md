# Visual & Audio QA Rubric

Every scene and final mastered film must clear these automated and visual gates before shipping.

## 1. Automated Forensic Gates (`scripts/inspect_film.py`)

Run after every draft and before/after final mastering:

```powershell
python "<skill_dir>/scripts/inspect_film.py" path/to/video.mp4 --out qa/scene_name --every 4.0
```

| Check | Pass Threshold | What Failure Means |
| :--- | :--- | :--- |
| **Dead Frozen Holds** | `0.00s` (`>= 1.5s` with diff `< 0.08`) | Scene stopped moving; add continuous `ValueTracker`, glow drift, or camera motion. |
| **Slow Near-Static Holds** | Minimize (`diff < 0.35`) | Long explanatory stretch with too little visual evolution; add word-synced `cue_mark` traces/pulses. |
| **Black Runs** | `0` unintended runs (`>= 0.35s` luma `< 12`) | Blank transition gap or missing fade-in. |
| **Edge Clipping** | `0` runs (`> 1.5%` bright pixels on 2px border) | `MathTex` or cards extend past safe frame (`\|x\| > 6.4`, `\|y\| > 3.5`); apply `fit_to_safe_frame`. |
| **Corner Canvas RGB** | `[0, 0, 0]` (`<= 3` per channel) | Unwanted grey wash or vignette artifact clamping dark corners too bright. |
| **3D / Blender Share** | `< 10%` of total runtime | Trim excess 3D scenes back to crisp 2D vector geometry to protect legibility and render speed. |
| **Audio Loudness & Silences** | `-24` to `-14 LUFS`, `0` silences `>= 1.5s` (`-45dB`) | Dead gap in voiceover or un-ducked music bed. |
| **Stream Spec (`ffprobe`)** | `h264`, `1920x1080`, `60/1 fps`, `aac 48000 Hz stereo` | Mismatched segment frame rate or missing audio track. |

## 2. Token-Efficient Visual Inspection (`read_file`)

Inspect **`sheet_00.png`** (and `sheet_01.png` if longer than ~100s) **instead of reading dozens of individual frames**. Only read an individual `kf_*.jpg` when a contact-sheet tile shows `DEAD`, `SLOW`, or `EDGE`, or looks crowded.

Check every tile in the contact sheet for:
- **Zero Collisions**: Equations, braces, arrows, and tick marks have clean padding (`buff >= 0.25`) and never overlap axis tips or neighboring bars/nodes.
- **No Onion-Ring Banding**: Glows behind equations use smooth dithered Gaussian halos (`hot_core=False`), never ringed concentric circles or bright patches behind `MathTex`.
- **Clean Math Rendering**: Zero raw LaTeX backslashes, broken subscripts, or clipped right-hand parentheses.
- **Instant Cue Sync**: Highlights, underlines, arrows, and gauges fire cleanly when the narrator speaks the matching word.
