"""
Unified Obsidian Cinema Stage for theory-explainer:
  - Pitch-black #000000 canvas + optional ~/.config/theory-explainer/style.json overrides
  - Single-codebase bilingual routing via THEORY_LANG ('en' or 'ar_fusha')
  - WordBoundary-synced visual pointers (`cue_mark`: shade, underline, circle, arrow, bracket, trace, pop)
  - Smooth dithered radial Gaussian PIL glow sprites (zero concentric onion-ring banding)
  - Safe MathTex + Arabic RTL MarkupText + 16:9 safe-frame helpers
"""

from __future__ import annotations

import html
import json
import os
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
from manim import (
    Arrow,
    Axes,
    Brace,
    Circumscribe,
    DOWN,
    Ellipse,
    FadeIn,
    FadeOut,
    ImageMobject,
    Indicate,
    LEFT,
    Line,
    ManimColor,
    MarkupText,
    MathTex,
    Mobject,
    ORIGIN,
    RIGHT,
    ShowPassingFlash,
    SurroundingRectangle,
    Text,
    UP,
    Underline,
    VGroup,
    config,
)
from PIL import Image

from .audio import generate_sfx_pack

# ---------------------------------------------------------------------------
# Obsidian Cinema Palette
# ---------------------------------------------------------------------------
BG_BLACK = "#000000"
CYAN = "#58C4DD"
GOLD = "#F59E0B"
CORAL = "#F87171"
MINT = "#34D399"
VIOLET = "#A78BFA"
WHITE_INK = "#F1F5F9"
SLATE_DIM = "#64748B"
GRID_DIM = "#1E293B"

SAFE_MAX_WIDTH = 12.6
SAFE_MAX_HEIGHT = 6.8

_SFX_CACHE: dict[str, Path] | None = None


@lru_cache(maxsize=1)
def load_style_config() -> dict:
    """Load optional user overrides from ~/.config/theory-explainer/style.json."""
    cfg_path = Path.home() / ".config" / "theory-explainer" / "style.json"
    if cfg_path.exists():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def get_theory_lang(default: str = "en") -> str:
    """Return normalized active language ('en' or 'ar_fusha') from THEORY_LANG env var."""
    raw = os.environ.get("THEORY_LANG", default).strip().lower()
    if raw in {"ar", "ar_fusha", "ar-fusha", "arabic"}:
        return "ar_fusha"
    return "en"


def _asset_cache_dir(subdir: str) -> Path:
    media_dir = Path(config.media_dir) if getattr(config, "media_dir", None) else Path(tempfile.gettempdir()) / "theory_explainer"
    out = media_dir / subdir
    out.mkdir(parents=True, exist_ok=True)
    return out


def configure_stage(scene, default_lang: str = "en", bg_color: str | None = None) -> str:
    """Apply #000000 obsidian theme + style.json overrides, init SFX, and bind voice."""
    global _SFX_CACHE
    style = load_style_config()
    canvas = bg_color or style.get("bg_color", BG_BLACK)
    config.background_color = canvas
    if getattr(scene, "camera", None) is not None:
        scene.camera.background_color = canvas

    if _SFX_CACHE is None:
        _SFX_CACHE = generate_sfx_pack(_asset_cache_dir("sfx_pack"))

    lang = get_theory_lang(default=default_lang)
    preset = style.get("voice_ar", "ar-fusha") if lang == "ar_fusha" else style.get("voice_en", "en-human")
    scene.set_speech_service(lang=preset)
    return lang


def speak(
    scene,
    scripts: dict[str, dict],
    key: str,
    emotion: str | None = None,
    post_wait: float = 0.18,
    default_lang: str = "en",
):
    """Context manager playing `scripts[key]` in the active THEORY_LANG with prosody & WordBoundary sync."""
    lang = get_theory_lang(default=default_lang)
    entry = scripts[key]
    emo = emotion or entry.get("emotion", "warm")
    text = entry.get(lang) or entry.get("en") or next(iter(v for k, v in entry.items() if k != "emotion"))
    return scene.voiceover(text=text, emotion=emo, post_wait=post_wait)


def play_sfx(scene, name: str, gain_db: float = 0.0) -> None:
    """Attach a synthesized 48kHz tactile SFX WAV at the current scene timestamp."""
    global _SFX_CACHE
    if _SFX_CACHE is None:
        _SFX_CACHE = generate_sfx_pack(_asset_cache_dir("sfx_pack"))
    wav_path = _SFX_CACHE.get(name)
    if wav_path is not None and wav_path.exists():
        scene.add_sound(str(wav_path), gain=gain_db)


# ---------------------------------------------------------------------------
# Dithered Radial Gaussian Glows (Zero Onion-Ring Banding)
# ---------------------------------------------------------------------------
def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def blend_hex(c1: str, c2: str, alpha: float) -> ManimColor:
    """Interpolate cleanly between two hex colors."""
    a = max(0.0, min(1.0, float(alpha)))
    return ManimColor(c1).interpolate(ManimColor(c2), a)


def _dither_u8(arr_0_255: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    noise = (rng.random(arr_0_255.shape, dtype=np.float32) - rng.random(arr_0_255.shape, dtype=np.float32)) * 0.75
    return np.clip(np.floor(arr_0_255 + noise + 0.5), 0, 255).astype(np.uint8)


def ensure_glow_orb_png(
    color_hex: str,
    size: int = 224,
    sigma: float = 0.34,
    peak_alpha: float = 0.85,
    hot_core: bool = False,
) -> Path:
    """Create and cache a continuous dithered Gaussian bloom PNG."""
    cache_dir = _asset_cache_dir("glow_orbs")
    tag = f"g_{color_hex.lstrip('#')}_{size}_{int(sigma*100)}_{int(peak_alpha*100)}_{int(hot_core)}"
    out_path = cache_dir / f"orb_{tag}.png"
    if out_path.exists():
        return out_path

    rng = np.random.default_rng(abs(hash(tag)) % (2**31))
    r, g, b = _hex_to_rgb(color_hex)
    yy, xx = np.mgrid[-1.0:1.0:complex(0, size), -1.0:1.0:complex(0, size)].astype(np.float32)
    dist2 = xx * xx + yy * yy
    dist = np.sqrt(dist2)

    edge_taper = np.clip((1.0 - dist) / 0.25, 0.0, 1.0)
    edge_taper = edge_taper * edge_taper * (3.0 - 2.0 * edge_taper)
    gauss = np.exp(-dist2 / (2.0 * sigma * sigma)) * edge_taper
    alpha = np.clip(gauss * peak_alpha, 0.0, 1.0)

    if hot_core:
        core = np.exp(-dist2 / (2.0 * (sigma * 0.36) ** 2)) * 0.55 * edge_taper
        rr = r + (255.0 - r) * core
        gg = g + (255.0 - g) * core
        bb = b + (255.0 - b) * core
    else:
        rr = np.full_like(dist, float(r))
        gg = np.full_like(dist, float(g))
        bb = np.full_like(dist, float(b))

    rgba = np.stack(
        [
            _dither_u8(rr, rng),
            _dither_u8(gg, rng),
            _dither_u8(bb, rng),
            _dither_u8(alpha * 255.0, rng),
        ],
        axis=-1,
    )
    Image.fromarray(rgba, mode="RGBA").save(out_path)
    return out_path


def make_glow_sprite(
    color_hex: str = CYAN,
    diameter: float = 1.4,
    opacity: float = 0.65,
    sigma: float = 0.34,
    hot_core: bool = False,
) -> ImageMobject:
    """Create a smooth radial Gaussian glow ImageMobject (no banded rings)."""
    p = ensure_glow_orb_png(color_hex, size=224, sigma=sigma, peak_alpha=0.85, hot_core=hot_core)
    im = ImageMobject(str(p))
    im.set_width(diameter)
    im.set_opacity(opacity)
    return im


# ---------------------------------------------------------------------------
# WordBoundary Visual Pointers & Cues
# ---------------------------------------------------------------------------
def spotlight_box(
    mobj,
    color: str = GOLD,
    buff: float = 0.12,
    fill_opacity: float = 0.16,
    stroke_width: float = 1.8,
) -> SurroundingRectangle:
    """Create a soft tinted highlight box around `mobj`."""
    return SurroundingRectangle(
        mobj,
        color=color,
        buff=buff,
        stroke_width=stroke_width,
        fill_color=color,
        fill_opacity=fill_opacity,
        corner_radius=0.08,
    )


def callout_pointer(
    target_point,
    direction=UP,
    length: float = 0.65,
    label=None,
    color: str = GOLD,
    buff: float = 0.08,
) -> VGroup:
    """Create a pointer arrow aimed at `target_point` with an optional tail label."""
    vec = direction / max(1e-6, float(sum(x * x for x in direction) ** 0.5))
    start = target_point + vec * length
    arr = Arrow(start, target_point, color=color, stroke_width=2.1, tip_length=0.17, buff=buff)
    if label is None:
        return VGroup(arr)
    label.next_to(start, direction, buff=0.10)
    return VGroup(arr, label)


def pause_until(scene, tracker, target_frac: float, min_wait: float = 0.08) -> None:
    """Wait smoothly until `target_frac` of the current voiceover clip has elapsed."""
    elapsed = float(scene.renderer.time) - tracker.start_time
    goal = tracker.duration * max(0.0, min(0.95, target_frac))
    delta = goal - elapsed
    if delta > min_wait:
        scene.wait(delta)


def cue_mark(
    scene,
    tracker,
    cues: dict[str, list[str]] | list[str] | str,
    mobj,
    style: str = "shade",
    color: str = GOLD,
    fallback_frac: float = 0.5,
    after: float = 0.0,
    keep: bool = False,
    label=None,
    direction=UP,
    run_time: float = 0.45,
    lead: float = 0.08,
    keep_bag: list | None = None,
) -> tuple[float, object | None]:
    """
    Wait for the spoken word in `cues` (supporting bilingual dicts), then trigger
    a visual cue on `mobj`: 'shade', 'underline', 'circle', 'arrow', 'bracket', 'trace', or 'pop'.
    """
    lang = get_theory_lang()
    if isinstance(cues, dict):
        pats = cues.get(lang) or cues.get("en") or next(iter(cues.values()))
    else:
        pats = cues
    t_hit = tracker.wait_until_word(pats, fallback_frac=fallback_frac, lead=lead, after=after)

    overlay = None
    if style == "shade":
        overlay = spotlight_box(mobj, color=color, buff=0.10, fill_opacity=0.18, stroke_width=1.8)
        scene.play(FadeIn(overlay), Indicate(mobj, color=color, scale_factor=1.06), run_time=run_time)
    elif style == "underline":
        ul = Underline(mobj, color=color, stroke_width=2.4)
        if keep:
            overlay = ul
            scene.play(FadeIn(ul), run_time=run_time)
        else:
            scene.play(ShowPassingFlash(ul.copy().set_color(color), time_width=0.65), run_time=run_time)
    elif style == "circle":
        if keep:
            overlay = Ellipse(
                width=max(0.48, mobj.width + 0.28),
                height=max(0.48, mobj.height + 0.24),
                color=color,
                stroke_width=2.0,
            ).move_to(mobj.get_center())
            scene.play(FadeIn(overlay), Indicate(mobj, color=color, scale_factor=1.08), run_time=run_time)
        else:
            scene.play(Circumscribe(mobj, color=color, time_width=0.8), run_time=run_time)
    elif style == "arrow":
        edge_pt = mobj.get_edge_center(direction)
        overlay = callout_pointer(edge_pt, direction=direction, length=0.58, label=label, color=color, buff=0.08)
        scene.play(FadeIn(overlay), Indicate(mobj, color=color, scale_factor=1.06), run_time=run_time)
    elif style == "bracket":
        br = Brace(mobj, direction=direction, buff=0.07, color=color)
        if label is not None:
            label.next_to(br, direction, buff=0.07)
            overlay = VGroup(br, label)
        else:
            overlay = br
        scene.play(FadeIn(overlay), run_time=run_time)
    elif style == "trace":
        scene.play(ShowPassingFlash(mobj.copy().set_color(color).set_stroke(width=3.6), time_width=0.6), run_time=run_time)
    else:
        scene.play(Indicate(mobj, color=color, scale_factor=1.16), run_time=run_time)

    if overlay is not None:
        if keep:
            if keep_bag is not None:
                keep_bag.append(overlay)
            return t_hit, overlay
        scene.play(FadeOut(overlay), run_time=0.22)
        return t_hit, None
    return t_hit, None


# ---------------------------------------------------------------------------
# Axes, MathTex, Arabic RTL & Safe-Frame Helpers
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def has_latex_toolchain() -> bool:
    return bool(shutil.which("latex") and shutil.which("dvisvgm"))


def safe_math(
    tex: str,
    fallback_text: str | None = None,
    font_size: int = 42,
    color: str = WHITE_INK,
    tex_to_color_map: dict[str, str] | None = None,
) -> Mobject:
    """Create MathTex when LaTeX is installed, or fall back cleanly to styled Text."""
    if has_latex_toolchain():
        if tex_to_color_map:
            mob = MathTex(tex, font_size=font_size, color=color, substrings_to_isolate=list(tex_to_color_map.keys()))
            for token, tok_color in tex_to_color_map.items():
                mob.set_color_by_tex(token, tok_color)
            return mob
        return MathTex(tex, font_size=font_size, color=color)
    return Text(fallback_text or tex, font_size=max(20, int(font_size * 0.68)), color=color)


def make_axes(
    x_range: tuple[float, float, float],
    y_range: tuple[float, float, float],
    x_length: float = 6.2,
    y_length: float = 3.2,
    x_label: str = "x",
    y_label: str = "y",
) -> tuple[Axes, VGroup]:
    """Create thin obsidian axes with MathTex labels."""
    axes = Axes(
        x_range=list(x_range),
        y_range=list(y_range),
        x_length=x_length,
        y_length=y_length,
        axis_config={
            "color": SLATE_DIM,
            "stroke_width": 1.6,
            "include_tip": True,
            "tip_length": 0.2,
            "font_size": 18,
        },
    )
    xl = safe_math(x_label, font_size=26, color=WHITE_INK).next_to(
        axes.x_axis.get_end(), DOWN + RIGHT * 0.15, buff=0.14
    )
    yl = safe_math(y_label, font_size=26, color=WHITE_INK).next_to(
        axes.y_axis.get_end(), UP + RIGHT * 0.12, buff=0.14
    )
    return axes, VGroup(xl, yl)


def fit_to_safe_frame(
    mob: Mobject,
    max_width: float = SAFE_MAX_WIDTH,
    max_height: float = SAFE_MAX_HEIGHT,
    center: Sequence[float] | None = ORIGIN,
) -> Mobject:
    """Scale `mob` to stay comfortably inside the 16:9 safe box without distortion."""
    if mob.width > max_width:
        mob.scale_to_fit_width(max_width)
    if mob.height > max_height:
        mob.scale_to_fit_height(max_height)
    if center is not None:
        mob.move_to(center)
    return mob


def make_chapter_whisper(numeral: str, title: str, accent: str = CYAN) -> VGroup:
    """Create a crisp minimalist chapter mark over pure obsidian black."""
    kicker = Text(numeral, font_size=18, color=accent)
    main = Text(title, font_size=27, color=WHITE_INK)
    rule = Line(LEFT * 1.4, RIGHT * 1.4, color=accent, stroke_width=1.4)
    return VGroup(kicker, main, rule).arrange(DOWN, buff=0.15)


@lru_cache(maxsize=1)
def _get_arabic_font() -> str:
    preferred = ["Cairo", "IBM Plex Sans Arabic", "Noto Sans Arabic", "Tajawal", "Amiri", "Segoe UI", "Arial"]
    try:
        import manimpango
        available = set(manimpango.list_fonts())
        for candidate in preferred:
            if candidate in available:
                return candidate
    except Exception:
        pass
    return "Segoe UI"


def make_arabic_text(
    text: str,
    font_size: int = 34,
    color: str = WHITE_INK,
    weight: str = "NORMAL",
    font: str | None = None,
    line_spacing: float = 1.2,
) -> MarkupText:
    """Create Pango-shaped Arabic/RTL MarkupText (safe against Manim Text small-font clipping)."""
    escaped = html.escape(text)
    markup = f"<b>{escaped}</b>" if str(weight).upper() == "BOLD" else escaped
    return MarkupText(markup, font=font or _get_arabic_font(), font_size=font_size, color=color, line_spacing=line_spacing)


def make_rtl_eq_row(
    ar_label: str,
    tex: str,
    label_color: str = GOLD,
    eq_color: str = WHITE_INK,
    font_size: int = 34,
) -> VGroup:
    """Arrange an equation on the left and its Arabic RTL label cleanly on the right."""
    lbl = make_arabic_text(ar_label, font_size=max(24, int(font_size * 0.78)), color=label_color)
    eq = safe_math(tex, font_size=font_size, color=eq_color)
    return VGroup(eq, lbl).arrange(RIGHT, buff=0.45)
