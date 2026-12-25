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

## 2. Big-Picture Chapter Map Bookends (`make_chapter_map`)

Show the viewer the **entire connected picture at once** before diving in—and pull back out at the end so every chapter locks together cleanly:

1. **Opening (`ch01`)**: Draw `cmap = make_chapter_map([(num, title), ...])` so all chapters and connecting arrows are visible at once -> call `zoom_from_chapter_map(self, cmap, 0, first_scene_group)` to glide straight into Chapter 1.
2. **Closing (final chapter)**: Call `zoom_back_to_chapter_map(self, closing_group, cmap, seal_color=MINT)` to pull out to the full map and trace every glowing link connecting all chapters into one unified mental model.

```python
chapters = [
    ("01", "The Problem"),
    ("02", "Simple Try"),
    ("03", "Derive It"),
    ("04", "Real Example"),
]
cmap = make_chapter_map(chapters, title="Big Picture Map", active_idx=0, accent=CYAN)
self.play(FadeIn(cmap["title"], run_time=0.5))
pen_draw(self, cmap["group"], run_time=1.6, show_pen=True, pen_color=CYAN)
zoom_from_chapter_map(self, cmap, chapter_idx=0, next_group=ch1_rig)
# ... all chapters ...
zoom_back_to_chapter_map(self, final_rig, cmap, seal_color=MINT)
```

## 3. Simple Everyday English & Calm Natural Voice

- **Default English Narrator**: `en-US-BrianMultilingualNeural` (`Approachable, Casual, Sincere`) replaces theatrical hype. (`"en-andrew"` remains available if explicitly requested.)
- **Plain Words Only**: Speak like a calm engineer explaining to a smart friend—short sentences, simple everyday words, zero textbook stiffness, zero AI clichés (*"delve"*, *"tapestry"*, *"intricate symphony"*, *"unleash"*, *"paramount"*, *"behold"*).
- **Calibrated Prosody**: `EMOTION_PROSODY` caps volume/pitch swings gently (`"board"` = `-7%`, `+0Hz`, `+0%`), and `review_scenes.py` flags overblown phrasing via **`AI_HYPE_PROSE`**.
