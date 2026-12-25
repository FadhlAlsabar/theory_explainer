"""
Real User-Handwriting Vector Engine & Continuous Scrolling Blackboard for theory-explainer.

Key features:
  - Uses pre-baked centerline vector strokes from the user's real handwriting
    (`assets/hands/user-hand/strokes.json`) with seamless fallback strokes
    (`fallback_strokes.json`) for rare letters, Greek symbols, and math operators.
  - Pure #000000 blackboard aesthetic with ZERO pen icon by default (`show_pen=False`),
    ZERO PowerPoint-style card boxes, and crisp organic stroke-by-stroke writing.
  - Supports inline color tags `{cyan}...{/}`, `{gold}...{/}`, `{mint}...{/}`,
    `{coral}...{/}`, `{violet}...{/}`, `{white}...{/}` and inline `$...$` math.
  - Token-by-token Edge-TTS WordBoundary synchronization (`write_hand_synced`).
  - `ScrollingBlackboard` (`top_pinned`, `split_right`, `full`) keeps a living
    3Blue1Brown diagram/circuit pinned cleanly while equations scroll smoothly
    upward onto fresh black canvas beneath a pure #000000 occlusion curtain.
"""

from __future__ import annotations

import json
import math
import random
import re
from functools import lru_cache
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np
from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    LEFT,
    Line,
    Mobject,
    ORIGIN,
    RIGHT,
    Rectangle,
    UP,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
)

from .motion import snap_expo_out, whip_expo_in_out
from .stage import CYAN, GOLD, CORAL, MINT, VIOLET, WHITE_INK, SLATE_DIM, load_style_config

SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_USER_HAND_DIR = SKILL_DIR / "assets" / "hands" / "user-hand"

COLOR_TAGS: dict[str, str] = {
    "cyan": CYAN,
    "blue": CYAN,
    "gold": GOLD,
    "yellow": GOLD,
    "amber": GOLD,
    "mint": MINT,
    "green": MINT,
    "coral": CORAL,
    "red": CORAL,
    "violet": VIOLET,
    "purple": VIOLET,
    "white": WHITE_INK,
    "slate": SLATE_DIM,
    "dim": SLATE_DIM,
    "pink": "#F472B6",
    "orange": "#FB923C",
}

MATH_SYMBOLS: dict[str, str] = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "θ", "lambda": "λ", "mu": "μ",
    "nu": "ν", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "φ", "varphi": "φ",
    "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Sigma": "Σ",
    "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "times": "×", "cdot": "·", "div": "÷", "pm": "±", "mp": "±",
    "approx": "≈", "neq": "≠", "ne": "≠", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥",
    "infty": "∞", "partial": "∂", "nabla": "∇", "angle": "∠", "circ": "°",
    "parallel": "∥", "to": "→", "rightarrow": "→", "Rightarrow": "⇒", "implies": "⇒",
    "leftarrow": "←", "leftrightarrow": "↔", "iff": "↔", "sum": "∑", "int": "∫",
    "ldots": "...", "cdots": "...",
}
MATH_FUNCS = {"sin", "cos", "tan", "cot", "sec", "csc", "ln", "log", "exp", "lim", "Re", "Im", "det", "max", "min", "pu"}
MATH_SPACES = {",": 0.25, ";": 0.45, ":": 0.35, " ": 0.55, "quad": 1.15, "qquad": 2.0, "!": -0.1}
SPACED_OPS = set("=+-−×÷≈≠≤≥<>→⇒←↔")

# ---------------------------------------------------------------------------
# Hand Profile Loading
# ---------------------------------------------------------------------------

class VectorHand:
    """Loaded centerline stroke handwriting profile with natural multi-variant sampling."""

    def __init__(self, hand_dir: Path, primary: dict, fallback: dict):
        self.hand_dir = hand_dir
        self.name = primary.get("name", hand_dir.name)
        self.glyphs: dict[str, list[dict]] = primary.get("glyphs", {})
        self.fallback: dict[str, list[dict]] = fallback.get("glyphs", {})
        self.multi_tokens: list[str] = sorted(
            (k for k in self.glyphs if len(k) > 1),
            key=len,
            reverse=True,
        )

    def has_primary(self, token: str) -> bool:
        return token in self.glyphs and bool(self.glyphs[token])

    def pick_record(self, token: str, rng: random.Random) -> dict | None:
        # Handle Unicode minus / prime aliases cleanly
        aliases = [token]
        if token == "−":
            aliases.append("-")
        elif token == "′":
            aliases.append("'")
        elif token == "°":
            aliases.append("o")
        elif token == "·":
            aliases.append(".")
        elif token == "∥":
            aliases.append("||")

        for key in aliases:
            if key in self.glyphs and self.glyphs[key]:
                return rng.choice(self.glyphs[key])
        for key in aliases:
            if key in self.fallback and self.fallback[key]:
                return rng.choice(self.fallback[key])
        return None

    def make_glyph_mobject(
        self,
        token: str,
        xheight: float,
        color: str,
        stroke_width: float,
        rng: random.Random,
        scale_override: float = 1.0,
    ) -> tuple[VGroup, float, float, float]:
        """Build a Manim VGroup of smooth centerline VMobjects for `token`.
        Returns `(vgroup, advance, ascent, descent)` in Manim units.
        Origin of glyph is `(0, 0)` = left ink bound at writing baseline.
        """
        xh = float(xheight) * float(scale_override)

        # Synthetic clean hand-drawn operators so key EE symbols always look razor sharp
        synth = self._build_synthetic_symbol(token, xh, color, stroke_width, rng)
        if synth is not None:
            return synth

        rec = self.pick_record(token, rng)
        if rec is None:
            # Tiny blank placeholder advance
            return VGroup(), xh * 0.45, xh * 0.8, 0.0

        # Tight organic micro-variation so lines look super neat and aligned
        sx = xh * rng.uniform(0.985, 1.015)
        sy = xh * rng.uniform(0.985, 1.015)
        y_jit = xh * rng.uniform(-0.012, 0.012)
        tilt = rng.uniform(-0.012, 0.012)

        vg = VGroup()
        for st in rec["strokes"]:
            if len(st) < 2:
                continue
            pts = []
            for px, py in st:
                xx = px * sx + py * sy * tilt
                yy = py * sy + y_jit
                pts.append(np.array([xx, yy, 0.0], dtype=float))
            vm = VMobject(color=color, stroke_width=float(stroke_width))
            if len(pts) >= 3:
                vm.set_points_smoothly(pts)
            else:
                vm.set_points_as_corners(pts)
            vg.add(vm)

        adv = float(rec["advance"]) * sx
        asc = float(rec["ascent"]) * sy
        des = float(rec["descent"]) * sy
        return vg, adv, asc, des

    def _build_synthetic_symbol(
        self,
        token: str,
        xh: float,
        color: str,
        stroke_width: float,
        rng: random.Random,
    ) -> tuple[VGroup, float, float, float] | None:
        def line_vm(p0, p1, wobble=0.015):
            a = np.array([p0[0] * xh, p0[1] * xh, 0.0])
            b = np.array([p1[0] * xh, p1[1] * xh, 0.0])
            mid = 0.5 * (a + b) + np.array([0.0, rng.uniform(-wobble, wobble) * xh, 0.0])
            vm = VMobject(color=color, stroke_width=float(stroke_width))
            vm.set_points_smoothly([a, mid, b])
            return vm

        if token == "°":
            # Clean small crisp degree circle raised cleanly above x-height
            r = 0.16 * xh
            cx, cy = 0.22 * xh, 1.32 * xh
            pts = [
                np.array([cx + r * math.cos(t), cy + r * math.sin(t), 0.0])
                for t in np.linspace(0, 2.0 * math.pi * 1.04, 14)
            ]
            vm = VMobject(color=color, stroke_width=max(1.6, stroke_width * 0.85))
            vm.set_points_smoothly(pts)
            return VGroup(vm), 0.46 * xh, 1.50 * xh, 0.0

        if token == "∥":
            g = VGroup(
                line_vm((0.12, -0.15), (0.18, 1.45), wobble=0.012),
                line_vm((0.40, -0.15), (0.46, 1.45), wobble=0.012),
            )
            return g, 0.68 * xh, 1.45 * xh, 0.15 * xh

        if token == "∠":
            p_top = np.array([0.82 * xh, 1.15 * xh, 0.0])
            p_vtx = np.array([0.06 * xh, 0.02 * xh, 0.0])
            p_bot = np.array([0.92 * xh, 0.04 * xh, 0.0])
            vm = VMobject(color=color, stroke_width=float(stroke_width))
            vm.set_points_as_corners([p_top, p_vtx, p_bot])
            return VGroup(vm), 1.08 * xh, 1.18 * xh, 0.0

        if token in ("'", "′"):
            g = VGroup(line_vm((0.08, 1.05), (0.20, 1.55), wobble=0.008))
            return g, 0.30 * xh, 1.55 * xh, 0.0

        if token == "−":
            # Crisp slightly organic minus bar centered vertically around half x-height
            g = VGroup(line_vm((0.04, 0.56), (0.78, 0.56), wobble=0.018))
            return g, 0.94 * xh, 0.72 * xh, 0.0

        if token == "=":
            # Two crisp slightly organic parallel strokes (guaranteed never a blob!)
            g = VGroup(
                line_vm((0.04, 0.72), (0.82, 0.74), wobble=0.016),
                line_vm((0.06, 0.40), (0.84, 0.42), wobble=0.016),
            )
            return g, 0.98 * xh, 0.82 * xh, 0.0

        if token == "/":
            # Clean diagonal slash without stray dot artifacts
            g = VGroup(line_vm((0.10, -0.08), (0.68, 1.38), wobble=0.018))
            return g, 0.84 * xh, 1.38 * xh, 0.08 * xh

        if token == "×":
            g = VGroup(
                line_vm((0.08, 0.16), (0.72, 0.92), wobble=0.015),
                line_vm((0.72, 0.16), (0.08, 0.92), wobble=0.015),
            )
            return g, 0.92 * xh, 0.96 * xh, 0.0

        if token == "·":
            cx, cy = 0.22 * xh, 0.56 * xh
            r = 0.07 * xh
            pts = [
                np.array([cx + r * math.cos(t), cy + r * math.sin(t), 0.0])
                for t in np.linspace(0, 2.0 * math.pi, 10)
            ]
            vm = VMobject(color=color, stroke_width=max(2.0, stroke_width))
            vm.set_points_smoothly(pts)
            return VGroup(vm), 0.46 * xh, 0.65 * xh, 0.0

        if token == "→":
            g = VGroup(
                line_vm((0.04, 0.54), (1.30, 0.54), wobble=0.015),
                line_vm((1.00, 0.80), (1.32, 0.54), wobble=0.008),
                line_vm((1.32, 0.54), (1.00, 0.28), wobble=0.008),
            )
            return g, 1.50 * xh, 0.84 * xh, 0.0

        if token == "⇒":
            g = VGroup(
                line_vm((0.04, 0.66), (1.28, 0.66), wobble=0.012),
                line_vm((0.04, 0.40), (1.28, 0.40), wobble=0.012),
                line_vm((1.02, 0.86), (1.36, 0.53), wobble=0.008),
                line_vm((1.36, 0.53), (1.02, 0.20), wobble=0.008),
            )
            return g, 1.56 * xh, 0.90 * xh, 0.0

        return None


def resolve_user_hand_dir(hand_dir: str | Path | None = None) -> Path:
    """Resolve user handwriting folder: explicit -> style.json -> bundled assets."""
    if hand_dir is not None:
        return Path(hand_dir)
    cfg = load_style_config()
    cfg_dir = cfg.get("hand_dir")
    if cfg_dir:
        p = Path(cfg_dir)
        if p.is_dir() and (p / "strokes.json").is_file():
            return p
    return DEFAULT_USER_HAND_DIR


@lru_cache(maxsize=4)
def _load_hand_cached(hand_dir_str: str) -> VectorHand:
    hd = Path(hand_dir_str)
    primary = json.loads((hd / "strokes.json").read_text(encoding="utf-8"))
    fb_path = hd / "fallback_strokes.json"
    fallback = json.loads(fb_path.read_text(encoding="utf-8")) if fb_path.is_file() else {"glyphs": {}}
    return VectorHand(hd, primary, fallback)


def load_user_hand(hand_dir: str | Path | None = None) -> VectorHand:
    """Load and cache the vectorized user handwriting profile."""
    return _load_hand_cached(str(resolve_user_hand_dir(hand_dir).resolve()))


# ---------------------------------------------------------------------------
# Lightweight LaTeX-Subset Parser (with bmatrix/pmatrix/parallel/angle/primes)
# ---------------------------------------------------------------------------

_LATEX_TOK_RE = re.compile(r"\\begin\{[a-zA-Z]+\}|\\end\{[a-zA-Z]+\}|\\\\|\\[A-Za-z]+|\\.|[{}^_\[\]&]|\s+|.")


class _MathParser:
    def __init__(self, src: str):
        self.t = _LATEX_TOK_RE.findall(src)
        self.i = 0

    def peek(self, skip_space: bool = True) -> str | None:
        while skip_space and self.i < len(self.t) and self.t[self.i].isspace():
            self.i += 1
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self) -> str | None:
        tok = self.peek()
        self.i += 1
        return tok

    def expr(self, stops: set[str] | None = None) -> tuple:
        stop_set = stops or set()
        nodes = []
        while True:
            tok = self.peek()
            if tok is None or tok in stop_set:
                return ("group", nodes)
            if tok == "}" and "}" not in stop_set:
                self.take()
                continue
            nodes.append(self.scripted())

    def raw_arg(self) -> str:
        if self.peek() != "{":
            return self.take() or ""
        self.take()
        depth, out = 1, []
        while self.i < len(self.t):
            tok = self.t[self.i]
            self.i += 1
            if tok == "{":
                depth += 1
            elif tok == "}":
                depth -= 1
                if depth == 0:
                    break
            out.append(tok[1:] if tok.startswith("\\") and len(tok) == 2 else tok)
        return "".join(out)

    def arg(self) -> tuple:
        tok = self.peek()
        if tok == "{":
            self.take()
            g = self.expr({"}"})
            self.take()
            return g
        return self.atom()

    def scripted(self) -> tuple:
        base = self.atom()
        sup = sub = None
        while self.peek() in ("^", "_", "'"):
            p = self.take()
            if p == "'":
                # Accumulate primes (' or '')
                prime_nodes = [("ch", "′")]
                while self.peek(skip_space=False) == "'":
                    self.take()
                    prime_nodes.append(("ch", "′"))
                if sup is None:
                    sup = ("group", prime_nodes)
                else:
                    sup = ("group", [sup] + prime_nodes)
            elif p == "^":
                sup = self.arg()
            else:
                sub = self.arg()
        if base[0] == "bigop":
            return ("bigop", base[1], sub, sup)
        if sup is not None or sub is not None:
            return ("script", base, sup, sub)
        return base

    def _parse_matrix(self, env: str) -> tuple:
        end_tok = f"\\end{{{env}}}"
        rows: list[list[tuple]] = []
        cur_row: list[tuple] = []
        while True:
            cell = self.expr({"&", "\\\\", end_tok})
            cur_row.append(cell)
            tok = self.peek()
            if tok == "&":
                self.take()
                continue
            if tok == "\\\\":
                self.take()
                rows.append(cur_row)
                cur_row = []
                continue
            if tok == end_tok:
                self.take()
                rows.append(cur_row)
                break
            if tok is None:
                rows.append(cur_row)
                break
        delims = {"bmatrix": ("[", "]"), "pmatrix": ("(", ")"), "vmatrix": ("|", "|")}.get(env, ("[", "]"))
        return ("matrix", rows, delims[0], delims[1])

    def atom(self) -> tuple:
        tok = self.take()
        if tok is None:
            return ("group", [])
        if tok.startswith("\\begin{"):
            env = tok[7:-1]
            return self._parse_matrix(env)
        if tok == "{":
            g = self.expr({"}"})
            self.take()
            return g
        if tok in ("^", "_"):
            self.i -= 1
            return ("group", [])
        if not tok.startswith("\\"):
            return ("ch", {"-": "−", "*": "·", "'": "′"}.get(tok, tok))
        name = tok[1:]
        if name in MATH_SPACES:
            return ("space", MATH_SPACES[name])
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            return ("frac", self.arg(), self.arg())
        if name == "sqrt":
            idx = None
            if self.peek() == "[":
                self.take()
                idx = self.expr({"]"})
                self.take()
            return ("sqrt", idx, self.arg())
        if name in ("sum", "int"):
            return ("bigop", MATH_SYMBOLS[name], None, None)
        if name in ("text", "mathrm", "textrm", "operatorname", "textbf", "mathbf", "mbox"):
            return ("text", self.raw_arg())
        if name in ("vec", "overrightarrow", "bar", "overline", "hat", "widehat", "tilde", "underline"):
            return ("accent", name, self.arg())
        if name == "left":
            left = self.take() or "("
            body = self.expr({"\\right"})
            self.take()
            right = self.take() or ")"
            fix = lambda d: {"\\{": "{", "\\}": "}", "\\|": "‖"}.get(d, d)
            return ("delim", fix(left), body, fix(right))
        if name in ("right", "displaystyle", "limits", "nolimits", "big", "Big", "bigg", "Bigg"):
            return ("group", [])
        if name in MATH_FUNCS:
            return ("func", name)
        if name in MATH_SYMBOLS:
            return ("ch", MATH_SYMBOLS[name])
        return ("text", name)


class _MBox:
    """Layout box storing positioned Manim VGroups + ordered writing tokens."""

    def __init__(self, w: float = 0.0, a: float = 0.0, d: float = 0.0):
        self.w = float(w)
        self.a = float(a)
        self.d = float(d)
        self.tokens: list[tuple[str, VGroup]] = []
        self.eq_x: float | None = None

    def place(self, other: "_MBox", dx: float, dy: float, track_eq: bool = False) -> None:
        for label, vg in other.tokens:
            if len(vg.submobjects) > 0:
                vg.shift(np.array([dx, dy, 0.0]))
            self.tokens.append((label, vg))
        if track_eq and self.eq_x is None and other.eq_x is not None:
            self.eq_x = other.eq_x + dx


def _hcat(boxes: list[_MBox], track_eq: bool = False) -> _MBox:
    out = _MBox()
    for b in boxes:
        out.place(b, out.w, 0.0, track_eq=track_eq)
        out.w += b.w
        out.a = max(out.a, b.a)
        out.d = max(out.d, b.d)
    return out


def _hand_stroke_vm(pts: list[tuple[float, float]], color: str, stroke_width: float) -> VMobject:
    arr = [np.array([p[0], p[1], 0.0], dtype=float) for p in pts]
    vm = VMobject(color=color, stroke_width=float(stroke_width))
    if len(arr) >= 3:
        vm.set_points_smoothly(arr)
    else:
        vm.set_points_as_corners(arr)
    return vm


class _VectorMathLayout:
    def __init__(self, hand: VectorHand, color: str, stroke_width: float, rng: random.Random, color_map: dict[str, str] | None = None):
        self.hand = hand
        self.default_color = color
        self.sw = float(stroke_width)
        self.rng = rng
        self.color_map = color_map or {}

    def _color_for(self, tok: str) -> str:
        return self.color_map.get(tok, self.default_color)

    def _glyph_box(self, ch: str, xh: float, level: int) -> _MBox:
        col = self._color_for(ch)
        sw = max(1.6, self.sw * (0.86 if level > 0 else 1.0))
        vg, adv, asc, des = self.hand.make_glyph_mobject(ch, xh, col, sw, self.rng)
        box = _MBox(adv, asc, des)
        if len(vg.submobjects) > 0:
            box.tokens.append((ch, vg))
        if ch == "=" and level == 0:
            box.eq_x = 0.5 * adv
        if ch in SPACED_OPS:
            pad = xh * (0.34 if level == 0 else 0.14)
            return _hcat([_MBox(pad), box, _MBox(pad)], track_eq=(level == 0))
        if ch in ",;" and level == 0:
            return _hcat([box, _MBox(xh * 0.28)])
        return box

    def _text_box(self, s: str, xh: float, pad_after: float = 0.0) -> _MBox:
        boxes = []
        i = 0
        while i < len(s):
            if s[i] == " ":
                boxes.append(_MBox(xh * 0.50))
                i += 1
                continue
            matched = None
            # Natural ligature merge inside \text{...}
            for k in self.hand.multi_tokens:
                if s.startswith(k, i):
                    matched = k
                    break
            tok = matched if matched is not None else s[i]
            i += len(tok)
            col = self._color_for(tok)
            vg, adv, asc, des = self.hand.make_glyph_mobject(tok, xh, col, max(1.6, self.sw * 0.92), self.rng)
            b = _MBox(adv, asc, des)
            if len(vg.submobjects) > 0:
                b.tokens.append((tok, vg))
            boxes.append(b)
        if pad_after > 0:
            boxes.append(_MBox(xh * pad_after))
        return _hcat(boxes)

    def lay(self, n: tuple, xh: float, level: int = 0) -> _MBox:
        kind = n[0]
        if kind == "group":
            kids = n[1]
            boxes = []
            for i, c in enumerate(kids):
                nxt = kids[i + 1] if i + 1 < len(kids) else None
                prv = kids[i - 1] if i > 0 else None
                if (c == ("ch", ",") or c == ("ch", ".")) and nxt and nxt[0] == "ch" and nxt[1].isdigit() \
                        and prv and prv[0] == "ch" and prv[1].isdigit():
                    boxes.append(self._glyph_box(c[1], xh, 9))
                else:
                    boxes.append(self.lay(c, xh, level))
            return _hcat(boxes, track_eq=(level == 0))
        if kind == "ch":
            return self._glyph_box(n[1], xh, level)
        if kind == "space":
            return _MBox(n[1] * xh)
        if kind == "text":
            return self._text_box(n[1], xh)
        if kind == "func":
            return self._text_box(n[1], xh, pad_after=0.18)
        if kind == "script":
            base = self.lay(n[1], xh, level)
            sxh = xh * (0.66 if level < 2 else 0.78)
            out = _MBox(base.w, base.a, base.d)
            out.place(base, 0.0, 0.0)
            extra_w = 0.0
            if n[2] is not None:
                sup = self.lay(n[2], sxh, level + 1)
                y_sup = max(xh * 0.72, base.a - sup.a * 0.42)
                out.place(sup, base.w + xh * 0.06, y_sup)
                out.a = max(out.a, y_sup + sup.a)
                extra_w = max(extra_w, sup.w)
            if n[3] is not None:
                sub = self.lay(n[3], sxh, level + 1)
                y_sub = -max(xh * 0.36, base.d + xh * 0.14)
                out.place(sub, base.w + xh * 0.04, y_sub)
                out.d = max(out.d, -y_sub + sub.d)
                extra_w = max(extra_w, sub.w)
            out.w = base.w + extra_w + xh * 0.10
            return out
        if kind == "frac":
            fxh = xh * (0.84 if level == 0 else 0.78)
            num = self.lay(n[1], fxh, level + 1)
            den = self.lay(n[2], fxh, level + 1)
            w = max(num.w, den.w) + xh * 0.44
            axis = xh * 0.52
            gap = xh * 0.22
            out = _MBox(w + xh * 0.22)
            # Writing order: numerator -> fraction bar -> denominator (natural!)
            out.place(num, xh * 0.11 + 0.5 * (w - num.w), axis + gap + num.d)
            bar_y = axis
            bar_wob = self.rng.uniform(-0.015, 0.015) * xh
            bar = _hand_stroke_vm(
                [(xh * 0.08, bar_y), (xh * 0.11 + 0.5 * w, bar_y + bar_wob), (xh * 0.14 + w, bar_y)],
                color=self._color_for("frac_bar"),
                stroke_width=max(1.8, self.sw * 0.92),
            )
            out.tokens.append(("frac_bar", VGroup(bar)))
            out.place(den, xh * 0.11 + 0.5 * (w - den.w), axis - gap - den.a)
            out.a = axis + gap + num.d + num.a
            out.d = max(0.0, -(axis - gap - den.a - den.d))
            return out
        if kind == "sqrt":
            body = self.lay(n[2], xh, level)
            top = max(body.a, xh * 1.05) + xh * 0.24
            bot = body.d + xh * 0.12
            x0 = xh * 0.82
            out = _MBox(x0 + body.w + xh * 0.28, top + xh * 0.10, bot)
            rad = _hand_stroke_vm(
                [
                    (0.0, xh * 0.44),
                    (xh * 0.20, xh * 0.56),
                    (xh * 0.44, -bot),
                    (x0 - xh * 0.10, top),
                    (x0 + body.w + xh * 0.16, top),
                ],
                color=self._color_for("sqrt"),
                stroke_width=max(1.8, self.sw * 0.92),
            )
            out.tokens.append(("sqrt", VGroup(rad)))
            if n[1] is not None:
                idx = self.lay(n[1], xh * 0.54, level + 2)
                out.place(idx, 0.0, xh * 0.72)
            out.place(body, x0, 0.0)
            return out
        if kind == "bigop":
            sym, lo_n, up_n = n[1], n[2], n[3]
            sxh = xh * 0.64
            op_box = self._glyph_box(sym, xh * 1.35, level + 1)
            out = _MBox()
            out.place(op_box, 0.0, -xh * 0.12)
            out.w, out.a, out.d = op_box.w, op_box.a - xh * 0.12, op_box.d + xh * 0.12
            ext = 0.0
            if up_n is not None:
                up = self.lay(up_n, sxh, level + 1)
                out.place(up, op_box.w + xh * 0.04, out.a - up.a * 0.85)
                ext = max(ext, up.w)
            if lo_n is not None:
                lo = self.lay(lo_n, sxh, level + 1)
                out.place(lo, op_box.w + xh * 0.02, -out.d - lo.a * 0.10)
                ext = max(ext, lo.w)
                out.d = max(out.d, out.d + lo.d + lo.a * 0.10)
            out.w = op_box.w + ext + xh * 0.25
            return out
        if kind == "accent":
            body = self.lay(n[2], xh, level)
            name = n[1]
            top = max(body.a, xh * 1.05) + xh * 0.20
            out = _MBox(body.w, top + xh * 0.28, body.d)
            out.place(body, 0.0, 0.0)
            x0, x1 = xh * 0.04, max(body.w - xh * 0.04, xh * 0.45)
            col = self._color_for(name)
            sw = max(1.6, self.sw * 0.85)
            if name in ("vec", "overrightarrow"):
                s1 = _hand_stroke_vm([(x0, top), (x1, top)], col, sw)
                s2 = _hand_stroke_vm([(x1 - xh * 0.22, top + xh * 0.16), (x1, top), (x1 - xh * 0.22, top - xh * 0.16)], col, sw)
                out.tokens.append((name, VGroup(s1, s2)))
            elif name in ("bar", "overline"):
                out.tokens.append((name, VGroup(_hand_stroke_vm([(x0, top), (x1, top)], col, sw))))
            elif name == "underline":
                yy = -body.d - xh * 0.18
                out.tokens.append((name, VGroup(_hand_stroke_vm([(x0, yy), (x1, yy)], col, sw))))
            elif name in ("hat", "widehat"):
                xm = 0.5 * (x0 + x1)
                out.tokens.append((name, VGroup(_hand_stroke_vm([(xm - xh * 0.28, top - xh * 0.05), (xm, top + xh * 0.20), (xm + xh * 0.28, top - xh * 0.05)], col, sw))))
            return out
        if kind == "delim":
            body = self.lay(n[2], xh, level)
            a = max(body.a, xh * 1.0) + xh * 0.15
            d = max(body.d, xh * 0.10) + xh * 0.15
            if a + d < xh * 2.25:
                parts = []
                if n[1] != ".":
                    parts.append(self._glyph_box(n[1], xh, 9))
                parts.append(body)
                if n[3] != ".":
                    parts.append(self._glyph_box(n[3], xh, 9))
                return _hcat(parts)
            return self._wrap_tall_delims(body, n[1], n[3], xh, a, d)
        if kind == "matrix":
            rows, dl, dr = n[1], n[2], n[3]
            n_rows = len(rows)
            n_cols = max((len(r) for r in rows), default=1)
            mxh = xh * (0.86 if n_rows <= 2 else 0.74)
            grid = [[self.lay(cell, mxh, level + 1) for cell in r] for r in rows]
            col_ws = [max((grid[r][c].w for r in range(n_rows) if c < len(grid[r])), default=0.0) for c in range(n_cols)]
            row_as = [max((b.a for b in r), default=mxh) for r in grid]
            row_ds = [max((b.d for b in r), default=0.0) for r in grid]
            col_gap = xh * 0.65
            row_gap = xh * 0.42
            total_w = sum(col_ws) + col_gap * max(0, n_cols - 1)
            total_h = sum(row_as[r] + row_ds[r] for r in range(n_rows)) + row_gap * max(0, n_rows - 1)
            body = _MBox(total_w, 0.5 * total_h + xh * 0.45, 0.5 * total_h - xh * 0.45)
            cur_y = body.a
            for r in range(n_rows):
                base_y = cur_y - row_as[r]
                cur_x = 0.0
                for c in range(len(grid[r])):
                    cell_b = grid[r][c]
                    body.place(cell_b, cur_x + 0.5 * (col_ws[c] - cell_b.w), base_y)
                    cur_x += col_ws[c] + col_gap
                cur_y = base_y - row_ds[r] - row_gap
            return self._wrap_tall_delims(body, dl, dr, xh, body.a + xh * 0.14, body.d + xh * 0.14)
        return _MBox()

    def _wrap_tall_delims(self, body: _MBox, dl: str, dr: str, xh: float, a: float, d: float) -> _MBox:
        w = xh * 0.46
        col = self.default_color
        sw = max(1.8, self.sw * 0.90)
        out = _MBox(0.0, a, d)

        def delim_pts(sym: str, x: float) -> list[tuple[float, float]]:
            h = a + d
            if sym == "(":
                return [(x + w * 0.85 - w * 0.65 * math.sin(math.pi * t / 10), -d + h * t / 10) for t in range(11)]
            if sym == ")":
                return [(x + w * 0.15 + w * 0.65 * math.sin(math.pi * t / 10), -d + h * t / 10) for t in range(11)]
            if sym == "[":
                return [(x + w * 0.78, a), (x + w * 0.25, a), (x + w * 0.25, -d), (x + w * 0.78, -d)]
            if sym == "]":
                return [(x + w * 0.22, a), (x + w * 0.75, a), (x + w * 0.75, -d), (x + w * 0.22, -d)]
            return [(x + w * 0.5, a), (x + w * 0.5, -d)]

        if dl != ".":
            out.tokens.append((dl, VGroup(_hand_stroke_vm(delim_pts(dl, 0.0), col, sw))))
            out.w += w + xh * 0.08
        out.place(body, out.w, 0.0)
        out.w += body.w + xh * 0.08
        if dr != ".":
            out.tokens.append((dr, VGroup(_hand_stroke_vm(delim_pts(dr, out.w), col, sw))))
            out.w += w
        return out


# ---------------------------------------------------------------------------
# Public Builders: make_hand_math & make_hand_text
# ---------------------------------------------------------------------------

def make_hand_math(
    expr: str,
    height: float = 0.21,
    color: str = WHITE_INK,
    stroke_width: float = 2.2,
    hand: VectorHand | None = None,
    seed: int = 42,
    max_width: float | None = None,
    color_map: dict[str, str] | None = None,
) -> VGroup:
    """
    Build a crisp, pure-stroke handwritten equation using the user's real vector strokes.
    `height` is the nominal x-height in Manim scene units (~0.24–0.36 reads crisply at 1080p).
    Attaches `._hand_tokens = [(tok_label, tok_vgroup), ...]` in natural writing order
    and `._eq_x` (offset from group center to first top-level `=`).
    """
    h = hand if hand is not None else load_user_hand()
    rng = random.Random(int(seed))
    ast_root = _MathParser(str(expr)).expr()
    lay = _VectorMathLayout(h, color=color, stroke_width=stroke_width, rng=rng, color_map=color_map)
    box = lay.lay(ast_root, float(height), level=0)

    grp = VGroup(*[vg for _, vg in box.tokens])
    if len(grp.submobjects) == 0:
        grp._hand_tokens = []
        grp._eq_x = 0.0
        grp._baseline_offset = 0.0
        return grp

    # Shift so baseline sits at y=0 and group is horizontally centered at x=0
    cx = 0.5 * (float(grp.get_left()[0]) + float(grp.get_right()[0]))
    grp.shift(np.array([-cx, 0.0, 0.0]))
    eq_x_rel = (float(box.eq_x) - cx) if box.eq_x is not None else 0.0

    if max_width is not None and grp.width > float(max_width) and grp.width > 1e-6:
        sc = float(max_width) / float(grp.width)
        grp.scale(sc, about_point=ORIGIN)
        eq_x_rel *= sc

    grp._hand_tokens = box.tokens
    grp._eq_x = float(eq_x_rel)
    grp._baseline_offset = -float(grp.get_center()[1])
    return grp


_INLINE_TAG_RE = re.compile(r"(\$(?P<math>[^$]+)\$)|(\{(?P<col>[a-z]+)\}(?P<txt>.+?)\{/\})")


def make_hand_text(
    text: str,
    height: float = 0.19,
    color: str = WHITE_INK,
    stroke_width: float = 2.1,
    hand: VectorHand | None = None,
    seed: int = 42,
    max_width: float | None = None,
) -> VGroup:
    """
    Build crisp handwritten blackboard text in the user's real vector strokes.
    Supports inline color tags `{cyan}...{/}`, `{gold}...{/}`, `{mint}...{/}`,
    `{coral}...{/}`, `{violet}...{/}` and inline `$...$` math.
    Uses learned multi-char word ligatures (`the`, `for`, `base`, `line`, etc.).
    """
    h = hand if hand is not None else load_user_hand()
    rng = random.Random(int(seed))
    xh = float(height)

    # Parse spans: (kind, content, col)
    spans: list[tuple[str, str, str]] = []
    pos = 0
    s = str(text)
    for m in _INLINE_TAG_RE.finditer(s):
        if m.start() > pos:
            spans.append(("text", s[pos:m.start()], color))
        if m.group("math") is not None:
            spans.append(("math", m.group("math"), color))
        else:
            c_name = m.group("col").lower()
            spans.append(("text", m.group("txt"), COLOR_TAGS.get(c_name, color)))
        pos = m.end()
    if pos < len(s):
        spans.append(("text", s[pos:], color))

    out_box = _MBox()
    for kind, content, col in spans:
        if kind == "math":
            ast_m = _MathParser(content).expr()
            ml = _VectorMathLayout(h, color=col, stroke_width=stroke_width, rng=rng)
            b = ml.lay(ast_m, xh * 1.02, level=0)
            out_box.place(b, out_box.w, 0.0)
            out_box.w += b.w
            out_box.a = max(out_box.a, b.a)
            out_box.d = max(out_box.d, b.d)
            continue

        # Text span with word-ligature merging
        i = 0
        while i < len(content):
            if content[i] == " ":
                out_box.w += xh * 0.72
                i += 1
                continue
            matched = None
            for k in h.multi_tokens:
                if content.startswith(k, i):
                    prev_ok = (i == 0) or (not content[i - 1].isalpha())
                    end_i = i + len(k)
                    next_ok = (end_i >= len(content)) or (not content[end_i].isalpha())
                    if prev_ok and next_ok:
                        matched = k
                        break
            tok = matched if matched is not None else content[i]
            i += len(tok)
            vg, adv, asc, des = h.make_glyph_mobject(tok, xh, col, stroke_width, rng)
            b = _MBox(adv, asc, des)
            if len(vg.submobjects) > 0:
                b.tokens.append((tok, vg))
            out_box.place(b, out_box.w, 0.0)
            out_box.w += b.w
            out_box.a = max(out_box.a, b.a)
            out_box.d = max(out_box.d, b.d)

    grp = VGroup(*[vg for _, vg in out_box.tokens])
    if len(grp.submobjects) == 0:
        grp._hand_tokens = []
        grp._eq_x = 0.0
        grp._baseline_offset = 0.0
        return grp

    cx = 0.5 * (float(grp.get_left()[0]) + float(grp.get_right()[0]))
    grp.shift(np.array([-cx, 0.0, 0.0]))
    if max_width is not None and grp.width > float(max_width) and grp.width > 1e-6:
        sc = float(max_width) / float(grp.width)
        grp.scale(sc, about_point=ORIGIN)

    grp._hand_tokens = out_box.tokens
    grp._eq_x = 0.0
    grp._baseline_offset = -float(grp.get_center()[1])
    return grp


# ---------------------------------------------------------------------------
# Pen-Free Stroke-by-Stroke Writing Animations (show_pen=False ALWAYS default!)
# ---------------------------------------------------------------------------

def _collect_stroke_leaves(mob: Mobject) -> list[VMobject]:
    leaves: list[VMobject] = []
    for sub in mob.get_family():
        if isinstance(sub, VMobject) and sub.has_points() and not sub.submobjects:
            if float(sub.get_stroke_opacity()) > 0.01:
                leaves.append(sub)
    return leaves


def _stroke_len(vm: VMobject) -> float:
    try:
        return max(0.03, float(vm.get_arc_length()))
    except Exception:
        pts = vm.get_points()
        if len(pts) >= 2:
            return max(0.03, float(np.linalg.norm(pts[-1] - pts[0])))
        return 0.05


def _animate_strokes_group(
    scene,
    mobs: Sequence[Mobject],
    run_time: float,
    rate_func: Callable[[float], float] | None = None,
    show_pen: bool = False,
    pen_color: str = CYAN,
) -> None:
    leaves: list[VMobject] = []
    for m in mobs:
        leaves.extend(_collect_stroke_leaves(m))
    if not leaves:
        return

    originals = [lf.copy() for lf in leaves]
    orig_ops = [float(lf.get_stroke_opacity()) for lf in leaves]
    orig_ws = [float(lf.get_stroke_width()) for lf in leaves]
    lengths = [_stroke_len(lf) for lf in leaves]
    total = max(1e-6, sum(lengths))
    starts, ends = [], []
    acc = 0.0
    for seg in lengths:
        starts.append(acc / total)
        acc += seg
        ends.append(acc / total)

    for lf in leaves:
        lf.set_stroke(opacity=0.0)

    nib = None
    if show_pen:
        from .pen import make_pen_nib
        nib = make_pen_nib(accent=pen_color, scale=0.80)
        nib.move_to(originals[0].point_from_proportion(0.0))
        scene.add(nib)

    holder = VGroup(*leaves)

    def _upd(_, alpha: float) -> None:
        a = max(0.0, min(1.0, float(alpha)))
        tip = None
        for i, lf in enumerate(leaves):
            si, ei = starts[i], ends[i]
            orig = originals[i]
            if a <= si:
                lf.set_stroke(opacity=0.0)
            elif a >= ei:
                lf.become(orig)
            else:
                lp = max(0.002, min(1.0, (a - si) / max(1e-6, ei - si)))
                lf.pointwise_become_partial(orig, 0.0, lp)
                lf.set_stroke(opacity=orig_ops[i], width=orig_ws[i])
                tip = orig.point_from_proportion(lp)
        if nib is not None and tip is not None:
            nib.move_to(tip)

    rf = rate_func if rate_func is not None else (lambda t: max(0.0, min(1.0, float(t))))
    scene.play(UpdateFromAlphaFunc(holder, _upd, run_time=max(0.08, float(run_time)), rate_func=rf))
    for lf, orig in zip(leaves, originals):
        lf.become(orig)
    if nib is not None:
        scene.remove(nib)


def write_hand(
    scene,
    hand_mob: VGroup,
    run_time: float = 1.8,
    rate_func: Callable[[float], float] | None = None,
    show_pen: bool = False,
    pen_color: str = CYAN,
) -> None:
    """
    Reveal a `make_hand_text` or `make_hand_math` VGroup stroke-by-stroke
    in natural human writing order — **WITHOUT a pen icon** by default.
    """
    scene.add(hand_mob)
    _animate_strokes_group(
        scene,
        [hand_mob],
        run_time=float(run_time),
        rate_func=rate_func,
        show_pen=show_pen,
        pen_color=pen_color,
    )


def write_hand_synced(
    scene,
    tracker,
    hand_mob: VGroup,
    token_cues: Sequence[tuple[int | str, str | list[str]]],
    stroke_rt: float = 0.42,
    fallback_step: bool = True,
    show_pen: bool = False,
    min_chunk_rt: float = 0.22,
) -> None:
    """
    Write a handwritten equation or text line **symbol-by-symbol synced to Edge-TTS
    WordBoundary timestamps** inside `with speak(...) as tr:` — NO pen icon by default.

    `token_cues`: list of `(token_idx_or_match, word_or_words)` marking when key tokens
    should start writing (e.g., `[(0, "current"), (1, "equals"), (2, "voltage"), (3, "over"), (4, "resistance")]`).
    Tokens before each matched cue write smoothly in sequence so every stroke finishes on time.
    """
    tokens: list[tuple[str, VGroup]] = list(getattr(hand_mob, "_hand_tokens", []))
    if not tokens:
        write_hand(scene, hand_mob, run_time=max(0.4, stroke_rt * 2.0), show_pen=show_pen)
        return

    # Hide everything initially, then add whole group so z_index stays stable
    all_leaves = _collect_stroke_leaves(hand_mob)
    orig_leaf_states = [(lf, lf.copy()) for lf in all_leaves]
    for lf in all_leaves:
        lf.set_stroke(opacity=0.0)
    scene.add(hand_mob)

    # Resolve cues into monotonically increasing (token_idx, target_t) pairs
    n_tok = len(tokens)
    anchors: list[tuple[int, float]] = []
    last_t = 0.0
    for idx_spec, words in token_cues:
        if isinstance(idx_spec, int):
            t_idx = max(0, min(n_tok - 1, idx_spec))
        else:
            t_idx = 0
            for k, (lbl, _) in enumerate(tokens):
                if lbl == idx_spec and (not anchors or k > anchors[-1][0]):
                    t_idx = k
                    break
        t_word = tracker.time_of(words, after=last_t, fallback_frac=min(0.92, (t_idx + 1) / float(n_tok + 1)))
        t_word = max(last_t, float(t_word))
        anchors.append((t_idx, t_word))
        last_t = t_word

    # Sort & ensure start-anchored segment coverage: each anchor (a_idx, a_t)
    # marks the START of tokens[a_idx : next_a_idx] (last segment finishes at n_tok).
    anchors.sort(key=lambda x: x[0])
    dedup_anchors: list[tuple[int, float]] = []
    for a_idx, a_t in anchors:
        if not dedup_anchors or a_idx > dedup_anchors[-1][0]:
            dedup_anchors.append((a_idx, a_t))

    if not dedup_anchors:
        for lf, orig in orig_leaf_states:
            lf.become(orig)
        rem_avail = float(tracker.get_remaining_duration()) if tracker is not None else 1.8
        rt = max(min_chunk_rt, min(rem_avail * 0.85, max(0.75, stroke_rt * n_tok * 0.42)))
        _animate_strokes_group(scene, [vg for _, vg in tokens], run_time=rt, show_pen=show_pen)
        return

    # If the first anchor starts after token 0, animate the prefix before the first anchor
    if dedup_anchors[0][0] > 0:
        prefix = [vg for _, vg in tokens[0:dedup_anchors[0][0]]]
        for vg in prefix:
            for lf, orig in orig_leaf_states:
                if lf in vg.get_family():
                    lf.become(orig)
        elapsed = float(scene.renderer.time) - float(tracker.start_time)
        budget = max(min_chunk_rt, dedup_anchors[0][1] - elapsed - 0.08)
        rt = max(min_chunk_rt, min(budget, max(0.45, stroke_rt * len(prefix) * 0.40)))
        _animate_strokes_group(scene, prefix, run_time=rt, show_pen=show_pen)

    lead = 0.06
    for m, (start_idx, start_t) in enumerate(dedup_anchors):
        end_idx = dedup_anchors[m + 1][0] if m + 1 < len(dedup_anchors) else n_tok
        if end_idx <= start_idx:
            continue
        elapsed = float(scene.renderer.time) - float(tracker.start_time)
        wait_s = (start_t - lead) - elapsed
        if wait_s > 0.05:
            scene.wait(wait_s)
        chunk = [vg for _, vg in tokens[start_idx:end_idx]]
        for vg in chunk:
            for lf, orig in orig_leaf_states:
                if lf in vg.get_family():
                    lf.become(orig)
        if m + 1 < len(dedup_anchors):
            next_t = dedup_anchors[m + 1][1]
            window = max(min_chunk_rt, next_t - start_t - 0.08)
            rt = max(min_chunk_rt, min(window, max(0.85, stroke_rt * len(chunk) * 0.42)))
        else:
            rem_avail = float(tracker.get_remaining_duration()) if tracker is not None else 1.2
            rt = max(min_chunk_rt, min(max(min_chunk_rt, rem_avail * 0.85), max(0.85, stroke_rt * len(chunk) * 0.42)))
        _animate_strokes_group(scene, chunk, run_time=rt, show_pen=show_pen)


# ---------------------------------------------------------------------------
# Continuous Upward-Scrolling Blackboard (Brian Douglas x 3Blue1Brown Hybrid)
# ---------------------------------------------------------------------------

class ScrollingBlackboard:
    """
    Pure #000000 infinite upward-scrolling draft blackboard.

    Layouts:
      - `"top_pinned"`: Diagram/circuit stays pinned at the top; handwritten equations
        scroll smoothly upward underneath a crisp #000000 occlusion curtain + chalk divider.
      - `"split_right"`: Diagram/plot stays alive on the right column; handwritten derivation
        scrolls smoothly upward along the left column.
      - `"full"`: Full-width scrolling black draft board beneath the static header divider.
    """

    def __init__(
        self,
        scene,
        layout: str = "top_pinned",
        pinned_mob: Mobject | None = None,
        top_y: float | None = None,
        bottom_y: float = -3.22,
        left_x: float | None = None,
        right_x: float | None = None,
        line_buff: float = 0.22,
        divider_color: str = "#334155",
        hand: VectorHand | None = None,
        seed: int = 100,
        columns: int = 1,
        col_gap: float = 0.45,
    ):
        self.scene = scene
        self.layout = str(layout).strip().lower()
        self.hand = hand if hand is not None else load_user_hand()
        self.line_buff = float(line_buff)
        self.seed_counter = int(seed)
        self.columns = max(1, int(columns))
        self.col_gap = float(col_gap)
        self.current_col = 0
        self._col_has_items: list[bool] = [False] * self.columns
        self.active_items: list[Mobject] = []
        self.chrome: list[Mobject] = []
        self.cursor_y: float = 0.0
        self.eq_align_x: float | None = None
        self.pinned_mob = pinned_mob

        if self.layout == "split_right":
            self.top_y = float(top_y if top_y is not None else 2.65)
            self.bottom_y = float(bottom_y)
            self.left_x = float(left_x if left_x is not None else -6.15)
            self.right_x = float(right_x if right_x is not None else 0.10)
            self._build_curtain_and_divider(divider_color, vertical_split=True)
        elif self.layout == "full":
            self.top_y = float(top_y if top_y is not None else 2.65)
            self.bottom_y = float(bottom_y)
            self.left_x = float(left_x if left_x is not None else -5.95)
            self.right_x = float(right_x if right_x is not None else 5.95)
            self._build_curtain_and_divider(divider_color, vertical_split=False, draw_top_line=False)
        else:
            # Default: top_pinned
            self.top_y = float(top_y if top_y is not None else 0.85)
            self.bottom_y = float(bottom_y)
            self.left_x = float(left_x if left_x is not None else -5.95)
            self.right_x = float(right_x if right_x is not None else 5.95)
            self._build_curtain_and_divider(divider_color, vertical_split=False, draw_top_line=True)

        total_w = max(1.0, self.right_x - self.left_x)
        col_w = (total_w - self.col_gap * max(0, self.columns - 1)) / float(self.columns)
        self._col_bounds: list[tuple[float, float]] = [
            (self.left_x + i * (col_w + self.col_gap), self.left_x + i * (col_w + self.col_gap) + col_w)
            for i in range(self.columns)
        ]
        if self.columns == 2:
            mid_x = 0.5 * (self.left_x + self.right_x)
            col_div = Line(
                [mid_x, self.top_y - 0.10, 0.0],
                [mid_x, self.bottom_y, 0.0],
                color=divider_color,
                stroke_width=1.2,
                stroke_opacity=0.38,
            )
            col_div.set_z_index(9)
            self.scene.add(col_div)
            self.chrome.append(col_div)

        self.cursor_y = self.top_y - 0.24
        if self.pinned_mob is not None:
            self.pinned_mob.set_z_index(12)
            self.scene.add(self.pinned_mob)

    def _build_curtain_and_divider(
        self,
        divider_color: str,
        vertical_split: bool = False,
        draw_top_line: bool = True,
    ) -> None:
        # Pure #000000 occlusion curtain above top_y so scrolled lines disappear cleanly
        curtain_h = max(0.4, 4.4 - self.top_y)
        curtain = Rectangle(
            width=15.0,
            height=curtain_h,
            fill_color="#000000",
            fill_opacity=1.0,
            stroke_width=0.0,
        ).move_to([0.0, self.top_y + 0.5 * curtain_h, 0.0])
        curtain.set_z_index(8)
        self.scene.add(curtain)
        self.chrome.append(curtain)

        if draw_top_line:
            div = Line(
                [self.left_x - 0.15, self.top_y, 0.0],
                [self.right_x + 0.15, self.top_y, 0.0],
                color=divider_color,
                stroke_width=1.8,
            )
            div.set_z_index(10)
            self.scene.add(div)
            self.chrome.append(div)

        if vertical_split:
            vx = self.right_x + 0.25
            vdiv = Line([vx, self.top_y, 0.0], [vx, self.bottom_y, 0.0], color=divider_color, stroke_width=1.6)
            vdiv.set_z_index(10)
            self.scene.add(vdiv)
            self.chrome.append(vdiv)

    @property
    def col_left_x(self) -> float:
        return self._col_bounds[self.current_col][0]

    @property
    def col_right_x(self) -> float:
        return self._col_bounds[self.current_col][1]

    @property
    def usable_width(self) -> float:
        return max(1.0, self.col_right_x - self.col_left_x)

    def next_column(self) -> bool:
        """Advance cleanly to the next column so ALL prior steps remain visible on screen."""
        if self.current_col + 1 < self.columns:
            self.current_col += 1
            self.cursor_y = self.top_y - 0.24
            self.eq_align_x = None
            self._col_has_items[self.current_col] = False
            return True
        return False

    def _next_seed(self) -> int:
        self.seed_counter += 7
        return self.seed_counter

    def _ensure_space(self, mob_height: float, buff: float, run_time: float = 0.65) -> None:
        has_prev = self._col_has_items[self.current_col]
        target_bottom = self.cursor_y - (0.0 if not has_prev else buff) - mob_height
        if target_bottom < self.bottom_y:
            if self.current_col + 1 < self.columns:
                self.next_column()
            else:
                needed = (self.bottom_y - target_bottom) + 0.18
                self.scroll_up(needed, run_time=run_time)

    def scroll_up(self, dy: float, run_time: float = 0.65) -> None:
        """Smoothly slide every active line & highlight upward by `dy`, pruning clipped top lines."""
        shift_y = float(dy)
        if shift_y <= 0.01:
            return
        if not self.active_items:
            self.cursor_y += shift_y
            return

        anims = []
        to_remove: list[Mobject] = []
        for mob in self.active_items:
            future_top = float(mob.get_top()[1]) + shift_y
            # Dissolve cleanly whenever any part crosses into the divider margin (zero amputated halves!)
            if future_top > self.top_y - 0.08:
                anims.append(mob.animate.shift(UP * shift_y).set_opacity(0.0))
                to_remove.append(mob)
            else:
                anims.append(mob.animate.shift(UP * shift_y))

        self.scene.play(*anims, run_time=float(run_time), rate_func=whip_expo_in_out)
        for mob in to_remove:
            self.scene.remove(mob)
            if mob in self.active_items:
                self.active_items.remove(mob)
        self.cursor_y += shift_y

    def place_next(
        self,
        mob: VGroup,
        align: str = "left",
        buff: float | None = None,
        indent: float = 0.0,
        scroll_rt: float = 0.65,
    ) -> VGroup:
        """Position `mob` below the previous line, auto-scrolling upward if near bottom."""
        b = self.line_buff if buff is None else float(buff)
        self._ensure_space(float(mob.height), buff=b, run_time=scroll_rt)

        y_top = self.cursor_y - (0.0 if not self._col_has_items[self.current_col] else b)
        mob_y = y_top - 0.5 * float(mob.height)

        clx, crx = self.col_left_x, self.col_right_x
        mode = str(align).lower()
        if mode == "center":
            mob_x = 0.5 * (clx + crx)
        elif mode == "eq":
            eq_off = float(getattr(mob, "_eq_x", 0.0))
            if self.eq_align_x is None:
                # Choose a clean default `=` anchor column inside the active column
                self.eq_align_x = clx + min(1.55, 0.28 * self.usable_width) + float(indent)
            mob_x = self.eq_align_x - eq_off
            # Clamp inside active column margins if LHS is extra wide
            if mob_x - 0.5 * float(mob.width) < clx:
                mob_x = clx + 0.5 * float(mob.width)
            if mob_x + 0.5 * float(mob.width) > crx:
                mob_x = crx - 0.5 * float(mob.width)
        else:
            mob_x = clx + float(indent) + 0.5 * float(mob.width)

        mob.move_to(np.array([mob_x, mob_y, 0.0]))
        mob.set_z_index(3)
        self.cursor_y = float(mob.get_bottom()[1])
        self._col_has_items[self.current_col] = True
        self.active_items.append(mob)
        return mob

    def write_line(
        self,
        text: str,
        height: float = 0.18,
        color: str = WHITE_INK,
        stroke_width: float = 2.1,
        align: str = "left",
        indent: float = 0.0,
        buff: float | None = None,
        run_time: float = 1.6,
        tracker=None,
        cues=None,
        show_pen: bool = False,
    ) -> VGroup:
        """Create and write a line of real user handwriting (zero pen icon by default)."""
        mob = make_hand_text(
            text,
            height=height,
            color=color,
            stroke_width=stroke_width,
            hand=self.hand,
            seed=self._next_seed(),
            max_width=self.usable_width - indent - 0.18,
        )
        self.place_next(mob, align=align, buff=buff, indent=indent)
        if tracker is not None and cues is not None:
            write_hand_synced(self.scene, tracker, mob, cues, show_pen=show_pen)
        else:
            write_hand(self.scene, mob, run_time=run_time, show_pen=show_pen)
        return mob

    def write_math(
        self,
        expr: str,
        height: float = 0.20,
        color: str = WHITE_INK,
        stroke_width: float = 2.2,
        align: str = "eq",
        indent: float = 0.0,
        buff: float | None = None,
        run_time: float = 1.9,
        tracker=None,
        token_cues=None,
        color_map: dict[str, str] | None = None,
        show_pen: bool = False,
        reset_eq_align: bool = False,
    ) -> VGroup:
        """Create and write a handwritten equation aligned cleanly on `=` (zero pen icon)."""
        if reset_eq_align:
            self.eq_align_x = None
        mob = make_hand_math(
            expr,
            height=height,
            color=color,
            stroke_width=stroke_width,
            hand=self.hand,
            seed=self._next_seed(),
            max_width=self.usable_width - indent - 0.20,
            color_map=color_map,
        )
        self.place_next(mob, align=align, buff=buff, indent=indent)
        if tracker is not None and token_cues is not None:
            write_hand_synced(self.scene, tracker, mob, token_cues, show_pen=show_pen)
        else:
            write_hand(self.scene, mob, run_time=run_time, show_pen=show_pen)
        return mob

    def box_result(
        self,
        mob: Mobject,
        color: str = MINT,
        buff: float = 0.11,
        run_time: float = 0.70,
        show_pen: bool = False,
    ) -> VGroup:
        """Draw a hand-sketched chalk highlight box around `mob` (scrolls WITH it!)."""
        from .pen import make_sketch_box

        box = make_sketch_box(
            mob,
            buff=buff,
            color=color,
            stroke_width=1.9,
            wobble=0.018,
            double_stroke=True,
            fill_opacity=0.05,
            seed=self._next_seed(),
        )
        box.set_z_index(2)
        self.scene.add(box)
        self._animate_box(box, run_time=run_time, show_pen=show_pen, color=color)
        self.active_items.append(box)
        return box

    def underline(
        self,
        mob: Mobject,
        color: str = GOLD,
        buff: float = 0.06,
        run_time: float = 0.45,
        show_pen: bool = False,
    ) -> VGroup:
        """Draw a hand-sketched chalk underline beneath `mob` (scrolls WITH it!)."""
        from .pen import make_sketch_underline

        ul = make_sketch_underline(mob, color=color, stroke_width=1.9, buff=buff, seed=self._next_seed())
        ul.set_z_index(2)
        self.scene.add(ul)
        _animate_strokes_group(self.scene, [ul], run_time=run_time, show_pen=show_pen, pen_color=color)
        self.active_items.append(ul)
        return ul

    def _animate_box(self, box: VGroup, run_time: float, show_pen: bool, color: str) -> None:
        _animate_strokes_group(self.scene, [box], run_time=run_time, show_pen=show_pen, pen_color=color)

    def clear_board(self, run_time: float = 0.55) -> None:
        """Fade out all scrolled board content + chrome cleanly when switching back to 3B1B full-screen."""
        objs = list(self.active_items) + list(self.chrome)
        if objs:
            self.scene.play(*[FadeOut(o) for o in objs], run_time=float(run_time), rate_func=snap_expo_out)
        self.active_items.clear()
        self.chrome.clear()
        self.current_col = 0
        self._col_has_items = [False] * self.columns
        self.cursor_y = self.top_y - 0.24
        self.eq_align_x = None
