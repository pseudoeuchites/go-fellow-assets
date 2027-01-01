#!/usr/bin/env python3
"""Go Fellow — Master Zero-Regression Pre-Push & Post-Push QA Gate (`tools/preflight_issue_qa.py`).

Runs EVERY automated verification gate in one non-bypassable command:
  1. `verify_html_assets.py`: All <img src> exist on disk AND are Git-tracked, header logos point
     to https://thegofellow.com/, footer includes `Published by Euchites · South Korea`,
     and `links.html` / `custom-review.html` have 0 external sponsor ads.
  2. `verify_tsumego_board.py`: Interactive Node VM click tests on Reveal, all Alt/Trap tabs &
     sub-pills (KO/EN + step playback), off-tree wrong moves (C1/D1/etc.) legal local reply,
     full main-line solve, Undo, SVG viewBox bounds, SGF initial-stone parity, and archive hygiene.
  3. `verify_review_board.py`: Interactive Node VM stepping (KO/EN), curMove-1 AI Alt PV checks,
     Free Play (`tryMode`), toggles, slider/winrate parity, TP PNG existence, zero stale strings.
  4. `verify_commentary.py --strict`: KataGo factual grounding check (0 errors, 0 warnings).
  5. Sponsor Ad Slot & Layout Spec Check:
     - Daily (`index.html`, `issue-*-en/ko.html`, `substack-paste-*.html`) & Review board (`review-*.html`):
       wide 1200x250 Retina / 600x125 display (`.has-banner` fixes aspect-ratio 600 / 125 with padding 0 & border none;
       placeholder uses min-height to prevent mobile text clipping; Review board sponsor sits below left board controls)
     - Tsumego board (`tsumego-*.html`): right-panel 600x500 Retina / 300x250 IAB Medium Rectangle (`.has-banner` aspect-ratio 6 / 5), 0 BMC links
  6. Promo & Muse Safety Check (`promo/YYYY-MM-DD/`):
     - ZERO ambiguous `reel_today.mp4` or undated `reel_comic.mp4`
     - MUST contain dated+issue-numbered reel (`reel_YYYY-MM-DD_issueNN_*.mp4`)
     - `MUSE_PROMPT.md` MUST be 100% inline (zero "READY_TO_POST.md 섹션" indirect references),
       include exact dated+issue reel path, `Continue / Publish / Send` ban + `Draft saved` capture
       stop rule, and date-folder path + Instagram `9:16` preview capture rule.
  7. Optional `--check-live`: Verifies live HTTP 200 on https://thegofellow.com/ pages & banner PNGs.

Usage:
  python3 tools/preflight_issue_qa.py \
    --issue-dir 발행/데일리-제1호 \
    --promo-dir promo/2027-01-01 \
    --issue-num 1
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_step(title: str, cmd: list[str]) -> tuple[bool, str]:
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    out = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode == 0, out


def check_sponsor_specs(issue_dir: Path, errors: list[str]) -> None:
    # Daily wide horizontal 1200x250 (600x125 display) + .has-banner + min-height placeholder check
    daily_files = [ROOT / "index.html"] + sorted(issue_dir.glob("issue-*-en.html")) + sorted(issue_dir.glob("issue-*-ko.html"))
    for df in daily_files:
        txt = df.read_text(encoding="utf-8")
        if "aspect-ratio: 600 / 125" not in txt or "max-width: 600px" not in txt or ".sponsor-slot.has-banner" not in txt:
            errors.append(f"[{df.name}] Missing 600x125 wide sponsor CSS + .has-banner rule")
        if "editor@thegofellow.com?subject=Go%20Fellow%20Sponsor%20Inquiry" not in txt and 'rel="noopener noreferrer sponsored"' not in txt:
            errors.append(f"[{df.name}] Missing Option 3 sponsor mailto or contracted sponsored link")

    for paste in sorted(issue_dir.glob("substack-paste-*.html")) + sorted(issue_dir.glob("blog-paste-*.html")):
        txt = paste.read_text(encoding="utf-8")
        if "SPONSOR_AD_SLOT" not in txt or 'data-sponsor-slot="daily-wide"' not in txt:
            errors.append(f"[{paste.name}] Missing dedicated Substack/Blog 600x125 SPONSOR_AD_SLOT block")
        # Substack/Blog editors strip <a href> off pasted <img>; require an explicit standalone text link with utm_medium=web_banner
        if not re.search(r'<a\b[^>]*utm_medium=web_banner[^>]*>(?!\s*<img\b)[^<]+</a>', txt, re.I):
            errors.append(f"[{paste.name}] Web Edition banner lacks a standalone clickable TEXT link below the image (Substack strips image links on paste!)")

    # Review board: wide horizontal 1200x250 (600x125) below left board controls inside <section class="panel-card">
    for rf in sorted(issue_dir.glob("review-*.html")):
        txt = rf.read_text(encoding="utf-8")
        if "aspect-ratio: 600 / 125" not in txt or ".sponsor.has-banner" not in txt or "max-width: 600px" not in txt:
            errors.append(f"[{rf.name}] Missing 600x125 wide sponsor CSS + .has-banner rule on review board")
        if "buymeacoffee.com" in txt.lower():
            errors.append(f"[{rf.name}] Forbidden Buy Me a Coffee link found on review board")
        if not re.search(r'<section class="panel-card">.*?<aside class="sponsor"[^>]*>.*?</aside>\s*</section>', txt, re.S):
            errors.append(f"[{rf.name}] Review board sponsor must sit inside left <section class=\"panel-card\"> below controls!")
        if "body.compact-mode .sponsor" not in txt:
            errors.append(f"[{rf.name}] Missing body.compact-mode .sponsor hide rule")

    # Tsumego board: right-panel 600x500 (300x250 IAB Medium Rectangle)
    for tf in sorted(issue_dir.glob("tsumego-*.html")):
        txt = tf.read_text(encoding="utf-8")
        if ("aspect-ratio: 6 / 5" not in txt and "aspect-ratio:6 / 5" not in txt) or ".sponsor.has-banner" not in txt:
            errors.append(f"[{tf.name}] Missing 300x250 (aspect-ratio 6 / 5) + .has-banner sponsor CSS on tsumego board")
        if "buymeacoffee.com" in txt.lower():
            errors.append(f"[{tf.name}] Forbidden Buy Me a Coffee link found on tsumego board")
        if re.search(r'</aside>\s*<aside class="sponsor"[^>]*>.*?</aside>\s*</main>', txt, re.S):
            errors.append(f"[{tf.name}] Tsumego sponsor is still at full-width bottom instead of inside right panel!")


def check_tsumego_archive_hygiene(issue_dir: Path, issue_num: int, errors: list[str]) -> None:
    arch_path = ROOT / "tsumego-archive.json"
    if not arch_path.exists():
        errors.append("Missing root tsumego-archive.json")
        return
    data = json.loads(arch_path.read_text(encoding="utf-8"))
    for item in data.get("puzzles", []):
        if item.get("isSample"):
            lbl = (item.get("labelKo", "") + " " + item.get("labelEn", ""))
            if re.search(r"제[1-9]\d*호|Issue\s*0?[1-9]", lbl):
                errors.append(f"tsumego-archive.json sample item '{item.get('id')}' still carries issue number label: {lbl}")
    for tf in sorted(issue_dir.glob("tsumego-*.html")):
        txt = tf.read_text(encoding="utf-8")
        if "item.id !== CURRENT_PUZZLE_ID" not in txt:
            errors.append(f"[{tf.name}] renderArchive() does not exclude CURRENT_PUZZLE_ID from Past Tsumego Archive")


def check_promo_and_muse(promo_dir: Path, issue_num: int, errors: list[str]) -> None:
    if not promo_dir.exists():
        errors.append(f"Promo directory missing: {promo_dir}")
        return
    date_str = promo_dir.name
    issue_tag = f"issue{issue_num:02d}"

    # Ban ambiguous reel filenames
    for forbidden in ("reel_today.mp4", "reel_comic.mp4", "reel_quiz.mp4"):
        if (promo_dir / forbidden).exists():
            errors.append(f"[{promo_dir}] Ambiguous banned reel filename present: {forbidden}")

    mp4s = sorted(promo_dir.glob("*.mp4"))
    expected_prefix = f"reel_{date_str}_{issue_tag}_"
    if not any(m.name.startswith(expected_prefix) for m in mp4s):
        errors.append(f"[{promo_dir}] No dated+issue-numbered reel matching '{expected_prefix}*.mp4' (found {[m.name for m in mp4s]})")
    # From Issue 02 onward, 4-panel comics are strictly banned from promo/reels (tsumego + nextmove only)
    if issue_num >= 2:
        for m in mp4s:
            if "comic" in m.name.lower():
                errors.append(f"[{promo_dir}] Banned comic reel found: {m.name} (promo reels must be tsumego or nextmove only!)")

    muse_path = promo_dir / "MUSE_PROMPT.md"
    if not muse_path.exists():
        errors.append(f"Missing {muse_path}")
        return
    mtxt = muse_path.read_text(encoding="utf-8")
    if expected_prefix not in mtxt:
        errors.append(f"[MUSE_PROMPT.md] Missing exact dated+issue reel filename prefix '{expected_prefix}'")
    if "READY_TO_POST.md 섹션" in mtxt:
        errors.append("[MUSE_PROMPT.md] Contains indirect 'READY_TO_POST.md 섹션' reference — all copy must be 100% inline!")
    for req_phrase in ("Draft saved", "Continue", "Publish", "9:16", date_str, "Add link", "Preview", "utm_medium=web_banner"):
        if req_phrase not in mtxt:
            errors.append(f"[MUSE_PROMPT.md] Missing mandatory safety phrase: '{req_phrase}'")
    if issue_num >= 2 and ("comic-4panel" in mtxt or "_comic" in mtxt):
        errors.append("[MUSE_PROMPT.md] References banned 4-panel comic in promo (comics are banned as promo material from Issue 02+)")
    # Ban raw markdown `**` inside pasteable promo copy blocks (`--- ... ---`)
    for idx, blk in enumerate(re.findall(r"\n---\n(.*?)\n---", mtxt, re.S), 1):
        if "**" in blk:
            errors.append(f"[MUSE_PROMPT.md] Pasteable promo copy block #{idx} contains raw markdown '**' (banned to avoid broken formatting & AI slop look!)")
        if issue_num >= 2 and blk.count("—") > 1:
            errors.append(f"[MUSE_PROMPT.md] Pasteable promo copy block #{idx} overuses em-dash '—' ({blk.count('—')} times — rewrite in natural human tone!)")


def check_live_urls(issue_dir: Path, errors: list[str]) -> None:
    import urllib.parse
    rel_dir = urllib.parse.quote(str(issue_dir.relative_to(ROOT)))
    urls = [
        "https://thegofellow.com/",
        "https://thegofellow.com/assets/banners/masthead_banner_4x1.jpg",
        "https://thegofellow.com/assets/banners/web_edition_banner_en.jpg",
        "https://thegofellow.com/links.html",
        "https://thegofellow.com/custom-review.html",
    ]
    for hf in sorted(issue_dir.glob("*.html")):
        if "paste" in hf.name:
            continue
        urls.append(f"https://thegofellow.com/{rel_dir}/{urllib.parse.quote(hf.name)}")
    for u in urls:
        proc = subprocess.run(
            ["curl", "-sIL", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "10", u],
            capture_output=True,
            text=True,
        )
        code = proc.stdout.strip()
        if proc.returncode != 0 or code != "200":
            errors.append(f"[LIVE] HTTP {code or 'ERR'} for {u}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Go Fellow Master Pre-Push QA Gate")
    ap.add_argument("--issue-dir", required=True, help="e.g. 발행/데일리-제1호")
    ap.add_argument("--promo-dir", required=False, help="e.g. promo/2027-01-01")
    ap.add_argument("--issue-num", type=int, required=True, help="Official issue number (e.g. 1)")
    ap.add_argument("--check-live", action="store_true", help="Also verify live HTTP 200 on thegofellow.com")
    args = ap.parse_args()

    issue_dir = (ROOT / args.issue_dir).resolve()
    errors: list[str] = []

    print(f"=== Go Fellow Master QA Gate — Issue {args.issue_num:02d} ({args.issue_dir}) ===")

    # 1. HTML assets, Git tracking, header logo links, Euchites footer, 0 ads on hub/custom-review
    html_targets = [
        "index.html",
        "links.html",
        "custom-review.html",
        *[str(p.relative_to(ROOT)) for p in sorted(issue_dir.glob("*.html"))],
    ]
    ok, out = run_step("verify_html_assets", ["python3", "tools/verify_html_assets.py", *html_targets])
    print(f"[1/6] HTML Assets & Git Tracking: {'PASS' if ok else 'FAIL'}")
    if not ok:
        errors.append(out)

    # 2. Tsumego interactive verifier
    tsm_htmls = sorted(issue_dir.glob("tsumego-*.html"))
    tsm_sgf = issue_dir / "tsumego_raw.sgf"
    for th in tsm_htmls:
        cmd = ["python3", "tools/verify_tsumego_board.py", "--html", str(th.relative_to(ROOT))]
        if tsm_sgf.exists():
            cmd += ["--sgf", str(tsm_sgf.relative_to(ROOT))]
        ok, out = run_step("verify_tsumego_board", cmd)
        print(f"[2/6] Tsumego Board ({th.name}): {'PASS' if ok else 'FAIL'}")
        if not ok:
            errors.append(out)

    # 3. Review board interactive verifier
    rev_htmls = sorted(issue_dir.glob("review-*.html"))
    game_sgfs = [p for p in sorted(issue_dir.glob("*.sgf")) if p.name != "tsumego_raw.sgf"]
    for rh in rev_htmls:
        cmd = ["python3", "tools/verify_review_board.py", "--html", str(rh.relative_to(ROOT))]
        if game_sgfs:
            cmd += ["--sgf", str(game_sgfs[0].relative_to(ROOT))]
        ok, out = run_step("verify_review_board", cmd)
        print(f"[3/6] Review Board ({rh.name}): {'PASS' if ok else 'FAIL'}")
        if not ok:
            errors.append(out)

    # 4. Commentary strict KataGo grounding verifier
    facts_jsons = sorted(issue_dir.glob("facts_issue_*.json"))
    comm_jsons = sorted(issue_dir.glob("commentary_issue_*.json"))
    if facts_jsons and comm_jsons:
        ok, out = run_step(
            "verify_commentary",
            ["python3", "tools/verify_commentary.py", "--facts", str(facts_jsons[0].relative_to(ROOT)), "--commentary", str(comm_jsons[0].relative_to(ROOT)), "--strict"],
        )
        print(f"[4/6] KataGo Commentary Grounding: {'PASS' if ok else 'FAIL'}")
        if not ok:
            errors.append(out)
    else:
        print("[4/6] KataGo Commentary Grounding: SKIPPED (no facts/commentary JSON found)")

    # 5. Sponsor layout specs & Tsumego archive hygiene
    sp_errs: list[str] = []
    check_sponsor_specs(issue_dir, sp_errs)
    check_tsumego_archive_hygiene(issue_dir, args.issue_num, sp_errs)
    print(f"[5/6] Sponsor 3-Slot Spec & Archive Hygiene: {'PASS' if not sp_errs else 'FAIL'}")
    errors.extend(sp_errs)

    # 6. Promo media naming & Muse safety check
    pr_errs: list[str] = []
    if args.promo_dir:
        check_promo_and_muse((ROOT / args.promo_dir).resolve(), args.issue_num, pr_errs)
        print(f"[6/6] Promo Naming & Muse Safety ({args.promo_dir}): {'PASS' if not pr_errs else 'FAIL'}")
        errors.extend(pr_errs)
    else:
        print("[6/6] Promo Naming & Muse Safety: SKIPPED (--promo-dir not set)")

    # Optional live HTTP 200 verification
    if args.check_live:
        lv_errs: list[str] = []
        check_live_urls(issue_dir, lv_errs)
        print(f"[LIVE] GitHub Pages HTTP 200 Check: {'PASS' if not lv_errs else 'FAIL'}")
        errors.extend(lv_errs)

    if errors:
        print(f"\nOVERALL VERDICT: FAIL ({len(errors)} issue(s))")
        for e in errors:
            print("  -", e)
        return 1

    print("\nOVERALL VERDICT: PASS (0 errors across all gates)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
