# One-Take Motion Craft & Reference Deconstruction

Loaded on demand when planning open-ended concepts, designing continuous beat-to-beat carries, or matching a reference clip's pacing.

## 1. Conditional 3-Concept Pitch (Open-Ended Prompts Only)

When the prompt is open-ended (no fixed PDF/handout structure and no "just make it" instruction), pitch **3 genuinely different visual concepts** before scripting—never 3 copies of one card template:

| Concept Field | What to Specify |
| :--- | :--- |
| **Central Visual Idea** | One sentence about the *picture* (e.g., *one vector unfolds into the whole proof*, *one zoom from single qubit to gate array*, *causal chain where every collision triggers the next equation*). |
| **Hook Frame** | Opening visual on `#000000` obsidian in the first 3 seconds. |
| **Carry Thread** | The exact graphic element or anchor surviving from beat to beat and across scene boundaries. |
| **Obsidian Mood** | `classic` (Cyan/Gold), `ember` (Amber/Coral), `cyber` (Mint/Violet), or `thermal` (Red/Yellow) via `get_palette(mood)`. |
| **What It Rules Out** | What clichés this concept explicitly bans (e.g., "no card grids", "no axis swaps"). |

## 2. Continuous Carry Transitions (`lib/motion.py`)

Never solve a beat change inside a scene with `FadeOut(*self.mobjects)` -> `FadeIn(next)`. Carry something live from the outgoing beat into the incoming one:

- **`carry_morph(scene, src, dst)`**: Transform a surviving symbol, shape, or sub-diagram directly into the next form (`whip_expo_in_out`).
- **`carry_iris(scene, anchor, next_group)`**: Expand the new diagram outward from an existing anchor's position (`snap_expo_out`).
- **`carry_zoom_through(scene, target, next_group)`**: Push `MovingCameraScene` straight through `target` into a deeper scale (`whip_expo_in_out` -> `snap_expo_out`).
- **`carry_gather_seal(scene, cast_group, final_mobj)`**: Collapse active diagram pieces cleanly into the concluding law or badge.
- **`carry_bracket_swap(scene, left_br, right_br, old_expr, new_expr)`**: Hold parentheses/brackets stationary while swapping expressions inside.

**Cross-Scene Anchor Handoff (Modular Scenes)**: End scene `s0N` with a crisp anchor positioned at clear coordinates (e.g., an isolated equation or glowing vector node at `ORIGIN`), and open `s0N+1` from that **exact same object/coordinate** so `master_film.py` crossfades feel like one unbroken take.

## 3. Measured Curves & Restrained 3B1B Camera

- Ban uniform `smooth` everywhere: use **`snap_expo_out`** (`t80 ~= 0.23`) for snappy arrivals, **`whip_expo_in_out`** for camera glides and morphs, and **`spring_rate(...)`** for physical settles.
- **Restrained 3B1B Camera**: Glide cleanly with `camera_glide(...)` / `camera_snap_to(...)` **only** when focus genuinely shifts scale or zone. **Zero** camera shake, **zero** handheld drift, and **zero** metronome left-right alternating reframing.
- **Smart Stillness & >= 3x Cadence Contrast**: Vary beat lengths markedly (`~0.8s` snappy reveals next to calm `1.5–3.5s` reading holds on dense equations while diagrams breathe), and never leave `> 3.5s` unmotivated freezes.

## 4. Anti-Clip-Art & Hybrid Sound Restraint

- **No Stock Clip-Art**: Never represent concepts with generic clip-art (sprocket cards, confetti specks, lightbulbs, dollar signs, gears, play icons). Show the living subject itself (real phase space, vector fields, true waveforms, actual signal packets).
- **Sound Restraint**: Use fewer SFX than beats; prefer recorded CC0 WAVs in `custom_sfx_dir` when available or `>= 260 Hz` high-passed procedural SFX with micro-varispeed (`play_sfx(..., varispeed=0.03)`), and master below `-3.0 dBTP` (`alimiter=limit=0.708`).

## 5. Reference Video Deconstruction (`analyze_ref.py`)

Only when the user supplies a reference video or URL:
```powershell
python "<skill_dir>/scripts/analyze_ref.py" ref.mp4 --out ana/
```
Inspect `ana/ref_report.txt` + `ana/ref_sheet_00.png` to extract its stillness %, cut spacing, `cadence_ratio`, and accent palette, then mirror those timing dynamics inside `#000000` ManimCE scenes.
