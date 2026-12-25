"""
Centerline stroke vectorizer for theory-explainer's pen-free user-handwriting engine.

Converts bitmap glyph masks from `assets/hands/user-hand/hand.json` (plus fallback
TTF glyphs from `assets/fonts/Caveat.ttf` / `Kalam.ttf` / `DejaVuSans.ttf` / `seguisym.ttf`)
into smooth, naturally ordered vector polylines stored in:
  - `assets/hands/user-hand/strokes.json`
  - `assets/hands/user-hand/fallback_strokes.json`

Coordinates in output JSON are normalized in x-height units:
  - x = 0 at the left ink bound
  - y = 0 at the writing baseline (y points UP, matching Manim coordinates)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_HAND_DIR = SKILL_DIR / "assets" / "hands" / "user-hand"
DEFAULT_FONTS_DIR = SKILL_DIR / "assets" / "fonts"


def zhang_suen_thin(binary: np.ndarray) -> np.ndarray:
    """Zhang-Suen morphological thinning -> crisp 1-pixel centerline skeleton."""
    I = np.pad(binary.astype(np.uint8), 1)
    while True:
        changed = False
        for step in (0, 1):
            P2 = I[:-2, 1:-1]
            P3 = I[:-2, 2:]
            P4 = I[1:-1, 2:]
            P5 = I[2:, 2:]
            P6 = I[2:, 1:-1]
            P7 = I[2:, :-2]
            P8 = I[1:-1, :-2]
            P9 = I[:-2, :-2]
            seq = (P2, P3, P4, P5, P6, P7, P8, P9, P2)
            B = P2 + P3 + P4 + P5 + P6 + P7 + P8 + P9
            A = np.zeros_like(B, dtype=np.uint8)
            for k in range(8):
                A += ((seq[k] == 0) & (seq[k + 1] == 1)).astype(np.uint8)
            C = I[1:-1, 1:-1] == 1
            if step == 0:
                c2 = (P2 * P4 * P6 == 0) & (P4 * P6 * P8 == 0)
            else:
                c2 = (P2 * P4 * P8 == 0) & (P2 * P6 * P8 == 0)
            kill = C & (B >= 2) & (B <= 6) & (A == 1) & c2
            if kill.any():
                I[1:-1, 1:-1][kill] = 0
                changed = True
        if not changed:
            return I[1:-1, 1:-1].astype(bool)


def _prune_specks(sk: np.ndarray, scale: int, char: str = "") -> np.ndarray:
    """Remove tiny photo-noise specks while keeping real dots on i, j, :, ., ;, !, ?, %, =."""
    labeled, n = ndimage.label(sk, structure=np.ones((3, 3), dtype=np.uint8))
    if n <= 1:
        return sk
    counts = np.bincount(labeled.ravel())[1:]
    biggest = int(counts.max())
    keep_dot_chars = set("ij:.;!?%=-")
    min_px = max(3, int(round(2.5 * scale))) if char in keep_dot_chars else max(6, int(round(0.038 * biggest)))
    out = np.zeros_like(sk, dtype=bool)
    for lbl in range(1, n + 1):
        c = int(counts[lbl - 1])
        if c >= min_px or (char in keep_dot_chars and c >= 3):
            out[labeled == lbl] = True
    if not out.any():
        return sk
    return out


def _neighbors8(r: int, c: int, h: int, w: int, sk: np.ndarray) -> list[tuple[int, int]]:
    res = []
    for dr in (-1, 0, 1):
        nr = r + dr
        if nr < 0 or nr >= h:
            continue
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nc = c + dc
            if 0 <= nc < w and sk[nr, nc]:
                res.append((nr, nc))
    return res


def _rdp(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker polyline simplification."""
    if len(pts) <= 2:
        return pts
    p0 = np.array(pts[0], dtype=float)
    p1 = np.array(pts[-1], dtype=float)
    line = p1 - p0
    denom = float(np.hypot(line[0], line[1]))
    arr = np.array(pts[1:-1], dtype=float)
    if denom < 1e-8:
        dists = np.hypot(arr[:, 0] - p0[0], arr[:, 1] - p0[1])
    else:
        dists = np.abs(line[0] * (p0[1] - arr[:, 1]) - (p0[0] - arr[:, 0]) * line[1]) / denom
    idx = int(np.argmax(dists))
    if float(dists[idx]) > eps:
        left = _rdp(pts[: idx + 2], eps)
        right = _rdp(pts[idx + 1 :], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def _smooth_polyline(pts: list[tuple[float, float]], passes: int = 4) -> list[tuple[float, float]]:
    """Smooth stair-stepped skeleton coordinates into silky pen curves while preserving endpoints."""
    if len(pts) <= 2:
        return pts
    cur = list(pts)
    for _ in range(passes):
        nxt = [cur[0]]
        for i in range(1, len(cur) - 1):
            x = 0.25 * cur[i - 1][0] + 0.50 * cur[i][0] + 0.25 * cur[i + 1][0]
            y = 0.25 * cur[i - 1][1] + 0.50 * cur[i][1] + 0.25 * cur[i + 1][1]
            nxt.append((x, y))
        nxt.append(cur[-1])
        cur = nxt
    return cur


def _prune_hair_spurs(
    fadj: dict[tuple[int, int], list[tuple[int, int]]],
    max_spur_px: int,
) -> None:
    """Iteratively prune tiny skeleton hair/barb spurs attached to junctions (photo noise)."""
    for _ in range(max_spur_px + 2):
        endpoints = [p for p, nbrs in fadj.items() if len(nbrs) == 1]
        removed_any = False
        for ep in endpoints:
            if len(fadj.get(ep, [])) != 1:
                continue
            path = [ep]
            cur = ep
            prev = None
            hit_junction = False
            for _step in range(max_spur_px):
                nbrs = [q for q in fadj[cur] if q != prev]
                if not nbrs:
                    break
                nxt = nbrs[0]
                if len(fadj[nxt]) >= 3:
                    hit_junction = True
                    break
                if len(fadj[nxt]) == 1:
                    path.append(nxt)
                    break
                path.append(nxt)
                prev, cur = cur, nxt
            if hit_junction and len(path) <= max_spur_px:
                for node in path:
                    for nb in list(fadj[node]):
                        if node in fadj[nb]:
                            fadj[nb].remove(node)
                    fadj[node].clear()
                removed_any = True
        if not removed_any:
            break
    # Drop completely detached empty nodes
    for k in [k for k, v in fadj.items() if not v]:
        del fadj[k]


def _trace_skeleton_strokes(sk: np.ndarray, scale: int = 3) -> list[list[tuple[float, float]]]:
    """
    Trace an 8-connected 1px skeleton into ordered human-like strokes.
    Starts from endpoints top-to-bottom / left-to-right; continues straight through
    junctions by minimizing turning angle so continuous pen strokes stay intact.
    """
    h, w = sk.shape
    ys, xs = np.nonzero(sk)
    if len(ys) == 0:
        return []

    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for r, c in zip(ys.tolist(), xs.tolist()):
        adj[(r, c)] = _neighbors8(r, c, h, w, sk)

    # Undirected pixel edges (diagonal moves that are part of a 4-connected corner triangle are dropped cleanly)
    edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    for u, nbrs in adj.items():
        r0, c0 = u
        for v in nbrs:
            r1, c1 = v
            if r0 != r1 and c0 != c1:
                # Skip redundant diagonal if an orthogonal bridge exists between u and v
                if sk[r0, c1] or sk[r1, c0]:
                    continue
            e = (u, v) if u < v else (v, u)
            edges.add(e)

    # Rebuild filtered adjacency and strip short photo-noise spurs
    fadj: dict[tuple[int, int], list[tuple[int, int]]] = {p: [] for p in adj}
    for u, v in edges:
        fadj[u].append(v)
        fadj[v].append(u)
    _prune_hair_spurs(fadj, max_spur_px=max(3, 3 * scale))

    visited_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()

    def edge_key(a, b):
        return (a, b) if a < b else (b, a)

    def unvisited_nbrs(p):
        return [q for q in fadj[p] if edge_key(p, q) not in visited_edges]

    def follow_from(start: tuple[int, int], first_next: tuple[int, int]) -> list[tuple[int, int]]:
        path = [start, first_next]
        visited_edges.add(edge_key(start, first_next))
        prev, cur = start, first_next
        while True:
            cands = unvisited_nbrs(cur)
            if not cands:
                break
            if len(cands) == 1:
                nxt = cands[0]
            else:
                # Minimize turning angle relative to moving direction (look back up to 3 pixels for stability)
                back_pt = path[max(0, len(path) - 4)]
                dv = np.array([cur[0] - back_pt[0], cur[1] - back_pt[1]], dtype=float)
                dn = float(np.hypot(dv[0], dv[1])) or 1.0
                dv /= dn
                best = None
                best_score = -2.0
                for q in cands:
                    qv = np.array([q[0] - cur[0], q[1] - cur[1]], dtype=float)
                    qn = float(np.hypot(qv[0], qv[1])) or 1.0
                    score = float(np.dot(dv, qv / qn))
                    if score > best_score:
                        best_score = score
                        best = q
                nxt = best if best is not None else cands[0]
            visited_edges.add(edge_key(cur, nxt))
            path.append(nxt)
            prev, cur = cur, nxt
        return path

    strokes_px: list[list[tuple[int, int]]] = []

    # Sort endpoints top-to-bottom, left-to-right (natural writing order)
    nodes_sorted = sorted(fadj.keys(), key=lambda p: (p[0] // max(2, 2 * scale), p[1], p[0]))
    endpoints = [p for p in nodes_sorted if len(fadj[p]) == 1]
    isolated = [p for p in nodes_sorted if len(fadj[p]) == 0]

    for pt in isolated:
        strokes_px.append([pt, (pt[0], pt[1] + 1)])

    for ep in endpoints:
        while True:
            cands = unvisited_nbrs(ep)
            if not cands:
                break
            # Prefer heading right or down naturally from the top-left endpoint
            path = follow_from(ep, cands[0])
            strokes_px.append(path)

    # Trace any remaining closed loops or junction-only branches
    for pt in nodes_sorted:
        while True:
            cands = unvisited_nbrs(pt)
            if not cands:
                break
            # For closed loops, prefer moving left-down/counter-clockwise slightly like natural 'o'/'0'
            cands_sorted = sorted(cands, key=lambda q: (q[1] - pt[1], -(q[0] - pt[0])))
            path = follow_from(pt, cands_sorted[0])
            strokes_px.append(path)

    # Clean up tiny artifacts & smooth jagged staircase lines
    cleaned: list[list[tuple[float, float]]] = []
    min_spur = max(3, int(round(1.6 * scale)))
    for st in strokes_px:
        if len(st) <= min_spur and len(strokes_px) > 1:
            continue
        pts_xy = [(float(c), float(r)) for (r, c) in st]
        pts_xy = _smooth_polyline(pts_xy, passes=5)
        pts_xy = _rdp(pts_xy, eps=1.0)
        if len(pts_xy) == 1:
            pts_xy = [pts_xy[0], (pts_xy[0][0] + 1.0, pts_xy[0][1])]
        cleaned.append(pts_xy)

    if not cleaned and strokes_px:
        st = strokes_px[0]
        cleaned.append([(float(c), float(r)) for (r, c) in st])

    # Sort strokes gently: left-to-right within same vertical band, top-to-bottom for stacked marks
    def stroke_sort_key(st: list[tuple[float, float]]):
        xs_s = [p[0] for p in st]
        ys_s = [p[1] for p in st]
        return (round(min(xs_s) / max(1.0, 22.0 * scale)), min(ys_s), min(xs_s))

    cleaned.sort(key=stroke_sort_key)
    return cleaned


# Empty by default: use clean, neat PlaypenSans.ttf vectors with proper handwritten '1', serif 'I', and dotted 'j'
# (users can opt back into custom photo-cutout glyphs via style.json["hand_dir"] or editing this set).
KEEP_USER_SIGNATURE_CHARS: set[str] = set()
LOOP_CHARS_1 = set("069abdeopABDPQR")
LOOP_CHARS_2 = set("8B")


def _binarize_loop_preserving(
    img: Image.Image,
    scale: int = 3,
    thresh: int = 88,
    blur_sigma: float = 1.2,
) -> tuple[np.ndarray, int] | None:
    """Upscale and binarize glyph without closing small interior loops (no MaxFilter/MinFilter)."""
    arr = np.asarray(img.convert("L"), dtype=np.uint8)
    if arr.max() < 60:
        return None
    pad = 10
    arr_p = np.pad(arr, pad, mode="constant", constant_values=0)
    up = Image.fromarray(arr_p).resize(
        (arr_p.shape[1] * scale, arr_p.shape[0] * scale),
        Image.BICUBIC,
    )
    if blur_sigma > 0.0:
        up = up.filter(ImageFilter.GaussianBlur(blur_sigma))
    bin_arr = np.asarray(up) > thresh
    if not bin_arr.any():
        return None
    return bin_arr, pad


def _count_interior_holes(bin_arr: np.ndarray, min_hole_px: int = 4) -> int:
    """Count real enclosed background holes inside a binary glyph mask."""
    bg = ~np.pad(bin_arr, 1, mode="constant", constant_values=False)
    labeled, n = ndimage.label(bg)
    if n <= 1:
        return 0
    outer_lbl = int(labeled[0, 0])
    counts = np.bincount(labeled.ravel())
    holes = 0
    for lbl in range(1, n + 1):
        if lbl == outer_lbl:
            continue
        if int(counts[lbl]) >= min_hole_px:
            holes += 1
    return holes


def _normalize_mask_48(bin_arr: np.ndarray, blur_sigma: float = 2.2) -> np.ndarray:
    """Crop tight to ink bbox, aspect-fit centered in 48x48, softly blur for IoU/cosine scoring."""
    ys, xs = np.nonzero(bin_arr)
    if len(ys) == 0:
        return np.zeros((48, 48), dtype=np.float32)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    crop = bin_arr[y0:y1, x0:x1].astype(np.uint8) * 255
    im = Image.fromarray(crop)
    cw, ch = im.size
    box = 40
    sc = float(box) / float(max(cw, ch, 1))
    nw, nh = max(1, int(round(cw * sc))), max(1, int(round(ch * sc)))
    resized = im.resize((nw, nh), Image.BICUBIC)
    canvas = Image.new("L", (48, 48), 0)
    canvas.paste(resized, ((48 - nw) // 2, (48 - nh) // 2))
    canvas = canvas.filter(ImageFilter.GaussianBlur(blur_sigma))
    return np.asarray(canvas, dtype=np.float32) / 255.0


def _soft_cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < 1e-6 or nb < 1e-6:
        return 0.0
    return float(np.sum(a * b) / (na * nb))


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(v)))


def _normalize_glyph_metrics(rec: dict, ch: str) -> dict:
    """Normalize glyph baseline & vertical box in x-height units using uniform scaling (sx=sy)."""
    strokes = rec.get("strokes", [])
    if not strokes:
        return rec
    all_x = [p[0] for st in strokes for p in st]
    all_y = [p[1] for st in strokes for p in st]
    xmin, xmax = min(all_x), max(all_x)
    ymin, ymax = min(all_y), max(all_y)
    h = max(1e-4, ymax - ymin)

    scale = 1.0
    shift_y = 0.0
    apply_norm = False

    if ch in "0123456789":
        target_h = _clamp(h, 1.24, 1.36)
        scale = target_h / h
        shift_y = 0.0 - ymin * scale
        apply_norm = True
    elif len(ch) == 1 and "A" <= ch <= "Z":
        target_h = _clamp(h, 1.36, 1.48)
        scale = target_h / h
        shift_y = 0.0 - ymin * scale
        apply_norm = True
    elif ch in set("acemnorsuvwxz"):
        target_h = _clamp(h, 0.92, 1.04)
        scale = target_h / h
        shift_y = 0.0 - ymin * scale
        apply_norm = True
    elif ch in set("bdhklt"):
        target_h = _clamp(h, 1.42, 1.56)
        scale = target_h / h
        shift_y = 0.0 - ymin * scale
        apply_norm = True
    elif ch == "f":
        target_h = 1.56
        scale = target_h / h
        shift_y = -0.10 - ymin * scale
        apply_norm = True
    elif ch == "j":
        target_h = 1.68
        scale = target_h / h
        shift_y = -0.40 - ymin * scale
        apply_norm = True
    elif ch in set("gpqy"):
        target_top = 1.02
        target_bot = _clamp(target_top - h, -0.48, -0.35)
        target_h = target_top - target_bot
        scale = target_h / h
        shift_y = target_bot - ymin * scale
        apply_norm = True
    elif ch in ("(", ")"):
        target_h = 1.52
        scale = target_h / h
        mid_y = 0.5 * (ymin + ymax)
        shift_y = 0.58 - mid_y * scale
        apply_norm = True

    if apply_norm:
        new_strokes = []
        for st in strokes:
            new_strokes.append([
                [round((p[0] - xmin) * scale, 4), round(p[1] * scale + shift_y, 4)]
                for p in st
            ])
        all_x = [p[0] for st in new_strokes for p in st]
        all_y = [p[1] for st in new_strokes for p in st]
        width_xh = max(0.08, max(all_x) - min(all_x))
        ascent_xh = max(0.10, max(all_y))
        descent_xh = max(0.0, -min(all_y))
        gap = 0.16 if ch.isalnum() else 0.14
        if ch in ".,:;":
            gap = 0.16
        elif ch == "1":
            width_xh = max(width_xh, 0.22)
            gap = 0.18
        rec["strokes"] = new_strokes
        rec["width"] = round(width_xh, 4)
        rec["advance"] = round(width_xh + gap, 4)
        rec["ascent"] = round(ascent_xh, 4)
        rec["descent"] = round(descent_xh, 4)
    return rec


def bitmap_to_glyph_record(
    img: Image.Image,
    baseline_px: float,
    xheight_px: float,
    char: str,
    scale: int = 3,
    thresh: int = 88,
    blur_sigma: float = 1.2,
) -> dict | None:
    """Convert a white-on-black alpha glyph image into normalized centerline strokes."""
    b_res = _binarize_loop_preserving(img, scale=scale, thresh=thresh, blur_sigma=blur_sigma)
    if b_res is None:
        return None
    bin_arr, pad = b_res

    sk = zhang_suen_thin(bin_arr)
    sk = _prune_specks(sk, scale=scale, char=char)
    strokes_px = _trace_skeleton_strokes(sk, scale=scale)
    if not strokes_px:
        return None

    # Compute tight ink bounds in upscaled pixels
    all_x = [p[0] for st in strokes_px for p in st]
    all_y = [p[1] for st in strokes_px for p in st]
    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)

    # Convert to x-height units: x=0 at left ink bound, y=0 at baseline (Y UP!)
    base_up = (float(baseline_px) + pad) * scale
    xh_up = max(1.0, float(xheight_px) * scale)

    norm_strokes: list[list[list[float]]] = []
    for st in strokes_px:
        pts_norm = []
        for x, y in st:
            nx = round((x - min_x) / xh_up, 4)
            ny = round((base_up - y) / xh_up, 4)
            pts_norm.append([nx, ny])
        norm_strokes.append(pts_norm)

    width_xh = max(0.08, (max_x - min_x) / xh_up)
    ascent_xh = (base_up - min_y) / xh_up
    descent_xh = (max_y - base_up) / xh_up

    # Gentle kerning gap matching natural handwriting
    gap = 0.22 if len(char) > 1 else (0.16 if char.isalnum() else 0.14)
    if char in ".,:;":
        gap = 0.16
    elif char == "1":
        width_xh = max(width_xh, 0.22)
        gap = 0.18

    rec = {
        "char": char,
        "advance": round(width_xh + gap, 4),
        "width": round(width_xh, 4),
        "ascent": round(max(0.1, ascent_xh), 4),
        "descent": round(max(0.0, descent_xh), 4),
        "strokes": norm_strokes,
    }
    return _normalize_glyph_metrics(rec, char)


def _find_fallback_font(candidates: Iterable[Path]) -> Path | None:
    for p in candidates:
        if p.is_file():
            return p
    return None


def _render_ttf_glyph(ch: str, font_path: Path, px_size: int = 120) -> tuple[Image.Image, float, float] | None:
    font = ImageFont.truetype(str(font_path), px_size)
    # Use 'x' height for consistent normalization with user-hand
    try:
        x_bbox = font.getbbox("x", anchor="ls")
        xheight = max(20.0, float(-x_bbox[1]))
    except Exception:
        xheight = px_size * 0.50

    try:
        bb = font.getbbox(ch, anchor="ls")
    except Exception:
        return None
    if bb is None or bb[2] <= bb[0] or bb[3] <= bb[1]:
        return None

    # Check against .notdef to avoid empty tofu boxes
    pad = 24
    w = int(bb[2] - bb[0]) + 2 * pad
    h = int(bb[3] - bb[1]) + 2 * pad
    im = Image.new("L", (max(32, w), max(32, h)), 0)
    draw = ImageDraw.Draw(im)
    ox = pad - bb[0]
    oy = pad - bb[1]
    draw.text((ox, oy), ch, font=font, fill=255, anchor="ls")
    if not np.asarray(im).any():
        return None
    return im, float(oy), xheight


def _font_covers_char(font_path: Path, ch: str) -> bool:
    font = ImageFont.truetype(str(font_path), 64)

    def sig(c: str) -> bytes:
        im = Image.new("L", (96, 96), 0)
        ImageDraw.Draw(im).text((16, 16), c, font=font, fill=255)
        return im.tobytes()

    return sig(ch) != sig("\ue000")


def build_user_hand_vectors(
    hand_dir: Path,
    fonts_dir: Path = DEFAULT_FONTS_DIR,
    max_variants_per_char: int = 2,
) -> dict:
    hand_json = hand_dir / "hand.json"
    if not KEEP_USER_SIGNATURE_CHARS or not hand_json.is_file():
        out = {
            "name": "playpen-hand",
            "source": "PlaypenSans.ttf neat handwriting vectors",
            "version": 2,
            "glyphs": {},
        }
        out_path = hand_dir / "strokes.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        print(f"[user-hand] disabled (using PlaypenSans.ttf vectors) -> {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
        return out
    meta = json.loads(hand_json.read_text(encoding="utf-8"))
    xheight_px = float(meta["xheight_px"])
    glyphs_by_char: dict[str, list[dict]] = {}

    ref_font = _find_fallback_font([
        fonts_dir / "Kalam.ttf",
        fonts_dir / "Caveat.ttf",
        fonts_dir / "PatrickHand.ttf",
        Path("C:/Windows/Fonts/segoepr.ttf"),
    ])
    ref_cache: dict[str, np.ndarray | None] = {}

    def get_ref_48(ch: str) -> np.ndarray | None:
        if ch in ref_cache:
            return ref_cache[ch]
        if ref_font is None or not _font_covers_char(ref_font, ch):
            ref_cache[ch] = None
            return None
        rendered = _render_ttf_glyph(ch, ref_font, px_size=110)
        if rendered is None:
            ref_cache[ch] = None
            return None
        im, _, _ = rendered
        mask = np.asarray(im) > 80
        ref_cache[ch] = _normalize_mask_48(mask, blur_sigma=2.2) if mask.any() else None
        return ref_cache[ch]

    raw_by_char: dict[str, list[dict]] = {}
    for g in meta["glyphs"]:
        raw_by_char.setdefault(g["char"], []).append(g)

    total_kept = 0
    total_failed = 0
    skipped_chars: list[str] = []
    for ch, items in sorted(raw_by_char.items()):
        # Ultra-neat curated signature mode: keep ONLY the user's cleanest signature
        # digits & symbols; all letters & other glyphs come from crisp Kalam.ttf / Caveat 'I'.
        if ch not in KEEP_USER_SIGNATURE_CHARS:
            skipped_chars.append(ch)
            continue

        ref_48 = get_ref_48(ch)
        scored: list[tuple[int, float, dict, Image.Image]] = []
        for g in items:
            fp = hand_dir / g["file"]
            if not fp.is_file():
                continue
            img = Image.open(fp).convert("L")
            b_res = _binarize_loop_preserving(img, scale=3, thresh=88, blur_sigma=1.2)
            if b_res is None:
                total_failed += 1
                continue
            bin_arr, _ = b_res
            holes = _count_interior_holes(bin_arr, min_hole_px=12)

            if ch in LOOP_CHARS_2:
                if holes < 1:
                    continue
                hole_bonus = 2 if holes >= 2 else 1
            elif ch in LOOP_CHARS_1:
                if holes < 1:
                    continue
                hole_bonus = 1
            else:
                hole_bonus = 0

            sim = 1.0
            if ref_48 is not None:
                cand_48 = _normalize_mask_48(bin_arr, blur_sigma=2.2)
                sim = _soft_cosine_similarity(cand_48, ref_48)
                if sim < 0.42:
                    continue
            scored.append((hole_bonus, sim, g, img))

        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
        variants = []
        for hole_bonus, sim, g, img in scored:
            if len(variants) >= max_variants_per_char:
                break
            rec = bitmap_to_glyph_record(
                img,
                baseline_px=float(g["baseline"]),
                xheight_px=xheight_px,
                char=ch,
                scale=3,
                thresh=88,
                blur_sigma=1.2,
            )
            if rec is not None and rec["strokes"]:
                n_pts = sum(len(s) for s in rec["strokes"])
                if n_pts > 420:
                    continue
                variants.append(rec)
                total_kept += 1
            else:
                total_failed += 1
        if variants:
            glyphs_by_char[ch] = variants
        else:
            skipped_chars.append(ch)

    out = {
        "name": "user-hand",
        "source": "loop-preserving quality-scored centerline strokes from user handwritten notes",
        "version": 2,
        "glyphs": glyphs_by_char,
    }
    out_path = hand_dir / "strokes.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"[user-hand] tokens={len(glyphs_by_char)} variants={total_kept} failed={total_failed} fallback_delegated={len(skipped_chars)} -> {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    return out


def build_fallback_vectors(hand_dir: Path, fonts_dir: Path) -> dict:
    primary_font = _find_fallback_font([
        fonts_dir / "PlaypenSans.ttf",
        fonts_dir / "Kalam.ttf",
        fonts_dir / "PatrickHand.ttf",
        fonts_dir / "Caveat.ttf",
        Path("C:/Windows/Fonts/segoepr.ttf"),
    ])
    math_font = _find_fallback_font([
        Path("C:/Windows/Fonts/seguisym.ttf"),
        Path("C:/Windows/Fonts/DejaVuSans.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
    ])
    secondary_hand = _find_fallback_font([
        fonts_dir / "Kalam.ttf",
        fonts_dir / "Caveat.ttf",
        fonts_dir / "PatrickHand.ttf",
        fonts_dir / "GochiHand.ttf",
    ])

    chars = list(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789"
        "+-=()[]{}/*%.,:;!?_'\"|<>^~°∠ΩαβγδεζηθλμνπρστφχψωΔΣΠΦΨΘΛΓ≈≠≤≥±×·÷∞∂∇∫∑√∥→⇒←↔"
    )
    # Deduplicate preserving order
    seen = set()
    chars_u = [c for c in chars if not (c in seen or seen.add(c))]

    glyphs_by_char: dict[str, list[dict]] = {}
    missing: list[str] = []
    for ch in chars_u:
        chosen = None
        # Render capital 'I' from Caveat.ttf so top/bottom serifs distinguish it from 'l' and '1'
        search_order = (secondary_hand, primary_font, math_font) if ch == "I" else (primary_font, secondary_hand, math_font)
        for fp in search_order:
            if fp is not None and _font_covers_char(fp, ch):
                chosen = fp
                break
        if chosen is None:
            missing.append(ch)
            continue
        rendered = _render_ttf_glyph(ch, chosen, px_size=110)
        if rendered is None:
            missing.append(ch)
            continue
        img, base_px, xh_px = rendered
        rec = bitmap_to_glyph_record(
            img,
            baseline_px=base_px,
            xheight_px=xh_px,
            char=ch,
            scale=2,
            thresh=80,
            blur_sigma=1.0,
        )
        if rec is not None and rec["strokes"]:
            # Clean tiny period/comma sizing
            if ch in ".,'":
                rec["advance"] = round(max(0.24, rec["width"] + 0.16), 4)
            glyphs_by_char[ch] = [rec]
        else:
            missing.append(ch)

    # Explicit clean handwritten overrides for '1' (proper beak + stem + base foot),
    # 'I' (upright serif capital distinct from '1' and 'l'), 'i' & 'j' (crisp lowercase dots!).
    glyphs_by_char["1"] = [{
        "char": "1",
        "width": 0.56,
        "advance": 0.76,
        "ascent": 1.32,
        "descent": 0.0,
        "strokes": [
            [[0.06, 1.00], [0.22, 1.17], [0.36, 1.31], [0.35, 0.72], [0.35, 0.02]],
            [[0.08, 0.02], [0.35, 0.01], [0.62, 0.02]],
        ],
    }]
    glyphs_by_char["I"] = [{
        "char": "I",
        "width": 0.48,
        "advance": 0.68,
        "ascent": 1.42,
        "descent": 0.0,
        "strokes": [
            [[0.06, 1.41], [0.30, 1.42], [0.54, 1.41]],
            [[0.30, 1.41], [0.29, 0.72], [0.30, 0.02]],
            [[0.06, 0.02], [0.30, 0.01], [0.54, 0.02]],
        ],
    }]
    glyphs_by_char["i"] = [{
        "char": "i",
        "width": 0.14,
        "advance": 0.34,
        "ascent": 1.34,
        "descent": 0.0,
        "strokes": [
            [[0.07, 0.94], [0.07, 0.48], [0.08, 0.02]],
            [[0.03, 1.26], [0.08, 1.32], [0.13, 1.26], [0.08, 1.20], [0.03, 1.26]],
        ],
    }]
    glyphs_by_char["j"] = [{
        "char": "j",
        "width": 0.34,
        "advance": 0.50,
        "ascent": 1.34,
        "descent": 0.42,
        "strokes": [
            [[0.26, 0.94], [0.25, 0.25], [0.23, -0.18], [0.14, -0.37], [0.02, -0.40]],
            [[0.21, 1.26], [0.26, 1.32], [0.31, 1.26], [0.26, 1.20], [0.21, 1.26]],
        ],
    }]

    out = {
        "name": "fallback-hand",
        "source": f"vectorized from {primary_font.name if primary_font else 'none'} + symbol fallback",
        "version": 2,
        "glyphs": glyphs_by_char,
    }
    out_path = hand_dir / "fallback_strokes.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"[fallback] chars={len(glyphs_by_char)} missing={missing} -> {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    return out


def render_preview(hand_dir: Path, out_png: Path) -> None:
    """Render a crisp #000000 visual QA sheet of the PlaypenSans alphabet, proper '1'/'I'/'j', & equations."""
    uh = json.loads((hand_dir / "strokes.json").read_text(encoding="utf-8"))["glyphs"]
    fb = json.loads((hand_dir / "fallback_strokes.json").read_text(encoding="utf-8"))["glyphs"]

    W, H = 1800, 1280
    img = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    def draw_glyph(rec, ox, oy, xh, color, lw=3):
        for st in rec["strokes"]:
            pts = [(ox + p[0] * xh, oy - p[1] * xh) for p in st]
            if len(pts) >= 2:
                draw.line(pts, fill=color, width=lw, joint="curve")
                r = lw / 2
                for px, py in (pts[0], pts[-1]):
                    draw.ellipse((px - r, py - r, px + r, py + r), fill=color)

    label_font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 16)
    draw.text(
        (45, 22),
        f"PLAYPENSANS NEAT HANDWRITING (user cutouts disabled: {len(uh)}, fallback glyphs: {len(fb)}) — cyan = highlighted '1', 'I', 'j'",
        fill=(180, 200, 220),
        font=label_font,
    )

    # Grid showcase: digits + A-Z + a-z
    showcase_rows = [
        ("DIGITS", list("0123456789"), 38),
        ("UPPERCASE", list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"), 30),
        ("LOWERCASE", list("abcdefghijklmnopqrstuvwxyz"), 30),
    ]
    y = 95
    for title, chars_row, xh in showcase_rows:
        draw.text((45, y - 42), title, fill=(148, 163, 184), font=label_font)
        x = 55
        for ch in chars_row:
            rec = fb.get(ch, [None])[0]
            if not rec:
                continue
            step_w = max(56, rec["advance"] * xh + 24)
            col = (88, 196, 221) if ch in ("1", "I", "j") else (241, 245, 249)
            draw.line([(x, y), (x + rec["width"] * xh + 4, y)], fill=(30, 41, 59), width=1)
            draw_glyph(rec, x, y, xh, col, lw=3)
            draw.text((x, y + 18), ch, fill=(100, 116, 139), font=label_font)
            x += step_w
        y += 126

    # Prominent '1' / 'I' / 'j' closeup + verification lines
    draw.line([(45, y - 20), (W - 45, y - 20)], fill=(51, 65, 85), width=2)
    draw.text((45, y - 6), "VERIFICATION LINES (clean PlaypenSans + proper handwritten '1', serif 'I', dotted 'j'):", fill=(180, 200, 220), font=label_font)
    verify_lines = [
        "SLG Fault Derivation (unloaded generator)",
        "1.312 kA    11 kV    I1 = 1.0    Ia1 = Ea / (Z1 + Z2 + Z0)",
        "If = 3(1.0) / j(0.20 + 0.15 + 0.05) = -j7.50 pu",
        "9.84 kA    7.16 kA    0123456789    Z_base = 138^2 / 100 = 190.44 Ω",
    ]
    sy = y + 78
    sxh = 34
    for vline in verify_lines:
        sx = 55
        draw.line([(sx, sy), (W - 60, sy)], fill=(25, 35, 48), width=1)
        for ch in vline:
            if ch == " ":
                sx += sxh * 0.56
                continue
            rec = (uh.get(ch) or fb.get(ch) or [None])[0]
            if not rec:
                sx += sxh * 0.4
                continue
            col = (88, 196, 221) if ch in ("1", "I", "j") else (241, 245, 249)
            draw_glyph(rec, sx, sy, sxh, col, lw=3)
            sx += rec["advance"] * sxh
        sy += 88

    # Math & Greek row
    y2 = sy + 20
    draw.text((45, y2 - 34), "GREEK / MATH SYMBOLS:", fill=(245, 158, 11), font=label_font)
    fx, fy = 55, y2 + 30
    fxh = 34
    extra = list("αβγδεθλμπρστωΔΣΦΨΩ√∫∑≈≠≤≥±×·∥°∠()")
    for ch in extra:
        rec = fb.get(ch, [None])[0]
        if not rec:
            continue
        if fx + max(52, rec["advance"] * fxh + 18) > W - 45:
            fx = 55
            fy += 82
        draw_glyph(rec, fx, fy, fxh, (245, 158, 11), lw=3)
        draw.text((fx, fy + 16), ch, fill=(148, 163, 184), font=label_font)
        fx += max(52, rec["advance"] * fxh + 18)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    print(f"[preview] saved {out_png}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hand-dir", type=Path, default=DEFAULT_HAND_DIR)
    ap.add_argument("--fonts-dir", type=Path, default=DEFAULT_FONTS_DIR)
    ap.add_argument("--preview", type=Path, default=None)
    ap.add_argument("--max-variants", type=int, default=2)
    args = ap.parse_args()

    build_user_hand_vectors(args.hand_dir, fonts_dir=args.fonts_dir, max_variants_per_char=args.max_variants)
    build_fallback_vectors(args.hand_dir, args.fonts_dir)
    if args.preview is not None:
        render_preview(args.hand_dir, args.preview)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
