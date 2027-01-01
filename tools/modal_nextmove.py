#!/usr/bin/env python3
"""Go Fellow — Modal T4 GPU KataGo 5-Choice 'Pro's Next Move' Analyzer.

Evaluates a real SGF position (turn N, 0-indexed = right before Move N+1) plus
each candidate move individually at deep visits (default 1,000 visits) on Modal T4 GPU,
returning exact winrate, scoreLead, scoreLoss, winrateDrop, 5-move counter-PV, and
deterministic rule facts (captures, atari, liberties) for every PV move.

Zero hallucination guarantee: every choice's scoreLoss, winrateDrop, and PV come
100% from dedicated per-candidate KataGo analysis.

Usage:
  .venv-modal/bin/modal run tools/modal_nextmove.py \
    --sgf 발행/데일리-제1호/2026-12-31_donghu_fantingyu_guzihao.sgf \
    --turn 100 \
    --candidates "R15,P16,S16,P15,Q14" \
    --visits 1000 \
    --out 발행/데일리-제1호/nextmove_katago.json
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import modal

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

app = modal.App("gofellow-katago-nextmove")
katago_cache_vol = modal.Volume.from_name("gofellow-katago-cache", create_if_missing=True)

katago_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ocl-icd-libopencl1", "wget", "unzip", "ca-certificates")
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


def _gtp_to_xy(gtp: str, size: int = 19) -> Tuple[int, int] | None:
    g = gtp.strip().upper()
    if not g or g == "PASS":
        return None
    col = COLS.find(g[0])
    if col < 0:
        return None
    row_num = int(g[1:])
    y = size - row_num
    if y < 0 or y >= size:
        return None
    return col, y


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
                if i >= n or sgf_text[i] in (";", "(", ")"):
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
        "pb": root.get("PB", [""])[0] if root.get("PB") else "",
        "pw": root.get("PW", [""])[0] if root.get("PW") else "",
        "re": root.get("RE", [""])[0] if root.get("RE") else "",
        "dt": root.get("DT", [""])[0] if root.get("DT") else "",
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


def _sim_board_and_pv_facts(
    size: int,
    initial_stones: List[List[str]],
    prefix_moves: List[List[str]],
    turn_color: str,
    pv: List[str],
) -> Tuple[List[str], List[str], List[Dict[str, Any]]]:
    """Deterministic board state at prefix + exact rule facts (captures, atari, liberties) for each PV move."""
    grid: List[List[str | None]] = [[None] * size for _ in range(size)]
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    def get_group(gx: int, gy: int):
        col = grid[gy][gx]
        q = [(gx, gy)]
        grp = {(gx, gy)}
        libs = set()
        while q:
            cx, cy = q.pop()
            for dx, dy in dirs:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < size and 0 <= ny < size:
                    v = grid[ny][nx]
                    if v is None:
                        libs.add((nx, ny))
                    elif v == col and (nx, ny) not in grp:
                        grp.add((nx, ny))
                        q.append((nx, ny))
        return grp, libs

    def play_move(col: str, gtp: str) -> Dict[str, Any]:
        xy = _gtp_to_xy(gtp, size)
        if xy is None:
            return {"move": gtp, "color": col, "legal": True, "captured": 0, "selfLiberties": None, "putsOpponentInAtari": False}
        x, y = xy
        if grid[y][x] is not None:
            return {"move": gtp, "color": col, "legal": False, "captured": 0, "selfLiberties": 0, "putsOpponentInAtari": False}
        grid[y][x] = col
        opp = "W" if col == "B" else "B"
        captured = 0
        atari_targets = 0
        seen_opp = set()
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if 0 <= nx < size and 0 <= ny < size and grid[ny][nx] == opp and (nx, ny) not in seen_opp:
                grp, libs = get_group(nx, ny)
                seen_opp |= grp
                if len(libs) == 0:
                    for rx, ry in grp:
                        grid[ry][rx] = None
                    captured += len(grp)
                elif len(libs) == 1:
                    atari_targets += len(grp)
        _, self_libs = get_group(x, y)
        return {
            "move": gtp,
            "color": col,
            "legal": len(self_libs) > 0,
            "captured": captured,
            "selfLiberties": len(self_libs),
            "putsOpponentInAtari": atari_targets > 0,
            "atariStoneCount": atari_targets,
        }

    for col, gtp in initial_stones:
        xy = _gtp_to_xy(gtp, size)
        if xy:
            grid[xy[1]][xy[0]] = col
    for col, gtp in prefix_moves:
        play_move(col, gtp)

    black_stones: List[str] = []
    white_stones: List[str] = []
    for y in range(size):
        for x in range(size):
            if grid[y][x] == "B":
                black_stones.append(f"{COLS[x]}{size - y}")
            elif grid[y][x] == "W":
                white_stones.append(f"{COLS[x]}{size - y}")

    pv_facts: List[Dict[str, Any]] = []
    cur_col = turn_color
    for step_idx, gtp in enumerate(pv, 1):
        fact = play_move(cur_col, gtp)
        fact["step"] = step_idx
        pv_facts.append(fact)
        cur_col = "W" if cur_col == "B" else "B"

    return black_stones, white_stones, pv_facts


@app.function(
    image=katago_image,
    gpu="T4",
    volumes={"/root/.katago": katago_cache_vol},
    min_containers=0,
    scaledown_window=2,
    single_use_containers=True,
    timeout=300,
)
def analyze_nextmove_gpu(
    size: int,
    komi: float,
    rules: str,
    initial_stones: List[List[str]],
    prefix_moves: List[List[str]],
    turn_color: str,
    candidates: List[str],
    visits: int = 1000,
    view_box: List[int] | None = None,
    local_plies: int = 6,
    local_visits: int = 400,
) -> Dict[str, Any]:
    t0 = time.monotonic()
    cfg = (
        "numAnalysisThreads = 2\n"
        "numSearchThreadsPerAnalysisThread = 8\n"
        "nnCacheSizePowerOfTwo = 20\n"
        "nnMaxBatchSize = 32\n"
        "reportAnalysisWinratesAs = BLACK\n"
    )
    cfg_path = Path("/tmp/nextmove_analysis.cfg")
    cfg_path.write_text(cfg, encoding="utf-8")

    def run_batch(q_list: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        payload = "\n".join(json.dumps(q) for q in q_list) + "\n"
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
            raise RuntimeError(f"KataGo nextmove analysis failed (rc={proc.returncode}):\n{tail}")
        out: Dict[str, Dict[str, Any]] = {}
        for line in proc.stdout.splitlines():
            s = line.strip()
            if s.startswith("{"):
                obj = json.loads(s)
                if "id" in obj:
                    out[obj["id"]] = obj
        return out

    # Phase 1: True unconstrained global evaluation (1,000 visits per candidate)
    queries: List[Dict[str, Any]] = []
    q_root: Dict[str, Any] = {
        "id": "root",
        "moves": prefix_moves,
        "rules": rules,
        "komi": komi,
        "boardXSize": size,
        "boardYSize": size,
        "analyzeTurns": [len(prefix_moves)],
        "maxVisits": visits,
        "includePolicy": False,
        "includeOwnership": False,
    }
    if initial_stones:
        q_root["initialStones"] = initial_stones
    queries.append(q_root)

    for cand in candidates:
        q_cand: Dict[str, Any] = {
            "id": f"cand_{cand}",
            "moves": prefix_moves + [[turn_color, cand]],
            "rules": rules,
            "komi": komi,
            "boardXSize": size,
            "boardYSize": size,
            "analyzeTurns": [len(prefix_moves) + 1],
            "maxVisits": visits,
            "includePolicy": False,
            "includeOwnership": False,
        }
        if initial_stones:
            q_cand["initialStones"] = initial_stones
        queries.append(q_cand)

    by_id = run_batch(queries)

    root_obj = by_id["root"]
    root_ri = root_obj["rootInfo"]
    root_b_wr = round(root_ri["winrate"] * 100.0, 2)
    root_b_sl = round(root_ri["scoreLead"], 2)
    root_top = [
        {
            "move": mi["move"],
            "blackWinrate": round(mi["winrate"] * 100.0, 2),
            "blackScoreLead": round(mi["scoreLead"], 2),
            "visits": mi["visits"],
            "pv": mi.get("pv", [])[:6],
        }
        for mi in root_obj.get("moveInfos", [])[:5]
    ]

    sign = 1.0 if turn_color == "B" else -1.0
    root_player_wr = round(root_b_wr if turn_color == "B" else 100.0 - root_b_wr, 2)
    root_player_sl = round(root_b_sl * sign, 2)

    # Phase 2: Pure in-view local 6-move KataGo rollout (zero off-board tenuki pauses!)
    view_coords: List[str] = []
    if view_box and len(view_box) == 4:
        cmin, cmax, rmin, rmax = view_box
        for r in range(rmin, rmax + 1):
            for c in range(cmin, cmax + 1):
                view_coords.append(f"{COLS[c]}{size - r}")

    local_seqs: Dict[str, List[List[str]]] = {cand: [[turn_color, cand]] for cand in candidates}
    if view_coords and local_plies > 1:
        for ply in range(2, local_plies + 1):
            ply_color = turn_color if (ply % 2 == 1) else ("W" if turn_color == "B" else "B")
            ply_queries: List[Dict[str, Any]] = []
            for cand in candidates:
                seq = local_seqs[cand]
                q_ply: Dict[str, Any] = {
                    "id": f"ply{ply}_{cand}",
                    "moves": prefix_moves + seq,
                    "rules": rules,
                    "komi": komi,
                    "boardXSize": size,
                    "boardYSize": size,
                    "analyzeTurns": [len(prefix_moves) + len(seq)],
                    "maxVisits": local_visits,
                    "allowMoves": [
                        {"player": ply_color, "moves": view_coords, "untilDepth": 1}
                    ],
                    "includePolicy": False,
                    "includeOwnership": False,
                }
                if initial_stones:
                    q_ply["initialStones"] = initial_stones
                ply_queries.append(q_ply)
            ply_res = run_batch(ply_queries)
            for cand in candidates:
                obj = ply_res.get(f"ply{ply}_{cand}", {})
                minfos = obj.get("moveInfos") or []
                if minfos and minfos[0].get("move") and minfos[0]["move"].lower() != "pass":
                    local_seqs[cand].append([ply_color, minfos[0]["move"]])

    # Evaluate final position right after Move 6 for grounded post-6-move verdict
    after6_queries: List[Dict[str, Any]] = []
    for cand in candidates:
        seq = local_seqs[cand]
        q_a6: Dict[str, Any] = {
            "id": f"after6_{cand}",
            "moves": prefix_moves + seq,
            "rules": rules,
            "komi": komi,
            "boardXSize": size,
            "boardYSize": size,
            "analyzeTurns": [len(prefix_moves) + len(seq)],
            "maxVisits": local_visits,
            "includePolicy": False,
            "includeOwnership": False,
        }
        if initial_stones:
            q_a6["initialStones"] = initial_stones
        after6_queries.append(q_a6)
    after6_res = run_batch(after6_queries)

    cand_results: List[Dict[str, Any]] = []
    for cand in candidates:
        obj = by_id[f"cand_{cand}"]
        ri = obj["rootInfo"]
        b_wr = round(ri["winrate"] * 100.0, 2)
        b_sl = round(ri["scoreLead"], 2)
        p_wr = round(b_wr if turn_color == "B" else 100.0 - b_wr, 2)
        p_sl = round(b_sl * sign, 2)
        opp_best = (obj.get("moveInfos") or [{}])[0]
        global_pv = [cand] + opp_best.get("pv", [])[:5]
        local_pv = [m[1] for m in local_seqs[cand]]

        a6_ri = after6_res[f"after6_{cand}"]["rootInfo"]
        a6_b_wr = round(a6_ri["winrate"] * 100.0, 2)
        a6_b_sl = round(a6_ri["scoreLead"], 2)
        a6_p_wr = round(a6_b_wr if turn_color == "B" else 100.0 - a6_b_wr, 2)
        a6_p_sl = round(a6_b_sl * sign, 2)

        cand_results.append({
            "gtp": cand,
            "visits": ri.get("visits", visits),
            "blackWinrate": b_wr,
            "blackScoreLead": b_sl,
            "playerWinrate": p_wr,
            "playerScoreLead": p_sl,
            "pv": local_pv if len(local_pv) >= 2 else global_pv,
            "globalPv": global_pv,
            "after6": {
                "blackWinrate": a6_b_wr,
                "blackScoreLead": a6_b_sl,
                "playerWinrate": a6_p_wr,
                "playerScoreLead": a6_p_sl,
            },
            "opponentBestReply": opp_best.get("move", ""),
        })

    # Compute true global scoreLoss & winrateDrop relative to best evaluated move
    best_p_sl = max(root_player_sl, max(c["playerScoreLead"] for c in cand_results))
    best_p_wr = max(root_player_wr, max(c["playerWinrate"] for c in cand_results))
    for c in cand_results:
        c["scoreLoss"] = round(c["playerScoreLead"] - best_p_sl, 2)
        c["winrateDrop"] = round(c["playerWinrate"] - best_p_wr, 2)

    gpu_sec = round(time.monotonic() - t0, 2)
    est_usd = gpu_sec * T4_USD_PER_SEC
    try:
        katago_cache_vol.commit()
    except Exception:
        pass

    return {
        "engine": f"KataGo {KATAGO_VERSION} (OpenCL, b18c384nbt, Modal T4)",
        "visitsPerCandidate": visits,
        "localPlies": local_plies,
        "localVisits": local_visits,
        "viewBox": view_box,
        "rules": rules,
        "komi": komi,
        "turnNumber": len(prefix_moves),
        "moveNumber": len(prefix_moves) + 1,
        "turnColor": turn_color,
        "root": {
            "blackWinrate": root_b_wr,
            "blackScoreLead": root_b_sl,
            "playerWinrate": root_player_wr,
            "playerScoreLead": root_player_sl,
            "topMoves": root_top,
        },
        "candidates": cand_results,
        "runtime": {
            "totalGpuSec": gpu_sec,
            "estimatedCostUsd": round(est_usd, 5),
            "estimatedCostCents": round(est_usd * 100.0, 3),
        },
    }


@app.local_entrypoint()
def main(
    sgf: str,
    turn: int,
    candidates: str,
    out: str,
    visits: int = 1000,
    view: str = "",
    local_plies: int = 6,
    local_visits: int = 400,
    rules: str = "auto",
) -> None:
    sgf_path = Path(sgf)
    if not sgf_path.exists():
        raise FileNotFoundError(f"SGF not found: {sgf_path}")

    parsed = _parse_sgf_main_branch(_read_sgf_text(sgf_path))
    detected_rules = _detect_rules(parsed["ru_raw"], parsed["komi"], rules)
    prefix_moves = parsed["moves"][:turn]
    actual_move = parsed["moves"][turn] if turn < len(parsed["moves"]) else None
    turn_color = actual_move[0] if actual_move else ("B" if turn % 2 == 0 else "W")
    cand_list = [c.strip().upper() for c in candidates.split(",") if c.strip()]
    view_box = [int(x.strip()) for x in view.split(",")] if view.strip() else None

    print(
        f"[Modal NextMove] SGF={sgf_path.name} | move={turn + 1} ({turn_color}, actual={actual_move[1] if actual_move else '?'}) | "
        f"candidates={cand_list} | visits={visits} | view={view_box} | local_plies={local_plies} | rules={detected_rules}"
    )

    res = analyze_nextmove_gpu.remote(
        size=parsed["size"],
        komi=parsed["komi"],
        rules=detected_rules,
        initial_stones=parsed["initial_stones"],
        prefix_moves=prefix_moves,
        turn_color=turn_color,
        candidates=cand_list,
        visits=visits,
        view_box=view_box,
        local_plies=local_plies,
        local_visits=local_visits,
    )

    black_stones: List[str] = []
    white_stones: List[str] = []
    for c in res["candidates"]:
        bs, ws, pv_facts = _sim_board_and_pv_facts(
            parsed["size"], parsed["initial_stones"], prefix_moves, turn_color, c["pv"]
        )
        black_stones, white_stones = bs, ws
        c["pvFacts"] = pv_facts
        c["isGameMove"] = bool(actual_move and c["gtp"] == actual_move[1])

    res["sgfFile"] = sgf_path.name
    res["gameMeta"] = {"pb": parsed["pb"], "pw": parsed["pw"], "re": parsed["re"], "dt": parsed["dt"]}
    res["lastMove"] = prefix_moves[-1][1] if prefix_moves else ""
    res["actualMove"] = actual_move[1] if actual_move else ""
    res["blackStones"] = black_stones
    res["whiteStones"] = white_stones

    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    rt = res["runtime"]
    print(f"[Modal NextMove] DONE -> {out_path} | GPU={rt['totalGpuSec']}s (${rt['estimatedCostUsd']:.5f})")
    print(f"  Root: B_WR={res['root']['blackWinrate']}% B_SL={res['root']['blackScoreLead']:+.2f}")
    for c in sorted(res["candidates"], key=lambda x: x["scoreLoss"], reverse=True):
        gm = " [PRO ACTUAL]" if c["isGameMove"] else ""
        a6 = c["after6"]
        print(
            f"  {c['gtp']:3s}{gm:13s} | loss={c['scoreLoss']:+6.2f} pts ({c['winrateDrop']:+6.2f}%p) | "
            f"after6 B_SL={a6['blackScoreLead']:+5.2f} (B_WR={a6['blackWinrate']:5.1f}%) | "
            f"local6={' -> '.join(c['pv'])}"
        )
