"""
Measured Motion Curves, Continuous Carry Transitions & Restrained Camera Grammar
for theory-explainer (ported natively to ManimCE from onetake motion principles).

- Measured rate functions (pure [0, 1] -> [0, 1]):
    snap_expo_out(t)     -> t80 ~= 0.23 snappy arrival
    whip_expo_in_out(t)  -> symmetric exponential whip for zooms & morphs
    ease_out_cubic(t)    -> smooth deceleration
    spring_rate(...)     -> normalized damped harmonic oscillator curve
- 5 Continuous Carry Transitions (zero slide-swap resets):
    carry_morph, carry_iris, carry_zoom_through, carry_gather_seal, carry_bracket_swap
- Restrained 3B1B Camera Helpers (NO camera shake, NO handheld float):
    camera_glide, camera_snap_to
"""

from __future__ import annotations

import math
from typing import Callable, Iterable

from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    Group,
    GrowFromPoint,
    LEFT,
    LaggedStart,
    ORIGIN,
    RIGHT,
    ReplacementTransform,
    Transform,
    UP,
    VGroup,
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
