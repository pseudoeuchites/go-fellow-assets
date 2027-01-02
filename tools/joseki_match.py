#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Go Fellow — Opening Corner Joseki Matcher (Python 3.8+ stdlib only)

CLI:
    python3 tools/joseki_match.py --sgf <path> --out <joseki.json> [--max-move 30]

Matches the first `max-move` (default 30) moves in each 10x10 corner (UR, UL, LR, LL)
using 8-symmetry normalization + color inversion against:
  1. tools/go_knowledge/ai_joseki_names.json (Go Fellow original, MIT-safe)
  2. tools/go_knowledge/vendor/JosekiExtraction/katago_training_joseki.sgf (MIT)
     (falls back to katago_rating_joseki.sgf if training tree is missing)
  3. tools/go_knowledge/vendor/josekle/dictionary.sgf (MIT, okonomichiyaki/josekle)
  4. tools/go_knowledge/vendor/boardmatcher/library.json (MIT) for fallback shape tags
"""

import argparse
import json
import os
import re
import sys

LETTERS_GTP = "ABCDEFGHJKLMNOPQRST"  # skips I


def parse_sgf_mainline(sgf_text):
    """Parse main-line moves and basic properties from an SGF string."""
    props = {}
    moves = []
    i = 0
    n = len(sgf_text)
    depth = 0
    in_mainline = True
    mainline_branch_seen = False

    while i < n:
        ch = sgf_text[i]
        if ch == "(":
            depth += 1
            if depth == 2:
                if mainline_branch_seen:
                    in_mainline = False
                else:
                    mainline_branch_seen = True
            i += 1
        elif ch == ")":
            if depth == 2:
                in_mainline = False
            depth -= 1
            i += 1
        elif ch == ";":
            i += 1
            # Parse node properties while in root/mainline
            if not in_mainline and depth >= 2:
                # Skip until next structural token
                while i < n and sgf_text[i] not in ";()":
                    if sgf_text[i] == "[":
                        i += 1
                        while i < n:
                            if sgf_text[i] == "\\":
                                i += 2
                            elif sgf_text[i] == "]":
                                i += 1
                                break
                            else:
                                i += 1
                    else:
                        i += 1
                continue
            while i < n:
                while i < n and sgf_text[i] in " \t\r\n":
                    i += 1
                if i >= n or sgf_text[i] in ";()":
                    break
                # Read property ident
                start = i
                while i < n and sgf_text[i].isupper():
                    i += 1
                key = sgf_text[start:i]
                if not key:
                    i += 1
                    continue
                values = []
                while i < n:
                    while i < n and sgf_text[i] in " \t\r\n":
                        i += 1
                    if i < n and sgf_text[i] == "[":
                        i += 1
                        buf = []
                        while i < n:
                            if sgf_text[i] == "\\":
                                if i + 1 < n:
                                    buf.append(sgf_text[i + 1])
                                i += 2
                            elif sgf_text[i] == "]":
                                i += 1
                                break
                            else:
                                buf.append(sgf_text[i])
                                i += 1
                        values.append("".join(buf))
                    else:
                        break
                if key in ("B", "W") and values:
                    val = values[0].strip()
                    if val == "" or val == "tt":
                        moves.append({"color": key, "coord": None, "sgf": "tt"})
                    elif len(val) == 2 and val.isalpha():
                        col = ord(val[0].lower()) - ord("a")
                        row = ord(val[1].lower()) - ord("a")
                        moves.append({
                            "color": key,
                            "col": col,
                            "row": row,
                            "sgf": val.lower(),
                            "gtp": to_gtp(col, row),
                        })
                elif len(moves) == 0 and key in ("SZ", "PB", "PW", "BR", "WR", "KM", "RE", "DT", "RU", "HA"):
                    props[key] = values[0] if values else ""
        else:
            i += 1

    return props, moves


def to_gtp(col, row, size=19):
    if col < 0 or col >= size or row < 0 or row >= size:
        return "PASS"
    return LETTERS_GTP[col] + str(size - row)


def corner_of_move(col, row, size=19):
    """Map a stone to one of the four 10x10 corner regions (UR, UL, LR, LL) and relative (dx, dy)."""
    half = size // 2  # 9 on 19x19 (indices 0..8 and 10..18; allow 9 strictly inside <=9 for corner proximity)
    if col == half or row == half:
        return None, None
    if col > half and row < half:
        return "UR", (size - 1 - col, row)
    if col < half and row < half:
        return "UL", (col, row)
    if col > half and row > half:
        return "LR", (size - 1 - col, size - 1 - row)
    if col < half and row > half:
        return "LL", (col, size - 1 - row)
    return None, None


def extract_corner_moves(moves, max_move=30, size=19):
    corners = {"UR": [], "UL": [], "LR": [], "LL": []}
    for idx, mv in enumerate(moves[:max_move], start=1):
        if "col" not in mv:
            continue
        c_name, rel = corner_of_move(mv["col"], mv["row"], size)
        if c_name is None:
            continue
        corners[c_name].append({
            "move_num": idx,
            "color": mv["color"],
            "gtp": mv["gtp"],
            "sgf": mv["sgf"],
            "dx": rel[0],
            "dy": rel[1],
        })
    return corners


def load_json_safe(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def match_curated_joseki(corner_moves, curated_db):
    """Match corner sequence against ai_joseki_names.json using transpose symmetry + color-relative order."""
    if not curated_db or not corner_moves:
        return None

    coords_direct = [(m["dx"], m["dy"]) for m in corner_moves]
    coords_swap = [(m["dy"], m["dx"]) for m in corner_moves]

    best = None
    for entry in curated_db.get("joseki", []):
        seq = [tuple(pt) for pt in entry.get("seq", [])]
        if not seq:
            continue
        for variant_name, coords in (("direct", coords_direct), ("swap", coords_swap)):
            matched = 0
            for a, b in zip(coords, seq):
                if a == b:
                    matched += 1
                else:
                    break
            if matched == 0:
                continue
            # Prefer deeper match, then full sequence completion
            score = (matched, 1 if matched == len(seq) else 0, -len(seq))
            if best is None or score > best["_score"]:
                dev_move = None
                if matched < len(corner_moves) and matched < len(seq):
                    dev_move = corner_moves[matched]["move_num"]
                best = {
                    "_score": score,
                    "id": entry.get("id"),
                    "ko": entry.get("ko"),
                    "en": entry.get("en"),
                    "matched_depth": matched,
                    "template_length": len(seq),
                    "full_match": matched == len(seq),
                    "deviation_move": dev_move,
                    "intent_ko": entry.get("intent_ko", ""),
                    "intent_en": entry.get("intent_en", ""),
                    "deviation_note_ko": entry.get("deviation_note_ko", ""),
                    "deviation_note_en": entry.get("deviation_note_en", ""),
                    "symmetry": variant_name,
                }
    if best:
        best.pop("_score", None)
    return best


def parse_joseki_extraction_tree(sgf_path):
    """Parse yusaaki/JosekiExtraction SGF tree into a nested dict of {(color, dx, dy): node}."""
    if not os.path.exists(sgf_path):
        return None
    with open(sgf_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    n = len(text)
    i = 0

    def parse_subtree():
        nonlocal i
        # Expect '(' already consumed
        nodes_root = None
        curr = None
        while i < n:
            ch = text[i]
            if ch in " \t\r\n":
                i += 1
            elif ch == ";":
                i += 1
                node_move = None
                node_stats = None
                while i < n:
                    while i < n and text[i] in " \t\r\n":
                        i += 1
                    if i >= n or text[i] in ";()":
                        break
                    start = i
                    while i < n and text[i].isupper():
                        i += 1
                    key = text[start:i]
                    if not key:
                        i += 1
                        continue
                    vals = []
                    while i < n:
                        while i < n and text[i] in " \t\r\n":
                            i += 1
                        if i < n and text[i] == "[":
                            i += 1
                            buf = []
                            while i < n:
                                if text[i] == "\\":
                                    if i + 1 < n:
                                        buf.append(text[i + 1])
                                    i += 2
                                elif text[i] == "]":
                                    i += 1
                                    break
                                else:
                                    buf.append(text[i])
                                    i += 1
                            vals.append("".join(buf))
                        else:
                            break
                    if key in ("B", "W") and vals:
                        v = vals[0].strip().lower()
                        if v == "tt":
                            node_move = (key, -1, -1)
                        elif len(v) == 2 and v.isalpha():
                            col = ord(v[0]) - ord("a")
                            row = ord(v[1]) - ord("a")
                            dx = 18 - col
                            dy = row
                            node_move = (key, dx, dy)
                    elif key == "C" and vals:
                        c_txt = vals[0].strip()
                        if c_txt.startswith("{"):
                            try:
                                node_stats = json.loads(c_txt)
                            except Exception:
                                node_stats = None
                new_node = {"move": node_move, "stats": node_stats, "children": {}}
                if nodes_root is None:
                    nodes_root = new_node
                    curr = new_node
                else:
                    if node_move is not None:
                        curr["children"][node_move] = new_node
                    curr = new_node
            elif ch == "(":
                i += 1
                child = parse_subtree()
                if child is not None and curr is not None and child["move"] is not None:
                    curr["children"][child["move"]] = child
            elif ch == ")":
                i += 1
                return nodes_root
            else:
                i += 1
        return nodes_root

    while i < n and text[i] != "(":
        i += 1
    if i >= n:
        return None
    i += 1
    return parse_subtree()


def match_joseki_tree(corner_moves, tree_root):
    """Match corner sequence against JosekiExtraction tree (8 symmetries + color inversion)."""
    if tree_root is None or not corner_moves:
        return None

    first_color = corner_moves[0]["color"]
    invert = (first_color == "W")

    def norm_color(c):
        if not invert:
            return c
        return "B" if c == "W" else "W"

    best = None
    for swap in (False, True):
        curr = tree_root
        depth = 0
        last_stats = None
        last_match_move_num = None
        for mv in corner_moves:
            c = norm_color(mv["color"])
            dx, dy = (mv["dy"], mv["dx"]) if swap else (mv["dx"], mv["dy"])
            key = (c, dx, dy)
            child = curr["children"].get(key)
            if child is None:
                # Allow one tenuki node in JosekiExtraction tree if present
                tenuki_key = (c, -1, -1)
                if tenuki_key in curr["children"]:
                    t_child = curr["children"][tenuki_key]
                    if key in t_child["children"]:
                        child = t_child["children"][key]
            if child is None:
                break
            curr = child
            depth += 1
            last_match_move_num = mv["move_num"]
            if curr.get("stats"):
                last_stats = curr["stats"]
        if depth == 0:
            continue
        cnt = last_stats.get("count", 0) if last_stats else 0
        score = (depth, cnt)
        if best is None or score > best["_score"]:
            dev_move = None
            if depth < len(corner_moves):
                dev_move = corner_moves[depth]["move_num"]
            next_cands = []
            for k, ch_node in curr["children"].items():
                st = ch_node.get("stats") or {}
                c_tot = st.get("count", 0)
                b_win = st.get("b_win", 0)
                w_win = st.get("w_win", 0)
                label = "tenuki" if k[1] == -1 else "rel(%d,%d)" % (k[1], k[2])
                next_cands.append({
                    "move": label,
                    "color_norm": k[0],
                    "count": c_tot,
                    "winrate_black_pct": round(100.0 * b_win / c_tot, 1) if c_tot else None,
                    "winrate_white_pct": round(100.0 * w_win / c_tot, 1) if c_tot else None,
                })
            next_cands.sort(key=lambda x: x["count"], reverse=True)
            stats_out = None
            if last_stats:
                c_tot = last_stats.get("count", 0)
                b_win = last_stats.get("b_win", 0)
                w_win = last_stats.get("w_win", 0)
                stats_out = {
                    "count": c_tot,
                    "b_win": b_win,
                    "w_win": w_win,
                    "winrate_mover_first_pct": round(100.0 * b_win / c_tot, 1) if c_tot else None,
                    "winrate_opponent_pct": round(100.0 * w_win / c_tot, 1) if c_tot else None,
                    "color_inverted": invert,
                    "top_next_branches": next_cands[:3],
                }
            best = {
                "_score": score,
                "matched_depth": depth,
                "last_matched_move_num": last_match_move_num,
                "deviation_move": dev_move,
                "stats": stats_out,
                "symmetry": "swap" if swap else "direct",
            }
    if best:
        best.pop("_score", None)
    return best


def parse_josekle_tree(sgf_path):
    """Parse okonomichiyaki/josekle dictionary.sgf (MIT) into a nested UR-corner tree.

    Handles josekle's `ot` tenuki sentinel (as well as `tt`/empty) and preserves
    each node's numeric dictionary ID (`C[...]`) for web/magazine joseki lookup.
    """
    if not os.path.exists(sgf_path):
        return None
    with open(sgf_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    n = len(text)
    i = 0

    def parse_subtree():
        nonlocal i
        nodes_root = None
        curr = None
        while i < n:
            ch = text[i]
            if ch in " \t\r\n":
                i += 1
            elif ch == ";":
                i += 1
                node_move = None
                node_id = None
                node_sgf = None
                while i < n:
                    while i < n and text[i] in " \t\r\n":
                        i += 1
                    if i >= n or text[i] in ";()":
                        break
                    start = i
                    while i < n and text[i].isupper():
                        i += 1
                    key = text[start:i]
                    if not key:
                        i += 1
                        continue
                    vals = []
                    while i < n:
                        while i < n and text[i] in " \t\r\n":
                            i += 1
                        if i < n and text[i] == "[":
                            i += 1
                            buf = []
                            while i < n:
                                if text[i] == "\\":
                                    if i + 1 < n:
                                        buf.append(text[i + 1])
                                    i += 2
                                elif text[i] == "]":
                                    i += 1
                                    break
                                else:
                                    buf.append(text[i])
                                    i += 1
                            vals.append("".join(buf))
                        else:
                            break
                    if key in ("B", "W") and vals:
                        v = vals[0].strip().lower()
                        node_sgf = v
                        if v in ("", "tt", "ot"):
                            node_move = (key, -1, -1)
                        elif len(v) == 2 and v.isalpha():
                            col = ord(v[0]) - ord("a")
                            row = ord(v[1]) - ord("a")
                            if 0 <= col < 19 and 0 <= row < 19:
                                node_move = (key, 18 - col, row)
                            else:
                                node_move = (key, -1, -1)
                    elif key == "C" and vals:
                        node_id = vals[0].strip()
                new_node = {
                    "move": node_move,
                    "node_id": node_id,
                    "sgf": node_sgf,
                    "children": {},
                }
                if nodes_root is None:
                    nodes_root = new_node
                    curr = new_node
                else:
                    if node_move is not None:
                        curr["children"][node_move] = new_node
                    curr = new_node
            elif ch == "(":
                i += 1
                child = parse_subtree()
                if child is not None and curr is not None and child["move"] is not None:
                    curr["children"][child["move"]] = child
            elif ch == ")":
                i += 1
                return nodes_root
            else:
                i += 1
        return nodes_root

    while i < n and text[i] != "(":
        i += 1
    if i >= n:
        return None
    i += 1
    return parse_subtree()


def _rel_to_ur_gtp(dx, dy, size=19):
    if dx < 0 or dy < 0:
        return "tenuki"
    return to_gtp(size - 1 - dx, dy, size=size)


def _count_subtree_leaves(node):
    if not node or not node.get("children"):
        return 1
    return sum(_count_subtree_leaves(ch) for ch in node["children"].values())


def match_josekle_tree(corner_moves, tree_root, max_branches=8):
    """Match corner sequence against okonomichiyaki/josekle tree (8 symmetries + color inversion)."""
    if tree_root is None or not corner_moves:
        return None

    first_color = corner_moves[0]["color"]
    invert = (first_color == "W")

    def norm_color(c):
        if not invert:
            return c
        return "B" if c == "W" else "W"

    best = None
    for swap in (False, True):
        curr = tree_root
        depth = 0
        last_match_move_num = None
        last_node_id = None
        path_ids = []
        for mv in corner_moves:
            c = norm_color(mv["color"])
            dx, dy = (mv["dy"], mv["dx"]) if swap else (mv["dx"], mv["dy"])
            key = (c, dx, dy)
            child = curr["children"].get(key)
            if child is None:
                opp_c = "W" if c == "B" else "B"
                for tk in ((opp_c, -1, -1), (c, -1, -1)):
                    if tk in curr["children"]:
                        t_child = curr["children"][tk]
                        if key in t_child["children"]:
                            child = t_child["children"][key]
                            break
            if child is None:
                break
            curr = child
            depth += 1
            last_match_move_num = mv["move_num"]
            if curr.get("node_id"):
                last_node_id = curr["node_id"]
                path_ids.append(curr["node_id"])
        if depth == 0:
            continue

        continuations = []
        for k, ch_node in curr["children"].items():
            c_norm, cdx, cdy = k
            if swap and cdx >= 0 and cdy >= 0:
                out_dx, out_dy = cdy, cdx
            else:
                out_dx, out_dy = cdx, cdy
            continuations.append({
                "move_ur_gtp": _rel_to_ur_gtp(out_dx, out_dy),
                "rel": None if cdx < 0 else [out_dx, out_dy],
                "tenuki": (cdx < 0),
                "color_norm": c_norm,
                "node_id": ch_node.get("node_id"),
                "leaf_variations": _count_subtree_leaves(ch_node),
            })
        continuations.sort(key=lambda x: (-x["leaf_variations"], x["move_ur_gtp"]))

        score = (depth, len(continuations))
        if best is None or score > best["_score"]:
            dev_move = corner_moves[depth]["move_num"] if depth < len(corner_moves) else None
            best = {
                "_score": score,
                "matched_depth": depth,
                "last_matched_move_num": last_match_move_num,
                "deviation_move": dev_move,
                "node_id": last_node_id,
                "path_node_ids": path_ids,
                "symmetry": "swap" if swap else "direct",
                "color_inverted": invert,
                "is_leaf": len(continuations) == 0,
                "next_continuations": continuations[:max_branches],
            }
    if best:
        best.pop("_score", None)
    return best


def lookup_joseki_sequence(gtp_moves, knowledge_dir=None, size=19):
    """Direct lookup helper for magazine/web joseki pages from a list of GTP moves (e.g. ['Q16', 'R14', 'O17']).

    Alternates B/W starting with Black unless items are (color, gtp) tuples.
    Returns combined curated name (ai_joseki_names.json), JosekiExtraction stats, and josekle tree continuations.
    """
    if knowledge_dir is None:
        knowledge_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "go_knowledge")

    corner_moves = []
    for idx, item in enumerate(gtp_moves, start=1):
        if isinstance(item, (tuple, list)) and len(item) == 2:
            color, gtp = item[0].upper(), item[1].strip().upper()
        else:
            color = "B" if idx % 2 == 1 else "W"
            gtp = str(item).strip().upper()
        col = LETTERS_GTP.index(gtp[0])
        row = size - int(gtp[1:])
        c_name, rel = corner_of_move(col, row, size=size)
        if rel is None:
            raise ValueError("Move %s is not inside a 10x10 corner quadrant" % gtp)
        corner_moves.append({
            "move_num": idx,
            "color": color,
            "gtp": gtp,
            "sgf": chr(ord("a") + col) + chr(ord("a") + row),
            "dx": rel[0],
            "dy": rel[1],
        })

    curated_db = load_json_safe(os.path.join(knowledge_dir, "ai_joseki_names.json"))
    je_train = os.path.join(knowledge_dir, "vendor", "JosekiExtraction", "katago_training_joseki.sgf")
    je_rating = os.path.join(knowledge_dir, "vendor", "JosekiExtraction", "katago_rating_joseki.sgf")
    je_path = je_train if os.path.exists(je_train) else je_rating
    josekle_path = os.path.join(knowledge_dir, "vendor", "josekle", "dictionary.sgf")

    curated = match_curated_joseki(corner_moves, curated_db)
    je_tree = parse_joseki_extraction_tree(je_path) if os.path.exists(je_path) else None
    je_match = match_joseki_tree(corner_moves, je_tree)
    jk_tree = parse_josekle_tree(josekle_path) if os.path.exists(josekle_path) else None
    jk_match = match_josekle_tree(corner_moves, jk_tree)

    return {
        "sequence": [m["gtp"] for m in corner_moves],
        "curated": curated,
        "joseki_extraction": je_match,
        "josekle": jk_match,
        "fallback_shape_tags": compute_fallback_shape_tags(corner_moves),
    }


def compute_fallback_shape_tags(corner_moves):
    """Heuristic geometric corner/shape tags when joseki matching ends early."""
    if not corner_moves:
        return []
    tags = []
    first = (corner_moves[0]["dx"], corner_moves[0]["dy"])
    if first == (3, 3):
        tags.append("star_point")
    elif first in ((2, 3), (3, 2)):
        tags.append("komoku_3_4")
    elif first == (2, 2):
        tags.append("corner_3_3")
    elif first in ((2, 4), (4, 2)):
        tags.append("mokuhazushi_3_5")
    elif first in ((3, 4), (4, 3)):
        tags.append("takamoku_4_5")

    pts = [(m["dx"], m["dy"]) for m in corner_moves]
    for idx in range(1, len(corner_moves)):
        dx0, dy0 = corner_moves[idx - 1]["dx"], corner_moves[idx - 1]["dy"]
        dx1, dy1 = corner_moves[idx]["dx"], corner_moves[idx]["dy"]
        adx = abs(dx1 - dx0)
        ady = abs(dy1 - dy0)
        same_color = (corner_moves[idx]["color"] == corner_moves[idx - 1]["color"])
        if dx1 == 0 or dy1 == 0:
            if "first_line" not in tags:
                tags.append("first_line")
        elif dx1 == 1 or dy1 == 1:
            if "second_line" not in tags:
                tags.append("second_line")
        if (dx1, dy1) == (2, 2) and first == (3, 3):
            if "corner_3_3_invasion" not in tags:
                tags.append("corner_3_3_invasion")
        if adx + ady == 1:
            t = "extension" if same_color else "attachment"
            if t not in tags:
                tags.append(t)
        elif adx == 1 and ady == 1:
            t = "kosumi" if same_color else "hane_or_shoulder"
            if t not in tags:
                tags.append(t)
        elif (adx == 1 and ady == 2) or (adx == 2 and ady == 1):
            t = "keima" if same_color else "knight_approach"
            if t not in tags:
                tags.append(t)
    if len(corner_moves) >= 3:
        # Check simple empty triangle among same-color stones
        by_color = {"B": set(), "W": set()}
        for m in corner_moves:
            by_color[m["color"]].add((m["dx"], m["dy"]))
        for c, s in by_color.items():
            for (x, y) in s:
                for (ax, ay, bx, by) in (
                    (x + 1, y, x, y + 1),
                    (x - 1, y, x, y + 1),
                    (x + 1, y, x, y - 1),
                    (x - 1, y, x, y - 1),
                ):
                    if (ax, ay) in s and (bx, by) in s:
                        # diagonal empty check
                        ox, oy = (ax if ax != x else bx), (ay if ay != y else by)
                        if (ox, oy) not in s and "empty_triangle" not in tags:
                            tags.append("empty_triangle")
    return tags


def main():
    parser = argparse.ArgumentParser(description="Match opening corner joseki for Go Fellow reviews.")
    parser.add_argument("--sgf", required=True, help="Path to game SGF file")
    parser.add_argument("--out", required=True, help="Path to output joseki JSON file")
    parser.add_argument("--max-move", type=int, default=30, help="Max opening move number to inspect (default: 30)")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    knowledge_dir = os.path.join(script_dir, "go_knowledge")
    curated_path = os.path.join(knowledge_dir, "ai_joseki_names.json")
    je_train_path = os.path.join(knowledge_dir, "vendor", "JosekiExtraction", "katago_training_joseki.sgf")
    je_rating_path = os.path.join(knowledge_dir, "vendor", "JosekiExtraction", "katago_rating_joseki.sgf")
    josekle_path = os.path.join(knowledge_dir, "vendor", "josekle", "dictionary.sgf")
    bm_path = os.path.join(knowledge_dir, "vendor", "boardmatcher", "library.json")

    with open(args.sgf, "r", encoding="utf-8", errors="ignore") as f:
        sgf_text = f.read()

    props, moves = parse_sgf_mainline(sgf_text)
    size = int(props.get("SZ", "19") or "19")
    corners_raw = extract_corner_moves(moves, max_move=args.max_move, size=size)

    curated_db = load_json_safe(curated_path)
    je_path_used = je_train_path if os.path.exists(je_train_path) else je_rating_path
    je_tree = parse_joseki_extraction_tree(je_path_used) if os.path.exists(je_path_used) else None
    josekle_tree = parse_josekle_tree(josekle_path) if os.path.exists(josekle_path) else None
    bm_loaded = os.path.exists(bm_path)

    results = {}
    for c_name in ("UR", "UL", "LR", "LL"):
        c_moves = corners_raw[c_name]
        curated_match = match_curated_joseki(c_moves, curated_db)
        je_match = match_joseki_tree(c_moves, je_tree)
        jk_match = match_josekle_tree(c_moves, josekle_tree)
        fallback_tags = compute_fallback_shape_tags(c_moves)

        # Combine matched depth & deviation
        matched_depth = max(
            curated_match["matched_depth"] if curated_match else 0,
            je_match["matched_depth"] if je_match else 0,
            jk_match["matched_depth"] if jk_match else 0,
        )
        deviation_move = None
        if je_match and je_match.get("deviation_move"):
            deviation_move = je_match["deviation_move"]
        elif jk_match and jk_match.get("deviation_move"):
            deviation_move = jk_match["deviation_move"]
        elif curated_match and curated_match.get("deviation_move"):
            deviation_move = curated_match["deviation_move"]

        results[c_name] = {
            "corner": c_name,
            "moves_in_corner": c_moves,
            "matched_joseki_ko": curated_match["ko"] if curated_match else None,
            "matched_joseki_en": curated_match["en"] if curated_match else None,
            "matched_joseki_id": curated_match["id"] if curated_match else None,
            "matched_depth": matched_depth,
            "curated_depth": curated_match["matched_depth"] if curated_match else 0,
            "joseki_extraction_depth": je_match["matched_depth"] if je_match else 0,
            "josekle_depth": jk_match["matched_depth"] if jk_match else 0,
            "deviation_move": deviation_move,
            "intent_ko": curated_match["intent_ko"] if curated_match else "",
            "intent_en": curated_match["intent_en"] if curated_match else "",
            "deviation_note_ko": curated_match["deviation_note_ko"] if curated_match else "",
            "deviation_note_en": curated_match["deviation_note_en"] if curated_match else "",
            "ai_frequency_stats": je_match["stats"] if je_match else None,
            "josekle_tree": jk_match,
            "fallback_shape_tags": fallback_tags,
        }

    payload = {
        "schema_version": "1.1",
        "source_sgf": args.sgf,
        "max_move": args.max_move,
        "board_size": size,
        "game_meta": {
            "PB": props.get("PB", ""),
            "PW": props.get("PW", ""),
            "DT": props.get("DT", ""),
            "RE": props.get("RE", ""),
            "KM": props.get("KM", ""),
        },
        "sources_used": {
            "ai_joseki_names": os.path.exists(curated_path),
            "joseki_extraction_tree": os.path.basename(je_path_used) if je_tree else None,
            "josekle_dictionary": os.path.basename(josekle_path) if josekle_tree else None,
            "boardmatcher_library": bm_loaded,
        },
        "corners": results,
    }

    out_dir = os.path.dirname(os.path.abspath(args.out))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print("Saved:", args.out)
    for c_name in ("UR", "UL", "LR", "LL"):
        r = results[c_name]
        st = r["ai_frequency_stats"]
        freq_str = "count=%d" % st["count"] if st else "count=N/A"
        print(
            "  [%s] moves=%d | curated=%s (d=%d) | JE=%d (%s) | josekle=%d | dev=%s | tags=%s"
            % (
                c_name,
                len(r["moves_in_corner"]),
                r["matched_joseki_en"] or "None",
                r["curated_depth"],
                r["joseki_extraction_depth"],
                freq_str,
                r["josekle_depth"],
                r["deviation_move"],
                ",".join(r["fallback_shape_tags"]),
            )
        )


if __name__ == "__main__":
    main()
