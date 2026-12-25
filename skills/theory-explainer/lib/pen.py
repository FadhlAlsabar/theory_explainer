"""
Pen-on-Blackboard Derivations, Handwritten Notes, Sketch Primitives,
and Big-Picture Chapter Map Bookends for theory-explainer.

Pure #000000 obsidian aesthetic, zero hand images, zero external browser deps:
- Sleek minimalist pen nib riding the active ink stroke (`make_pen_nib`)
- Deterministic Rough.js-style sketch geometry (seeded jitter + optional double-stroke)
- Stroke-by-stroke equation/text writing at an unhurried pace (`pen_draw`, `pen_derive_steps`);
  keep derivations arrow-free and pair with 3B1B `cue_mark(..., style="shade", hold=True)` shading
- Finale connected synthesis map (`make_chapter_map`, `zoom_back_to_chapter_map`;
  open smoothly with a real-world payoff hook — never dump all chapters upfront)
"""

from __future__ import annotations

import math
import random
from typing import Callable, Iterable, Sequence

import numpy as np
from manim import (
    Create,
    DOWN,
    Dot,
    FadeIn,
    FadeOut,
    LEFT,
    Line,
    MathTex,
    Mobject,
    ORIGIN,
    Polygon,
    RIGHT,
    RoundedRectangle,
    Text,
    UP,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    config,
)

from .motion import camera_glide, carry_morph, snap_expo_out, whip_expo_in_out

_HANDWRITING_PREFERENCE = (
    "Segoe Print",
    "Ink Free",
    "Caveat",
    "Kalam",
    "Patrick Hand",
    "Bradley Hand ITC",
    "Comic Sans MS",
)

_PEN_INK = "#F1F5F9"
_PEN_CYAN = "#58C4DD"
_PEN_GOLD = "#F59E0B"
_PEN_MINT = "#34D399"
_PEN_SLATE = "#64748B"


def resolve_handwriting_font() -> str | None:
    """Return the best installed casual handwriting font, or None for system default."""
    try:
        import manimpango

        available = {str(f).strip().lower(): str(f).strip() for f in manimpango.list_fonts()}
        for candidate in _HANDWRITING_PREFERENCE:
            key = candidate.lower()
            if key in available:
                return available[key]
    except Exception:
        pass
    return None


def make_handwritten_note(
    text: str,
    font_size: int = 26,
    color: str = _PEN_INK,
    font: str | None = None,
    **kwargs,
) -> Text:
    """Create crisp handwritten blackboard text (clamped >= 18pt for 1080p legibility)."""
    chosen = font if font is not None else resolve_handwriting_font()
    size = max(18, int(font_size))
    if chosen:
        return Text(str(text), font=chosen, font_size=size, color=color, **kwargs)
    return Text(str(text), font_size=size, color=color, **kwargs)


def make_pen_nib(
    color: str = "#F8FAFC",
    accent: str = _PEN_CYAN,
    scale: float = 1.0,
) -> VGroup:
    """
    Sleek minimalist angled stylus/pen nib (zero hand image).
    The exact writing tip sits at ORIGIN so `.move_to(pt)` touches the ink directly.
    """
    s = max(0.3, float(scale))
    tip_glow = Dot(ORIGIN, radius=0.055 * s, color=accent, fill_opacity=0.35, stroke_width=0.0)
    tip_core = Dot(ORIGIN, radius=0.022 * s, color=color, fill_opacity=1.0, stroke_width=0.0)
    cone = Polygon(
        np.array([0.0, 0.0, 0.0]),
        np.array([0.08 * s, 0.16 * s, 0.0]),
        np.array([0.16 * s, 0.08 * s, 0.0]),
        color=accent,
        stroke_width=1.4,
        fill_color=accent,
        fill_opacity=0.85,
    )
    barrel = Polygon(
        np.array([0.08 * s, 0.16 * s, 0.0]),
        np.array([0.48 * s, 0.56 * s, 0.0]),
        np.array([0.56 * s, 0.48 * s, 0.0]),
        np.array([0.16 * s, 0.08 * s, 0.0]),
        color="#CBD5E1",
        stroke_width=1.2,
        fill_color="#1E293B",
        fill_opacity=0.92,
    )
    cap = Polygon(
        np.array([0.48 * s, 0.56 * s, 0.0]),
        np.array([0.58 * s, 0.66 * s, 0.0]),
        np.array([0.66 * s, 0.58 * s, 0.0]),
        np.array([0.56 * s, 0.48 * s, 0.0]),
        color=accent,
        stroke_width=1.0,
        fill_color=accent,
        fill_opacity=0.65,
    )
    nib = VGroup(tip_glow, barrel, cap, cone, tip_core)
    # Shift so tip_core center sits strictly at ORIGIN (0, 0, 0)
    nib.shift(-tip_core.get_center())
    return nib


def _wobbly_segment(
    start: np.ndarray,
    end: np.ndarray,
    wobble: float,
    rng: random.Random,
    n_pts: int = 7,
    bow: float = 0.0,
) -> list[np.ndarray]:
    p0 = np.array(start, dtype=float)
    p1 = np.array(end, dtype=float)
    diff = p1 - p0
    length = float(np.linalg.norm(diff[:2]))
    if length < 1e-6:
        return [p0, p1]
    normal = np.array([-diff[1] / length, diff[0] / length, 0.0])
    pts: list[np.ndarray] = []
    for i in range(max(3, int(n_pts))):
        u = i / float(max(2, n_pts - 1))
        base = p0 + diff * u
        edge_taper = math.sin(math.pi * u)
        arc = bow * edge_taper
        jitter = rng.uniform(-wobble, wobble) * edge_taper
        pts.append(base + normal * (arc + jitter))
    return pts


def make_sketch_line(
    start,
    end,
    color: str = _PEN_INK,
    stroke_width: float = 2.6,
    wobble: float = 0.028,
    seed: int = 1,
    curve: float = 0.0,
    double_stroke: bool = False,
) -> VGroup:
    """Deterministic hand-drawn line (seeded subtle wobble, optional double pass)."""
    rng = random.Random(int(seed))
    s = np.array(start, dtype=float)
    e = np.array(end, dtype=float)
    pts1 = _wobbly_segment(s, e, wobble=wobble, rng=rng, n_pts=9, bow=curve)
    m1 = VMobject(color=color, stroke_width=stroke_width)
    m1.set_points_smoothly(pts1)
    grp = VGroup(m1)
    if double_stroke:
        pts2 = _wobbly_segment(s, e, wobble=wobble * 1.15, rng=rng, n_pts=9, bow=curve * 0.92)
        m2 = VMobject(color=color, stroke_width=max(1.2, stroke_width * 0.62), stroke_opacity=0.45)
        m2.set_points_smoothly(pts2)
        grp.add(m2)
    return grp


def make_sketch_box(
    target_or_width,
    height: float | None = None,
    buff: float = 0.22,
    color: str = _PEN_CYAN,
    stroke_width: float = 2.5,
    wobble: float = 0.030,
    double_stroke: bool = True,
    seed: int = 2,
    fill_opacity: float = 0.04,
) -> VGroup:
    """Hand-sketched rectangle wrapping a target mobject or explicit `(width, height)`."""
    if isinstance(target_or_width, (int, float)):
        w = max(0.3, float(target_or_width))
        h = max(0.3, float(height if height is not None else w * 0.55))
        center = ORIGIN
    else:
        w = float(target_or_width.width) + 2.0 * float(buff)
        h = float(target_or_width.height) + 2.0 * float(buff)
        center = np.array(target_or_width.get_center(), dtype=float)

    hw, hh = 0.5 * w, 0.5 * h
    corners = [
        center + np.array([-hw, hh, 0.0]),
        center + np.array([hw, hh, 0.0]),
        center + np.array([hw, -hh, 0.0]),
        center + np.array([-hw, -hh, 0.0]),
    ]
    rng = random.Random(int(seed))
    grp = VGroup()
    if fill_opacity > 0.0:
        backdrop = RoundedRectangle(
            width=w,
            height=h,
            corner_radius=0.10,
            stroke_width=0.0,
            fill_color=color,
            fill_opacity=float(fill_opacity),
        ).move_to(center)
        grp.add(backdrop)

    passes = 2 if double_stroke else 1
    for p in range(passes):
        op = 0.96 if p == 0 else 0.42
        sw = stroke_width if p == 0 else max(1.1, stroke_width * 0.58)
        for i in range(4):
            a = corners[i]
            b = corners[(i + 1) % 4]
            pts = _wobbly_segment(a, b, wobble=wobble * (1.0 + 0.25 * p), rng=rng, n_pts=7)
            seg = VMobject(color=color, stroke_width=sw, stroke_opacity=op)
            seg.set_points_smoothly(pts)
            grp.add(seg)
    return grp


def make_sketch_circle(
    radius: float = 0.65,
    color: str = _PEN_GOLD,
    stroke_width: float = 2.5,
    wobble: float = 0.032,
    double_stroke: bool = True,
    seed: int = 3,
    center=ORIGIN,
) -> VGroup:
    """Hand-drawn loop slightly overshooting its closing seam like a real marker stroke."""
    rng = random.Random(int(seed))
    ctr = np.array(center, dtype=float)
    r = max(0.08, float(radius))
    grp = VGroup()
    passes = 2 if double_stroke else 1
    for p in range(passes):
        n_pts = 28
        span = 2.0 * math.pi * (1.05 if p == 0 else 1.01)
        a0 = rng.uniform(-0.2, 0.2)
        pts = []
        for i in range(n_pts):
            ang = a0 + span * (i / float(n_pts - 1))
            rr = r + rng.uniform(-wobble, wobble) * (1.0 + 0.2 * p)
            pts.append(ctr + np.array([rr * math.cos(ang), rr * math.sin(ang), 0.0]))
        loop = VMobject(
            color=color,
            stroke_width=stroke_width if p == 0 else max(1.1, stroke_width * 0.58),
            stroke_opacity=0.96 if p == 0 else 0.42,
        )
        loop.set_points_smoothly(pts)
        grp.add(loop)
    return grp


def make_sketch_arrow(
    start,
    end,
    color: str = _PEN_GOLD,
    stroke_width: float = 2.5,
    curve: float = 0.0,
    wobble: float = 0.022,
    tip_len: float = 0.22,
    seed: int = 4,
) -> VGroup:
    """Hand-drawn shaft + two-stroke chevron head (clean writing order for `pen_draw`)."""
    rng = random.Random(int(seed))
    s = np.array(start, dtype=float)
    e = np.array(end, dtype=float)
    shaft_pts = _wobbly_segment(s, e, wobble=wobble, rng=rng, n_pts=10, bow=curve)
    shaft = VMobject(color=color, stroke_width=stroke_width)
    shaft.set_points_smoothly(shaft_pts)

    tan = shaft_pts[-1] - shaft_pts[-2]
    norm = math.hypot(float(tan[0]), float(tan[1]))
    if norm < 1e-6:
        tan = e - s
        norm = max(1e-6, math.hypot(float(tan[0]), float(tan[1])))
    u = np.array([float(tan[0]) / norm, float(tan[1]) / norm, 0.0])
    ang = math.atan2(u[1], u[0])
    wing_l = e - float(tip_len) * np.array([math.cos(ang + 0.48), math.sin(ang + 0.48), 0.0])
    wing_r = e - float(tip_len) * np.array([math.cos(ang - 0.48), math.sin(ang - 0.48), 0.0])

    h1 = VMobject(color=color, stroke_width=stroke_width)
    h1.set_points_as_corners([wing_l, e])
    h2 = VMobject(color=color, stroke_width=stroke_width)
    h2.set_points_as_corners([e, wing_r])
    return VGroup(shaft, h1, h2)


def make_sketch_underline(
    mobj: Mobject,
    color: str = _PEN_GOLD,
    stroke_width: float = 2.8,
    wobble: float = 0.025,
    buff: float = 0.08,
    seed: int = 5,
    double_stroke: bool = False,
) -> VGroup:
    """Hand-drawn underline tucked cleanly beneath `mobj`."""
    y = float(mobj.get_bottom()[1]) - float(buff)
    x0 = float(mobj.get_left()[0]) - 0.06
    x1 = float(mobj.get_right()[0]) + 0.06
    return make_sketch_line(
        [x0, y, 0.0],
        [x1, y, 0.0],
        color=color,
        stroke_width=stroke_width,
        wobble=wobble,
        seed=seed,
        double_stroke=double_stroke,
    )


def _collect_draw_leaves(mobj: Mobject) -> list[VMobject]:
    """Return drawable leaf VMobjects in display order (ignoring empty/transparent backdrops)."""
    out: list[VMobject] = []
    for sub in mobj.get_family():
        if isinstance(sub, VMobject) and sub.has_points() and not sub.submobjects:
            if float(sub.get_stroke_opacity()) > 0.01 or float(sub.get_fill_opacity()) > 0.01:
                out.append(sub)
    if not out and isinstance(mobj, VMobject) and mobj.has_points():
        out.append(mobj)
    return out


def _estimate_leaf_length(leaf: VMobject) -> float:
    try:
        return max(0.05, float(leaf.get_arc_length()))
    except Exception:
        pts = leaf.get_points()
        if len(pts) >= 2:
            return max(0.05, float(np.linalg.norm(pts[-1] - pts[0])))
        return 0.1


def pen_draw(
    scene,
    mobj: Mobject,
    run_time: float = 1.5,
    show_pen: bool = False,
    pen_color: str | None = None,
    rate_func: Callable[[float], float] | None = None,
    fade_pen: bool = True,
) -> None:
    """
    Reveal any stroke sketch, Text, or MathTex stroke-by-stroke across its leaf
    paths. Pen nib is OFF by default (`show_pen=False`) for clean pen-free
    handwriting on #000000 obsidian; opt in with `show_pen=True` only when needed.
    Filled glyphs (Text/MathTex) write their outline first, then settle fill cleanly.
    """
    leaves = _collect_draw_leaves(mobj)
    if not leaves:
        scene.play(FadeIn(mobj, run_time=run_time))
        return

    originals = [lf.copy() for lf in leaves]
    orig_fill_ops = [float(lf.get_fill_opacity()) for lf in leaves]
    orig_stroke_ops = [float(lf.get_stroke_opacity()) for lf in leaves]
    orig_stroke_ws = [float(lf.get_stroke_width()) for lf in leaves]
    lengths = [_estimate_leaf_length(lf) for lf in leaves]
    total_len = max(1e-6, sum(lengths))
    starts = []
    acc = 0.0
    for seg in lengths:
        starts.append(acc / total_len)
        acc += seg
    ends = [starts[i] + lengths[i] / total_len for i in range(len(leaves))]

    # Hide leaves at t=0 before starting reveal
    for lf in leaves:
        lf.set_stroke(opacity=0.0)
        lf.set_fill(opacity=0.0)
    scene.add(mobj)

    nib = None
    accent = pen_color or _PEN_CYAN
    if show_pen:
        nib = make_pen_nib(accent=accent, scale=0.92)
        nib.move_to(originals[0].point_from_proportion(0.0))
        scene.add(nib)

    def _update(_, alpha: float) -> None:
        a = max(0.0, min(1.0, float(alpha)))
        tip_pt = None
        for i, lf in enumerate(leaves):
            s_i, e_i = starts[i], ends[i]
            orig = originals[i]
            is_filled = orig_fill_ops[i] > 0.05 and orig_stroke_ops[i] <= 0.05
            if a <= s_i:
                lf.set_stroke(opacity=0.0)
                lf.set_fill(opacity=0.0)
                continue
            if a >= e_i:
                lf.become(orig)
                continue
            local_p = max(0.001, min(1.0, (a - s_i) / max(1e-6, e_i - s_i)))
            if is_filled:
                stroke_p = min(1.0, local_p / 0.78)
                fill_p = max(0.0, (local_p - 0.55) / 0.45)
                lf.pointwise_become_partial(orig, 0.0, stroke_p)
                lf.set_stroke(color=orig.get_fill_color(), width=max(1.3, orig_stroke_ws[i]), opacity=0.92)
                lf.set_fill(color=orig.get_fill_color(), opacity=orig_fill_ops[i] * fill_p)
                tip_pt = orig.point_from_proportion(stroke_p)
            else:
                lf.pointwise_become_partial(orig, 0.0, local_p)
                lf.set_stroke(opacity=orig_stroke_ops[i], width=orig_stroke_ws[i])
                lf.set_fill(opacity=orig_fill_ops[i] * local_p)
                tip_pt = orig.point_from_proportion(local_p)

        if nib is not None:
            if tip_pt is not None:
                nib.move_to(tip_pt)
            elif a >= 1.0:
                nib.move_to(originals[-1].point_from_proportion(1.0))

    rf = rate_func if rate_func is not None else (lambda t: max(0.0, min(1.0, float(t))))
    scene.play(UpdateFromAlphaFunc(mobj, _update, run_time=float(run_time), rate_func=rf))

    # Guarantee exact final geometry & styling
    for lf, orig in zip(leaves, originals):
        lf.become(orig)

    if nib is not None:
        if fade_pen:
            scene.play(FadeOut(nib, run_time=0.20, rate_func=snap_expo_out))
        else:
            scene.remove(nib)


def pen_derive_steps(
    scene,
    steps: Sequence[Mobject],
    start_pos=UP * 2.1,
    line_buff: float = 0.48,
    step_run_time: float = 1.8,
    pause_between: float = 0.70,
    show_pen: bool = False,
    align_edge=LEFT,
    left_x: float = -4.6,
    pen_color: str = _PEN_CYAN,
) -> VGroup:
    """
    Write a multi-step blackboard derivation or worked example one calm line at
    a time with `pen_draw` and breathing pauses so viewers follow every step.
    Avoid pointing arrows — highlight explained terms with 3B1B `cue_mark(..., style="shade", hold=True)`.
    """
    grp = VGroup()
    prev = None
    for idx, step in enumerate(steps):
        if prev is None:
            if align_edge is LEFT:
                step.move_to([float(left_x) + 0.5 * step.width, float(start_pos[1]), 0.0])
            else:
                step.move_to(start_pos)
        else:
            step.next_to(prev, DOWN, buff=float(line_buff), aligned_edge=align_edge)
        pen_draw(scene, step, run_time=float(step_run_time), show_pen=show_pen, pen_color=pen_color)
        grp.add(step)
        prev = step
        if idx < len(steps) - 1 and float(pause_between) > 0.0:
            scene.wait(float(pause_between))
    return grp


# ---------------------------------------------------------------------------
# Big-Picture Connected Chapter Map Bookends
# ---------------------------------------------------------------------------
def _normalize_chapter_item(item, idx: int) -> tuple[str, str]:
    if isinstance(item, dict):
        num = str(item.get("numeral") or item.get("num") or f"{idx + 1:02d}")
        title = str(item.get("title") or item.get("label") or f"Part {idx + 1}")
        return num, title
    if isinstance(item, (tuple, list)) and len(item) >= 2:
        return str(item[0]), str(item[1])
    return f"{idx + 1:02d}", str(item)


def make_chapter_map(
    chapters: Sequence,
    title: str = "Big Picture Map",
    active_idx: int | None = None,
    completed: Iterable[int] | None = None,
    accent: str = _PEN_CYAN,
    done_color: str = _PEN_MINT,
    width: float = 11.2,
) -> dict:
    """
    Build a hand-sketched, connected synthesis map merging every chapter/branch
    inside the 16:9 safe frame (`|x|<=6.0, |y|<=2.8`).
    Use at the finale to unite all branches and recap the core idea simply (not as an upfront dump).
    """
    items = [_normalize_chapter_item(ch, i) for i, ch in enumerate(chapters)]
    n = max(1, len(items))
    done_set = set(completed or [])

    heading = make_handwritten_note(title, font_size=30, color="#F8FAFC").move_to(UP * 2.55)
    heading_ul = make_sketch_underline(heading, color=accent, stroke_width=2.4, seed=101, buff=0.07)

    # Single row up to 5 chapters; clean 2-row serpentine for 6+ chapters
    nodes: list[VGroup] = []
    centers: list[np.ndarray] = []
    if n <= 5:
        xs = np.linspace(-0.42 * width, 0.42 * width, n) if n > 1 else [0.0]
        box_w = min(2.45, (width * 0.80) / max(1, n) - 0.18)
        for i, x in enumerate(xs):
            arc_y = 0.28 * math.sin(math.pi * (i / max(1, n - 1))) if n > 2 else 0.0
            centers.append(np.array([float(x), arc_y - 0.10, 0.0]))
    else:
        top_n = (n + 1) // 2
        bot_n = n - top_n
        box_w = min(2.25, (width * 0.80) / max(1, top_n) - 0.18)
        top_xs = np.linspace(-0.40 * width, 0.40 * width, top_n)
        for x in top_xs:
            centers.append(np.array([float(x), 0.92, 0.0]))
        bot_xs = np.linspace(0.40 * width, -0.40 * width, bot_n)
        for x in bot_xs:
            centers.append(np.array([float(x), -1.08, 0.0]))

    box_h = 1.18
    for i, (num, label) in enumerate(items):
        is_active = active_idx is not None and i == int(active_idx)
        is_done = i in done_set
        node_color = done_color if is_done else (_PEN_GOLD if is_active else accent)
        fill_op = 0.12 if (is_active or is_done) else 0.05

        num_mob = make_handwritten_note(num, font_size=19, color=node_color)
        lbl_mob = make_handwritten_note(label, font_size=19, color="#F8FAFC")
        if lbl_mob.width > box_w - 0.26:
            lbl_mob.scale_to_fit_width(box_w - 0.26)
        txt = VGroup(num_mob, lbl_mob).arrange(DOWN, buff=0.10).move_to(centers[i])
        frame = make_sketch_box(
            box_w,
            height=box_h,
            color=node_color,
            stroke_width=2.8 if is_active else 2.2,
            double_stroke=True,
            fill_opacity=fill_op,
            seed=20 + i * 7,
        ).move_to(centers[i])
        node = VGroup(frame, txt)
        nodes.append(node)

    links: list[VGroup] = []
    for i in range(n - 1):
        c0, c1 = centers[i], centers[i + 1]
        vec = c1 - c0
        dist = float(np.linalg.norm(vec[:2]))
        if dist < 1e-4:
            continue
        dir_u = vec / dist
        # Trim arrow cleanly outside node borders
        start_pt = c0 + dir_u * (0.5 * box_w * abs(dir_u[0]) + 0.5 * box_h * abs(dir_u[1]) + 0.10)
        end_pt = c1 - dir_u * (0.5 * box_w * abs(dir_u[0]) + 0.5 * box_h * abs(dir_u[1]) + 0.10)
        link_color = done_color if (i in done_set and (i + 1) in done_set) else _PEN_SLATE
        curve_amt = 0.16 if n <= 5 else 0.10
        arr = make_sketch_arrow(
            start_pt,
            end_pt,
            color=link_color,
            stroke_width=2.4,
            curve=curve_amt,
            seed=60 + i * 11,
        )
        links.append(arr)

    map_group = VGroup(heading, heading_ul, *links, *nodes)

    def _highlight_node(idx: int, color: str = _PEN_GOLD) -> None:
        if 0 <= idx < len(nodes):
            nodes[idx][0].set_stroke(color=color)
            nodes[idx][1][0].set_color(color)

    def _complete_all(color: str = done_color) -> None:
        for nd in nodes:
            nd[0].set_stroke(color=color)
            nd[1][0].set_color(color)
        for lk in links:
            lk.set_stroke(color=color)

    return {
        "group": map_group,
        "title": VGroup(heading, heading_ul),
        "nodes": nodes,
        "links": links,
        "centers": centers,
        "highlight_node": _highlight_node,
        "complete_all": _complete_all,
    }


def zoom_from_chapter_map(
    scene,
    cmap: dict,
    chapter_idx: int,
    next_group: Mobject,
    run_time: float = 1.15,
) -> None:
    """Smoothly zoom from the full chapter roadmap straight into `chapter_idx`."""
    nodes = cmap["nodes"]
    idx = max(0, min(len(nodes) - 1, int(chapter_idx)))
    target = nodes[idx]
    if hasattr(scene, "camera") and hasattr(scene.camera, "frame"):
        frame = scene.camera.frame
        full_w = float(config.frame_width)
        t1 = run_time * 0.48
        t2 = run_time * 0.52
        scene.play(
            frame.animate.move_to(target.get_center()).set(width=max(2.4, target.width * 1.45)),
            run_time=t1,
            rate_func=whip_expo_in_out,
        )
        scene.play(
            FadeOut(cmap["group"], run_time=t2 * 0.55),
            FadeIn(next_group, scale=0.94, run_time=t2 * 0.8),
            frame.animate.move_to(ORIGIN).set(width=full_w),
            run_time=t2,
            rate_func=snap_expo_out,
        )
    else:
        carry_morph(scene, cmap["group"], next_group, run_time=run_time)


def zoom_back_to_chapter_map(
    scene,
    current_group: Mobject,
    cmap: dict,
    run_time: float = 1.25,
    seal_color: str = _PEN_MINT,
    trace_links: bool = True,
) -> None:
    """
    Finale synthesis reveal: pull back out to merge all connected chapters/branches
    in `seal_color` so the viewer sees how everything led to the final takeaway and recap.
    """
    cmap["complete_all"](seal_color)
    full_w = float(config.frame_width)
    if hasattr(scene, "camera") and hasattr(scene.camera, "frame"):
        frame = scene.camera.frame
        scene.play(
            FadeOut(current_group, scale=0.72, run_time=run_time * 0.55),
            FadeIn(cmap["group"], scale=1.12, run_time=run_time * 0.85),
            frame.animate.move_to(ORIGIN).set(width=full_w),
            run_time=run_time,
            rate_func=whip_expo_in_out,
        )
    else:
        carry_morph(scene, current_group, cmap["group"], run_time=run_time)

    if trace_links and cmap["links"]:
        scene.play(*[Create(lk) for lk in cmap["links"]], run_time=0.9, rate_func=snap_expo_out)
