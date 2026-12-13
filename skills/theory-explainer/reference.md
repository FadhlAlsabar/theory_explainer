# Theory Explainer Reference

Everything needed to author cinema-grade, physically alive bilingual scenes in one file pass.

## 1. Studio Stage Library (`lib/stage.py`)

Import helpers directly from `skills/theory-explainer/lib` (add `<skill_dir>` to `sys.path`, then `from lib import ...`):

| Helper | Purpose |
| :--- | :--- |
| `configure_stage(scene, default_lang="en", bottom_wave=False, wave_color=None, project_dir=None)` | Reads `THEORY_LANG`, applies pure `#000000` canvas (zero background dots; `bottom_wave=False` by default so decorative edge waves are opt-in only), pins shared per-language `voiceovers/` cache when `project_dir` is given, initializes SFX + active focus tracking, and binds voice. |
| `make_bottom_wave(color=SLATE_DIM, y_pos=-3.42, x_span=5.8, amplitude=0.072, speed=3.0, stroke_width=1.8, stroke_opacity=0.42)` | Optional example of a minimal edge/bottom accent over pure `#000000` black (never mandatory). Only include it—or another subtle edge/bottom motif—when it genuinely elevates the video without distracting from text. |
| `make_path_flow(path_mobj, n_pulses=5, speed=0.35, color=CYAN, radius=0.045, reverse=False, glow_tail=True, jitter=0.0, rate_tracker=None)` | Animates charge/current/fluid carriers locked strictly onto `path_mobj` (supports straight lines, arcs, Bezier curves, and multi-segment wire groups) with optional wake tails, normal `jitter`, and live speed `ValueTracker`. |
| `make_path_wave(path_mobj, amplitude=0.085, cycles=3.0, speed=3.5, color=CYAN, stroke_width=2.0, stroke_opacity=0.85, n_samples=48, standing=False, amp_tracker=None, taper=True)` | Overlays a traveling or standing sinusoidal wave along the local normal of `path_mobj`, smoothly anchored to both terminals. |
| `make_signal_packets(path_mobj, n_packets=3, packet_len=0.10, speed=0.38, color=MINT, stroke_width=4.0, stroke_opacity=0.95, reverse=False, rate_tracker=None)` | Glides luminous signal/data/information segments strictly along the centerline of straight, curved, or 90°-bent channel paths. |
| `speak(scene, scripts, key, emotion=None, post_wait=0.18)` | Context manager playing `scripts[key][lang]` with `EMOTION_PROSODY` and `WordBoundary` sync. Automatically waits to sentence end before releasing any open `cue_mark` focus highlight. |
| `cue_mark(scene, tracker, cues, mobj, style="shade", hold=True, until_words=None, until_frac=None, ...)` / `cue_focus(...)` | Waits for spoken trigger word in `cues`, then locks a highlight onto `mobj` across the full duration that topic/symbol is discussed—handing off cleanly to the next `cue_mark` or clearing on `until_words` / `release_focus()` / beat end. |
| `release_focus(scene, run_time=0.22)` | Smoothly fades out and cleans up the active topic-locked highlight overlay. |
| `is_en()` / `bi_text(ar_str, en_str, font_size=24, color=WHITE_INK, weight="NORMAL")` | Single-codebase bilingual text router (`Text` in EN, Pango RTL `MarkupText` in AR) so English cuts contain zero Arabic glyphs. |
| `make_header(numeral, ar_title, en_title, accent=CYAN)` | Safe-frame (`y=3.16`) LTR header in EN and RTL+sub header in AR with subtle thin divider. |
| `make_card(width=4.2, height=2.4, border_color=CYAN, fill_opacity=0.055, stroke_width=1.35)` | Restrained obsidian card container without heavy colored fill wash. |
| `make_glow_sprite(color, diameter=1.4, opacity=0.28, sigma=0.34, hot_core=False)` | Cached dithered Gaussian PNG sprite (restrained `0.28` default opacity, zero onion-ring banding). Never use as ambient background fog. |
| `make_axes(x_range, y_range, x_length, y_length, x_label, y_label)` | Thin-stroke axes with `MathTex` labels and tip clearance (~15% headroom past max tick). |
| `play_sfx(scene, name, gain_db=0.0)` | Plays `pop`, `whoosh`, `tick`, `chime`, `chalk`, or `noise_burst` (48 kHz WAVs). |
| `safe_math(tex, font_size=42, color=..., tex_to_color_map=None)` | Renders `MathTex` (`substrings_to_isolate` supported for splitting symbols cleanly), falling back to styled `Text` if LaTeX is absent. |
| `fit_to_safe_frame(mob, max_width=12.6, max_height=6.8)` | Scales oversized groups to stay inside 16:9 margins (`|x| <= 6.4`, `|y| <= 3.5`). |
| `make_arabic_text(...)` / `make_rtl_eq_row(ar_label, tex)` | Pango RTL `MarkupText` (never raw `Text` for Arabic; never Arabic inside `MathTex`). |

## 2. Living Path-Locked Physical Motion Pattern

Always attach flow carriers, AC waves, or signal packets directly to the **exact `VMobject` wire/channel path**—never guess separate start/end coordinates that drift off corners or curves:

```python
# 1. Straight conductor carrying current with electron wake & subtle thermal agitation
wire = Line(LEFT * 3, RIGHT * 3, color=SLATE_DIM, stroke_width=2.4)
i_flow = make_path_flow(wire, n_pulses=5, speed=0.36, color=GOLD, glow_tail=True, jitter=0.025)

# 2. Curved AC transmission link showing live wave oscillation anchored at terminals
ac_link = CubicBezier(LEFT * 3 + UP, LEFT * 1 + UP * 2.1, RIGHT * 1 + UP * 2.1, RIGHT * 3 + UP, color=SLATE_DIM)
v_wave = make_path_wave(ac_link, amplitude=0.09, cycles=3.0, speed=4.0, color=CYAN)

# 3. 90-degree bent control/telemetry bus carrying luminous information packets
ctrl_bus = VMobject(color=SLATE_DIM, stroke_width=2.0)
ctrl_bus.set_points_as_corners([LEFT * 3 + DOWN, ORIGIN + DOWN, ORIGIN + DOWN * 2.2, RIGHT * 3 + DOWN * 2.2])
sig_pkts = make_signal_packets(ctrl_bus, n_packets=3, packet_len=0.11, speed=0.38, color=MINT)

self.add(wire, ac_link, ctrl_bus, i_flow, v_wave, sig_pkts)
# On transition out:
for anim_mob in (i_flow, v_wave, sig_pkts):
    anim_mob.clear_updaters()
self.play(FadeOut(wire, ac_link, ctrl_bus, i_flow, v_wave, sig_pkts))
```

## 3. Sustained Topic-Locked Highlighting (`cue_mark` / `cue_focus`)

When explaining symbols one after another (for example **Voltage** first and then **Current**), isolate the terms in `MathTex` (or pass separate mobjects) and chain `cue_mark` calls with default `hold=True`:

```python
eq = MathTex("V", "=", "I", r"\cdot", "Z", font_size=54)
with speak(self, SCRIPTS, "ohms_law") as tr:
    # Locks onto `V` when narrator starts talking about Voltage and STAYS on `V`
    cue_mark(
        self, tr,
        cues={"en": ["voltage"], "ar_fusha": ["الفولتية", "الجهد"]},
        mobj=eq[0], style="shade", color=CYAN, fallback_frac=0.12,
    )
    # Hands off cleanly from `V` -> `I` when narrator starts explaining Current,
    # and STAYS locked on `I` until the beat finishes speaking about Current!
    cue_mark(
        self, tr,
        cues={"en": ["current"], "ar_fusha": ["التيار"]},
        mobj=eq[2], style="shade", color=GOLD, fallback_frac=0.55,
    )
```

Key behaviors:
- **No manual `after=` juggling required**: Each `cue_mark` automatically advances `tracker._last_cue_time` so sequential topic highlights match later occurrences cleanly in order.
- **Explicit End Trigger**: Pass `until_words={"en": ["next"], ...}` or `until_frac=0.80` if you want the highlight cleared partway through a beat rather than held until the next symbol or end of sentence.
- **Cross-Beat Persistence**: Pass `persist_across_beats=True` to hold an active symbol highlight across a beat boundary into the next `speak(...)` block until replaced or released via `release_focus(self)`.
- **Legacy Flash Only When Wanted**: Pass `hold=False` only for brief decorative sweeps (`trace`), never for primary symbol explanations.

### Visual Styles
- `"shade"`: Soft tinted `SurroundingRectangle` (`fill_opacity=0.14`) + gentle `Indicate` pulse on entry (primary recommended focus style).
- `"underline"`: Persistent crisp colored `Underline`.
- `"circle"`: Persistent crisp `Ellipse` ring around the target symbol.
- `"arrow"`: Persistent callout `Arrow` pointing to `mobj.get_edge_center(direction)` with optional tail `label`.
- `"bracket"`: Persistent `Brace` along `direction` with optional `label`.
- `"trace"`: Colored highlighted stroke copy (`hold=True`) or sweep (`hold=False`).
- `"pop"`: Snappy `Indicate` entry with subtle focus box when `hold=True`.

## 4. Bilingual Authoring, Static Auditor & Parallel `1080p60` Builds

Write one `narration.py` (`SCRIPTS[key] = {"emotion": ..., "en": ..., "ar_fusha": ...}`) and use `bi_text(ar, en)` + `make_header(...)` + bilingual `cue_mark` dicts everywhere.

Before rendering scenes, run the built-in static AST auditor:

```powershell
python "<skill_dir>/scripts/review_scenes.py" --project-dir . --langs en,ar_fusha
```

Use `--strict` in CI/final sign-off to require `0` errors and `0` warnings. It verifies `SCRIPTS` completeness, raw LaTeX leaks in TTS, bilingual `cue_mark` dictionaries, `hold=True` discipline, zero background scatter dots / glow clouds, path-locked flow alignment (`make_path_flow` vs legacy `make_flow_dots`), `DecimalNumber` updater cleanup, and raw equations inside `Text(...)`.

### Parallel Multi-Scene `1080p60` Batches (Windows / MiKTeX Safe)
When rendering `8–12` long scenes across parallel terminals:
- Always pass `--disable_caching` (to protect Beat-1 `add_sound`).
- Give each parallel batch its own `--media_dir` (`m_en_h1`, `m_en_h2`, `m_en_h3`, `m_en_h4`) while letting `configure_stage(..., project_dir=PROJECT_DIR)` read the shared prewarmed `m_en/voiceovers` (or `m_ar/voiceovers`).
- Verify Beat-1 audio (`-t 16.5 -af volumedetect`) on rendered clips before mastering.

## 5. ManimCE & Look-Dev Guardrails

- **Pure Obsidian Canvas & Optional Edge Accents**: Never put background particle dots/stars (`Dot(...)` scatter fields) or glowing backdrop discs (`make_ambient_aura`) behind text or equations. Keep `bottom_wave=False` by default—choose per video whether a pure `#000000` screen alone is cleanest, or whether a subtle edge/bottom accent (wave, hairline progress indicator, or quiet boundary pulse strictly outside content) genuinely enhances that specific topic.
- **MathTex Safety**: Always write formulas with `MathTex(...)` / `safe_math(...)`. Never put raw ASCII math (`1/8`, `->`, `>=`, `p_i`) inside `Text(...)`, and never split `_` or `^` across separate `MathTex` string fragments.
- **`DecimalNumber` Updaters**: Gate updates on `abs(val - prev) > 1e-3` inside closures and call `num.clear_updaters()` before `FadeOut(num)`.
- **Color Palette (Pure Obsidian `#000000`)**:
  - `BG_BLACK = "#000000"`, `CYAN = "#58C4DD"`, `GOLD = "#F59E0B"`, `CORAL = "#F87171"`, `MINT = "#34D399"`, `VIOLET = "#A78BFA"`, `WHITE_INK = "#F1F5F9"`, `SLATE_DIM = "#64748B"`, `GRID_DIM = "#1E293B"`.

## 6. User Customization (`style.json`)

Create `~/.config/theory-explainer/style.json` (any omitted key uses defaults):

```json
{
  "bg_color": "#000000",
  "bottom_wave": false,
  "wave_color": "#64748B",
  "accent_primary": "#58C4DD",
  "accent_gold": "#F59E0B",
  "accent_alert": "#F87171",
  "accent_positive": "#34D399",
  "accent_secondary": "#A78BFA",
  "voice_en": "en-human",
  "voice_ar": "ar-fusha",
  "bloom_opacity": 0.05,
  "music_db": -20.5
}
```

## 7. 3D & Optional Blender Hero Shots (`< 10%` Runtime Cap)

Keep combined 3D (`ThreeDScene`) and Blender segments **strictly under `10%` of total runtime** (e.g., under `18s` in a `3:00` video or `< 150s` in a `25:00` lecture).
- If Blender is installed, render 1–2 short `1080p60` headless hero clips on `#000000`, then hand off to `master_film.py`.
- Otherwise fall back cleanly to `EdgeThreeDVoiceoverScene` with `add_fixed_in_frame_mobjects(...)` for HUD cards/bottom wave.
