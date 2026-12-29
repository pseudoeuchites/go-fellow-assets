#!/usr/bin/env python3
"""Deterministic hallucination & consistency verification guard for Go Fellow commentary.

Python 3.8.2 compatible. Zero external dependencies (stdlib only).

Usage:
  python3 tools/verify_commentary.py --facts facts.json --commentary commentary.json [--strict]
  python3 tools/verify_commentary.py --self-test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

# Regex patterns
RE_FAKE_SYMBOL = re.compile(r"[A-Za-z]\s*位")
RE_GTP_COORD = re.compile(r"(?<![A-Za-z0-9_])([A-HJ-T](?:1[0-9]|[1-9]))(?![A-Za-z0-9_])")
RE_MOVE_NUM_KO = re.compile(r"(?<![0-9.])(\d{1,3})\s*수")
RE_MOVE_NUM_EN = re.compile(r"\b(?:[Mm]ove|MOVE)\s*#?(\d{1,3})\b")
RE_PERCENT = re.compile(r"([+-]?\d{1,3}(?:\.\d+)?)\s*%p?")
RE_POINTS_KO = re.compile(r"([+-]?\d{1,3}(?:\.\d+)?)\s*집")
RE_POINTS_EN = re.compile(r"([+-]?\d{1,3}(?:\.\d+)?)\s*(?:points?|pts?)\b", re.IGNORECASE)

BANNED_INTERNAL_STRINGS = ("tools/", "EchoGo", "돌벗", "TSM-", "opentsumego")

# Mover color mismatch checks (anchored near the turning-point move number)
def _color_mismatch_patterns(played_color: str, move_num: int) -> List[Tuple[re.Pattern, str]]:
    """Return regex patterns that indicate the wrong color was attributed to `move_num`."""
    wrong_ko = "흑" if played_color == "W" else "백"
    wrong_en = "Black" if played_color == "W" else "White"
    m = str(move_num)
    return [
        (re.compile(rf"{wrong_ko}(?:의|\s+제|\s)*{m}\s*수"), f"{wrong_ko} attributed to move {m}"),
        (re.compile(rf"(?:제\s*)?{m}\s*수\s*[:(]?\s*{wrong_ko}(?:\s|번|의|\)|$)"), f"{wrong_ko} attributed to move {m}"),
        (re.compile(rf"\b{wrong_en}(?:'s)?\s+(?:[Mm]ove\s+)?#?{m}\b", re.IGNORECASE), f"{wrong_en} attributed to move {m}"),
        (re.compile(rf"\b[Mm]ove\s+#?{m}\s*\(\s*{wrong_en}\b", re.IGNORECASE), f"{wrong_en} attributed to move {m}"),
        (re.compile(rf"\b[Mm]ove\s+#?{m}\s+by\s+{wrong_en}\b", re.IGNORECASE), f"{wrong_en} attributed to move {m}"),
    ]


def _allowed_numbers(tp: Dict[str, Any]) -> Tuple[List[float], List[float]]:
    """Return (allowed_percentages, allowed_points) derived strictly from verified facts."""
    pcts: Set[float] = set()
    pts: Set[float] = set()

    def add_wr(val: Any) -> None:
        if val is None:
            return
        fv = float(val)
        pcts.add(fv)
        pcts.add(100.0 - fv)

    def add_delta_wr(val: Any) -> None:
        if val is None:
            return
        pcts.add(abs(float(val)))

    def add_pt(val: Any) -> None:
        if val is None:
            return
        pts.add(abs(float(val)))

    add_wr(tp.get("black_wr_before"))
    add_wr(tp.get("black_wr_after"))
    add_wr(tp.get("ai_best_wr"))
    add_delta_wr(tp.get("delta_wr"))

    if tp.get("ai_best_wr") is not None and tp.get("black_wr_after") is not None:
        pcts.add(abs(float(tp["ai_best_wr"]) - float(tp["black_wr_after"])))
    if tp.get("ai_best_wr") is not None and tp.get("black_wr_before") is not None:
        pcts.add(abs(float(tp["ai_best_wr"]) - float(tp["black_wr_before"])))

    add_pt(tp.get("black_score_before"))
    add_pt(tp.get("black_score_after"))
    add_pt(tp.get("delta_score"))
    add_pt(tp.get("score_loss_for_mover"))
    add_pt(tp.get("ai_best_score"))

    if tp.get("ai_best_score") is not None and tp.get("black_score_after") is not None:
        pts.add(abs(float(tp["ai_best_score"]) - float(tp["black_score_after"])))
    if tp.get("ai_best_score") is not None and tp.get("black_score_before") is not None:
        pts.add(abs(float(tp["ai_best_score"]) - float(tp["black_score_before"])))

    for r in tp.get("ai_top3", []):
        add_wr(r.get("black_wr"))
        add_pt(r.get("black_score"))

    # Allow 50% benchmark reference when comparing winrate swings
    pcts.add(50.0)
    return sorted(pcts), sorted(pts)


def _close_to_any(val: float, allowed: List[float], tol: float = 0.6) -> bool:
    av = abs(val)
    return any(abs(av - a) <= tol for a in allowed)


def _count_sentences(text: str) -> int:
    parts = [p.strip() for p in re.split(r"[.!?다요죠]\s+|\n+", text.strip()) if p.strip()]
    return len(parts)


def verify_scene(
    tp: Dict[str, Any],
    ko_text: str,
    en_text: str,
    strict: bool = False,
) -> Dict[str, Any]:
    move_num = int(tp["move"])
    played_color = str(tp["color"]).upper()
    allowed_coords: Set[str] = {str(c).upper() for c in tp.get("allowed_coords", [])}
    allowed_pcts, allowed_pts = _allowed_numbers(tp)

    # Allowed move numbers: move - 1, move, move + 1, plus short PV step counts (1..len(ai_pv))
    pv_len = max(6, len(tp.get("ai_pv", [])))
    allowed_moves: Set[int] = {move_num - 1, move_num, move_num + 1}
    allowed_pv_steps: Set[int] = set(range(1, pv_len + 1))

    errors: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []

    for lang, text in (("ko", ko_text or ""), ("en", en_text or "")):
        if not text.strip():
            errors.append({"lang": lang, "rule": "empty_text", "detail": "Commentary text is empty."})
            continue

        # 1. Banned fake symbols (A位, B位, ...)
        for m in RE_FAKE_SYMBOL.finditer(text):
            errors.append({
                "lang": lang,
                "rule": "banned_fake_symbol",
                "detail": f"Banned pseudo-symbol not drawn on diagram: {m.group(0)!r}",
            })

        # 2. Banned internal/editorial strings
        for banned in BANNED_INTERNAL_STRINGS:
            if banned in text:
                errors.append({
                    "lang": lang,
                    "rule": "banned_internal_string",
                    "detail": f"Banned internal/editorial string found: {banned!r}",
                })

        # 3. Coordinate grounding
        for m in RE_GTP_COORD.finditer(text):
            coord = m.group(1)
            if coord not in allowed_coords:
                errors.append({
                    "lang": lang,
                    "rule": "ungrounded_coordinate",
                    "detail": f"Coordinate {coord!r} is not in allowed_coords for move {move_num}.",
                })

        # 4. Move number grounding
        move_pat = RE_MOVE_NUM_KO if lang == "ko" else RE_MOVE_NUM_EN
        for m in move_pat.finditer(text):
            n = int(m.group(1))
            if n not in allowed_moves and n not in allowed_pv_steps:
                errors.append({
                    "lang": lang,
                    "rule": "ungrounded_move_number",
                    "detail": f"Move number {n} ({m.group(0)!r}) is outside scene context ({move_num - 1}..{move_num + 1}).",
                })

        # 5. Black/White mover consistency
        for pat, desc in _color_mismatch_patterns(played_color, move_num):
            if pat.search(text):
                errors.append({
                    "lang": lang,
                    "rule": "mover_color_mismatch",
                    "detail": f"Color mismatch (actual {played_color} move {move_num}): {desc}.",
                })

        # 6. Winrate percentage grounding
        for m in RE_PERCENT.finditer(text):
            val = float(m.group(1))
            if not _close_to_any(val, allowed_pcts, tol=0.6):
                errors.append({
                    "lang": lang,
                    "rule": "ungrounded_winrate",
                    "detail": f"Percentage {m.group(0)!r} does not match verified facts (±0.6 tolerance).",
                })

        # 7. Score/point grounding
        pt_pat = RE_POINTS_KO if lang == "ko" else RE_POINTS_EN
        for m in pt_pat.finditer(text):
            val = float(m.group(1))
            if not _close_to_any(val, allowed_pts, tol=0.6):
                errors.append({
                    "lang": lang,
                    "rule": "ungrounded_points",
                    "detail": f"Point figure {m.group(0)!r} does not match verified facts (±0.6 tolerance).",
                })

        # 8. Structure & length sanity (warnings)
        sent_count = _count_sentences(text)
        if sent_count < 2:
            warnings.append({
                "lang": lang,
                "rule": "short_commentary",
                "detail": f"Commentary appears terse ({sent_count} sentence(s)); recommend 2+.",
            })
        ai_best = str(tp.get("ai_best_gtp") or "").upper()
        mentions_ai = (
            ("AI" in text or "KataGo" in text or "카타고" in text or "대안" in text or "추천" in text or "alternative" in text.lower())
            or (ai_best and ai_best in text)
        )
        if not mentions_ai:
            warnings.append({
                "lang": lang,
                "rule": "missing_ai_alternative",
                "detail": f"Does not appear to mention AI alternative ({ai_best}).",
            })

    if strict and warnings:
        for w in warnings:
            errors.append({
                "lang": w["lang"],
                "rule": f"strict:{w['rule']}",
                "detail": w["detail"],
            })

    return {
        "move": move_num,
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "warnings": warnings,
    }


def _normalize_commentary(raw: Any) -> Dict[int, Dict[str, str]]:
    out: Dict[int, Dict[str, str]] = {}
    if isinstance(raw, list):
        for item in raw:
            m = int(item["move"])
            out[m] = {"ko": str(item.get("ko", "")), "en": str(item.get("en", ""))}
    elif isinstance(raw, dict):
        # Support {"scenes": [...]} or {"116": {"ko": ..., "en": ...}}
        if "scenes" in raw and isinstance(raw["scenes"], list):
            return _normalize_commentary(raw["scenes"])
        for k, v in raw.items():
            if str(k).isdigit() and isinstance(v, dict):
                out[int(k)] = {"ko": str(v.get("ko", "")), "en": str(v.get("en", ""))}
    return out


def verify_all(facts: Dict[str, Any], commentary_raw: Any, strict: bool = False) -> Dict[str, Any]:
    comm_map = _normalize_commentary(commentary_raw)
    tp_map = {int(tp["move"]): tp for tp in facts.get("turning_points", [])}

    results: List[Dict[str, Any]] = []
    for move_num, comm in sorted(comm_map.items()):
        if move_num not in tp_map:
            results.append({
                "move": move_num,
                "status": "FAIL",
                "errors": [{
                    "lang": "all",
                    "rule": "missing_fact_scene",
                    "detail": f"Move {move_num} not found in facts.json turning_points.",
                }],
                "warnings": [],
            })
            continue
        results.append(verify_scene(tp_map[move_num], comm["ko"], comm["en"], strict=strict))

    if not results:
        return {
            "verdict": "FAIL",
            "error_count": 1,
            "warning_count": 0,
            "scenes": [],
            "message": "No commentary scenes found to verify.",
        }

    total_errors = sum(len(r["errors"]) for r in results)
    total_warnings = sum(len(r["warnings"]) for r in results)
    verdict = "PASS" if total_errors == 0 else "FAIL"
    return {
        "verdict": verdict,
        "error_count": total_errors,
        "warning_count": total_warnings,
        "scenes": results,
    }


def _print_summary(report: Dict[str, Any]) -> None:
    print(f"VERDICT: {report['verdict']} (errors={report['error_count']}, warnings={report['warning_count']})")
    for sc in report.get("scenes", []):
        print(f"  Move {sc['move']}: {sc['status']}")
        for e in sc["errors"]:
            print(f"    [FAIL][{e['lang']}][{e['rule']}] {e['detail']}")
        for w in sc["warnings"]:
            print(f"    [WARN][{w['lang']}][{w['rule']}] {w['detail']}")


def _run_self_test() -> int:
    sample_facts = {
        "schema": "gofellow.facts.v1",
        "turning_points": [
            {
                "move": 116,
                "color": "W",
                "played_gtp": "Q18",
                "prev_gtp": "R18",
                "black_wr_before": 74.6,
                "black_wr_after": 85.81,
                "delta_wr": 11.21,
                "black_score_before": 1.73,
                "black_score_after": 3.4,
                "delta_score": 1.67,
                "score_loss_for_mover": 1.67,
                "ai_best_gtp": "T17",
                "ai_best_wr": 73.6,
                "ai_best_score": 1.54,
                "ai_top3": [
                    {"gtp": "T17", "black_wr": 73.6, "black_score": 1.54, "visits": 331},
                    {"gtp": "Q18", "black_wr": 81.93, "black_score": 3.03, "visits": 58},
                    {"gtp": "S16", "black_wr": 86.38, "black_score": 2.74, "visits": 8},
                ],
                "ai_pv": [
                    {"color": "W", "gtp": "T17"},
                    {"color": "B", "gtp": "E4"},
                    {"color": "W", "gtp": "E8"},
                ],
                "allowed_coords": ["Q18", "R18", "T17", "S16", "S15", "E4", "E8"],
            }
        ],
    }

    good_commentary = [
        {
            "move": 116,
            "ko": (
                "백 116수(Q18)는 우상귀를 서둘러 정리한 수였으나 흑 승률이 74.6%에서 85.8%로 11.2%p 뛰었다. "
                "KataGo 최선 대안인 T17로 두었더라면 집차는 약 1.5집 수준에 머물며 팽팽한 흐름을 유지할 수 있었다."
            ),
            "en": (
                "White's move 116 (Q18) rushed the upper-right corner, pushing Black's winrate from 74.6% to 85.8% (+11.2%p). "
                "Had White played the AI alternative T17, the gap would have stayed around 1.5 points."
            ),
        }
    ]
    good_report = verify_all(sample_facts, good_commentary)
    assert good_report["verdict"] == "PASS", f"Expected PASS on good commentary, got: {good_report}"

    bad_commentary = [
        {
            "move": 116,
            "ko": "흑 116수(A19)는 B位로 두는 것이 좋았고 승률은 99.9%였다. 참고 tools/foo.py",
            "en": "Black's move 116 at A19 dropped the lead to 99.9% and missed move 200.",
        }
    ]
    bad_report = verify_all(sample_facts, bad_commentary)
    assert bad_report["verdict"] == "FAIL", "Expected FAIL on hallucinated commentary!"
    rules_hit = {e["rule"] for s in bad_report["scenes"] for e in s["errors"]}
    for must_hit in ("banned_fake_symbol", "ungrounded_coordinate", "mover_color_mismatch", "ungrounded_winrate", "ungrounded_move_number", "banned_internal_string"):
        assert must_hit in rules_hit, f"Self-test missed expected failure rule {must_hit}; got {rules_hit}"

    print("SELF-TEST PASS: clean commentary -> PASS, hallucinated commentary -> FAIL")
    print(f"  Caught rules: {sorted(rules_hit)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify Go Fellow commentary against KataGo facts.json")
    ap.add_argument("--facts", type=Path, help="Input facts.json produced by go_rules_facts.py")
    ap.add_argument("--commentary", type=Path, help="Input commentary JSON (list or dict by move)")
    ap.add_argument("--json-out", type=Path, help="Optional JSON report output path")
    ap.add_argument("--strict", action="store_true", help="Treat warnings as FAIL")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()

    if args.self_test:
        return _run_self_test()

    if not args.facts or not args.commentary:
        ap.error("--facts and --commentary are required unless using --self-test")

    facts = json.loads(args.facts.read_text(encoding="utf-8"))
    commentary = json.loads(args.commentary.read_text(encoding="utf-8"))
    report = verify_all(facts, commentary, strict=args.strict)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    _print_summary(report)
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
