#!/usr/bin/env python3
"""Deterministic Go rules engine, SGF main-branch parser, and KataGo fact-pack builder.

Python 3.8.2 compatible. Zero external dependencies (stdlib only).

Usage:
  python3 tools/go_rules_facts.py \
      --sgf path/to/game.sgf \
      --katago path/to/katago_analysis.json \
      --out path/to/facts.json \
      [--top 5 | --moves 49,74,116]

  python3 tools/go_rules_facts.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

GTP_COLS = "ABCDEFGHJKLMNOPQRST"  # skips 'I'
ENCODINGS = ("utf-8-sig", "utf-8", "cp949", "euc-kr", "gb18030", "gbk", "latin-1")

Coord = Tuple[int, int]  # (row, col), 0-indexed from top-left (SGF convention)


# ---------------------------------------------------------------------------
# Coordinate conversion helpers
# ---------------------------------------------------------------------------

def coord_to_gtp(coord: Optional[Coord], size: int = 19) -> str:
    if coord is None:
        return "PASS"
    r, c = coord
    if not (0 <= r < size and 0 <= c < size):
        return "PASS"
    return f"{GTP_COLS[c]}{size - r}"


def gtp_to_coord(gtp: Optional[str], size: int = 19) -> Optional[Coord]:
    if not gtp:
        return None
    s = gtp.strip().upper()
    if s in ("PASS", ""):
        return None
    col_ch = s[0]
    if col_ch not in GTP_COLS:
        raise ValueError(f"Invalid GTP column in coordinate: {gtp!r}")
    c = GTP_COLS.index(col_ch)
    if c >= size:
        raise ValueError(f"GTP column out of range for board size {size}: {gtp!r}")
    try:
        row_num = int(s[1:])
    except ValueError as exc:
        raise ValueError(f"Invalid GTP row in coordinate: {gtp!r}") from exc
    r = size - row_num
    if not (0 <= r < size):
        raise ValueError(f"GTP row out of range for board size {size}: {gtp!r}")
    return (r, c)


def sgf_to_coord(val: str, size: int = 19) -> Optional[Coord]:
    v = val.strip().lower()
    if v == "" or (size <= 19 and v == "tt"):
        return None
    if len(v) != 2:
        return None
    c = ord(v[0]) - ord("a")
    r = ord(v[1]) - ord("a")
    if 0 <= r < size and 0 <= c < size:
        return (r, c)
    return None


def other_color(color: str) -> str:
    return "W" if color == "B" else "B"


# ---------------------------------------------------------------------------
# SGF encoding detection & main-branch parser
# ---------------------------------------------------------------------------

def read_sgf_text(path: Path) -> Tuple[str, str]:
    raw = path.read_bytes()
    for enc in ENCODINGS:
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace"), "latin-1"


def parse_sgf_main_branch(sgf_text: str) -> Dict[str, Any]:
    """Parse the first (main) branch of an SGF file, ignoring variation subtrees."""
    n = len(sgf_text)
    i = 0

    def skip_ws(pos: int) -> int:
        while pos < n and sgf_text[pos].isspace():
            pos += 1
        return pos

    def parse_value(pos: int) -> Tuple[str, int]:
        # assumes sgf_text[pos] == '['
        pos += 1
        out: List[str] = []
        while pos < n:
            ch = sgf_text[pos]
            if ch == "\\":
                if pos + 1 < n:
                    nxt = sgf_text[pos + 1]
                    if nxt in ("\n", "\r"):
                        if nxt == "\r" and pos + 2 < n and sgf_text[pos + 2] == "\n":
                            pos += 3
                        else:
                            pos += 2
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
        # assumes sgf_text[pos] == '('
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

    # Find opening '(' of root game tree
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
        if ch == ")":
            break
        if ch == "(":
            # Main branch follows ONLY the first child variation subtree
            if nodes:
                # Follow first variation, skip siblings
                i += 1
                while i < n:
                    i = skip_ws(i)
                    if i >= n:
                        break
                    c2 = sgf_text[i]
                    if c2 == ")":
                        i += 1
                        break
                    if c2 == "(":
                        # Nested variation inside first variation: skip non-first
                        i = skip_subtree(i)
                        continue
                    if c2 == ";":
                        i += 1
                        props: Dict[str, List[str]] = {}
                        while i < n:
                            i = skip_ws(i)
                            if i >= n or sgf_text[i] in (";", "(", ")"):
                                break
                            # Read property ident (uppercase letters)
                            k_start = i
                            while i < n and sgf_text[i].isalpha():
                                i += 1
                            key = sgf_text[k_start:i].upper()
                            if not key:
                                i += 1
                                continue
                            vals: List[str] = []
                            while i < n:
                                i = skip_ws(i)
                                if i < n and sgf_text[i] == "[":
                                    val, i = parse_value(i)
                                    vals.append(val)
                                else:
                                    break
                            props.setdefault(key, []).extend(vals)
                        nodes.append(props)
                    else:
                        i += 1
                # After finishing the first variation, break so sibling variations are ignored
                break
            else:
                i += 1
                continue
        if ch == ";":
            i += 1
            props = {}
            while i < n:
                i = skip_ws(i)
                if i >= n or sgf_text[i] in (";", "(", ")"):
                    break
                k_start = i
                while i < n and sgf_text[i].isalpha():
                    i += 1
                key = sgf_text[k_start:i].upper()
                if not key:
                    i += 1
                    continue
                vals = []
                while i < n:
                    i = skip_ws(i)
                    if i < n and sgf_text[i] == "[":
                        val, i = parse_value(i)
                        vals.append(val)
                    else:
                        break
                props.setdefault(key, []).extend(vals)
            nodes.append(props)
        else:
            i += 1

    if not nodes:
        raise ValueError("SGF contains no nodes.")

    root = nodes[0]
    size = 19
    if "SZ" in root and root["SZ"]:
        sz_raw = root["SZ"][0].split(":")[0]
        try:
            size = int(sz_raw)
        except ValueError:
            size = 19

    meta_keys = ("SZ", "KM", "RU", "HA", "PB", "PW", "BR", "WR", "RE", "DT", "EV", "GN", "PC", "SO")
    metadata: Dict[str, Any] = {"SZ": size}
    for k in meta_keys:
        if k in root and root[k]:
            metadata[k] = root[k][0]
    metadata["SZ"] = size
    try:
        metadata["komi"] = float(metadata.get("KM", 6.5))
    except (ValueError, TypeError):
        metadata["komi"] = 6.5

    setup_b: List[Coord] = []
    setup_w: List[Coord] = []
    for v in root.get("AB", []):
        c = sgf_to_coord(v, size)
        if c is not None:
            setup_b.append(c)
    for v in root.get("AW", []):
        c = sgf_to_coord(v, size)
        if c is not None:
            setup_w.append(c)

    moves: List[Tuple[str, Optional[Coord], str]] = []
    for node in nodes[1:]:
        if "B" in node:
            raw_v = node["B"][0] if node["B"] else ""
            c = sgf_to_coord(raw_v, size)
            moves.append(("B", c, coord_to_gtp(c, size)))
        elif "W" in node:
            raw_v = node["W"][0] if node["W"] else ""
            c = sgf_to_coord(raw_v, size)
            moves.append(("W", c, coord_to_gtp(c, size)))

    return {
        "metadata": metadata,
        "size": size,
        "setup_b": setup_b,
        "setup_w": setup_w,
        "moves": moves,
    }


# ---------------------------------------------------------------------------
# Go Rules Engine & Tactical Tagger
# ---------------------------------------------------------------------------

class IllegalMoveError(ValueError):
    """Raised when attempting an illegal Go move."""


class GoBoard:
    def __init__(self, size: int = 19) -> None:
        self.size = size
        self.grid: List[List[Optional[str]]] = [[None] * size for _ in range(size)]
        self.ko_point: Optional[Coord] = None
        self.captures: Dict[str, int] = {"B": 0, "W": 0}
        self.move_history: List[Tuple[str, Optional[Coord]]] = []

    def copy(self) -> "GoBoard":
        nb = GoBoard(self.size)
        nb.grid = [row[:] for row in self.grid]
        nb.ko_point = self.ko_point
        nb.captures = dict(self.captures)
        nb.move_history = list(self.move_history)
        return nb

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.size and 0 <= c < self.size

    def neighbors(self, r: int, c: int) -> List[Coord]:
        out: List[Coord] = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.size and 0 <= nc < self.size:
                out.append((nr, nc))
        return out

    def get(self, r: int, c: int) -> Optional[str]:
        return self.grid[r][c]

    def set_setup_stone(self, color: str, coord: Coord) -> None:
        r, c = coord
        if self.in_bounds(r, c):
            self.grid[r][c] = color

    def group_and_liberties(self, start: Coord) -> Tuple[Set[Coord], Set[Coord]]:
        r0, c0 = start
        color = self.grid[r0][c0]
        if color is None:
            return set(), set()
        group: Set[Coord] = set()
        libs: Set[Coord] = set()
        q: deque = deque([start])
        group.add(start)
        while q:
            r, c = q.popleft()
            for nr, nc in self.neighbors(r, c):
                v = self.grid[nr][nc]
                if v is None:
                    libs.add((nr, nc))
                elif v == color and (nr, nc) not in group:
                    group.add((nr, nc))
                    q.append((nr, nc))
        return group, libs

    def all_groups(self) -> List[Tuple[str, Set[Coord], Set[Coord]]]:
        seen: Set[Coord] = set()
        groups: List[Tuple[str, Set[Coord], Set[Coord]]] = []
        for r in range(self.size):
            for c in range(self.size):
                col = self.grid[r][c]
                if col is not None and (r, c) not in seen:
                    grp, libs = self.group_and_liberties((r, c))
                    seen.update(grp)
                    groups.append((col, grp, libs))
        return groups

    def play(self, color: str, coord: Optional[Coord], check_tags: bool = True) -> Dict[str, Any]:
        """Play a move on the board and return detailed tactical facts."""
        if color not in ("B", "W"):
            raise IllegalMoveError(f"Invalid color: {color!r}")

        prev_move = self.move_history[-1][1] if self.move_history else None

        # Handle pass
        if coord is None:
            self.ko_point = None
            self.move_history.append((color, None))
            return {
                "color": color,
                "coord": None,
                "gtp": "PASS",
                "captures": [],
                "capture_count": 0,
                "played_group_liberties": 0,
                "atari_groups_after": [],
                "tactical_tags": ["pass"],
                "ko_created": None,
            }

        r, c = coord
        if not self.in_bounds(r, c):
            raise IllegalMoveError(f"Move out of bounds: {coord}")
        if self.grid[r][c] is not None:
            raise IllegalMoveError(f"Intersection occupied: {coord_to_gtp(coord, self.size)}")
        if self.ko_point == coord:
            raise IllegalMoveError(f"Illegal simple ko recapture at {coord_to_gtp(coord, self.size)}")

        opp = other_color(color)

        # Snapshot pre-move adjacent friendly/opponent groups for tagging
        adj_friendly_groups: List[Tuple[Set[Coord], Set[Coord]]] = []
        adj_opp_groups: List[Tuple[Set[Coord], Set[Coord]]] = []
        seen_f: Set[Coord] = set()
        seen_o: Set[Coord] = set()
        for nr, nc in self.neighbors(r, c):
            v = self.grid[nr][nc]
            if v == color and (nr, nc) not in seen_f:
                grp, libs = self.group_and_liberties((nr, nc))
                seen_f.update(grp)
                adj_friendly_groups.append((grp, libs))
            elif v == opp and (nr, nc) not in seen_o:
                grp, libs = self.group_and_liberties((nr, nc))
                seen_o.update(grp)
                adj_opp_groups.append((grp, libs))

        # Place stone
        self.grid[r][c] = color

        captured_coords: List[Coord] = []
        for grp, _ in adj_opp_groups:
            sample = next(iter(grp))
            if self.grid[sample[0]][sample[1]] == opp:
                _, opp_libs = self.group_and_liberties(sample)
                if len(opp_libs) == 0:
                    for cr, cc in grp:
                        self.grid[cr][cc] = None
                        captured_coords.append((cr, cc))

        own_group, own_libs = self.group_and_liberties(coord)
        if len(own_libs) == 0 and len(captured_coords) == 0:
            # Undo suicide
            self.grid[r][c] = None
            raise IllegalMoveError(f"Illegal suicide at {coord_to_gtp(coord, self.size)}")

        self.captures[color] += len(captured_coords)

        # Simple ko detection: captured exactly 1 stone, placing stone forms a group of 1 with 1 liberty
        new_ko: Optional[Coord] = None
        if len(captured_coords) == 1 and len(own_group) == 1 and len(own_libs) == 1:
            new_ko = captured_coords[0]
        self.ko_point = new_ko
        self.move_history.append((color, coord))

        atari_groups_after: List[Dict[str, Any]] = []
        gives_atari = False
        if check_tags:
            seen_after: Set[Coord] = set()
            for nr, nc in self.neighbors(r, c):
                v = self.grid[nr][nc]
                if v == opp and (nr, nc) not in seen_after:
                    grp, libs = self.group_and_liberties((nr, nc))
                    seen_after.update(grp)
                    if len(libs) == 1:
                        gives_atari = True
                        lib_pt = next(iter(libs))
                        atari_groups_after.append({
                            "color": opp,
                            "size": len(grp),
                            "stones": sorted(coord_to_gtp(p, self.size) for p in grp),
                            "liberty": coord_to_gtp(lib_pt, self.size),
                        })

        tactical_tags: List[str] = []
        if check_tags:
            tactical_tags = self._compute_tags(
                color=color,
                coord=coord,
                prev_move=prev_move,
                adj_friendly_groups=adj_friendly_groups,
                adj_opp_groups=adj_opp_groups,
                captured_coords=captured_coords,
                own_group=own_group,
                own_libs=own_libs,
                gives_atari=gives_atari,
            )

        return {
            "color": color,
            "coord": coord,
            "gtp": coord_to_gtp(coord, self.size),
            "captures": sorted(coord_to_gtp(p, self.size) for p in captured_coords),
            "capture_count": len(captured_coords),
            "played_group_size": len(own_group),
            "played_group_liberties": len(own_libs),
            "atari_groups_after": atari_groups_after,
            "tactical_tags": tactical_tags,
            "ko_created": coord_to_gtp(new_ko, self.size) if new_ko else None,
        }

    def _compute_tags(
        self,
        color: str,
        coord: Coord,
        prev_move: Optional[Coord],
        adj_friendly_groups: List[Tuple[Set[Coord], Set[Coord]]],
        adj_opp_groups: List[Tuple[Set[Coord], Set[Coord]]],
        captured_coords: List[Coord],
        own_group: Set[Coord],
        own_libs: Set[Coord],
        gives_atari: bool,
    ) -> List[str]:
        tags: List[str] = []
        r, c = coord
        opp = other_color(color)
        sz = self.size

        if captured_coords:
            tags.append("captures_stones")
        if gives_atari:
            tags.append("gives_atari")
        if len(own_libs) == 1:
            tags.append("atari")
            if not captured_coords:
                tags.append("self_atari")
        if any(len(libs) == 1 for _, libs in adj_friendly_groups) and len(own_libs) >= 2:
            tags.append("saves_atari")
        if len(adj_friendly_groups) >= 2:
            tags.append("connects_groups")
        if len(adj_opp_groups) >= 2:
            # Check if two adjacent opponent groups were truly separate
            distinct_ids = len({frozenset(g) for g, _ in adj_opp_groups})
            if distinct_ids >= 2:
                tags.append("cuts_opponent")

        # Line / point position tags
        dr_edge = min(r, sz - 1 - r)
        dc_edge = min(c, sz - 1 - c)
        line = min(dr_edge, dc_edge) + 1
        if line == 1:
            tags.append("first_line")
        elif line == 2:
            tags.append("second_line")
        if dr_edge == 2 and dc_edge == 2:
            tags.append("corner_3_3")
        if sz == 19 and r in (3, 9, 15) and c in (3, 9, 15):
            tags.append("star_point")

        # Local shape tags
        # Empty triangle: 2x2 square contains 3 friendly and 1 empty
        is_empty_tri = False
        for sr in (r - 1, r):
            for sc in (c - 1, c):
                if 0 <= sr < sz - 1 and 0 <= sc < sz - 1:
                    vals = [
                        self.grid[sr][sc],
                        self.grid[sr][sc + 1],
                        self.grid[sr + 1][sc],
                        self.grid[sr + 1][sc + 1],
                    ]
                    if vals.count(color) == 3 and vals.count(None) == 1:
                        is_empty_tri = True
                        break
            if is_empty_tri:
                break
        if is_empty_tri:
            tags.append("empty_triangle")

        # Bamboo joint (takefu): 2x3 or 3x2 with 4 friendly stones on the two short sides and 2 empty between
        is_bamboo = False
        for sr in range(max(0, r - 1), min(sz - 2, r) + 1):
            for sc in range(max(0, c - 2), min(sz - 3, c) + 1):
                if (
                    self.grid[sr][sc] == color
                    and self.grid[sr + 1][sc] == color
                    and self.grid[sr][sc + 2] == color
                    and self.grid[sr + 1][sc + 2] == color
                    and self.grid[sr][sc + 1] is None
                    and self.grid[sr + 1][sc + 1] is None
                ):
                    is_bamboo = True
                    break
            if is_bamboo:
                break
        if not is_bamboo:
            for sr in range(max(0, r - 2), min(sz - 3, r) + 1):
                for sc in range(max(0, c - 1), min(sz - 2, c) + 1):
                    if (
                        self.grid[sr][sc] == color
                        and self.grid[sr][sc + 1] == color
                        and self.grid[sr + 2][sc] == color
                        and self.grid[sr + 2][sc + 1] == color
                        and self.grid[sr + 1][sc] is None
                        and self.grid[sr + 1][sc + 1] is None
                    ):
                        is_bamboo = True
                        break
                if is_bamboo:
                    break
        if is_bamboo:
            tags.append("bamboo_joint")

        # Hane: adjacent to opponent stone AND diagonally adjacent to friendly stone
        # (classic turn around the head of an opponent stone)
        if adj_opp_groups:
            has_diag_friendly = any(
                self.in_bounds(r + dr, c + dc) and self.grid[r + dr][c + dc] == color
                for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1))
            )
            if has_diag_friendly and not adj_friendly_groups:
                tags.append("hane")

        # Peep (nozoki): orthogonal to empty midpoint between two opponent stones on a line
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            mr, mc = r + dr, c + dc
            if not self.in_bounds(mr, mc) or self.grid[mr][mc] is not None:
                continue
            pr, pc = dc, dr  # perpendicular
            p1 = (mr + pr, mc + pc)
            p2 = (mr - pr, mc - pc)
            if (
                self.in_bounds(*p1)
                and self.in_bounds(*p2)
                and self.grid[p1[0]][p1[1]] == opp
                and self.grid[p2[0]][p2[1]] == opp
            ):
                tags.append("peep")
                break

        # Keima (knight's move) & Kosumi (diagonal) relative to friendly stones
        if not adj_friendly_groups:
            for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
                nr, nc = r + dr, c + dc
                if self.in_bounds(nr, nc) and self.grid[nr][nc] == color:
                    tags.append("keima")
                    break
            for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                nr, nc = r + dr, c + dc
                if self.in_bounds(nr, nc) and self.grid[nr][nc] == color:
                    tags.append("kosumi")
                    break

        # Tenuki: played far from previous move (Manhattan distance >= 8)
        if prev_move is not None:
            dist = abs(r - prev_move[0]) + abs(c - prev_move[1])
            if dist >= 8:
                tags.append("tenuki")

        # Preserve order, deduplicate
        dedup: List[str] = []
        seen: Set[str] = set()
        for t in tags:
            if t not in seen:
                seen.add(t)
                dedup.append(t)
        return dedup

    def nearby_stones(self, center: Optional[Coord], max_manhattan: int = 3) -> List[str]:
        if center is None:
            return []
        r0, c0 = center
        out: List[str] = []
        for r in range(max(0, r0 - max_manhattan), min(self.size, r0 + max_manhattan + 1)):
            for c in range(max(0, c0 - max_manhattan), min(self.size, c0 + max_manhattan + 1)):
                if abs(r - r0) + abs(c - c0) <= max_manhattan and self.grid[r][c] is not None:
                    out.append(coord_to_gtp((r, c), self.size))
        return sorted(out)


# ---------------------------------------------------------------------------
# Fact-pack builder
# ---------------------------------------------------------------------------

def _replay_pv_facts(
    board_before: GoBoard,
    start_color: str,
    pv_gtps: Sequence[str],
    size: int = 19,
    max_len: int = 8,
) -> Dict[str, Any]:
    sim = board_before.copy()
    cur = start_color
    steps: List[Dict[str, Any]] = []
    total_captures = 0
    illegal_at: Optional[int] = None

    for idx, gtp in enumerate(pv_gtps[:max_len], start=1):
        try:
            coord = gtp_to_coord(gtp, size)
            info = sim.play(cur, coord, check_tags=True)
            total_captures += info["capture_count"]
            steps.append({
                "step": idx,
                "color": cur,
                "gtp": info["gtp"],
                "captures": info["captures"],
                "capture_count": info["capture_count"],
                "liberties": info["played_group_liberties"],
                "atari_groups_after": info["atari_groups_after"],
                "tactical_tags": info["tactical_tags"],
            })
        except (IllegalMoveError, ValueError) as exc:
            illegal_at = idx
            steps.append({
                "step": idx,
                "color": cur,
                "gtp": gtp,
                "error": str(exc),
            })
            break
        cur = other_color(cur)

    return {
        "legal_all": illegal_at is None,
        "illegal_at_step": illegal_at,
        "total_captures": total_captures,
        "steps": steps,
    }


def build_fact_pack(
    sgf_path: Path,
    katago_path: Path,
    top_n: int = 5,
    explicit_moves: Optional[List[int]] = None,
) -> Dict[str, Any]:
    sgf_text, encoding = read_sgf_text(sgf_path)
    parsed = parse_sgf_main_branch(sgf_text)
    size = parsed["size"]
    moves = parsed["moves"]

    katago = json.loads(katago_path.read_text(encoding="utf-8"))
    wr_list = katago.get("winrates", [])
    wr_map: Dict[int, Dict[str, Any]] = {int(w["move"]): w for w in wr_list}
    recs_map: Dict[str, List[Dict[str, Any]]] = katago.get("recommendations", {})
    tp_katago_map: Dict[int, Dict[str, Any]] = {
        int(tp["move"]): tp for tp in katago.get("turningPoints", [])
    }

    # Replay entire main branch and record board snapshots + legality
    board = GoBoard(size)
    for c in parsed["setup_b"]:
        board.set_setup_stone("B", c)
    for c in parsed["setup_w"]:
        board.set_setup_stone("W", c)

    snapshots: List[GoBoard] = [board.copy()]  # snapshots[k] is board after k moves
    played_infos: List[Dict[str, Any]] = []
    illegal_moves: List[Dict[str, Any]] = []

    for idx, (color, coord, gtp) in enumerate(moves, start=1):
        try:
            info = board.play(color, coord, check_tags=True)
            played_infos.append(info)
        except IllegalMoveError as exc:
            illegal_moves.append({"move": idx, "color": color, "gtp": gtp, "error": str(exc)})
            played_infos.append({
                "color": color,
                "coord": coord,
                "gtp": gtp,
                "captures": [],
                "capture_count": 0,
                "played_group_liberties": 0,
                "atari_groups_after": [],
                "tactical_tags": ["illegal_detected"],
                "error": str(exc),
            })
        snapshots.append(board.copy())

    # Compute KaTrain-style ScoreLoss and winrate delta per move
    move_metrics: List[Dict[str, Any]] = []
    for idx in range(1, len(moves) + 1):
        color = moves[idx - 1][0]
        w_before = wr_map.get(idx - 1)
        w_after = wr_map.get(idx)
        if not w_before or not w_after:
            continue
        wr_b = float(w_before["blackWinrate"])
        wr_a = float(w_after["blackWinrate"])
        sc_b = float(w_before["blackScoreLead"])
        sc_a = float(w_after["blackScoreLead"])
        delta_wr = round(wr_a - wr_b, 2)
        delta_sc = round(sc_a - sc_b, 2)
        # ScoreLoss from mover's perspective (>= 0 means lost points)
        if color == "B":
            score_loss = round(max(0.0, sc_b - sc_a), 2)
            wr_loss = round(max(0.0, wr_b - wr_a), 2)
        else:
            score_loss = round(max(0.0, sc_a - sc_b), 2)
            wr_loss = round(max(0.0, wr_a - wr_b), 2)
        move_metrics.append({
            "move": idx,
            "color": color,
            "delta_wr": delta_wr,
            "abs_delta_wr": abs(delta_wr),
            "delta_score": delta_sc,
            "score_loss_for_mover": score_loss,
            "wr_loss_for_mover": wr_loss,
        })

    if explicit_moves:
        selected_nums = [m for m in explicit_moves if 1 <= m <= len(moves)]
    else:
        # Rank by winrate swing (matches Issue 3 KataGo turningPoints convention)
        ranked = sorted(move_metrics, key=lambda x: (x["abs_delta_wr"], x["score_loss_for_mover"]), reverse=True)
        selected_nums = [m["move"] for m in ranked[:top_n]]

    turning_points: List[Dict[str, Any]] = []
    for m_num in selected_nums:
        color, played_coord, played_gtp = moves[m_num - 1]
        prev_coord = moves[m_num - 2][1] if m_num >= 2 else None
        prev_gtp = moves[m_num - 2][2] if m_num >= 2 else None
        board_before = snapshots[m_num - 1]
        p_info = played_infos[m_num - 1]

        w_before = wr_map.get(m_num - 1, {})
        w_after = wr_map.get(m_num, {})
        wr_b = round(float(w_before.get("blackWinrate", 50.0)), 2)
        wr_a = round(float(w_after.get("blackWinrate", 50.0)), 2)
        sc_b = round(float(w_before.get("blackScoreLead", 0.0)), 2)
        sc_a = round(float(w_after.get("blackScoreLead", 0.0)), 2)
        delta_wr = round(wr_a - wr_b, 2)
        delta_sc = round(sc_a - sc_b, 2)
        score_loss = round(max(0.0, sc_b - sc_a) if color == "B" else max(0.0, sc_a - sc_b), 2)

        recs_before = recs_map.get(str(m_num - 1), [])
        tp_k = tp_katago_map.get(m_num, {})

        ai_best_rec = recs_before[0] if recs_before else None
        ai_best_gtp = (
            ai_best_rec.get("move")
            if ai_best_rec
            else tp_k.get("bestMove")
        )
        ai_best_wr = (
            round(float(ai_best_rec["blackWinrate"]), 2)
            if ai_best_rec and "blackWinrate" in ai_best_rec
            else None
        )
        ai_best_score = (
            round(float(ai_best_rec["blackScoreLead"]), 2)
            if ai_best_rec and "blackScoreLead" in ai_best_rec
            else None
        )
        raw_pv = (
            ai_best_rec.get("pv", [])
            if ai_best_rec and ai_best_rec.get("pv")
            else tp_k.get("pv", [])
        )
        ai_pv_list: List[Dict[str, str]] = []
        pv_cur = color
        for gtp_tok in raw_pv[:8]:
            ai_pv_list.append({"color": pv_cur, "gtp": str(gtp_tok).upper()})
            pv_cur = other_color(pv_cur)

        ai_pv_verified = _replay_pv_facts(board_before, color, raw_pv, size=size, max_len=8)

        # Build allowed_coords whitelist for verify_commentary.py
        allowed: Set[str] = set()
        for g in (played_gtp, prev_gtp, ai_best_gtp):
            if g and g != "PASS":
                allowed.add(g.upper())
        for r in recs_before[:3]:
            mv = str(r.get("move", "")).upper()
            if mv and mv != "PASS":
                allowed.add(mv)
            for pv_mv in r.get("pv", [])[:8]:
                p_up = str(pv_mv).upper()
                if p_up and p_up != "PASS":
                    allowed.add(p_up)
        for pv_item in ai_pv_list:
            if pv_item["gtp"] != "PASS":
                allowed.add(pv_item["gtp"])
        # Nearby stones within Manhattan distance 3 of played, prev, or AI best
        for center_gtp in (played_gtp, prev_gtp, ai_best_gtp):
            if center_gtp and center_gtp != "PASS":
                try:
                    c_pt = gtp_to_coord(center_gtp, size)
                    allowed.update(board_before.nearby_stones(c_pt, max_manhattan=3))
                except ValueError:
                    pass

        turning_points.append({
            "move": m_num,
            "color": color,
            "played_gtp": played_gtp,
            "prev_gtp": prev_gtp,
            "black_wr_before": wr_b,
            "black_wr_after": wr_a,
            "delta_wr": delta_wr,
            "black_score_before": sc_b,
            "black_score_after": sc_a,
            "delta_score": delta_sc,
            "score_loss_for_mover": score_loss,
            "captures_by_played": {
                "count": p_info["capture_count"],
                "coords": p_info["captures"],
            },
            "played_group_liberties": p_info["played_group_liberties"],
            "atari_groups_after_played": p_info["atari_groups_after"],
            "tactical_tags": p_info["tactical_tags"],
            "ai_best_gtp": ai_best_gtp,
            "ai_best_wr": ai_best_wr,
            "ai_best_score": ai_best_score,
            "ai_top3": [
                {
                    "gtp": str(r.get("move", "")).upper(),
                    "black_wr": round(float(r.get("blackWinrate", 0.0)), 2),
                    "black_score": round(float(r.get("blackScoreLead", 0.0)), 2),
                    "visits": int(r.get("visits", 0)),
                }
                for r in recs_before[:3]
            ],
            "ai_pv": ai_pv_list,
            "ai_pv_verified_facts": ai_pv_verified,
            "allowed_coords": sorted(allowed),
        })

    return {
        "schema": "gofellow.facts.v1",
        "source_sgf": str(sgf_path),
        "sgf_encoding": encoding,
        "source_katago": str(katago_path),
        "engine": katago.get("engine", "unknown"),
        "max_visits": katago.get("maxVisits"),
        "metadata": parsed["metadata"],
        "total_moves": len(moves),
        "all_moves_legal": len(illegal_moves) == 0,
        "illegal_moves": illegal_moves,
        "final_captures": board.captures,
        "turning_points": turning_points,
    }


def _run_self_test() -> int:
    root = Path(__file__).resolve().parent.parent
    sgf_path = root / "샘플/서브스택/데일리-제3호/2026-12-23_kiseon_sf_shin_lee.sgf"
    katago_path = root / "샘플/서브스택/데일리-제3호/katago_analysis.json"
    if not sgf_path.exists() or not katago_path.exists():
        print(f"ERROR: Self-test fixtures not found: {sgf_path} / {katago_path}", file=sys.stderr)
        return 1

    # 1. Test basic Go rules (capture, suicide, simple ko)
    b = GoBoard(9)
    b.play("B", gtp_to_coord("E5", 9))
    b.play("W", gtp_to_coord("E6", 9))
    b.play("W", gtp_to_coord("E4", 9))
    b.play("W", gtp_to_coord("D5", 9))
    cap_info = b.play("W", gtp_to_coord("F5", 9))
    assert cap_info["capture_count"] == 1 and cap_info["captures"] == ["E5"], f"Capture failed: {cap_info}"

    # Suicide check: E5 is surrounded by W stones
    try:
        b.play("B", gtp_to_coord("E5", 9))
        raise AssertionError("Suicide move should have been rejected!")
    except IllegalMoveError:
        pass

    # Ko test
    kb = GoBoard(9)
    for g in ("C5", "D6", "D4"):
        kb.play("B", gtp_to_coord(g, 9))
    for g in ("F5", "E6", "E4"):
        kb.play("W", gtp_to_coord(g, 9))
    kb.play("B", gtp_to_coord("E5", 9))
    r1 = kb.play("W", gtp_to_coord("D5", 9))
    assert r1["capture_count"] == 1 and r1["ko_created"] == "E5", f"Ko setup failed: {r1}"
    try:
        kb.play("B", gtp_to_coord("E5", 9))
        raise AssertionError("Simple ko recapture should have been rejected!")
    except IllegalMoveError:
        pass

    # Variation-ignoring SGF parser test
    var_sgf = "(;GM[1]FF[4]SZ[19]PB[A]PW[B];B[pd];W[dd](;B[qp];W[dq])(;B[dp];W[pq]))"
    parsed_var = parse_sgf_main_branch(var_sgf)
    assert len(parsed_var["moves"]) == 4, f"Expected 4 main-branch moves, got {len(parsed_var['moves'])}"
    assert parsed_var["moves"][2][2] == "R4", f"Expected R4 (qp), got {parsed_var['moves'][2][2]}"

    # 2. Test Issue 3 full game replay & turning points
    pack = build_fact_pack(sgf_path, katago_path, explicit_moves=[116, 74, 49])
    assert pack["total_moves"] == 223, f"Expected 223 moves, got {pack['total_moves']}"
    assert pack["all_moves_legal"], f"Illegal moves found: {pack['illegal_moves']}"
    tp_by_move = {tp["move"]: tp for tp in pack["turning_points"]}
    assert tp_by_move[116]["played_gtp"] == "Q18"
    assert tp_by_move[116]["color"] == "W"
    assert tp_by_move[116]["ai_best_gtp"] == "T17"
    assert tp_by_move[116]["ai_pv_verified_facts"]["legal_all"] is True
    assert tp_by_move[74]["played_gtp"] == "M5"
    assert tp_by_move[74]["ai_best_gtp"] == "E8"
    assert tp_by_move[49]["played_gtp"] == "L4"
    assert tp_by_move[49]["color"] == "B"
    assert tp_by_move[49]["ai_best_gtp"] == "D9"

    print("SELF-TEST PASS: GoBoard rules, ko, suicide, variation SGF parser, Issue 3 (223/223 legal)")
    for m in (116, 74, 49):
        t = tp_by_move[m]
        print(
            f"  Move {m} ({t['color']} {t['played_gtp']}): "
            f"WR {t['black_wr_before']}% -> {t['black_wr_after']}% ({t['delta_wr']:+.2f}%p), "
            f"ScoreLoss={t['score_loss_for_mover']:.2f}, "
            f"AI best={t['ai_best_gtp']}, "
            f"PV legal={t['ai_pv_verified_facts']['legal_all']}, "
            f"tags={t['tactical_tags']}, "
            f"allowed={len(t['allowed_coords'])} coords"
        )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Go Fellow deterministic Go rules engine & KataGo fact-pack builder")
    ap.add_argument("--sgf", type=Path, help="Input SGF file")
    ap.add_argument("--katago", type=Path, help="Input katago_analysis.json file")
    ap.add_argument("--out", type=Path, help="Output facts JSON path")
    ap.add_argument("--top", type=int, default=5, help="Number of top turning points (default 5)")
    ap.add_argument("--moves", type=str, help="Comma-separated explicit move numbers, e.g. 49,74,116")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test against Issue 3")
    args = ap.parse_args()

    if args.self_test or (not args.sgf and not args.katago):
        return _run_self_test()

    if not args.sgf or not args.katago or not args.out:
        ap.error("--sgf, --katago, and --out are all required unless using --self-test")

    explicit = None
    if args.moves:
        explicit = [int(x.strip()) for x in args.moves.split(",") if x.strip()]

    pack = build_fact_pack(args.sgf, args.katago, top_n=args.top, explicit_moves=explicit)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Wrote facts pack ({pack['total_moves']} moves, legal={pack['all_moves_legal']}, "
        f"{len(pack['turning_points'])} turning points) -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
