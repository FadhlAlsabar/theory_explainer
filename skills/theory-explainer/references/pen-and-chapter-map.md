# Pen-Free Handwritten Derivations & Chapter Map Bookends (`lib/handwriting.py`, `lib/pen.py`)

**Scope rule:** Keep **3Blue1Brown style** (`MathTex`, curves, phasors, circuits, fields, sliders) for conceptual explanations and visual intuition. Reserve **`lib/handwriting.py`** strictly for **derivations and worked numerical examples** on a pure `#000000` draft board — clean **`PlaypenSans.ttf`** vector strokes with **no pen nib (`show_pen=False`)**.

## 1. Derivations & Worked Examples Rules
1. **No Rigid PowerPoint Cards & PlaypenSans Gotchas**: Write derivations directly on `#000000` using **`ScrollingBlackboard`** (`layout="top_pinned"` pins a diagram at top; `"split_right"` keeps a live plot on the right; `"custom"` sets `top_y` — always call `hdr.set_z_index(15)` above its `z_index=10` mask; `"full"` uses full width). Never put `&`, `:`, raw `->`, raw subscripts (`d_min`, `B_M`, `s0`), or unspaced `\in` inside `board.write_line()` — use `board.write_math(...)` for math/arrows/sets and plain English words (`"and"`, `"—"`) in `write_line()`. Pass **`columns=2`** and compact sizing (`height=0.17–0.21`) so **5–10 steps remain visible together** before any upward scroll. For university lectures, solve both source examples and verified external exam problems step by step, calling out any slide errata transparently.
2. **Neat Vector Handwriting (`show_pen=False`)**: Backed by `assets/hands/user-hand/fallback_strokes.json` (vectorized **`PlaypenSans.ttf`** with proper handwritten `1`, upright serif `I`, and dotted lowercase `i`/`j`). Never enable `show_pen=True` (`VISIBLE_PEN_NIB` warning).
3. **Token-by-Token Voice Sync (`write_hand_synced`)**: Sync key symbols (`I`, `=`, `E`, `frac_bar`, `Z`) to Edge-TTS `WordBoundary` cues inside `with speak(...) as tr:`.
4. **Clean Alignment & Steady Highlighting**: Align stacked equations with `align="eq"`. Never prefix lines with numbered enumerations (`1)`, `2.`, `Step 1:`) or bullets (`•`) — label steps concisely by what they mean. Highlight answers with `board.box_result(mob, color=MINT)`, `board.underline(mob, color=GOLD)`, or **steady, non-flashing** `cue_mark(..., style="shade", hold=True)` (`dim_shade` OR `bright_frame`) — zero pointing arrows, zero periodic glowing pulses or `Indicate` pops.
5. **Define Every New Symbol & Variable Before Using It**: Whenever a new letter or variable (`k`, `n`, `r`, `C`, `D`, `G`, `H`, etc.) first enters a `ScrollingBlackboard` derivation or worked example, introduce its **plain-language meaning AND role** (chosen constant, input, output, matrix, probability, or derived value) both in narration and with a compact on-screen label before plugging numbers into it. On later callbacks, give a quick 2–3 word reminder.

```python
from lib import ScrollingBlackboard, speak

board = ScrollingBlackboard(
    self, layout="top_pinned", pinned_mob=circuit_rig,
    top_y=1.45, bottom_y=-3.40, columns=2, line_buff=0.22,
)
with speak(self, SCRIPTS, "slg_formula", emotion="board") as tr:
    board.write_line("{gold}SLG Fault Derivation{/}", height=0.18, tracker=tr, cues=[(0, "single")])
    eq1 = board.write_math(
        r"I_{a1} = \frac{E_a}{Z_1 + Z_2 + Z_0}",
        height=0.19, align="eq", tracker=tr,
        token_cues=[("I", "positive"), ("=", "equals"), ("frac_bar", "divided")],
    )
board.next_column()  # Keep Steps 1-4 visible on left while solving Steps 5-8 on right!
eq_ans = board.write_math(r"I_f = 7.50 \times 1.312 = 9.84\text{ kA}", height=0.20, align="eq", color="#34D399")
board.box_result(eq_ans, color="#34D399")
```

## 2. Rebuilding or Customizing the Handwriting Pack
```powershell
python "<skill_dir>/scripts/build_hand_vectors.py" --preview preview.png
```
Set `"hand_dir": "<path-to-custom-hand>"` in `~/.config/theory-explainer/style.json` to override the bundled `PlaypenSans.ttf` profile.

## 3. Payoff Hook, Finale Map & Calm English Voice
- **Opening (`ch01`)**: Real-world payoff hook — never dump all chapters upfront.
- **Finale (`ch_last`)**: Zoom out via `make_chapter_map` / `zoom_back_to_chapter_map` to connect every branch and recap simply.
- **Voice**: `en-US-BrianMultilingualNeural` (unhurried `EMOTION_PROSODY` `(-13%, +0Hz, +0%)`) and fully diacritized expressive **`ar-KW-FahedNeural`** (`AR_EMOTION_PROSODY`, `measure_tashkeel_ratio >= 0.55` floor / `~0.80` target, zero `AR_FILLER_HYPE_PROSE`, zero `VERBOSE_MATH_RECITATION`, zero `AR_RAW_LATIN_OR_DIGIT`, zero enumerated checklists).
