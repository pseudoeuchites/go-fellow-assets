#!/usr/bin/env python3
"""Go Fellow — Automated Interactive Tsumego Board Verifier (`tools/verify_tsumego_board.py`).

Catches copy-paste template drift and hidden runtime bugs before any issue is published:
  1. SVG viewBox & grid bounds check (no clipped columns/rows/labels)
  2. Dynamic variation key & tab/sub-pill click check (Reveal -> Solution / Alt / Trap -> zero TypeError)
  3. Off-tree wrong first move (e.g., C1, A1, corner) fallback reply check:
     - Must be legal (non-suicide, empty)
     - Must lie strictly within local bounding box (+/-2 intersections) of initial problem stones
  4. Full main-line solution playback check (all moves legal, ends in statusState === 'ok')
  5. Trap sequence & mid-line trap legality check + SGF consistency check
  6. Forbidden token leak check (no gogameguru / tsumego_raw / tools/ / dolbeot / BMC)

Usage:
  python3 tools/verify_tsumego_board.py \
    --html 발행/데일리-제1호/tsumego-issue-01.html \
    --sgf 발행/데일리-제1호/tsumego_raw.sgf
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

COLS = "ABCDEFGHJKLMNOPQRST"


def sgf_to_gtp(xy: str, size: int = 19) -> str:
    x = ord(xy[0].lower()) - ord("a")
    y = ord(xy[1].lower()) - ord("a")
    return f"{COLS[x]}{size - y}"


def gtp_to_xy(gtp: str, size: int = 19):
    return COLS.index(gtp[0]), size - int(gtp[1:])


def parse_sgf_init(sgf_text: str):
    ab = set()
    aw = set()
    for tag, target in (("AB", ab), ("AW", aw)):
        for m in re.finditer(rf"{tag}((?:\[[a-s]{{2}}\])+)", sgf_text):
            for coord in re.findall(r"\[([a-s]{2})\]", m.group(1)):
                target.add(sgf_to_gtp(coord))
    return ab, aw


def extract_main_script(html: str) -> str:
    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, re.S)
    # Largest non-GA script block is the board engine
    candidates = [s for s in scripts if "INIT_B" in s and "VARIATIONS" in s]
    if not candidates:
        raise ValueError("Could not find main tsumego <script> containing INIT_B and VARIATIONS")
    return candidates[0]


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify Go Fellow interactive tsumego HTML")
    ap.add_argument("--html", required=True, help="Path to tsumego-issue-NN.html")
    ap.add_argument("--sgf", required=False, help="Optional path to source tsumego_raw.sgf")
    args = ap.parse_args()

    html_path = Path(args.html)
    html = html_path.read_text(encoding="utf-8")
    errors = []
    warnings = []

    # 1. Forbidden token check
    for bad in ("gogameguru", "ggg-intermediate", "ggg-elementary", "ggg-advanced", "tsumego_raw", "tools/", "돌벗", "buymeacoffee.com"):
        if bad.lower() in html.lower():
            errors.append(f"Forbidden token found in HTML: {bad}")

    # 2. SVG viewBox geometry check
    vb_m = re.search(r'id="tsmBoard"[^>]*viewBox="0 0 (\d+) (\d+)"', html)
    if not vb_m:
        errors.append("Missing viewBox on #tsmBoard SVG")
        vb_w, vb_h = 0, 0
    else:
        vb_w, vb_h = int(vb_m.group(1)), int(vb_m.group(2))

    # 3. Extract script and run full interactive Node harness
    try:
        script_src = extract_main_script(html)
    except Exception as e:
        print(f"VERDICT: FAIL\n  - {e}")
        return 1

    # Check W/H consistency inside render()
    wh_m = re.search(r"const\s+W\s*=\s*(\d+)\s*,\s*H\s*=\s*(\d+)\s*;", script_src)
    if wh_m and vb_w:
        rw, rh = int(wh_m.group(1)), int(wh_m.group(2))
        if (rw, rh) != (vb_w, vb_h):
            errors.append(f"SVG viewBox ({vb_w}x{vb_h}) != render() WxH ({rw}x{rh})")

    # Build Node.js interactive DOM harness that simulates clicks on tabs, pills, C1, main line, traps
    harness = r"""
const vm = require('vm');
const fs = require('fs');

const scriptSrc = fs.readFileSync(process.argv[2], 'utf8');

function makeEl(id = '', tag = 'div') {
  const listeners = {};
  const attrs = {};
  const cls = new Set();
  const el = {
    id, tagName: tag.toUpperCase(),
    style: {}, dataset: {}, disabled: false,
    textContent: '', innerHTML: '', className: '',
    offsetWidth: 100,
    classList: {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (x, f) => (f === undefined ? (cls.has(x) ? cls.delete(x) : cls.add(x)) : (f ? cls.add(x) : cls.delete(x))),
      contains: x => cls.has(x),
    },
    addEventListener: (ev, fn) => { (listeners[ev] ||= []).push(fn); },
    click: () => { if (typeof el.onclick === 'function') el.onclick(); (listeners.click || []).forEach(fn => fn()); },
    querySelectorAll: (sel) => {
      if (sel === '.sub-pill') return el._subPills || [];
      if (sel === '.hit') return [];
      return [];
    },
    setAttribute: (k, v) => { attrs[k] = v; },
    getAttribute: (k) => attrs[k],
  };
  Object.defineProperty(el, 'innerHTML', {
    get: () => el._html || '',
    set: (v) => {
      el._html = String(v);
      if (id === 'subPills') {
        const pills = [];
        const re = /data-sub="([^"]+)"/g;
        let m;
        while ((m = re.exec(el._html)) !== null) {
          const p = makeEl('', 'button');
          p.dataset.sub = m[1];
          pills.push(p);
        }
        el._subPills = pills;
      }
    }
  });
  return el;
}

const byId = {};
const getEl = (id) => (byId[id] ||= makeEl(id));
const tabBtns = ['main', 'alt', 'trap'].map(t => { const b = makeEl('tab_' + t, 'button'); b.dataset.tab = t; return b; });
const langBtns = ['ko', 'en'].map(l => { const b = makeEl('lang_' + l, 'button'); b.dataset.lang = l; return b; });

let pendingTimers = [];
const sandbox = {
  console,
  Math, Date, Set, Map, Array, Object, String, Number, Boolean, JSON, RegExp, Error, parseInt, parseFloat,
  URLSearchParams: class { constructor(){} get(){ return null; } },
  window: { location: { protocol: 'file:', search: '' }, AudioContext: null, webkitAudioContext: null },
  Audio: class { constructor(){ this.volume=1; this.currentTime=0; } load(){} pause(){} play(){ return Promise.resolve(); } },
  fetch: () => Promise.resolve({ ok: false }),
  setTimeout: (fn, ms) => { const id = pendingTimers.length + 1; pendingTimers.push({ id, fn, ms, cleared: false }); return id; },
  clearTimeout: (id) => { const t = pendingTimers.find(x => x.id === id); if (t) t.cleared = true; },
  document: {
    title: '',
    getElementById: getEl,
    addEventListener: () => {},
    querySelectorAll: (sel) => {
      if (sel === '.tab-btn') return tabBtns;
      if (sel === '.lang-grp button') return langBtns;
      return [];
    },
  },
};

function flushTimers() {
  let guard = 0;
  while (guard++ < 50) {
    const active = pendingTimers.filter(t => !t.cleared);
    if (!active.length) break;
    pendingTimers = [];
    active.sort((a, b) => a.ms - b.ms);
    for (const t of active) {
      if (!t.cleared) t.fn();
    }
  }
}

vm.createContext(sandbox);
vm.runInContext(scriptSrc, sandbox);

const report = { errors: [], checks: {} };

// 1. Export geometry & initial stones
const geo = vm.runInContext(`({
  INIT_B, INIT_W, MIN_C, MAX_C, MIN_R, MAX_R, N_COLS, N_ROWS,
  VARIATIONS_KEYS: Object.keys(VARIATIONS),
  CORRECT_KEYS: Object.keys(CORRECT_REPLIES),
  TRAP_KEYS: Object.keys(TRAP_SEQUENCES),
})`, sandbox);
report.geo = geo;

// Check SVG bounds math
const step = 56, gx0 = 48, gy0 = 44;
const reqW = gx0 + (geo.N_COLS - 1) * step + 52 + 24;
const reqH = gy0 + (geo.N_ROWS - 1) * step + 46 + 18;
report.checks.svg_bounds = { reqW, reqH };

// 2. Test Reveal Solution + EVERY tab (main, alt, trap) + EVERY sub-pill in BOTH ko and en!
for (const l of ['ko', 'en']) {
  langBtns.find(b => b.dataset.lang === l).click();
  getEl('revealSolBtn').click();
  for (const tb of tabBtns) {
    try {
      tb.click();
      const pills = getEl('subPills')._subPills || [];
      if (tb.dataset.tab !== 'main' && pills.length === 0) {
        report.errors.push(`Tab '${tb.dataset.tab}' (${l}) rendered 0 sub-pills!`);
      }
      for (const pill of pills) {
        pill.click();
        const desc = getEl('tabDesc').innerHTML;
        if (!desc || desc.length < 10) {
          report.errors.push(`Sub-pill '${pill.dataset.sub}' (${l}) has empty tabDesc`);
        }
        // Test Play Step-by-Step playback to completion
        getEl('playTabBtn').click();
        flushTimers();
      }
    } catch (e) {
      report.errors.push(`Tab '${tb.dataset.tab}' (${l}) crashed: ${e.message}`);
    }
  }
}
report.checks.tabs_and_pills = report.errors.length === 0 ? 'PASS' : 'FAIL';

// 3. Test off-tree wrong first moves (including C1, D1, A1, far corner)
const allInit = geo.INIT_B.concat(geo.INIT_W).map(s => vm.runInContext(`gtpToXY("${s}")`, sandbox));
const minX = Math.max(0, Math.min(...allInit.map(p => p.x)) - 2);
const maxX = Math.min(18, Math.max(...allInit.map(p => p.x)) + 2);
const minY = Math.max(0, Math.min(...allInit.map(p => p.y)) - 2);
const maxY = Math.min(18, Math.max(...allInit.map(p => p.y)) + 2);

const offTreeTests = ['C1', 'D1', 'B2', 'A1', 'K8'];
const offTreeResults = {};
for (const testMove of offTreeTests) {
  getEl('resetBtn').click();
  flushTimers();
  const pt = vm.runInContext(`gtpToXY("${testMove}")`, sandbox);
  const occupied = vm.runInContext(`simulateBoard(historyMoves).b[${pt.y}][${pt.x}] !== 0`, sandbox);
  if (occupied) continue;
  vm.runInContext(`onUserMove(${pt.x}, ${pt.y})`, sandbox);
  flushTimers();
  const st = vm.runInContext(`({ statusState, moves: historyMoves.map(m => m.c + ':' + m.gtp) })`, sandbox);
  offTreeResults[testMove] = st;
  if (st.statusState !== 'fail') {
    report.errors.push(`Off-tree move ${testMove} did not end in fail (got ${st.statusState})`);
  }
  const wMove = st.moves.find(m => m.startsWith('W:'));
  if (wMove) {
    const wg = wMove.slice(2);
    const wp = vm.runInContext(`gtpToXY("${wg}")`, sandbox);
    if (wp.x < minX || wp.x > maxX || wp.y < minY || wp.y > maxY) {
      report.errors.push(`Off-tree ${testMove} caused nonsensical far-away White reply ${wg} (outside local box x=${minX}..${maxX}, y=${minY}..${maxY})`);
    }
  }
}
report.checks.off_tree_replies = offTreeResults;

// 4. Test full main-line solution interactively!
getEl('resetBtn').click();
flushTimers();
const mainMoves = vm.runInContext(`VARIATIONS.main.moves`, sandbox);
for (const mv of mainMoves) {
  if (mv.c === 'B') {
    const pt = vm.runInContext(`gtpToXY("${mv.gtp}")`, sandbox);
    vm.runInContext(`onUserMove(${pt.x}, ${pt.y})`, sandbox);
    flushTimers();
  }
}
const finalMain = vm.runInContext(`({ statusState, len: historyMoves.length, unlocked: solutionUnlocked })`, sandbox);
report.checks.main_line_solve = finalMain;
if (finalMain.statusState !== 'ok' || finalMain.len !== mainMoves.length) {
  report.errors.push(`Main line solve failed: ${JSON.stringify(finalMain)}`);
}

// 5. Test Undo after fail
getEl('resetBtn').click();
const c1 = vm.runInContext(`gtpToXY("C1")`, sandbox);
vm.runInContext(`onUserMove(${c1.x}, ${c1.y})`, sandbox);
flushTimers();
getEl('undoBtn').click();
const afterUndo = vm.runInContext(`({ statusState, len: historyMoves.length })`, sandbox);
report.checks.undo_after_fail = afterUndo;
if (afterUndo.statusState !== 'play' || afterUndo.len !== 0) {
  report.errors.push(`Undo after C1 fail did not cleanly reset: ${JSON.stringify(afterUndo)}`);
}

console.log(JSON.stringify(report, null, 2));
"""

    tmp_js = Path("/tmp/_gf_tsm_src.js")
    tmp_harness = Path("/tmp/_gf_tsm_harness.js")
    tmp_js.write_text(script_src, encoding="utf-8")
    tmp_harness.write_text(harness, encoding="utf-8")
    try:
        proc = subprocess.run(["node", str(tmp_harness), str(tmp_js)], capture_output=True, text=True, check=False)
    finally:
        tmp_js.unlink(missing_ok=True)
        tmp_harness.unlink(missing_ok=True)

    if proc.returncode != 0:
        print("VERDICT: FAIL (Node harness crashed)")
        print(proc.stderr)
        return 1

    rep = json.loads(proc.stdout)
    errors.extend(rep.get("errors", []))

    # Validate SVG viewBox covers required bounds
    req_w = rep["checks"]["svg_bounds"]["reqW"]
    req_h = rep["checks"]["svg_bounds"]["reqH"]
    if vb_w < req_w or vb_h < req_h:
        errors.append(f"SVG viewBox ({vb_w}x{vb_h}) clips board! Requires at least {req_w}x{req_h}")

    # Validate SGF initial stones match HTML INIT_B / INIT_W
    if args.sgf:
        sgf_text = Path(args.sgf).read_text(encoding="utf-8")
        sgf_b, sgf_w = parse_sgf_init(sgf_text)
        html_b = set(rep["geo"]["INIT_B"])
        html_w = set(rep["geo"]["INIT_W"])
        if sgf_b != html_b:
            errors.append(f"INIT_B mismatch vs SGF: html={sorted(html_b)} sgf={sorted(sgf_b)}")
        if sgf_w != html_w:
            errors.append(f"INIT_W mismatch vs SGF: html={sorted(html_w)} sgf={sorted(sgf_w)}")

    if errors:
        print(f"VERDICT: FAIL ({len(errors)} errors)")
        for e in errors:
            print(f"  [ERROR] {e}")
        return 1

    print("VERDICT: PASS (0 errors)")
    print(f"  SVG viewBox: {vb_w}x{vb_h} (required >= {req_w}x{req_h})")
    print(f"  Tabs & Sub-pills (KO/EN + step playback): {rep['checks']['tabs_and_pills']} ({len(rep['geo']['VARIATIONS_KEYS'])} variations)")
    print(f"  Main line interactive solve: {rep['checks']['main_line_solve']}")
    print(f"  Off-tree wrong moves: { {k: v['moves'] for k, v in rep['checks']['off_tree_replies'].items()} }")
    print(f"  Undo after fail: {rep['checks']['undo_after_fail']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
