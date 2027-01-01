#!/usr/bin/env python3
"""Go Fellow — Reusable 9:16 'Pro's Next Move' (5-Choice Comparison) Promo Reel Generator.

Pure Python 3 stdlib + headless Google Chrome + ffmpeg (zero third-party Python dependencies).
Renders v3.1 Warm Hanji Sumi-e 1080×1920 @ 30fps frames with:
  - Official 4:1 sumi-e masthead (`assets/banners/masthead_banner_4x1.jpg`, multiply-blended)
  - Luxury Kaya wood + Nachiguro slate + Hamaguri ivory SVG board (matching nextmove_template.html)
  - Hook with A–E markers & 3-2-1 countdown -> A/E/B/C/D 6-move step-by-step comparisons
    (A–E markers hidden during move playback, accurate Go capture engine) -> Hanji CTA ranking card
  - Real KaTrain studio WAV stone/capture sounds synced via ffmpeg `adelay` to every move timestamp
  - Clean English Hero subtitles (zero coordinates) + 5-choice progress score strip

Usage:
  python3 tools/build_nextmove_reel.py \
    --data 발행/데일리-제1호/nextmove-2027-01-01-issue01-sample.json \
    --voice /path/to/voiceover.mp3 \
    --out promo/2027-01-01/reel_2027-01-01_issue01_nextmove.mp4
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
MASTHEAD_PATH = ROOT / "assets" / "banners" / "masthead_banner_4x1.jpg"
SOUNDS_DIR = ROOT / "assets" / "sounds"
GTP_COLS = "ABCDEFGHJKLMNOPQRST"

# Default Issue 01 verified segment order & captions (overridable via --segments-json)
DEFAULT_ORDER = ["A", "E", "B", "C", "D"]
DEFAULT_CAPTIONS = {
    "hook": "White cuts into the upper right. Which move did the pro play?",
    "A": "A hits outside, but leaves the corner wide open.",
    "E": "E pulls back passively — White cuts outside and takes the side.",
    "B": "B saves the corner, but hands White a crushing wall.",
    "C": "C gets closer, yet Black defends the corner and loses sente.",
    "D": "D is Fan Tingyu's winning move — direct atari, sealing the edge!",
    "cta": "Try all 5 lines on the free board — Link in bio",
}
DEFAULT_RANK_LABELS = {1: "PRO'S BEST MOVE", 2: "2ND", 3: "3RD", 4: "4TH", 5: "WORST"}


def gtp_to_rc(gtp: str) -> Tuple[int, int]:
    return 19 - int(gtp[1:]), GTP_COLS.index(gtp[0].upper())


def other_color(c: str) -> str:
    return "W" if c == "B" else "B"


def build_grid(black: List[str], white: List[str]) -> List[List[Optional[str]]]:
    g: List[List[Optional[str]]] = [[None] * 19 for _ in range(19)]
    for pt in black:
        r, c = gtp_to_rc(pt)
        g[r][c] = "B"
    for pt in white:
        r, c = gtp_to_rc(pt)
        g[r][c] = "W"
    return g


def apply_move(grid: List[List[Optional[str]]], color: str, gtp: str) -> int:
    r, c = gtp_to_rc(gtp)
    if not (0 <= r < 19 and 0 <= c < 19) or grid[r][c] is not None:
        return 0
    grid[r][c] = color
    opp = other_color(color)
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    captured = 0

    def get_group(sr: int, sc: int):
        col = grid[sr][sc]
        stack = [(sr, sc)]
        grp = {(sr, sc)}
        libs = set()
        while stack:
            rr, cc = stack.pop()
            for dr, dc in dirs:
                nr, nc = rr + dr, cc + dc
                if 0 <= nr < 19 and 0 <= nc < 19:
                    v = grid[nr][nc]
                    if v is None:
                        libs.add((nr, nc))
                    elif v == col and (nr, nc) not in grp:
                        grp.add((nr, nc))
                        stack.append((nr, nc))
        return grp, libs

    for dr, dc in dirs:
        nr, nc = r + dr, c + dc
        if 0 <= nr < 19 and 0 <= nc < 19 and grid[nr][nc] == opp:
            grp, libs = get_group(nr, nc)
            if not libs:
                for gr, gc in grp:
                    grid[gr][gc] = None
                    captured += 1
    return captured


def probe_duration(ffmpeg: str, media_path: Path) -> float:
    proc = subprocess.run([ffmpeg, "-i", str(media_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        raise RuntimeError(f"Could not read duration from {media_path}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def detect_segments(ffmpeg: str, voice_path: Path, voice_dur: float, order: List[str]) -> Dict[str, Tuple[float, float]]:
    """Auto-detect 7 segment boundaries via silencedetect (hook + 5 options + cta)."""
    total_dur = max(voice_dur + 1.65, 36.20 if abs(voice_dur - 34.51) < 0.25 else voice_dur + 1.5)
    # Verified Issue 01 timing if voice matches 34.51s duration closely
    if abs(voice_dur - 34.51) < 0.25 and order == ["A", "E", "B", "C", "D"]:
        return {
            "hook": (0.00, 6.45),
            "A": (6.45, 11.45),
            "E": (11.45, 15.60),
            "B": (15.60, 19.95),
            "C": (19.95, 24.30),
            "D": (24.30, 31.50),
            "cta": (31.50, round(total_dur, 2)),
        }

    proc = subprocess.run(
        [ffmpeg, "-i", str(voice_path), "-af", "silencedetect=noise=-35dB:d=0.45", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mids: List[float] = []
    cur_start: Optional[float] = None
    for line in proc.stderr.splitlines():
        ms = re.search(r"silence_start:\s*([0-9.]+)", line)
        me = re.search(r"silence_end:\s*([0-9.]+)", line)
        if ms:
            cur_start = float(ms.group(1))
        elif me and cur_start is not None:
            end = float(me.group(1))
            if end - cur_start >= 0.48:
                mids.append(round((cur_start + end) / 2.0, 2))
            cur_start = None

    keys = ["hook"] + order + ["cta"]
    needed_cuts = len(keys) - 1
    if len(mids) >= needed_cuts:
        # Pick the evenly spaced subset closest to proportional expectations
        targets = [voice_dur * (i / len(keys)) for i in range(1, len(keys))]
        chosen: List[float] = []
        last_idx = -1
        for t in targets:
            candidates = [(abs(mids[i] - t), i) for i in range(last_idx + 1, len(mids))]
            if candidates:
                _, idx = min(candidates)
                chosen.append(mids[idx])
                last_idx = idx
            else:
                chosen.append(round(t, 2))
    else:
        chosen = [round(voice_dur * (i / len(keys)), 2) for i in range(1, len(keys))]

    bounds = [0.0] + chosen + [round(total_dur, 2)]
    return {keys[i]: (bounds[i], bounds[i + 1]) for i in range(len(keys))}


def render_board_svg(data: dict, active_opt: Optional[dict], pv_step: int, show_markers: bool) -> str:
    """Render photorealistic Kaya wood + Nachiguro slate + Hamaguri ivory SVG board."""
    v = data["view"]
    cmin, cmax, rmin, rmax = v["colMin"], v["colMax"], v["rowMin"], v["rowMax"]
    cols_n = cmax - cmin + 1
    rows_n = rmax - rmin + 1
    cell = 78
    pad_l, pad_r, pad_t, pad_b = 56, 46, 46, 54
    W = pad_l + (cols_n - 1) * cell + pad_r
    H = pad_t + (rows_n - 1) * cell + pad_b
    stone_r = cell * 0.468

    x_of = lambda c: pad_l + (c - cmin) * cell
    y_of = lambda r: pad_t + (r - rmin) * cell

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" height="100%" style="display:block;">',
        "<defs>",
        # Warm honey-amber Kaya wood
        '<linearGradient id="kayaGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#D7A358"/>'
        '<stop offset="38%" stop-color="#D29C4F"/>'
        '<stop offset="70%" stop-color="#D5A054"/>'
        '<stop offset="100%" stop-color="#CA9447"/></linearGradient>',
        '<filter id="kayaGrain" x="0%" y="0%" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.22 0.0045" numOctaves="4" seed="11" result="noise"/>'
        '<feColorMatrix type="matrix" values="0.38 0 0 0 0.24  0.24 0 0 0 0.13  0.09 0 0 0 0.04  0 0 0 0.12 0" in="noise" result="grain"/></filter>',
        '<radialGradient id="woodSheen" cx="24%" cy="20%" r="88%">'
        '<stop offset="0%" stop-color="#FFF5DA" stop-opacity="0.14"/>'
        '<stop offset="58%" stop-color="#D29C4F" stop-opacity="0"/>'
        '<stop offset="100%" stop-color="#4A3012" stop-opacity="0.15"/></radialGradient>',
        # Nachiguro slate black stone
        '<radialGradient id="bStone" cx="31%" cy="25%" r="72%">'
        '<stop offset="0%" stop-color="#5A5D66"/>'
        '<stop offset="30%" stop-color="#2E3036"/>'
        '<stop offset="68%" stop-color="#15161A"/>'
        '<stop offset="100%" stop-color="#070709"/></radialGradient>',
        '<radialGradient id="bSpec" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.22"/>'
        '<stop offset="52%" stop-color="#FFFFFF" stop-opacity="0.08"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>',
        '<radialGradient id="bBounce" cx="76%" cy="80%" r="50%">'
        '<stop offset="0%" stop-color="rgb(195,145,75)" stop-opacity="0.14"/>'
        '<stop offset="100%" stop-color="rgb(195,145,75)" stop-opacity="0"/></radialGradient>',
        # Hamaguri clamshell ivory white stone
        '<radialGradient id="wStone" cx="31%" cy="25%" r="74%">'
        '<stop offset="0%" stop-color="#FFFFFF"/>'
        '<stop offset="42%" stop-color="#F6F3EB"/>'
        '<stop offset="80%" stop-color="#E1DACB"/>'
        '<stop offset="100%" stop-color="#C2B9A6"/></radialGradient>',
        '<radialGradient id="wSpec" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.54"/>'
        '<stop offset="55%" stop-color="#FFFFFF" stop-opacity="0.16"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>',
        '<radialGradient id="wBounce" cx="74%" cy="78%" r="54%">'
        '<stop offset="0%" stop-color="rgb(218,162,78)" stop-opacity="0.22"/>'
        '<stop offset="65%" stop-color="rgb(218,162,78)" stop-opacity="0.05"/>'
        '<stop offset="100%" stop-color="rgb(218,162,78)" stop-opacity="0"/></radialGradient>',
        '<pattern id="clamShell" width="46" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(-10)">'
        '<path d="M0 3.2 Q11.5 1.4 23 3.4 T46 3.2" fill="none" stroke="#9C907A" stroke-width="0.7" stroke-opacity="0.075"/>'
        '<path d="M0 7.5 Q11.5 9.1 23 7.2 T46 7.5" fill="none" stroke="#FFFFFF" stroke-width="0.6" stroke-opacity="0.08"/>'
        '<path d="M0 11.4 Q11.5 9.8 23 11.6 T46 11.4" fill="none" stroke="#9C907A" stroke-width="0.55" stroke-opacity="0.055"/></pattern>',
        # Dual shadow (tight contact AO + soft 4-o'clock drop shadow)
        f'<filter id="stShadow" x="-45%" y="-45%" width="210%" height="210%">'
        f'<feDropShadow dx="0.8" dy="1.8" stdDeviation="1.6" flood-color="#140C04" flood-opacity="0.46"/>'
        f'<feDropShadow dx="{stone_r * 0.14:.2f}" dy="{stone_r * 0.18:.2f}" stdDeviation="{stone_r * 0.14:.2f}" flood-color="#221508" flood-opacity="0.28"/>'
        f'</filter>',
        '<filter id="badgeShadow" x="-25%" y="-25%" width="155%" height="155%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="2.2" flood-color="#1E150B" flood-opacity="0.34"/></filter>',
        "</defs>",
        # Wood surface + fine vertical parallel fibers + sheen + bevel rim
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#kayaGrad)"/>',
        f'<rect x="0" y="0" width="{W}" height="{H}" filter="url(#kayaGrain)"/>',
    ]

    gx = 6
    i = 0
    while gx < W:
        sway = ((i % 3) - 1) * 2.2
        op = 0.105 if i % 4 == 0 else (0.08 if i % 2 == 0 else 0.068)
        sw = 1.35 if i % 5 == 0 else 0.85
        stroke = "#6B4416" if i % 3 == 0 else "#805320"
        parts.append(
            f'<path d="M {gx} 0 C {gx + sway:.1f} {H * 0.33:.1f}, {gx - sway * 0.7:.1f} {H * 0.66:.1f}, {gx + sway * 0.3:.1f} {H}" '
            f'fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{op}"/>'
        )
        i += 1
        gx += 9 + ((i * 5) % 8)

    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#woodSheen)"/>')
    parts.append(f'<polyline points="2,{H-2} 2,2 {W-2},2" fill="none" stroke="#F5DCA8" stroke-width="4" stroke-opacity="0.45"/>')
    parts.append(f'<polyline points="{W-2},2 {W-2},{H-2} 2,{H-2}" fill="none" stroke="#6F481A" stroke-width="4.2" stroke-opacity="0.46"/>')

    # Grid lines
    for r in range(rmin, rmax + 1):
        is_edge = r in (0, 18)
        x1 = x_of(0) if cmin == 0 else x_of(cmin) - 24
        x2 = x_of(18) if cmax == 18 else x_of(cmax) + 24
        parts.append(f'<line x1="{x1}" y1="{y_of(r)}" x2="{x2}" y2="{y_of(r)}" stroke="#261C12" stroke-width="{3.0 if is_edge else 1.55}"/>')
    for c in range(cmin, cmax + 1):
        is_edge = c in (0, 18)
        y1 = y_of(0) if rmin == 0 else y_of(rmin) - 24
        y2 = y_of(18) if rmax == 18 else y_of(rmax) + 24
        parts.append(f'<line x1="{x_of(c)}" y1="{y1}" x2="{x_of(c)}" y2="{y2}" stroke="#261C12" stroke-width="{3.0 if is_edge else 1.55}"/>')

    # Star points
    for sr in (3, 9, 15):
        for sc in (3, 9, 15):
            if rmin <= sr <= rmax and cmin <= sc <= cmax:
                parts.append(f'<circle cx="{x_of(sc)}" cy="{y_of(sr)}" r="5.6" fill="#1D150C"/>')

    # Compute board state
    grid = build_grid(data["black"], data["white"])
    pv_marks: Dict[Tuple[int, int], Tuple[int, str]] = {}
    last_pv_rc: Optional[Tuple[int, int]] = None
    if active_opt and pv_step > 0:
        col = data["turn"]
        for idx in range(min(pv_step, len(active_opt["pv"]))):
            gtp = active_opt["pv"][idx]
            apply_move(grid, col, gtp)
            rc = gtp_to_rc(gtp)
            pv_marks[rc] = (idx + 1, col)
            last_pv_rc = rc
            col = other_color(col)

    last_move_rc: Optional[Tuple[int, int]] = None
    if data.get("lastMove") and pv_step == 0:
        lm = gtp_to_rc(data["lastMove"])
        if rmin <= lm[0] <= rmax and cmin <= lm[1] <= cmax:
            last_move_rc = lm

    # Draw stones
    for r in range(rmin, rmax + 1):
        for c in range(cmin, cmax + 1):
            col = grid[r][c]
            if not col:
                continue
            cx, cy = x_of(c), y_of(r)
            is_pv = (r, c) in pv_marks
            spec_op = "0.80" if (is_pv or (r, c) == last_move_rc) else "1.0"
            parts.append('<g filter="url(#stShadow)">')
            if col == "B":
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="{stone_r:.2f}" fill="url(#bStone)" stroke="#070709" stroke-width="0.7"/>')
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="{stone_r - 0.5:.2f}" fill="url(#bBounce)"/>')
                sx, sy = cx - stone_r * 0.38, cy - stone_r * 0.50
                parts.append(
                    f'<ellipse cx="{sx:.1f}" cy="{sy:.1f}" rx="{stone_r * 0.44:.1f}" ry="{stone_r * 0.30:.1f}" '
                    f'transform="rotate(-28 {sx:.1f} {sy:.1f})" fill="url(#bSpec)" fill-opacity="{spec_op}"/>'
                )
            else:
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="{stone_r:.2f}" fill="url(#wStone)" stroke="#9A907D" stroke-width="0.7"/>')
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="{stone_r - 0.5:.2f}" fill="url(#clamShell)" fill-opacity="0.78"/>')
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="{stone_r - 0.5:.2f}" fill="url(#wBounce)"/>')
                sx, sy = cx - stone_r * 0.38, cy - stone_r * 0.48
                parts.append(
                    f'<ellipse cx="{sx:.1f}" cy="{sy:.1f}" rx="{stone_r * 0.42:.1f}" ry="{stone_r * 0.28:.1f}" '
                    f'transform="rotate(-28 {sx:.1f} {sy:.1f})" fill="url(#wSpec)" fill-opacity="{spec_op}"/>'
                )
            parts.append("</g>")
            if is_pv:
                num, pcol = pv_marks[(r, c)]
                if (r, c) == last_pv_rc:
                    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{stone_r - 2.2:.2f}" fill="none" stroke="#A83226" stroke-width="3.6"/>')
                fill_t = "#FAF7F0" if pcol == "B" else "#171614"
                parts.append(
                    f'<text x="{cx}" y="{cy + 9.0}" text-anchor="middle" font-family="Avenir Next, Helvetica Neue, sans-serif" '
                    f'font-size="26" font-weight="800" fill="{fill_t}">{num}</text>'
                )

    # Last move marker ring during hook
    if last_move_rc and pv_step == 0:
        lr, lc = last_move_rc
        lcol = grid[lr][lc]
        ring_c = "#FAF7F0" if lcol == "B" else "#A83226"
        parts.append(f'<circle cx="{x_of(lc)}" cy="{y_of(lr)}" r="{stone_r * 0.40:.1f}" fill="none" stroke="{ring_c}" stroke-width="3.4"/>')

    # A–E markers strictly during Hook only (hidden during 1–6 move playback!)
    if show_markers:
        for opt in data["options"]:
            r, c = gtp_to_rc(opt["gtp"])
            if not (rmin <= r <= rmax and cmin <= c <= cmax):
                continue
            cx, cy = x_of(c), y_of(r)
            parts.append('<g filter="url(#badgeShadow)">')
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="25.5" fill="#FBF8F1" stroke="#171614" stroke-width="3.2" fill-opacity="0.97"/>')
            parts.append(
                f'<text x="{cx}" y="{cy + 9.2}" text-anchor="middle" font-family="Georgia, serif" '
                f'font-size="26" font-weight="800" fill="#171614">{html.escape(opt["label"])}</text>'
            )
            parts.append("</g>")

    parts.append("</svg>")
    return "".join(parts)


def build_frame_html(
    masthead_b64: str,
    data: dict,
    order: List[str],
    state: dict,
) -> str:
    """Build one 1080×1920 Warm Hanji Sumi-e HTML frame for headless Chrome."""
    issue_num = int(data.get("issueNumber", 1))
    kicker = f"PRO'S NEXT MOVE · ISSUE {issue_num:02d}"
    mode = state["mode"]  # "hook" | "opt" | "cta"
    subtitle = html.escape(state["subtitle"])
    revealed_set = set(state.get("revealed", []))
    active_label = state.get("active_label")

    # Masthead header (y: 52..200) — full unclipped 4:1 sumi-e banner
    header_html = f"""
    <div style="width:100%;display:flex;flex-direction:column;align-items:center;padding-top:50px;">
      <div style="width:820px;height:142px;overflow:hidden;display:flex;align-items:center;justify-content:center;">
        <img src="data:image/jpeg;base64,{masthead_b64}" alt="Go Fellow"
             style="width:820px;height:auto;mix-blend-mode:multiply;filter:brightness(1.05) contrast(1.06);"/>
      </div>
      <div style="margin-top:6px;font-family:'Avenir Next','Helvetica Neue',sans-serif;font-size:21px;font-weight:800;letter-spacing:0.20em;color:#6B5846;text-transform:uppercase;">{kicker}</div>
    </div>"""

    if mode == "cta":
        rows_html = []
        for idx, opt in enumerate(sorted(data["options"], key=lambda o: o["tier"]), start=1):
            is_best = opt["tier"] == 1
            is_worst = opt["tier"] == 5
            bg = "#EAF4EE" if is_best else ("#F7EBE8" if is_worst else "#FBF8F1")
            bdr = "#B5D9C4" if is_best else ("#DFB9B3" if is_worst else "#D5CEBE")
            badge_bg = "#1E5A36" if is_best else ("#A83226" if is_worst else "#4A4945")
            score_txt = "0.0 pts (Best)" if is_best else f"{opt['scoreLoss']:.1f} pts"
            score_col = "#1E5A36" if is_best else ("#A83226" if is_worst else "#4A4945")
            tag_txt = "PRO'S BEST MOVE" if is_best else DEFAULT_RANK_LABELS.get(opt["tier"], "MISTAKE")
            rows_html.append(f"""
            <div style="display:flex;align-items:center;justify-content:space-between;padding:22px 28px;border-radius:18px;background:{bg};border:2px solid {bdr};">
              <div style="display:flex;align-items:center;gap:20px;">
                <span style="font-family:'Avenir Next',sans-serif;font-size:24px;font-weight:800;color:#76746E;width:38px;">#{idx}</span>
                <span style="display:inline-flex;align-items:center;justify-content:center;width:54px;height:54px;border-radius:50%;background:{badge_bg};color:#FAF7F0;font-family:Georgia,serif;font-size:28px;font-weight:800;">{opt['label']}</span>
                <span style="font-family:'Avenir Next',sans-serif;font-size:24px;font-weight:800;color:#171614;letter-spacing:0.04em;">{tag_txt}</span>
              </div>
              <span style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:26px;font-weight:800;color:{score_col};">{score_txt}</span>
            </div>""")
        body_html = f"""
        {header_html}
        <div style="width:940px;margin:48px auto 0;background:#FBF8F1;border:2px solid #D5CEBE;border-radius:28px;padding:48px 42px;box-shadow:0 18px 48px rgba(23,22,20,0.09);">
          <div style="text-align:center;font-family:Georgia,serif;font-size:48px;font-weight:700;color:#171614;line-height:1.22;margin-bottom:10px;">All 5 Moves Ranked</div>
          <div style="text-align:center;font-family:'Avenir Next',sans-serif;font-size:23px;font-weight:600;color:#6B5846;margin-bottom:34px;">KataGo 1,000 visits · 6-move local verification</div>
          <div style="display:flex;flex-direction:column;gap:16px;">{''.join(rows_html)}</div>
          <div style="margin-top:44px;text-align:center;">
            <div style="font-family:Georgia,serif;font-size:32px;font-weight:700;color:#171614;margin-bottom:18px;">Play all 5 lines free at thegofellow.com</div>
            <div style="display:inline-flex;align-items:center;justify-content:center;padding:20px 54px;border-radius:999px;background:#171614;color:#FAF7F0;font-family:'Avenir Next',sans-serif;font-size:30px;font-weight:800;letter-spacing:0.03em;">Link in bio →</div>
          </div>
        </div>
        <div style="width:920px;margin:44px auto 0;text-align:center;font-family:'Avenir Next',sans-serif;font-size:26px;font-weight:700;color:#4A4945;">{subtitle}</div>"""
    else:
        # Top pill badge
        badge_bg = "#171614"
        badge_txt = "WHICH MOVE DID THE PRO PLAY?"
        countdown = state.get("countdown")
        if mode == "opt":
            opt = state["opt"]
            tier = opt["tier"]
            if tier == 1:
                badge_bg = "#1E5A36"
                badge_txt = f"★ {opt['label']} · PRO'S BEST MOVE · 0.0 PTS"
            elif tier == 5:
                badge_bg = "#A83226"
                badge_txt = f"{opt['label']} · WORST · {opt['scoreLoss']:.1f} PTS"
            elif tier == 4:
                badge_bg = "#6B5846"
                badge_txt = f"{opt['label']} · 4TH · {opt['scoreLoss']:.1f} PTS"
            elif tier == 3:
                badge_bg = "#59544C"
                badge_txt = f"{opt['label']} · 3RD · {opt['scoreLoss']:.1f} PTS"
            else:
                badge_bg = "#4A4945"
                badge_txt = f"{opt['label']} · 2ND · {opt['scoreLoss']:.1f} PTS"

        cd_html = ""
        if countdown is not None:
            cd_html = f'<span style="display:inline-flex;align-items:center;justify-content:center;width:54px;height:54px;border-radius:50%;background:#A83226;color:#FAF7F0;font-family:Georgia,serif;font-size:30px;font-weight:800;margin-left:14px;box-shadow:0 6px 16px rgba(168,50,38,0.35);">{countdown}</span>'

        # Board SVG
        board_svg = render_board_svg(
            data=data,
            active_opt=state.get("opt"),
            pv_step=state.get("pv_step", 0),
            show_markers=(mode == "hook"),
        )

        # 5-choice score progress strip
        opts_by_label = {o["label"]: o for o in data["options"]}
        chips_html = []
        for lbl in order:
            o = opts_by_label[lbl]
            is_act = (lbl == active_label)
            is_rev = (lbl in revealed_set)
            if is_rev and o["tier"] == 1:
                cbg, cbdr, ccol, sc_col = "#1E5A36", "#1E5A36", "#FAF7F0", "#D6EFE0"
                sc_txt = "BEST"
            elif is_rev and o["tier"] == 5:
                cbg, cbdr, ccol, sc_col = "#A83226", "#A83226", "#FAF7F0", "#F8DBD7"
                sc_txt = f"{o['scoreLoss']:.1f}"
            elif is_rev:
                cbg, cbdr, ccol, sc_col = "#4A4945", "#4A4945", "#FAF7F0", "#E6E0D4"
                sc_txt = f"{o['scoreLoss']:.1f}"
            else:
                cbg, cbdr, ccol, sc_col = "#FBF8F1", "#CFC6B5", "#171614", "#8A8377"
                sc_txt = "—"
            ring = "box-shadow:0 0 0 4px #171614;" if is_act else "box-shadow:0 4px 12px rgba(23,22,20,0.06);"
            chips_html.append(f"""
            <div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:12px 6px;border-radius:16px;background:{cbg};border:2px solid {cbdr};{ring}">
              <span style="font-family:Georgia,serif;font-size:32px;font-weight:800;color:{ccol};line-height:1;">{lbl}</span>
              <span style="margin-top:4px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:20px;font-weight:800;color:{sc_col};line-height:1.1;">{sc_txt}</span>
            </div>""")

        step_pill = ""
        if mode == "opt":
            pv_s = state.get("pv_step", 0)
            pv_t = len(state["opt"]["pv"])
            step_pill = f'<span style="position:absolute;top:18px;right:20px;background:rgba(23,22,20,0.86);color:#FAF7F0;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:21px;font-weight:800;padding:6px 14px;border-radius:999px;">{pv_s}/{pv_t}</span>'

        body_html = f"""
        {header_html}
        <div style="height:82px;display:flex;align-items:center;justify-content:center;margin-top:18px;">
          <div style="display:inline-flex;align-items:center;padding:14px 34px;border-radius:999px;background:{badge_bg};color:#FAF7F0;font-family:'Avenir Next','Helvetica Neue',sans-serif;font-size:27px;font-weight:800;letter-spacing:0.05em;box-shadow:0 10px 24px rgba(23,22,20,0.18);">{html.escape(badge_txt)}</div>
          {cd_html}
        </div>
        <div style="position:relative;width:960px;height:1036px;margin:20px auto 0;border-radius:20px;overflow:hidden;border:6px solid #3D2D1D;box-shadow:0 22px 52px rgba(46,33,18,0.28);background:#D29C4F;">
          {board_svg}
          {step_pill}
        </div>
        <div style="width:940px;margin:34px auto 0;display:flex;gap:14px;">{''.join(chips_html)}</div>
        <div style="width:940px;margin:28px auto 0;min-height:112px;display:flex;align-items:center;justify-content:center;text-align:center;font-family:Georgia,serif;font-size:35px;font-weight:700;line-height:1.30;color:#171614;padding:0 16px;">{subtitle}</div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1920px; overflow: hidden;
    background: #F2ECE0;
    background-image: radial-gradient(circle at 20% 15%, rgba(255,251,240,0.65), transparent 55%),
                      radial-gradient(circle at 80% 85%, rgba(212,197,172,0.38), transparent 60%);
    color: #171614;
  }}
</style>
</head>
<body>
  {body_html}
</body>
</html>"""


def chrome_render_png(html_path: Path, png_path: Path) -> None:
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        "--window-size=1080,1920",
        "--force-device-scale-factor=1",
        f"--screenshot={png_path}",
        f"file://{html_path}",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"Chrome screenshot failed for {html_path}: {proc.stderr.strip()}")


def build_sound_events(data: dict, segs: Dict[str, Tuple[float, float]], order: List[str]) -> Tuple[List[Tuple[float, float, Path]], List[dict]]:
    """Compute exact timeline segments (start, end, state_id) and stone click sound events."""
    opts_by_label = {o["label"]: o for o in data["options"]}
    stone_files = [SOUNDS_DIR / f"stone{i}.wav" for i in range(1, 6)]
    cap_file = SOUNDS_DIR / "capturing.wav"
    last_idx = -1
    rng = random.Random(20270101)

    def pick_wav(is_cap: bool) -> Path:
        nonlocal last_idx
        if is_cap and cap_file.exists():
            return cap_file
        idx = rng.randrange(len(stone_files))
        if idx == last_idx:
            idx = (idx + 1) % len(stone_files)
        last_idx = idx
        return stone_files[idx]

    sound_events: List[Tuple[float, float, Path]] = []
    timeline: List[dict] = []

    # 1. Hook (with 3-2-1 countdown in final 3 seconds)
    hs, he = segs["hook"]
    cd_start = max(hs, he - 3.0)
    if cd_start > hs + 0.05:
        timeline.append({"id": "hook_main", "start": hs, "end": cd_start, "mode": "hook", "countdown": None, "revealed": [], "active_label": None})
    for step_i, val in enumerate((3, 2, 1)):
        t0 = cd_start + step_i * ((he - cd_start) / 3.0)
        t1 = cd_start + (step_i + 1) * ((he - cd_start) / 3.0)
        timeline.append({"id": f"hook_cd{val}", "start": t0, "end": t1, "mode": "hook", "countdown": val, "revealed": [], "active_label": None})

    # 2. Five candidate comparisons in narration order
    revealed: List[str] = []
    for lbl in order:
        opt = opts_by_label[lbl]
        s0, s1 = segs[lbl]
        dur = s1 - s0
        n_moves = len(opt["pv"])
        lead_in = 0.28
        hold_tail = min(1.05, dur * 0.24)
        play_span = max(1.2, dur - lead_in - hold_tail)
        step_dt = play_span / n_moves

        revealed_now = revealed + [lbl]
        # Brief clean board intro (0 moves yet, markers hidden)
        timeline.append({
            "id": f"opt_{lbl}_0", "start": s0, "end": s0 + lead_in,
            "mode": "opt", "opt": opt, "pv_step": 0,
            "revealed": list(revealed_now), "active_label": lbl,
        })

        grid = build_grid(data["black"], data["white"])
        col = data["turn"]
        for m_idx in range(n_moves):
            gtp = opt["pv"][m_idx]
            caps = apply_move(grid, col, gtp)
            t0 = s0 + lead_in + m_idx * step_dt
            t1 = s1 if (m_idx == n_moves - 1) else (s0 + lead_in + (m_idx + 1) * step_dt)
            timeline.append({
                "id": f"opt_{lbl}_{m_idx + 1}", "start": t0, "end": t1,
                "mode": "opt", "opt": opt, "pv_step": m_idx + 1,
                "revealed": list(revealed_now), "active_label": lbl,
            })
            sound_events.append((t0, 0.55, pick_wav(caps > 0)))
            col = other_color(col)
        revealed = revealed_now

    # 3. Closing CTA card
    cs, ce = segs["cta"]
    timeline.append({"id": "cta", "start": cs, "end": ce, "mode": "cta", "revealed": list(revealed), "active_label": None})
    return sound_events, timeline


def main() -> int:
    ap = argparse.ArgumentParser(description="Build 9:16 Pro's Next Move 5-Choice Promo Reel (1080×1920, 30fps)")
    ap.add_argument("--data", required=True, help="Path to nextmove-*.json")
    ap.add_argument("--voice", required=True, help="Path to voiceover MP3/WAV")
    ap.add_argument("--out", required=True, help="Path to output MP4")
    ap.add_argument("--segments-json", required=False, help="Optional JSON mapping segment boundaries/captions/order")
    ap.add_argument("--ffmpeg", default="/usr/local/bin/ffmpeg", help="ffmpeg binary path")
    args = ap.parse_args()

    data_path = (ROOT / args.data).resolve() if not Path(args.data).is_absolute() else Path(args.data)
    voice_path = Path(args.voice).resolve()
    out_path = (ROOT / args.out).resolve() if not Path(args.out).is_absolute() else Path(args.out)

    data = json.loads(data_path.read_text(encoding="utf-8"))
    order = list(DEFAULT_ORDER)
    captions = dict(DEFAULT_CAPTIONS)
    voice_dur = probe_duration(args.ffmpeg, voice_path)

    if args.segments_json:
        sc = json.loads(Path(args.segments_json).read_text(encoding="utf-8"))
        order = sc.get("order", order)
        captions.update(sc.get("captions", {}))
        segs = {k: tuple(v) for k, v in sc["segments"].items()}
    else:
        segs = detect_segments(args.ffmpeg, voice_path, voice_dur, order)

    total_dur = segs["cta"][1]
    print(f"[build_nextmove_reel] Voice: {voice_dur:.2f}s | Total reel: {total_dur:.2f}s | Order: {order}")
    for k, (a, b) in segs.items():
        print(f"  - {k:4s}: {a:6.2f}s -> {b:6.2f}s ({b - a:.2f}s)")

    # Verify zero coordinate tokens in captions
    for k, txt in captions.items():
        if re.search(r"\b[A-HJ-T](?:1\d|[1-9])\b", txt):
            print(f"[ERROR] Forbidden coordinate found in caption '{k}': {txt}", file=sys.stderr)
            return 1

    masthead_b64 = base64.b64encode(MASTHEAD_PATH.read_bytes()).decode("ascii")
    sound_events, timeline = build_sound_events(data, segs, order)

    with tempfile.TemporaryDirectory(prefix="gf_nm_reel_") as tmp_s:
        tmp = Path(tmp_s)
        frame_files: List[Tuple[Path, float]] = []

        # Render unique PNG frames via headless Chrome
        for item in timeline:
            fid = item["id"]
            dur = max(0.034, item["end"] - item["start"])
            cap_key = "hook" if item["mode"] == "hook" else ("cta" if item["mode"] == "cta" else item["active_label"])
            state = dict(item)
            state["subtitle"] = captions.get(cap_key, "")
            h_path = tmp / f"{fid}.html"
            p_path = tmp / f"{fid}.png"
            h_path.write_text(build_frame_html(masthead_b64, data, order, state), encoding="utf-8")
            chrome_render_png(h_path, p_path)
            frame_files.append((p_path, dur))
        print(f"[build_nextmove_reel] Rendered {len(frame_files)} crisp 1080×1920 frames via Chrome")

        # Write concat demuxer script
        concat_path = tmp / "frames.txt"
        lines: List[str] = []
        for fp, dur in frame_files:
            lines.append(f"file '{fp}'")
            lines.append(f"duration {dur:.4f}")
        lines.append(f"file '{frame_files[-1][0]}'")
        lines.append("duration 5.0000")
        concat_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        # Build ffmpeg audio filter graph: voiceover (1.0) + KaTrain stone clacks (0.55)
        inputs = ["-f", "concat", "-safe", "0", "-i", str(concat_path), "-i", str(voice_path)]
        filter_parts = [f"[1:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur={total_dur:.3f},volume=1.0[vo]"]
        mix_labels = ["[vo]"]
        for i, (ts, vol, wav) in enumerate(sound_events):
            inputs.extend(["-i", str(wav)])
            delay_ms = int(round(ts * 1000))
            lbl = f"s{i}"
            filter_parts.append(f"[{i + 2}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol:.2f},adelay={delay_ms}|{delay_ms}[{lbl}]")
            mix_labels.append(f"[{lbl}]")

        n_mix = len(mix_labels)
        filter_parts.append(
            f"{''.join(mix_labels)}amix=inputs={n_mix}:duration=first:dropout_transition=0:normalize=0,"
            f"alimiter=limit=0.95[aout]"
        )

        out_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            args.ffmpeg, "-y",
            *inputs,
            "-filter_complex", ";".join(filter_parts),
            "-map", "0:v", "-map", "[aout]",
            "-vf", "fps=30,format=yuv420p",
            "-t", f"{total_dur:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart",
            str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            print(proc.stderr[-2500:], file=sys.stderr)
            raise RuntimeError("ffmpeg encode failed")

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"[build_nextmove_reel] SUCCESS -> {out_path} ({size_mb:.2f} MB, {len(sound_events)} KaTrain stone SFX mixed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
