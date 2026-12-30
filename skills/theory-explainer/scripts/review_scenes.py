"""
Automated AST & static engineering reviewer for theory-explainer projects.

Audits `narration.py` and scene modules (`s[0-9][0-9]_*.py` or `--files`) for:
  - Missing bilingual SCRIPTS keys or raw LaTeX/ASCII syntax in TTS prose
  - Curiosity questions (`?` / `؟`), expressive emotion variety, plain everyday English (`AI_HYPE_PROSE`), simple calm filler-free Arabic (`AR_FILLER_HYPE_PROSE`), visual-first summarized math/bitstring narration (`VERBOSE_MATH_RECITATION`), full Arabic diacritics (`LOW_ARABIC_TASHKEEL`), and zero raw digits/Latin words in Arabic TTS (`AR_RAW_LATIN_OR_DIGIT`)
  - Missing/incomplete `symbol_table` or invalid `first_beat` references in `writer/studio_contract.json` (`UNEXPLAINED_SYMBOL_CONTRACT`)
  - Enumerated/bulleted lists (`ENUMERATED_LIST`, `ENUMERATED_NARRATION`)
  - Flashing/pop-forward focus pulses (`FLASH_PULSE_FOCUS`: Indicate, Flash, ShowPassingFlash, Circumscribe, Wiggle)
  - Stray `make_arabic_text` calls when English (`en`) is enabled
  - Missing language keys or transient `hold=False` cues in `cue_mark`/`cue_focus`
  - Banned background scatter dots, stars, `make_ambient_field`, or `make_ambient_aura`
  - Unaligned 2-point `make_flow_dots` instead of path-locked `make_path_flow` /
    `make_path_wave` / `make_signal_packets`
  - Uncleaned `DecimalNumber` updaters or raw equations inside `Text(...)`

Usage:
  python review_scenes.py --project-dir . --langs en,ar_fusha
  python review_scenes.py --files scene.py --langs en --strict
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

RAW_TTS_RE = re.compile(r"(\\frac|\\sum|\\int|\\sqrt|->|<=|>=|\b[A-Za-z]+_[A-Za-z0-9]+\b)")
AI_HYPE_RE = re.compile(
    r"\b(delve|tapestry|unleash|paramount|pivotal paradigm|intricate symphony|"
    r"seamless orchestration|harness the power|unlock the secrets|game-changer|"
    r"behold|embark on a journey|testament to|remarkably effortlessly)\b",
    re.IGNORECASE,
)
AR_FILLER_HYPE_RE = re.compile(
    r"(جميل\s+ورائع|رائع\s+وجميل|رائع\s+وأنيق|جميل\s+وأنيق|أنيق\s+ورائع|"
    r"مذهل\s+للغاية|مدهش\s+للغاية|في\s+غاية\s+الروعة|تحفة\s+فنية|بشكل\s+مذهل|بشكل\s+لافت|على\s+نحو\s+لافت|"
    r"بلا\s+أدنى\s+شك|مما\s+لا\s+شك\s+فيه|من\s+الجدير\s+بالذكر|في\s+حقيقة\s+الأمر|من\s+المثير\s+للاهتمام|"
    r"نغوص\s+في\s+أعماق|سبر\s+أغوار|رحلة\s+شيقة|يلعب\s+دوراً?\s+محورياً?|ممهّ?دةً?\s+الطريق|"
    r"تلك\s+اللعنة|كسر\s+اللعنة|مفاجأة\s+صادمة|دون\s+إنذار|همس\s+البشرية|"
    r"ببراعة|بأناقة|فائقة\s+الدقة|\bمذهل(?:ة|اً)?\b|\bساحر(?:ة|اً)?\b|\bعبقري(?:ة|اً)?\b|"
    r"\bصادمة\b|\bينهش\b|\bتهمس\b)",
)
VERBOSE_BIT_RUN_RE = re.compile(
    r"(?:(?:\b(?:zero|one)\b[\s,\-]*){5,}|"
    r"(?:\b(?:صفر|واحد|صفراً|واحداً|وصفر|وواحد)\b[\s،,\-]*){5,})",
    re.IGNORECASE,
)
VERBOSE_DEC_EN_RE = re.compile(
    r"\bpoint\s+(?:zero|one|two|three|four|five|six|seven|eight|nine)\b",
    re.IGNORECASE,
)
VERBOSE_DEC_AR_RE = re.compile(r"فاصلة")
VERBOSE_TERM_CHAIN_EN_RE = re.compile(
    r"(?:\b(?:times|multiplied by|divided by|log)\b.{0,40}\b(?:plus|minus)\b.{0,40}){2,}\b(?:times|multiplied by|divided by|log)\b",
    re.IGNORECASE,
)
VERBOSE_TERM_CHAIN_AR_RE = re.compile(
    r"(?:(?:\b(?:ضرب|مضروب|مضروباً|مقسوماً?|لوغاريتم)\b|\bفي\s+(?:صفر|واحد|اثنين|ثلاثة|أربعة|خمسة|ستة|سبعة|ثمانية|تسعة)).{0,45}\b(?:زائد|ناقص)\b.{0,45}){2,}(?:\b(?:ضرب|مضروب|مضروباً|مقسوماً?|لوغاريتم)\b|\bفي\s+(?:صفر|واحد|اثنين|ثلاثة|أربعة|خمسة|ستة|سبعة|ثمانية|تسعة))",
)
RAW_TEXT_MATH_RE = re.compile(
    r"(\b[A-Za-z]+_[A-Za-z0-9]+\b|->|<=|>=|\^[0-9A-Za-z{(]|\\frac|\\sum|"
    r"\b[A-Za-z][0-9]?\s*=\s*[A-Za-z0-9\\(\[])"
)
ENUM_LIST_RE = re.compile(
    r"(?:^|\n)\s*(?:\{[a-z_]+\}\s*)?(?:[•▪▸‣●○◆◇]\s+|\d+[)\.]\s+[A-Za-z\u0600-\u06FF]|Step\s+\d+\s*[:.)\-]|الخطوة\s+\d+)",
    re.IGNORECASE,
)
NAR_ENUM_RE = re.compile(
    r"(?:\bfirst\b.{1,160}\bsecond\b.{1,160}\bthird\b|\bnumber one\b.{1,160}\bnumber two\b|أولاً.{1,160}ثانياً.{1,160}ثالثاً)",
    re.IGNORECASE | re.DOTALL,
)
_AR_LETTER_RE = re.compile(r"[\u0621-\u063A\u0641-\u064A]")
_TASHKEEL_RE = re.compile(r"[\u064B-\u0652\u0670]")
AR_RAW_LATIN_OR_DIGIT_RE = re.compile(r"(?:[0-9\u0660-\u0669]|\b[A-Za-z]{2,}\b)")


def _strip_arabic_diacritics(s: str) -> str:
    return re.sub(r"[\u064b-\u065f\u0670\u0640]", "", s)


def _measure_tashkeel_ratio(text: str) -> float:
    letters = len(_AR_LETTER_RE.findall(text))
    if letters == 0:
        return 0.0
    return len(_TASHKEEL_RE.findall(text)) / letters


@dataclass
class Finding:
    severity: str  # "ERROR" | "WARN"
    file: str
    line: int
    code: str
    message: str


def _call_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _kw_map(node: ast.Call) -> dict[str, ast.AST]:
    return {kw.arg: kw.value for kw in node.keywords if kw.arg is not None}


def _extract_str_constant(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = [v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str)]
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a = _extract_str_constant(node.left)
        b = _extract_str_constant(node.right)
        if a is not None and b is not None:
            return a + b
    return None


def audit_narration(nar_path: Path, langs: list[str], beat_keys_out: set[str] | None = None) -> list[Finding]:
    findings: list[Finding] = []
    if not nar_path.exists():
        findings.append(Finding("WARN", str(nar_path), 1, "MISSING_NARRATION", "narration.py not found; skipping SCRIPTS audit."))
        return findings

    src = nar_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(nar_path))
    fname = nar_path.name

    scripts_dict: ast.Dict | None = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "SCRIPTS" and isinstance(node.value, ast.Dict):
                    scripts_dict = node.value
                    break
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "SCRIPTS":
            if isinstance(node.value, ast.Dict):
                scripts_dict = node.value

    if scripts_dict is None:
        findings.append(Finding("ERROR", fname, 1, "NO_SCRIPTS_DICT", "SCRIPTS literal dictionary not found in narration.py."))
        return findings

    beat_count = 0
    question_beats = 0
    emotions_seen: set[str] = set()

    for k_node, v_node in zip(scripts_dict.keys, scripts_dict.values):
        beat_key = _extract_str_constant(k_node) if k_node is not None else "<dynamic>"
        if beat_keys_out is not None and beat_key and beat_key != "<dynamic>":
            beat_keys_out.add(beat_key)
        line_no = getattr(k_node or v_node, "lineno", 1)
        if not isinstance(v_node, ast.Dict):
            findings.append(Finding("ERROR", fname, line_no, "BAD_BEAT_ENTRY", f"SCRIPTS[{beat_key!r}] must be a dict."))
            continue
        beat_count += 1
        entry_keys: dict[str, tuple[int, str | None]] = {}
        for ek, ev in zip(v_node.keys, v_node.values):
            ks = _extract_str_constant(ek) if ek is not None else None
            if ks is not None:
                entry_keys[ks] = (getattr(ev, "lineno", line_no), _extract_str_constant(ev))

        emo_val = entry_keys.get("emotion", (line_no, None))[1]
        if emo_val and emo_val.strip():
            emotions_seen.add(emo_val.strip().lower())
        else:
            emotions_seen.add("warm")

        has_question = False
        for lang in langs:
            if lang not in entry_keys:
                findings.append(Finding("ERROR", fname, line_no, "MISSING_SCRIPT_LANG", f"SCRIPTS[{beat_key!r}] is missing '{lang}' narration."))
            else:
                v_line, text_val = entry_keys[lang]
                if text_val is not None and not text_val.strip():
                    findings.append(Finding("ERROR", fname, v_line, "EMPTY_SCRIPT", f"SCRIPTS[{beat_key!r}]['{lang}'] is empty."))
                elif text_val is not None:
                    check_txt = _strip_arabic_diacritics(text_val) if lang == "ar_fusha" else text_val
                    if "?" in text_val or "\u061f" in text_val:
                        has_question = True
                    m = RAW_TTS_RE.search(check_txt)
                    if m:
                        findings.append(
                            Finding(
                                "WARN", fname, v_line, "RAW_MATH_IN_TTS",
                                f"SCRIPTS[{beat_key!r}]['{lang}'] contains raw math syntax ({m.group(0)!r}); write spoken words instead.",
                            )
                        )
                    if lang == "en":
                        hm = AI_HYPE_RE.search(check_txt)
                        if hm:
                            findings.append(
                                Finding(
                                    "WARN", fname, v_line, "AI_HYPE_PROSE",
                                    f"SCRIPTS[{beat_key!r}]['en'] uses stiff AI phrasing ({hm.group(0)!r}); use simple, everyday conversational English.",
                                )
                            )
                    elif lang == "ar_fusha":
                        ahm = AR_FILLER_HYPE_RE.search(check_txt)
                        if ahm:
                            findings.append(
                                Finding(
                                    "WARN", fname, v_line, "AR_FILLER_HYPE_PROSE",
                                    f"SCRIPTS[{beat_key!r}]['ar_fusha'] uses Arabic filler, stacked praise, poetic flair, or stiff translationese ({ahm.group(0)!r}); rewrite in simple, calm, direct everyday Arabic while keeping scientific terms exact.",
                                )
                            )
                        ar_letters_n = len(_AR_LETTER_RE.findall(text_val))
                        if ar_letters_n >= 15:
                            t_ratio = _measure_tashkeel_ratio(text_val)
                            if t_ratio < 0.55:
                                findings.append(
                                    Finding(
                                        "WARN", fname, v_line, "LOW_ARABIC_TASHKEEL",
                                        f"SCRIPTS[{beat_key!r}]['ar_fusha'] has low Arabic diacritics density ({t_ratio:.2f} < 0.55); add full accurate tashkeel (حركات) so ar-KW-FahedNeural sounds lively, natural, and expressive rather than flat.",
                                    )
                                )
                        ldm = AR_RAW_LATIN_OR_DIGIT_RE.search(check_txt)
                        if ldm:
                            findings.append(
                                Finding(
                                    "WARN", fname, v_line, "AR_RAW_LATIN_OR_DIGIT",
                                    f"SCRIPTS[{beat_key!r}]['ar_fusha'] contains raw digits or Latin words ({ldm.group(0)!r}); write spoken Arabic words instead.",
                                )
                            )
                    if NAR_ENUM_RE.search(check_txt):
                        findings.append(
                            Finding(
                                "WARN", fname, v_line, "ENUMERATED_NARRATION",
                                f"SCRIPTS[{beat_key!r}]['{lang}'] reads like a numbered checklist; remove enumerations and connect ideas organically.",
                            )
                        )
                    v_reason = None
                    bm = VERBOSE_BIT_RUN_RE.search(check_txt)
                    if bm:
                        v_reason = f"bitstring run {bm.group(0)!r}"
                    else:
                        dec_n = len(VERBOSE_DEC_AR_RE.findall(check_txt)) if lang == "ar_fusha" else len(VERBOSE_DEC_EN_RE.findall(check_txt))
                        if dec_n >= 5:
                            v_reason = f"{dec_n} spoken decimals in one beat"
                        else:
                            tm = (VERBOSE_TERM_CHAIN_AR_RE if lang == "ar_fusha" else VERBOSE_TERM_CHAIN_EN_RE).search(check_txt)
                            if tm:
                                v_reason = f"term chain {tm.group(0)!r}"
                    if v_reason is not None:
                        findings.append(
                            Finding(
                                "WARN", fname, v_line, "VERBOSE_MATH_RECITATION",
                                f"SCRIPTS[{beat_key!r}]['{lang}'] recites long bitstrings, decimal lists, or repetitive multi-term arithmetic aloud ({v_reason}); let the screen + steady `cue_mark` display the full numbers/terms while narration states only the opening/pattern ('starting with ... and the rest on screen') or points directly to the highlighted result.",
                            )
                        )
        if has_question:
            question_beats += 1

    if beat_count >= 4:
        if question_beats == 0:
            findings.append(
                Finding(
                    "WARN", fname, 1, "MONOTONE_LECTURE",
                    "Narration has 0 curiosity questions ('?' / '؟') across 4+ beats. Spark curiosity by posing questions and letting formulas emerge as answers.",
                )
            )
        if len(emotions_seen) < 2:
            findings.append(
                Finding(
                    "WARN", fname, 1, "FLAT_EMOTION_DELIVERY",
                    "Narration uses only 1 emotion preset across 4+ beats. Vary emotion ('inquisitive', 'curious', 'skeptical', 'thoughtful', 'wonder', 'revelation') for human non-robotic delivery.",
                )
            )
    return findings


def _contains_scatter_dots_loop(loop_node: ast.For) -> bool:
    has_dot = False
    has_random_or_many = False
    iter_node = loop_node.iter
    if isinstance(iter_node, ast.Call) and _call_name(iter_node) == "range" and iter_node.args:
        arg0 = iter_node.args[0]
        if isinstance(arg0, ast.Constant) and isinstance(arg0.value, int) and arg0.value >= 8:
            has_random_or_many = True
    for child in ast.walk(loop_node):
        if isinstance(child, ast.Call):
            cname = _call_name(child)
            if cname == "Dot":
                has_dot = True
            if cname in {"uniform", "randint", "normal", "random"}:
                has_random_or_many = True
    return has_dot and has_random_or_many


def audit_scene(scene_path: Path, langs: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    src = scene_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(scene_path))
    fname = scene_path.name

    uses_decimal = False
    uses_add_updater = False
    uses_clear_updaters = False
    decimal_line = 1

    for node in ast.walk(tree):
        if isinstance(node, ast.For) and _contains_scatter_dots_loop(node):
            findings.append(
                Finding(
                    "ERROR", fname, node.lineno, "BG_DOT_SCATTER",
                    "Scatter loop creating background Dot particles detected. Keep pure #000000 black behind content (optional minimal edge/bottom accent only if it genuinely enhances the topic; never dots or glow wash behind text).",
                )
            )
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        if name is None:
            continue

        if name == "DecimalNumber":
            uses_decimal = True
            decimal_line = node.lineno
        elif name == "add_updater":
            uses_add_updater = True
        elif name == "clear_updaters":
            uses_clear_updaters = True

        if name == "make_pen_nib":
            findings.append(
                Finding(
                    "WARN", fname, node.lineno, "VISIBLE_PEN_NIB",
                    "Avoid visible pen nib icons in derivations; use pen-free stroke-by-stroke user handwriting (`lib/handwriting.py`, `show_pen=False`).",
                )
            )
        if name in {"pen_draw", "pen_derive_steps", "write_hand", "write_hand_synced"}:
            sp_node = _kw_map(node).get("show_pen")
            if isinstance(sp_node, ast.Constant) and sp_node.value is True:
                findings.append(
                    Finding(
                        "WARN", fname, node.lineno, "VISIBLE_PEN_NIB",
                        f"{name}(show_pen=True) draws a distracting pen icon; keep default show_pen=False for natural pen-free blackboard writing.",
                    )
                )

        if name == "make_arabic_text" and "en" in langs:
            findings.append(
                Finding(
                    "ERROR", fname, node.lineno, "DIRECT_ARABIC_TEXT",
                    "Direct make_arabic_text() leaks Arabic into English renders; use bi_text(ar, en) instead.",
                )
            )

        if name in {"make_ambient_field", "make_ambient_aura"}:
            findings.append(
                Finding(
                    "ERROR", fname, node.lineno, "BANNED_BG_DECOR",
                    f"{name}() adds distracting dots or colored glow washes behind text; keep pure #000000 black behind content (optional minimal edge/bottom accent only if it genuinely enhances the topic).",
                )
            )

        if name == "make_flow_dots":
            findings.append(
                Finding(
                    "WARN", fname, node.lineno, "UNALIGNED_FLOW_PRIMITIVE",
                    "Legacy make_flow_dots() only interpolates 2 endpoints; replace with path-locked make_path_flow / make_path_wave / make_signal_packets.",
                )
            )

        if name in {"cue_mark", "cue_focus"}:
            kw = _kw_map(node)
            cues_node = kw.get("cues") or (node.args[2] if len(node.args) >= 3 else None)
            if isinstance(cues_node, ast.Dict):
                cue_entries: dict[str, ast.AST] = {}
                for kn, vn in zip(cues_node.keys, cues_node.values):
                    ks = _extract_str_constant(kn) if kn is not None else None
                    if ks is not None:
                        cue_entries[ks] = vn
                missing = [lg for lg in langs if lg not in cue_entries]
                if missing:
                    findings.append(
                        Finding(
                            "ERROR", fname, node.lineno, "MISSING_CUE_LANG",
                            f"{name}() cues dict is missing language keys {missing} (has {list(cue_entries.keys())}).",
                        )
                    )
                for lg in langs:
                    if lg in cue_entries and isinstance(cue_entries[lg], ast.List) and len(cue_entries[lg].elts) == 0:
                        findings.append(
                            Finding(
                                "ERROR", fname, node.lineno, "CUE_PARITY_MISMATCH",
                                f"{name}() cues[{lg!r}] is an empty list; provide semantic anchor words for bilingual parity.",
                            )
                        )
            hold_node = kw.get("hold")
            style_node = kw.get("style") or (node.args[4] if len(node.args) >= 5 else None)
            style_val = _extract_str_constant(style_node) if style_node is not None else "shade"
            if isinstance(hold_node, ast.Constant) and hold_node.value is False and style_val != "trace":
                findings.append(
                    Finding(
                        "WARN", fname, node.lineno, "TRANSIENT_CUE",
                        f"{name}(hold=False, style={style_val!r}) vanishes immediately; keep default hold=True for sustained topic highlighting.",
                    )
                )

        if name == "FadeOut" and node.args:
            arg0 = node.args[0]
            is_wipe = isinstance(arg0, ast.Starred) and isinstance(arg0.value, ast.Attribute) and arg0.value.attr == "mobjects"
            if not is_wipe and isinstance(arg0, ast.Call) and _call_name(arg0) in {"Group", "VGroup"} and arg0.args:
                sub = arg0.args[0]
                is_wipe = isinstance(sub, ast.Starred) and isinstance(sub.value, ast.Attribute) and sub.value.attr == "mobjects"
            if is_wipe:
                findings.append(
                    Finding(
                        "WARN", fname, node.lineno, "SLIDE_WIPE_RESET",
                        "Full-screen FadeOut(*self.mobjects) creates a slide-swap reset; preserve a surviving anchor with carry_morph / carry_iris / carry_zoom_through / carry_gather_seal.",
                    )
                )

        if name in {"Text", "MarkupText", "MathTex"}:
            fs_node = _kw_map(node).get("font_size")
            if isinstance(fs_node, ast.Constant) and isinstance(fs_node.value, (int, float)) and fs_node.value < 16:
                findings.append(
                    Finding(
                        "WARN", fname, node.lineno, "TINY_FONT",
                        f"{name}(font_size={fs_node.value}) is below 16pt legibility minimum; increase size or split into dedicated camera focus.",
                    )
                )

        if name in {"Indicate", "Flash", "ShowPassingFlash", "Circumscribe", "Wiggle"}:
            findings.append(
                Finding(
                    "WARN", fname, node.lineno, "FLASH_PULSE_FOCUS",
                    f"{name}() creates a distracting bright flash or pop-forward pulse; use steady focus instead — either dim peers + steady shade (cue_mark(..., peers=..., focus_mode='dim_shade')) OR keep background steady and frame/brighten target (cue_mark(..., focus_mode='bright_frame')).",
                )
            )

        if name in {"Text", "MarkupText", "bi_text", "make_hand_text", "write_line", "make_handwritten_note"}:
            for arg_node in node.args[:2]:
                txt_val = _extract_str_constant(arg_node)
                if txt_val and ENUM_LIST_RE.search(txt_val):
                    findings.append(
                        Finding(
                            "WARN", fname, node.lineno, "ENUMERATED_LIST",
                            f"{name}({txt_val[:48]!r}) uses numbered/bulleted list formatting; remove enumerations and explain continuously through connected visuals and flowing prose.",
                        )
                    )
                    break

        if name == "Text" and node.args:
            txt_val = _extract_str_constant(node.args[0])
            if txt_val:
                m = RAW_TEXT_MATH_RE.search(txt_val)
                if m:
                    findings.append(
                        Finding(
                            "WARN", fname, node.lineno, "RAW_MATH_IN_TEXT",
                            f"Text({txt_val!r}) contains math notation ({m.group(0)!r}); render equations cleanly with safe_math/MathTex.",
                        )
                    )

    if uses_decimal and uses_add_updater and not uses_clear_updaters:
        findings.append(
            Finding(
                "WARN", fname, decimal_line, "UNCLEANED_DECIMAL_UPDATER",
                "DecimalNumber uses add_updater without clear_updaters(); clear updaters before FadeOut to prevent ghost ticks.",
            )
        )

    return findings


def audit_contract_symbols(project_dir: Path, beat_keys: set[str]) -> list[Finding]:
    """Validate writer/studio_contract.json symbol_table entries if present."""
    contract_path = project_dir / "writer" / "studio_contract.json"
    if not contract_path.exists():
        return []

    fname = "writer/studio_contract.json"
    try:
        data = json.loads(contract_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [
            Finding(
                "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                f"Could not parse studio_contract.json ({exc}); fix JSON so symbol_table can be audited.",
            )
        ]

    if not isinstance(data, dict):
        return [
            Finding(
                "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                "studio_contract.json root must be an object containing a non-empty 'symbol_table' list.",
            )
        ]

    sym_table = data.get("symbol_table")
    if not isinstance(sym_table, list) or len(sym_table) == 0:
        return [
            Finding(
                "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                "studio_contract.json is missing a non-empty 'symbol_table'; list every letter/variable with its plain meaning, role, and first_beat.",
            )
        ]

    findings: list[Finding] = []
    for idx, entry in enumerate(sym_table):
        if not isinstance(entry, dict):
            findings.append(
                Finding(
                    "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                    f"symbol_table[{idx}] must be an object with 'symbol' and plain meaning ('meaning_en'/'meaning_ar').",
                )
            )
            continue
        symbol = entry.get("symbol")
        if not isinstance(symbol, str) or not symbol.strip():
            findings.append(
                Finding(
                    "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                    f"symbol_table[{idx}] is missing a non-empty 'symbol' name.",
                )
            )
            continue
        has_meaning = any(
            isinstance(entry.get(k), str) and entry[k].strip()
            for k in ("meaning_en", "meaning_ar", "meaning")
        )
        if not has_meaning:
            findings.append(
                Finding(
                    "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                    f"symbol_table entry {symbol!r} lacks a plain meaning ('meaning_en', 'meaning_ar', or 'meaning').",
                )
            )
        first_beat = entry.get("first_beat")
        if isinstance(first_beat, str) and first_beat.strip() and beat_keys:
            if first_beat.strip() not in beat_keys:
                findings.append(
                    Finding(
                        "WARN", fname, 1, "UNEXPLAINED_SYMBOL_CONTRACT",
                        f"symbol_table entry {symbol!r} references first_beat={first_beat!r}, which was not found in SCRIPTS.",
                    )
                )
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Static AST pre-review auditor for theory-explainer scenes & narration.")
    ap.add_argument("--project-dir", type=Path, default=Path("."), help="Project directory containing narration.py and scene files")
    ap.add_argument("--files", nargs="*", type=Path, default=[], help="Explicit scene .py files to audit")
    ap.add_argument("--narration", type=Path, default=None, help="Path to narration.py (default: <project-dir>/narration.py)")
    ap.add_argument("--langs", default="en,ar_fusha", help="Comma-separated required languages (default: en,ar_fusha)")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    args = ap.parse_args()

    proj = args.project_dir.resolve()
    langs = [("ar_fusha" if x.strip().lower() in {"ar", "ar_fusha", "ar-fusha", "arabic"} else "en") for x in args.langs.split(",") if x.strip()]
    nar_path = args.narration.resolve() if args.narration else proj / "narration.py"

    all_findings: list[Finding] = []
    beat_keys: set[str] = set()
    if not args.files or args.narration is not None or nar_path.exists():
        all_findings.extend(audit_narration(nar_path, langs, beat_keys_out=beat_keys))
    all_findings.extend(audit_contract_symbols(proj, beat_keys))

    scene_files = [p.resolve() for p in args.files] if args.files else sorted(proj.glob("s[0-9][0-9]_*.py"))
    if not scene_files:
        all_findings.append(Finding("WARN", str(proj), 1, "NO_SCENES_FOUND", "No s[0-9][0-9]_*.py scene files found to audit."))
    for sf in scene_files:
        all_findings.extend(audit_scene(sf, langs))

    errors = [f for f in all_findings if f.severity == "ERROR"]
    warns = [f for f in all_findings if f.severity == "WARN"]

    for f in all_findings:
        print(f"[{f.severity}] {f.file}:{f.line} ({f.code}) {f.message}")
    print(f"\nREVIEW AUDIT SUMMARY: scenes={len(scene_files)} errors={len(errors)} warnings={len(warns)}")

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
