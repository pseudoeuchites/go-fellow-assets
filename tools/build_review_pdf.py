#!/usr/bin/env python3
"""Go Fellow Custom AI Game Review PDF Generator (v3.1 Warm Hanji Sumi-e).

Python 3.8.2 compatible. Zero third-party pip dependencies (stdlib only).
Renders inline vector SVG Go boards, winrate/score charts, and editorial layouts
to a print-grade Letter (8.5in x 11in) PDF via headless Google Chrome.

Usage:
  python3 tools/build_review_pdf.py \
      --sgf path/to/game.sgf \
      --katago path/to/katago_analysis.json \
      --review path/to/review_content.json \
      --out path/to/output.pdf \
      [--html-out path/to/debug.html] \
      [--masthead path/to/masthead_banner_4x1.jpg]

  python3 tools/build_review_pdf.py --self-test
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlencode, urlparse, urlunparse, parse_qsl

# Ensure sibling imports work whether invoked from repo root or tools/
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from go_rules_facts import (  # noqa: E402
    GTP_COLS,
    GoBoard,
    IllegalMoveError,
    coord_to_gtp,
    gtp_to_coord,
    parse_sgf_main_branch,
    read_sgf_text,
)

Coord = Tuple[int, int]

DEFAULT_MASTHEAD = REPO_ROOT / "샘플" / "서브스택" / "데일리-제3호" / "masthead_banner_4x1.jpg"
DEFAULT_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# v3.1 Warm Hanji Sumi-e Design Tokens
BG_HANJI = "#F2ECE0"
CARD_BG = "#FBF8F1"
TINT_BG = "#EAE2D2"
INK = "#171614"
BODY_CHARCOAL = "#4A4945"
CAPTION_GRAY = "#76746E"
BORDER_WARM = "#D5CEBE"
BOARD_BORDER = "#3A3229"
SEAL_RED = "#A83226"
SEAL_TINT = "#F7EBE8"
SEAL_BORDER = "#DFB9B3"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ALERT_RE = re.compile(r"!!(.+?)!!")


def render_rich_text(val: Any) -> str:
    """Safely escape HTML first, then convert **bold** and !!vermilion!! markers."""
    s = esc(val)
    s = _ALERT_RE.sub(r'<strong class="kw-alert">\1</strong>', s)
    s = _BOLD_RE.sub(r'<strong class="kw">\1</strong>', s)
    # Preserve explicit double-newline paragraph breaks if provided
    return s.replace("\n\n", '<span class="p-break"></span>').replace("\n", "<br/>")


def format_rank_badge(raw_rank: Any, lang: str = "ko") -> str:
    """Format standard SGF ranks (2d, 5k, 9p) nicely; skip raw numeric Tygem codes unless text."""
    if raw_rank is None:
        return ""
    s = str(raw_rank).strip()
    if not s:
        return ""
    # Skip raw numeric Tygem codes like "19" when auto-read from SGF
    if re.fullmatch(r"\d+", s):
        return ""
    m = re.fullmatch(r"(\d+)\s*([dkpDKP])", s)
    if m:
        num = m.group(1)
        kind = m.group(2).lower()
        if lang == "en":
            return f"{num}{kind}"
        unit = "단" if kind in ("d", "p") else "급"
        return f"{num}{unit} ({num}{kind})"
    return s


def client_winrate(black_wr: float, client_color: str) -> float:
    return black_wr if client_color == "black" else (100.0 - black_wr)


def client_score(black_sc: float, client_color: str) -> float:
    return black_sc if client_color == "black" else -black_sc


def format_client_score(sc: float, client_color: str = "black", lang: str = "ko") -> str:
    if abs(sc) < 0.05:
        return "Even" if lang == "en" else "호가"
    if sc > 0:
        return f"+{sc:.1f}" if lang == "en" else f"+{sc:.1f}집"
    return f"{sc:.1f}" if lang == "en" else f"{sc:.1f}집"


# ---------------------------------------------------------------------------
# Pure-Python Stdlib ISO/IEC 18004 QR Code Generator (Byte mode, V1-V10, EC L/M)
# ---------------------------------------------------------------------------

# (total_data_codewords, ec_codewords_per_block, group1_blocks, group1_data, group2_blocks, group2_data)
_QR_VERSION_SPECS: Dict[Tuple[int, str], Tuple[int, int, int, int, int, int]] = {
    (1, "L"): (19, 7, 1, 19, 0, 0),
    (1, "M"): (16, 10, 1, 16, 0, 0),
    (2, "L"): (34, 10, 1, 34, 0, 0),
    (2, "M"): (28, 16, 1, 28, 0, 0),
    (3, "L"): (55, 15, 1, 55, 0, 0),
    (3, "M"): (44, 26, 1, 44, 0, 0),
    (4, "L"): (80, 20, 1, 80, 0, 0),
    (4, "M"): (64, 18, 2, 32, 0, 0),
    (5, "L"): (108, 26, 1, 108, 0, 0),
    (5, "M"): (86, 24, 2, 43, 0, 0),
    (6, "L"): (136, 18, 2, 68, 0, 0),
    (6, "M"): (108, 16, 4, 27, 0, 0),
    (7, "L"): (156, 20, 2, 78, 0, 0),
    (7, "M"): (124, 18, 4, 31, 0, 0),
    (8, "L"): (194, 24, 2, 97, 0, 0),
    (8, "M"): (154, 22, 2, 38, 2, 39),
    (9, "L"): (232, 30, 2, 116, 0, 0),
    (9, "M"): (182, 22, 3, 36, 2, 37),
    (10, "L"): (274, 18, 2, 68, 2, 69),
    (10, "M"): (216, 26, 4, 43, 1, 44),
}

_QR_ALIGN_POS: Dict[int, List[int]] = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
    7: [6, 22, 38],
    8: [6, 24, 42],
    9: [6, 26, 46],
    10: [6, 28, 50],
}

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x_val = 1
for _i in range(255):
    _GF_EXP[_i] = _x_val
    _GF_LOG[_x_val] = _i
    _x_val <<= 1
    if _x_val & 0x100:
        _x_val ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_gen_poly(degree: int) -> List[int]:
    g = [1]
    for i in range(degree):
        ng = [0] * (len(g) + 1)
        root = _GF_EXP[i]
        for j, coef in enumerate(g):
            ng[j] ^= coef
            ng[j + 1] ^= _gf_mul(coef, root)
        g = ng
    return g


def _rs_remainder(data: Sequence[int], degree: int) -> List[int]:
    gen = _rs_gen_poly(degree)
    res = list(data) + [0] * degree
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


def _bch_format_bits(ec_level: str, mask_id: int) -> int:
    # ISO EC indicator: L=01, M=00
    ec_bits = 1 if ec_level == "L" else 0
    data = (ec_bits << 3) | mask_id
    rem = data << 10
    for i in range(4, -1, -1):
        if rem & (1 << (i + 10)):
            rem ^= 0x537 << i
    return ((data << 10) | rem) ^ 0x5412


def _bch_version_bits(version: int) -> int:
    rem = version << 12
    for i in range(5, -1, -1):
        if rem & (1 << (i + 12)):
            rem ^= 0x1F25 << i
    return (version << 12) | rem


def _qr_mask_cond(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _qr_penalty(mat: List[List[int]]) -> int:
    n = len(mat)
    score = 0
    # Rule 1: runs of 5+
    for is_row in (True, False):
        for i in range(n):
            run_col = mat[i][0] if is_row else mat[0][i]
            run_len = 1
            for j in range(1, n):
                v = mat[i][j] if is_row else mat[j][i]
                if v == run_col:
                    run_len += 1
                else:
                    if run_len >= 5:
                        score += 3 + (run_len - 5)
                    run_col = v
                    run_len = 1
            if run_len >= 5:
                score += 3 + (run_len - 5)
    # Rule 2: 2x2 blocks
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if v == mat[r][c + 1] == mat[r + 1][c] == mat[r + 1][c + 1]:
                score += 3
    # Rule 3: finder-like patterns
    pat1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    pat2 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
    for is_row in (True, False):
        for i in range(n):
            line = mat[i] if is_row else [mat[r][i] for r in range(n)]
            for k in range(n - 10):
                seg = line[k:k + 11]
                if seg == pat1 or seg == pat2:
                    score += 40
    # Rule 4: dark ratio
    dark = sum(sum(row) for row in mat)
    pct = (dark * 100) / (n * n)
    score += int(abs(pct - 50) // 5) * 10
    return score


def encode_qr_matrix(text: str, ec_level: str = "L") -> List[List[int]]:
    """Encode UTF-8 text as a standard QR matrix (0=light, 1=dark), V1-V10."""
    payload = text.encode("utf-8")
    chosen_ver: Optional[int] = None
    chosen_ec = ec_level if ec_level in ("L", "M") else "L"
    for ec_try in ([chosen_ec] if chosen_ec == "L" else ["M", "L"]):
        for v in range(1, 11):
            total_data, _, _, _, _, _ = _QR_VERSION_SPECS[(v, ec_try)]
            cc_bits = 8 if v <= 9 else 16
            if 4 + cc_bits + len(payload) * 8 <= total_data * 8:
                chosen_ver = v
                chosen_ec = ec_try
                break
        if chosen_ver is not None:
            break
    if chosen_ver is None:
        raise ValueError(f"QR payload too long ({len(payload)} bytes) for V1-V10")

    ver = chosen_ver
    total_data, ec_per_blk, g1_blk, g1_len, g2_blk, g2_len = _QR_VERSION_SPECS[(ver, chosen_ec)]
    cc_bits = 8 if ver <= 9 else 16

    # Bit stream: byte mode (0100) + length + payload + terminator + padding
    bits: List[int] = []
    def push_bits(val: int, width: int) -> None:
        for sh in range(width - 1, -1, -1):
            bits.append((val >> sh) & 1)

    push_bits(0b0100, 4)
    push_bits(len(payload), cc_bits)
    for b in payload:
        push_bits(b, 8)
    max_bits = total_data * 8
    term_len = min(4, max_bits - len(bits))
    push_bits(0, term_len)
    while len(bits) % 8 != 0:
        bits.append(0)
    codewords: List[int] = []
    for i in range(0, len(bits), 8):
        cw = 0
        for j in range(8):
            cw = (cw << 1) | bits[i + j]
        codewords.append(cw)
    pad_bytes = (0xEC, 0x11)
    p_idx = 0
    while len(codewords) < total_data:
        codewords.append(pad_bytes[p_idx % 2])
        p_idx += 1

    # Split into RS blocks & interleave
    data_blocks: List[List[int]] = []
    ecc_blocks: List[List[int]] = []
    pos = 0
    for _ in range(g1_blk):
        blk = codewords[pos:pos + g1_len]
        pos += g1_len
        data_blocks.append(blk)
        ecc_blocks.append(_rs_remainder(blk, ec_per_blk))
    for _ in range(g2_blk):
        blk = codewords[pos:pos + g2_len]
        pos += g2_len
        data_blocks.append(blk)
        ecc_blocks.append(_rs_remainder(blk, ec_per_blk))

    interleaved: List[int] = []
    max_dlen = max(len(b) for b in data_blocks)
    for i in range(max_dlen):
        for blk in data_blocks:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ec_per_blk):
        for eblk in ecc_blocks:
            interleaved.append(eblk[i])

    # Build base module matrix
    size = 17 + 4 * ver
    modules: List[List[int]] = [[0] * size for _ in range(size)]
    reserved: List[List[bool]] = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: int) -> None:
        modules[r][c] = val
        reserved[r][c] = True

    def place_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r0 + dr, c0 + dc
                if 0 <= rr < size and 0 <= cc < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    if not in_outer:
                        set_func(rr, cc, 0)
                    elif dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                        set_func(rr, cc, 1)
                    else:
                        set_func(rr, cc, 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Alignment patterns
    align_pts = _QR_ALIGN_POS[ver]
    for ar in align_pts:
        for ac in align_pts:
            if reserved[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = 1 if (abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)) else 0
                    set_func(ar + dr, ac + dc, val)

    # Timing patterns
    for i in range(8, size - 8):
        val = 1 if i % 2 == 0 else 0
        if not reserved[6][i]:
            set_func(6, i, val)
        if not reserved[i][6]:
            set_func(i, 6, val)

    # Dark module
    set_func(4 * ver + 9, 8, 1)

    # Reserve format info areas
    for i in range(9):
        reserved[8][i] = True
        reserved[i][8] = True
    for i in range(size - 8, size):
        reserved[8][i] = True
        reserved[i][8] = True

    # Version info (V7+)
    if ver >= 7:
        vbits = _bch_version_bits(ver)
        for i in range(18):
            bit = (vbits >> i) & 1
            a = size - 11 + (i % 3)
            b = i // 3
            set_func(b, a, bit)
            set_func(a, b, bit)

    # Place data bits in zig-zag order
    stream_bits: List[int] = []
    for cw in interleaved:
        for sh in range(7, -1, -1):
            stream_bits.append((cw >> sh) & 1)
    bi = 0
    col = size - 1
    up = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for c in (col, col - 1):
                if not reserved[r][c]:
                    modules[r][c] = stream_bits[bi] if bi < len(stream_bits) else 0
                    bi += 1
        up = not up
        col -= 2

    def apply_format(mat: List[List[int]], fmt: int) -> None:
        # Around top-left
        for i in range(6):
            mat[8][i] = (fmt >> (14 - i)) & 1
        mat[8][7] = (fmt >> 8) & 1
        mat[8][8] = (fmt >> 7) & 1
        mat[7][8] = (fmt >> 6) & 1
        for i in range(6):
            mat[5 - i][8] = (fmt >> (5 - i)) & 1
        # Top-right & bottom-left
        for i in range(8):
            mat[8][size - 1 - i] = (fmt >> i) & 1
        for i in range(7):
            mat[size - 7 + i][8] = (fmt >> (14 - i)) & 1

    best_score = 10**9
    best_mat: List[List[int]] = modules
    for mask_id in range(8):
        cand = [row[:] for row in modules]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and _qr_mask_cond(mask_id, r, c):
                    cand[r][c] ^= 1
        apply_format(cand, _bch_format_bits(chosen_ec, mask_id))
        sc = _qr_penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand
    return best_mat


def render_qr_svg(text: str, size_px: int = 54, ec_level: str = "L", quiet: int = 2) -> str:
    """Render a crisp pure-vector SVG QR code."""
    mat = encode_qr_matrix(text, ec_level=ec_level)
    n = len(mat)
    vb = n + quiet * 2
    rects: List[str] = [f'<rect width="{vb}" height="{vb}" fill="#FFFFFF"/>']
    for r in range(n):
        c = 0
        while c < n:
            if mat[r][c]:
                start = c
                while c < n and mat[r][c]:
                    c += 1
                rects.append(f'<rect x="{start + quiet}" y="{r + quiet}" width="{c - start}" height="1" fill="{INK}"/>')
            else:
                c += 1
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" '
        f'width="{size_px}" height="{size_px}" shape-rendering="crispEdges" '
        f'style="display:block;width:{size_px}px;height:{size_px}px;">'
        + "".join(rects)
        + "</svg>"
    )


def render_mini_goban_svg(prefix: str) -> str:
    """Render a tactile 3D-styled mini Kaya goban (5x5 grid) for chapter portal cards."""
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 68 68" style="width:48px;height:48px;display:block;" shape-rendering="geometricPrecision">
  <defs>
    <linearGradient id="{prefix}-wood" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#E9C88E"/>
      <stop offset="55%" stop-color="#DCB370"/>
      <stop offset="100%" stop-color="#C89B54"/>
    </linearGradient>
    <radialGradient id="{prefix}-bk" cx="34%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#585650"/>
      <stop offset="35%" stop-color="#22211E"/>
      <stop offset="100%" stop-color="#0B0A09"/>
    </radialGradient>
    <radialGradient id="{prefix}-wh" cx="32%" cy="28%" r="72%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="60%" stop-color="#F5F0E6"/>
      <stop offset="100%" stop-color="#C8BFAF"/>
    </radialGradient>
  </defs>
  <rect x="4" y="9" width="60" height="55" rx="5" fill="#7D5926"/>
  <rect x="4" y="4" width="60" height="55" rx="5" fill="url(#{prefix}-wood)" stroke="#684A1E" stroke-width="1"/>
  <line x1="12" y1="12" x2="56" y2="12" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="12" y1="23" x2="56" y2="23" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="12" y1="34" x2="56" y2="34" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="12" y1="45" x2="56" y2="45" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="12" y1="12" x2="12" y2="51" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="23" y1="12" x2="23" y2="51" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="34" y1="12" x2="34" y2="51" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="45" y1="12" x2="45" y2="51" stroke="#4A3619" stroke-width="0.9"/>
  <line x1="56" y1="12" x2="56" y2="51" stroke="#4A3619" stroke-width="0.9"/>
  <circle cx="24" cy="24.5" r="5.1" fill="#171614" fill-opacity="0.22"/>
  <circle cx="23" cy="23" r="5.1" fill="url(#{prefix}-bk)"/>
  <circle cx="46" cy="24.5" r="5.1" fill="#171614" fill-opacity="0.22"/>
  <circle cx="45" cy="23" r="5.1" fill="url(#{prefix}-wh)" stroke="#8F8778" stroke-width="0.6"/>
  <circle cx="35" cy="35.5" r="5.1" fill="#171614" fill-opacity="0.22"/>
  <circle cx="34" cy="34" r="5.1" fill="url(#{prefix}-bk)"/>
  <circle cx="34" cy="34" r="6.4" fill="none" stroke="{SEAL_RED}" stroke-width="1.8"/>
  <circle cx="45" cy="45" r="5.0" fill="url(#{prefix}-bk)" fill-opacity="0.45" stroke="#171614" stroke-width="0.8"/>
  <circle cx="54" cy="14" r="8.2" fill="{INK}" fill-opacity="0.86" stroke="#FBF8F1" stroke-width="1.1"/>
  <polygon points="52,10.2 52,17.8 58.2,14" fill="#FBF8F1"/>
</svg>
"""


def build_portal_url(base_url: str, start_move: int, end_move: int, key_move: int) -> str:
    parsed = urlparse(base_url)
    q = dict(parse_qsl(parsed.query, keep_blank_values=True))
    q["from"] = str(start_move)
    q["to"] = str(end_move)
    q["move"] = str(key_move)
    q["mode"] = "compact"
    return urlunparse(parsed._replace(query=urlencode(q)))


def encode_image_data_uri(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    raw = path.read_bytes()
    ext = path.suffix.lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png" if ext == ".png" else "image/webp"
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def star_points_for_size(size: int) -> List[Coord]:
    if size == 19:
        pts = (3, 9, 15)
        return [(r, c) for r in pts for c in pts]
    if size == 13:
        pts = (3, 9)
        out = [(r, c) for r in pts for c in pts]
        out.append((6, 6))
        return out
    if size == 9:
        return [(2, 2), (2, 6), (6, 2), (6, 6), (4, 4)]
    return []


def format_ko_move_color(color: str, lang: str = "ko") -> str:
    if lang == "en":
        return "Black" if color == "B" else "White"
    return "흑" if color == "B" else "백"


def format_winrate_delta(delta: float) -> str:
    sign = "+" if delta > 0 else ""
    return f"{sign}{delta:.1f}%p"


def format_score(score: float, lang: str = "ko") -> str:
    if abs(score) < 0.05:
        return "Even" if lang == "en" else "호가"
    if lang == "en":
        return f"B+{score:.1f}" if score > 0 else f"W+{abs(score):.1f}"
    return f"흑+{score:.1f}집" if score > 0 else f"백+{abs(score):.1f}집"


# ---------------------------------------------------------------------------
# Replay Engine (tracks surviving move numbers & recaptures accurately)
# ---------------------------------------------------------------------------

def replay_game_to(
    size: int,
    setup_b: Sequence[Coord],
    setup_w: Sequence[Coord],
    moves: Sequence[Tuple[str, Optional[Coord], str]],
    end_move: int,
) -> Dict[str, Any]:
    """Replay main branch up to end_move (inclusive, 1-indexed) and record state."""
    board = GoBoard(size)
    for pt in setup_b:
        board.set_setup_stone("B", pt)
    for pt in setup_w:
        board.set_setup_stone("W", pt)

    move_num_grid: List[List[int]] = [[0] * size for _ in range(size)]
    captured_by_later: List[Dict[str, Any]] = []  # {"move": m, "gtp": gtp, "color": col, "reason": "captured"|"overwritten", "by": by_m}
    move_events: List[Dict[str, Any]] = []

    limit = max(0, min(end_move, len(moves)))
    for idx in range(limit):
        move_no = idx + 1
        color, coord, gtp = moves[idx]
        if coord is None:
            board.play(color, None, check_tags=False)
            move_events.append({"move": move_no, "color": color, "coord": None, "gtp": "PASS", "captured": []})
            continue
        r, c = coord
        # Track previous occupant if somehow present (should be empty after captures)
        try:
            res = board.play(color, coord, check_tags=False)
        except IllegalMoveError:
            # Skip any corrupt/illegal move in third-party SGFs without crashing the whole PDF
            move_events.append({"move": move_no, "color": color, "coord": None, "gtp": "PASS", "captured": []})
            continue

        cap_gtps: List[str] = res.get("captures", [])
        cap_coords: List[Coord] = []
        for cap_gtp in cap_gtps:
            c_pt = gtp_to_coord(cap_gtp, size)
            if c_pt is None:
                continue
            cr, cc = c_pt
            cap_coords.append(c_pt)
            prev_m = move_num_grid[cr][cc]
            if prev_m > 0:
                captured_by_later.append({
                    "move": prev_m,
                    "gtp": cap_gtp,
                    "captured_at": move_no,
                })
            move_num_grid[cr][cc] = 0

        move_num_grid[r][c] = move_no
        move_events.append({
            "move": move_no,
            "color": color,
            "coord": coord,
            "gtp": gtp,
            "captured": cap_coords,
        })

    # Also detect moves played inside [1..limit] whose stone is no longer at its original coord
    # (already recorded in captured_by_later; map for easy lookup)
    cap_map: Dict[int, List[int]] = {}
    for ev in captured_by_later:
        cap_map.setdefault(ev["move"], []).append(ev["captured_at"])

    return {
        "board": board,
        "move_num_grid": move_num_grid,
        "captured_events": captured_by_later,
        "captured_map": cap_map,
        "move_events": move_events,
    }


def build_recapture_legend(
    size: int,
    moves: Sequence[Tuple[str, Optional[Coord], str]],
    replay_state: Dict[str, Any],
    start_move: int,
    end_move: int,
    lang: str = "ko",
) -> str:
    """Build compact legend for stones in [start_move, end_move] that were captured or share coords."""
    grid_num: List[List[int]] = replay_state["move_num_grid"]
    coord_to_moves: Dict[Coord, List[int]] = {}
    for m in range(max(1, start_move), min(end_move, len(moves)) + 1):
        _, coord, _ = moves[m - 1]
        if coord is not None:
            coord_to_moves.setdefault(coord, []).append(m)

    items: List[str] = []
    # Stones placed inside chapter that are no longer on the board at end_move
    for m in range(max(1, start_move), min(end_move, len(moves)) + 1):
        _, coord, gtp = moves[m - 1]
        if coord is None:
            continue
        r, c = coord
        cur_num = grid_num[r][c]
        if cur_num == m:
            continue
        # Find next move played at same coordinate within chapter (if any)
        same_after = [x for x in coord_to_moves.get(coord, []) if x > m]
        if same_after:
            nxt = same_after[0]
            if lang == "en":
                items.append(f"{nxt} at {m}")
            else:
                items.append(f"{nxt}({m})")
        else:
            cap_at = replay_state["captured_map"].get(m, [])
            if cap_at:
                if lang == "en":
                    items.append(f"{m} captured at {cap_at[0]}")
                else:
                    items.append(f"{m} 따냄({cap_at[0]})")

    if not items:
        return ""
    if lang == "en":
        return "※ Overlap/Capture: " + ", ".join(items[:10]) + ("…" if len(items) > 10 else "")
    return "※ 중복·따냄: " + ", ".join(items[:10]) + ("…" if len(items) > 10 else "")


# ---------------------------------------------------------------------------
# Vector SVG Go Board Renderer (Kaya wood + 3D shaded stones)
# ---------------------------------------------------------------------------

def _svg_stone_defs(prefix: str) -> str:
    return f"""
    <linearGradient id="{prefix}-kaya" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#E6C38A"/>
      <stop offset="50%" stop-color="#DCB370"/>
      <stop offset="100%" stop-color="#CFA25D"/>
    </linearGradient>
    <radialGradient id="{prefix}-black" cx="34%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#585650"/>
      <stop offset="32%" stop-color="#272623"/>
      <stop offset="100%" stop-color="#0D0C0B"/>
    </radialGradient>
    <radialGradient id="{prefix}-white" cx="33%" cy="28%" r="72%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="58%" stop-color="#F6F1E7"/>
      <stop offset="100%" stop-color="#CFC7B8"/>
    </radialGradient>
    """


def _kaya_grain_lines(x: float, y: float, w: float, h: float) -> str:
    lines: List[str] = []
    # Subtle vertical kaya wood grain lines
    steps = 16
    for i in range(1, steps):
        gx = x + (w * i) / steps
        op = 0.055 if i % 3 == 0 else 0.032
        sw = 1.1 if i % 4 == 0 else 0.65
        lines.append(
            f'<line x1="{gx:.2f}" y1="{y:.2f}" x2="{gx:.2f}" y2="{y + h:.2f}" '
            f'stroke="#8B6328" stroke-opacity="{op:.3f}" stroke-width="{sw:.2f}"/>'
        )
    return "\n".join(lines)


def render_board_svg(
    *,
    id_prefix: str,
    size: int,
    grid: List[List[Optional[str]]],
    number_grid: Optional[List[List[int]]] = None,
    number_min: int = 1,
    number_max: int = 9999,
    last_move_coord: Optional[Coord] = None,
    ring_coords: Optional[Dict[Coord, str]] = None,
    markers: Optional[Dict[Coord, str]] = None,
    dashed_actual_coord: Optional[Coord] = None,
    dashed_label: Optional[str] = None,
    row_range: Optional[Tuple[int, int]] = None,
    col_range: Optional[Tuple[int, int]] = None,
    show_coords: bool = True,
    width_css: str = "100%",
    highlight_number_from: Optional[int] = None,
    board_only_border: bool = False,
) -> str:
    """Render a crisp inline vector SVG Go board (full or cropped)."""
    r0, r1 = row_range if row_range else (0, size - 1)
    c0, c1 = col_range if col_range else (0, size - 1)
    n_rows = r1 - r0 + 1
    n_cols = c1 - c0 + 1

    cell = 24.0
    coord_pad_top = 18.0 if show_coords else 0.0
    coord_pad_side = 19.0 if show_coords else 0.0
    coord_pad_bot = 17.0 if show_coords else 0.0
    board_pad = 13.0

    # Extra room on non-edge cropped sides
    pad_l = board_pad if c0 == 0 else cell * 0.62
    pad_r = board_pad if c1 == size - 1 else cell * 0.62
    pad_t = board_pad if r0 == 0 else cell * 0.62
    pad_b = board_pad if r1 == size - 1 else cell * 0.62

    board_x = coord_pad_side
    board_y = coord_pad_top
    board_w = pad_l + (n_cols - 1) * cell + pad_r
    board_h = pad_t + (n_rows - 1) * cell + pad_b

    total_w = board_x + board_w + (coord_pad_side if show_coords else 0.0)
    total_h = board_y + board_h + coord_pad_bot

    def pt_xy(r: int, c: int) -> Tuple[float, float]:
        return (board_x + pad_l + (c - c0) * cell, board_y + pad_t + (r - r0) * cell)

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w:.1f} {total_h:.1f}" '
        f'style="width:{width_css};height:auto;display:block;" shape-rendering="geometricPrecision">',
        f'<defs>{_svg_stone_defs(id_prefix)}</defs>',
    ]

    # Wood background
    parts.append(
        f'<rect x="{board_x:.2f}" y="{board_y:.2f}" width="{board_w:.2f}" height="{board_h:.2f}" '
        f'rx="2" fill="url(#{id_prefix}-kaya)" stroke="{BOARD_BORDER}" stroke-width="1.35"/>'
    )
    parts.append(_kaya_grain_lines(board_x + 1, board_y + 1, board_w - 2, board_h - 2))

    # Grid lines
    gx_start = board_x + pad_l - (0.0 if c0 == 0 else cell * 0.44)
    gx_end = board_x + pad_l + (n_cols - 1) * cell + (0.0 if c1 == size - 1 else cell * 0.44)
    gy_start = board_y + pad_t - (0.0 if r0 == 0 else cell * 0.44)
    gy_end = board_y + pad_t + (n_rows - 1) * cell + (0.0 if r1 == size - 1 else cell * 0.44)

    for r in range(r0, r1 + 1):
        _, py = pt_xy(r, c0)
        is_edge = r == 0 or r == size - 1
        sw = 1.25 if is_edge else 0.72
        parts.append(
            f'<line x1="{gx_start:.2f}" y1="{py:.2f}" x2="{gx_end:.2f}" y2="{py:.2f}" '
            f'stroke="#3A3229" stroke-width="{sw:.2f}" stroke-opacity="0.88"/>'
        )
    for c in range(c0, c1 + 1):
        px, _ = pt_xy(r0, c)
        is_edge = c == 0 or c == size - 1
        sw = 1.25 if is_edge else 0.72
        parts.append(
            f'<line x1="{px:.2f}" y1="{gy_start:.2f}" x2="{px:.2f}" y2="{gy_end:.2f}" '
            f'stroke="#3A3229" stroke-width="{sw:.2f}" stroke-opacity="0.88"/>'
        )

    # Star points
    for sr, sc in star_points_for_size(size):
        if r0 <= sr <= r1 and c0 <= sc <= c1:
            px, py = pt_xy(sr, sc)
            parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.3" fill="#2B241C"/>')

    # Coordinates
    if show_coords:
        coord_font = 8.4 if max(n_rows, n_cols) >= 15 else 9.0
        for c in range(c0, c1 + 1):
            px, _ = pt_xy(r0, c)
            lbl = GTP_COLS[c]
            parts.append(
                f'<text x="{px:.2f}" y="{board_y - 6.0:.2f}" text-anchor="middle" '
                f'font-size="{coord_font}" font-weight="600" fill="{CAPTION_GRAY}" '
                f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl}</text>'
            )
            parts.append(
                f'<text x="{px:.2f}" y="{board_y + board_h + 11.8:.2f}" text-anchor="middle" '
                f'font-size="{coord_font}" font-weight="600" fill="{CAPTION_GRAY}" '
                f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl}</text>'
            )
        for r in range(r0, r1 + 1):
            _, py = pt_xy(r, c0)
            lbl = str(size - r)
            parts.append(
                f'<text x="{board_x - 6.5:.2f}" y="{py + 3.1:.2f}" text-anchor="end" '
                f'font-size="{coord_font}" font-weight="600" fill="{CAPTION_GRAY}" '
                f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl}</text>'
            )
            parts.append(
                f'<text x="{board_x + board_w + 6.5:.2f}" y="{py + 3.1:.2f}" text-anchor="start" '
                f'font-size="{coord_font}" font-weight="600" fill="{CAPTION_GRAY}" '
                f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl}</text>'
            )

    stone_r = cell * 0.455
    ring_coords = ring_coords or {}
    markers = markers or {}

    # Dashed actual move indicator (drawn underneath stone if stone placed on top)
    if dashed_actual_coord is not None:
        ar, ac = dashed_actual_coord
        if r0 <= ar <= r1 and c0 <= ac <= c1:
            ax, ay = pt_xy(ar, ac)
            if grid[ar][ac] is None:
                parts.append(
                    f'<circle cx="{ax:.2f}" cy="{ay:.2f}" r="{stone_r * 0.90:.2f}" '
                    f'fill="{SEAL_RED}" fill-opacity="0.10" stroke="{SEAL_RED}" '
                    f'stroke-width="1.55" stroke-dasharray="3,2.2"/>'
                )
                if dashed_label:
                    parts.append(
                        f'<text x="{ax:.2f}" y="{ay + 3.2:.2f}" text-anchor="middle" '
                        f'font-size="7.2" font-weight="700" fill="{SEAL_RED}" '
                        f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{esc(dashed_label)}</text>'
                    )

    # Stones
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            col = grid[r][c]
            if col is None:
                continue
            px, py = pt_xy(r, c)
            # Soft contact shadow
            parts.append(
                f'<circle cx="{px + 1.0:.2f}" cy="{py + 1.35:.2f}" r="{stone_r:.2f}" '
                f'fill="#171614" fill-opacity="0.24"/>'
            )
            if col == "B":
                parts.append(
                    f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{stone_r:.2f}" '
                    f'fill="url(#{id_prefix}-black)" stroke="#0B0A09" stroke-width="0.45"/>'
                )
            else:
                parts.append(
                    f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{stone_r:.2f}" '
                    f'fill="url(#{id_prefix}-white)" stroke="#8F8778" stroke-width="0.65"/>'
                )

            # Optional move number
            m_num = 0
            if number_grid is not None:
                m_num = number_grid[r][c]
            if m_num > 0 and number_min <= m_num <= number_max:
                txt_fill = "#F8F4EC" if col == "B" else "#171614"
                is_red_ring = (r, c) in ring_coords and ring_coords[(r, c)] == "blunder"
                if is_red_ring and col == "W":
                    txt_fill = SEAL_RED
                fs = 9.0 if m_num < 10 else 8.1 if m_num < 100 else 6.75
                if highlight_number_from is not None and m_num < highlight_number_from:
                    fs *= 0.92
                parts.append(
                    f'<text x="{px:.2f}" y="{py + fs * 0.34:.2f}" text-anchor="middle" '
                    f'font-size="{fs:.2f}" font-weight="700" fill="{txt_fill}" '
                    f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{m_num}</text>'
                )

            # Outer ring: bold single vermilion ring for ALL reviewed key moves
            ring_type = ring_coords.get((r, c))
            if ring_type in ("blunder", "key", "reviewed"):
                if col == "B":
                    parts.append(
                        f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{stone_r * 0.99:.2f}" '
                        f'fill="none" stroke="#FFFFFF" stroke-width="1.35" stroke-opacity="0.95"/>'
                    )
                parts.append(
                    f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{stone_r * 1.13:.2f}" '
                    f'fill="none" stroke="{SEAL_RED}" stroke-width="3.3"/>'
                )
            elif last_move_coord == (r, c) and m_num == 0:
                parts.append(
                    f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{stone_r * 0.42:.2f}" '
                    f'fill="none" stroke="{SEAL_RED}" stroke-width="1.6"/>'
                )
            elif last_move_coord == (r, c):
                ring_col = "#FBF8F1" if col == "B" else INK
                parts.append(
                    f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{stone_r * 0.88:.2f}" '
                    f'fill="none" stroke="{ring_col}" stroke-width="1.05" stroke-opacity="0.86"/>'
                )

    # Dashed ring over stone if actual move ended up occupied by PV
    if dashed_actual_coord is not None:
        ar, ac = dashed_actual_coord
        if r0 <= ar <= r1 and c0 <= ac <= c1 and grid[ar][ac] is not None:
            ax, ay = pt_xy(ar, ac)
            parts.append(
                f'<circle cx="{ax:.2f}" cy="{ay:.2f}" r="{stone_r * 1.11:.2f}" '
                f'fill="none" stroke="{SEAL_RED}" stroke-width="1.55" stroke-dasharray="3,2"/>'
            )

    # Board markers (▲, A, B, ...) — ~20% larger & crisper; skip if numbered stone present
    for (mr, mc), sym in markers.items():
        if not (r0 <= mr <= r1 and c0 <= mc <= c1):
            continue
        if number_grid is not None:
            existing_num = number_grid[mr][mc]
            if existing_num > 0 and number_min <= existing_num <= number_max:
                continue
        mx, my = pt_xy(mr, mc)
        occ = grid[mr][mc]
        sym_s = str(sym).strip()
        if occ is None:
            if sym_s == "▲":
                parts.append(
                    f'<rect x="{mx - 6.6:.2f}" y="{my - 5.2:.2f}" width="13.2" height="10.4" rx="2" '
                    f'fill="#D5AF70"/>'
                )
                parts.append(
                    f'<polygon points="{mx:.2f},{my - 8.2:.2f} {mx - 7.5:.2f},{my + 5.8:.2f} '
                    f'{mx + 7.5:.2f},{my + 5.8:.2f}" fill="{SEAL_RED}"/>'
                )
            else:
                parts.append(
                    f'<rect x="{mx - 6.6:.2f}" y="{my - 6.6:.2f}" width="13.2" height="13.2" rx="2.2" '
                    f'fill="#D5AF70"/>'
                )
                parts.append(
                    f'<text x="{mx:.2f}" y="{my + 4.6:.2f}" text-anchor="middle" '
                    f'font-size="13.0" font-weight="800" fill="{SEAL_RED}" '
                    f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{esc(sym_s[:2])}</text>'
                )
        else:
            fg = "#FAF7F0" if occ == "B" else SEAL_RED
            if sym_s == "▲":
                parts.append(
                    f'<polygon points="{mx:.2f},{my - 6.9:.2f} {mx - 6.4:.2f},{my + 5.0:.2f} '
                    f'{mx + 6.4:.2f},{my + 5.0:.2f}" fill="{fg}"/>'
                )
            else:
                parts.append(
                    f'<text x="{mx:.2f}" y="{my + 4.0:.2f}" text-anchor="middle" '
                    f'font-size="11.2" font-weight="800" fill="{fg}" '
                    f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{esc(sym_s[:2])}</text>'
                )

    parts.append("</svg>")
    return "\n".join(parts)


def compute_auto_crop(
    size: int,
    coords: Sequence[Coord],
    min_span: int = 9,
    margin: int = 2,
) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    if not coords:
        return (0, min(size - 1, 10)), (0, min(size - 1, 10))
    rs = [p[0] for p in coords]
    cs = [p[1] for p in coords]
    r0 = max(0, min(rs) - margin)
    r1 = min(size - 1, max(rs) + margin)
    c0 = max(0, min(cs) - margin)
    c1 = min(size - 1, max(cs) + margin)

    # Snap cleanly to board edges when very close
    if r0 <= 2:
        r0 = 0
    if size - 1 - r1 <= 2:
        r1 = size - 1
    if c0 <= 2:
        c0 = 0
    if size - 1 - c1 <= 2:
        c1 = size - 1

    # Enforce minimum window size
    while r1 - r0 + 1 < min_span and (r0 > 0 or r1 < size - 1):
        if r0 == 0:
            r1 = min(size - 1, r1 + 1)
        elif r1 == size - 1:
            r0 = max(0, r0 - 1)
        else:
            r0 -= 1
            if r1 - r0 + 1 < min_span:
                r1 = min(size - 1, r1 + 1)

    while c1 - c0 + 1 < min_span and (c0 > 0 or c1 < size - 1):
        if c0 == 0:
            c1 = min(size - 1, c1 + 1)
        elif c1 == size - 1:
            c0 = max(0, c0 - 1)
        else:
            c0 -= 1
            if c1 - c0 + 1 < min_span:
                c1 = min(size - 1, c1 + 1)

    return (r0, r1), (c0, c1)


def render_ref_diagram_svg(
    *,
    id_prefix: str,
    size: int,
    setup_b: Sequence[Coord],
    setup_w: Sequence[Coord],
    moves: Sequence[Tuple[str, Optional[Coord], str]],
    ref: Dict[str, Any],
    lang: str = "ko",
) -> str:
    base_move = int(ref.get("base_move", 0))
    state = replay_game_to(size, setup_b, setup_w, moves, base_move)
    board: GoBoard = state["board"]

    pv_num_grid: List[List[int]] = [[0] * size for _ in range(size)]
    pv_coords: List[Coord] = []
    pv_list = ref.get("pv", [])
    for idx, step in enumerate(pv_list):
        if not isinstance(step, (list, tuple)) or len(step) < 2:
            continue
        col = str(step[0]).upper()
        if col not in ("B", "W"):
            continue
        try:
            pt = gtp_to_coord(str(step[1]), size)
        except ValueError:
            continue
        if pt is None:
            continue
        try:
            board.play(col, pt, check_tags=False)
        except IllegalMoveError:
            continue
        pv_num_grid[pt[0]][pt[1]] = idx + 1
        pv_coords.append(pt)

    actual_coord: Optional[Coord] = None
    actual_gtp = ref.get("actual_gtp")
    if actual_gtp:
        try:
            actual_coord = gtp_to_coord(str(actual_gtp), size)
        except ValueError:
            actual_coord = None

    crop_coords = list(pv_coords)
    if actual_coord is not None:
        crop_coords.append(actual_coord)

    crop_spec = ref.get("crop", "auto")
    if crop_spec == "full":
        row_range, col_range = (0, size - 1), (0, size - 1)
    elif isinstance(crop_spec, (list, tuple)) and len(crop_spec) == 4:
        row_range = (max(0, int(crop_spec[0])), min(size - 1, int(crop_spec[2])))
        col_range = (max(0, int(crop_spec[1])), min(size - 1, int(crop_spec[3])))
    else:
        row_range, col_range = compute_auto_crop(size, crop_coords, min_span=9, margin=2)

    dashed_label = "ACT" if lang == "en" else "실전"
    return render_board_svg(
        id_prefix=id_prefix,
        size=size,
        grid=board.grid,
        number_grid=pv_num_grid,
        number_min=1,
        number_max=999,
        dashed_actual_coord=actual_coord,
        dashed_label=dashed_label,
        row_range=row_range,
        col_range=col_range,
        show_coords=True,
        width_css="100%",
    )


# ---------------------------------------------------------------------------
# Dual-Tone Winrate + Score Lead Vector SVG Chart
# ---------------------------------------------------------------------------

def render_winrate_chart_svg(
    winrates: Sequence[Dict[str, Any]],
    turning_moves: Sequence[Dict[str, Any]],
    total_moves: int,
    lang: str = "ko",
    client_color: str = "black",
) -> str:
    w = 710.0
    h = 186.0
    ml = 42.0
    mr = 44.0
    mt = 18.0
    mb = 24.0
    pw = w - ml - mr
    ph = h - mt - mb

    max_m = max(total_moves, max((int(p.get("move", 0)) for p in winrates), default=1), 1)

    pts: List[Tuple[int, float, float]] = []
    for item in winrates:
        m = int(item.get("move", 0))
        wr = client_winrate(float(item.get("blackWinrate", 50.0)), client_color)
        wr = max(0.0, min(100.0, wr))
        sc = client_score(float(item.get("blackScoreLead", 0.0)), client_color)
        pts.append((m, wr, sc))
    pts.sort(key=lambda t: t[0])

    if not pts:
        pts = [(0, 50.0, 0.0), (max_m, 50.0, 0.0)]

    max_abs_sc = max((abs(t[2]) for t in pts), default=10.0)
    sc_bound = max(10.0, min(40.0, math.ceil(max_abs_sc / 10.0) * 10.0))

    def x_of(m: float) -> float:
        return ml + (m / max_m) * pw

    def y_wr(wr: float) -> float:
        return mt + ((100.0 - wr) / 100.0) * ph

    def y_sc(sc: float) -> float:
        clamped = max(-sc_bound, min(sc_bound, sc))
        return mt + ((sc_bound - clamped) / (2.0 * sc_bound)) * ph

    mid_y = y_wr(50.0)
    wr_line_pts = " ".join(f"{x_of(m):.2f},{y_wr(wr):.2f}" for m, wr, _ in pts)
    sc_line_pts = " ".join(f"{x_of(m):.2f},{y_sc(sc):.2f}" for m, _, sc in pts)
    area_pts = (
        f"{x_of(pts[0][0]):.2f},{mid_y:.2f} "
        + wr_line_pts
        + f" {x_of(pts[-1][0]):.2f},{mid_y:.2f}"
    )

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" '
        f'style="width:100%;height:auto;display:block;">',
        '<defs>',
        f'<clipPath id="clip-black-above"><rect x="{ml:.2f}" y="{mt:.2f}" width="{pw:.2f}" height="{mid_y - mt:.2f}"/></clipPath>',
        f'<clipPath id="clip-white-below"><rect x="{ml:.2f}" y="{mid_y:.2f}" width="{pw:.2f}" height="{mt + ph - mid_y:.2f}"/></clipPath>',
        '</defs>',
        # Chart background
        f'<rect x="{ml:.2f}" y="{mt:.2f}" width="{pw:.2f}" height="{ph:.2f}" fill="{CARD_BG}" stroke="{BORDER_WARM}" stroke-width="0.9"/>',
    ]

    # Horizontal grid lines (25%, 50%, 75%)
    for pct, lbl in ((100, "100%"), (75, "75%"), (50, "50%"), (25, "25%"), (0, "0%")):
        yy = y_wr(pct)
        dash = ' stroke-dasharray="3,2.5"' if pct == 50 else ""
        stroke_c = INK if pct == 50 else BORDER_WARM
        stroke_op = "0.52" if pct == 50 else "0.7"
        sw = "1.0" if pct == 50 else "0.6"
        parts.append(
            f'<line x1="{ml:.2f}" y1="{yy:.2f}" x2="{ml + pw:.2f}" y2="{yy:.2f}" '
            f'stroke="{stroke_c}" stroke-opacity="{stroke_op}" stroke-width="{sw}"{dash}/>'
        )
        parts.append(
            f'<text x="{ml - 5.5:.2f}" y="{yy + 3.0:.2f}" text-anchor="end" font-size="7.8" '
            f'fill="{CAPTION_GRAY}" font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl}</text>'
        )

    # Right axis labels (Score lead)
    for frac, lbl in (
        (sc_bound, f"+{int(sc_bound)}"),
        (sc_bound / 2, f"+{int(sc_bound / 2)}"),
        (0, "0"),
        (-sc_bound / 2, f"-{int(sc_bound / 2)}"),
        (-sc_bound, f"-{int(sc_bound)}"),
    ):
        yy = y_sc(frac)
        parts.append(
            f'<text x="{ml + pw + 5.5:.2f}" y="{yy + 3.0:.2f}" text-anchor="start" font-size="7.4" '
            f'fill="{CAPTION_GRAY}" font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl}</text>'
        )

    # Vertical lines every 30 moves
    step = 30
    m_tick = 0
    while m_tick <= max_m:
        xx = x_of(m_tick)
        if m_tick > 0 and m_tick < max_m:
            parts.append(
                f'<line x1="{xx:.2f}" y1="{mt:.2f}" x2="{xx:.2f}" y2="{mt + ph:.2f}" '
                f'stroke="{BORDER_WARM}" stroke-width="0.6" stroke-opacity="0.72"/>'
            )
        parts.append(
            f'<text x="{xx:.2f}" y="{mt + ph + 13.5:.2f}" text-anchor="middle" font-size="7.8" '
            f'fill="{CAPTION_GRAY}" font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{m_tick}</text>'
        )
        m_tick += step

    # Dual-tone winrate areas
    parts.append(
        f'<polygon points="{area_pts}" fill="{INK}" fill-opacity="0.17" clip-path="url(#clip-black-above)"/>'
    )
    parts.append(
        f'<polygon points="{area_pts}" fill="#C7BDA8" fill-opacity="0.34" clip-path="url(#clip-white-below)"/>'
    )

    # Score lead secondary dashed line
    parts.append(
        f'<polyline points="{sc_line_pts}" fill="none" stroke="#8C8375" stroke-width="1.0" '
        f'stroke-dasharray="3.2,2.4" stroke-opacity="0.82"/>'
    )

    # Main winrate line
    parts.append(
        f'<polyline points="{wr_line_pts}" fill="none" stroke="{INK}" stroke-width="1.65" stroke-linejoin="round"/>'
    )

    # Top turning points marked in restrained vermilion seal red (de-clustered: >=14 moves apart, max 6)
    wr_by_move = {m: wr for m, wr, _ in pts}
    placed_labels: List[Tuple[float, float]] = []
    kept_dot_moves: List[int] = []
    for tp in turning_moves:
        tm = int(tp.get("move", 0))
        if tm <= 0 or tm > max_m:
            continue
        if any(abs(tm - km) < 14 for km in kept_dot_moves):
            continue
        wr_val = wr_by_move.get(tm)
        if wr_val is None:
            continue
        kept_dot_moves.append(tm)
        tx, ty = x_of(tm), y_wr(wr_val)
        parts.append(
            f'<circle cx="{tx:.2f}" cy="{ty:.2f}" r="3.4" fill="{SEAL_RED}" stroke="{CARD_BG}" stroke-width="1.1"/>'
        )
        # Avoid overlapping move-number labels
        ly = ty - 7.5 if ty > mt + 18 else ty + 13.5
        for px, py in placed_labels:
            if abs(px - tx) < 20 and abs(py - ly) < 10:
                ly = py - 10 if ly <= py else py + 11
        ly = max(mt + 9, min(mt + ph - 4, ly))
        placed_labels.append((tx, ly))
        parts.append(
            f'<text x="{tx:.2f}" y="{ly:.2f}" text-anchor="middle" font-size="7.6" font-weight="800" '
            f'fill="{SEAL_RED}" stroke="{CARD_BG}" stroke-width="2.6" stroke-linejoin="round" '
            f'style="paint-order:stroke fill;" '
            f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{tm}</text>'
        )
        if len(kept_dot_moves) >= 6:
            break

    # Top compact legend (client perspective)
    c_lbl_ko = "흑" if client_color == "black" else "백"
    o_lbl_ko = "백" if client_color == "black" else "흑"
    c_lbl_en = "Black" if client_color == "black" else "White"
    o_lbl_en = "White" if client_color == "black" else "Black"
    lbl_wr = f"Client ({c_lbl_en}) WR (%)" if lang == "en" else f"의뢰자({c_lbl_ko}) 승률 (%)"
    lbl_sc = "Score Lead (pts, dashed)" if lang == "en" else f"집차 (점선, +{c_lbl_ko} 우세)"
    lbl_tp = "Turning Points" if lang == "en" else "핵심 승부처"
    parts.append(f'<line x1="{ml:.2f}" y1="9" x2="{ml + 14:.2f}" y2="9" stroke="{INK}" stroke-width="1.8"/>')
    parts.append(
        f'<text x="{ml + 18:.2f}" y="12" font-size="7.8" font-weight="600" fill="{BODY_CHARCOAL}" '
        f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl_wr}</text>'
    )
    parts.append(
        f'<line x1="{ml + 124:.2f}" y1="9" x2="{ml + 140:.2f}" y2="9" stroke="#8C8375" stroke-width="1.2" stroke-dasharray="3,2"/>'
    )
    parts.append(
        f'<text x="{ml + 144:.2f}" y="12" font-size="7.8" font-weight="600" fill="{BODY_CHARCOAL}" '
        f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl_sc}</text>'
    )
    parts.append(f'<circle cx="{ml + 266:.2f}" cy="9" r="3.0" fill="{SEAL_RED}"/>')
    parts.append(
        f'<text x="{ml + 273:.2f}" y="12" font-size="7.8" font-weight="600" fill="{SEAL_RED}" '
        f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{lbl_tp}</text>'
    )
    axis_b = f"▲ {c_lbl_en} (You)" if lang == "en" else f"▲ 의뢰자({c_lbl_ko}) 우세"
    axis_w = f"▼ {o_lbl_en} (Opp)" if lang == "en" else f"▼ 상대({o_lbl_ko}) 우세"
    parts.append(
        f'<text x="{ml + pw - 2:.2f}" y="{mt + 11:.2f}" text-anchor="end" font-size="7.5" fill="{INK}" font-weight="700" '
        f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{axis_b}</text>'
    )
    parts.append(
        f'<text x="{ml + pw - 2:.2f}" y="{mt + ph - 5:.2f}" text-anchor="end" font-size="7.5" fill="{CAPTION_GRAY}" font-weight="600" '
        f'font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">{axis_w}</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# HTML Document Assembly
# ---------------------------------------------------------------------------

def build_css() -> str:
    return f"""
@page {{
  size: letter;
  margin: 0;
}}
* {{
  box-sizing: border-box;
}}
html, body {{
  margin: 0;
  padding: 0;
  background: {BG_HANJI};
  color: {INK};
  font-family: "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
.pdf-page {{
  width: 8.5in;
  height: 11in;
  padding: 0.44in 0.54in 0.56in 0.54in;
  background: {BG_HANJI};
  position: relative;
  overflow: hidden;
  page-break-after: always;
  break-after: page;
  display: flex;
  flex-direction: column;
}}
.pdf-page:last-child {{
  page-break-after: auto;
  break-after: auto;
}}
.serif {{
  font-family: "Georgia", "AppleMyungjo", serif;
}}

/* Running Footer */
.page-footer {{
  position: absolute;
  left: 0.54in;
  right: 0.54in;
  bottom: 0.24in;
  border-top: 0.75pt solid {BORDER_WARM};
  padding-top: 5pt;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 7.4pt;
  color: {CAPTION_GRAY};
  letter-spacing: 0.02em;
}}

/* Cover Page */
.cover-wrap {{
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
  padding-top: 0.08in;
}}
.masthead-box {{
  width: 100%;
  max-width: 6.9in;
  margin-bottom: 18pt;
  text-align: center;
}}
.masthead-box img {{
  width: 100%;
  height: auto;
  display: block;
  mix-blend-mode: multiply;
  filter: brightness(1.04) contrast(1.05);
}}
.masthead-fallback {{
  border-top: 2pt solid {INK};
  border-bottom: 0.75pt solid {INK};
  padding: 14pt 0;
  font-size: 28pt;
  letter-spacing: 0.14em;
  font-weight: 700;
}}
.cover-kicker {{
  font-size: 8.2pt;
  letter-spacing: 0.2em;
  color: {CAPTION_GRAY};
  text-transform: uppercase;
  margin-bottom: 8pt;
  font-weight: 600;
}}
.cover-title {{
  font-size: 27pt;
  line-height: 1.18;
  margin: 0 0 8pt 0;
  text-align: center;
  color: {INK};
  font-weight: 700;
  letter-spacing: -0.015em;
}}
.cover-subtitle {{
  font-size: 11.2pt;
  color: {BODY_CHARCOAL};
  text-align: center;
  margin: 0 0 18pt 0;
  line-height: 1.45;
}}
.cover-match-card {{
  width: 100%;
  max-width: 6.4in;
  background: {CARD_BG};
  border: 0.85pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 12pt 18pt;
  margin-bottom: 20pt;
  display: flex;
  flex-direction: column;
  gap: 8pt;
}}
.cover-players {{
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 12pt;
}}
.player-slot {{
  display: flex;
  align-items: center;
  gap: 8pt;
}}
.player-slot.right {{
  justify-content: flex-end;
  text-align: right;
}}
.stone-dot {{
  width: 12pt;
  height: 12pt;
  border-radius: 50%;
  flex-shrink: 0;
}}
.stone-dot.b {{
  background: radial-gradient(circle at 32% 30%, #585650, #171614 68%);
  border: 0.6pt solid #0D0C0B;
}}
.stone-dot.w {{
  background: radial-gradient(circle at 32% 30%, #FFFFFF, #DDD5C7 85%);
  border: 0.7pt solid #8F8778;
}}
.player-role {{
  font-size: 7.2pt;
  color: {CAPTION_GRAY};
  letter-spacing: 0.08em;
  text-transform: uppercase;
}}
.player-name {{
  font-size: 11.5pt;
  font-weight: 700;
  color: {INK};
  display: inline-flex;
  align-items: center;
  gap: 5pt;
  flex-wrap: wrap;
}}
.rank-badge {{
  display: inline-block;
  font-size: 7.2pt;
  font-weight: 700;
  color: {BODY_CHARCOAL};
  background: {TINT_BG};
  border: 0.6pt solid {BORDER_WARM};
  border-radius: 99pt;
  padding: 1pt 5.5pt;
  line-height: 1.25;
  vertical-align: middle;
}}
.kw {{
  color: {INK};
  font-weight: 700;
}}
.kw-alert {{
  color: {SEAL_RED};
  font-weight: 800;
}}
.p-break {{
  display: block;
  height: 6pt;
}}
.vs-pill {{
  font-size: 8.2pt;
  font-weight: 700;
  color: {CAPTION_GRAY};
  padding: 2pt 7pt;
  border: 0.7pt solid {BORDER_WARM};
  border-radius: 99pt;
}}
.cover-meta-line {{
  border-top: 0.65pt solid {BORDER_WARM};
  padding-top: 7pt;
  text-align: center;
  font-size: 8.6pt;
  color: {BODY_CHARCOAL};
}}
.cover-board-wrap {{
  width: 3.45in;
  margin: 0 auto 18pt auto;
  padding: 8pt;
  background: {CARD_BG};
  border: 0.85pt solid {BORDER_WARM};
  border-radius: 4pt;
}}
.cover-spec-box {{
  width: 100%;
  max-width: 6.4in;
  background: {TINT_BG};
  border: 0.75pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 9pt 14pt;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8pt;
  text-align: center;
  margin-bottom: 14pt;
}}
.spec-lbl {{
  font-size: 6.8pt;
  color: {CAPTION_GRAY};
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin-bottom: 2pt;
}}
.spec-val {{
  font-size: 8.6pt;
  font-weight: 700;
  color: {INK};
}}
.cover-colophon {{
  margin-top: auto;
  text-align: center;
  font-size: 7.8pt;
  color: {CAPTION_GRAY};
  padding-bottom: 6pt;
  line-height: 1.5;
}}

/* Section Header (Overview & Final) */
.section-head {{
  border-bottom: 1.2pt solid {INK};
  padding-bottom: 5pt;
  margin-bottom: 8pt;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
}}
.section-kicker {{
  font-size: 7.2pt;
  letter-spacing: 0.16em;
  color: {CAPTION_GRAY};
  font-weight: 700;
  text-transform: uppercase;
  margin-bottom: 2pt;
}}
.section-title {{
  font-size: 16.5pt;
  font-weight: 700;
  margin: 0;
  color: {INK};
  line-height: 1.2;
}}
.section-meta {{
  font-size: 8.2pt;
  color: {BODY_CHARCOAL};
  font-weight: 600;
}}
.section-meta-col {{
  text-align: right;
  flex-shrink: 0;
}}
a.idx-jump {{
  color: {INK};
  text-decoration: none;
}}
a.idx-jump.idx-page {{
  font-weight: 700;
  border-bottom: 0.75pt dotted {CAPTION_GRAY};
  padding-bottom: 0.5pt;
  white-space: nowrap;
}}
a.back-idx {{
  display: inline-block;
  margin-top: 2.5pt;
  font-size: 6.7pt;
  font-weight: 700;
  color: {CAPTION_GRAY};
  text-decoration: none;
  border-bottom: 0.6pt dotted #B8B0A0;
  padding-bottom: 0.5pt;
  white-space: nowrap;
}}

/* Overview Cards */
.chart-card {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 6pt 8pt 5pt 8pt;
  margin-bottom: 8pt;
}}
.chart-card svg {{
  max-height: 1.85in;
}}
.overview-lead {{
  background: {TINT_BG};
  border-left: 3pt solid {INK};
  padding: 6pt 10pt;
  margin-bottom: 8pt;
  border-radius: 0 3pt 3pt 0;
}}
.overview-lead h3 {{
  margin: 0 0 2.5pt 0;
  font-size: 10.2pt;
  color: {INK};
}}
.overview-lead p {{
  margin: 0;
  font-size: 8.3pt;
  line-height: 1.48;
  color: {BODY_CHARCOAL};
}}
.phase-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8pt;
  margin-bottom: 8pt;
}}
.phase-card {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 7pt 9pt;
}}
.phase-label {{
  font-size: 7.2pt;
  font-weight: 700;
  color: {CAPTION_GRAY};
  letter-spacing: 0.06em;
  margin-bottom: 2pt;
}}
.phase-verdict {{
  font-size: 9.0pt;
  font-weight: 700;
  color: {INK};
  margin-bottom: 3pt;
  padding-bottom: 2.5pt;
  border-bottom: 0.6pt solid {BORDER_WARM};
}}
.phase-body {{
  font-size: 7.9pt;
  line-height: 1.45;
  color: {BODY_CHARCOAL};
}}
.tp-table-wrap {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 6pt 8pt;
  margin-bottom: 8pt;
}}
.subhead {{
  font-size: 8.0pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: {INK};
  margin: 0 0 4.5pt 0;
  text-transform: uppercase;
}}
table.tp-table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 7.8pt;
}}
table.tp-table th {{
  text-align: left;
  font-size: 7.0pt;
  color: {CAPTION_GRAY};
  border-bottom: 0.9pt solid {INK};
  padding: 3px 6px;
  font-weight: 700;
}}
table.tp-table td {{
  border-bottom: 0.55pt solid {BORDER_WARM};
  padding: 4px 6px;
  color: {BODY_CHARCOAL};
  vertical-align: middle;
}}
table.tp-table tr:last-child td {{
  border-bottom: none;
}}
.pill-red {{
  display: inline-block;
  background: {SEAL_TINT};
  color: {SEAL_RED};
  border: 0.6pt solid {SEAL_BORDER};
  border-radius: 2pt;
  padding: 1pt 4.5pt;
  font-size: 6.9pt;
  font-weight: 700;
}}
.pill-ink {{
  display: inline-block;
  background: {INK};
  color: {CARD_BG};
  border-radius: 2pt;
  padding: 1.2pt 4.8pt;
  font-size: 6.9pt;
  font-weight: 700;
}}
.takeaway-strip {{
  background: {TINT_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 6.5pt 10pt;
}}
.takeaway-list {{
  margin: 0;
  padding-left: 14pt;
  font-size: 7.95pt;
  line-height: 1.42;
  color: {BODY_CHARCOAL};
}}
.takeaway-list li {{
  margin-bottom: 1.8pt;
}}
.takeaway-list li:last-child {{
  margin-bottom: 0;
}}

/* Chapter Pages */
.chap-head {{
  border-bottom: 1.15pt solid {INK};
  padding-bottom: 5.5pt;
  margin-bottom: 9pt;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 10pt;
}}
.chap-kicker {{
  font-size: 7.0pt;
  font-weight: 700;
  letter-spacing: 0.13em;
  color: {CAPTION_GRAY};
  text-transform: uppercase;
  margin-bottom: 1.5pt;
}}
.chap-title {{
  font-size: 13.8pt;
  font-weight: 700;
  color: {INK};
  margin: 0;
  line-height: 1.2;
}}
.chap-shift {{
  text-align: right;
  flex-shrink: 0;
}}
.chap-shift-lbl {{
  font-size: 6.5pt;
  color: {CAPTION_GRAY};
  letter-spacing: 0.08em;
  text-transform: uppercase;
}}
.chap-shift-val {{
  font-size: 9.0pt;
  font-weight: 700;
  color: {INK};
  white-space: nowrap;
}}
.chap-top-grid {{
  display: grid;
  grid-template-columns: 3.92in 1fr;
  gap: 12pt;
  align-items: start;
  margin-bottom: 8pt;
}}
.main-board-card {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 7pt 7pt 5.5pt 7pt;
}}
.board-legend {{
  font-size: 6.9pt;
  color: {CAPTION_GRAY};
  line-height: 1.4;
  margin-top: 3.5pt;
  display: flex;
  justify-content: space-between;
  gap: 6pt;
}}
.board-recap {{
  color: {BODY_CHARCOAL};
  font-weight: 600;
}}
.chap-side {{
  display: flex;
  flex-direction: column;
  gap: 9pt;
}}
.chap-summary-card {{
  background: {TINT_BG};
  border: 0.75pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 10.5pt 12.5pt;
  font-size: 8.1pt;
  line-height: 1.72;
  color: {BODY_CHARCOAL};
}}
.ref-grid-1 {{
  display: flex;
  flex-direction: column;
  gap: 9pt;
}}
.ref-grid-2 {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 7pt;
}}
.ref-card {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 6.5pt 7pt 7pt 7pt;
}}
.ref-label {{
  font-size: 7.2pt;
  font-weight: 700;
  color: {INK};
  margin-bottom: 3.5pt;
  line-height: 1.3;
}}
.ref-svg-wrap {{
  width: 100%;
  margin: 0 auto;
}}
.ref-svg-wrap.single {{
  max-width: 2.18in;
}}
.ref-caption {{
  font-size: 7.0pt;
  line-height: 1.54;
  color: {BODY_CHARCOAL};
  margin-top: 4.5pt;
  padding-top: 3.5pt;
  border-top: 0.5pt solid {BORDER_WARM};
}}
.notes-section {{
  display: flex;
  flex-direction: column;
  margin-bottom: 6pt;
}}
.notes-grid-1 {{
  display: flex;
  flex-direction: column;
  gap: 10pt;
}}
.notes-grid-2 {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10pt;
  align-items: start;
}}
.notes-grid-3 {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 7.5pt;
  align-items: start;
}}
.notes-grid-3 .note-card {{
  padding: 8.5pt 9.5pt;
}}
.notes-grid-3 .note-heading {{
  font-size: 8.35pt;
  line-height: 1.36;
  margin-bottom: 3.5pt;
}}
.notes-grid-3 .note-body {{
  font-size: 7.55pt;
  line-height: 1.56;
}}
.note-card {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 8.5pt 11.5pt;
  break-inside: avoid;
}}
.note-card.mistake {{
  border-left: 3pt solid {SEAL_RED};
}}
.note-card.key {{
  border-left: 3pt solid {INK};
}}
.note-head {{
  display: flex;
  align-items: center;
  gap: 5.5pt;
  margin-bottom: 5pt;
  flex-wrap: wrap;
}}
.note-move {{
  font-size: 7.5pt;
  font-weight: 800;
  color: {INK};
}}
.note-heading {{
  font-size: 9.1pt;
  font-weight: 700;
  color: {INK};
  margin: 0 0 6pt 0;
  line-height: 1.36;
}}
.note-body {{
  font-size: 8.15pt;
  line-height: 1.70;
  color: {BODY_CHARCOAL};
  margin: 0;
}}
.notes-compact .note-card {{
  padding: 9pt 11pt;
}}
.notes-compact .note-heading {{
  font-size: 8.4pt;
}}
.notes-compact .note-body {{
  font-size: 7.65pt;
  line-height: 1.62;
}}

/* Chapter Bottom Enrichment Modules */
.chap-bottom-stack {{
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 6pt;
  padding-bottom: 0;
}}
.joseki-clinic {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-top: 2.2pt solid {INK};
  border-radius: 4pt;
  padding: 6.5pt 10pt;
}}
.jc-title {{
  font-size: 8.2pt;
  font-weight: 800;
  color: {INK};
  margin: 0 0 4.5pt 0;
  letter-spacing: 0.04em;
}}
.jc-grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8pt;
}}
.jc-item {{
  background: {BG_HANJI};
  border: 0.6pt solid {BORDER_WARM};
  border-radius: 3pt;
  padding: 5.5pt 8pt;
}}
.jc-name {{
  font-size: 7.8pt;
  font-weight: 800;
  color: {INK};
  margin-bottom: 2.5pt;
}}
.jc-desc {{
  font-size: 7.45pt;
  line-height: 1.48;
  color: {BODY_CHARCOAL};
}}
.jc-mini {{
  margin-top: 4.5pt;
  padding-top: 4pt;
  border-top: 0.5pt dashed {BORDER_WARM};
  font-size: 7.35pt;
  line-height: 1.5;
  color: {CAPTION_GRAY};
}}
.proverb-box {{
  background: {TINT_BG};
  border: 0.75pt solid {BORDER_WARM};
  border-left: 3.4pt solid {INK};
  border-radius: 0 4pt 4pt 0;
  padding: 10pt 13pt;
}}
.pv-kicker {{
  font-size: 6.8pt;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: {CAPTION_GRAY};
  text-transform: uppercase;
  margin-bottom: 2.5pt;
}}
.pv-quote {{
  font-size: 10.6pt;
  font-weight: 700;
  color: {INK};
  margin: 0 0 4pt 0;
  line-height: 1.38;
}}
.pv-meaning {{
  font-size: 7.85pt;
  line-height: 1.62;
  color: {BODY_CHARCOAL};
  margin: 0 0 3.5pt 0;
}}
.pv-tip {{
  font-size: 7.55pt;
  line-height: 1.52;
  color: {INK};
  margin: 0;
}}
.coaching-box {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 10pt 12pt;
}}
.coach-grid {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8pt;
}}
.coach-col {{
  background: {BG_HANJI};
  border: 0.6pt solid {BORDER_WARM};
  border-radius: 3pt;
  padding: 7pt 8.5pt;
}}
.coach-lbl {{
  font-size: 6.9pt;
  font-weight: 800;
  letter-spacing: 0.08em;
  color: {INK};
  margin-bottom: 3pt;
}}
.coach-lbl.warn {{
  color: {SEAL_RED};
}}
.coach-txt {{
  font-size: 7.45pt;
  line-height: 1.58;
  color: {BODY_CHARCOAL};
}}
.endgame-guide {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-top: 2.2pt solid {INK};
  border-radius: 4pt;
  padding: 9.5pt 12pt;
}}
.eg-grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6.5pt;
}}
.eg-tier {{
  background: {BG_HANJI};
  border: 0.6pt solid {BORDER_WARM};
  border-radius: 3pt;
  padding: 6pt 8.5pt;
}}
.eg-rank {{
  font-size: 7.4pt;
  font-weight: 800;
  color: {INK};
  margin-bottom: 2pt;
}}
.eg-desc {{
  font-size: 7.3pt;
  line-height: 1.5;
  color: {BODY_CHARCOAL};
}}

/* Tactile 3D-Styled Mini Goban Interactive Portal Card */
.goban-portal {{
  display: grid;
  grid-template-columns: 48px 1fr 62px;
  align-items: center;
  gap: 11pt;
  background: {CARD_BG};
  border: 0.9pt solid #C8BFA9;
  border-bottom: 2.4pt solid #B2A68C;
  border-radius: 6pt;
  padding: 7.5pt 11pt;
  text-decoration: none;
  color: {INK};
  box-shadow: 0 3px 8px rgba(23, 22, 20, 0.08);
}}
.portal-copy {{
  min-width: 0;
}}
.portal-title {{
  font-size: 9.0pt;
  font-weight: 800;
  color: {INK};
  margin: 0 0 2pt 0;
  line-height: 1.28;
}}
.portal-sub {{
  font-size: 7.35pt;
  color: {BODY_CHARCOAL};
  line-height: 1.38;
  margin: 0;
}}
.portal-qr-box {{
  display: flex;
  flex-direction: column;
  align-items: center;
  background: #FFFFFF;
  border: 0.65pt solid {BORDER_WARM};
  border-radius: 3pt;
  padding: 3px;
}}
.portal-qr-lbl {{
  font-size: 5.5pt;
  font-weight: 800;
  letter-spacing: 0.1em;
  color: {CAPTION_GRAY};
  margin-top: 2px;
  line-height: 1;
}}

/* Final Page */
.final-board-wrap {{
  width: 5.75in;
  margin: 0 auto 10pt auto;
  background: {CARD_BG};
  border: 0.85pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 8pt 8pt 6pt 8pt;
}}
.habits-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 9pt;
  margin-top: 6pt;
  margin-bottom: 10pt;
}}
.habit-card {{
  background: {CARD_BG};
  border: 0.8pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 8.5pt 10pt;
}}
.habit-num {{
  font-size: 6.9pt;
  font-weight: 700;
  color: {CAPTION_GRAY};
  letter-spacing: 0.08em;
  margin-bottom: 2pt;
}}
.habit-title {{
  font-size: 8.9pt;
  font-weight: 700;
  color: {INK};
  margin: 0 0 3.5pt 0;
  line-height: 1.3;
}}
.habit-detail {{
  font-size: 7.8pt;
  line-height: 1.48;
  color: {BODY_CHARCOAL};
  margin: 0;
}}
.final-colophon {{
  margin-top: auto;
  background: {TINT_BG};
  border: 0.75pt solid {BORDER_WARM};
  border-radius: 4pt;
  padding: 7.5pt 12pt;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 7.6pt;
  color: {BODY_CHARCOAL};
  margin-bottom: 12pt;
}}
"""


def render_footer(left_text: str, page_num: int, total_pages: int) -> str:
    return (
        f'<div class="page-footer">'
        f'<span>{esc(left_text)}</span>'
        f'<span>Page {page_num} / {total_pages}</span>'
        f'</div>'
    )


def get_wr_entry(winrates: Sequence[Dict[str, Any]], move_no: int) -> Optional[Dict[str, Any]]:
    for item in winrates:
        if int(item.get("move", -1)) == move_no:
            return item
    return None


def build_html_document(
    sgf_data: Dict[str, Any],
    katago: Dict[str, Any],
    review: Dict[str, Any],
    masthead_path: Path,
    client_color_override: Optional[str] = None,
    black_rank_override: Optional[str] = None,
    white_rank_override: Optional[str] = None,
) -> str:
    lang = str(review.get("lang", "ko")).lower()
    raw_client = (client_color_override or review.get("client_color") or "black").strip().lower()
    client_color = "white" if raw_client in ("w", "white") else "black"

    size = int(sgf_data["size"])
    setup_b: List[Coord] = sgf_data["setup_b"]
    setup_w: List[Coord] = sgf_data["setup_w"]
    moves: List[Tuple[str, Optional[Coord], str]] = sgf_data["moves"]
    total_moves = len(moves)

    winrates: List[Dict[str, Any]] = katago.get("winrates", [])
    chapters: List[Dict[str, Any]] = review.get("chapters", [])
    total_pages = 2 + len(chapters) + 1  # Cover + Overview + Chapters + Final

    players = review.get("players", {})
    black_name = players.get("black") or sgf_data["metadata"].get("PB", "Black")
    white_name = players.get("white") or sgf_data["metadata"].get("PW", "White")

    raw_br = black_rank_override if black_rank_override is not None else (
        players.get("black_rank") if players.get("black_rank") is not None else sgf_data["metadata"].get("BR", "")
    )
    raw_wr = white_rank_override if white_rank_override is not None else (
        players.get("white_rank") if players.get("white_rank") is not None else sgf_data["metadata"].get("WR", "")
    )
    black_rank = format_rank_badge(raw_br, lang=lang)
    white_rank = format_rank_badge(raw_wr, lang=lang)
    b_rank_html = f' <span class="rank-badge">{esc(black_rank)}</span>' if black_rank else ""
    w_rank_html = f' <span class="rank-badge">{esc(white_rank)}</span>' if white_rank else ""

    title = review.get("title") or (
        "Your Personal Go Fellow Game Review" if lang == "en" else "당신만을 위한 Go Fellow 복기 해설"
    )
    subtitle = review.get("subtitle") or ""
    meta_line = review.get("meta_line") or ""
    interactive_url_base = str(review.get("interactive_url_base") or "").strip()

    engine_name = str(katago.get("engine", "KataGo"))
    mode_name = str(katago.get("analysisMode", "2-pass"))
    p1 = katago.get("pass1Visits", "-")
    p2 = katago.get("pass2Visits", katago.get("maxVisits", "-"))
    komi = katago.get("komi", sgf_data["metadata"].get("komi", 6.5))
    rules = str(katago.get("rules", sgf_data["metadata"].get("RU", "korean"))).upper()

    masthead_uri = encode_image_data_uri(masthead_path)

    # Full finished state for Cover mini-board & Final kifu
    final_state = replay_game_to(size, setup_b, setup_w, moves, total_moves)
    last_coord = moves[-1][1] if moves and moves[-1][1] is not None else None

    pages_html: List[str] = []

    # ------------------------------------------------------------------
    # Page 1: Cover
    # ------------------------------------------------------------------
    if masthead_uri:
        mast_html = f'<div class="masthead-box"><img src="{masthead_uri}" alt="Go Fellow Masthead"/></div>'
    else:
        mast_html = '<div class="masthead-box"><div class="masthead-fallback serif">GO FELLOW</div></div>'

    cover_board_svg = render_board_svg(
        id_prefix="cover-bd",
        size=size,
        grid=final_state["board"].grid,
        number_grid=None,
        last_move_coord=last_coord,
        show_coords=False,
        width_css="100%",
    )

    b_role = "Black" if lang == "en" else "흑 (Black)"
    w_role = "White" if lang == "en" else "백 (White)"
    lbl_engine = "ENGINE" if lang == "en" else "분석 엔진"
    lbl_depth = "SEARCH DEPTH" if lang == "en" else "탐색 깊이"
    lbl_rules = "RULES / KOMI" if lang == "en" else "규칙 / 덤"
    lbl_moves = "TOTAL MOVES" if lang == "en" else "총 수순"
    moves_val = f"{total_moves} moves" if lang == "en" else f"{total_moves}수"
    engine_short = engine_name.split("(")[0].strip() if "(" in engine_name else engine_name[:22]

    pages_html.append(f"""
<section class="pdf-page" id="page-1">
  <div class="cover-wrap">
    {mast_html}
    <h1 class="cover-title serif">{esc(title)}</h1>
    <p class="cover-subtitle">{esc(subtitle)}</p>

    <div class="cover-match-card">
      <div class="cover-players">
        <div class="player-slot">
          <div class="stone-dot b"></div>
          <div>
            <div class="player-role">{esc(b_role)}</div>
            <div class="player-name">{esc(black_name)}{b_rank_html}</div>
          </div>
        </div>
        <div class="vs-pill">VS</div>
        <div class="player-slot right">
          <div>
            <div class="player-role">{esc(w_role)}</div>
            <div class="player-name">{esc(white_name)}{w_rank_html}</div>
          </div>
          <div class="stone-dot w"></div>
        </div>
      </div>
      <div class="cover-meta-line">{esc(meta_line)}</div>
    </div>

    <div class="cover-board-wrap">
      {cover_board_svg}
    </div>

    <div class="cover-spec-box">
      <div>
        <div class="spec-lbl">{esc(lbl_engine)}</div>
        <div class="spec-val">{esc(engine_short)}</div>
      </div>
      <div>
        <div class="spec-lbl">{esc(lbl_depth)}</div>
        <div class="spec-val">{esc(mode_name)} · {esc(p1)}→{esc(p2)}v</div>
      </div>
      <div>
        <div class="spec-lbl">{esc(lbl_rules)}</div>
        <div class="spec-val">{esc(rules)} · {esc(komi)}</div>
      </div>
      <div>
        <div class="spec-lbl">{esc(lbl_moves)}</div>
        <div class="spec-val">{esc(moves_val)}</div>
      </div>
    </div>

    <div class="cover-colophon">
      <strong>Go Fellow</strong> · Independent Go Journal &amp; Interactive Review Edition<br/>
      https://thegofellow.com &nbsp;·&nbsp; https://gofellow.substack.com &nbsp;·&nbsp; editor@thegofellow.com
    </div>
  </div>
</section>
""")

    # ------------------------------------------------------------------
    # Page 2: Executive Overview & Winrate Dashboard
    # ------------------------------------------------------------------
    overview = review.get("overview", {})
    # Collect turning points from KataGo + any mistake/blunder notes
    tp_rows: List[Dict[str, Any]] = []
    seen_tp_moves: Set[int] = set()
    move_to_page: Dict[int, int] = {}
    for ch_idx, ch in enumerate(chapters):
        p_no = 3 + ch_idx
        sm = int(ch.get("start_move", 1))
        em = int(ch.get("end_move", sm))
        for m_i in range(sm, em + 1):
            move_to_page[m_i] = p_no
        for note in ch.get("notes", []):
            sev = str(note.get("severity", "")).lower()
            mv = int(note.get("move", 0))
            if mv > 0 and mv not in seen_tp_moves and sev in ("blunder", "mistake", "key"):
                seen_tp_moves.add(mv)
                wr_before = get_wr_entry(winrates, mv - 1)
                wr_after = get_wr_entry(winrates, mv)
                col_m = moves[mv - 1][0] if 1 <= mv <= total_moves else "B"
                gtp_m = moves[mv - 1][2] if 1 <= mv <= total_moves else ""
                delta_b = 0.0
                wr_a_val = 50.0
                sc_a_val = 0.0
                if wr_before and wr_after:
                    delta_b = float(wr_after["blackWinrate"]) - float(wr_before["blackWinrate"])
                    wr_a_val = float(wr_after["blackWinrate"])
                    sc_a_val = float(wr_after["blackScoreLead"])
                # Find AI best move at mv - 1 if recommendations exist
                recs = katago.get("recommendations", {}).get(str(mv - 1), [])
                best_gtp = recs[0]["move"] if recs else "-"
                tp_rows.append({
                    "move": mv,
                    "color": col_m,
                    "actual": gtp_m,
                    "best": best_gtp,
                    "delta_b": delta_b,
                    "wr_after": wr_a_val,
                    "sc_after": sc_a_val,
                    "severity": sev,
                    "tag": note.get("tag", ""),
                    "page": p_no,
                })

    # Fallback/supplement from katago turningPoints
    for tp in katago.get("turningPoints", []):
        mv = int(tp.get("move", 0))
        if mv > 0 and mv not in seen_tp_moves:
            seen_tp_moves.add(mv)
            tp_rows.append({
                "move": mv,
                "color": tp.get("color", "B"),
                "actual": tp.get("played", ""),
                "best": tp.get("bestMove", "-"),
                "delta_b": float(tp.get("deltaBlackWinrate", 0.0)),
                "wr_after": float(tp.get("blackWinrateAfter", 50.0)),
                "sc_after": float(tp.get("blackScoreLeadAfter", 0.0)),
                "severity": "mistake",
                "tag": "",
                "page": move_to_page.get(mv, total_pages),
            })

    # Prioritize largest absolute swings; de-cluster chart labels (>=14 moves apart, max 6)
    tp_by_impact = sorted(tp_rows, key=lambda d: abs(d["delta_b"]), reverse=True)
    tp_for_chart: List[Dict[str, Any]] = []
    for cand in tp_by_impact:
        mv = int(cand.get("move", 0))
        if all(abs(mv - int(kept.get("move", 0))) >= 14 for kept in tp_for_chart):
            tp_for_chart.append(cand)
            if len(tp_for_chart) >= 6:
                break
    # Limit Turning-Point Index Table to at most 7 points spread across distinct chapters/pages first
    tp_picked: List[Dict[str, Any]] = []
    seen_pages = set()
    for cand in tp_by_impact:
        pg = cand.get("page")
        if pg not in seen_pages:
            tp_picked.append(cand)
            seen_pages.add(pg)
            if len(tp_picked) >= 7:
                break
    if len(tp_picked) < 7:
        used_moves = {c["move"] for c in tp_picked}
        for cand in tp_by_impact:
            if cand["move"] not in used_moves:
                tp_picked.append(cand)
                used_moves.add(cand["move"])
                if len(tp_picked) >= 7:
                    break
    tp_for_table = sorted(tp_picked, key=lambda d: d["move"])

    chart_svg = render_winrate_chart_svg(winrates, tp_for_chart, total_moves, lang=lang, client_color=client_color)

    phases_html_parts: List[str] = []
    for ph in overview.get("phases", [])[:3]:
        phases_html_parts.append(f"""
        <div class="phase-card">
          <div class="phase-label">{esc(ph.get("label", ""))}</div>
          <div class="phase-verdict">{esc(ph.get("verdict", ""))}</div>
          <div class="phase-body">{render_rich_text(ph.get("body", ""))}</div>
        </div>
        """)

    table_rows_html: List[str] = []
    for row in tp_for_table:
        pill_cls = "pill-red" if row["severity"] in ("blunder", "mistake") else "pill-ink"
        who = format_ko_move_color(row["color"], lang)
        # Swing shown from client perspective (positive = good for client, negative = drop for client)
        delta_cli = row["delta_b"] if client_color == "black" else -row["delta_b"]
        wr_cli = client_winrate(row["wr_after"], client_color)
        sc_cli = client_score(row["sc_after"], client_color)
        badge_txt = format_winrate_delta(delta_cli)
        table_rows_html.append(f"""
        <tr>
          <td><a class="idx-jump" href="#page-{row['page']}"><strong>{row["move"]}</strong> ({esc(who)})</a></td>
          <td><span class="{pill_cls}">{esc(row["actual"])}</span></td>
          <td>{esc(row["best"])}</td>
          <td><strong>{esc(badge_txt)}</strong></td>
          <td>{wr_cli:.1f}% / {esc(format_client_score(sc_cli, client_color, lang))}</td>
          <td><a class="idx-jump idx-page" href="#page-{row['page']}">p.{row["page"]} →</a></td>
        </tr>
        """)

    takeaways_html = "\n".join(
        f"<li>{render_rich_text(t)}</li>" for t in overview.get("takeaways", [])[:4]
    )

    c_lbl_ko = "흑" if client_color == "black" else "백"
    c_lbl_en = "B" if client_color == "black" else "W"
    ov_kicker = "EXECUTIVE DASHBOARD" if lang == "en" else "총평 및 승률 흐름"
    ov_title = "Game Overview & Turning-Point Index" if lang == "en" else "대국 총평 및 승부처 인덱스"
    tp_title = "Key Turning Points" if lang == "en" else "주요 승부처 색인"
    tk_title = "Top 3 Takeaways" if lang == "en" else "핵심 요약 3가지"
    th_cols = (
        ("Move", "Actual", "KataGo Best", f"Swing ({c_lbl_en})", f"Client ({c_lbl_en}) / Lead", "Page")
        if lang == "en"
        else ("수순", "실전", "AI 최선", f"의뢰자({c_lbl_ko}) 변동", f"의뢰자({c_lbl_ko}) 승률 / 집차", "수록면")
    )

    back_idx_lbl = "↑ Index (p.2)" if lang == "en" else "↑ 색인 (p.2)"

    pages_html.append(f"""
<section class="pdf-page" id="page-2">
  <div class="section-head">
    <div>
      <div class="section-kicker">{esc(ov_kicker)}</div>
      <h2 class="section-title serif">{esc(ov_title)}</h2>
    </div>
    <div class="section-meta">{esc(black_name)} vs {esc(white_name)}</div>
  </div>

  <div class="chart-card">
    {chart_svg}
  </div>

  <div class="overview-lead">
    <h3>{esc(overview.get("headline", ""))}</h3>
    <p>{render_rich_text(overview.get("summary", ""))}</p>
  </div>

  <div class="phase-grid">
    {"".join(phases_html_parts)}
  </div>

  <div class="tp-table-wrap">
    <div class="subhead">{esc(tp_title)}</div>
    <table class="tp-table">
      <thead>
        <tr>
          <th>{th_cols[0]}</th>
          <th>{th_cols[1]}</th>
          <th>{th_cols[2]}</th>
          <th>{th_cols[3]}</th>
          <th>{th_cols[4]}</th>
          <th>{th_cols[5]}</th>
        </tr>
      </thead>
      <tbody>
        {"".join(table_rows_html) if table_rows_html else '<tr><td colspan="6">-</td></tr>'}
      </tbody>
    </table>
  </div>

  <div class="takeaway-strip">
    <div class="subhead" style="margin-bottom:4pt;">{esc(tk_title)}</div>
    <ul class="takeaway-list">
      {takeaways_html}
    </ul>
  </div>

  {render_footer(f"Go Fellow Personal Game Review · {ov_kicker}" if lang == "en" else f"Go Fellow Custom AI Game Review · {ov_kicker}", 2, total_pages)}
</section>
""")

    # ------------------------------------------------------------------
    # Pages 3..N: 30-Move Chapter Pages
    # ------------------------------------------------------------------
    for ch_idx, ch in enumerate(chapters):
        page_num = 3 + ch_idx
        ch_num = int(ch.get("chapter_num", ch_idx + 1))
        sm = max(1, int(ch.get("start_move", 1)))
        em = min(total_moves, int(ch.get("end_move", sm + 29)))
        ch_title = ch.get("title", f"Chapter {ch_num}")
        phase_tag = ch.get("phase_tag", "")
        ch_summary = ch.get("summary", "")
        notes: List[Dict[str, Any]] = ch.get("notes", [])
        refs: List[Dict[str, Any]] = ch.get("ref_diagrams", [])[:2]

        # Replay state up to em
        ch_state = replay_game_to(size, setup_b, setup_w, moves, em)
        # Bold single vermilion ring (#A83226) for ALL reviewed key moves in chapter["notes"]
        ring_coords: Dict[Coord, str] = {}
        first_key_move = sm
        for n_idx, note in enumerate(notes):
            mv = int(note.get("move", 0))
            if sm <= mv <= em and 1 <= mv <= total_moves:
                if n_idx == 0:
                    first_key_move = mv
                coord = moves[mv - 1][1]
                if coord is not None:
                    ring_coords[coord] = "reviewed"

        # Board markers (▲, A, B, ...) — skip intersections holding a numbered stone in this chapter
        ch_num_grid = ch_state["move_num_grid"]
        markers_map: Dict[Coord, str] = {}
        for mk in ch.get("board_markers", []):
            gtp_mk = mk.get("gtp")
            sym_mk = mk.get("symbol", "▲")
            if gtp_mk:
                try:
                    c_mk = gtp_to_coord(str(gtp_mk), size)
                    if c_mk is not None:
                        mr, mc = c_mk
                        if sm <= ch_num_grid[mr][mc] <= em:
                            continue
                        markers_map[c_mk] = str(sym_mk)
                except ValueError:
                    pass

        ch_last_coord = moves[em - 1][1] if 1 <= em <= total_moves else None
        main_board_svg = render_board_svg(
            id_prefix=f"ch{ch_num}-main",
            size=size,
            grid=ch_state["board"].grid,
            number_grid=ch_state["move_num_grid"],
            number_min=sm,
            number_max=em,
            last_move_coord=ch_last_coord,
            ring_coords=ring_coords,
            markers=markers_map,
            show_coords=True,
            width_css="100%",
        )

        recap_txt = build_recapture_legend(size, moves, ch_state, sm, em, lang=lang)

        # Chapter winrate shift (client perspective)
        wr_s = get_wr_entry(winrates, sm - 1)
        wr_e = get_wr_entry(winrates, em)
        if wr_s and wr_e:
            ws_c = client_winrate(float(wr_s["blackWinrate"]), client_color)
            we_c = client_winrate(float(wr_e["blackWinrate"]), client_color)
            shift_prefix = "Client " if lang == "en" else "의뢰자 승률 "
            shift_val = f"{shift_prefix}{ws_c:.1f}% → {we_c:.1f}%"
        else:
            shift_val = f"{sm}–{em}"

        # Reference diagrams (1 or 2)
        ref_cards_html: List[str] = []
        ref_grid_cls = "ref-grid-2" if len(refs) == 2 else "ref-grid-1"
        for r_i, ref in enumerate(refs):
            ref_svg = render_ref_diagram_svg(
                id_prefix=f"ch{ch_num}-ref{r_i + 1}",
                size=size,
                setup_b=setup_b,
                setup_w=setup_w,
                moves=moves,
                ref=ref,
                lang=lang,
            )
            wrap_cls = "ref-svg-wrap" if len(refs) == 2 else "ref-svg-wrap single"
            ref_fallback = f"Diagram {r_i + 1}" if lang == "en" else f"참고도 {r_i + 1}"
            ref_cards_html.append(f"""
            <div class="ref-card">
              <div class="ref-label">{esc(ref.get("label", ref_fallback))}</div>
              <div class="{wrap_cls}">{ref_svg}</div>
              <div class="ref-caption">{render_rich_text(ref.get("caption", ""))}</div>
            </div>
            """)

        # Notes layout: 3 cols for exactly 3 notes (prevents vertical overflow); 2 cols for 2 or 4+ notes; 1 col for 1 note
        total_note_chars = sum(len(str(n.get("body", ""))) for n in notes)
        if len(notes) == 3:
            notes_cls = "notes-grid-3"
        elif len(notes) >= 2 and not (len(notes) == 2 and total_note_chars < 220):
            notes_cls = "notes-grid-2"
        else:
            notes_cls = "notes-grid-1"
        if total_note_chars > 950 or len(notes) >= 5:
            notes_cls += " notes-compact"

        notes_html_parts: List[str] = []
        for note in notes:
            sev = str(note.get("severity", "key")).lower()
            is_mistake = sev in ("blunder", "mistake")
            card_cls = "note-card mistake" if is_mistake else "note-card key"
            pill_cls = "pill-red" if is_mistake else "pill-ink"
            mv = note.get("move")
            mv_lbl = (f"Move {mv}" if lang == "en" else f"{mv}수") if mv else ""
            tag_txt = note.get("tag", "")
            notes_html_parts.append(f"""
            <div class="{card_cls}">
              <div class="note-head">
                {f'<span class="note-move">{esc(mv_lbl)}</span>' if mv_lbl else ''}
                {f'<span class="{pill_cls}">{esc(tag_txt)}</span>' if tag_txt else ''}
              </div>
              <h4 class="note-heading">{esc(note.get("heading", ""))}</h4>
              <p class="note-body">{render_rich_text(note.get("body", ""))}</p>
            </div>
            """)

        # Optional Chapter Bottom Enrichment Modules (fill page gracefully to 86–93%)
        bottom_blocks: List[str] = []

        jc = ch.get("joseki_clinic")
        if isinstance(jc, dict):
            jc_items_html = "".join(
                f'<div class="jc-item"><div class="jc-name">{esc(it.get("name", ""))}</div>'
                f'<div class="jc-desc">{render_rich_text(it.get("desc", ""))}</div></div>'
                for it in jc.get("items", [])[:4]
            )
            jc_mini = jc.get("mini_note", "")
            jc_mini_html = f'<div class="jc-mini">{render_rich_text(jc_mini)}</div>' if jc_mini else ""
            bottom_blocks.append(f"""
            <div class="joseki-clinic">
              <div class="jc-title">{esc(jc.get("title", "Opening Joseki Clinic" if lang == "en" else "초반 정석 클리닉"))}</div>
              <div class="jc-grid">{jc_items_html}</div>
              {jc_mini_html}
            </div>
            """)

        pb = ch.get("proverb_box")
        if isinstance(pb, dict):
            pv_kicker = "GO PROVERB · 바둑 격언" if lang == "ko" else "GO PROVERB"
            pv_tip = pb.get("action_tip", "")
            pv_tip_html = (
                f'<p class="pv-tip"><strong>{"실전 체크:" if lang == "ko" else "Practice Tip:"}</strong> {render_rich_text(pv_tip)}</p>'
                if pv_tip else ""
            )
            bottom_blocks.append(f"""
            <div class="proverb-box">
              <div class="pv-kicker">{esc(pv_kicker)}</div>
              <div class="pv-quote serif">“{esc(pb.get("proverb", ""))}”</div>
              <p class="pv-meaning">{render_rich_text(pb.get("meaning", ""))}</p>
              {pv_tip_html}
            </div>
            """)

        cb = ch.get("coaching_box")
        if isinstance(cb, dict):
            c_lbl1 = "강점 (PRAISE)" if lang == "ko" else "STRENGTH"
            c_lbl2 = "보완점 (CRITIQUE)" if lang == "ko" else "FOCUS TO FIX"
            c_lbl3 = "다음 한 수 시야 (VISION)" if lang == "ko" else "BOARD VISION"
            bottom_blocks.append(f"""
            <div class="coaching-box">
              <div class="subhead" style="margin-bottom:5pt;">{"사범의 3단 코칭 노트" if lang == "ko" else "Master's 3-Part Coaching Note"}</div>
              <div class="coach-grid">
                <div class="coach-col">
                  <div class="coach-lbl">{esc(c_lbl1)}</div>
                  <div class="coach-txt">{render_rich_text(cb.get("praise", ""))}</div>
                </div>
                <div class="coach-col">
                  <div class="coach-lbl warn">{esc(c_lbl2)}</div>
                  <div class="coach-txt">{render_rich_text(cb.get("critique", ""))}</div>
                </div>
                <div class="coach-col">
                  <div class="coach-lbl">{esc(c_lbl3)}</div>
                  <div class="coach-txt">{render_rich_text(cb.get("vision", ""))}</div>
                </div>
              </div>
            </div>
            """)

        eg = ch.get("endgame_guide")
        if isinstance(eg, dict):
            eg_items_html = "".join(
                f'<div class="eg-tier"><div class="eg-rank">{esc(t.get("rank", ""))}</div>'
                f'<div class="eg-desc">{render_rich_text(t.get("desc", ""))}</div></div>'
                for t in eg.get("tiers", [])[:4]
            )
            bottom_blocks.append(f"""
            <div class="endgame-guide">
              <div class="jc-title">{esc(eg.get("title", "Endgame Priority Guide" if lang == "en" else "끝내기 우선순위 가이드"))}</div>
              <div class="eg-grid">{eg_items_html}</div>
            </div>
            """)

        # Tactile 3D-Styled Mini Goban Interactive Portal Card + Real Pure-Python SVG QR Code
        if interactive_url_base:
            portal_key = max(sm, min(em, first_key_move))
            portal_url = build_portal_url(interactive_url_base, sm, em, portal_key)
            qr_svg = render_qr_svg(portal_url, size_px=54, ec_level="L", quiet=2)
            mini_goban_svg = render_mini_goban_svg(f"portal-ch{ch_num}")
            if lang == "en":
                p_title = f"Open Interactive Board: Ch.{ch_num} (Moves {sm}–{em}) →"
                p_sub = f"KataGo candidates · Reference PVs · Winrate graph (locked to {sm}–{em})"
            else:
                p_title = f"제{ch_num}보 ({sm}–{em}수) 인터랙티브 복기판 열기 →"
                p_sub = f"추천수 · 참고도 · 승률 그래프 ({sm}–{em}수 구간 전용 · QR 스캔/클릭)"
            bottom_blocks.append(f"""
            <a class="goban-portal" href="{esc(portal_url)}" target="_blank" rel="noopener">
              <div>{mini_goban_svg}</div>
              <div class="portal-copy">
                <div class="portal-title">{esc(p_title)}</div>
                <p class="portal-sub">{esc(p_sub)}</p>
              </div>
              <div class="portal-qr-box">
                {qr_svg}
                <div class="portal-qr-lbl">SCAN / CLICK</div>
              </div>
            </a>
            """)

        bottom_stack_html = f'<div class="chap-bottom-stack">{"".join(bottom_blocks)}</div>' if bottom_blocks else ""

        range_txt = f"Moves {sm}–{em}" if lang == "en" else f"{sm}–{em}수"
        shift_lbl = "Chapter Winrate" if lang == "en" else "구간 승률 변화"
        notes_lbl = "Detailed Commentary" if lang == "en" else "핵심 수순 해설"
        board_cap_left = f"Unnumbered: moves 1–{sm - 1}" if sm > 1 else "Opening diagram"
        if lang == "ko":
            board_cap_left = f"번호 없음: 1–{sm - 1}수" if sm > 1 else "초반 포석 도면"

        pages_html.append(f"""
<section class="pdf-page" id="page-{page_num}">
  <div class="chap-head">
    <div>
      <div class="chap-kicker">{esc(phase_tag)} &nbsp;·&nbsp; {esc(range_txt)}</div>
      <h2 class="chap-title serif">{esc(ch_title)}</h2>
    </div>
    <div class="chap-shift">
      <div class="chap-shift-lbl">{esc(shift_lbl)}</div>
      <div class="chap-shift-val">{esc(shift_val)}</div>
      <a class="back-idx" href="#page-2">{esc(back_idx_lbl)}</a>
    </div>
  </div>

  <div class="chap-top-grid">
    <div class="main-board-card">
      {main_board_svg}
      <div class="board-legend">
        <span>{esc(board_cap_left)}</span>
        <span class="board-recap">{esc(recap_txt)}</span>
      </div>
    </div>

    <div class="chap-side">
      <div class="chap-summary-card">{render_rich_text(ch_summary)}</div>
      <div class="{ref_grid_cls}">
        {"".join(ref_cards_html)}
      </div>
    </div>
  </div>

  <div class="notes-section">
    <div class="subhead" style="margin-bottom:5pt;">{esc(notes_lbl)}</div>
    <div class="{notes_cls}">
      {"".join(notes_html_parts)}
    </div>
  </div>

  {bottom_stack_html}

  {render_footer(f"Go Fellow Personal Game Review · Chapter {ch_num} ({range_txt})" if lang == "en" else f"Go Fellow Custom AI Game Review · Chapter {ch_num} ({range_txt})", page_num, total_pages)}
</section>
""")

    # ------------------------------------------------------------------
    # Final Page: Full Game Record (총보 1–N수) + Study Checklist + Colophon
    # ------------------------------------------------------------------
    full_kifu_svg = render_board_svg(
        id_prefix="final-kifu",
        size=size,
        grid=final_state["board"].grid,
        number_grid=final_state["move_num_grid"],
        number_min=1,
        number_max=total_moves,
        last_move_coord=last_coord,
        show_coords=True,
        width_css="100%",
    )
    full_recap = build_recapture_legend(size, moves, final_state, 1, total_moves, lang=lang)
    habits_html_parts: List[str] = []
    for idx, hb in enumerate(review.get("closing_habits", [])[:3]):
        h_kicker = f"HABIT {idx + 1}" if lang == "en" else f"복기 과제 {idx + 1}"
        habits_html_parts.append(f"""
        <div class="habit-card">
          <div class="habit-num">{esc(h_kicker)}</div>
          <h4 class="habit-title">{esc(hb.get("title", ""))}</h4>
          <p class="habit-detail">{esc(hb.get("detail", ""))}</p>
        </div>
        """)

    fk_kicker = "FULL GAME RECORD" if lang == "en" else "총보 및 학습 체크리스트"
    fk_title = f"Full Kifu (Moves 1–{total_moves})" if lang == "en" else f"총보 (1–{total_moves}수)"
    hb_subhead = "Personalized Study Checklist" if lang == "en" else "다음 대국을 위한 3가지 핵심 과제"

    pages_html.append(f"""
<section class="pdf-page" id="page-{total_pages}">
  <div class="section-head">
    <div>
      <div class="section-kicker">{esc(fk_kicker)}</div>
      <h2 class="section-title serif">{esc(fk_title)}</h2>
    </div>
    <div class="section-meta-col">
      <div class="section-meta">{esc(black_name)} vs {esc(white_name)}</div>
      <a class="back-idx" href="#page-2">{esc(back_idx_lbl)}</a>
    </div>
  </div>

  <div class="final-board-wrap">
    {full_kifu_svg}
    <div class="board-legend">
      <span>{esc(meta_line)}</span>
      <span class="board-recap">{esc(full_recap)}</span>
    </div>
  </div>

  <div class="subhead" style="margin-top:2pt;">{esc(hb_subhead)}</div>
  <div class="habits-grid">
    {"".join(habits_html_parts)}
  </div>

  <div class="final-colophon">
    <div>
      <strong>{"Go Fellow Personal Game Review" if lang == "en" else "Go Fellow Custom AI Game Review"}</strong> · Analyzed with KataGo {esc(mode_name)} ({esc(p1)}→{esc(p2)} visits) &amp; deterministic Go rules verification.
    </div>
    <div style="text-align:right;white-space:nowrap;">https://thegofellow.com &nbsp;·&nbsp; editor@thegofellow.com</div>
  </div>

  {render_footer(f"Go Fellow Personal Game Review · {fk_title}" if lang == "en" else f"Go Fellow Custom AI Game Review · {fk_title}", total_pages, total_pages)}
</section>
""")

    css = build_css()
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8"/>
<title>{esc(title)}</title>
<style>
{css}
</style>
</head>
<body>
{"".join(pages_html)}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Headless Chrome PDF Rendering
# ---------------------------------------------------------------------------

def render_pdf_with_chrome(html_path: Path, pdf_path: Path, chrome_bin: str = DEFAULT_CHROME) -> None:
    if not Path(chrome_bin).is_file():
        raise FileNotFoundError(f"Google Chrome binary not found: {chrome_bin}")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gf_chrome_pdf_") as profile_dir:
        cmd = [
            chrome_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={profile_dir}",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_path.resolve()}",
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
    if proc.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise RuntimeError(
            f"Headless Chrome PDF render failed (rc={proc.returncode}):\n"
            f"STDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
        )


# ---------------------------------------------------------------------------
# Self-Test (against Issue 4 SGF + katago_analysis.json)
# ---------------------------------------------------------------------------

def run_self_test() -> int:
    issue4_dir = REPO_ROOT / "샘플" / "서브스택" / "데일리-제4호"
    sgf_path = issue4_dir / "2026-12-29_jialeague_tuojiaxi_wangxinghao.sgf"
    katago_path = issue4_dir / "katago_analysis.json"
    if not sgf_path.is_file() or not katago_path.is_file():
        print(f"ERROR: Issue 4 test files not found under {issue4_dir}", file=sys.stderr)
        return 1

    mock_review: Dict[str, Any] = {
        "lang": "ko",
        "title": "맞춤 AI 정밀 복기집 (Self-Test)",
        "subtitle": "흑 퉈자시 vs 백 왕싱하오 · 216수 끝 백 불계승",
        "players": {"black": "퉈자시 (Tuo Jiaxi)", "white": "왕싱하오 (Wang Xinghao)"},
        "meta_line": "2026-12-29 · 중국 규칙 · 덤 7.5집 · 216수 끝 백 불계승",
        "overview": {
            "headline": "중반 우변과 좌변의 연속된 판단 차이가 승부를 가른 한 판",
            "summary": "본 셀프테스트 리포트는 vector SVG 바둑판, 이중 톤 승률·집차 그래프, 참고도 자동 크롭, 30수 챕터 조판 엔진의 인쇄 품질을 검증하기 위한 샘플 출력입니다.",
            "phases": [
                {
                    "label": "초반 (1–60수)",
                    "verdict": "백의 두터운 포석 운영",
                    "body": "초반 포석은 잔잔하게 출발했으나 41수 전후 우변 절충에서 백이 미세한 우세를 확립했습니다.",
                },
                {
                    "label": "중반 (61–150수)",
                    "verdict": "중앙과 상변의 승부처",
                    "body": "72수 부근에서 양측이 한 차례씩 기회를 주고받은 뒤 135수에서 승부의 추가 크게 기울었습니다.",
                },
                {
                    "label": "종반 (151–216수)",
                    "verdict": "백의 안정적인 마무리",
                    "body": "우세를 확보한 백이 두터운 끝내기로 격차를 유지하며 216수 만에 흑의 기권을 받아냈습니다.",
                },
            ],
            "takeaways": [
                "승률이 급변하는 장면에서는 국지적 수읽기보다 판 전체의 두터움과 선수를 먼저 점검해야 합니다.",
                "참고도 1·2를 통해 실전과 AI 최선 변화의 집·두터움 차이를 나란히 비교할 수 있습니다.",
                "총보 페이지에서 전체 수순과 중복·따냄 색인을 한눈에 복기합니다.",
            ],
        },
        "chapters": [
            {
                "chapter_num": 1,
                "start_move": 1,
                "end_move": 30,
                "title": "제1보 · 초반 포석과 귀 정석의 갈림길",
                "phase_tag": "OPENING · 초반 포석",
                "summary": "양측이 침착하게 네 귀를 나눠 가지며 균형 잡힌 포석을 전개했습니다. 1~30수 구간은 큰 변동 없이 미세한 형세가 이어집니다.",
                "board_markers": [
                    {"gtp": "Q16", "symbol": "A"},
                    {"gtp": "D16", "symbol": "▲"},
                ],
                "notes": [
                    {
                        "move": 15,
                        "tag": "포석 균형",
                        "severity": "key",
                        "heading": "초반 15수 방향 선택과 세력 균형",
                        "body": "15수까지는 서로의 진영을 견제하며 자연스럽게 포석을 짰습니다. 대국 전체의 첫 기준점이 되는 장면입니다.",
                    },
                    {
                        "move": 27,
                        "tag": "초반 핵심",
                        "severity": "key",
                        "heading": "27수 전후의 정밀 탐색 구간",
                        "body": "KataGo 2-pass 분석에서 27~28수는 초반부터 1,000 visits 이상을 투입한 핵심 분기점입니다.",
                    },
                ],
                "ref_diagrams": [
                    {
                        "label": "참고도 1 · 초반 AI 추천 진행",
                        "base_move": 26,
                        "pv": [["B", "R17"], ["W", "Q17"], ["B", "R16"], ["W", "R15"], ["B", "Q15"]],
                        "actual_gtp": "P17",
                        "crop": "auto",
                        "caption": "실전과 달리 흑 1로 먼저 귀의 실리를 압박하는 AI 변화도 예시입니다.",
                    }
                ],
            },
            {
                "chapter_num": 2,
                "start_move": 31,
                "end_move": 60,
                "title": "제2보 · 우변 첫 승부처 (41수)",
                "phase_tag": "EARLY MIDDLE · 초반 중반",
                "summary": "41수 우변 진행에서 흑의 승률이 7.4%p 하락하며 백이 초반 주도권을 잡기 시작한 구간입니다.",
                "board_markers": [],
                "notes": [
                    {
                        "move": 41,
                        "tag": "핵심 실수 · -7.4%p",
                        "severity": "mistake",
                        "heading": "실전 41수 대신 상변 S17을 선점했다면",
                        "body": "실전 41수는 우변 모양을 키우려 했지만, AI는 S17로 상변 흑의 근거를 먼저 다져 두는 방향을 최선으로 추천했습니다. 41수의 손실 이후 백이 상변과 중앙을 유연하게 연결했습니다.",
                    },
                    {
                        "move": 46,
                        "tag": "중요 진행",
                        "severity": "key",
                        "heading": "46수 전후의 세력 대결",
                        "body": "우변 절충 직후 45~46수는 중앙 두터움을 둘러싼 두 번째 정밀 탐색 구간입니다.",
                    },
                ],
                "ref_diagrams": [
                    {
                        "label": "참고도 1 · 41수 AI 최선 (S17)",
                        "base_move": 40,
                        "pv": [["B", "S17"], ["W", "L15"], ["B", "R18"], ["W", "Q17"]],
                        "actual_gtp": "R13",
                        "crop": "auto",
                        "caption": "흑 1(S17)로 먼저 귀와 상변을 단단히 지키면 형세를 팽팽하게 유지할 수 있었습니다.",
                    },
                    {
                        "label": "참고도 2 · 41수 실전 대비",
                        "base_move": 40,
                        "pv": [["B", "R13"], ["W", "S17"], ["B", "Q17"]],
                        "actual_gtp": "R13",
                        "crop": "auto",
                        "caption": "실전처럼 우변을 먼저 두면 백에게 상변 요처를 내줄 여지가 생깁니다.",
                    },
                ],
            },
        ],
        "closing_habits": [
            {"title": "큰 자리 우선 확인", "detail": "부분 전투에 들어가기 전 네 귀의 뒷맛과 큰 자리를 먼저 3초간 스캔하세요."},
            {"title": "실수 직후 흐름 복기", "detail": "5%p 이상 떨어진 장면은 앞선 2~3수까지 거슬러 올라가 방향 착오를 점검하세요."},
            {"title": "참고도 손으로 놓아보기", "detail": "눈으로만 보지 말고 참고도 1~4수만이라도 실제 돌이나 보드로 놓아보면 감각이 빨라집니다."},
        ],
    }

    out_dir = Path("/tmp/gofellow_review_pdf_selftest")
    out_dir.mkdir(parents=True, exist_ok=True)
    review_path = out_dir / "mock_review.json"
    html_path = out_dir / "selftest.html"
    pdf_path = out_dir / "selftest.pdf"
    review_path.write_text(json.dumps(mock_review, ensure_ascii=False, indent=2), encoding="utf-8")

    sgf_text, _ = read_sgf_text(sgf_path)
    sgf_data = parse_sgf_main_branch(sgf_text)
    katago = json.loads(katago_path.read_text(encoding="utf-8"))
    doc = build_html_document(sgf_data, katago, mock_review, DEFAULT_MASTHEAD)
    html_path.write_text(doc, encoding="utf-8")
    render_pdf_with_chrome(html_path, pdf_path)

    print(f"SELF-TEST PASS: HTML={html_path} ({html_path.stat().st_size:,} bytes), PDF={pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    return 0


# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build Go Fellow Custom AI Game Review PDF")
    parser.add_argument("--sgf", type=Path, help="Input SGF file")
    parser.add_argument("--katago", type=Path, help="Input katago_analysis.json file")
    parser.add_argument("--review", type=Path, help="Input review_content.json file")
    parser.add_argument("--out", type=Path, help="Output PDF path")
    parser.add_argument("--html-out", type=Path, default=None, help="Optional debug HTML output path")
    parser.add_argument("--masthead", type=Path, default=DEFAULT_MASTHEAD, help="Masthead 4:1 image path")
    parser.add_argument("--chrome", type=str, default=DEFAULT_CHROME, help="Google Chrome binary path")
    parser.add_argument("--client", type=str, choices=["black", "white", "b", "w"], default=None, help="Client perspective color (black|white)")
    parser.add_argument("--black-rank", type=str, default=None, help="Override Black player rank badge (e.g. '2단' or '2d')")
    parser.add_argument("--white-rank", type=str, default=None, help="Override White player rank badge (e.g. '2단' or '2d')")
    parser.add_argument("--self-test", action="store_true", help="Run built-in Issue 4 self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not (args.sgf and args.katago and args.review and args.out):
        parser.error("Arguments --sgf, --katago, --review, and --out are required (or pass --self-test).")

    sgf_text, enc = read_sgf_text(args.sgf)
    sgf_data = parse_sgf_main_branch(sgf_text)
    katago = json.loads(args.katago.read_text(encoding="utf-8"))
    review = json.loads(args.review.read_text(encoding="utf-8"))

    doc = build_html_document(
        sgf_data,
        katago,
        review,
        args.masthead,
        client_color_override=args.client,
        black_rank_override=args.black_rank,
        white_rank_override=args.white_rank,
    )

    tmp_html_path: Optional[Path] = None
    try:
        if args.html_out:
            args.html_out.parent.mkdir(parents=True, exist_ok=True)
            args.html_out.write_text(doc, encoding="utf-8")
            html_path = args.html_out
        else:
            fd, tmp_name = tempfile.mkstemp(prefix="gofellow_review_", suffix=".html")
            tmp_html_path = Path(tmp_name)
            with open(fd, "w", encoding="utf-8") as fh:
                fh.write(doc)
            html_path = tmp_html_path

        render_pdf_with_chrome(html_path, args.out, chrome_bin=args.chrome)
        print(
            f"OK: Generated {args.out} ({args.out.stat().st_size:,} bytes) "
            f"[sgf={args.sgf.name}, enc={enc}, moves={len(sgf_data['moves'])}, "
            f"chapters={len(review.get('chapters', []))}]"
        )
    finally:
        if tmp_html_path and tmp_html_path.exists():
            try:
                tmp_html_path.unlink()
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
