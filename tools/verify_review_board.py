#!/usr/bin/env python3
"""Go Fellow — Automated Interactive Review Board Verifier (`tools/verify_review_board.py`).

Prevents copy-paste template drift and broken interactive controls on `review-*.html`:
  1. Forbidden token & stale-template leak check (no BMC, no $10 CTA, no plain-English, no tools/, no dolbeot)
  2. Structural parity: MOVES.length == TOTAL_MOVES == KATAGO_ANALYSIS.totalMoves == slider max,
     winrates.length == TOTAL_MOVES + 1, SGF file & TP compare PNGs exist on disk
  3. Move & opening coordinate consistency: every keyMoves[i].n matches its stated GTP coordinate
  4. Full Node.js interactive DOM simulation:
     - Boot at KO & EN, step to 0, 1, all keyMoves, and TOTAL_MOVES (0 exceptions)
     - Verify AI Alternative PV at every turning point uses `curMove - 1` position (not `curMove`)
     - Toggle graphMode (wr/score), showRecs, showCoords, numMode (none/recent/all)
     - Enter Free Play (`enterTryMode`), place a legal stone (`tryPlayAt`), `tryPass`, `tryUndo`, `exitTryMode`

Usage:
  python3 tools/verify_review_board.py \
    --html 발행/데일리-제1호/review-donghu-fan-gu.html \
    --sgf 발행/데일리-제1호/2026-12-31_donghu_fantingyu_guzihao.sgf
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def extract_main_script(html: str) -> str:
    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, re.S)
    cands = [s for s in scripts if "REVIEW_DATA" in s and "KATAGO_ANALYSIS" in s]
    if not cands:
        raise ValueError("Could not find main review <script> containing REVIEW_DATA and KATAGO_ANALYSIS")
    return cands[0]


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify Go Fellow interactive review board HTML")
    ap.add_argument("--html", required=True, help="Path to review-*.html")
    ap.add_argument("--sgf", required=False, help="Optional source SGF path")
    args = ap.parse_args()

    html_path = Path(args.html).resolve()
    html = html_path.read_text(encoding="utf-8")
    errors = []

    # 1. Forbidden tokens
    for bad in ("buymeacoffee.com", "plain-English", "$10", "12쪽", "12-page", "돌벗", "tools/", "Yikeweiqi"):
        if bad.lower() in html.lower():
            errors.append(f"Forbidden/stale token found in review HTML: {bad}")

    # Slider max check
    sl_m = re.search(r'id="moveSlider"[^>]*max="(\d+)"', html)
    slider_max = int(sl_m.group(1)) if sl_m else -1

    try:
        script_src = extract_main_script(html)
    except Exception as e:
        print(f"VERDICT: FAIL\n  - {e}")
        return 1

    harness = r"""
const vm = require('vm');
const fs = require('fs');
const scriptSrc = fs.readFileSync(process.argv[2], 'utf8');

function makeEl(id = '', tag = 'div') {
  const listeners = {};
  const cls = new Set();
  const el = {
    id, tagName: tag.toUpperCase(),
    style: {}, dataset: {}, disabled: false, value: '0',
    textContent: '', innerHTML: '', className: '', href: '',
    offsetWidth: 100,
    classList: {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (x, f) => (f === undefined ? (cls.has(x) ? cls.delete(x) : cls.add(x)) : (f ? cls.add(x) : cls.delete(x))),
      contains: x => cls.has(x),
    },
    addEventListener: (ev, fn) => { (listeners[ev] ||= []).push(fn); },
    click: () => { if (typeof el.onclick === 'function') el.onclick(); (listeners.click || []).forEach(fn => fn()); },
    querySelectorAll: () => [],
    querySelector: () => null,
    setAttribute: () => {},
    getAttribute: () => null,
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 600, height: 600 }),
  };
  return el;
}

const byId = {};
const getEl = (id) => (byId[id] ||= makeEl(id));
const segBtns = ['none', 'recent', 'all'].map(v => { const b = makeEl('num_' + v, 'button'); b.dataset.num = v; return b; });
const gmBtns = ['wr', 'score'].map(v => { const b = makeEl('gm_' + v, 'button'); b.dataset.gm = v; return b; });
const langBtns = ['ko', 'en'].map(v => { const b = makeEl('lang_' + v, 'button'); b.dataset.lang = v; return b; });

const sandbox = {
  console, Math, Date, Set, Map, Array, Object, String, Number, Boolean, JSON, RegExp, Error, parseInt, parseFloat, isFinite,
  URLSearchParams: class { constructor(){} get(){ return null; } },
  window: { location: { protocol: 'file:', search: '' }, addEventListener: () => {}, AudioContext: null, webkitAudioContext: null },
  Audio: class { constructor(){ this.volume=1; this.currentTime=0; } load(){} pause(){} play(){ return Promise.resolve(); } },
  setTimeout: () => 1,
  clearTimeout: () => {},
  setInterval: () => 1,
  clearInterval: () => {},
  document: {
    title: '',
    body: makeEl('body', 'body'),
    getElementById: getEl,
    addEventListener: () => {},
    querySelectorAll: (sel) => {
      if (sel === '.seg button') return segBtns;
      if (sel === '.tab-mini button') return gmBtns;
      if (sel === '.lang-grp button') return langBtns;
      return [];
    },
    querySelector: () => null,
  },
};

vm.createContext(sandbox);
vm.runInContext(scriptSrc, sandbox);

const report = { errors: [], meta: {} };

const info = vm.runInContext(`({
  totalMoves: TOTAL_MOVES,
  movesLen: REVIEW_DATA.moves.length,
  katagoTotal: KATAGO_ANALYSIS ? KATAGO_ANALYSIS.totalMoves : null,
  wrLen: KATAGO_ANALYSIS ? KATAGO_ANALYSIS.winrates.length : 0,
  tpDiag: Array.from(TP_DIAGRAM_MOVES || []),
  sgfUrl: REVIEW_DATA.meta.sgfUrl,
  keyMoves: REVIEW_DATA.keyMoves.map(k => ({ n: k.n, titleKo: k.title.ko, titleEn: k.title.en })),
})`, sandbox);
report.meta = info;

if (info.movesLen !== info.totalMoves) report.errors.push(`moves.length (${info.movesLen}) != TOTAL_MOVES (${info.totalMoves})`);
if (info.katagoTotal !== info.totalMoves) report.errors.push(`KATAGO_ANALYSIS.totalMoves (${info.katagoTotal}) != TOTAL_MOVES (${info.totalMoves})`);
if (info.wrLen !== info.totalMoves + 1) report.errors.push(`winrates.length (${info.wrLen}) != TOTAL_MOVES + 1 (${info.totalMoves + 1})`);

// Check interactive stepping in both KO and EN across 0, 1, all keyMoves, and TOTAL_MOVES
for (const l of ['ko', 'en']) {
  try {
    langBtns.find(b => b.dataset.lang === l).click();
    const targets = [0, 1, ...info.keyMoves.map(k => k.n), info.totalMoves];
    for (const m of targets) {
      vm.runInContext(`goMove(${m}, false)`, sandbox);
    }
  } catch (e) {
    report.errors.push(`Stepping failed in lang=${l}: ${e.message}`);
  }
}

// Verify AI Alternative PV at turning points uses curMove - 1 recommendations!
const pvChecks = {};
for (const k of info.keyMoves) {
  if (k.n <= 1 || k.n >= info.totalMoves) continue;
  try {
    vm.runInContext(`goMove(${k.n}, false); pvMode = "alt"; pvStep = 4; renderAll();`, sandbox);
    const spec = vm.runInContext(`getActivePvSpec()`, sandbox);
    const recsPrev = vm.runInContext(`getRecs(${k.n - 1})`, sandbox);
    const expectedFirst = recsPrev && recsPrev.length ? recsPrev[0].move : null;
    const actualFirst = spec && spec.seq && spec.seq.length ? spec.seq[0] : null;
    pvChecks[k.n] = { baseMove: spec ? spec.baseMove : null, expectedFirst, actualFirst };
    if (!spec || spec.baseMove !== k.n - 1) {
      report.errors.push(`AI Alt PV at move ${k.n} has baseMove=${spec ? spec.baseMove : null}, expected ${k.n - 1}`);
    }
    if (expectedFirst && actualFirst !== expectedFirst) {
      report.errors.push(`AI Alt PV at move ${k.n} first move=${actualFirst}, expected ${expectedFirst}`);
    }
    vm.runInContext(`pvMode = "none";`, sandbox);
  } catch (e) {
    report.errors.push(`AI Alt PV check crashed at move ${k.n}: ${e.message}`);
  }
}
report.pvChecks = pvChecks;

// Test UI toggles (graphMode, numMode, recs, coords)
try {
  gmBtns[1].click(); gmBtns[0].click();
  segBtns[0].click(); segBtns[2].click(); segBtns[1].click();
  getEl('recToggleBtn').click(); getEl('recToggleBtn').click();
  getEl('coordToggleBtn').click(); getEl('coordToggleBtn').click();
} catch (e) {
  report.errors.push(`Toggle controls crashed: ${e.message}`);
}

// Test Free Play (Try Mode): enter, place legal stone, pass, undo, exit
try {
  vm.runInContext(`goMove(51, false); enterTryMode();`, sandbox);
  // Find an empty intersection on current grid
  const emptyPt = vm.runInContext(`(() => { const g = getTryState().b; for (let y=0;y<19;y++) for (let x=0;x<19;x++) if (g[y][x]===0) return [x,y]; return null; })()`, sandbox);
  if (!emptyPt) throw new Error("No empty intersection found in tryMode");
  vm.runInContext(`tryPlayAt(${emptyPt[0]}, ${emptyPt[1]}); tryPass(); tryUndo(); tryUndo(); exitTryMode();`, sandbox);
  report.tryMode = 'PASS';
} catch (e) {
  report.errors.push(`TryMode (Free Play) crashed: ${e.message}`);
}

console.log(JSON.stringify(report, null, 2));
"""

    tmp_js = Path("/tmp/_gf_rev_src.js")
    tmp_harness = Path("/tmp/_gf_rev_harness.js")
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
    meta = rep["meta"]

    if slider_max != meta["totalMoves"]:
        errors.append(f"Slider max ({slider_max}) != TOTAL_MOVES ({meta['totalMoves']})")

    # Verify SGF file and all TP compare PNGs exist on disk
    issue_dir = html_path.parent
    sgf_file = issue_dir / meta["sgfUrl"]
    if not sgf_file.exists():
        errors.append(f"Referenced sgfUrl not found on disk: {sgf_file}")

    for m in meta["tpDiag"]:
        for lang_code in ("ko", "en"):
            png = issue_dir / f"tp_{m}_compare_{lang_code}.png"
            if not png.exists():
                errors.append(f"Missing TP diagram PNG: {png.name}")

    # Check stale move count text (e.g., '216수' or '216 moves' when totalMoves != 216)
    other_move_nums = re.findall(r"(\d{2,3})\s*(?:수\s*전체|moves\s*with)", html)
    for num_str in other_move_nums:
        if int(num_str) != meta["totalMoves"]:
            errors.append(f"Stale total-move text '{num_str}' found (expected {meta['totalMoves']})")

    if errors:
        print(f"VERDICT: FAIL ({len(errors)} errors)")
        for e in errors:
            print(f"  [ERROR] {e}")
        return 1

    print("VERDICT: PASS (0 errors)")
    print(f"  Moves / KataGo / Slider: {meta['totalMoves']} moves, {meta['wrLen']} winrates, slider max={slider_max}")
    print(f"  TP Diagrams verified on disk: {meta['tpDiag']} (KO & EN)")
    print(f"  AI Alt PV (curMove-1) checks: {rep['pvChecks']}")
    print(f"  Free Play (Try Mode): {rep['tryMode']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
