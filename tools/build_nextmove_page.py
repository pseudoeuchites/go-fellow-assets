#!/usr/bin/env python3
"""Go Fellow — Build a standalone 'Pro's Next Move' 5-Choice HTML page from a validated JSON data file.

Separates fixed HTML/CSS/SVG template (`tools/nextmove_template.html`) from per-issue JSON data,
eliminating manual HTML editing on Tue/Thu issues.

Usage:
  python3 tools/build_nextmove_page.py \
    --data 발행/데일리-제1호/nextmove-2027-01-01-issue01-sample.json \
    --out 발행/데일리-제1호/nextmove-2027-01-01-issue01-sample.html
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "tools" / "nextmove_template.html"
GTP_COLS = "ABCDEFGHJKLMNOPQRST"


def gtp_to_rc(gtp: str) -> tuple[int, int]:
    return 19 - int(gtp[1:]), GTP_COLS.index(gtp[0].upper())


def validate_data(data: dict) -> list[str]:
    errs: list[str] = []
    for req in ("id", "turn", "moveNumber", "view", "black", "white", "options", "title", "context", "hint", "meta", "source"):
        if req not in data:
            errs.append(f"Missing required field: {req}")
    v = data.get("view", {})
    cmin, cmax = v.get("colMin", 0), v.get("colMax", 18)
    rmin, rmax = v.get("rowMin", 0), v.get("rowMax", 18)
    opts = data.get("options", [])
    if len(opts) != 5:
        errs.append(f"Expected exactly 5 options (A-E), got {len(opts)}")
    labels = [o.get("label") for o in opts]
    if labels != ["A", "B", "C", "D", "E"]:
        errs.append(f"Option labels must be A, B, C, D, E in order, got {labels}")
    gtps = [o.get("gtp") for o in opts]
    if len(set(gtps)) != 5:
        errs.append(f"Duplicate candidate coordinates found: {gtps}")
    tiers = sorted(o.get("tier") for o in opts)
    if tiers != [1, 2, 3, 4, 5]:
        errs.append(f"Option tiers must be 1..5 uniquely, got {tiers}")
    for o in opts:
        if "scoreLoss" not in o or "winrateDrop" not in o:
            errs.append(f"Option {o.get('label')} missing scoreLoss or winrateDrop")
        pv = o.get("pv", [])
        if len(pv) != 6 or pv[0] != o.get("gtp"):
            errs.append(f"Option {o.get('label')} PV must be exactly 6 moves starting with {o.get('gtp')}, got {pv}")
        for mv in pv:
            r, c = gtp_to_rc(mv)
            if not (cmin <= c <= cmax and rmin <= r <= rmax):
                errs.append(f"Option {o.get('label')} PV move {mv} (r={r}, c={c}) is outside view ({cmin}..{cmax}, {rmin}..{rmax})")
        a6 = o.get("after6")
        if not isinstance(a6, dict) or "blackWinrate" not in a6 or "blackScoreLead" not in a6:
            errs.append(f"Option {o.get('label')} missing after6.blackWinrate / after6.blackScoreLead")
        for lang in ("ko", "en"):
            note = o.get("note", {}).get(lang, "")
            if not note:
                errs.append(f"Option {o.get('label')} missing {lang} note")
            if "**" in note:
                errs.append(f"Option {o.get('label')} {lang} note contains forbidden '**'")
            v6 = o.get("after6Verdict", {}).get(lang, "")
            if not v6:
                errs.append(f"Option {o.get('label')} missing {lang} after6Verdict")
            if "**" in v6:
                errs.append(f"Option {o.get('label')} {lang} after6Verdict contains forbidden '**'")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Build standalone Pro's Next Move HTML from JSON")
    ap.add_argument("--data", required=True, help="Path to nextmove JSON data file")
    ap.add_argument("--out", required=True, help="Path to output HTML file")
    args = ap.parse_args()

    data_path = (ROOT / args.data).resolve() if not Path(args.data).is_absolute() else Path(args.data)
    out_path = (ROOT / args.out).resolve() if not Path(args.out).is_absolute() else Path(args.out)

    data = json.loads(data_path.read_text(encoding="utf-8"))
    errs = validate_data(data)
    if errs:
        print("VALIDATION FAILED:")
        for e in errs:
            print("  -", e)
        return 1

    tpl = TEMPLATE.read_text(encoding="utf-8")
    page_title = f"{data['title']['en']} · Go Fellow"
    safe_json = json.dumps(data, ensure_ascii=False, indent=2).replace("</script>", "<\\/script>")
    audio_path = ROOT / "assets" / "sounds" / "katrain_embedded_mp3.json"
    audio_json = audio_path.read_text(encoding="utf-8").strip() if audio_path.exists() else "{}"
    html = (
        tpl.replace("__PAGE_TITLE__", page_title)
           .replace("__NEXT_MOVE_JSON__", safe_json)
           .replace("__KATRAIN_AUDIO_B64__", audio_json)
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"[build_nextmove_page] Built {out_path} ({out_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
