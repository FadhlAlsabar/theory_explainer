"""
Measured Motion Curves, Continuous Carry Transitions, Restrained Camera Grammar,
and GSAP-Inspired 3Blue1Brown Motion Engine for theory-explainer.

- Measured & GSAP-compatible rate functions (pure [0, 1] -> [0, 1]):
    snap_expo_out(t)     -> t80 ~= 0.23 snappy arrival
    whip_expo_in_out(t)  -> symmetric exponential whip for zooms & morphs
    ease_out_cubic(t)    -> smooth deceleration
    spring_rate(...)     -> normalized damped harmonic oscillator curve
    expo_in / expo_out / expo_in_out / power_ease / sine_ease / circ_ease
    back_ease / elastic_ease / slow_mo / cubic_bezier / gsap_ease(spec)
- GSAP Utilities & Interactive 3B1B Primitives:
    remap, stagger_delays, animate_along_path, draw_stroke_segment,
    make_curve_tracer, play_curve_trace, stagger_play, flip_layout,
    make_interactive_slider
- 5 Continuous Carry Transitions (zero slide-swap resets):
    carry_morph, carry_iris, carry_zoom_through, carry_gather_seal, carry_bracket_swap
- Restrained 3B1B Camera Helpers (NO camera shake, NO handheld float):
    camera_glide, camera_snap_to
"""

from __future__ import annotations

import math
import re
from typing import Callable, Iterable

import numpy as np
from manim import (
    Arrow,
    Circle,
    DashedLine,
    DecimalNumber,
    Dot,
    DOWN,
    FadeIn,
    FadeOut,
    Group,
    GrowFromPoint,
    LEFT,
    LaggedStart,
    Line,
    ORIGIN,
    RIGHT,
    ReplacementTransform,
    RoundedRectangle,
    Succession,
    Text,
    Transform,
    UP,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    ValueTracker,
    Wait,
    always_redraw,
    config,
)


def ease_out_cubic(t: float) -> float:
    """Clean cubic deceleration curve in [0, 1]."""
    x = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - x) ** 3


def snap_expo_out(t: float, k: float = 7.0) -> float:
    """Fast snappy exponential arrival curve reaching 80% progress at t ~= 0.23."""
    x = max(0.0, min(1.0, float(t)))
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    return (1.0 - math.exp(-k * x)) / (1.0 - math.exp(-k))


def whip_expo_in_out(t: float, k: float = 10.0) -> float:
    """Symmetric exponential whip S-curve for purposeful camera moves & morphs."""
    x = max(0.0, min(1.0, float(t)))
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    base_min = math.pow(2.0, -k)
    if x < 0.5:
        raw = 0.5 * math.pow(2.0, k * (2.0 * x - 1.0))
        lo = 0.5 * base_min
        return max(0.0, (raw - lo) / (1.0 - 2.0 * lo))
    raw = 1.0 - 0.5 * math.pow(2.0, -k * (2.0 * x - 1.0))
    lo = 0.5 * base_min
    return min(1.0, (raw - lo) / (1.0 - 2.0 * lo))


def spring_rate(stiffness: float = 180.0, damping: float = 18.0, mass: float = 1.0) -> Callable[[float], float]:
    """
    Build a normalized spring rate function returning ~0 at t=0 and 1 at t=1.
    Values may slightly overshoot 1.0 when underdamped (authentic physical settle).
    """
    w0 = math.sqrt(max(1.0, stiffness) / max(0.05, mass))
    zeta = max(0.05, damping) / (2.0 * math.sqrt(max(1.0, stiffness) * max(0.05, mass)))

    def _raw(tau: float) -> float:
        if zeta < 1.0:
            wd = w0 * math.sqrt(1.0 - zeta * zeta)
            return 1.0 - math.exp(-zeta * w0 * tau) * (
                math.cos(wd * tau) + (zeta * w0 / wd) * math.sin(wd * tau)
            )
        if abs(zeta - 1.0) < 1e-4:
            return 1.0 - math.exp(-w0 * tau) * (1.0 + w0 * tau)
        sq = math.sqrt(zeta * zeta - 1.0)
        r1 = -w0 * (zeta - sq)
        r2 = -w0 * (zeta + sq)
        c1 = r2 / (r2 - r1)
        c2 = -r1 / (r2 - r1)
        return 1.0 - (c1 * math.exp(r1 * tau) + c2 * math.exp(r2 * tau))

    end_val = max(1e-4, _raw(1.0))

    def _fn(t: float) -> float:
        x = max(0.0, min(1.0, float(t)))
        if x <= 0.0:
            return 0.0
        if x >= 1.0:
            return 1.0
        return _raw(x) / end_val

    return _fn


# ---------------------------------------------------------------------------
# GSAP-Inspired Easing Library & Custom Cubic-Bezier (Exact [0, 1] -> [0, 1])
# ---------------------------------------------------------------------------
def _clamp01(t: float) -> float:
    return max(0.0, min(1.0, float(t)))


def expo_in(t: float, k: float = 10.0) -> float:
    """Gentle creep near the x-axis followed by a steep exponential takeoff (`expo.in`)."""
    x = _clamp01(t)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    base = math.pow(2.0, -k)
    return (math.pow(2.0, k * (x - 1.0)) - base) / (1.0 - base)


def expo_out(t: float, k: float = 10.0) -> float:
    """Rapid exponential launch settling cleanly onto the target (`expo.out`)."""
    x = _clamp01(t)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    base = math.pow(2.0, -k)
    return (1.0 - math.pow(2.0, -k * x)) / (1.0 - base)


def expo_in_out(t: float, k: float = 10.0) -> float:
    """Symmetric exponential S-curve (`expo.inOut`)."""
    return whip_expo_in_out(t, k=k)


def power_ease(power: int = 2, mode: str = "out") -> Callable[[float], float]:
    """Build GSAP `power1`..`power4` ease in `.in`, `.out`, or `.inOut` (degree = power + 1)."""
    deg = max(1, int(power) + 1)
    m = mode.lower()

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if m == "in":
            return x ** deg
        if m in {"inout", "in_out"}:
            if x < 0.5:
                return 0.5 * ((2.0 * x) ** deg)
            return 1.0 - 0.5 * ((2.0 * (1.0 - x)) ** deg)
        return 1.0 - ((1.0 - x) ** deg)

    return _fn


def sine_ease(mode: str = "inOut") -> Callable[[float], float]:
    """Smooth sinusoidal easing (`sine.in`, `sine.out`, `sine.inOut`)."""
    m = mode.lower()

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if m == "in":
            return 1.0 - math.cos(x * math.pi * 0.5)
        if m == "out":
            return math.sin(x * math.pi * 0.5)
        return 0.5 * (1.0 - math.cos(math.pi * x))

    return _fn


def circ_ease(mode: str = "inOut") -> Callable[[float], float]:
    """Circular quarter-arc easing (`circ.in`, `circ.out`, `circ.inOut`)."""
    m = mode.lower()

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if m == "in":
            return 1.0 - math.sqrt(max(0.0, 1.0 - x * x))
        if m == "out":
            u = x - 1.0
            return math.sqrt(max(0.0, 1.0 - u * u))
        if x < 0.5:
            return 0.5 * (1.0 - math.sqrt(max(0.0, 1.0 - (2.0 * x) ** 2)))
        return 0.5 * (math.sqrt(max(0.0, 1.0 - (-2.0 * x + 2.0) ** 2)) + 1.0)

    return _fn


def back_ease(mode: str = "out", overshoot: float = 1.70158) -> Callable[[float], float]:
    """Anticipatory pullback or subtle overshoot settle (`back.in`, `back.out`, `back.inOut`)."""
    s = float(overshoot)
    m = mode.lower()

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if x <= 0.0:
            return 0.0
        if x >= 1.0:
            return 1.0
        if m == "in":
            return x * x * ((s + 1.0) * x - s)
        if m in {"inout", "in_out"}:
            s2 = s * 1.525
            if x < 0.5:
                u = 2.0 * x
                return 0.5 * (u * u * ((s2 + 1.0) * u - s2))
            u = 2.0 * x - 2.0
            return 0.5 * (u * u * ((s2 + 1.0) * u + s2) + 2.0)
        u = x - 1.0
        return u * u * ((s + 1.0) * u + s) + 1.0

    return _fn


def elastic_ease(mode: str = "out", amplitude: float = 1.0, period: float = 0.3) -> Callable[[float], float]:
    """Restrained harmonic ring easing (`elastic.in`, `elastic.out`, `elastic.inOut`)."""
    amp = max(1.0, float(amplitude))
    per = max(0.05, float(period))
    m = mode.lower()
    tau = 2.0 * math.pi
    shift = (per / tau) * math.asin(1.0 / amp)

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if x <= 0.0:
            return 0.0
        if x >= 1.0:
            return 1.0
        if m == "in":
            u = x - 1.0
            return -(amp * math.pow(2.0, 10.0 * u) * math.sin((u - shift) * tau / per))
        if m in {"inout", "in_out"}:
            p2 = per * 1.5
            s2 = (p2 / tau) * math.asin(1.0 / amp)
            u = 2.0 * x - 1.0
            if u < 0.0:
                return -0.5 * amp * math.pow(2.0, 10.0 * u) * math.sin((u - s2) * tau / p2)
            return 0.5 * amp * math.pow(2.0, -10.0 * u) * math.sin((u - s2) * tau / p2) + 1.0
        return amp * math.pow(2.0, -10.0 * x) * math.sin((x - shift) * tau / per) + 1.0

    return _fn


def slow_mo(linear_ratio: float = 0.5, power: float = 0.7) -> Callable[[float], float]:
    """
    GSAP SlowMo ease: crisp entry -> slow-motion inspection cruise across the
    middle focus window -> crisp exit. Ideal for hovering near inflection points.
    """
    r = max(0.0, min(0.99, float(linear_ratio)))
    p = max(0.05, float(power))
    r1 = (1.0 - r) * 0.5
    r2 = 1.0 - r1

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if x <= 0.0:
            return 0.0
        if x >= 1.0:
            return 1.0
        if x < r1:
            return r1 * (1.0 - math.pow(1.0 - x / r1, 1.0 + p * 2.0))
        if x > r2:
            return 1.0 - r1 * (1.0 - math.pow((x - r2) / r1, 1.0 + p * 2.0))
        return r1 + ((x - r1) / max(1e-6, r2 - r1)) * r

    return _fn


def cubic_bezier(x1: float, y1: float, x2: float, y2: float) -> Callable[[float], float]:
    """Exact cubic-bezier(x1, y1, x2, y2) solver (GSAP CustomEase / CSS timing)."""
    cx1, cy1, cx2, cy2 = max(0.0, min(1.0, float(x1))), float(y1), max(0.0, min(1.0, float(x2))), float(y2)

    def _bezier(u: float, a: float, b: float) -> float:
        inv = 1.0 - u
        return 3.0 * inv * inv * u * a + 3.0 * inv * u * u * b + u * u * u

    def _bezier_dx(u: float) -> float:
        inv = 1.0 - u
        return 3.0 * inv * inv * cx1 + 6.0 * inv * u * (cx2 - cx1) + 3.0 * u * u * (1.0 - cx2)

    def _fn(t: float) -> float:
        x = _clamp01(t)
        if x <= 0.0:
            return 0.0
        if x >= 1.0:
            return 1.0
        lo, hi, u = 0.0, 1.0, x
        for _ in range(8):
            err = _bezier(u, cx1, cx2) - x
            if abs(err) < 1e-6:
                break
            dx = _bezier_dx(u)
            if abs(dx) > 1e-5:
                u_next = u - err / dx
                if lo <= u_next <= hi:
                    u = u_next
                    continue
            if err < 0.0:
                lo = u
            else:
                hi = u
            u = 0.5 * (lo + hi)
        return _bezier(u, cy1, cy2)

    return _fn


_EASE_RE = re.compile(r"^([a-z0-9_.-]+)(?:\(([^)]*)\))?$")


def gsap_ease(spec: str | Callable[[float], float] = "power2.out") -> Callable[[float], float]:
    """
    Resolve a GSAP ease string or callable into a ManimCE rate_func:
      'none'/'linear', 'power1..4(.in|.out|.inOut)', 'expo(.in|.out|.inOut)',
      'sine(.in|.out|.inOut)', 'circ(.in|.out|.inOut)', 'back.out(1.7)',
      'elastic.out(1, 0.3)', 'slow(0.5, 0.7)', 'cubic-bezier(x1,y1,x2,y2)', 'spring'.
    """
    if callable(spec):
        return spec
    raw = str(spec).strip().lower()
    if raw in {"none", "linear"}:
        return lambda t: _clamp01(t)
    if raw == "spring":
        return spring_rate()
    if raw in {"snap", "snap_expo_out"}:
        return snap_expo_out
    if raw in {"whip", "whip_expo_in_out"}:
        return whip_expo_in_out

    m = _EASE_RE.match(raw)
    if not m:
        return ease_out_cubic
    name, arg_str = m.group(1), m.group(2)
    args = [float(a.strip()) for a in arg_str.split(",") if a.strip()] if arg_str else []

    if name in {"cubic-bezier", "cubic_bezier"} and len(args) == 4:
        return cubic_bezier(*args)
    if name in {"slow", "slowmo"}:
        return slow_mo(args[0] if len(args) >= 1 else 0.5, args[1] if len(args) >= 2 else 0.7)

    parts = name.split(".", 1)
    family = parts[0]
    mode = parts[1] if len(parts) > 1 else "out"

    if family.startswith("power") and family[5:].isdigit():
        return power_ease(int(family[5:]), mode)
    if family == "expo":
        k = args[0] if args else 10.0
        if mode == "in":
            return lambda t: expo_in(t, k=k)
        if mode in {"inout", "in_out"}:
            return lambda t: expo_in_out(t, k=k)
        return lambda t: expo_out(t, k=k)
    if family == "sine":
        return sine_ease(mode)
    if family == "circ":
        return circ_ease(mode)
    if family == "back":
        return back_ease(mode, args[0] if args else 1.70158)
    if family == "elastic":
        return elastic_ease(
            mode,
            args[0] if len(args) >= 1 else 1.0,
            args[1] if len(args) >= 2 else 0.3,
        )
    return ease_out_cubic


# ---------------------------------------------------------------------------
# GSAP Utilities (mapRange / clamp / directional stagger timings)
# ---------------------------------------------------------------------------
def remap(
    in_min: float,
    in_max: float,
    out_min: float,
    out_max: float,
    value: float | None = None,
    clamp_out: bool = False,
):
    """Port of `gsap.utils.mapRange` (+ optional clamp): map or return a reusable mapper."""
    span = float(in_max) - float(in_min)

    def _map(v: float) -> float:
        norm = 0.0 if abs(span) < 1e-12 else (float(v) - float(in_min)) / span
        if clamp_out:
            norm = _clamp01(norm)
        return float(out_min) + norm * (float(out_max) - float(out_min))

    return _map if value is None else _map(value)


def stagger_delays(
    count: int,
    total_stagger: float = 0.35,
    from_mode: str | int = "start",
    ease: str | Callable[[float], float] = "none",
) -> list[float]:
    """Compute per-item stagger delays for 'start', 'end', 'center', 'edges', or index."""
    n = max(0, int(count))
    if n <= 1:
        return [0.0] * n
    ease_fn = gsap_ease(ease)
    if isinstance(from_mode, int):
        anchor = max(0.0, min(float(n - 1), float(from_mode)))
        raw = [abs(i - anchor) for i in range(n)]
    else:
        key = str(from_mode).strip().lower()
        if key == "end":
            raw = [float(n - 1 - i) for i in range(n)]
        elif key == "center":
            mid = 0.5 * (n - 1)
            raw = [abs(i - mid) for i in range(n)]
        elif key == "edges":
            mid = 0.5 * (n - 1)
            max_d = mid if mid > 0 else 1.0
            raw = [max_d - abs(i - mid) for i in range(n)]
        else:
            raw = [float(i) for i in range(n)]
    max_raw = max(raw) if max(raw) > 1e-9 else 1.0
    return [float(total_stagger) * ease_fn(d / max_raw) for d in raw]


# ---------------------------------------------------------------------------
# Interactive 3B1B Motion Primitives (Curve Tracer, Path, Stroke, Stagger, FLIP)
# ---------------------------------------------------------------------------
def _sample_vmobj_point(path_mobj, u: float) -> np.ndarray:
    u_c = _clamp01(u)
    if isinstance(path_mobj, VMobject) and path_mobj.has_points() and not path_mobj.submobjects:
        return np.array(path_mobj.point_from_proportion(u_c), dtype=float)
    leaves = [
        m for m in path_mobj.get_family()
        if isinstance(m, VMobject) and m.has_points() and not m.submobjects
    ]
    if not leaves:
        return np.array(path_mobj.get_center(), dtype=float)
    if len(leaves) == 1:
        return np.array(leaves[0].point_from_proportion(u_c), dtype=float)
    idx_f = u_c * len(leaves)
    idx = min(len(leaves) - 1, int(idx_f))
    local_u = _clamp01(idx_f - idx) if idx < len(leaves) - 1 or u_c < 1.0 else 1.0
    return np.array(leaves[idx].point_from_proportion(local_u), dtype=float)


def animate_along_path(
    mobj,
    path_mobj,
    start: float = 0.0,
    end: float = 1.0,
    auto_rotate: bool = False,
    angle_offset: float = 0.0,
    run_time: float = 1.2,
    ease: str | Callable[[float], float] = "expo.in",
) -> UpdateFromAlphaFunc:
    """
    Glide `mobj` strictly along `path_mobj` from proportion `start` -> `end`
    under `gsap_ease(ease)` (optional `auto_rotate` locks heading to path tangent).
    """
    last_angle = [0.0]

    def _update(mob, alpha: float) -> None:
        u = _clamp01(float(start) + (float(end) - float(start)) * float(alpha))
        pt = _sample_vmobj_point(path_mobj, u)
        mob.move_to(pt)
        if auto_rotate:
            u0 = _clamp01(u - 0.008)
            u1 = _clamp01(u + 0.008)
            tan = _sample_vmobj_point(path_mobj, u1) - _sample_vmobj_point(path_mobj, u0)
            if math.hypot(float(tan[0]), float(tan[1])) > 1e-6:
                ang = math.atan2(float(tan[1]), float(tan[0])) + float(angle_offset)
                delta = ((ang - last_angle[0] + math.pi) % (2.0 * math.pi)) - math.pi
                if abs(delta) > 1e-6:
                    mob.rotate(delta)
                last_angle[0] = ang

    return UpdateFromAlphaFunc(mobj, _update, run_time=run_time, rate_func=gsap_ease(ease))


def draw_stroke_segment(
    mobj,
    start: float = 0.0,
    end: float = 1.0,
    from_start: float = 0.0,
    from_end: float = 0.0,
    run_time: float = 1.0,
    ease: str | Callable[[float], float] = "power2.inOut",
) -> UpdateFromAlphaFunc:
    """
    GSAP DrawSVGPlugin port: animate visible stroke slice `(from_start, from_end)` -> `(start, end)`.
    Use `(0, 1)` from `(0, 0)` for progressive reveals, or `(0.0, 0.2)` -> `(0.8, 1.0)` for signal pulses.
    """
    template = mobj.copy()

    def _update(mob, alpha: float) -> None:
        a = _clamp01(float(from_start) + (float(start) - float(from_start)) * float(alpha))
        b = _clamp01(float(from_end) + (float(end) - float(from_end)) * float(alpha))
        lo, hi = min(a, b), max(a, b)
        if hi - lo < 1e-4:
            hi = min(1.0, lo + 1e-4)
        mob.pointwise_become_partial(template, lo, hi)

    return UpdateFromAlphaFunc(mobj, _update, run_time=run_time, rate_func=gsap_ease(ease))


def make_curve_tracer(
    axes,
    func: Callable[[float], float],
    x_range: tuple[float, ...] | list[float] | None = None,
    color: str = "#58C4DD",
    dot_color: str = "#FACC15",
    stroke_width: float = 3.2,
    dot_radius: float = 0.082,
    show_drop_lines: bool = True,
    show_tangent: bool = False,
    tangent_len: float = 1.15,
    show_guide: bool = True,
    guide_opacity: float = 0.20,
    trail_opacity: float = 0.96,
    n_samples: int = 72,
) -> dict:
    """
    Build a reactive 3B1B curve + moving dot rig controlled by `tracker` in `[0, 1]`.
    Animate `play_curve_trace(scene, tracer, ease='expo.in')` so a dot creeps gently
    near the x-axis before accelerating steeply up an exponential curve.
    """
    if x_range is not None and len(x_range) >= 2:
        x_min, x_max = float(x_range[0]), float(x_range[1])
    else:
        x_min, x_max = float(axes.x_range[0]), float(axes.x_range[1])

    tracker = ValueTracker(0.0)
    y_lo, y_hi = float(axes.y_range[0]), float(axes.y_range[1])
    base_y = 0.0 if y_lo <= 0.0 <= y_hi else y_lo
    x_lo, x_hi = float(axes.x_range[0]), float(axes.x_range[1])
    base_x = 0.0 if x_lo <= 0.0 <= x_hi else x_lo

    def _x_at(u: float) -> float:
        return x_min + _clamp01(u) * (x_max - x_min)

    def _pt_at(u: float) -> np.ndarray:
        x_v = _x_at(u)
        return np.array(axes.c2p(x_v, float(func(x_v))), dtype=float)

    full_curve = axes.plot(
        func,
        x_range=[x_min, x_max],
        color=color,
        stroke_width=max(1.5, float(stroke_width) * 0.72),
        stroke_opacity=float(guide_opacity) if show_guide else 0.0,
    )

    trail = VMobject(color=color, stroke_width=stroke_width, stroke_opacity=0.0)

    def _sync_trail(mob) -> None:
        u = _clamp01(tracker.get_value())
        if u <= 1e-4:
            p0 = _pt_at(0.0)
            mob.set_points_as_corners([p0, p0 + np.array([1e-4, 0.0, 0.0])])
            mob.set_stroke(opacity=0.0)
            return
        steps = max(12, int(round(n_samples * u)))
        xs = np.linspace(x_min, _x_at(u), steps)
        pts = [np.array(axes.c2p(float(xi), float(func(float(xi)))), dtype=float) for xi in xs]
        mob.set_points_smoothly(pts)
        mob.set_stroke(color=color, width=stroke_width, opacity=trail_opacity)

    trail.add_updater(_sync_trail)
    _sync_trail(trail)

    halo = Circle(
        radius=dot_radius * 2.0,
        color=dot_color,
        stroke_width=0.0,
        fill_color=dot_color,
        fill_opacity=0.22,
    )
    dot = Dot(ORIGIN, radius=dot_radius, color=dot_color, fill_opacity=0.98)
    dot_grp = VGroup(halo, dot)
    dot_grp.add_updater(lambda mob: mob.move_to(_pt_at(tracker.get_value())))
    dot_grp.move_to(_pt_at(0.0))

    group = VGroup(full_curve, trail)
    drop_lines = None
    if show_drop_lines:
        def _build_drops():
            u = _clamp01(tracker.get_value())
            x_v = _x_at(u)
            y_v = float(func(x_v))
            pt = np.array(axes.c2p(x_v, y_v), dtype=float)
            px = np.array(axes.c2p(x_v, base_y), dtype=float)
            py = np.array(axes.c2p(base_x, y_v), dtype=float)
            v_line = DashedLine(px, pt, color=dot_color, stroke_width=1.4, stroke_opacity=0.45)
            h_line = DashedLine(py, pt, color=dot_color, stroke_width=1.4, stroke_opacity=0.45)
            return VGroup(v_line, h_line)

        drop_lines = always_redraw(_build_drops)
        group.add(drop_lines)

    tangent = None
    if show_tangent:
        def _build_tangent():
            u = _clamp01(tracker.get_value())
            x_v = _x_at(u)
            eps = max(1e-4, 0.008 * abs(x_max - x_min))
            xa = max(x_min, x_v - eps)
            xb = min(x_max, x_v + eps)
            if abs(xb - xa) < 1e-6:
                xb = min(x_max, xa + eps)
            pa = np.array(axes.c2p(xa, float(func(xa))), dtype=float)
            pb = np.array(axes.c2p(xb, float(func(xb))), dtype=float)
            dp = pb - pa
            norm = math.hypot(float(dp[0]), float(dp[1]))
            unit = np.array([1.0, 0.0, 0.0]) if norm < 1e-6 else dp / norm
            pt = _pt_at(u)
            return Arrow(
                pt - unit * (tangent_len * 0.42),
                pt + unit * (tangent_len * 0.58),
                buff=0.0,
                color=dot_color,
                stroke_width=2.8,
                max_tip_length_to_length_ratio=0.22,
            )

        tangent = always_redraw(_build_tangent)
        group.add(tangent)

    group.add(dot_grp)

    def _cleanup() -> None:
        for mob in group.get_family():
            if hasattr(mob, "clear_updaters"):
                mob.clear_updaters()

    return {
        "group": group,
        "tracker": tracker,
        "full_curve": full_curve,
        "trail": trail,
        "dot": dot_grp,
        "drop_lines": drop_lines,
        "tangent": tangent,
        "cleanup": _cleanup,
    }


def play_curve_trace(
    scene,
    tracer: dict,
    target_u: float = 1.0,
    run_time: float = 2.4,
    ease: str | Callable[[float], float] = "expo.in",
) -> None:
    """Animate `tracer['tracker']` to `target_u` under `gsap_ease(ease)`."""
    scene.play(
        tracer["tracker"].animate.set_value(_clamp01(target_u)),
        run_time=run_time,
        rate_func=gsap_ease(ease),
    )


def stagger_play(
    scene,
    mobjects: Iterable,
    anim_factory: Callable,
    from_mode: str | int = "center",
    total_stagger: float = 0.35,
    run_time: float = 0.85,
    ease: str | Callable[[float], float] = "power2.out",
    stagger_ease: str | Callable[[float], float] = "none",
) -> None:
    """
    Play `anim_factory(mob)` across `mobjects` with GSAP directional stagger
    ('start', 'end', 'center', 'edges', or index).
    """
    items = list(mobjects)
    if not items:
        return
    delays = stagger_delays(len(items), total_stagger=total_stagger, from_mode=from_mode, ease=stagger_ease)
    rf = gsap_ease(ease)
    seqs = []
    for mob, d in zip(items, delays):
        anim = anim_factory(mob)
        if d > 1e-4:
            seqs.append(Succession(Wait(d), anim))
        else:
            seqs.append(anim)
    scene.play(*seqs, run_time=float(run_time) + max(delays), rate_func=rf)


def flip_layout(
    scene,
    mobjects: Iterable,
    target_states: Iterable,
    run_time: float = 0.85,
    ease: str | Callable[[float], float] = "power3.inOut",
    from_mode: str | int | None = None,
    total_stagger: float = 0.16,
) -> None:
    """
    GSAP Flip for ManimCE: smoothly animate surviving `mobjects` to matching
    target mobjects or `(target_pos, target_scale)` tuples without fading out.
    """
    items = list(mobjects)
    targets = list(target_states)
    if not items or len(items) != len(targets):
        return

    def _make_anim(mob, tgt):
        if isinstance(tgt, tuple) and len(tgt) >= 2:
            pos, scl = tgt[0], float(tgt[1])
            return mob.animate.scale(scl).move_to(pos)
        return Transform(mob, tgt)

    rf = gsap_ease(ease)
    if from_mode is None:
        scene.play(*[_make_anim(m, t) for m, t in zip(items, targets)], run_time=run_time, rate_func=rf)
        return

    delays = stagger_delays(len(items), total_stagger=total_stagger, from_mode=from_mode)
    seqs = [
        Succession(Wait(d), _make_anim(m, t)) if d > 1e-4 else _make_anim(m, t)
        for m, t, d in zip(items, targets, delays)
    ]
    scene.play(*seqs, run_time=float(run_time) + max(delays), rate_func=rf)


def make_interactive_slider(
    label: str,
    value_tracker: ValueTracker,
    min_val: float,
    max_val: float,
    width: float = 3.2,
    color: str = "#58C4DD",
    accent: str = "#FACC15",
    unit: str = "",
    num_decimal_places: int = 2,
) -> dict:
    """
    Build a crisp #000000 obsidian parameter slider coupled to `value_tracker`
    for interactive 3B1B parameter sweeps (`slow_mo`, `power3.inOut`).
    Call `slider['cleanup']()` before removing from scene.
    """
    span = max(1e-6, float(max_val) - float(min_val))
    track_w = max(1.2, float(width))

    track_bg = Line(LEFT * (track_w * 0.5), RIGHT * (track_w * 0.5), color="#475569", stroke_width=4.0)
    fill_bar = Line(LEFT * (track_w * 0.5), LEFT * (track_w * 0.5), color=color, stroke_width=4.6)
    knob = Dot(track_bg.get_start(), radius=0.095, color=accent, fill_opacity=0.98)
    lbl = Text(str(label), font_size=18, color="#F8FAFC")
    num = DecimalNumber(
        float(value_tracker.get_value()),
        num_decimal_places=int(num_decimal_places),
        font_size=20,
        color=accent,
    )
    readout_parts = [num]
    if unit:
        readout_parts.append(Text(str(unit), font_size=18, color="#CBD5E1"))
    readout = VGroup(*readout_parts).arrange(RIGHT, buff=0.06)

    top_row = VGroup(lbl, readout).arrange(RIGHT, buff=0.35)
    if top_row.width < track_w:
        lbl.shift(LEFT * ((track_w - top_row.width) * 0.5))
        readout.shift(RIGHT * ((track_w - top_row.width) * 0.5))
    track_grp = VGroup(track_bg, fill_bar, knob)
    panel = RoundedRectangle(
        width=max(track_w, top_row.width) + 0.55,
        height=1.05,
        corner_radius=0.14,
        color="#334155",
        stroke_width=1.4,
        fill_color=color,
        fill_opacity=0.05,
    )
    content = VGroup(top_row, track_grp).arrange(DOWN, buff=0.22).move_to(panel.get_center())
    group = VGroup(panel, content)

    def _frac() -> float:
        return _clamp01((float(value_tracker.get_value()) - float(min_val)) / span)

    def _sync_knob_and_bar(_) -> None:
        left_pt = track_bg.get_start()
        right_pt = track_bg.get_end()
        cur_pt = left_pt + (right_pt - left_pt) * _frac()
        knob.move_to(cur_pt)
        if np.linalg.norm(cur_pt - left_pt) < 1e-4:
            fill_bar.put_start_and_end_on(left_pt, left_pt + np.array([1e-4, 0.0, 0.0]))
            fill_bar.set_stroke(opacity=0.0)
        else:
            fill_bar.put_start_and_end_on(left_pt, cur_pt)
            fill_bar.set_stroke(color=color, width=4.6, opacity=0.95)

    def _sync_num(mob) -> None:
        mob.set_value(float(value_tracker.get_value()))

    knob.add_updater(_sync_knob_and_bar)
    num.add_updater(_sync_num)
    _sync_knob_and_bar(knob)

    def _cleanup() -> None:
        for mob in group.get_family():
            if hasattr(mob, "clear_updaters"):
                mob.clear_updaters()

    return {
        "group": group,
        "tracker": value_tracker,
        "number": num,
        "knob": knob,
        "fill_bar": fill_bar,
        "cleanup": _cleanup,
    }


# ---------------------------------------------------------------------------
# Continuous Carry Transitions (Surviving Anchor Across Beats)
# ---------------------------------------------------------------------------
def carry_morph(
    scene,
    src,
    dst,
    run_time: float = 0.85,
    rate_func: Callable[[float], float] = whip_expo_in_out,
    fade_out_others: Iterable | None = None,
) -> None:
    """Morph surviving `src` mobject directly into `dst` (zero fade-to-black reset)."""
    anims = [ReplacementTransform(src, dst, rate_func=rate_func)]
    if fade_out_others:
        for mob in fade_out_others:
            if hasattr(mob, "clear_updaters"):
                mob.clear_updaters()
            anims.append(FadeOut(mob, run_time=run_time * 0.65))
    scene.play(*anims, run_time=run_time)


def carry_iris(
    scene,
    anchor,
    next_group,
    run_time: float = 0.95,
    rate_func: Callable[[float], float] = snap_expo_out,
    keep_anchor: bool = False,
) -> None:
    """Grow `next_group` outward from `anchor`'s center while carrying visual focus."""
    pt = anchor.get_center()
    anims = [GrowFromPoint(next_group, pt, rate_func=rate_func)]
    if not keep_anchor:
        if hasattr(anchor, "clear_updaters"):
            anchor.clear_updaters()
        anims.append(FadeOut(anchor, scale=0.85, run_time=run_time * 0.6))
    scene.play(*anims, run_time=run_time)


def carry_zoom_through(
    scene,
    target,
    next_group,
    zoom_scale: float = 0.16,
    run_time: float = 1.05,
    exit_others: Iterable | None = None,
) -> None:
    """
    Push a MovingCameraScene cleanly into `target`, replace with `next_group`,
    and settle camera smoothly onto `next_group` without shake.
    """
    if not hasattr(scene, "camera") or not hasattr(scene.camera, "frame"):
        carry_iris(scene, target, next_group, run_time=run_time)
        return

    frame = scene.camera.frame
    full_w = float(config.frame_width)
    target_w = max(0.8, min(full_w * 0.6, max(target.width, 1.0) * zoom_scale * 4.5))

    t1 = run_time * 0.45
    t2 = run_time * 0.55
    push_anims = [frame.animate.move_to(target.get_center()).set(width=target_w)]
    if exit_others:
        for mob in exit_others:
            if hasattr(mob, "clear_updaters"):
                mob.clear_updaters()
        push_anims.append(FadeOut(*exit_others, run_time=t1 * 0.8))
    scene.play(*push_anims, run_time=t1, rate_func=whip_expo_in_out)

    next_w = max(frame.width, min(full_w, max(next_group.width * 1.18, full_w * 0.92)))
    if hasattr(target, "clear_updaters"):
        target.clear_updaters()
    scene.play(
        FadeOut(target, scale=1.35, run_time=t2 * 0.5),
        FadeIn(next_group, scale=0.92, run_time=t2 * 0.75),
        frame.animate.move_to(next_group.get_center()).set(width=next_w),
        run_time=t2,
        rate_func=snap_expo_out,
    )


def carry_gather_seal(
    scene,
    cast_group,
    final_mobj,
    run_time: float = 1.0,
    rate_func: Callable[[float], float] = snap_expo_out,
) -> None:
    """Converge active diagram elements into the final summarizing equation or emblem."""
    if hasattr(cast_group, "clear_updaters"):
        for mob in cast_group.get_family():
            mob.clear_updaters()
    target_pt = final_mobj.get_center()
    submobs = list(cast_group) if len(list(cast_group)) > 0 else [cast_group]
    if len(submobs) > 1:
        shrink_anims = [m.animate.move_to(target_pt).scale(0.25).set_opacity(0.0) for m in submobs[:-1]]
        scene.play(
            LaggedStart(*shrink_anims, lag_ratio=0.06),
            ReplacementTransform(submobs[-1], final_mobj),
            run_time=run_time,
            rate_func=rate_func,
        )
        scene.remove(*submobs[:-1])
    else:
        scene.play(ReplacementTransform(cast_group, final_mobj), run_time=run_time, rate_func=rate_func)


def carry_bracket_swap(
    scene,
    left_br,
    right_br,
    old_expr,
    new_expr,
    buff: float = 0.14,
    run_time: float = 0.75,
    rate_func: Callable[[float], float] = snap_expo_out,
) -> None:
    """Keep delimiter brackets anchored while swapping interior `old_expr` -> `new_expr`."""
    center = old_expr.get_center()
    new_expr.move_to(center)
    left_dst = new_expr.get_left() + LEFT * (buff + left_br.width * 0.5)
    right_dst = new_expr.get_right() + RIGHT * (buff + right_br.width * 0.5)
    if hasattr(old_expr, "clear_updaters"):
        old_expr.clear_updaters()
    scene.play(
        FadeOut(old_expr, shift=UP * 0.18, run_time=run_time * 0.45),
        FadeIn(new_expr, shift=UP * 0.18, run_time=run_time * 0.65),
        left_br.animate.move_to([left_dst[0], center[1], center[2]]),
        right_br.animate.move_to([right_dst[0], center[1], center[2]]),
        run_time=run_time,
        rate_func=rate_func,
    )


# ---------------------------------------------------------------------------
# Restrained 3Blue1Brown Camera Helpers (Zero Shake, Zero Metronome Drift)
# ---------------------------------------------------------------------------
def camera_glide(
    scene,
    target_pos=ORIGIN,
    width: float | None = None,
    run_time: float = 0.95,
    rate_func: Callable[[float], float] = whip_expo_in_out,
) -> None:
    """Smoothly glide MovingCameraScene frame to `target_pos` (and optional `width`)."""
    if not hasattr(scene, "camera") or not hasattr(scene.camera, "frame"):
        return
    anim = scene.camera.frame.animate.move_to(target_pos)
    if width is not None:
        anim = anim.set(width=float(width))
    scene.play(anim, run_time=run_time, rate_func=rate_func)


def camera_snap_to(
    scene,
    mobj,
    pad: float = 1.35,
    min_width: float = 4.2,
    run_time: float = 0.75,
) -> None:
    """Crisp expo-out arrival focus onto `mobj` with comfortable breathing margin."""
    if not hasattr(scene, "camera") or not hasattr(scene.camera, "frame"):
        return
    aspect = float(config.frame_width) / max(1e-4, float(config.frame_height))
    target_w = max(min_width, float(mobj.width) * pad, float(mobj.height) * pad * aspect)
    target_w = min(float(config.frame_width) * 1.15, target_w)
    scene.play(
        scene.camera.frame.animate.move_to(mobj.get_center()).set(width=target_w),
        run_time=run_time,
        rate_func=snap_expo_out,
    )


# ---------------------------------------------------------------------------
# Dense Wide-Canvas Choreography (Dim-and-Spotlight & Tuck-and-Reveal)
# ---------------------------------------------------------------------------
def _as_mob_list(item) -> list:
    if item is None:
        return []
    if isinstance(item, (list, tuple, set)):
        return [m for m in item if m is not None]
    return [item]


def _opacity_anims_for_mob(mob, factor: float) -> list:
    """Scale each leaf VMobject's own base fill/stroke opacity by `factor` (never fills hollow shapes!)."""
    f = max(0.0, min(1.0, float(factor)))
    anims = []
    leaves = [m for m in mob.get_family() if not getattr(m, "submobjects", None)]
    for leaf in leaves:
        if not hasattr(leaf, "_te_base_fill_op"):
            try:
                leaf._te_base_fill_op = float(leaf.get_fill_opacity())
            except Exception:
                leaf._te_base_fill_op = 0.0
        if not hasattr(leaf, "_te_base_stroke_op"):
            try:
                leaf._te_base_stroke_op = float(leaf.get_stroke_opacity())
            except Exception:
                leaf._te_base_stroke_op = 0.0
        bf = float(leaf._te_base_fill_op)
        bs = float(leaf._te_base_stroke_op)
        if hasattr(leaf, "set_fill") and hasattr(leaf, "set_stroke"):
            anims.append(leaf.animate.set_fill(opacity=bf * f).set_stroke(opacity=bs * f))
        elif hasattr(leaf, "set_opacity"):
            anims.append(leaf.animate.set_opacity(f))
    return anims


def spotlight_focus(
    scene,
    active,
    peers,
    dim_opacity: float = 0.22,
    active_opacity: float = 1.0,
    scale_focus: float = 1.0,
    run_time: float = 0.85,
    rate_func: Callable[[float], float] = whip_expo_in_out,
) -> None:
    """
    Steady Focus Mode A (no flashes, no periodic pulses, no pop-forward jumps):
    keep multiple connected diagrams/steps on the wide 16:9 canvas, smoothly dimming
    `peers` to `dim_opacity` while holding `active` steadily readable at `active_opacity`
    (preserving each shape's original fill_opacity & stroke_opacity — hollow shapes stay hollow!).
    Keep `scale_focus=1.0` so focused equations never jump forward repeatedly.
    Do NOT pair with `Indicate`, `ShowPassingFlash`, or Mode B brightening pulses.
    """
    act_list = _as_mob_list(active)
    peer_list = _as_mob_list(peers)
    anims = []
    for m in peer_list:
        anims.extend(_opacity_anims_for_mob(m, dim_opacity))
    for m in act_list:
        anims.extend(_opacity_anims_for_mob(m, active_opacity))
        if abs(float(scale_focus) - 1.0) > 1e-3:
            anims.append(m.animate.scale(float(scale_focus)))
    if anims:
        scene.play(*anims, run_time=float(run_time), rate_func=rate_func)


def _build_tuck_anim(mob, tuck_shift, tuck_scale: float, tuck_opacity: float | None):
    """Build a single conflict-free MoveToTarget animation shifting/scaling/dimming `mob`."""
    from manim import MoveToTarget

    mob.generate_target()
    tgt = mob.target
    tgt.shift(tuck_shift)
    if abs(float(tuck_scale) - 1.0) > 1e-3:
        tgt.scale(float(tuck_scale))
    if tuck_opacity is not None:
        f = max(0.0, min(1.0, float(tuck_opacity)))
        src_leaves = [m for m in mob.get_family() if not getattr(m, "submobjects", None)]
        tgt_leaves = [m for m in tgt.get_family() if not getattr(m, "submobjects", None)]
        for s_leaf, t_leaf in zip(src_leaves, tgt_leaves):
            if not hasattr(s_leaf, "_te_base_fill_op"):
                try:
                    s_leaf._te_base_fill_op = float(s_leaf.get_fill_opacity())
                except Exception:
                    s_leaf._te_base_fill_op = 0.0
            if not hasattr(s_leaf, "_te_base_stroke_op"):
                try:
                    s_leaf._te_base_stroke_op = float(s_leaf.get_stroke_opacity())
                except Exception:
                    s_leaf._te_base_stroke_op = 0.0
            if hasattr(t_leaf, "set_fill") and hasattr(t_leaf, "set_stroke"):
                t_leaf.set_fill(opacity=float(s_leaf._te_base_fill_op) * f)
                t_leaf.set_stroke(opacity=float(s_leaf._te_base_stroke_op) * f)
    return MoveToTarget(mob)


def tuck_and_reveal(
    scene,
    existing,
    incoming,
    tuck_shift=UP * 1.4,
    tuck_scale: float = 0.82,
    tuck_opacity: float = 0.32,
    run_time: float = 0.75,
    rate_func: Callable[[float], float] = whip_expo_in_out,
) -> None:
    """
    Lift/shrink/dim `existing` block(s) upward (or aside) while revealing `incoming`
    cleanly into the freed space so 5-10 steps & multiple diagrams share one board.
    """
    ex_list = _as_mob_list(existing)
    in_list = _as_mob_list(incoming)
    anims = [_build_tuck_anim(m, tuck_shift, tuck_scale, tuck_opacity) for m in ex_list]
    for m in in_list:
        anims.append(FadeIn(m, shift=UP * 0.25))
    if anims:
        scene.play(*anims, run_time=float(run_time), rate_func=rate_func)


def silent_motion_beat(
    scene,
    *animations,
    run_time: float = 2.8,
    rate_func: Callable[[float], float] | None = None,
    settle_wait: float = 0.35,
) -> None:
    """
    Intentional Silent-Motion Visual Discovery Window (2.0-4.0s):
    Voice finishes cleanly while animation continues unfolding over quiet background
    music (-25.5 dB), letting the viewer watch the geometry and deduce the insight.
    """
    if animations:
        kwargs: dict[str, Any] = {"run_time": float(run_time)}
        if rate_func is not None:
            kwargs["rate_func"] = rate_func
        scene.play(*animations, **kwargs)
    if settle_wait > 0.02:
        scene.wait(float(settle_wait))
