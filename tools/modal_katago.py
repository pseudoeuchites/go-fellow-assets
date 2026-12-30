#!/usr/bin/env python3
"""Go Fellow — Modal Cloud T4 GPU KataGo v1.19.0 (b18) Analyzer.

Supports:
  - 2-pass hybrid analysis (Pass 1 full scan + Pass 2 deep re-analysis of top turning points)
  - Optional 1-pass mode (--one-pass) to minimize GPU cost
  - Optional ownership map (--include-ownership / --no-ownership)
  - Auto scale-to-zero immediately after each run (min_containers=0, scaledown_window=2, single_use_containers=True)
  - Exact Go Fellow `katago_analysis.json` schema compatible with `inject_katago_review.py`
    and `go_rules_facts.py`

Usage (one game):
  .venv-modal/bin/modal run tools/modal_katago.py \
    --sgf 샘플/서브스택/데일리-제4호/2026-12-29_jialeague_tuojiaxi_wangxinghao.sgf \
    --out 샘플/서브스택/데일리-제4호/katago_analysis.json

Cost-saving 1-pass example:
  .venv-modal/bin/modal run tools/modal_katago.py \
    --sgf path/to/game.sgf --out path/to/katago_analysis.json \
    --one-pass --pass1-visits 200 --no-ownership
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import modal

# Modal T4 GPU approximate on-demand rate (USD per second)
T4_USD_PER_SEC = 0.59 / 3600.0
KATAGO_VERSION = "v1.19.0"
KATAGO_MODEL_NAME = "kata1-b18c384nbt-s9996604416-d4316597426.bin.gz"
KATAGO_ZIP_URL = (
    f"https://github.com/lightvector/KataGo/releases/download/"
    f"{KATAGO_VERSION}/katago-{KATAGO_VERSION}-opencl-linux-x64.zip"
)
KATAGO_MODEL_URL = (
    f"https://media.katagotraining.org/uploaded/networks/models/kata1/{KATAGO_MODEL_NAME}"
)

app = modal.App("gofellow-katago")
katago_cache_vol = modal.Volume.from_name("gofellow-katago-cache", create_if_missing=True)

katago_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "ocl-icd-libopencl1",
        "wget",
        "unzip",
        "ca-certificates",
    )
    .run_commands(
        "apt-get -qq update && (apt-get -qq install -y libzip4t64 || apt-get -qq install -y libzip5 || apt-get -qq install -y libzip4)",
        "mkdir -p /etc/OpenCL/vendors && echo 'libnvidia-opencl.so.1' > /etc/OpenCL/vendors/nvidia.icd",
        "mkdir -p /opt/katago",
        f'wget -q -O /opt/katago/katago.zip "{KATAGO_ZIP_URL}"',
        "unzip -qo /opt/katago/katago.zip -d /opt/katago",
        "rm -f /opt/katago/katago.zip",
        "chmod +x /opt/katago/katago",
        "cd /opt/katago && if ./katago version >/dev/null 2>&1; then ln -sf /opt/katago/katago /opt/katago/katago-bin; else ./katago --appimage-extract >/dev/null && mv /opt/katago/katago /opt/katago/katago.appimage && ln -sf /opt/katago/squashfs-root/AppRun /opt/katago/katago && ln -sf /opt/katago/squashfs-root/AppRun /opt/katago/katago-bin; fi",
        f'wget -q -O /opt/katago/model.bin.gz "{KATAGO_MODEL_URL}"',
        "/opt/katago/katago version",
    )
)

COLS = "ABCDEFGHJKLMNOPQRST"


def _sgf_to_gtp(xy: str, size: int) -> str:
    if not xy or (size == 19 and xy.lower() == "tt"):
        return "pass"
    x = ord(xy[0].lower()) - ord("a")
    y = ord(xy[1].lower()) - ord("a")
    if x < 0 or y < 0 or x >= size or y >= size:
        return "pass"
    return f"{COLS[x]}{size - y}"


def _read_sgf_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr", "gb18030", "gbk", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def _parse_sgf_main_branch(sgf_text: str) -> Dict[str, Any]:
    n = len(sgf_text)
    i = 0

    def skip_ws(pos: int) -> int:
        while pos < n and sgf_text[pos].isspace():
            pos += 1
        return pos

    def parse_value(pos: int) -> Tuple[str, int]:
        pos += 1
        out: List[str] = []
        while pos < n:
            ch = sgf_text[pos]
            if ch == "\\" and pos + 1 < n:
                nxt = sgf_text[pos + 1]
                if nxt in ("\n", "\r"):
                    pos += 3 if (nxt == "\r" and pos + 2 < n and sgf_text[pos + 2] == "\n") else 2
                    continue
                out.append(nxt)
                pos += 2
                continue
            if ch == "]":
                return "".join(out), pos + 1
            out.append(ch)
            pos += 1
        return "".join(out), pos

    def skip_subtree(pos: int) -> int:
        depth = 0
        while pos < n:
            ch = sgf_text[pos]
            if ch == "[":
                _, pos = parse_value(pos)
                continue
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return pos + 1
            pos += 1
        return pos

    while i < n and sgf_text[i] != "(":
        i += 1
    if i >= n:
        raise ValueError("No SGF game tree '(' found.")
    i += 1

    nodes: List[Dict[str, List[str]]] = []
    while i < n:
        i = skip_ws(i)
        if i >= n:
            break
        ch = sgf_text[i]
        if ch == ";":
            i += 1
            node: Dict[str, List[str]] = {}
            while i < n:
                i = skip_ws(i)
                if i >= n:
                    break
                if sgf_text[i] in (";", "(", ")"):
                    break
                k_start = i
                while i < n and sgf_text[i].isalpha():
                    i += 1
                key = sgf_text[k_start:i]
                if not key:
                    i += 1
                    continue
                vals: List[str] = []
                while True:
                    i = skip_ws(i)
                    if i < n and sgf_text[i] == "[":
                        val, i = parse_value(i)
                        vals.append(val)
                    else:
                        break
                node[key] = node.get(key, []) + vals
            nodes.append(node)
        elif ch == "(":
            # Follow the first branch only; ignore sibling variations
            if any(("B" in nd or "W" in nd) for nd in nodes):
                i = skip_subtree(i)
            else:
                i += 1
        elif ch == ")":
            break
        else:
            i += 1

    root = nodes[0] if nodes else {}
    size = int(root.get("SZ", ["19"])[0]) if root.get("SZ") else 19
    km_raw = root.get("KM", ["6.5"])[0] if root.get("KM") else "6.5"
    try:
        komi = float(km_raw)
    except ValueError:
        komi = 6.5
    ru_raw = (root.get("RU", [""])[0] if root.get("RU") else "").lower()

    initial_stones: List[List[str]] = []
    for nd in nodes[:1]:
        for pt in nd.get("AB", []):
            initial_stones.append(["B", _sgf_to_gtp(pt, size)])
        for pt in nd.get("AW", []):
            initial_stones.append(["W", _sgf_to_gtp(pt, size)])

    moves: List[List[str]] = []
    for nd in nodes:
        if "B" in nd:
            moves.append(["B", _sgf_to_gtp(nd["B"][0], size)])
        elif "W" in nd:
            moves.append(["W", _sgf_to_gtp(nd["W"][0], size)])

    return {
        "size": size,
        "komi": komi,
        "ru_raw": ru_raw,
        "initial_stones": initial_stones,
        "moves": moves,
    }


def _detect_rules(ru_raw: str, komi: float, override: str) -> str:
    if override and override != "auto":
        return override
    if "chin" in ru_raw or "cn" in ru_raw:
        return "chinese"
    if "jap" in ru_raw or "jp" in ru_raw:
        return "japanese"
    if "kor" in ru_raw or "kr" in ru_raw:
        return "korean"
    if "aga" in ru_raw:
        return "aga"
    return "chinese" if abs(komi - 7.5) < 1e-6 else "korean"


def _run_katago_batch(
    queries: List[Dict[str, Any]],
    cfg_text: str,
) -> Dict[int, Dict[str, Any]]:
    cfg_path = Path("/tmp/analysis.cfg")
    cfg_path.write_text(cfg_text, encoding="utf-8")
    payload = "\n".join(json.dumps(q) for q in queries) + "\n"
    proc = subprocess.run(
        [
            "/opt/katago/katago",
            "analysis",
            "-config",
            str(cfg_path),
            "-model",
            "/opt/katago/model.bin.gz",
        ],
        input=payload,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout)[-2000:]
        raise RuntimeError(f"KataGo analysis failed (rc={proc.returncode}):\n{tail}")
    turns: Dict[int, Dict[str, Any]] = {}
    for line in proc.stdout.splitlines():
        s = line.strip()
        if s.startswith("{"):
            obj = json.loads(s)
            if "turnNumber" in obj:
                turns[int(obj["turnNumber"])] = obj
    return turns


@app.function(
    image=katago_image,
    gpu="T4",
    volumes={"/root/.katago": katago_cache_vol},
    min_containers=0,
    scaledown_window=2,
    single_use_containers=True,
    timeout=900,
)
def analyze_game_gpu(
    size: int,
    komi: float,
    rules: str,
    initial_stones: List[List[str]],
    moves: List[List[str]],
    pass1_visits: int = 300,
    pass2_visits: int = 1200,
    top_turning_points: int = 18,
    drop_threshold: float = 6.0,
    two_pass: bool = True,
    include_ownership: bool = True,
) -> Dict[str, Any]:
    t0 = time.monotonic()

    cfg = (
        "numAnalysisThreads = 2\n"
        "numSearchThreadsPerAnalysisThread = 8\n"
        "nnCacheSizePowerOfTwo = 20\n"
        "nnMaxBatchSize = 32\n"
        "reportAnalysisWinratesAs = BLACK\n"
    )

    total_moves = len(moves)
    base_query = {
        "moves": moves,
        "rules": rules,
        "komi": komi,
        "boardXSize": size,
        "boardYSize": size,
        "includePolicy": False,
        "includeOwnership": include_ownership,
    }
    if initial_stones:
        base_query["initialStones"] = initial_stones

    # --- Pass 1: Full-game scan ---
    q1 = dict(base_query)
    q1["id"] = "gofellow_pass1"
    q1["analyzeTurns"] = list(range(0, total_moves + 1))
    q1["maxVisits"] = pass1_visits
    t_p1 = time.monotonic()
    turns = _run_katago_batch([q1], cfg)
    p1_sec = round(time.monotonic() - t_p1, 2)

    # Identify top turning points for Pass 2 deep re-analysis
    pass2_turns: List[int] = []
    p2_sec = 0.0
    if two_pass and pass2_visits > pass1_visits and total_moves > 0:
        deltas: List[Tuple[float, int]] = []
        prev_wr = None
        for t in range(0, total_moves + 1):
            info = turns.get(t)
            if not info:
                continue
            wr = info["rootInfo"]["winrate"] * 100.0
            if prev_wr is not None:
                deltas.append((abs(wr - prev_wr), t))
            prev_wr = wr
        deltas.sort(reverse=True)
        chosen = set()
        for delta, t in deltas:
            if len(chosen) >= top_turning_points and delta < drop_threshold:
                break
            chosen.add(t)
            if t > 0:
                chosen.add(t - 1)  # re-analyze pre-move state for exact AI best alternative
            if len(chosen) >= top_turning_points * 2:
                break
        pass2_turns = sorted(chosen)
        if pass2_turns:
            q2 = dict(base_query)
            q2["id"] = "gofellow_pass2"
            q2["analyzeTurns"] = pass2_turns
            q2["maxVisits"] = pass2_visits
            t_p2 = time.monotonic()
            deep_turns = _run_katago_batch([q2], cfg)
            p2_sec = round(time.monotonic() - t_p2, 2)
            for t, obj in deep_turns.items():
                turns[t] = obj

    winrates: List[Dict[str, Any]] = []
    recommendations: Dict[str, List[Dict[str, Any]]] = {}
    turning_points: List[Dict[str, Any]] = []
    ownership_map: Dict[str, List[float]] = {}

    prev_wr_val = None
    for t in range(0, total_moves + 1):
        info = turns.get(t)
        if not info:
            continue
        ri = info["rootInfo"]
        wr_black = round(ri["winrate"] * 100.0, 2)
        sl_black = round(ri["scoreLead"], 2)
        winrates.append({"move": t, "blackWinrate": wr_black, "blackScoreLead": sl_black})

        top_moves = [
            {
                "move": mi["move"],
                "blackWinrate": round(mi["winrate"] * 100.0, 2),
                "blackScoreLead": round(mi["scoreLead"], 2),
                "visits": mi["visits"],
                "pv": mi.get("pv", [])[:10],
            }
            for mi in info.get("moveInfos", [])[:3]
        ]
        recommendations[str(t)] = top_moves

        if include_ownership and "ownership" in info:
            ownership_map[str(t)] = [round(float(v), 3) for v in info["ownership"]]

        if prev_wr_val is not None and abs(wr_black - prev_wr_val) >= drop_threshold:
            delta = round(wr_black - prev_wr_val, 2)
            prev_best = recommendations.get(str(t - 1), [{}])[0]
            turning_points.append(
                {
                    "move": t,
                    "played": moves[t - 1][1],
                    "color": moves[t - 1][0],
                    "deltaBlackWinrate": delta,
                    "blackWinrateAfter": wr_black,
                    "blackScoreLeadAfter": sl_black,
                    "bestMove": prev_best.get("move"),
                    "pv": prev_best.get("pv", [])[:10],
                }
            )
        prev_wr_val = wr_black

    turning_points.sort(key=lambda x: abs(x["deltaBlackWinrate"]), reverse=True)
    gpu_sec = round(time.monotonic() - t0, 2)
    est_usd = gpu_sec * T4_USD_PER_SEC

    result: Dict[str, Any] = {
        "engine": f"KataGo {KATAGO_VERSION} (OpenCL, b18c384nbt, Modal T4)",
        "rules": rules,
        "analysisMode": "2-pass" if (two_pass and pass2_turns) else "1-pass",
        "pass1Visits": pass1_visits,
        "pass2Visits": pass2_visits if (two_pass and pass2_turns) else 0,
        "maxVisits": pass2_visits if (two_pass and pass2_turns) else pass1_visits,
        "komi": komi,
        "totalMoves": total_moves,
        "includeOwnership": include_ownership,
        "pass2Turns": pass2_turns,
        "winrates": winrates,
        "turningPoints": turning_points[:12],
        "recommendations": recommendations,
        "runtime": {
            "pass1Sec": p1_sec,
            "pass2Sec": p2_sec,
            "totalGpuSec": gpu_sec,
            "estimatedCostUsd": round(est_usd, 5),
            "estimatedCostCents": round(est_usd * 100.0, 3),
        },
    }
    if include_ownership:
        result["ownership"] = ownership_map
    try:
        katago_cache_vol.commit()
    except Exception:
        pass
    return result


@app.local_entrypoint()
def main(
    sgf: str,
    out: str = "",
    rules: str = "auto",
    pass1_visits: int = 300,
    pass2_visits: int = 1200,
    top_turning_points: int = 18,
    drop_threshold: float = 6.0,
    one_pass: bool = False,
    no_ownership: bool = False,
) -> None:
    sgf_path = Path(sgf)
    if not sgf_path.exists():
        raise FileNotFoundError(f"SGF not found: {sgf_path}")

    out_path = Path(out) if out else sgf_path.parent / "katago_analysis.json"
    parsed = _parse_sgf_main_branch(_read_sgf_text(sgf_path))
    detected_rules = _detect_rules(parsed["ru_raw"], parsed["komi"], rules)
    two_pass = not one_pass
    include_ownership = not no_ownership

    print(
        f"[Modal KataGo] SGF={sgf_path.name} | moves={len(parsed['moves'])} | "
        f"size={parsed['size']} | komi={parsed['komi']} | rules={detected_rules} | "
        f"mode={'2-pass' if two_pass else '1-pass'} "
        f"(p1={pass1_visits}, p2={pass2_visits if two_pass else 0}) | "
        f"ownership={include_ownership}"
    )

    t_wall = time.monotonic()
    result = analyze_game_gpu.remote(
        size=parsed["size"],
        komi=parsed["komi"],
        rules=detected_rules,
        initial_stones=parsed["initial_stones"],
        moves=parsed["moves"],
        pass1_visits=pass1_visits,
        pass2_visits=pass2_visits,
        top_turning_points=top_turning_points,
        drop_threshold=drop_threshold,
        two_pass=two_pass,
        include_ownership=include_ownership,
    )
    wall_sec = round(time.monotonic() - t_wall, 2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    rt = result["runtime"]
    print(
        f"[Modal KataGo] DONE -> {out_path} ({out_path.stat().st_size:,} bytes)\n"
        f"  turns={len(result['winrates'])} | turningPoints={len(result['turningPoints'])} | "
        f"pass2Turns={len(result['pass2Turns'])}\n"
        f"  GPU time: {rt['totalGpuSec']}s (p1={rt['pass1Sec']}s, p2={rt['pass2Sec']}s) | "
        f"wall={wall_sec}s\n"
        f"  Estimated T4 cost: ${rt['estimatedCostUsd']:.5f} ({rt['estimatedCostCents']:.3f}¢)"
    )
