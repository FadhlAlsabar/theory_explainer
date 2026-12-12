# Theory Explainer Reference

Everything needed to author cinema-grade bilingual scenes in one file pass.

## 1. Studio Stage Library (`lib/stage.py`)

Import helpers directly from `skills/theory-explainer/lib` (add `<skill_dir>` to `sys.path`, then `from lib import ...`):

| Helper | Purpose |
| :--- | :--- |
| `configure_stage(scene, default_lang="en")` | Reads `THEORY_LANG` (`en` or `ar_fusha`), applies `#000000` canvas, loads `style.json`, initializes SFX, binds `EdgeVoiceoverScene` voice (`en-human` / `ar-fusha`). |
| `speak(scene, scripts, key, emotion=None, post_wait=0.18)` | Context manager playing `scripts[key][lang]` with `EMOTION_PROSODY` (`warm`, `intimate`, `calm`, `thoughtful`, `curious`, `wonder`, `excited`, `emphatic`, `dramatic`, `playful`) and `WordBoundary` sync. |
| `cue_mark(scene, tracker, cues, mobj, style="shade", ...)` | Waits for spoken word matching `cues` (`{"en": [...], "ar_fusha": [...]}` or list/str) and marks `mobj` visually. |
| `make_glow_sprite(color, diameter=1.4, opacity=0.65, sigma=0.34, hot_core=False)` | Cached radial Gaussian PIL RGBA sprite with triangular dithering (zero concentric onion-ring banding). |
| `make_axes(x_range, y_range, x_length, y_length, x_label, y_label)` | Thin-stroke axes with `MathTex` labels and tip clearance. Leave `x_range` / `y_range` ~15% past max tick so ticks never touch arrowheads. |
| `play_sfx(scene, name, gain_db=0.0)` | Plays `pop`, `whoosh`, `tick`, `chime`, `chalk`, or `noise_burst` (auto-synthesized 48 kHz WAVs). |
| `safe_math(tex, font_size=42, color=..., tex_to_color_map=None)` | Renders `MathTex` when LaTeX + `dvisvgm` are installed, otherwise falls back cleanly to styled `Text`. |
| `fit_to_safe_frame(mob, max_width=12.6, max_height=6.8)` | Scales down oversized groups to stay clear of 16:9 edges (`|x| <= 6.4`, `|y| <= 3.5`). |
| `make_arabic_text(text, ...)` / `make_rtl_eq_row(ar_label, tex)` | Safe Pango RTL `MarkupText` (never uses buggy `Text` small-font Arabic clipping; never puts Arabic inside `MathTex`). |

## 2. Bilingual Authoring Pattern (`THEORY_LANG`)

Write one `narration.py`:

```python
SCRIPTS = {
    "s01_hook": {
        "emotion": "curious",
        "en": "Why does an eclipse feel shocking while sunrise feels ordinary?",
        "ar_fusha": "لِمَاذَا يُفَاجِئُنَا كُسُوفُ الشَّمْسِ، بَيْنَمَا يَبْدُو شُرُوقُهَا الصَّبَاحِيُّ أَمْرًا عَادِيًّا؟",
    },
}
```

Use bilingual cues directly inside a single shared scene class (`S01Hook(EdgeMovingCameraScene)`):

```python
with speak(self, SCRIPTS, "s01_hook") as tr:
    cue_mark(
        self, tr,
        cues={"en": ["eclipse", "shocking"], "ar_fusha": ["كسوف", "يفاجئنا"]},
        mobj=eclipse_group, style="circle", color=CORAL, fallback_frac=0.45,
    )
```

Notice `cue_mark` automatically strips Arabic diacritics before matching (`كسوف` matches `كُسُوفُ`).

## 3. `cue_mark` Visual Styles

- `"shade"`: Soft tinted `SurroundingRectangle` (`fill_opacity=0.18`) + gentle `Indicate` (ideal for equation terms & cards).
- `"underline"`: Animated color underline or `ShowPassingFlash` (`keep=True` keeps it visible and returns it for cleanup via `keep_bag`).
- `"circle"`: Crisp `Circumscribe` flash (or persistent `Ellipse` when `keep=True`).
- `"arrow"`: Callout `Arrow` pointing to `edge_center(direction)` with optional `MathTex`/`Text` tail `label`.
- `"bracket"`: `Brace` along `direction` with optional `label`.
- `"trace"`: Glowing sweep along curve/path via `ShowPassingFlash`.
- `"pop"`: Snappy `Indicate` scale pulse (`1.16x`).

## 4. ManimCE & Look-Dev Guardrails

- **MathTex Safety**: Always write formulas with `MathTex(...)` (`I(p) = \log_2(1/p)`). Never put raw ASCII math (`1/8`, `->`, `>=`, `p_i`) inside `Text(...)`, and never split `_` or `^` across separate `MathTex` string fragments (use `"p_i"` as a single token, not `"p", "_", "i"`).
- **Camera Pans**: Always inherit `EdgeMovingCameraScene` (or `EdgeThreeDVoiceoverScene` for 3D) and animate `self.camera.frame.animate.move_to(...)` / `.set(width=...)` smoothly.
- **Live Dynamics**: Use `ValueTracker` + `always_redraw` (avoid calling `DecimalNumber.set_value` every frame if unchanged—gate on `abs(val - prev) > 1e-4`).
- **Color Palette (Pure Obsidian `#000000` Canvas)**:
  - `BG_BLACK = "#000000"`, `CYAN = "#58C4DD"`, `GOLD = "#F59E0B"`, `CORAL = "#F87171"`, `MINT = "#34D399"`, `VIOLET = "#A78BFA"`, `WHITE_INK = "#F1F5F9"`, `SLATE_DIM = "#64748B"`.
- **Arabic Scene Rules**: Keep all `MathTex` formulas and English axis/card headers identical across languages. Only when an on-screen title/caption itself is localized in Arabic, use `make_arabic_text(...)` + `FadeIn(..., shift=LEFT * 0.25)` (never `AddTextLetterByLetter`).

## 5. User Customization (`style.json`)

Create `~/.config/theory-explainer/style.json` (any omitted key uses defaults):

```json
{
  "bg_color": "#000000",
  "accent_primary": "#58C4DD",
  "accent_gold": "#F59E0B",
  "accent_alert": "#F87171",
  "accent_positive": "#34D399",
  "accent_secondary": "#A78BFA",
  "voice_en": "en-human",
  "voice_ar": "ar-fusha",
  "bloom_opacity": 0.15,
  "music_db": -20.5
}
```

## 6. 3D & Optional Blender Hero Shots (`< 10%` Runtime Cap)

Keep combined 3D (`ThreeDScene`) and Blender segments **strictly under `10%` of total runtime** (e.g., under `18s` in a `3:00` video). Reserve them only for moments where depth genuinely unlocks intuition (probability simplex surface, crystal chamber, noisy 3D constellation).

- **If Blender is installed** (verified by `check_env.py`), render 1–2 short `1080p60` headless hero clips (`s01_hero.mp4` or transparent PNG sequence) on a `#000000` world background, then hand off directly to `master_film.py`:
  ```powershell
  blender -b -P hero_scene.py --render-output //hero_frames/ --render-format PNG -F FFMPEG
  ```
- **If Blender is absent**, fall back cleanly to Manim `EdgeThreeDVoiceoverScene` or 2D parallax (`make_glow_sprite`)—never install heavy packages silently or stall the pipeline.
