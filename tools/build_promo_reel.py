#!/usr/bin/env python3
"""Go Fellow 9:16 Vertical Promo Reel Generator (CPU-only, ffmpeg + KaTrain WAV).

Zero third-party Python dependencies required (standard library + /usr/local/bin/ffmpeg).
Follows PROMO_RULES.md:
  - Template A (`quiz`): 17s (3s hook -> 5s countdown -> 5s reveal/hint -> 4s CTA)
  - Template B (`comic`): 17s (4 panels x 3.5s -> 3s CTA) + optional 5-image carousel export
  - Audio: KaTrain MIT studio WAV stone sounds only (`assets/sounds/`)
  - No AI win-rate narration or coordinate reading.

Examples:
  python3 tools/build_promo_reel.py quiz \
    --image 샘플/서브스택/데일리-제3호/tsumego-issue-03-problem-en.png \
    --hook "Black to kill — can you find the vital point?" \
    --kicker "DAILY TSUMEGO · ISSUE 03" \
    --reveal-text "Outside moves walk straight into White's counter." \
    --out promo/2026-12-26/reel_today.mp4

  python3 tools/build_promo_reel.py comic \
    --image 샘플/서브스택/데일리-제3호/issue-03-comic-4panel-en.jpg \
    --out promo/2026-12-26/reel_comic.mp4 \
    --carousel-dir promo/2026-12-26/carousel
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOUNDS_DIR = ROOT / "assets" / "sounds"

# Locate ffmpeg binary
FFMPEG = shutil.which("ffmpeg") or "/usr/local/bin/ffmpeg"

# macOS fonts (verified on Intel iMac)
FONT_SERIF_BOLD = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
FONT_SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
FONT_SANS = "/System/Library/Fonts/Supplemental/Arial.ttf"

# Go Fellow brand palette
BG_PAPER = "0xF9FAF6"
BG_DARK = "0x171614"
ACCENT_TEAL = "0x1B5E5A"
BRONZE = "0x8C6239"
TEXT_INK = "0x171614"
TEXT_MUTED = "0x5C574E"
TEXT_WHITE = "0xFFFFFF"

W, H = 1080, 1920
FPS = 30


def esc_drawtext(text: str) -> str:
    """Escape text for ffmpeg drawtext filter with expansion=none."""
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\’")
        .replace(",", "\\,")
    )


def wrap_lines(text: str, max_chars: int = 28) -> str:
    """Simple word-wrap using newline for ffmpeg drawtext."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= max_chars:
            cur = (cur + " " + w).strip()
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def pick_font(path: str) -> str:
    for p in (path, FONT_SERIF, FONT_SANS):
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"No usable font found (checked {path}, {FONT_SERIF}, {FONT_SANS})")


def run_ffmpeg(args: list[str]) -> None:
    if not os.path.exists(FFMPEG):
        raise FileNotFoundError(f"ffmpeg binary not found at {FFMPEG}")
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\nCMD: {' '.join(cmd)}\nSTDERR: {res.stderr}")


def build_audio_track(events: list[tuple[float, str, float]], total_dur: float, out_wav: Path) -> None:
    """Mix KaTrain WAV stone sound events [(time_sec, filename, volume), ...] onto silent track."""
    inputs = ["-f", "lavfi", "-t", f"{total_dur:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
    filter_parts = ["[0:a]volume=1.0[base]"]
    labels = ["[base]"]

    valid_idx = 1
    for t_sec, fname, vol in events:
        wav_path = SOUNDS_DIR / fname
        if not wav_path.exists():
            continue
        ms = int(round(t_sec * 1000))
        inputs += ["-i", str(wav_path)]
        lbl = f"[s{valid_idx}]"
        filter_parts.append(
            f"[{valid_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.2f},adelay={ms}|{ms}{lbl}"
        )
        labels.append(lbl)
        valid_idx += 1

    if valid_idx == 1:
        # Pure silence fallback if sounds missing
        run_ffmpeg([*inputs, "-c:a", "pcm_s16le", str(out_wav)])
        return

    filter_parts.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,"
        f"alimiter=limit=0.92[aout]"
    )
    run_ffmpeg([
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[aout]",
        "-c:a", "pcm_s16le",
        "-ar", "44100",
        "-ac", "2",
        "-t", f"{total_dur:.2f}",
        str(out_wav),
    ])


def build_quiz_reel(args: argparse.Namespace) -> None:
    """Template A: 17s 9:16 quiz reel (3s hook -> 5s countdown -> 5s reveal -> 4s CTA)."""
    total_dur = 17.0
    img_path = Path(args.image).resolve()
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    f_serif_b = pick_font(FONT_SERIF_BOLD)
    f_serif = pick_font(FONT_SERIF)
    f_sans = pick_font(FONT_SANS)

    kicker_txt = esc_drawtext(args.kicker)
    hook_txt = esc_drawtext(wrap_lines(args.hook, 26))
    reveal_txt = esc_drawtext(wrap_lines(args.reveal_text, 30))
    cta_title = esc_drawtext("Play the full\ninteractive board free")
    cta_sub = esc_drawtext("Link in bio · Go Fellow")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        audio_wav = tmp / "audio.wav"
        # Gentle KaTrain stone ticks during countdown + decisive stones on reveal
        sound_events = [
            (0.25, "stone1.wav", 0.72),
            (3.00, "stone2.wav", 0.35),
            (4.00, "stone3.wav", 0.35),
            (5.00, "stone4.wav", 0.35),
            (6.00, "stone5.wav", 0.35),
            (7.00, "stone2.wav", 0.35),
            (8.20, "stone1.wav", 0.80),
            (9.10, "stone4.wav", 0.80),
            (10.00, "capturing.wav", 0.75),
            (13.10, "stone3.wav", 0.65),
        ]
        build_audio_track(sound_events, total_dur, audio_wav)

        # Build visual filter graph on a clean hanji-cream 1080x1920 canvas
        # Split multi-line hook & reveal so every line is perfectly centered
        hook_lines = wrap_lines(args.hook, 26).split("\n")
        reveal_lines = wrap_lines(args.reveal_text, 30).split("\n")
        hook_filters = [
            f"drawtext=fontfile='{f_serif_b}':text='{esc_drawtext(ln)}':expansion=none:fontsize=50:"
            f"fontcolor={TEXT_INK}:x=(w-text_w)/2:y={278 + i * 64}:enable='lt(t,13.0)'"
            for i, ln in enumerate(hook_lines)
        ]
        reveal_filters = [
            f"drawtext=fontfile='{f_serif}':text='{esc_drawtext(ln)}':expansion=none:fontsize=36:"
            f"fontcolor={TEXT_INK}:x=(w-text_w)/2:y={1542 + i * 48}:enable='gte(t,8.0)*lt(t,13.0)'"
            for i, ln in enumerate(reveal_lines)
        ]

        vf_parts = [
            f"scale=940:940:force_original_aspect_ratio=decrease",
            f"pad=940:940:(ow-iw)/2:(oh-ih)/2:color={BG_PAPER}",
            f"pad={W}:{H}:(ow-iw)/2:470:color={BG_PAPER}",
            # Subtle top teal accent rule
            f"drawbox=x=0:y=0:w={W}:h=18:color={ACCENT_TEAL}:t=fill",
            # Brand header
            f"drawtext=fontfile='{f_serif_b}':text='GO FELLOW':fontsize=38:fontcolor={TEXT_INK}:"
            f"x=(w-text_w)/2:y=118",
            f"drawtext=fontfile='{f_sans}':text='{kicker_txt}':fontsize=24:fontcolor={BRONZE}:"
            f"x=(w-text_w)/2:y=176",
            # Subtle divider under header
            f"drawbox=x=180:y=226:w=720:h=2:color=0xE5E1D8:t=fill",
            # Top Hook text (0-13s, centered per line)
            *hook_filters,
            # Phase 1 subtle prompt (0-3s)
            f"drawbox=x=210:y=1470:w=660:h=100:color=0xEEF5F4:t=fill:enable='lt(t,3.0)'",
            f"drawtext=fontfile='{f_sans}':text='Study the position — 5s countdown next':"
            f"fontsize=30:fontcolor={ACCENT_TEAL}:x=(w-text_w)/2:y=1505:enable='lt(t,3.0)'",
            # Phase 2 Countdown (3-8s, half-open intervals so digits NEVER overlap)
            f"drawbox=x=420:y=1458:w=240:h=150:color={ACCENT_TEAL}:t=fill:enable='gte(t,3.0)*lt(t,8.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='5':fontsize=92:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=1490:enable='gte(t,3.0)*lt(t,4.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='4':fontsize=92:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=1490:enable='gte(t,4.0)*lt(t,5.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='3':fontsize=92:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=1490:enable='gte(t,5.0)*lt(t,6.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='2':fontsize=92:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=1490:enable='gte(t,6.0)*lt(t,7.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='1':fontsize=92:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=1490:enable='gte(t,7.0)*lt(t,8.0)'",
            f"drawtext=fontfile='{f_sans}':text='PAUSE TO READ IT OUT':fontsize=24:fontcolor={TEXT_MUTED}:"
            f"x=(w-text_w)/2:y=1640:enable='gte(t,3.0)*lt(t,8.0)'",
            # Phase 3 Hint / Reveal card (8-13s, centered per line)
            f"drawbox=x=90:y=1460:w=900:h=210:color=0xEEF5F4:t=fill:enable='gte(t,8.0)*lt(t,13.0)'",
            f"drawbox=x=90:y=1460:w=10:h=210:color={ACCENT_TEAL}:t=fill:enable='gte(t,8.0)*lt(t,13.0)'",
            f"drawtext=fontfile='{f_sans}':text='WATCH FOR THE TRAP':fontsize=24:fontcolor={BRONZE}:"
            f"x=(w-text_w)/2:y=1492:enable='gte(t,8.0)*lt(t,13.0)'",
            *reveal_filters,
            # Phase 4 Full-screen CTA Card (13-17s, centered per line)
            f"drawbox=x=0:y=0:w={W}:h={H}:color={BG_DARK}:t=fill:enable='gte(t,13.0)'",
            f"drawbox=x=0:y=0:w={W}:h=18:color={ACCENT_TEAL}:t=fill:enable='gte(t,13.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='GO FELLOW':fontsize=42:fontcolor=0xD8B66D:"
            f"x=(w-text_w)/2:y=680:enable='gte(t,13.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='Play the full':fontsize=62:fontcolor={TEXT_WHITE}:"
            f"x=(w-text_w)/2:y=800:enable='gte(t,13.0)'",
            f"drawtext=fontfile='{f_serif_b}':text='interactive board free':fontsize=62:fontcolor={TEXT_WHITE}:"
            f"x=(w-text_w)/2:y=878:enable='gte(t,13.0)'",
            f"drawbox=x=240:y=1040:w=600:h=100:color={ACCENT_TEAL}:t=fill:enable='gte(t,13.0)'",
            f"drawtext=fontfile='{f_sans}':text='Try It Free  ->  Link in Bio':fontsize=36:fontcolor={TEXT_WHITE}:"
            f"x=(w-text_w)/2:y=1073:enable='gte(t,13.0)'",
            f"drawtext=fontfile='{f_sans}':text='{cta_sub}':fontsize=26:fontcolor=0xC8C1B4:"
            f"x=(w-text_w)/2:y=1195:enable='gte(t,13.0)'",
            # Subtle footer during main play (0-13s)
            f"drawtext=fontfile='{f_sans}':text='gofellow.substack.com  ·  Free daily Go brief':"
            f"fontsize=24:fontcolor={TEXT_MUTED}:x=(w-text_w)/2:y=1795:enable='lt(t,13.0)'",
        ]

        run_ffmpeg([
            "-loop", "1",
            "-t", f"{total_dur:.2f}",
            "-i", str(img_path),
            "-i", str(audio_wav),
            "-vf", ",".join(vf_parts),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "22",
            "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-movflags", "+faststart",
            "-shortest",
            str(out_path),
        ])

    print(f"[OK] Quiz reel created: {out_path} ({out_path.stat().st_size:,} bytes)")


def build_comic_reel(args: argparse.Namespace) -> None:
    """Template B: 17s 9:16 4-panel comic reel (3.5s/panel + 3s CTA)."""
    panel_dur = 3.5
    cta_dur = 3.0
    total_dur = panel_dur * 4 + cta_dur

    img_path = Path(args.image).resolve()
    if not img_path.exists():
        raise FileNotFoundError(f"Comic image not found: {img_path}")
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    f_serif_b = pick_font(FONT_SERIF_BOLD)
    f_sans = pick_font(FONT_SANS)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        # Split 2x2 comic into 4 clean panels with slight inner trim to avoid outer frame bleed
        coords = [
            ("p1", "iw/2:ih/2:0:0"),
            ("p2", "iw/2:ih/2:iw/2:0"),
            ("p3", "iw/2:ih/2:0:ih/2"),
            ("p4", "iw/2:ih/2:iw/2:ih/2"),
        ]
        panels: list[Path] = []
        for idx, (name, crop_expr) in enumerate(coords, start=1):
            p_out = tmp / f"{name}.png"
            run_ffmpeg([
                "-i", str(img_path),
                "-vf", (
                    f"crop={crop_expr},"
                    f"scale=960:960:force_original_aspect_ratio=decrease,"
                    f"pad=960:960:(ow-iw)/2:(oh-ih)/2:color={BG_PAPER},"
                    f"pad={W}:{H}:(ow-iw)/2:440:color={BG_PAPER},"
                    f"drawbox=x=0:y=0:w={W}:h=18:color={ACCENT_TEAL}:t=fill,"
                    f"drawtext=fontfile='{f_serif_b}':text='GO FELLOW':fontsize=38:fontcolor={TEXT_INK}:x=(w-text_w)/2:y=118,"
                    f"drawtext=fontfile='{f_sans}':text='GO KALEIDOSCOPE  ·  4-PANEL COMIC':fontsize=24:fontcolor={BRONZE}:x=(w-text_w)/2:y=176,"
                    f"drawbox=x=180:y=226:w=720:h=2:color=0xE5E1D8:t=fill,"
                    f"drawtext=fontfile='{f_sans}':text='Panel {idx} / 4':fontsize=30:fontcolor={ACCENT_TEAL}:x=(w-text_w)/2:y=1475,"
                    f"drawtext=fontfile='{f_sans}':text='gofellow.substack.com  ·  Free daily Go brief':fontsize=24:fontcolor={TEXT_MUTED}:x=(w-text_w)/2:y=1795"
                ),
                str(p_out),
            ])
            panels.append(p_out)

        cta_png = tmp / "cta.png"
        run_ffmpeg([
            "-f", "lavfi", "-i", f"color=c={BG_DARK}:s={W}x{H}:d=1",
            "-frames:v", "1",
            "-vf", (
                f"drawbox=x=0:y=0:w={W}:h=18:color={ACCENT_TEAL}:t=fill,"
                f"drawtext=fontfile='{f_serif_b}':text='GO FELLOW':fontsize=42:fontcolor=0xD8B66D:x=(w-text_w)/2:y=700,"
                f"drawtext=fontfile='{f_serif_b}':text='Free daily Go brief':fontsize=60:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=820,"
                f"drawtext=fontfile='{f_serif_b}':text='— Go Fellow':fontsize=56:fontcolor=0xE5E1D8:x=(w-text_w)/2:y=900,"
                f"drawbox=x=240:y=1060:w=600:h=100:color={ACCENT_TEAL}:t=fill,"
                f"drawtext=fontfile='{f_sans}':text='Read Free  ->  Link in Bio':fontsize=36:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=1093"
            ),
            str(cta_png),
        ])

        # Optional Friday 5-image carousel export
        if args.carousel_dir:
            cdir = Path(args.carousel_dir).resolve()
            cdir.mkdir(parents=True, exist_ok=True)
            for idx, (name, crop_expr) in enumerate(coords, start=1):
                run_ffmpeg([
                    "-i", str(img_path),
                    "-vf", f"crop={crop_expr},scale=1080:1080:force_original_aspect_ratio=decrease,pad=1080:1080:(ow-iw)/2:(oh-ih)/2:color={BG_PAPER}",
                    str(cdir / f"0{idx}.png"),
                ])
            run_ffmpeg([
                "-f", "lavfi", "-i", f"color=c={BG_DARK}:s=1080x1080:d=1",
                "-frames:v", "1",
                "-vf", (
                    f"drawbox=x=0:y=0:w=1080:h=16:color={ACCENT_TEAL}:t=fill,"
                    f"drawtext=fontfile='{f_serif_b}':text='GO FELLOW':fontsize=40:fontcolor=0xD8B66D:x=(w-text_w)/2:y=320,"
                    f"drawtext=fontfile='{f_serif_b}':text='Free daily Go brief':fontsize=56:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=425,"
                    f"drawtext=fontfile='{f_serif_b}':text='& playable boards':fontsize=56:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=500,"
                    f"drawbox=x=260:y=650:w=560:h=90:color={ACCENT_TEAL}:t=fill,"
                    f"drawtext=fontfile='{f_sans}':text='Link in Bio':fontsize=36:fontcolor={TEXT_WHITE}:x=(w-text_w)/2:y=678"
                ),
                str(cdir / "05_cta.png"),
            ])
            print(f"[OK] Carousel exported (5 PNGs): {cdir}")

        audio_wav = tmp / "audio.wav"
        build_audio_track([
            (0.15, "stone1.wav", 0.65),
            (3.55, "stone2.wav", 0.65),
            (7.05, "stone3.wav", 0.65),
            (10.55, "stone4.wav", 0.65),
            (14.10, "stone5.wav", 0.60),
        ], total_dur, audio_wav)

        # Render each slide clip then concat cleanly
        concat_list = tmp / "list.txt"
        lines = []
        for idx, (png, dur) in enumerate([
            (panels[0], panel_dur),
            (panels[1], panel_dur),
            (panels[2], panel_dur),
            (panels[3], panel_dur),
            (cta_png, cta_dur),
        ], start=1):
            clip = tmp / f"clip_{idx}.mp4"
            run_ffmpeg([
                "-loop", "1", "-t", f"{dur:.2f}", "-i", str(png),
                "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                "-pix_fmt", "yuv420p", "-r", str(FPS),
                str(clip),
            ])
            lines.append(f"file '{clip}'")
        concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")

        video_only = tmp / "video.mp4"
        run_ffmpeg([
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c", "copy", str(video_only),
        ])
        run_ffmpeg([
            "-i", str(video_only),
            "-i", str(audio_wav),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
            "-movflags", "+faststart",
            "-shortest",
            str(out_path),
        ])

    print(f"[OK] Comic reel created: {out_path} ({out_path.stat().st_size:,} bytes)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Go Fellow 9:16 Promo Reel Builder (ffmpeg + KaTrain WAV)")
    sub = ap.add_subparsers(dest="mode", required=True)

    pq = sub.add_parser("quiz", help="Template A: Tsumego / Next Move quiz reel (17s)")
    pq.add_argument("--image", required=True, help="Problem PNG image path")
    pq.add_argument("--hook", required=True, help="Short 1-line English hook")
    pq.add_argument("--kicker", default="DAILY TSUMEGO", help="Small header label")
    pq.add_argument("--reveal-text", default="Try the full turn-based board & traps free.", help="Hint/reveal text (no coordinates)")
    pq.add_argument("--out", required=True, help="Output MP4 path")

    pc = sub.add_parser("comic", help="Template B: 4-panel comic reel (17s)")
    pc.add_argument("--image", required=True, help="2x2 English comic JPG/PNG path")
    pc.add_argument("--out", required=True, help="Output MP4 path")
    pc.add_argument("--carousel-dir", help="Optional output dir for 5-image IG carousel PNGs")

    args = ap.parse_args()
    try:
        if args.mode == "quiz":
            build_quiz_reel(args)
        elif args.mode == "comic":
            build_comic_reel(args)
        return 0
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
