#!/usr/bin/env python3
"""Go Fellow — Automated HTML Image, Git-Tracking, Logo-Link & Footer Verifier.

Prevents live GitHub Pages 404s (such as untracked local images like
`go-fellow-banner-reddit-4x1-3.png`) and recurring site-wide UI regressions:
  1. Every `<img src>` pointing to `https://thegofellow.com/...` or a local relative path
     MUST exist on disk AND be tracked/staged in Git (`git ls-files`).
  2. Board header logos (`brand-link` / `brand-mark`) MUST point to `https://thegofellow.com/`
     (NEVER `substack.com`).
  3. Every site HTML page (`index.html`, `issue-*.html`, `review-*.html`, `tsumego-*.html`,
     `links.html`, `custom-review.html`) MUST include `Published by Euchites · Seoul`.
  4. `links.html` and `custom-review.html` MUST contain 0 external sponsor ads.

Usage:
  python3 tools/verify_html_assets.py index.html links.html custom-review.html 발행/데일리-제1호/*.html
"""

from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def get_git_tracked_files() -> set[str]:
    out = subprocess.check_output(
        ["git", "-c", "core.quotepath=false", "ls-files"],
        cwd=str(ROOT),
        text=True,
    )
    return set(out.splitlines())


def main(argv: list[str]) -> int:
    if not argv:
        print("Usage: python3 tools/verify_html_assets.py <html_files...>")
        return 2

    tracked = get_git_tracked_files()
    errors: list[str] = []
    checked_imgs = 0

    for raw_arg in argv:
        hp = (ROOT / raw_arg).resolve() if not Path(raw_arg).is_absolute() else Path(raw_arg).resolve()
        if not hp.exists():
            errors.append(f"HTML file missing: {raw_arg}")
            continue
        txt = hp.read_text(encoding="utf-8")
        name = str(hp.relative_to(ROOT))

        # 1. Check all <img src="..."> (ignore HTML comments)
        if "go-fellow-banner-reddit-4x1-3.png" in txt:
            errors.append(f"[{name}] Uses skinny Reddit banner go-fellow-banner-reddit-4x1-3.png! Must use https://thegofellow.com/assets/banners/masthead_banner_4x1.jpg")
        txt_nocomment = re.sub(r'<!--.*?-->', '', txt, flags=re.S)
        for m in re.finditer(r'<img\b[^>]*\bsrc="([^"]+)"', txt_nocomment, re.I):
            src = m.group(1).strip()
            if not src or src.startswith("data:") or "${" in src:
                continue
            checked_imgs += 1
            if src.startswith("https://thegofellow.com/"):
                rel = urllib.parse.unquote(src.replace("https://thegofellow.com/", "").split("?")[0].split("#")[0])
                target = (ROOT / rel).resolve()
            elif src.startswith("http://") or src.startswith("https://"):
                continue
            else:
                rel = urllib.parse.unquote(src.split("?")[0].split("#")[0])
                target = (hp.parent / rel).resolve()

            if not target.exists():
                errors.append(f"[{name}] Missing image on disk: {src} -> {target}")
                continue
            try:
                rel_git = str(target.relative_to(ROOT))
            except ValueError:
                errors.append(f"[{name}] Image outside repo: {src}")
                continue
            if rel_git not in tracked:
                errors.append(f"[{name}] Image NOT tracked in Git (will 404 on GitHub Pages!): {rel_git}")

        # 2. Board header logo must point to thegofellow.com, never substack.com
        for m in re.finditer(r'<a[^>]*class="(?:brand-link|brand-mark)"[^>]*href="([^"]+)"', txt, re.I):
            href = m.group(1)
            if "substack.com" in href or "thegofellow.com" not in href:
                errors.append(f"[{name}] Header logo links to wrong URL: {href} (must be https://thegofellow.com/)")

        # 3. Footer attribution check
        if "Published by Euchites · Seoul" not in txt:
            errors.append(f"[{name}] Missing footer line 'Published by Euchites · Seoul'")

        # 4. Zero external sponsor ads on links.html and custom-review.html
        if hp.name in ("links.html", "custom-review.html"):
            if 'aria-label="Sponsor Banner"' in txt or 'class="sponsor-slot"' in txt or 'class="sponsor"' in txt:
                errors.append(f"[{name}] External sponsor ad found on ad-free page!")

        # 5. Interactive board unified KaTrain audio regression checks
        if re.match(r"^(review|tsumego|nextmove)-.*\.html$", hp.name):
            if 'id="katrain-audio-b64"' not in txt:
                errors.append(f"[{name}] Missing embedded KaTrain audio script id=\"katrain-audio-b64\"")
            if not re.search(r"ctx\.resume\(\)[\s\S]{0,140}\.then\(", txt):
                errors.append(f"[{name}] Missing async ctx.resume().then(...) wait before AudioBufferSource.start()")
            if "pointerdown" not in txt:
                errors.append(f"[{name}] Missing global pointerdown unlock listener for AudioContext")

    if errors:
        print(f"VERDICT: FAIL ({len(errors)} errors across {len(argv)} HTMLs, {checked_imgs} images checked)")
        for e in errors:
            print(f"  [ERROR] {e}")
        return 1

    print(f"VERDICT: PASS (0 errors across {len(argv)} HTMLs, {checked_imgs} images verified on disk + Git-tracked)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
