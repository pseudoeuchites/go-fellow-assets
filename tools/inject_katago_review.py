#!/usr/bin/env python3
"""Inject real KataGo Colab JSON analysis into a Go Fellow interactive review HTML and/or SGF.

Usage:
  python3 tools/inject_katago_review.py \
      --review 샘플/서브스택/데일리-제3호/review-issue-03.html \
      --json katago_analysis.json \
      [--sgf-out 샘플/서브스택/데일리-제3호/game_analyzed.sgf]

Never fabricates win rates or variations; writes only verified fields from katago_analysis.json.
"""

import argparse
import json
import re
from pathlib import Path

MARKER_START = "/* __KATAGO_DATA_START__ */"
MARKER_END = "/* __KATAGO_DATA_END__ */"


def validate_katago_json(data: dict) -> None:
    required = ["engine", "totalMoves", "winrates", "turningPoints", "recommendations"]
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"Missing required keys in KataGo JSON: {missing}")
    if not isinstance(data["winrates"], list) or len(data["winrates"]) == 0:
        raise ValueError("KataGo JSON 'winrates' list is empty; refusing to inject fake/empty data.")


def inject_html(review_path: Path, data: dict) -> None:
    html = review_path.read_text(encoding="utf-8")
    if MARKER_START not in html or MARKER_END not in html:
        raise RuntimeError(
            f"Could not find injection markers ({MARKER_START} ... {MARKER_END}) in {review_path}"
        )
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    pattern = re.compile(
        re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END),
        flags=re.DOTALL,
    )
    replacement = f"{MARKER_START}\nconst KATAGO_ANALYSIS = {payload};\n{MARKER_END}"
    new_html, count = pattern.subn(replacement, html, count=1)
    if count != 1:
        raise RuntimeError("Failed to replace KataGo data block cleanly.")
    review_path.write_text(new_html, encoding="utf-8")
    print(
        f"Injected KataGo analysis ({data['engine']}, {len(data['winrates'])} turns, "
        f"{len(data['turningPoints'])} turning points) into {review_path}"
    )


def gtp_to_sgf(coord: str) -> str:
    cols = "ABCDEFGHJKLMNOPQRST"
    if not coord or coord.upper() == "PASS":
        return ""
    col = cols.index(coord[0].upper())
    row = 19 - int(coord[1:])
    return chr(ord("a") + col) + chr(ord("a") + row)


def export_annotated_sgf(sgf_in: Path, sgf_out: Path, data: dict) -> None:
    raw = sgf_in.read_text(encoding="utf-8")
    tp_map = {tp["move"]: tp for tp in data.get("turningPoints", [])}
    wr_map = {w["move"]: w for w in data.get("winrates", [])}

    move_idx = 0

    def repl(match: re.Match) -> str:
        nonlocal move_idx
        move_idx += 1
        token = match.group(0)
        wr = wr_map.get(move_idx)
        tp = tp_map.get(move_idx)
        notes = []
        if wr:
            notes.append(f"Black WR: {wr['blackWinrate']:.1f}% (Lead: {wr['blackScoreLead']:+.1f})")
        if tp:
            notes.append(
                f"Turning point ({tp['deltaBlackWinrate']:+.1f}%p) · AI Best: {tp.get('bestMove', '-')}"
            )
            pv = tp.get("pv") or []
            if pv:
                notes.append("AI PV: " + " ".join(pv[:8]))
        if not notes:
            return token
        comment = "\\n".join(notes).replace("]", "\\]")
        return f"{token}C[{comment}]"

    annotated = re.sub(r";[BW]\[[a-s]{2}\]", repl, raw)
    sgf_out.write_text(annotated, encoding="utf-8")
    print(f"Wrote annotated SGF ({move_idx} moves) -> {sgf_out}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Inject KataGo JSON into Go Fellow review HTML/SGF")
    ap.add_argument("--review", required=True, type=Path, help="Target interactive review HTML")
    ap.add_argument("--json", required=True, type=Path, help="katago_analysis.json from Colab")
    ap.add_argument("--sgf-in", type=Path, help="Optional source SGF to annotate")
    ap.add_argument("--sgf-out", type=Path, help="Optional output annotated SGF path")
    args = ap.parse_args()

    data = json.loads(args.json.read_text(encoding="utf-8"))
    validate_katago_json(data)
    inject_html(args.review, data)

    if args.sgf_in and args.sgf_out:
        export_annotated_sgf(args.sgf_in, args.sgf_out, data)


if __name__ == "__main__":
    main()
