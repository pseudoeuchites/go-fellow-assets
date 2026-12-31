#!/usr/bin/env python3
"""Go Fellow 9:16 Vertical Promo Reel Generator (v3.1 — Warm Hanji Sumi-e).

Zero third-party Python dependencies (pure Python 3 stdlib + ffmpeg + headless Chrome).
Features:
  - Locked 4:1 sumi-e masthead banner (data-URI JPEG, multiply-blended) at y=120..390 across every frame
  - Strict v3.1 Warm Hanji Sumi-e palette (#F2ECE0, #FBF8F1, #171614, #4A4945, #76746E, #D5CEBE, #DFD8C8, single seal #A83226)
  - Real Go rules engine (`simulate_board`) with flood-fill liberties & capture removal
  - Template A (`quiz`, v3.1 30–40s): Hook + countdown → trap with vermilion badge → clean reset → solution with solid-ink badge + 2s hold → Hanji CTA
  - Template B (`comic`, 17.0s): 4-panel Ken Burns (2x supersampled) + smoothleft xfade -> Hanji CTA + 5-PNG carousel
  - KaTrain MIT studio WAV stone & capture sounds synced to exact computed transition offsets
  - Built-in QA assertions (no coordinate tokens, codec/resolution/fps/audio/duration checks)

Examples:
  python3 tools/build_promo_reel.py quiz \
    --html 샘플/서브스택/데일리-제3호/tsumego-issue-03.html \
    --trap-key trap2 \
    --kicker "DAILY TSUMEGO · ISSUE 03" \
    --hook "Black to kill — can you find the vital point?" \
    --trap-intro "Watch what happens if Black tries to push early..." \
    --reveal-text "White cuts straight back and wins the race." \
    --out scratch/reel_quiz_v2.mp4

  python3 tools/build_promo_reel.py comic \
    --image 샘플/서브스택/데일리-제3호/issue-03-comic-4panel-en.jpg \
    --out scratch/reel_comic_v2.mp4 \
    --carousel-dir scratch/carousel
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
SOUNDS_DIR = ROOT / "assets" / "sounds"
DEFAULT_MASTHEAD = ROOT / "샘플" / "서브스택" / "데일리-제3호" / "masthead_banner_4x1.jpg"
DEFAULT_COMIC_EN = ROOT / "샘플" / "서브스택" / "데일리-제3호" / "issue-03-comic-4panel-en.jpg"

FFMPEG = shutil.which("ffmpeg") or "/usr/local/bin/ffmpeg"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

FONT_SERIF_BOLD = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
FONT_SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
FONT_SANS_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_SANS = "/System/Library/Fonts/Supplemental/Arial.ttf"

# Strict Sumi-e Monochrome Palette on authentic warm Hanji cream (+ ONE restrained vermilion stamp red for wrong-answer / trap elements ONLY)
C_CANVAS = "#F2ECE0"
C_CARD = "#FBF8F1"
C_INK = "#171614"
C_CHARCOAL = "#4A4945"
C_STONE_GRAY = "#76746E"
C_HAIRLINE = "#D5CEBE"
C_TRACK = "#DFD8C8"
C_SHADOW = "rgba(58,50,41,0.14)"
C_VERMILION = "#A83226"
C_BADGE_TEXT = "#FAF7F0"

DEFAULT_TTS_VOICE = "en-US-AndrewNeural"
DEFAULT_TTS_RATE = "-4%"

W, H = 1080, 1920
FPS = 30
ALL_COLS = "ABCDEFGHJKLMNOPQRST"

COORD_TOKEN_RE = re.compile(r"\b[A-T](?:1[0-9]|[1-9])\b")


def normalize_punct(text: str) -> str:
    """Ensure editorial Unicode punctuation."""
    return (
        text.replace("->", "→")
        .replace("...", "…")
        .replace("'", "’")
    )


def assert_no_coords(label: str, text: str) -> None:
    hits = COORD_TOKEN_RE.findall(text or "")
    if hits:
        raise ValueError(
            f"QA FAIL: Coordinate token(s) {hits} found in --{label}: {text!r}. "
            "Reel copy must not read or display board coordinates."
        )


def load_data_uri(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Asset not found: {path}")
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def run_cmd(cmd: Sequence[str], label: str) -> subprocess.CompletedProcess:
    res = subprocess.run(list(cmd), capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"{label} failed (rc={res.returncode}):\n"
            f"CMD: {' '.join(cmd)}\nSTDERR:\n{res.stderr}"
        )
    return res


def run_ffmpeg(args: Sequence[str]) -> None:
    if not os.path.exists(FFMPEG):
        raise FileNotFoundError(f"ffmpeg not found at {FFMPEG}")
    run_cmd([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *args], "ffmpeg")


def render_html_to_png(
    html_content: str,
    out_png: Path,
    tmp_dir: Path,
    size: Tuple[int, int] = (W, H),
    user_data_dir: Optional[str] = None,
) -> Path:
    if not os.path.exists(CHROME):
        raise FileNotFoundError(f"Google Chrome not found at {CHROME}")
    html_path = tmp_dir / f"{out_png.stem}.html"
    html_path.write_text(html_content, encoding="utf-8")
    w, h = size
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
    ]
    if user_data_dir:
        cmd.append(f"--user-data-dir={user_data_dir}")
    cmd.extend([
        f"--window-size={w},{h}",
        f"--screenshot={out_png}",
        html_path.resolve().as_uri(),
    ])
    run_cmd(cmd, f"chrome({out_png.name})")
    if not out_png.exists() or out_png.stat().st_size < 1024:
        raise RuntimeError(f"Chrome screenshot failed or empty: {out_png}")
    return out_png


def font_face_css() -> str:
    return f"""
    @font-face {{
      font-family: 'GFSerif';
      src: url('{Path(FONT_SERIF).as_uri()}') format('truetype');
      font-weight: 400;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'GFSerif';
      src: url('{Path(FONT_SERIF_BOLD).as_uri()}') format('truetype');
      font-weight: 700;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'GFSans';
      src: url('{Path(FONT_SANS).as_uri()}') format('truetype');
      font-weight: 400;
      font-style: normal;
    }}
    @font-face {{
      font-family: 'GFSans';
      src: url('{Path(FONT_SANS_BOLD).as_uri()}') format('truetype');
      font-weight: 700;
      font-style: normal;
    }}
    """


def base_page_shell(masthead_uri: str, inner_html: str, width: int = W, height: int = H, extra_css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  {font_face_css()}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: {C_CANVAS};
    color: {C_INK};
    font-family: 'GFSerif', Georgia, serif;
    -webkit-font-smoothing: antialiased;
  }}
  .page {{
    position: relative;
    width: {width}px;
    height: {height}px;
    background: {C_CANVAS};
    overflow: hidden;
  }}
  .masthead-wrap {{
    position: absolute;
    left: 0;
    top: 120px;
    width: 1080px;
    height: 270px;
    overflow: hidden;
    background: {C_CANVAS};
  }}
  .masthead-wrap img {{
    display: block;
    width: 1080px;
    height: 270px;
    object-fit: cover;
    mix-blend-mode: multiply;
    filter: brightness(1.04) contrast(1.05);
  }}
  .masthead-rule {{
    position: absolute;
    left: 220px;
    top: 396px;
    width: 640px;
    height: 0;
    border-top: 1px solid {C_HAIRLINE};
  }}
  {extra_css}
</style>
</head>
<body>
  <div class="page">
    <div class="masthead-wrap">
      <img src="{masthead_uri}" alt="Go Fellow">
    </div>
    <div class="masthead-rule"></div>
    {inner_html}
  </div>
</body>
</html>"""


def build_cta_html(
    masthead_uri: str,
    kicker: str,
    headline_line1: str,
    headline_line2: str,
    subcopy: str,
    button_text: str,
    footer_text: str,
) -> str:
    inner = f"""
    <div style="
      position:absolute; left:110px; top:548px; width:860px; height:900px;
      background:{C_CARD};
      border:2px solid {C_INK};
      box-shadow:0 20px 48px {C_SHADOW}, 0 4px 12px rgba(23,22,20,0.08);
      display:flex; flex-direction:column; align-items:center; justify-content:center;
      padding:72px 68px; text-align:center;
    ">
      <div style="
        position:absolute; left:8px; top:8px; right:8px; bottom:8px;
        border:1px solid {C_HAIRLINE}; pointer-events:none;
      "></div>
      <div style="
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:21px;
        letter-spacing:0.22em; color:{C_STONE_GRAY}; text-transform:uppercase;
        margin-bottom:28px;
      ">{html.escape(kicker)}</div>
      <div style="width:64px; height:2px; background:{C_INK}; margin-bottom:46px;"></div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:62px;
        line-height:1.18; color:{C_INK}; letter-spacing:-0.01em; margin-bottom:34px;
      ">{html.escape(headline_line1)}<br>{html.escape(headline_line2)}</div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-size:26px; line-height:1.5;
        color:{C_CHARCOAL}; max-width:620px; margin-bottom:64px;
      ">{html.escape(subcopy)}</div>
      <div style="
        background:{C_INK}; color:{C_CARD};
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:29px;
        letter-spacing:0.04em; padding:26px 54px;
      ">{html.escape(button_text)}</div>
      <div style="
        position:absolute; left:40px; right:40px; bottom:56px;
        font-family:'GFSans', Arial, sans-serif; font-size:20px;
        letter-spacing:0.04em; color:{C_STONE_GRAY};
      ">{html.escape(footer_text)}</div>
    </div>
    """
    return base_page_shell(masthead_uri, inner)


# ---------------------------------------------------------------------------
# Go Rules Engine & Board SVG Renderer
# ---------------------------------------------------------------------------

def gtp_to_xy(gtp: str) -> Tuple[int, int]:
    gtp = gtp.strip().upper()
    if len(gtp) < 2 or gtp[0] not in ALL_COLS:
        raise ValueError(f"Invalid GTP coordinate: {gtp!r}")
    x = ALL_COLS.index(gtp[0])
    row = int(gtp[1:])
    if not (1 <= row <= 19):
        raise ValueError(f"Invalid GTP row: {gtp!r}")
    return x, 19 - row


def parse_move_list(raw: str) -> List[Tuple[str, str]]:
    """Parse 'B:Q13,W:Q15,B:S16,W:S14' into [('B', 'Q13'), ...]."""
    out: List[Tuple[str, str]] = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" not in part:
            raise ValueError(f"Move must be 'C:COORD', got {part!r}")
        c, gtp = part.split(":", 1)
        c = c.strip().upper()
        if c not in ("B", "W"):
            raise ValueError(f"Invalid color {c!r} in {part!r}")
        out.append((c, gtp.strip().upper()))
    return out


def parse_markers(raw: str) -> Dict[str, str]:
    """Parse 'A:Q15,B:Q14' into {'Q15': 'A', 'Q14': 'B'}."""
    out: Dict[str, str] = {}
    if not raw:
        return out
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" not in part:
            raise ValueError(f"Marker must be 'LABEL:COORD', got {part!r}")
        label, gtp = part.split(":", 1)
        out[gtp.strip().upper()] = label.strip()
    return out


def parse_crop(raw: str) -> Tuple[int, int, int, int]:
    """Parse 'L..T,19..10' or '10..18,19..10' into (min_c, max_c, min_r, max_r) where r is 1..19."""
    col_part, row_part = [p.strip() for p in raw.split(",", 1)]
    c1_s, c2_s = [p.strip().upper() for p in col_part.split("..", 1)]
    r1_s, r2_s = [p.strip() for p in row_part.split("..", 1)]
    min_c = ALL_COLS.index(c1_s) if c1_s in ALL_COLS else int(c1_s)
    max_c = ALL_COLS.index(c2_s) if c2_s in ALL_COLS else int(c2_s)
    r1, r2 = int(r1_s), int(r2_s)
    return min(min_c, max_c), max(min_c, max_c), min(r1, r2), max(r1, r2)


def simulate_board(
    init_b: Sequence[str],
    init_w: Sequence[str],
    moves: Sequence[Tuple[str, str]],
) -> Tuple[List[List[int]], List[List[int]], int]:
    """Simulate a 19x19 Go board with flood-fill liberty counting and capture removal.

    Returns (board, move_nums, captured_count_on_last_move).
    """
    board = [[0] * 19 for _ in range(19)]
    mnums = [[0] * 19 for _ in range(19)]
    for s in init_b:
        x, y = gtp_to_xy(s)
        board[y][x] = 1
    for s in init_w:
        x, y = gtp_to_xy(s)
        board[y][x] = 2

    def neighbors(x: int, y: int) -> List[Tuple[int, int]]:
        res = []
        if x > 0:
            res.append((x - 1, y))
        if x < 18:
            res.append((x + 1, y))
        if y > 0:
            res.append((x, y - 1))
        if y < 18:
            res.append((x, y + 1))
        return res

    def group_and_libs(sx: int, sy: int) -> Tuple[List[Tuple[int, int]], int]:
        col = board[sy][sx]
        stack = [(sx, sy)]
        vis = {(sx, sy)}
        grp = [(sx, sy)]
        libs = set()
        while stack:
            cx, cy = stack.pop()
            for nx, ny in neighbors(cx, cy):
                v = board[ny][nx]
                if v == 0:
                    libs.add((nx, ny))
                elif v == col and (nx, ny) not in vis:
                    vis.add((nx, ny))
                    grp.append((nx, ny))
                    stack.append((nx, ny))
        return grp, len(libs)

    last_captured = 0
    for idx, (c, gtp) in enumerate(moves, start=1):
        x, y = gtp_to_xy(gtp)
        col = 1 if c == "B" else 2
        opp = 2 if col == 1 else 1
        board[y][x] = col
        mnums[y][x] = idx
        cap = 0
        for nx, ny in neighbors(x, y):
            if board[ny][nx] == opp:
                grp, libs = group_and_libs(nx, ny)
                if libs == 0:
                    cap += len(grp)
                    for gx, gy in grp:
                        board[gy][gx] = 0
                        mnums[gy][gx] = 0
        # Handle suicide check just in case
        own_grp, own_libs = group_and_libs(x, y)
        if own_libs == 0:
            for gx, gy in own_grp:
                board[gy][gx] = 0
                mnums[gy][gx] = 0
        if idx == len(moves):
            last_captured = cap

    return board, mnums, last_captured


def parse_tsumego_html(html_path: Path, trap_key: str) -> Tuple[List[str], List[str], Tuple[int, int, int, int], List[Tuple[str, str]]]:
    text = html_path.read_text(encoding="utf-8")

    m_b = re.search(r"const\s+INIT_B\s*=\s*(\[[^\]]+\])", text)
    m_w = re.search(r"const\s+INIT_W\s*=\s*(\[[^\]]+\])", text)
    if not m_b or not m_w:
        raise RuntimeError(f"Could not find INIT_B / INIT_W in {html_path}")
    init_b = json.loads(m_b.group(1))
    init_w = json.loads(m_w.group(1))

    m_c1 = re.search(r"const\s+MIN_C\s*=\s*(\d+)\s*,\s*MAX_C\s*=\s*(\d+)", text)
    m_r1 = re.search(r"const\s+MIN_R\s*=\s*(\d+)\s*,\s*MAX_R\s*=\s*(\d+)", text)
    if not m_c1 or not m_r1:
        raise RuntimeError(f"Could not find MIN_C/MAX_C/MIN_R/MAX_R in {html_path}")
    crop = (int(m_c1.group(1)), int(m_c1.group(2)), int(m_r1.group(1)), int(m_r1.group(2)))

    # Parse specified trap_key from VARIATIONS block
    pat = rf"\b{re.escape(trap_key)}\s*:\s*\{{\s*moves\s*:\s*\[([^\]]+)\]"
    m_var = re.search(pat, text, re.DOTALL)
    if not m_var:
        raise RuntimeError(f"Could not find variation '{trap_key}' in {html_path}")
    mv_block = m_var.group(1)
    pairs = re.findall(r'c\s*:\s*"([BW])"\s*,\s*gtp\s*:\s*"([A-T]\d+)"', mv_block)
    if not pairs:
        raise RuntimeError(f"No moves parsed for variation '{trap_key}' in {html_path}")

    return init_b, init_w, crop, pairs


def get_kaya_svg_defs() -> str:
    """Exact kaya-wood + 3D stone SVG <defs> copied from tsumego-issue-03.html."""
    return """<defs>
    <linearGradient id="kayaBase" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#E4C184"/>
      <stop offset="32%" stop-color="#DCBA79"/>
      <stop offset="68%" stop-color="#DFBC7C"/>
      <stop offset="100%" stop-color="#D1A45E"/>
    </linearGradient>
    <filter id="kayaGrain" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.16 0.009" numOctaves="4" seed="7" result="noise"/>
      <feColorMatrix type="matrix" in="noise" values="
        0 0 0 0 0.56
        0 0 0 0 0.36
        0 0 0 0 0.14
        0 0 0 0.18 0" result="grain"/>
      <feComposite operator="over" in="grain" in2="SourceGraphic"/>
    </filter>
    <radialGradient id="blackStone" cx="32%" cy="28%" r="72%" fx="30%" fy="26%">
      <stop offset="0%" stop-color="#5C5954"/>
      <stop offset="22%" stop-color="#2D2B28"/>
      <stop offset="68%" stop-color="#141312"/>
      <stop offset="100%" stop-color="#050504"/>
    </radialGradient>
    <radialGradient id="whiteStone" cx="33%" cy="28%" r="72%" fx="30%" fy="26%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="48%" stop-color="#F6F2E9"/>
      <stop offset="82%" stop-color="#DFD7C8"/>
      <stop offset="100%" stop-color="#BFB5A2"/>
    </radialGradient>
    <filter id="stoneShadow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="1.8" dy="2.6" stdDeviation="2.0" flood-color="#2A1C0A" flood-opacity="0.38"/>
    </filter>
    <linearGradient id="boardRim" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#E7C992" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#9A6D30" stop-opacity="0.45"/>
    </linearGradient>
  </defs>"""


def render_board_svg(
    board: List[List[int]],
    mnums: List[List[int]],
    crop: Tuple[int, int, int, int],
    last_move_num: int = 0,
    markers: Optional[Dict[str, str]] = None,
    bw: int = 820,
    bh: int = 868,
    last_move_ring_color: Optional[str] = None,
) -> str:
    min_c, max_c, min_r, max_r = crop
    n_cols = max_c - min_c + 1
    n_rows = max_r - min_r + 1

    # Symmetric margins with hanging grid lines on non-edge borders (NO coordinate labels!)
    # Scale padding proportionally with board width so edge stones always stay comfortably inside the frame.
    pad_open = max(68.0, bw * 0.11)
    pad_edge = max(58.0, bw * 0.088)
    pad_left = pad_open if min_c > 0 else pad_edge
    pad_right = pad_edge if max_c == 18 else pad_open
    pad_top = pad_edge if max_r == 19 else pad_open
    pad_bot = pad_open if min_r > 1 else pad_edge

    avail_w = bw - pad_left - pad_right
    avail_h = bh - pad_top - pad_bot
    step_x = avail_w / max(1, n_cols - 1)
    step_y = avail_h / max(1, n_rows - 1)
    step = min(step_x, step_y)

    grid_w = step * (n_cols - 1)
    grid_h = step * (n_rows - 1)
    gx0 = pad_left + (avail_w - grid_w) / 2.0
    gy0 = pad_top + (avail_h - grid_h) / 2.0
    gx_max = gx0 + grid_w
    gy_max = gy0 + grid_h
    hang = step * 0.44

    parts = [f'<svg width="{bw}" height="{bh}" viewBox="0 0 {bw} {bh}" xmlns="http://www.w3.org/2000/svg">']
    parts.append(get_kaya_svg_defs())

    # Kaya wood surface + subtle bevel rim
    parts.append(f'<rect width="{bw}" height="{bh}" fill="url(#kayaBase)"/>')
    parts.append(f'<rect width="{bw}" height="{bh}" fill="url(#kayaBase)" filter="url(#kayaGrain)" opacity="0.92"/>')
    parts.append(f'<rect x="2" y="2" width="{bw - 4}" height="{bh - 4}" fill="none" stroke="url(#boardRim)" stroke-width="4"/>')

    # Grid lines (edges thick, hanging lines on open crop sides)
    y_start = gy0 if max_r == 19 else gy0 - hang
    y_end = gy_max if min_r == 1 else gy_max + hang
    x_start = gx0 if min_c == 0 else gx0 - hang
    x_end = gx_max if max_c == 18 else gx_max + hang

    for i in range(n_cols):
        x = gx0 + i * step
        c_idx = min_c + i
        is_edge = (c_idx == 0 or c_idx == 18)
        parts.append(
            f'<line x1="{x:.2f}" y1="{y_start:.2f}" x2="{x:.2f}" y2="{y_end:.2f}" '
            f'stroke="#3C2B17" stroke-width="{3.2 if is_edge else 1.65}"/>'
        )
    for j in range(n_rows):
        y = gy0 + j * step
        r_num = max_r - j
        is_edge = (r_num == 1 or r_num == 19)
        parts.append(
            f'<line x1="{x_start:.2f}" y1="{y:.2f}" x2="{x_end:.2f}" y2="{y:.2f}" '
            f'stroke="#3C2B17" stroke-width="{3.2 if is_edge else 1.65}"/>'
        )

    # Star points (hoshi) within crop (e.g. Q16, Q10 for top-right)
    for sx in (3, 9, 15):
        for sy in (3, 9, 15):
            r_num = 19 - sy
            if min_c <= sx <= max_c and min_r <= r_num <= max_r:
                i = sx - min_c
                j = max_r - r_num
                parts.append(
                    f'<circle cx="{gx0 + i * step:.2f}" cy="{gy0 + j * step:.2f}" r="{max(4.5, step * 0.072):.2f}" fill="#2A1D0E"/>'
                )

    r = step * 0.455
    markers = markers or {}

    # Optional empty-intersection markers (for future Next Move quizzes)
    for gtp, label in markers.items():
        mx, my = gtp_to_xy(gtp)
        r_num = 19 - my
        if min_c <= mx <= max_c and min_r <= r_num <= max_r and board[my][mx] == 0:
            i = mx - min_c
            j = max_r - r_num
            cx, cy = gx0 + i * step, gy0 + j * step
            parts.append(
                f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.62:.2f}" '
                f'fill="{C_CANVAS}" fill-opacity="0.92" stroke="{C_INK}" stroke-width="2.4"/>'
            )
            parts.append(
                f'<text x="{cx:.2f}" y="{cy + step * 0.12:.2f}" text-anchor="middle" '
                f'font-family="GFSans, Arial, sans-serif" font-weight="700" font-size="{step * 0.34:.1f}" '
                f'fill="{C_INK}">{html.escape(label)}</text>'
            )

    # 3D Stones with strict monochrome markings
    for j in range(n_rows):
        for i in range(n_cols):
            bx = min_c + i
            r_num = max_r - j
            by = 19 - r_num
            col = board[by][bx]
            if not col:
                continue
            cx = gx0 + i * step
            cy = gy0 + j * step
            mn = mnums[by][bx]
            is_last = (mn > 0 and mn == last_move_num)

            # Outer halo on latest placed move (vermilion stamp ring for trap refutation, charcoal for normal)
            if is_last:
                if last_move_ring_color:
                    parts.append(
                        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r + 5.8:.2f}" '
                        f'fill="none" stroke="{last_move_ring_color}" stroke-width="5.2" stroke-opacity="0.92"/>'
                    )
                else:
                    parts.append(
                        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r + 5.2:.2f}" '
                        f'fill="none" stroke="rgba(23,22,20,0.42)" stroke-width="5.0"/>'
                    )

            parts.append('<g filter="url(#stoneShadow)">')
            fill = "url(#blackStone)" if col == 1 else "url(#whiteStone)"
            stroke = "#0A0908" if col == 1 else "#9E927E"
            sw = 0.8 if col == 1 else 1.1
            parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
            if col == 1:
                parts.append(
                    f'<ellipse cx="{cx - r * 0.30:.2f}" cy="{cy - r * 0.32:.2f}" '
                    f'rx="{r * 0.22:.2f}" ry="{r * 0.13:.2f}" '
                    f'transform="rotate(-32 {cx - r * 0.30:.2f} {cy - r * 0.32:.2f})" '
                    f'fill="rgba(255,255,255,0.22)"/>'
                )
            else:
                parts.append(
                    f'<ellipse cx="{cx - r * 0.28:.2f}" cy="{cy - r * 0.30:.2f}" '
                    f'rx="{r * 0.20:.2f}" ry="{r * 0.11:.2f}" '
                    f'transform="rotate(-32 {cx - r * 0.28:.2f} {cy - r * 0.30:.2f})" '
                    f'fill="rgba(255,255,255,0.72)"/>'
                )
            parts.append("</g>")

            if mn > 0:
                if is_last:
                    if last_move_ring_color:
                        ring_col = last_move_ring_color
                    else:
                        ring_col = "#FFFFFF" if col == 1 else C_INK
                    parts.append(
                        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r - 4.0:.2f}" '
                        f'fill="none" stroke="{ring_col}" stroke-width="2.6" stroke-opacity="0.96"/>'
                    )
                txt_col = "#FFFFFF" if col == 1 else C_INK
                parts.append(
                    f'<text x="{cx:.2f}" y="{cy + step * 0.125:.2f}" text-anchor="middle" '
                    f'font-family="GFSans, Arial, sans-serif" font-weight="700" '
                    f'font-size="{step * 0.34:.1f}" fill="{txt_col}">{mn}</text>'
                )

    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# QA Verification (uses ffmpeg -i since ffprobe may not be installed)
# ---------------------------------------------------------------------------

def verify_mp4(path: Path, min_dur: float = 15.5, max_dur: float = 19.0) -> Dict[str, str]:
    if not path.exists():
        raise AssertionError(f"QA FAIL: Output file missing: {path}")
    size = path.stat().st_size
    if size <= 200 * 1024:
        raise AssertionError(f"QA FAIL: Output file too small ({size} bytes): {path}")

    res = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    info = (res.stdout or "") + "\n" + (res.stderr or "")

    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", info)
    if not m_dur:
        raise AssertionError(f"QA FAIL: Could not parse duration from ffmpeg -i:\n{info}")
    dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    if not (min_dur <= dur <= max_dur):
        raise AssertionError(f"QA FAIL: Duration {dur:.2f}s outside [{min_dur}, {max_dur}]")

    if "1080x1920" not in info:
        raise AssertionError(f"QA FAIL: Expected 1080x1920 resolution:\n{info}")
    if "yuv420p" not in info:
        raise AssertionError(f"QA FAIL: Expected yuv420p pixel format:\n{info}")
    if not re.search(r"\b30(\.0+)?\s*fps\b", info):
        raise AssertionError(f"QA FAIL: Expected 30 fps:\n{info}")
    if not re.search(r"Audio:\s*aac.*44100\s*Hz", info):
        raise AssertionError(f"QA FAIL: Expected AAC 44100 Hz audio:\n{info}")

    return {
        "file": str(path),
        "size_bytes": str(size),
        "duration_s": f"{dur:.2f}",
        "video": "h264 / yuv420p / 1080x1920 / 30fps",
        "audio": "aac / 44100Hz",
    }


def build_audio_mix_args(events: Sequence[Tuple[str, float, float]], total_dur: float) -> Tuple[List[str], str, List[str]]:
    """Build ffmpeg input args and filter_complex audio chain for exact WAV triggers.

    events: list of (wav_filename, start_sec, volume)
    """
    inputs: List[str] = []
    chains: List[str] = []
    labels: List[str] = []

    for i, (wav_name, start_s, vol) in enumerate(events):
        wav_path = SOUNDS_DIR / wav_name
        if not wav_path.exists():
            raise FileNotFoundError(f"Sound file missing: {wav_path}")
        inputs.extend(["-i", str(wav_path)])
        delay_ms = max(0, int(round(start_s * 1000)))
        lbl = f"a{i}"
        chains.append(
            f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.3f},adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        labels.append(f"[{lbl}]")

    # Add quiet silent bed of exact total_dur so audio track spans full video cleanly
    bed_idx = len(events)
    inputs.extend(["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=44100:cl=stereo"])
    labels.append(f"[{bed_idx}:a]")

    chains.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95,atrim=0:{total_dur:.3f}[aout]"
    )
    return inputs, ";".join(chains), ["-map", "[aout]"]


def build_v3_quiz_frame_html(
    masthead_uri: str,
    kicker: str,
    kicker_style: str,
    headline: str,
    board_svg: str,
    subtitle: str,
    board_badge_html: str = "",
    show_countdown_base: bool = False,
) -> str:
    """Render a v3 Complete-Explanation Tsumego frame with IG/Threads safe zones.

    Safe zone layout (1080x1920):
      - Masthead: y=120..390 (locked 4:1 sumi-e banner)
      - Kicker pill: y=412..452
      - Headline: y=458..532
      - Board frame: x=165..915 (750px wide), y=546..1340 (794px tall) -> clear of right icon rail & lower third
      - Lower-third subtitle: x=72..920 (848px wide), y=1378..1575 (strictly above y=1620 dead zone)
    """
    if kicker_style == "trap":
        pill_css = (
            f"background:{C_VERMILION}; color:{C_BADGE_TEXT}; border:2px solid {C_VERMILION};"
        )
    elif kicker_style == "solution":
        pill_css = (
            f"background:{C_INK}; color:{C_BADGE_TEXT}; border:2px solid {C_INK};"
        )
    else:
        pill_css = (
            f"background:{C_CARD}; color:{C_CHARCOAL}; border:1.5px solid {C_HAIRLINE};"
        )

    cd_html = ""
    if show_countdown_base:
        # Centered on x=540 within lower third (y=1504..1560), safely inside IG/Threads safe zones
        cd_html = f"""
        <div style="
          position:absolute; left:240px; top:1502px; width:58px; height:58px;
          background:{C_INK}; border-radius:4px;
          box-shadow:0 4px 12px rgba(23,22,20,0.16);
        "></div>
        <div style="
          position:absolute; left:320px; top:1525px; width:520px; height:12px;
          background:{C_TRACK};
        "></div>
        """

    sub_top = "1370px" if show_countdown_base else "1396px"
    inner = f"""
    <div style="
      position:absolute; left:72px; top:416px; width:936px; height:40px;
      display:flex; align-items:center; justify-content:center;
    ">
      <div style="
        display:inline-flex; align-items:center; justify-content:center;
        padding:7px 22px; border-radius:999px;
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:19px;
        letter-spacing:0.18em; text-transform:uppercase;
        {pill_css}
      ">{html.escape(kicker)}</div>
    </div>
    <div style="
      position:absolute; left:72px; top:468px; width:936px; height:60px;
      display:flex; align-items:center; justify-content:center; text-align:center;
      font-family:'GFSerif', Georgia, serif; font-weight:400; font-size:33px;
      line-height:1.18; letter-spacing:0.00em; color:{C_CHARCOAL};
    ">{html.escape(headline)}</div>
    <div style="
      position:absolute; left:165px; top:544px; width:750px; height:794px;
      border:1.5px solid #3A3229;
      box-shadow:0 20px 46px rgba(58,50,41,0.18), 0 4px 12px rgba(58,50,41,0.10);
      background:#D1A45E; overflow:hidden;
    ">
      {board_svg}
      {board_badge_html}
    </div>
    <div style="
      position:absolute; left:140px; top:{sub_top}; width:780px; min-height:112px;
      display:flex; align-items:center; justify-content:center; text-align:center;
      padding:0 8px;
      font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:40px;
      line-height:1.32; letter-spacing:-0.01em; color:{C_INK};
      text-wrap:balance;
    ">{html.escape(subtitle)}</div>
    {cd_html}
    """
    return base_page_shell(masthead_uri, inner)


def board_outcome_badge_html(text: str, kind: str) -> str:
    """High-impact pill badge (~1.3x scale) overlaid on the lower empty area of the board."""
    if kind == "trap":
        style = (
            f"background:{C_VERMILION}; color:{C_BADGE_TEXT}; border:2px solid {C_BADGE_TEXT};"
            f"box-shadow:0 10px 26px rgba(23,22,20,0.28);"
        )
    else:
        style = (
            f"background:{C_INK}; color:{C_BADGE_TEXT}; border:2px solid {C_BADGE_TEXT};"
            f"box-shadow:0 10px 26px rgba(23,22,20,0.28);"
        )
    # Render leading glyph (× or ✓) slightly bolder/larger for crisp visual punch
    stripped = text.strip()
    if stripped and stripped[0] in ("×", "✓"):
        glyph = html.escape(stripped[0])
        rest = html.escape(stripped[1:].strip())
        content_html = (
            f'<span style="font-size:40px; line-height:1; margin-right:12px; font-weight:700;">{glyph}</span>'
            f'<span>{rest}</span>'
        )
    else:
        content_html = html.escape(text)
    return f"""
    <div style="
      position:absolute; left:0; right:0; bottom:24px;
      display:flex; justify-content:center; pointer-events:none;
    ">
      <div style="
        display:inline-flex; align-items:center; justify-content:center;
        padding:16px 36px; border-radius:999px;
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:35px;
        letter-spacing:0.015em; white-space:nowrap;
        {style}
      ">{content_html}</div>
    </div>
    """


def build_v3_closing_cta_html(
    masthead_uri: str,
    kicker: str,
    takeaway: str,
    prompt_line: str,
    body_copy: str,
    cta_text: str,
    footer_text: str,
) -> str:
    inner = f"""
    <div style="
      position:absolute; left:110px; top:516px; width:860px; height:960px;
      background:{C_CARD};
      border:2px solid {C_INK};
      box-shadow:0 20px 48px {C_SHADOW}, 0 4px 12px rgba(23,22,20,0.08);
      display:flex; flex-direction:column; align-items:center; justify-content:center;
      padding:72px 68px; text-align:center;
    ">
      <div style="
        position:absolute; left:8px; top:8px; right:8px; bottom:8px;
        border:1px solid {C_HAIRLINE}; pointer-events:none;
      "></div>
      <div style="
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:21px;
        letter-spacing:0.22em; color:{C_STONE_GRAY}; text-transform:uppercase;
        margin-bottom:24px;
      ">{html.escape(kicker)}</div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:50px;
        line-height:1.22; color:{C_INK}; letter-spacing:-0.01em; max-width:680px;
        margin-bottom:44px;
      ">{html.escape(takeaway)}</div>
      <div style="width:76px; height:2px; background:{C_INK}; margin-bottom:42px;"></div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:38px;
        line-height:1.25; color:{C_INK}; margin-bottom:18px;
      ">{html.escape(prompt_line)}</div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-size:26px; line-height:1.48;
        color:{C_CHARCOAL}; max-width:620px; margin-bottom:58px;
        text-wrap:balance;
      ">{html.escape(body_copy).replace(chr(10), '<br>')}</div>
      <div style="
        background:{C_INK}; color:{C_CANVAS}; border-radius:999px;
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:27px;
        letter-spacing:0.03em; padding:24px 48px;
      ">{html.escape(cta_text)}</div>
      <div style="
        position:absolute; left:40px; right:40px; bottom:46px;
        font-family:'GFSans', Arial, sans-serif; font-size:19px;
        letter-spacing:0.04em; color:{C_STONE_GRAY};
      ">{html.escape(footer_text)}</div>
    </div>
    """
    return base_page_shell(masthead_uri, inner)


def synthesize_tts_clip(
    text: str,
    out_mp3: Path,
    voice: str = DEFAULT_TTS_VOICE,
    rate: str = DEFAULT_TTS_RATE,
    pitch: str = "+0Hz",
) -> float:
    """Synthesize a speech clip via edge-tts and return its exact duration in seconds."""
    assert_no_coords("voiceover", text)
    cmd = [
        sys.executable, "-m", "edge_tts",
        "--voice", voice,
        f"--rate={rate}",
        f"--pitch={pitch}",
        "--text", text,
        "--write-media", str(out_mp3),
    ]
    run_cmd(cmd, f"edge_tts({out_mp3.name})")
    if not out_mp3.exists() or out_mp3.stat().st_size < 512:
        raise RuntimeError(f"TTS clip failed or empty: {out_mp3}")
    return get_media_duration(out_mp3)


def get_media_duration(path: Path) -> float:
    """Measure exact media duration in seconds using ffmpeg -i."""
    res = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    info = (res.stdout or "") + "\n" + (res.stderr or "")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", info)
    if not m:
        raise RuntimeError(f"Could not parse duration of {path}:\n{info}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def build_mixed_audio_args(
    sfx_events: Sequence[Tuple[str, float, float]],
    vo_events: Sequence[Tuple[Path, float, float]],
    total_dur: float,
) -> Tuple[List[str], str, List[str]]:
    """Build ffmpeg input args and filter_complex mixing voiceover + KaTrain WAV SFX."""
    inputs: List[str] = []
    chains: List[str] = []
    labels: List[str] = []
    idx = 0

    for wav_name, start_s, vol in sfx_events:
        wav_path = SOUNDS_DIR / wav_name
        if not wav_path.exists():
            raise FileNotFoundError(f"Sound file missing: {wav_path}")
        inputs.extend(["-i", str(wav_path)])
        delay_ms = max(0, int(round(start_s * 1000)))
        lbl = f"a{idx}"
        chains.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.3f},adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        labels.append(f"[{lbl}]")
        idx += 1

    for vo_path, start_s, vol in vo_events:
        if not vo_path.exists():
            raise FileNotFoundError(f"Voiceover file missing: {vo_path}")
        inputs.extend(["-i", str(vo_path)])
        delay_ms = max(0, int(round(start_s * 1000)))
        lbl = f"a{idx}"
        chains.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.3f},adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        labels.append(f"[{lbl}]")
        idx += 1

    # Silent bed of exact total_dur so audio spans full video cleanly
    bed_idx = idx
    inputs.extend(["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=44100:cl=stereo"])
    labels.append(f"[{bed_idx}:a]")

    chains.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95,atrim=0:{total_dur:.3f}[aout]"
    )
    return inputs, ";".join(chains), ["-map", "[aout]"]


# ---------------------------------------------------------------------------
# Template A: Quiz Reel (v3 Complete-Explanation 5-Stage Arc, 30–40s)
# ---------------------------------------------------------------------------

def render_quiz(args: argparse.Namespace) -> None:
    kicker_setup = normalize_punct(args.kicker)
    headline_setup = normalize_punct(args.hook)
    headline_trap = normalize_punct(args.hook_trap)
    headline_solution = normalize_punct(args.hook_solution)
    trap_kicker = normalize_punct(args.trap_kicker)
    sol_kicker = normalize_punct(args.solution_kicker)
    trap_badge_text = normalize_punct(args.trap_badge)
    sol_badge_text = normalize_punct(args.solution_badge)

    sub_setup = normalize_punct(args.sub_setup)
    sub_trap_1 = normalize_punct(args.sub_trap_1)
    sub_trap_2 = normalize_punct(args.sub_trap_2)
    sub_sol_1 = normalize_punct(args.sub_sol_1)
    sub_sol_2 = normalize_punct(args.sub_sol_2)
    sub_sol_3 = normalize_punct(args.sub_sol_3)

    vo_scripts = [
        normalize_punct(args.vo_1),
        normalize_punct(args.vo_2),
        normalize_punct(args.vo_3),
        normalize_punct(args.vo_4),
        normalize_punct(args.vo_5),
        normalize_punct(args.vo_6),
        normalize_punct(args.vo_7),
    ]

    takeaway = normalize_punct(args.takeaway)
    cta_prompt = normalize_punct(args.cta_prompt)
    cta_body = normalize_punct(args.cta_body)
    cta_button = normalize_punct(args.cta_button)

    # Zero-coordinate enforcement across ALL on-screen text and narration
    for lbl, txt in [
        ("kicker", kicker_setup),
        ("hook", headline_setup),
        ("hook-trap", headline_trap),
        ("hook-solution", headline_solution),
        ("trap-kicker", trap_kicker),
        ("solution-kicker", sol_kicker),
        ("trap-badge", trap_badge_text),
        ("solution-badge", sol_badge_text),
        ("sub-setup", sub_setup),
        ("sub-trap-1", sub_trap_1),
        ("sub-trap-2", sub_trap_2),
        ("sub-sol-1", sub_sol_1),
        ("sub-sol-2", sub_sol_2),
        ("sub-sol-3", sub_sol_3),
        ("takeaway", takeaway),
        ("cta-prompt", cta_prompt),
        ("cta-body", cta_body),
        ("cta-button", cta_button),
    ]:
        assert_no_coords(lbl, txt)
    for i, script in enumerate(vo_scripts, start=1):
        assert_no_coords(f"vo-{i}", script)

    masthead_uri = load_data_uri(Path(args.masthead))

    if args.html:
        init_b, init_w, crop, trap_moves = parse_tsumego_html(Path(args.html), args.trap_key)
        _, _, _, sol_moves = parse_tsumego_html(Path(args.html), args.solution_key)
    else:
        if not (args.init_b and args.init_w and args.crop and args.trap_moves and args.solution_moves):
            raise ValueError(
                "Provide either --html or all of --init-b, --init-w, --crop, --trap-moves, --solution-moves"
            )
        init_b = [s.strip().upper() for s in args.init_b.split(",") if s.strip()]
        init_w = [s.strip().upper() for s in args.init_w.split(",") if s.strip()]
        crop = parse_crop(args.crop)
        trap_moves = parse_move_list(args.trap_moves)
        sol_moves = parse_move_list(args.solution_moves)

    markers = parse_markers(args.markers)
    use_vo = not args.no_voiceover

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="gf_quiz_v3_") as td:
        tmp = Path(td)

        # 1. Synthesize voiceover clips (if enabled) and measure exact durations
        vo_paths: List[Path] = []
        vo_durs: List[float] = []
        if use_vo:
            for i, script in enumerate(vo_scripts, start=1):
                mp3 = tmp / f"vo_{i}.mp3"
                dur = synthesize_tts_clip(script, mp3, voice=args.voice, rate=args.tts_rate)
                vo_paths.append(mp3)
                vo_durs.append(dur)
        else:
            vo_durs = [5.4, 3.8, 4.4, 3.8, 3.6, 5.0, 5.4]

        # Compute non-overlapping beat durations with ~0.35s breathing room after each spoken beat
        d_setup = max(5.50, vo_durs[0] + 0.40)
        d_trap_a = max(3.60, vo_durs[1] + 0.38)
        d_trap_b = max(4.20, vo_durs[2] + 0.45)
        d_sol_a = max(3.60, vo_durs[3] + 0.38)
        d_sol_b = max(3.40, vo_durs[4] + 0.38)
        d_sol_c = max(4.80, vo_durs[5] + 0.50) + 2.00
        d_cta = max(5.50, vo_durs[6] + 0.55)

        xfade_cta = 0.35

        # Beat start timestamps (exact master timeline)
        t_setup = 0.0
        t_trap_a = t_setup + d_setup
        t_trap_b = t_trap_a + d_trap_a
        t_sol_a = t_trap_b + d_trap_b
        t_sol_b = t_sol_a + d_sol_a
        t_sol_c = t_sol_b + d_sol_b
        t_cta = t_sol_c + d_sol_c - xfade_cta
        total_dur = t_cta + d_cta

        # Helper to split a beat duration cleanly across sub-states
        def build_beat_segments(
            states: Sequence[Tuple[Path, float]],
            prefix: str,
            pad_tail: float = 0.0,
        ) -> List[Path]:
            segs: List[Path] = []
            for idx, (png, dur) in enumerate(states):
                actual_dur = dur + (pad_tail if idx == len(states) - 1 else 0.0)
                seg = tmp / f"{prefix}_{idx}.mp4"
                run_ffmpeg([
                    "-loop", "1", "-framerate", str(FPS), "-t", f"{actual_dur:.3f}", "-i", str(png),
                    "-vf", "format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-an", str(seg),
                ])
                segs.append(seg)
            return segs

        # 2. Render all board PNG states via headless Chrome
        bw, bh = 750, 794
        b0, m0, _ = simulate_board(init_b, init_w, [])
        svg0 = render_board_svg(b0, m0, crop, last_move_num=0, markers=markers, bw=bw, bh=bh)

        p_setup_base = render_html_to_png(
            build_v3_quiz_frame_html(
                masthead_uri, kicker_setup, "setup", headline_setup, svg0, sub_setup, show_countdown_base=True,
            ),
            tmp / "01_setup_base.png", tmp,
        )

        # Stage 2: Common Trap (4 moves of trap2)
        trap_pngs: List[Path] = []
        trap_caps: List[int] = []
        for idx in range(1, len(trap_moves) + 1):
            sub_mv = trap_moves[:idx]
            bi, mi, cap = simulate_board(init_b, init_w, sub_mv)
            trap_caps.append(cap)
            is_refute = (idx == len(trap_moves))
            svgi = render_board_svg(
                bi, mi, crop, last_move_num=idx, markers=markers, bw=bw, bh=bh,
                last_move_ring_color=C_VERMILION if is_refute else None,
            )
            sub_txt = sub_trap_1 if idx <= 2 else sub_trap_2
            trap_pngs.append(render_html_to_png(
                build_v3_quiz_frame_html(masthead_uri, trap_kicker, "trap", headline_trap, svgi, sub_txt),
                tmp / f"02_trap_m{idx}.png", tmp,
            ))
            if is_refute:
                # Extra frame with vermilion outcome badge overlaid after final trap move
                trap_pngs.append(render_html_to_png(
                    build_v3_quiz_frame_html(
                        masthead_uri, trap_kicker, "trap", headline_trap, svgi, sub_txt,
                        board_badge_html=board_outcome_badge_html(trap_badge_text, "trap"),
                    ),
                    tmp / f"02_trap_m{idx}_badge.png", tmp,
                ))

        # Stage 3: Solution Sequence (clean reset -> all 7 moves of main)
        p_sol_reset = render_html_to_png(
            build_v3_quiz_frame_html(masthead_uri, sol_kicker, "solution", headline_solution, svg0, sub_sol_1),
            tmp / "03_sol_reset.png", tmp,
        )
        sol_pngs: List[Path] = []
        sol_caps: List[int] = []
        for idx in range(1, len(sol_moves) + 1):
            sub_mv = sol_moves[:idx]
            bi, mi, cap = simulate_board(init_b, init_w, sub_mv)
            sol_caps.append(cap)
            svgi = render_board_svg(bi, mi, crop, last_move_num=idx, markers=markers, bw=bw, bh=bh)
            if idx <= 2:
                sub_txt = sub_sol_1
            elif idx <= 4:
                sub_txt = sub_sol_2
            else:
                sub_txt = sub_sol_3
            sol_pngs.append(render_html_to_png(
                build_v3_quiz_frame_html(masthead_uri, sol_kicker, "solution", headline_solution, svgi, sub_txt),
                tmp / f"03_sol_m{idx}.png", tmp,
            ))
            if idx == len(sol_moves):
                sol_pngs.append(render_html_to_png(
                    build_v3_quiz_frame_html(
                        masthead_uri, sol_kicker, "solution", headline_solution, svgi, sub_txt,
                        board_badge_html=board_outcome_badge_html(sol_badge_text, "solution"),
                    ),
                    tmp / f"03_sol_m{idx}_badge.png", tmp,
                ))

        # Stage 4: Closing Takeaway + Go Fellow Subscribe CTA
        p_cta = render_html_to_png(
            build_v3_closing_cta_html(
                masthead_uri=masthead_uri,
                kicker="KEY PRINCIPLE",
                takeaway=takeaway,
                prompt_line=cta_prompt,
                body_copy=cta_body,
                cta_text=cta_button,
                footer_text="Free daily pro game reviews & playable boards · gofellow.substack.com",
            ),
            tmp / "04_cta.png", tmp,
        )

        # 3. Build Stage 1 segment with smooth 30fps shrinking ink countdown bar + 5..1 ticks
        seg_setup = tmp / "seg_setup.mp4"
        draw_nums = []
        tick_step = d_setup / 5.0
        for i in range(5):
            n = 5 - i
            t0 = i * tick_step
            t1 = (i + 1) * tick_step if i < 4 else d_setup + 0.1
            draw_nums.append(
                f"drawtext=fontfile='{FONT_SERIF_BOLD}':text='{n}':fontcolor=0xFFFFFF:fontsize=36:"
                f"x=240+(58-text_w)/2:y=1502+(58-text_h)/2:"
                f"enable='gte(t\\,{t0:.3f})*lt(t\\,{t1:.3f})'"
            )
        cd_filter = (
            f"[1:v][2:v]overlay=x='-520*t/{d_setup:.3f}':y=0:eval=frame[bar];"
            f"[0:v][bar]overlay=x=320:y=1525:shortest=1[vbar];"
            f"[vbar]{','.join(draw_nums)},format=yuv420p[vout]"
        )
        run_ffmpeg([
            "-loop", "1", "-framerate", str(FPS), "-t", f"{d_setup:.3f}", "-i", str(p_setup_base),
            "-f", "lavfi", "-t", f"{d_setup:.3f}", "-i", "color=c=0xDFD8C8:s=520x12:r=30",
            "-f", "lavfi", "-t", f"{d_setup:.3f}", "-i", "color=c=0x171614:s=520x12:r=30",
            "-filter_complex", cd_filter,
            "-map", "[vout]", "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            str(seg_setup),
        ])

        # 4. Build exact timed segments for Trap (2A, 2B) and Solution (3A, 3B, 3C)
        # Track exact move timestamps for crisp KaTrain WAV placement
        sfx_events: List[Tuple[str, float, float]] = [("stone1.wav", 0.16, 0.45)]
        stone_cycle = ["stone3.wav", "stone4.wav", "stone5.wav", "stone1.wav", "stone2.wav"]
        sc_idx = 0

        def next_stone_wav(cap: int) -> str:
            nonlocal sc_idx
            if cap > 0:
                return "capturing.wav"
            w = stone_cycle[sc_idx % len(stone_cycle)]
            sc_idx += 1
            return w

        # Beat 2A: trap move 1 & move 2
        d_2a_m1 = d_trap_a * 0.48
        d_2a_m2 = d_trap_a - d_2a_m1
        segs_2a = build_beat_segments([(trap_pngs[0], d_2a_m1), (trap_pngs[1], d_2a_m2)], "seg_2a")
        sfx_events.append((next_stone_wav(trap_caps[0]), t_trap_a + 0.04, 0.62))
        sfx_events.append((next_stone_wav(trap_caps[1]), t_trap_a + d_2a_m1 + 0.04, 0.62))

        # Beat 2B: trap move 3, move 4 (vermilion ring), then vermilion outcome badge
        d_2b_m3 = min(1.25, d_trap_b * 0.28)
        d_2b_m4 = 0.55
        d_2b_badge = max(1.20, d_trap_b - d_2b_m3 - d_2b_m4)
        segs_2b = build_beat_segments(
            [(trap_pngs[2], d_2b_m3), (trap_pngs[3], d_2b_m4), (trap_pngs[4], d_2b_badge)],
            "seg_2b",
        )
        sfx_events.append((next_stone_wav(trap_caps[2]), t_trap_b + 0.04, 0.62))
        sfx_events.append((next_stone_wav(trap_caps[3]), t_trap_b + d_2b_m3 + 0.04, 0.65))

        # Beat 3A: brief clean reset, sol move 1, sol move 2
        d_3a_reset = 0.35
        d_3a_m1 = (d_sol_a - d_3a_reset) * 0.48
        d_3a_m2 = d_sol_a - d_3a_reset - d_3a_m1
        segs_3a = build_beat_segments(
            [(p_sol_reset, d_3a_reset), (sol_pngs[0], d_3a_m1), (sol_pngs[1], d_3a_m2)],
            "seg_3a",
        )
        sfx_events.append((next_stone_wav(sol_caps[0]), t_sol_a + d_3a_reset + 0.04, 0.62))
        sfx_events.append((next_stone_wav(sol_caps[1]), t_sol_a + d_3a_reset + d_3a_m1 + 0.04, 0.62))

        # Beat 3B: sol move 3, sol move 4
        d_3b_m3 = d_sol_b * 0.48
        d_3b_m4 = d_sol_b - d_3b_m3
        segs_3b = build_beat_segments([(sol_pngs[2], d_3b_m3), (sol_pngs[3], d_3b_m4)], "seg_3b")
        sfx_events.append((next_stone_wav(sol_caps[2]), t_sol_b + 0.04, 0.62))
        sfx_events.append((next_stone_wav(sol_caps[3]), t_sol_b + d_3b_m3 + 0.04, 0.62))

        # Beat 3C: sol move 5, move 6, move 7, then solid-ink outcome badge
        d_3c_m5 = min(1.05, d_sol_c * 0.21)
        d_3c_m6 = min(1.05, d_sol_c * 0.21)
        d_3c_m7 = 0.55
        d_3c_badge = max(1.40, d_sol_c - d_3c_m5 - d_3c_m6 - d_3c_m7)
        segs_3c = build_beat_segments(
            [(sol_pngs[4], d_3c_m5), (sol_pngs[5], d_3c_m6), (sol_pngs[6], d_3c_m7), (sol_pngs[7], d_3c_badge)],
            "seg_3c",
        )
        sfx_events.append((next_stone_wav(sol_caps[4]), t_sol_c + 0.04, 0.62))
        sfx_events.append((next_stone_wav(sol_caps[5]), t_sol_c + d_3c_m5 + 0.04, 0.62))
        sfx_events.append((next_stone_wav(sol_caps[6]), t_sol_c + d_3c_m5 + d_3c_m6 + 0.04, 0.65))

        # Stage 4: Closing CTA card
        seg_cta = build_beat_segments([(p_cta, d_cta)], "seg_cta")[0]
        sfx_events.append(("stone3.wav", t_cta + 0.08, 0.45))

        # Build voiceover timeline aligned to each beat start (small 0.12s lead-in feels natural)
        vo_events: List[Tuple[Path, float, float]] = []
        if use_vo:
            vo_starts = [
                t_setup + 0.12,
                t_trap_a + 0.10,
                t_trap_b + 0.10,
                t_sol_a + 0.12,
                t_sol_b + 0.10,
                t_sol_c + 0.10,
                t_cta + 0.18,
            ]
            for mp3, ts in zip(vo_paths, vo_starts):
                vo_events.append((mp3, ts, 1.0))

        # 5. Concat main puzzle timeline and crossfade cleanly into CTA card
        puzzle_segs = [seg_setup, *segs_2a, *segs_2b, *segs_3a, *segs_3b, *segs_3c]
        all_segs = [*puzzle_segs, seg_cta]
        v_inputs: List[str] = []
        for s in all_segs:
            v_inputs.extend(["-i", str(s)])

        v_filters: List[str] = []
        for i in range(len(puzzle_segs)):
            v_filters.append(f"[{i}:v]settb=AVTB,fps={FPS}[vp{i}]")
        concat_in = "".join(f"[vp{i}]" for i in range(len(puzzle_segs)))
        v_filters.append(f"{concat_in}concat=n={len(puzzle_segs)}:v=1:a=0,settb=AVTB,fps={FPS}[vpuz]")

        cta_idx = len(puzzle_segs)
        v_filters.append(f"[{cta_idx}:v]settb=AVTB,fps={FPS}[vcta]")
        v_filters.append(
            f"[vpuz][vcta]xfade=transition=fade:duration={xfade_cta:.3f}:offset={t_cta:.3f},"
            f"trim=0:{total_dur:.3f},setpts=PTS-STARTPTS,format=yuv420p[vout]"
        )

        a_inputs, a_filter, _ = build_mixed_audio_args(sfx_events, vo_events, total_dur)
        n_v = len(all_segs)
        shifted_a_filter = re.sub(r"\[(\d+):a\]", lambda m: f"[{int(m.group(1)) + n_v}:a]", a_filter)

        full_filter = ";".join(v_filters) + ";" + shifted_a_filter
        run_ffmpeg([
            *v_inputs, *a_inputs,
            "-filter_complex", full_filter,
            "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total_dur:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart",
            str(out_path),
        ])

    stats = verify_mp4(out_path, min_dur=28.0, max_dur=44.0)
    print(json.dumps({
        "status": "ok",
        "template": "quiz_v3",
        "voiceover": use_vo,
        "beat_durs": {
            "setup": round(d_setup, 2),
            "trap_a": round(d_trap_a, 2),
            "trap_b": round(d_trap_b, 2),
            "sol_a": round(d_sol_a, 2),
            "sol_b": round(d_sol_b, 2),
            "sol_c": round(d_sol_c, 2),
            "cta": round(d_cta, 2),
        },
        "beat_starts": {
            "setup": round(t_setup, 2),
            "trap_a": round(t_trap_a, 2),
            "trap_b": round(t_trap_b, 2),
            "sol_a": round(t_sol_a, 2),
            "sol_b": round(t_sol_b, 2),
            "sol_c": round(t_sol_c, 2),
            "cta": round(t_cta, 2),
        },
        "vo_durs": [round(x, 2) for x in vo_durs],
        **stats,
    }, indent=2))


# ---------------------------------------------------------------------------
# Template B: Comic Reel (17.0s) + 5-PNG Carousel
# ---------------------------------------------------------------------------

def build_comic_frame_html(masthead_uri: str, panel_idx: int, total_panels: int = 4) -> str:
    bars = []
    for i in range(1, total_panels + 1):
        bg = C_INK if i == panel_idx else C_TRACK
        bars.append(f'<div style="width:72px; height:8px; background:{bg};"></div>')
    inner = f"""
    <div style="
      position:absolute; left:60px; top:432px; width:960px; text-align:center;
      font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:21px;
      letter-spacing:0.20em; color:{C_STONE_GRAY}; text-transform:uppercase;
    ">GO KALEIDOSCOPE  ·  FOUR-PANEL COMIC</div>
    <div style="
      position:absolute; left:110px; top:570px; width:860px; height:860px;
      border:2.5px solid {C_INK};
      box-shadow:0 18px 42px {C_SHADOW}, 0 4px 10px rgba(23,22,20,0.08);
      background:{C_CARD};
    "></div>
    <div style="
      position:absolute; left:0; top:1496px; width:1080px; height:54px;
      display:flex; flex-direction:column; align-items:center; justify-content:center; gap:14px;
    ">
      <div style="display:flex; align-items:center; gap:14px;">{''.join(bars)}</div>
      <div style="
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:20px;
        letter-spacing:0.18em; color:{C_CHARCOAL};
      ">0{panel_idx} / 0{total_panels}</div>
    </div>
    """
    return base_page_shell(masthead_uri, inner)


def build_carousel_panel_html(panel_uri: str, panel_idx: int, total_panels: int = 4) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>
  {font_face_css()}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  html, body {{ width:1080px; height:1080px; overflow:hidden; background:{C_CANVAS}; }}
</style></head>
<body>
  <div style="position:relative; width:1080px; height:1080px; background:{C_CANVAS};">
    <div style="
      position:absolute; left:68px; top:52px; width:944px; height:944px;
      border:2px solid {C_INK};
      box-shadow:0 14px 34px {C_SHADOW};
      overflow:hidden; background:{C_CARD};
    ">
      <img src="{panel_uri}" style="display:block; width:944px; height:944px; object-fit:cover;">
    </div>
    <div style="
      position:absolute; left:0; bottom:24px; width:1080px; text-align:center;
      font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:17px;
      letter-spacing:0.20em; color:{C_STONE_GRAY};
    ">GO FELLOW  ·  0{panel_idx} / 0{total_panels}</div>
  </div>
</body>
</html>"""


def build_carousel_cta_html(masthead_uri: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>
  {font_face_css()}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  html, body {{ width:1080px; height:1080px; overflow:hidden; background:{C_CANVAS}; }}
</style></head>
<body>
  <div style="position:relative; width:1080px; height:1080px; background:{C_CANVAS};">
    <div style="position:absolute; left:0; top:32px; width:1080px; height:270px; overflow:hidden;">
      <img src="{masthead_uri}" style="display:block; width:1080px; height:270px; object-fit:cover; mix-blend-mode:multiply; filter:brightness(1.04) contrast(1.05);">
    </div>
    <div style="position:absolute; left:220px; top:306px; width:640px; border-top:1px solid {C_HAIRLINE};"></div>
    <div style="
      position:absolute; left:100px; top:356px; width:880px; height:644px;
      background:{C_CARD}; border:2px solid {C_INK};
      box-shadow:0 16px 40px {C_SHADOW};
      display:flex; flex-direction:column; align-items:center; justify-content:center;
      text-align:center; padding:56px;
    ">
      <div style="position:absolute; left:8px; top:8px; right:8px; bottom:8px; border:1px solid {C_HAIRLINE};"></div>
      <div style="font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:19px; letter-spacing:0.22em; color:{C_STONE_GRAY}; margin-bottom:22px;">DAILY JOURNAL</div>
      <div style="width:56px; height:2px; background:{C_INK}; margin-bottom:32px;"></div>
      <div style="font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:58px; line-height:1.18; color:{C_INK}; margin-bottom:24px;">
        Free daily Go brief<br>&amp; playable boards
      </div>
      <div style="font-family:'GFSerif', Georgia, serif; font-size:24px; color:{C_CHARCOAL}; margin-bottom:44px;">
        Pro game reviews, daily tsumego, and original Go comics.
      </div>
      <div style="
        background:{C_INK}; color:{C_CARD};
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:27px;
        letter-spacing:0.04em; padding:22px 48px;
      ">Read Free  →  Link in Bio</div>
      <div style="position:absolute; bottom:32px; font-family:'GFSans', Arial, sans-serif; font-size:19px; color:{C_STONE_GRAY}; letter-spacing:0.04em;">
        gofellow.substack.com
      </div>
    </div>
  </div>
</body>
</html>"""


def build_comic_news_intro_html(
    masthead_uri: str,
    photo_uri: str,
    kicker: str,
    headline: str,
    subhead: str,
    source: str,
    subtitle: str,
) -> str:
    """Slide 0: Real Go Fellow news intro card establishing context before the 4-panel comic."""
    inner = f"""
    <div style="
      position:absolute; left:72px; top:436px; width:936px;
      background:{C_CARD};
      border:1.5px solid {C_INK};
      box-shadow:0 20px 46px rgba(58,50,41,0.16), 0 4px 12px rgba(23,22,20,0.08);
      padding:36px 38px 34px 38px;
    ">
      <div style="
        display:flex; align-items:center; gap:12px; margin-bottom:20px;
      ">
        <div style="width:6px; height:24px; background:{C_VERMILION}; flex-shrink:0;"></div>
        <div style="
          font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:21px;
          letter-spacing:0.16em; color:{C_VERMILION}; text-transform:uppercase;
        ">{html.escape(kicker)}</div>
      </div>
      <div style="
        width:100%; height:510px; overflow:hidden;
        border:1.5px solid {C_HAIRLINE}; border-radius:6px;
        margin-bottom:26px; background:#EAE2D2;
      ">
        <img src="{photo_uri}" style="
          display:block; width:100%; height:100%; object-fit:cover; object-position:center;
        ">
      </div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:44px;
        line-height:1.18; letter-spacing:-0.015em; color:{C_INK};
        margin-bottom:16px;
      ">{html.escape(headline)}</div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-size:25px; line-height:1.42;
        color:{C_CHARCOAL}; margin-bottom:18px;
      ">{html.escape(subhead)}</div>
      <div style="
        font-family:'GFSans', Arial, sans-serif; font-size:18px; letter-spacing:0.04em;
        color:{C_STONE_GRAY}; border-top:1px solid {C_HAIRLINE}; padding-top:14px;
      ">{html.escape(source)}</div>
    </div>
    <div style="
      position:absolute; left:72px; top:1440px; width:936px; min-height:132px;
      background:{C_INK}; color:{C_BADGE_TEXT};
      border-radius:14px;
      box-shadow:0 14px 32px rgba(23,22,20,0.22);
      padding:24px 36px;
      display:flex; align-items:center; justify-content:center; text-align:center;
      font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:34px;
      line-height:1.28; letter-spacing:-0.01em;
    ">{html.escape(subtitle)}</div>
    """
    return base_page_shell(masthead_uri, inner)


def build_voiced_comic_frame_html(
    masthead_uri: str,
    panel_idx: int,
    speaker: str,
    subtitle: str,
    total_panels: int = 4,
) -> str:
    """Slides 1-4: Voiced comic panel frame with speaker pill, progress bar, and safe-zone subtitle card."""
    bars = []
    for i in range(1, total_panels + 1):
        bg = C_INK if i == panel_idx else C_TRACK
        bars.append(f'<div style="width:68px; height:7px; background:{bg}; border-radius:2px;"></div>')

    spk_upper = speaker.strip().upper()
    is_master = spk_upper == "MASTER"
    pill_bg = C_VERMILION if is_master else C_INK

    inner = f"""
    <div style="
      position:absolute; left:72px; top:418px; width:936px;
      display:flex; align-items:center; justify-content:space-between;
    ">
      <div style="
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:19px;
        letter-spacing:0.18em; color:{C_STONE_GRAY}; text-transform:uppercase;
      ">GO KALEIDOSCOPE</div>
      <div style="display:flex; align-items:center; gap:14px;">
        <div style="display:flex; align-items:center; gap:8px;">{''.join(bars)}</div>
        <div style="
          font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:19px;
          letter-spacing:0.14em; color:{C_CHARCOAL};
        ">0{panel_idx} / 0{total_panels}</div>
      </div>
    </div>
    <div style="
      position:absolute; left:110px; top:472px; width:860px; height:860px;
      border:2.5px solid {C_INK};
      box-shadow:0 20px 44px {C_SHADOW}, 0 4px 12px rgba(23,22,20,0.08);
      background:{C_CARD};
    "></div>
    <div style="
      position:absolute; left:72px; top:1376px; width:936px; min-height:178px;
      background:{C_CARD};
      border:1.5px solid {C_INK};
      border-radius:14px;
      box-shadow:0 16px 36px rgba(58,50,41,0.16), 0 4px 10px rgba(23,22,20,0.07);
      padding:26px 34px 28px 34px;
      display:flex; flex-direction:column; align-items:flex-start; justify-content:center; gap:14px;
    ">
      <div style="
        display:inline-flex; align-items:center; justify-content:center;
        background:{pill_bg}; color:{C_BADGE_TEXT};
        font-family:'GFSans', Arial, sans-serif; font-weight:700; font-size:19px;
        letter-spacing:0.16em; text-transform:uppercase;
        padding:6px 18px; border-radius:999px;
      ">{html.escape(spk_upper)}</div>
      <div style="
        font-family:'GFSerif', Georgia, serif; font-weight:700; font-size:35px;
        line-height:1.26; letter-spacing:-0.01em; color:{C_INK};
        width:100%;
      ">{html.escape(subtitle)}</div>
    </div>
    """
    return base_page_shell(masthead_uri, inner)


def render_voiced_comic(args: argparse.Namespace) -> None:
    """Voiced 4-panel Go comic reel with real News Intro Card, expressive character voices, and stone SFX."""
    comic_path = Path(args.image).resolve()
    if not comic_path.exists():
        raise FileNotFoundError(f"Comic image not found: {comic_path}")
    cfg_path = Path(args.dialogue_json).resolve()
    if not cfg_path.exists():
        raise FileNotFoundError(f"Dialogue JSON not found: {cfg_path}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    masthead_uri = load_data_uri(Path(args.masthead))
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    chrome_profile = getattr(args, "chrome_profile", None) or "/tmp/chrome_qa_profile_c"

    news = cfg["news_intro"]
    panels_cfg = cfg["panels"]
    cta_cfg = cfg["cta"]
    if len(panels_cfg) != 4:
        raise ValueError(f"Expected 4 panels in {cfg_path}, got {len(panels_cfg)}")

    photo_path = Path(news["photo"])
    if not photo_path.is_absolute():
        photo_path = (ROOT / photo_path).resolve()
    photo_uri = load_data_uri(photo_path)

    # Zero-coordinate check across all narration / on-screen copy
    assert_no_coords("news_intro.vo", news["vo"])
    assert_no_coords("news_intro.subtitle", news["subtitle"])
    for idx, p in enumerate(panels_cfg, start=1):
        assert_no_coords(f"panel{idx}.vo", p["vo"])
        assert_no_coords(f"panel{idx}.subtitle", p.get("subtitle", p["vo"]))
    assert_no_coords("cta.vo", cta_cfg["vo"])

    # Exact millimeter-clean crop inside the 2x2 ink borders (zero border bleed!)
    # Overrideable via optional cfg["panel_crops"] = [[x,y,w,h], ...] in normalized ratios
    default_crops = [
        (0.040, 0.039, 0.444, 0.445),  # P1 top-left
        (0.514, 0.039, 0.444, 0.445),  # P2 top-right
        (0.040, 0.515, 0.444, 0.445),  # P3 bottom-left
        (0.514, 0.515, 0.444, 0.445),  # P4 bottom-right
    ]
    crops = cfg.get("panel_crops") or default_crops

    tts_cache_dir = Path(args.tts_cache_dir).resolve() if getattr(args, "tts_cache_dir", "") else None
    if tts_cache_dir:
        tts_cache_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="gf_vcomic_") as td:
        tmp = Path(td)

        def normalize_voice_to_wav(src_audio: Path, dst_wav: Path) -> float:
            """Normalize any voice clip (custom ElevenLabs or edge-tts) to matched studio loudness."""
            run_ffmpeg([
                "-i", str(src_audio),
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", "44100", "-ac", "2",
                "-c:a", "pcm_s16le",
                str(dst_wav),
            ])
            return get_media_duration(dst_wav)

        def get_tts(key: str, entry: dict) -> Tuple[Path, float, str]:
            custom_audio = (entry.get("audio") or "").strip()
            if custom_audio:
                src = Path(custom_audio)
                if not src.is_absolute():
                    src = (ROOT / src).resolve()
                if not src.exists():
                    raise FileNotFoundError(f"Custom audio file not found: {src}")
                source_label = f"custom:{src.name}"
            else:
                if tts_cache_dir:
                    src = tts_cache_dir / f"{key}.mp3"
                else:
                    src = tmp / f"{key}.mp3"
                if not (src.exists() and src.stat().st_size >= 512):
                    synthesize_tts_clip(
                        entry["vo"], src,
                        voice=entry.get("voice", DEFAULT_TTS_VOICE),
                        rate=entry.get("rate", "+0%"),
                        pitch=entry.get("pitch", "+0Hz"),
                    )
                source_label = f"edge_tts:{entry.get('voice', DEFAULT_TTS_VOICE)}"
            norm_wav = tmp / f"{key}_norm.wav"
            dur = normalize_voice_to_wav(src, norm_wav)
            return norm_wav, dur, source_label

        # 1. Load/normalize all 6 voiceover clips (custom audio if provided, else edge-tts)
        audio_sources: Dict[str, str] = {}
        vo_intro_path, vo_intro_dur, audio_sources["news_intro"] = get_tts("00_intro", news)
        vo_panel_paths: List[Path] = []
        vo_panel_durs: List[float] = []
        for idx, p in enumerate(panels_cfg, start=1):
            wav, dur, src_lbl = get_tts(f"0{idx}_panel{idx}", p)
            vo_panel_paths.append(wav)
            vo_panel_durs.append(dur)
            audio_sources[f"panel{idx}"] = src_lbl
        vo_cta_path, vo_cta_dur, audio_sources["cta"] = get_tts("05_cta", cta_cfg)

        # 2. Compute exact beat durations & smooth transition timeline
        xfade_dur = 0.25
        d_intro = max(3.2, vo_intro_dur + 0.75)
        d_panels: List[float] = []
        for idx, (p, vd) in enumerate(zip(panels_cfg, vo_panel_durs), start=1):
            sfx_kind = p.get("sfx", "none")
            if sfx_kind == "spill":
                d_panels.append(max(3.2, vd + 0.95))
            elif sfx_kind == "snap_after":
                d_panels.append(max(3.2, vd + 1.15))
            else:
                d_panels.append(max(3.0, vd + 0.75))
        d_cta = max(3.5, vo_cta_dur + 0.75)

        seg_durs = [d_intro, *d_panels, d_cta]
        seg_starts: List[float] = [0.0]
        for i in range(1, len(seg_durs)):
            seg_starts.append(seg_starts[i - 1] + seg_durs[i - 1] - xfade_dur)
        total_dur = seg_starts[-1] + seg_durs[-1]

        # 3. Render Slide 0 (Real News Intro Card)
        intro_png = render_html_to_png(
            build_comic_news_intro_html(
                masthead_uri=masthead_uri,
                photo_uri=photo_uri,
                kicker=normalize_punct(news["kicker"]),
                headline=normalize_punct(news["headline"]),
                subhead=normalize_punct(news["subhead"]),
                source=normalize_punct(news["source"]),
                subtitle=normalize_punct(news["subtitle"]),
            ),
            tmp / "00_intro.png", tmp, user_data_dir=chrome_profile,
        )
        seg_intro = tmp / "seg_00_intro.mp4"
        run_ffmpeg([
            "-loop", "1", "-framerate", str(FPS), "-t", f"{d_intro:.3f}", "-i", str(intro_png),
            "-vf", "format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-an", str(seg_intro),
        ])

        # 4. Render Slides 1-4 (Cleanly cropped 2x2 comic panels with smooth Ken Burns zoom 1.00 -> 1.045)
        panel_segs: List[Path] = []
        panel_crops: List[Path] = []
        for idx, (p, (ox, oy, cw, ch)) in enumerate(zip(panels_cfg, crops), start=1):
            crop_png = tmp / f"crop_{idx}.png"
            run_ffmpeg([
                "-i", str(comic_path),
                "-vf", f"crop=iw*{cw}:ih*{ch}:iw*{ox}:ih*{oy},scale=1720:1720:flags=lanczos",
                str(crop_png),
            ])
            panel_crops.append(crop_png)

            frame_png = render_html_to_png(
                build_voiced_comic_frame_html(
                    masthead_uri=masthead_uri,
                    panel_idx=idx,
                    speaker=p.get("speaker", "DISCIPLE"),
                    subtitle=normalize_punct(p.get("subtitle", p["vo"])),
                    total_panels=4,
                ),
                tmp / f"0{idx}_frame.png", tmp, user_data_dir=chrome_profile,
            )

            dur = d_panels[idx - 1]
            n_frames = int(round(dur * FPS))
            prog = f"on/{max(1, n_frames - 1)}"
            if idx == 3:
                # Subtle lively shake/zoom on stone spill panel
                z_expr = f"1.00+0.045*{prog}"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = f"ih/2-(ih/zoom/2)+0.012*ih*{prog}"
            else:
                z_expr = f"1.00+0.045*{prog}"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = "ih/2-(ih/zoom/2)"

            seg_mp4 = tmp / f"seg_0{idx}_p{idx}.mp4"
            vf = (
                f"[1:v]zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={n_frames}:s=860x860:fps={FPS}[zp];"
                f"[0:v][zp]overlay=x=110:y=472:shortest=1,format=yuv420p[vout]"
            )
            run_ffmpeg([
                "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(frame_png),
                "-i", str(crop_png),
                "-filter_complex", vf,
                "-map", "[vout]", "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                str(seg_mp4),
            ])
            panel_segs.append(seg_mp4)

        # 5. Render Slide 5 (Ending CTA — clean v3.1 Hanji Sumi-e, zero bottom watermark)
        hl_words = normalize_punct(cta_cfg["headline"]).split()
        if len(hl_words) >= 4:
            split_at = len(hl_words) // 2 + (1 if len(hl_words) % 2 else 0)
            hl1 = " ".join(hl_words[:split_at])
            hl2 = " ".join(hl_words[split_at:])
        else:
            hl1 = normalize_punct(cta_cfg["headline"])
            hl2 = ""
        cta_png = render_html_to_png(
            build_cta_html(
                masthead_uri=masthead_uri,
                kicker=normalize_punct(cta_cfg.get("kicker", "DAILY JOURNAL")),
                headline_line1=hl1,
                headline_line2=hl2,
                subcopy=normalize_punct(cta_cfg["subcopy"]),
                button_text=normalize_punct(cta_cfg.get("button", "Read Free  →  Link in Bio")),
                footer_text=normalize_punct(cta_cfg.get("footer", "thegofellow.com  ·  gofellow.substack.com")),
            ),
            tmp / "05_cta.png", tmp, user_data_dir=chrome_profile,
        )
        seg_cta = tmp / "seg_05_cta.mp4"
        run_ffmpeg([
            "-loop", "1", "-framerate", str(FPS), "-t", f"{d_cta:.3f}", "-i", str(cta_png),
            "-vf", "format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-an", str(seg_cta),
        ])

        # 6. Build video xfade chain across all 6 segments
        all_segs = [seg_intro, *panel_segs, seg_cta]
        v_inputs: List[str] = []
        for s in all_segs:
            v_inputs.extend(["-i", str(s)])

        v_filters: List[str] = [f"[{i}:v]settb=AVTB,fps={FPS}[vp{i}]" for i in range(len(all_segs))]
        cur_lbl = "vp0"
        transitions = ["fade", "smoothleft", "smoothleft", "smoothleft", "fade"]
        for i in range(1, len(all_segs)):
            off = seg_starts[i]
            nxt = f"vx{i}"
            tr = transitions[i - 1]
            v_filters.append(
                f"[{cur_lbl}][vp{i}]xfade=transition={tr}:duration={xfade_dur:.3f}:offset={off:.3f}[{nxt}]"
            )
            cur_lbl = nxt
        v_filters.append(f"[{cur_lbl}]trim=0:{total_dur:.3f},setpts=PTS-STARTPTS,format=yuv420p[vout]")

        # 7. Build balanced VO + KaTrain stone-scatter SFX timeline
        vo_events: List[Tuple[Path, float, float]] = [
            (vo_intro_path, seg_starts[0] + 0.16, 1.05),
        ]
        sfx_events: List[Tuple[str, float, float]] = [
            ("stone1.wav", seg_starts[0] + 0.08, 0.42),
        ]
        for idx, (p, vp, vd) in enumerate(zip(panels_cfg, vo_panel_paths, vo_panel_durs), start=1):
            t0 = seg_starts[idx]
            vo_start = t0 + 0.22
            vo_events.append((vp, vo_start, 1.08))
            sfx_kind = p.get("sfx", "none")
            if sfx_kind == "pop":
                sfx_events.append(("stone1.wav", t0 + 0.06, 0.48))
            elif sfx_kind == "spill":
                # Authentic multi-stone bowl spill cascade balanced below normalized voice!
                spill_base = t0 + 0.08
                cascade = [
                    ("stone1.wav", 0.00, 0.55),
                    ("stone3.wav", 0.09, 0.49),
                    ("stone5.wav", 0.17, 0.43),
                    ("stone2.wav", 0.27, 0.36),
                    ("stone4.wav", 0.38, 0.29),
                    ("stone1.wav", 0.51, 0.22),
                ]
                for wav, dt, vol in cascade:
                    sfx_events.append((wav, spill_base + dt, vol))
            elif sfx_kind == "snap_after":
                # Crisp Go stone snap right after the punchline lands
                sfx_events.append(("stone2.wav", vo_start + vd + 0.16, 0.78))

        vo_events.append((vo_cta_path, seg_starts[5] + 0.20, 1.05))
        sfx_events.append(("stone3.wav", seg_starts[5] + 0.08, 0.42))

        a_inputs, a_filter, _ = build_mixed_audio_args(sfx_events, vo_events, total_dur)
        n_v = len(all_segs)
        shifted_a_filter = re.sub(r"\[(\d+):a\]", lambda m: f"[{int(m.group(1)) + n_v}:a]", a_filter)

        run_ffmpeg([
            *v_inputs, *a_inputs,
            "-filter_complex", ";".join(v_filters) + ";" + shifted_a_filter,
            "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total_dur:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart",
            str(out_path),
        ])

    stats = verify_mp4(out_path, min_dur=18.0, max_dur=45.0)
    print(json.dumps({
        "status": "ok",
        "template": "comic_voiced",
        "audio_sources": audio_sources,
        "voices": {
            "news_intro": news.get("voice"),
            "panel1": panels_cfg[0].get("voice"),
            "panel2": panels_cfg[1].get("voice"),
            "panel3": panels_cfg[2].get("voice"),
            "panel4": panels_cfg[3].get("voice"),
            "cta": cta_cfg.get("voice"),
        },
        "seg_starts": [round(s, 2) for s in seg_starts],
        "seg_durs": [round(d, 2) for d in seg_durs],
        "vo_durs": [round(x, 2) for x in [vo_intro_dur, *vo_panel_durs, vo_cta_dur]],
        "total_dur_s": round(total_dur, 2),
        **stats,
    }, indent=2))


def render_comic(args: argparse.Namespace) -> None:
    if getattr(args, "dialogue_json", ""):
        return render_voiced_comic(args)
    comic_path = Path(args.image).resolve()
    if not comic_path.exists():
        raise FileNotFoundError(f"Comic image not found: {comic_path}")
    masthead_uri = load_data_uri(Path(args.masthead))
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Exact durations summing with xfade overlaps to 17.00s
    d_panels = [3.60, 3.60, 3.60, 3.75]
    d_cta = 3.70
    xfade_panel = 0.30
    xfade_cta = 0.35
    total_dur = 17.00

    # Symmetric 2x2 quadrant crops (0.476 x 0.476 at offsets 0.016 / 0.508)
    quads = [
        (0.016, 0.016),  # P1 top-left
        (0.508, 0.016),  # P2 top-right
        (0.016, 0.508),  # P3 bottom-left
        (0.508, 0.508),  # P4 bottom-right
    ]

    with tempfile.TemporaryDirectory(prefix="gf_comic_") as td:
        tmp = Path(td)
        panel_crops: List[Path] = []
        panel_segs: List[Path] = []

        for idx, (ox, oy) in enumerate(quads, start=1):
            crop_png = tmp / f"crop_{idx}.png"
            # Crop symmetric quadrant and upscale 2x to 1720x1720 BEFORE zoompan for zero-jitter Ken Burns
            run_ffmpeg([
                "-i", str(comic_path),
                "-vf", f"crop=iw*0.476:ih*0.476:iw*{ox}:ih*{oy},scale=1720:1720:flags=lanczos",
                str(crop_png),
            ])
            panel_crops.append(crop_png)

            # Chrome-rendered monochrome frame for this panel
            frame_png = render_html_to_png(
                build_comic_frame_html(masthead_uri, idx, 4),
                tmp / f"frame_{idx}.png", tmp,
            )

            dur = d_panels[idx - 1]
            n_frames = int(round(dur * FPS))
            prog = f"on/{max(1, n_frames - 1)}"
            if idx == 1:
                z_expr = f"1.00+0.060*{prog}"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = "ih/2-(ih/zoom/2)"
            elif idx == 2:
                z_expr = f"1.060-0.060*{prog}"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = "ih/2-(ih/zoom/2)"
            elif idx == 3:
                z_expr = f"1.00+0.060*{prog}"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = f"ih/2-(ih/zoom/2)-0.022*ih*{prog}"
            else:
                z_expr = f"1.00+0.065*{prog}"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = "ih/2-(ih/zoom/2)"

            seg_mp4 = tmp / f"seg_p{idx}.mp4"
            vf = (
                f"[1:v]zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={n_frames}:s=860x860:fps={FPS}[zp];"
                f"[0:v][zp]overlay=x=110:y=570:shortest=1,format=yuv420p[vout]"
            )
            run_ffmpeg([
                "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(frame_png),
                "-i", str(crop_png),
                "-filter_complex", vf,
                "-map", "[vout]", "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                str(seg_mp4),
            ])
            panel_segs.append(seg_mp4)

        p_cta = render_html_to_png(
            build_cta_html(
                masthead_uri=masthead_uri,
                kicker="DAILY JOURNAL",
                headline_line1="Free daily Go brief",
                headline_line2="& playable boards",
                subcopy="Pro game reviews, daily tsumego, and original Go comics.",
                button_text="Read Free  →  Link in Bio",
                footer_text="gofellow.substack.com  ·  English & Korean",
            ),
            tmp / "comic_cta.png", tmp,
        )
        seg_cta = tmp / "seg_cta.mp4"
        run_ffmpeg([
            "-loop", "1", "-framerate", str(FPS), "-t", f"{d_cta:.3f}", "-i", str(p_cta),
            "-vf", "format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-an", str(seg_cta),
        ])

        all_segs = [*panel_segs, seg_cta]
        v_inputs: List[str] = []
        for s in all_segs:
            v_inputs.extend(["-i", str(s)])

        # Compute exact transition offsets
        v_filters: List[str] = []
        for idx in range(5):
            v_filters.append(f"[{idx}:v]settb=AVTB,fps={FPS}[vp{idx}]")
        offsets: List[float] = []
        cur_lbl = "vp0"
        cur_end = d_panels[0]
        for idx in range(1, 4):
            off = cur_end - xfade_panel
            offsets.append(off)
            nxt = f"vx{idx}"
            v_filters.append(f"[{cur_lbl}][vp{idx}]xfade=transition=smoothleft:duration={xfade_panel:.3f}:offset={off:.3f}[{nxt}]")
            cur_end = off + d_panels[idx]
            cur_lbl = nxt

        cta_off = cur_end - xfade_cta
        offsets.append(cta_off)
        v_filters.append(
            f"[{cur_lbl}][vp4]xfade=transition=fade:duration={xfade_cta:.3f}:offset={cta_off:.3f},"
            f"trim=0:{total_dur:.3f},setpts=PTS-STARTPTS,format=yuv420p[vout]"
        )

        # Sync KaTrain WAV clicks to exact computed transition offsets
        events: List[Tuple[str, float, float]] = [
            ("stone1.wav", 0.15, 0.50),
            ("stone2.wav", offsets[0], 0.52),
            ("stone4.wav", offsets[1], 0.52),
            ("stone5.wav", offsets[2], 0.52),
            ("stone3.wav", offsets[3], 0.58),
        ]
        a_inputs, a_filter, _ = build_audio_mix_args(events, total_dur)
        n_v = len(all_segs)
        shifted_a_filter = re.sub(r"\[(\d+):a\]", lambda m: f"[{int(m.group(1)) + n_v}:a]", a_filter)

        run_ffmpeg([
            *v_inputs, *a_inputs,
            "-filter_complex", ";".join(v_filters) + ";" + shifted_a_filter,
            "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total_dur:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart",
            str(out_path),
        ])

        # Export 5-image carousel if requested
        carousel_files: List[str] = []
        if args.carousel_dir:
            cdir = Path(args.carousel_dir).resolve()
            cdir.mkdir(parents=True, exist_ok=True)
            for idx, cp in enumerate(panel_crops, start=1):
                panel_uri = load_data_uri(cp)
                out_c = cdir / f"0{idx}.png"
                render_html_to_png(build_carousel_panel_html(panel_uri, idx, 4), out_c, tmp, size=(1080, 1080))
                carousel_files.append(str(out_c))
            out_cta = cdir / "05_cta.png"
            render_html_to_png(build_carousel_cta_html(masthead_uri), out_cta, tmp, size=(1080, 1080))
            carousel_files.append(str(out_cta))

    stats = verify_mp4(out_path, min_dur=15.5, max_dur=19.0)
    print(json.dumps({
        "status": "ok",
        "template": "comic",
        "offsets": [round(o, 2) for o in offsets],
        "carousel_count": len(carousel_files),
        **stats,
    }, indent=2))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Go Fellow 9:16 Vertical Promo Reel Generator (v2 Sumi-e)")
    sub = p.add_subparsers(dest="cmd", required=True)

    pq = sub.add_parser("quiz", help="Template A: Complete-Explanation Tsumego reel (v3, 30–40s)")
    pq.add_argument("--html", help="Path to tsumego HTML to auto-parse INIT_B, INIT_W, crop, trap & solution variations")
    pq.add_argument("--trap-key", default="trap2", help="Trap variation key in HTML VARIATIONS (default: trap2)")
    pq.add_argument("--solution-key", default="main", help="Solution variation key in HTML VARIATIONS (default: main)")
    pq.add_argument("--init-b", help="Comma-separated initial Black stones (e.g. P16,Q16)")
    pq.add_argument("--init-w", help="Comma-separated initial White stones")
    pq.add_argument("--crop", help="Crop range e.g. 'L..T,19..10'")
    pq.add_argument("--trap-moves", help="Trap moves e.g. 'B:Q13,W:Q15,B:S16,W:S14'")
    pq.add_argument("--solution-moves", help="Solution moves e.g. 'B:Q15,W:Q14,B:Q13,W:S13,B:T14,W:S16,B:S17'")
    pq.add_argument("--markers", default="", help="Optional empty-point markers")
    pq.add_argument("--masthead", default=str(DEFAULT_MASTHEAD), help="4:1 sumi-e masthead banner JPEG")
    pq.add_argument("--kicker", default="DAILY TSUMEGO · ISSUE 03")
    pq.add_argument("--hook", default="Black to play · Win the corner race")
    pq.add_argument("--hook-trap", default="Why the natural move fails")
    pq.add_argument("--hook-solution", default="How Black wins the capturing race")
    pq.add_argument("--trap-kicker", default="COMMON TRAP · WRONG TRY")
    pq.add_argument("--solution-kicker", default="SOLUTION · WINNING SEQUENCE")
    pq.add_argument("--trap-badge", default="× White wins the race")
    pq.add_argument("--solution-badge", default="✓ White is dead · Black wins")
    pq.add_argument("--sub-setup", default="Pause and find Black’s vital first move.")
    pq.add_argument("--sub-trap-1", default="Connecting passively lets White steal the vital center.")
    pq.add_argument("--sub-trap-2", default="White strikes back on the edge. Black runs out of liberties.")
    pq.add_argument("--sub-sol-1", default="Strike the vital center first to split White apart.")
    pq.add_argument("--sub-sol-2", default="Connect solidly inside as White’s liberties collapse.")
    pq.add_argument("--sub-sol-3", default="Seal the corner calmly. White is dead.")
    pq.add_argument("--vo-1", default="Black to play. Can you win this corner capturing race? Pause and find the vital first move.")
    pq.add_argument("--vo-2", default="Connecting passively lets White steal the vital center point.")
    pq.add_argument("--vo-3", default="White strikes back on the edge, and Black runs out of liberties.")
    pq.add_argument("--vo-4", default="Instead, strike the vital center first to split White apart.")
    pq.add_argument("--vo-5", default="Connect solidly inside as White’s liberties collapse.")
    pq.add_argument("--vo-6", default="Then seal the corner calmly. White is dead, and Black wins the race.")
    pq.add_argument("--vo-7", default="Did you find it? Play this puzzle yourself and subscribe to Go Fellow free—link in bio.")
    pq.add_argument("--takeaway", default="Seize the vital center before sealing the edge.")
    pq.add_argument("--cta-prompt", default="Did you find it?")
    pq.add_argument("--cta-body", default="Try this board yourself & get\ntoday’s free pro game review.")
    pq.add_argument("--cta-button", default="Subscribe to Go Fellow · Link in bio")
    pq.add_argument("--voice", default=DEFAULT_TTS_VOICE, help="edge-tts voice name (default: en-US-AndrewNeural)")
    pq.add_argument("--tts-rate", default=DEFAULT_TTS_RATE, help="edge-tts speech rate (default: -4%%)")
    pq.add_argument("--no-voiceover", action="store_true", help="Disable edge-tts voiceover (SFX only)")
    pq.add_argument("--out", required=True, help="Output MP4 path")
    pq.set_defaults(func=render_quiz)

    pc = sub.add_parser("comic", help="Template B: 4-panel comic Ken Burns reel (17.0s) + carousel or voiced news+comic reel")
    pc.add_argument("--image", default=str(DEFAULT_COMIC_EN), help="2x2 4-panel comic image path")
    pc.add_argument("--masthead", default=str(DEFAULT_MASTHEAD), help="4:1 sumi-e masthead banner JPEG")
    pc.add_argument("--dialogue-json", default="", help="Optional dialogue JSON for voiced News Intro + 4-panel comic reel")
    pc.add_argument("--tts-cache-dir", default="", help="Optional directory containing pre-synthesized TTS MP3 clips")
    pc.add_argument("--chrome-profile", default="/tmp/chrome_qa_profile_c", help="Headless Chrome user-data-dir")
    pc.add_argument("--carousel-dir", default="", help="Optional directory to export 01.png..05_cta.png")
    pc.add_argument("--out", required=True, help="Output MP4 path")
    pc.set_defaults(func=render_comic)

    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
