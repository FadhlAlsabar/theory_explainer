# Pen-on-Blackboard Derivations & Chapter Map Bookends (`lib/pen.py`)

Brings the calm, clear step-by-step teaching feel of a live marker/stylus whiteboard (**Brian Douglas / Khan Academy style**) straight onto our pure **`#000000` obsidian canvas**—with **zero disembodied hand image**, zero browser overhead, and plain everyday human narration.

## 1. Pen-on-Blackboard Rules

1. **Derivations & Worked Examples Use Live Pen Strokes**: Write every algebraic derivation, numerical example, and quick scratch note stroke-by-stroke using `pen_draw(...)` / `pen_derive_steps(...)` instead of popping full equations in at once.
2. **Sleek Pen Nib Only — Never a Hand Image**: `make_pen_nib(...)` places a minimal stylus tip directly on the active stroke point and fades out cleanly after each line. Never paste a photographed or cartoon hand over the canvas.
3. **Calm, Unhurried Teaching Pace**: Pair `pen_derive_steps(..., step_run_time=1.8, pause_between=0.7)` with `emotion="board"` (`-7%` rate) so the viewer actually follows every line before the next step begins.
4. **Zero Pointing Arrows — Use 3B1B Translucent Shading (`cue_mark`)**: During derivations and worked examples, **do not draw pointing arrows**. Highlight each explained symbol or step with sustained 3Blue1Brown-style translucent shading (`cue_mark(..., style="shade", hold=True)`), paired with organic `make_sketch_box`, `make_sketch_circle`, `make_sketch_line`, or `make_sketch_underline` when framing a final answer.

```python
from lib import cue_mark, make_handwritten_note, make_sketch_box, pen_derive_steps, pen_draw, speak

steps = [
    make_handwritten_note("Example: double the input voltage", font_size=24, color=GOLD),
    MathTex("P = V^2 / R", font_size=40),
    MathTex("P_{new} = (2V)^2 / R = 4P", font_size=40),
]
block = pen_derive_steps(self, steps, step_run_time=1.8, pause_between=0.75, show_pen=True, pen_color=CYAN)
with speak(self, SCRIPTS, "double_v", emotion="board") as tr:
    cue_mark(self, tr, {"en": ["voltage"]}, steps[1], style="shade", color=GOLD, hold=True)
    cue_mark(self, tr, {"en": ["four"]}, steps[2], style="shade", color=MINT, hold=True)
box = make_sketch_box(steps[-1], color=MINT, seed=9)
pen_draw(self, box, run_time=0.9, show_pen=True, pen_color=MINT)
```

## 2. Payoff-First Opening Hook & Finale Connected Synthesis Map

**Never dump all chapters together at the start of the video.** If a viewer does not immediately know what they will gain, they leave.

1. **Opening (`ch01`) — Smooth Payoff Hook (No Chapter Dump)**: Start straight into the *meaning* and *real-world value*—show a concrete example or everyday problem, and clearly promise the intuition the viewer will walk away with (e.g., for Entropy: *where it actually runs in real life, what it really means, and how you will intuitively feel it by the end*).
2. **Body — Seamless Branch-to-Branch Flow**: Move smoothly across chapters using continuous visual carries and curiosity questions (`Question -> Naive Attempt -> Friction -> Intuition -> Formula`).
3. **Finale (`ch_last`) — Merge Every Branch & Recap Simply (`make_chapter_map`)**: *Only at the end*, zoom back out to display all connected chapters/branches merged together on `#000000` via `zoom_back_to_chapter_map`. Walk back briefly through how each branch led to the final idea, and re-explain the whole concept in one simple, crystal-clear takeaway sealing its real-world value.

```python
# ch01: open smoothly with a real-world payoff hook — NOT a full chapter map!
# ... smooth chapter-to-chapter carries & arrow-free pen derivations ...

# Finale only: pull back out and merge every connected branch together
chapters = [
    ("01", "Real Problem"),
    ("02", "Naive Try"),
    ("03", "Key Idea"),
    ("04", "Real Payoff"),
]
cmap = make_chapter_map(chapters, title="How It All Connects", accent=CYAN, done_color=MINT)
zoom_back_to_chapter_map(self, final_rig, cmap, seal_color=MINT)
# Then calmly recap the whole concept in plain words so the meaning clicks.
```

## 3. Simple Everyday English & Calm Natural Voice

- **Default English Narrator**: `en-US-BrianMultilingualNeural` (`Approachable, Casual, Sincere`) replaces theatrical hype. (`"en-andrew"` remains available if explicitly requested.)
- **Plain Words Only**: Speak like a calm engineer explaining to a smart friend—short sentences, simple everyday words, zero textbook stiffness, zero AI clichés (*"delve"*, *"tapestry"*, *"intricate symphony"*, *"unleash"*, *"paramount"*, *"behold"*).
- **Calibrated Prosody**: `EMOTION_PROSODY` caps volume/pitch swings gently (`"board"` = `-7%`, `+0Hz`, `+0%`), and `review_scenes.py` flags overblown phrasing via **`AI_HYPE_PROSE`**.

## 4. Autonomous `< 10%` 3D / Blender Option

Use sparing **`< 10%` 3D motion** (`ThreeDScene` or headless Blender when installed) as your **own creative choice**—do **not** wait for the user to ask for 3D. Pick one short hero beat (typically `5%–8%`, or `0%` when pure 2D is clearer) strictly where 3D depth unlocks spatial intuition, keeping `>= 90%` razor-sharp 2D vector canvas.
