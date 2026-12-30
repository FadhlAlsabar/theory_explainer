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
import math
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
    Dot,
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
    RoundedRectangle,
    ShowPassingFlash,
    SurroundingRectangle,
    Text,
    UP,
    Underline,
    VGroup,
    VMobject,
    config,
)
from PIL import Image

from .audio import generate_sfx_pack, make_varispeed_wav

# ---------------------------------------------------------------------------
# Obsidian Cinema Palette + Opt-In Accent Moods (Pure #000000 Base Always)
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

OBSIDIAN_MOODS: dict[str, dict[str, str]] = {
    "classic": {
        "bg": BG_BLACK, "primary": CYAN, "gold": GOLD,
        "alert": CORAL, "positive": MINT, "secondary": VIOLET,
        "ink": WHITE_INK, "muted": SLATE_DIM,
    },
    "ember": {
        "bg": BG_BLACK, "primary": "#F59E0B", "gold": "#FCD34D",
        "alert": "#F87171", "positive": "#FB923C", "secondary": "#94A3B8",
        "ink": WHITE_INK, "muted": SLATE_DIM,
    },
    "cyber": {
        "bg": BG_BLACK, "primary": "#34D399", "gold": "#58C4DD",
        "alert": "#F472B6", "positive": "#A78BFA", "secondary": "#E2E8F0",
        "ink": WHITE_INK, "muted": SLATE_DIM,
    },
    "thermal": {
        "bg": BG_BLACK, "primary": "#F87171", "gold": "#F59E0B",
        "alert": "#FDE047", "positive": "#A78BFA", "secondary": "#38BDF8",
        "ink": WHITE_INK, "muted": SLATE_DIM,
    },
}

SAFE_MAX_WIDTH = 12.6
SAFE_MAX_HEIGHT = 6.8

_SFX_CACHE: dict[str, Path] | None = None


def get_palette(mood: str | None = None) -> dict[str, str]:
    """Return active Obsidian accent palette (always preserving #000000 background)."""
    style = load_style_config()
    chosen = (mood or style.get("mood") or "classic").strip().lower()
    base = dict(OBSIDIAN_MOODS.get(chosen, OBSIDIAN_MOODS["classic"]))
    key_map = {
        "accent_primary": "primary",
        "accent_gold": "gold",
        "accent_alert": "alert",
        "accent_positive": "positive",
        "accent_secondary": "secondary",
    }
    for s_key, p_key in key_map.items():
        if s_key in style and isinstance(style[s_key], str):
            base[p_key] = style[s_key]
    base["bg"] = BG_BLACK
    return base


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


def get_theory_voice_lang(default: str | None = None) -> str:
    """Return active voiceover language ('en' or 'ar_fusha') from THEORY_VOICE_LANG (defaults to get_theory_lang())."""
    raw = os.environ.get("THEORY_VOICE_LANG", "").strip().lower()
    if raw:
        return "ar_fusha" if raw in {"ar", "ar_fusha", "ar-fusha", "arabic"} else "en"
    if default is not None:
        d = default.strip().lower()
        return "ar_fusha" if d in {"ar", "ar_fusha", "ar-fusha", "arabic"} else "en"
    return get_theory_lang()


def is_en(default: str = "en") -> bool:
    """Return True when the active THEORY_LANG resolves to English."""
    return get_theory_lang(default=default) == "en"


def bi_text(
    ar_str: str,
    en_str: str,
    font_size: int = 24,
    color: str = WHITE_INK,
    weight: str = "NORMAL",
) -> Mobject:
    """Render English Text when THEORY_LANG=en, or Pango RTL Arabic MarkupText otherwise."""
    if is_en():
        return Text(en_str, font_size=max(15, int(font_size * 0.82)), color=color, weight=weight)
    return make_arabic_text(ar_str, font_size=font_size, color=color, weight=weight)


def make_card(
    width: float = 4.2,
    height: float = 2.4,
    border_color: str = CYAN,
    fill_opacity: float = 0.055,
    corner_radius: float = 0.14,
    stroke_width: float = 1.35,
) -> RoundedRectangle:
    """Restrained obsidian rounded container card without harsh neon fill glare."""
    return RoundedRectangle(
        width=width,
        height=height,
        corner_radius=corner_radius,
        color=border_color,
        stroke_width=stroke_width,
        fill_color=border_color,
        fill_opacity=fill_opacity,
    )


def make_header(
    numeral: str,
    ar_title: str,
    en_title: str,
    accent: str = CYAN,
) -> VGroup:
    """Compact bilingual top bar strictly inside 16:9 safe frame (y=3.16)."""
    kicker = Text(numeral, font_size=18, color=accent, weight="BOLD")
    if is_en():
        title = Text(en_title, font_size=23, color=WHITE_INK, weight="BOLD")
        row = VGroup(kicker, title).arrange(RIGHT, buff=0.28)
        rule_op = 0.45
    else:
        title = make_arabic_text(ar_title, font_size=26, color=WHITE_INK, weight="BOLD")
        sub = Text(en_title, font_size=16, color=SLATE_DIM)
        row = VGroup(sub, title, kicker).arrange(RIGHT, buff=0.30)
        rule_op = 0.55
    if row.width > 12.0:
        row.scale_to_fit_width(12.0)
    rule = Line(LEFT * 6.0, RIGHT * 6.0, color=accent, stroke_width=1.4, stroke_opacity=rule_op)
    hdr = VGroup(row, rule).arrange(DOWN, buff=0.10)
    hdr.move_to(UP * 3.16)
    return hdr


def make_bottom_wave(
    color: str = SLATE_DIM,
    y_pos: float = -3.42,
    x_span: float = 5.8,
    amplitude: float = 0.072,
    spatial_freq: float = 2.5,
    speed: float = 3.0,
    stroke_width: float = 1.8,
    stroke_opacity: float = 0.42,
    n_pts: int = 56,
) -> VMobject:
    """Optional subtle undulating bottom-edge wave over pure #000000 black (opt-in only)."""
    xs = np.linspace(-float(x_span), float(x_span), int(n_pts))
    wave = VMobject(color=color, stroke_width=stroke_width, stroke_opacity=stroke_opacity)
    wave.set_points_smoothly(
        [np.array([float(x), y_pos + amplitude * math.sin(spatial_freq * float(x)), 0.0]) for x in xs]
    )
    t_acc = [0.0]

    def _tick(mob, dt):
        t_acc[0] += dt
        phase = speed * t_acc[0]
        mob.set_points_smoothly(
            [np.array([float(x), y_pos + amplitude * math.sin(spatial_freq * float(x) + phase), 0.0]) for x in xs]
        )

    wave.add_updater(_tick)
    return wave


def _leaf_paths(mobj) -> list[VMobject]:
    """Collect drawable leaf VMobjects with points for exact path sampling."""
    out = [
        m for m in mobj.get_family()
        if isinstance(m, VMobject) and m.has_points() and not m.submobjects
    ]
    if not out and isinstance(mobj, VMobject) and mobj.has_points():
        out.append(mobj)
    return out


def _sample_path_point(path_mobj, u: float) -> np.ndarray:
    """Sample a 3D point strictly along `path_mobj` (single path or multi-segment group) for u in [0, 1]."""
    u_clamped = max(0.0, min(1.0, float(u)))
    if isinstance(path_mobj, VMobject) and path_mobj.has_points() and not path_mobj.submobjects:
        return np.array(path_mobj.point_from_proportion(u_clamped), dtype=float)

    leaves = _leaf_paths(path_mobj)
    if not leaves:
        return np.array(path_mobj.get_center(), dtype=float)
    if len(leaves) == 1:
        return np.array(leaves[0].point_from_proportion(u_clamped), dtype=float)

    lengths = []
    for leaf in leaves:
        try:
            arc_len = float(leaf.get_arc_length())
        except Exception:
            arc_len = float(np.linalg.norm(leaf.get_end() - leaf.get_start()))
        lengths.append(max(1e-6, arc_len))
    total = sum(lengths)
    target = u_clamped * total
    acc = 0.0
    for idx, (leaf, seg_len) in enumerate(zip(leaves, lengths)):
        if target <= acc + seg_len or idx == len(leaves) - 1:
            local_u = max(0.0, min(1.0, (target - acc) / seg_len))
            return np.array(leaf.point_from_proportion(local_u), dtype=float)
        acc += seg_len
    return np.array(leaves[-1].point_from_proportion(1.0), dtype=float)


def _sample_path_normal(path_mobj, u: float, eps: float = 0.01) -> np.ndarray:
    """Compute the 2D unit normal perpendicular to `path_mobj` at proportion `u`."""
    u_c = max(0.0, min(1.0, float(u)))
    u0 = max(0.0, u_c - eps)
    u1 = min(1.0, u_c + eps)
    tan = _sample_path_point(path_mobj, u1) - _sample_path_point(path_mobj, u0)
    tx, ty = float(tan[0]), float(tan[1])
    norm = math.hypot(tx, ty)
    if norm < 1e-6:
        return np.array([0.0, 1.0, 0.0])
    return np.array([-ty / norm, tx / norm, 0.0])


def make_path_flow(
    path_mobj,
    n_pulses: int = 5,
    speed: float = 0.35,
    color: str = CYAN,
    radius: float = 0.045,
    reverse: bool = False,
    glow_tail: bool = True,
    jitter: float = 0.0,
    rate_tracker=None,
) -> VGroup:
    """
    Create charge/current/fluid carriers locked strictly onto `path_mobj`.
    Optional `glow_tail` adds 2 wake dots and `jitter` adds small normal micro-agitation.
    Call `clear_updaters()` before removing/fading out.
    """
    grp = VGroup()
    n_pulses = max(1, int(n_pulses))
    carriers = []
    for idx in range(n_pulses):
        head = Dot(ORIGIN, radius=radius, color=color, fill_opacity=0.95)
        grp.add(head)
        wakes = []
        if glow_tail:
            w1 = Dot(ORIGIN, radius=radius * 0.68, color=color, fill_opacity=0.52)
            w2 = Dot(ORIGIN, radius=radius * 0.44, color=color, fill_opacity=0.26)
            grp.add(w1, w2)
            wakes = [w1, w2]
        carriers.append((idx, head, wakes))

    state = [0.0, 0.0]  # [dist_phase, clock_t]
    trail_step = 0.022
    dir_sign = -1.0 if reverse else 1.0

    def _tick(mob, dt):
        spd = float(rate_tracker.get_value()) if rate_tracker is not None else float(speed)
        state[0] += dt * spd * dir_sign
        state[1] += dt
        dist_phase, clock_t = state
        for idx, head, wakes in carriers:
            base_u = (idx / n_pulses + dist_phase) % 1.0
            pt = _sample_path_point(path_mobj, base_u)
            if jitter > 0.0:
                n_vec = _sample_path_normal(path_mobj, base_u)
                pt = pt + n_vec * (float(jitter) * math.sin(14.0 * clock_t + idx * 2.1))
            head.move_to(pt)
            for k, wk in enumerate(wakes, start=1):
                u_wake = base_u - dir_sign * k * trail_step
                if 0.0 <= u_wake <= 1.0:
                    w_pt = _sample_path_point(path_mobj, u_wake)
                    if jitter > 0.0:
                        w_norm = _sample_path_normal(path_mobj, u_wake)
                        w_pt = w_pt + w_norm * (float(jitter) * math.sin(14.0 * clock_t + idx * 2.1 - k * 0.4))
                    wk.move_to(w_pt)
                else:
                    wk.move_to(pt)

    _tick(grp, 0.0)
    grp.add_updater(_tick)
    return grp


def make_path_wave(
    path_mobj,
    amplitude: float = 0.085,
    cycles: float = 3.0,
    speed: float = 3.5,
    color: str = CYAN,
    stroke_width: float = 2.0,
    stroke_opacity: float = 0.85,
    n_samples: int = 48,
    standing: bool = False,
    amp_tracker=None,
    taper: bool = True,
) -> VMobject:
    """
    Overlay an AC/electromagnetic/mechanical wave strictly along `path_mobj` (line, arc, or Bezier)
    anchored cleanly to both path endpoints via normal displacement.
    """
    us = np.linspace(0.0, 1.0, max(12, int(n_samples)))
    wave = VMobject(color=color, stroke_width=stroke_width, stroke_opacity=stroke_opacity)
    clock = [0.0]

    def _compute_pts(t_val: float) -> list[np.ndarray]:
        amp = float(amp_tracker.get_value()) if amp_tracker is not None else float(amplitude)
        pts = []
        for u in us:
            uf = float(u)
            base_pt = _sample_path_point(path_mobj, uf)
            n_vec = _sample_path_normal(path_mobj, uf)
            env = (math.sin(math.pi * uf) ** 0.55) if taper else 1.0
            if standing:
                disp = amp * env * math.sin(2.0 * math.pi * float(cycles) * uf) * math.cos(float(speed) * t_val)
            else:
                disp = amp * env * math.sin(2.0 * math.pi * float(cycles) * uf - float(speed) * t_val)
            pts.append(base_pt + n_vec * disp)
        return pts

    def _tick(mob, dt):
        clock[0] += dt
        mob.set_points_smoothly(_compute_pts(clock[0]))

    wave.set_points_smoothly(_compute_pts(0.0))
    wave.add_updater(_tick)
    return wave


def make_signal_packets(
    path_mobj,
    n_packets: int = 3,
    packet_len: float = 0.10,
    speed: float = 0.38,
    color: str = MINT,
    stroke_width: float = 4.0,
    stroke_opacity: float = 0.95,
    reverse: bool = False,
    rate_tracker=None,
) -> VGroup:
    """
    Create luminous information/signal/control packets gliding along the exact centerline
    of `path_mobj` (handles 90-degree corners and curved paths cleanly).
    """
    n_packets = max(1, int(n_packets))
    pkt_len = max(0.02, min(0.45, float(packet_len)))
    span = 1.0 + pkt_len
    pts_per_pkt = 10
    grp = VGroup()
    segments = []
    for idx in range(n_packets):
        seg = VMobject(color=color, stroke_width=stroke_width, stroke_opacity=stroke_opacity)
        grp.add(seg)
        segments.append((idx, seg))

    phase = [0.0]

    def _tick(mob, dt):
        spd = float(rate_tracker.get_value()) if rate_tracker is not None else float(speed)
        phase[0] += dt * spd
        for idx, seg in segments:
            head_raw = (idx / n_packets + phase[0]) * span % span
            a = max(0.0, min(1.0, head_raw - pkt_len))
            b = max(0.0, min(1.0, head_raw))
            if reverse:
                u0, u1 = 1.0 - a, 1.0 - b
            else:
                u0, u1 = a, b
            if abs(u1 - u0) <= 1e-4:
                pt = _sample_path_point(path_mobj, u0)
                seg.set_points_as_corners([pt, pt.copy()])
            else:
                pts = [_sample_path_point(path_mobj, float(u)) for u in np.linspace(u0, u1, pts_per_pkt)]
                seg.set_points_as_corners(pts)

    _tick(grp, 0.0)
    grp.add_updater(_tick)
    return grp


def _asset_cache_dir(subdir: str) -> Path:
    media_dir = Path(config.media_dir) if getattr(config, "media_dir", None) else Path(tempfile.gettempdir()) / "theory_explainer"
    out = media_dir / subdir
    out.mkdir(parents=True, exist_ok=True)
    return out


_MANIM_CONCAT_PATCHED = False


def _patch_manim_concat_apostrophe() -> None:
    """Idempotently escape unescaped single quotes in ManimCE concat manifest paths (e.g. Windows user dirs)."""
    global _MANIM_CONCAT_PATCHED
    if _MANIM_CONCAT_PATCHED:
        return
    try:
        import manim.scene.scene_file_writer as _sfw

        raw_attr = _sfw.SceneFileWriter.__dict__.get("_concat_manifest_bytes")
        orig_fn = raw_attr.__func__ if isinstance(raw_attr, staticmethod) else _sfw.SceneFileWriter._concat_manifest_bytes
        if getattr(orig_fn, "_theory_explainer_patched", False):
            _MANIM_CONCAT_PATCHED = True
            return

        def _escape_concat_line(line: str) -> str:
            if not line.startswith("file '") or not line.rstrip("\r\n").endswith("'"):
                return line
            eol = line[len(line.rstrip("\r\n")):]
            body = line.rstrip("\r\n")[6:-1]
            # Temporarily protect already-escaped '\'' sequences, escape bare ', then restore.
            sentinel = "\x00ESC_QUOTE\x00"
            body = body.replace("'\\''", sentinel)
            body = body.replace("'", "'\\''")
            body = body.replace(sentinel, "'\\''")
            return f"file '{body}'{eol}"

        def _safe_concat_manifest(input_files):
            data = orig_fn(input_files)
            if isinstance(data, bytes):
                txt = data.decode("utf-8", errors="replace")
                fixed = "".join(_escape_concat_line(ln) for ln in txt.splitlines(keepends=True))
                return fixed.encode("utf-8")
            return data

        _safe_concat_manifest._theory_explainer_patched = True  # type: ignore[attr-defined]
        _sfw.SceneFileWriter._concat_manifest_bytes = staticmethod(_safe_concat_manifest)
        _MANIM_CONCAT_PATCHED = True
    except Exception:
        pass


def configure_stage(
    scene,
    default_lang: str = "en",
    bg_color: str | None = None,
    bottom_wave: bool = False,
    wave_color: str | None = None,
    project_dir: str | Path | None = None,
    mood: str | None = None,
    custom_sfx_dir: str | Path | None = None,
    sfx_mode: str | None = None,
    voice_lang: str | None = None,
) -> str:
    """Apply pure #000000 canvas (zero background dots; optional edge wave if opted in), init Real/custom SFX, and bind voice."""
    global _SFX_CACHE
    _patch_manim_concat_apostrophe()
    style = load_style_config()
    canvas = bg_color or style.get("bg_color", BG_BLACK)
    config.background_color = canvas
    if getattr(scene, "camera", None) is not None:
        scene.camera.background_color = canvas

    sfx_override = Path(custom_sfx_dir) if custom_sfx_dir else (Path(style["custom_sfx_dir"]) if style.get("custom_sfx_dir") else None)
    eff_sfx_mode = (sfx_mode or style.get("sfx_mode") or "real").strip().lower()
    prefer_real = eff_sfx_mode != "synth"
    if _SFX_CACHE is None or sfx_override is not None or sfx_mode is not None:
        _SFX_CACHE = generate_sfx_pack(_asset_cache_dir("sfx_pack"), custom_sfx_dir=sfx_override, prefer_real=prefer_real)

    lang = get_theory_lang(default=default_lang)
    v_lang = get_theory_voice_lang(default=voice_lang or lang)
    scene._visual_lang = lang
    scene._voice_lang = v_lang
    preset = style.get("voice_ar", "ar-fusha") if v_lang == "ar_fusha" else style.get("voice_en", "en-human")
    scene.set_speech_service(lang=preset)
    scene._active_focus_cue = None
    scene._sfx_play_counts = {}
    scene._stage_palette = get_palette(mood=mood)

    if project_dir is not None:
        vo_dir = Path(project_dir) / ("m_ar" if v_lang == "ar_fusha" else "m_en") / "voiceovers"
        vo_dir.mkdir(parents=True, exist_ok=True)
        scene._vo_cache_dir = vo_dir

    if bottom_wave or style.get("bottom_wave", False):
        wave = make_bottom_wave(color=wave_color or style.get("wave_color", SLATE_DIM))
        if hasattr(scene, "add_fixed_in_frame_mobjects"):
            scene.add_fixed_in_frame_mobjects(wave)
        else:
            scene.add(wave)
        scene._bottom_wave = wave

    return lang


def speak(
    scene,
    scripts: dict[str, dict],
    key: str,
    emotion: str | None = None,
    post_wait: float = 0.55,
    default_lang: str = "en",
):
    """Context manager playing `scripts[key]` in the active voice language (THEORY_VOICE_LANG or THEORY_LANG)."""
    lang = getattr(scene, "_voice_lang", None) or get_theory_voice_lang(default=default_lang)
    entry = scripts[key]
    emo = emotion or entry.get("emotion", "warm")
    text = entry.get(lang) or entry.get("en") or next(iter(v for k, v in entry.items() if k != "emotion"))
    return scene.voiceover(text=text, emotion=emo, post_wait=post_wait)


_AUTO_VARISPEED_RING: tuple[float, ...] = (0.0, -0.025, 0.022, -0.015, 0.030)


def play_sfx(scene, name: str, gain_db: float = 0.0, varispeed: float | str = "auto") -> None:
    """Attach a 48kHz Real CC0 (or custom/synth) SFX WAV with deterministic auto micro-varispeed."""
    global _SFX_CACHE
    if _SFX_CACHE is None:
        style = load_style_config()
        eff_mode = str(style.get("sfx_mode") or "real").strip().lower()
        sfx_override = Path(style["custom_sfx_dir"]) if style.get("custom_sfx_dir") else None
        _SFX_CACHE = generate_sfx_pack(_asset_cache_dir("sfx_pack"), custom_sfx_dir=sfx_override, prefer_real=(eff_mode != "synth"))
    wav_path = _SFX_CACHE.get(name)
    if wav_path is not None and wav_path.exists():
        if isinstance(varispeed, str) and varispeed.strip().lower() == "auto":
            counts = getattr(scene, "_sfx_play_counts", None)
            if not isinstance(counts, dict):
                counts = {}
                scene._sfx_play_counts = counts
            idx = int(counts.get(name, 0))
            counts[name] = idx + 1
            vs_val = _AUTO_VARISPEED_RING[idx % len(_AUTO_VARISPEED_RING)]
        else:
            vs_val = float(varispeed)
        if abs(vs_val) > 0.005:
            ratio = 1.0 + vs_val
            tag = f"{wav_path.stem}_vs{int(round(ratio * 1000))}.wav"
            vs_path = _asset_cache_dir("sfx_pack") / tag
            wav_path = make_varispeed_wav(wav_path, vs_path, ratio=ratio)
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
    opacity: float = 0.28,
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
    fill_opacity: float = 0.12,
    stroke_width: float = 1.6,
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


def _resolve_cue_pats(cues: dict[str, list[str]] | list[str] | str, scene=None):
    lang = (getattr(scene, "_voice_lang", None) if scene is not None else None) or get_theory_voice_lang()
    if isinstance(cues, dict):
        return cues.get(lang) or cues.get("en") or next(iter(cues.values()))
    return cues


def _is_fixed_in_frame(scene, mobj) -> bool:
    fixed = getattr(scene, "fixed_in_frame_mobjects", None)
    if not fixed:
        return False
    return any(mobj is f or mobj in f.get_family() for f in fixed)


def _register_overlay(scene, overlay, is_fixed: bool) -> None:
    if is_fixed and hasattr(scene, "add_fixed_in_frame_mobjects"):
        scene.add_fixed_in_frame_mobjects(overlay)


def _unregister_overlay(scene, overlay, is_fixed: bool) -> None:
    if is_fixed and hasattr(scene, "remove_fixed_in_frame_mobjects"):
        try:
            scene.remove_fixed_in_frame_mobjects(overlay)
        except Exception:
            pass


def _overlay_still_present(scene, overlay, is_fixed: bool) -> bool:
    if overlay in getattr(scene, "mobjects", []):
        return True
    if is_fixed and overlay in getattr(scene, "fixed_in_frame_mobjects", []):
        return True
    return False


def _as_peer_list(peers) -> list:
    if peers is None:
        return []
    if isinstance(peers, (list, tuple, set)):
        return [m for m in peers if m is not None]
    return [peers]


def _capture_leaf_styles(mobj) -> list[tuple]:
    """Snapshot leaf VMobject color/fill/stroke so Mode B brightening restores cleanly."""
    saved = []
    for leaf in mobj.get_family():
        if getattr(leaf, "submobjects", None):
            continue
        if not (hasattr(leaf, "get_color") and hasattr(leaf, "set_fill") and hasattr(leaf, "set_stroke")):
            continue
        try:
            col = leaf.get_color().to_hex()
            bf = float(leaf.get_fill_opacity())
            bs = float(leaf.get_stroke_opacity())
            sw = float(leaf.get_stroke_width())
            saved.append((leaf, col, bf, bs, sw))
        except Exception:
            pass
    return saved


def _restore_focus_state(prev: dict, skip_peers: set[int] | None = None) -> list:
    """Build smooth animations restoring dimmed peers and/or brightened leaves from `prev`."""
    from .motion import _opacity_anims_for_mob

    anims = []
    skip_ids = skip_peers or set()
    for p in prev.get("dimmed_peers") or []:
        if id(p) in skip_ids:
            continue
        anims.extend(_opacity_anims_for_mob(p, 1.0))
    for leaf, col, bf, bs, sw in prev.get("brightened_leaves") or []:
        try:
            anims.append(
                leaf.animate.set_color(col).set_fill(opacity=bf).set_stroke(opacity=bs, width=sw)
            )
        except Exception:
            pass
    return anims


def release_focus(scene, run_time: float = 0.30) -> None:
    """Fade out the active steady focus cue and smoothly restore dimmed peers or brightened target."""
    prev = getattr(scene, "_active_focus_cue", None)
    if not isinstance(prev, dict):
        scene._active_focus_cue = None
        return
    overlay = prev.get("overlay")
    is_fixed = bool(prev.get("is_fixed", False))
    scene._active_focus_cue = None
    anims = []
    if overlay is not None and _overlay_still_present(scene, overlay, is_fixed):
        anims.append(FadeOut(overlay))
    anims.extend(_restore_focus_state(prev))
    if anims:
        scene.play(*anims, run_time=run_time)
    if overlay is not None:
        _unregister_overlay(scene, overlay, is_fixed)


def _build_focus_overlay(mobj, style: str, color: str, label=None, direction=UP):
    if style == "underline":
        return Underline(mobj, color=color, stroke_width=2.6)
    if style == "circle":
        return Ellipse(
            width=max(0.48, mobj.width + 0.28),
            height=max(0.48, mobj.height + 0.24),
            color=color,
            stroke_width=2.0,
        ).move_to(mobj.get_center())
    if style == "arrow":
        edge_pt = mobj.get_edge_center(direction)
        return callout_pointer(edge_pt, direction=direction, length=0.58, label=label, color=color, buff=0.08)
    if style == "bracket":
        br = Brace(mobj, direction=direction, buff=0.07, color=color)
        if label is not None:
            label.next_to(br, direction, buff=0.07)
            return VGroup(br, label)
        return br
    if style == "trace":
        return mobj.copy().set_color(color).set_stroke(width=3.2)
    if style == "soft_shade":
        return spotlight_box(mobj, color=color, buff=0.10, fill_opacity=0.15, stroke_width=0.0)
    return spotlight_box(mobj, color=color, buff=0.10, fill_opacity=0.09, stroke_width=2.0)


def cue_mark(
    scene,
    tracker,
    cues: dict[str, list[str]] | list[str] | str,
    mobj,
    style: str = "shade",
    color: str = GOLD,
    fallback_frac: float = 0.5,
    after: float | None = None,
    keep: bool = False,
    hold: bool = True,
    until_words: dict[str, list[str]] | list[str] | str | None = None,
    until_frac: float | None = None,
    persist_across_beats: bool = False,
    label=None,
    direction=UP,
    run_time: float = 0.45,
    lead: float = 0.08,
    keep_bag: list | None = None,
    focus_mode: str | None = None,
    peers=None,
    dim_opacity: float = 0.22,
    brighten: bool = False,
) -> tuple[float, object | None]:
    """
    Wait for the spoken word in `cues`, then apply a STEADY, non-flashing highlight to `mobj`.
    Choose strictly ONE steady focus mode per cue (never pulsing/flashing or scaling up):
      - `focus_mode="dim_shade"` (auto when `peers` is passed): dim `peers` to `dim_opacity`
        and place a steady borderless soft shade over `mobj` (target stays at normal brightness).
      - `focus_mode="bright_frame"` (default without `peers`): keep background un-dimmed and
        place a steady highlight frame on `mobj` (optionally `brighten=True` for a steady,
        non-pulsing tint toward white).
    With `hold=True` (default), the cue stays locked on `mobj` until replaced, dismissed by
    `until_words`/`until_frac` or `release_focus()`, or cleared when `speak(...)` ends.
    """
    from .motion import _opacity_anims_for_mob

    after_t = float(after) if after is not None else float(getattr(tracker, "_last_cue_time", 0.0))
    pats = _resolve_cue_pats(cues, scene=scene)
    t_hit = tracker.wait_until_word(pats, fallback_frac=fallback_frac, lead=lead, after=after_t)
    tracker._last_cue_time = max(float(getattr(tracker, "_last_cue_time", 0.0)), t_hit)

    eff_mode = (focus_mode or ("dim_shade" if peers is not None else "bright_frame")).strip().lower()
    if eff_mode not in {"dim_shade", "bright_frame"}:
        eff_mode = "dim_shade" if peers is not None else "bright_frame"
    peer_list = _as_peer_list(peers) if eff_mode == "dim_shade" else []
    peer_ids = {id(p) for p in peer_list}

    if hold or keep:
        overlay_style = "soft_shade" if (eff_mode == "dim_shade" and style == "shade") else style
        overlay = _build_focus_overlay(mobj, style=overlay_style, color=color, label=label, direction=direction)
        is_fixed = _is_fixed_in_frame(scene, mobj)
        _register_overlay(scene, overlay, is_fixed)

        prev = getattr(scene, "_active_focus_cue", None)
        anims = [FadeIn(overlay)]
        prev_overlay = None
        prev_fixed = False
        if isinstance(prev, dict):
            cand = prev.get("overlay")
            cand_fixed = bool(prev.get("is_fixed", False))
            if cand is not None and _overlay_still_present(scene, cand, cand_fixed):
                prev_overlay = cand
                prev_fixed = cand_fixed
                anims.append(FadeOut(prev_overlay))
            anims.extend(_restore_focus_state(prev, skip_peers=peer_ids))

        brightened_leaves: list[tuple] = []
        if eff_mode == "dim_shade":
            for p in peer_list:
                if p is not mobj:
                    anims.extend(_opacity_anims_for_mob(p, dim_opacity))
            anims.extend(_opacity_anims_for_mob(mobj, 1.0))
        else:
            anims.extend(_opacity_anims_for_mob(mobj, 1.0))
            if brighten:
                brightened_leaves = _capture_leaf_styles(mobj)
                for leaf, col, bf, bs, sw in brightened_leaves:
                    b_col = blend_hex(col, WHITE_INK, 0.28)
                    try:
                        anims.append(
                            leaf.animate.set_color(b_col).set_fill(opacity=bf).set_stroke(
                                opacity=min(1.0, bs), width=sw * 1.12
                            )
                        )
                    except Exception:
                        pass

        scene.play(*anims, run_time=run_time)
        if prev_overlay is not None:
            _unregister_overlay(scene, prev_overlay, prev_fixed)

        if keep:
            if keep_bag is not None:
                keep_bag.append(overlay)
            scene._active_focus_cue = None
            return t_hit, overlay

        scene._active_focus_cue = {
            "overlay": overlay,
            "target": mobj,
            "style": overlay_style,
            "color": color,
            "is_fixed": is_fixed,
            "auto_release": not persist_across_beats,
            "focus_mode": eff_mode,
            "dimmed_peers": peer_list if eff_mode == "dim_shade" else [],
            "brightened_leaves": brightened_leaves,
        }

        if until_words is not None or until_frac is not None:
            if until_words is not None:
                end_pats = _resolve_cue_pats(until_words, scene=scene)
                t_end = tracker.wait_until_word(
                    end_pats,
                    fallback_frac=until_frac if until_frac is not None else 0.90,
                    lead=lead,
                    after=t_hit + 0.20,
                )
                tracker._last_cue_time = max(float(getattr(tracker, "_last_cue_time", 0.0)), t_end)
            elif until_frac is not None:
                pause_until(scene, tracker, until_frac)
            release_focus(scene, run_time=0.30)
            return t_hit, None

        return t_hit, overlay

    # Non-held steady cue (`hold=False`): calm fade-in / brief hold / fade-out (no flash or pop).
    if isinstance(getattr(scene, "_active_focus_cue", None), dict):
        release_focus(scene, run_time=0.22)

    if style == "trace":
        scene.play(ShowPassingFlash(mobj.copy().set_color(color).set_stroke(width=3.2), time_width=0.6), run_time=run_time)
        return t_hit, None

    overlay_style = "soft_shade" if (eff_mode == "dim_shade" and style == "shade") else style
    overlay = _build_focus_overlay(mobj, style=overlay_style, color=color, label=label, direction=direction)
    is_fixed = _is_fixed_in_frame(scene, mobj)
    _register_overlay(scene, overlay, is_fixed)
    scene.play(FadeIn(overlay), run_time=run_time)
    scene.wait(0.65)
    scene.play(FadeOut(overlay), run_time=0.28)
    _unregister_overlay(scene, overlay, is_fixed)
    return t_hit, None


def cue_focus(
    scene,
    tracker,
    cues: dict[str, list[str]] | list[str] | str,
    mobj,
    style: str = "shade",
    color: str = GOLD,
    fallback_frac: float = 0.5,
    after: float | None = None,
    until_words: dict[str, list[str]] | list[str] | str | None = None,
    until_frac: float | None = None,
    persist_across_beats: bool = False,
    label=None,
    direction=UP,
    run_time: float = 0.45,
    lead: float = 0.08,
    focus_mode: str | None = None,
    peers=None,
    dim_opacity: float = 0.22,
    brighten: bool = False,
) -> tuple[float, object | None]:
    """Explicit alias for sustained steady topic-locked highlighting via `cue_mark(..., hold=True)`."""
    return cue_mark(
        scene,
        tracker,
        cues,
        mobj,
        style=style,
        color=color,
        fallback_frac=fallback_frac,
        after=after,
        keep=False,
        hold=True,
        until_words=until_words,
        until_frac=until_frac,
        persist_across_beats=persist_across_beats,
        label=label,
        direction=direction,
        run_time=run_time,
        lead=lead,
        focus_mode=focus_mode,
        peers=peers,
        dim_opacity=dim_opacity,
        brighten=brighten,
    )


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
