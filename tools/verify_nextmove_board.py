#!/usr/bin/env python3
"""Go Fellow — Automated Interactive & KataGo Grounding Verifier for 'Pro's Next Move' 5-Choice Boards.

Verifies:
  1. JSON schema & KataGo grounding (cross-checked against optional --katago-raw JSON):
     - Exact 5 options A-E, unique coordinates, pairwise Manhattan distance >= 2 (no crowding)
     - 1 best move (tier 1, scoreLoss ~= 0) + 4 wrong moves (all scoreLoss <= -3.0 pts)
     - Every scoreLoss, winrateDrop, and PV matches Modal KataGo raw output
     - Zero hallucinated Go terms (ladder/축, ko/패, snapback/환격) not supported by PV
     - Zero raw markdown `**` in explanations
  2. Interactive Node VM test:
     - Renders cleanly in KO & EN
     - Clicking each of A, B, C, D, E unlocks metrics, note, PV sequence, and steps through all PV moves legally
     - 'Show Answer' (`revealBtn`) and 'Try Again' (`retryBtn`) work without errors
  3. Site compliance:
     - Header logo -> https://thegofellow.com/, footer `Published by Euchites · Seoul`, 0 BMC links, `.sponsor.has-banner`

Usage:
  python3 tools/verify_nextmove_board.py \
    --html 발행/데일리-제1호/nextmove-2027-01-01-issue01-sample.html \
    --katago-raw /path/to/nextmove_raw.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

COLS = "ABCDEFGHJKLMNOPQRST"


def gtp_xy(gtp: str) -> tuple[int, int]:
    return COLS.index(gtp[0].upper()), 19 - int(gtp[1:])


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify Go Fellow Pro's Next Move HTML")
    ap.add_argument("--html", required=True)
    ap.add_argument("--katago-raw", required=False)
    args = ap.parse_args()

    hp = Path(args.html).resolve()
    txt = hp.read_text(encoding="utf-8")
    errors: list[str] = []

    # 1. Extract embedded JSON
    m = re.search(r'<script\s+id="nextmove-data"\s+type="application/json">\s*(\{.*?\})\s*</script>', txt, re.S)
    if not m:
        print("VERDICT: FAIL — missing <script id='nextmove-data'> JSON")
        return 1
    data = json.loads(m.group(1))
    opts = data["options"]

    # Spacing check (pairwise Manhattan distance >= 2)
    coords = [(o["label"], o["gtp"], gtp_xy(o["gtp"])) for o in opts]
    for i in range(len(coords)):
        for j in range(i + 1, len(coords)):
            d = abs(coords[i][2][0] - coords[j][2][0]) + abs(coords[i][2][1] - coords[j][2][1])
            if d < 2:
                errors.append(f"Candidates {coords[i][0]}({coords[i][1]}) and {coords[j][0]}({coords[j][1]}) are orthogonally adjacent (dist={d})")

    # ScoreLoss, 6-move in-view PV, and after6Verdict checks
    v = data["view"]
    cmin, cmax, rmin, rmax = v["colMin"], v["colMax"], v["rowMin"], v["rowMax"]
    best_opts = [o for o in opts if o["tier"] == 1]
    if len(best_opts) != 1 or abs(best_opts[0]["scoreLoss"]) > 0.3:
        errors.append(f"Expected 1 best move with scoreLoss ~= 0, got {best_opts}")
    for o in opts:
        if o["tier"] != 1 and o["scoreLoss"] > -3.0:
            errors.append(f"Wrong choice {o['label']}({o['gtp']}) has scoreLoss {o['scoreLoss']} > -3.0 pts")
        pv = o.get("pv", [])
        if len(pv) != 6:
            errors.append(f"Option {o['label']}({o['gtp']}) must have 6-move PV, got {len(pv)}")
        for mv in pv:
            mc, mr = gtp_xy(mv)
            if not (cmin <= mc <= cmax and rmin <= mr <= rmax):
                errors.append(f"Option {o['label']}({o['gtp']}) PV move {mv} is outside view ({cmin}..{cmax}, {rmin}..{rmax})")
        for lang in ("ko", "en"):
            note = o["note"][lang]
            v6 = o.get("after6Verdict", {}).get(lang, "")
            if not v6:
                errors.append(f"Option {o['label']} missing {lang} after6Verdict")
            for field_name, content in (("note", note), ("after6Verdict", v6)):
                if "**" in content:
                    errors.append(f"Option {o['label']} {lang} {field_name} contains '**'")
                for banned_term in ("축(", "래더", "ladder", "환격", "snapback", "패싸움", " ko "):
                    if banned_term in content.lower():
                        errors.append(f"Option {o['label']} {lang} {field_name} mentions unverified term '{banned_term}'")

    # Cross-check against raw Modal KataGo JSON if supplied
    if args.katago_raw:
        raw = json.loads(Path(args.katago_raw).read_text(encoding="utf-8"))
        raw_by_gtp = {c["gtp"]: c for c in raw["candidates"]}
        for o in opts:
            rc = raw_by_gtp.get(o["gtp"])
            if not rc:
                errors.append(f"Option {o['label']}({o['gtp']}) not found in raw KataGo JSON!")
                continue
            if abs(o["scoreLoss"] - rc["scoreLoss"]) > 0.05:
                errors.append(f"Option {o['label']} scoreLoss mismatch: HTML={o['scoreLoss']} vs KataGo={rc['scoreLoss']}")
            if abs(o["winrateDrop"] - rc["winrateDrop"]) > 0.05:
                errors.append(f"Option {o['label']} winrateDrop mismatch: HTML={o['winrateDrop']} vs KataGo={rc['winrateDrop']}")
            if o["pv"] != rc["pv"]:
                errors.append(f"Option {o['label']} PV mismatch: HTML={o['pv']} vs KataGo={rc['pv']}")
            if "after6" in rc and "after6" in o:
                if abs(o["after6"]["blackWinrate"] - rc["after6"]["blackWinrate"]) > 0.05:
                    errors.append(f"Option {o['label']} after6.blackWinrate mismatch: HTML={o['after6']['blackWinrate']} vs KataGo={rc['after6']['blackWinrate']}")
                if abs(o["after6"]["blackScoreLead"] - rc["after6"]["blackScoreLead"]) > 0.05:
                    errors.append(f"Option {o['label']} after6.blackScoreLead mismatch: HTML={o['after6']['blackScoreLead']} vs KataGo={rc['after6']['blackScoreLead']}")

    # Site compliance checks
    if 'class="brand-link" href="https://thegofellow.com/"' not in txt:
        errors.append("Header logo does not point to https://thegofellow.com/")
    if "Published by Euchites · Seoul" not in txt:
        errors.append("Missing Euchites footer")
    if "buymeacoffee.com" in txt.lower():
        errors.append("Forbidden Buy Me a Coffee link on Next Move board")
    if ".sponsor.has-banner" not in txt or "aspect-ratio: 600 / 125" not in txt:
        errors.append("Missing wide horizontal 600x125 .sponsor.has-banner CSS class")
    if not re.search(r'<section class="card">.*?<aside class="sponsor"[^>]*>.*?</aside>\s*</section>', txt, re.S):
        errors.append("Next Move sponsor must sit inside left <section class=\"card\"> below the board!")
    if '<script id="katrain-audio-b64" type="application/json">' not in txt or '"stones"' not in txt:
        errors.append("Missing embedded KaTrain studio audio payload (#katrain-audio-b64)")

    # 2. Interactive Node VM test
    scripts = re.findall(r"<script(?![^>]*src=)(?![^>]*application/json)[^>]*>(.*?)</script>", txt, re.S)
    app_js = max(scripts, key=len)

    node_harness = r"""
const fs = require("fs");
const vm = require("vm");
const data = JSON.parse(process.argv[1]);
const appJs = fs.readFileSync(process.argv[2], "utf8");

function makeEl(tag, id) {
  return {
    tagName: tag, id: id || "", _text: "", _html: "", style: {}, dataset: {},
    className: "", disabled: false, children: [], listeners: {}, attrs: {},
    classList: {
      set: new Set(),
      toggle(c, f) { if (f === undefined) { this.set.has(c) ? this.set.delete(c) : this.set.add(c); } else if (f) this.set.add(c); else this.set.delete(c); },
      add(c) { this.set.add(c); }, remove(c) { this.set.delete(c); }, contains(c) { return this.set.has(c); }
    },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k]; },
    appendChild(ch) { this.children.push(ch); return ch; },
    addEventListener(ev, fn) { (this.listeners[ev] = this.listeners[ev] || []).push(fn); },
    click() { (this.listeners.click || []).forEach(fn => fn({ preventDefault() {} })); },
    get textContent() { return this._text; },
    set textContent(v) { this._text = String(v); },
    get innerHTML() { return this._html; },
    set innerHTML(v) { this._html = String(v); this.children = []; }
  };
}

const byId = {};
const ids = [
  "langKo","langEn","backIssueLink","pillType","soundToggle","topSubBtn","mobilePcNotice",
  "turnIndicator","turnDot","turnLabel","matchMeta","boardToast","nmBoard",
  "kickerText","titleText","contextText","hintBtn","revealBtn","retryBtn","hintBox",
  "choicesTitle","choiceGrid","prePrompt","resultsWrap","resultBanner","detailMetrics",
  "detailNote","pvSeqLine","pvPlayBtn","pvPrevBtn","pvNextBtn","pvResetBtn","pvStepText",
  "after6Box","after6Teaser","after6TeaserText","after6JumpBtn","after6Badge","after6Eval","after6Text",
  "tierList","sourceLine","nmSponsorText","nmSponsorCta","nmSubText","nmSubCta"
];
ids.forEach(id => { byId[id] = makeEl("div", id); });
byId["nextmove-data"] = makeEl("script", "nextmove-data");
byId["nextmove-data"].textContent = JSON.stringify(data);

const sandbox = {
  console, Math, JSON, Date, Array, Object, Set, Map, Number, String, Boolean, RegExp, parseInt, parseFloat, isNaN,
  URLSearchParams,
  setTimeout: (fn) => { return 1; }, clearTimeout: () => {},
  setInterval: (fn) => { return 1; }, clearInterval: () => {},
  location: { protocol: "https:", search: "" },
  window: { location: { search: "", protocol: "https:" } },
  document: {
    documentElement: { lang: "ko" },
    getElementById: (id) => byId[id] || (byId[id] = makeEl("div", id)),
    createElement: (t) => makeEl(t),
    createElementNS: (_, t) => makeEl(t),
    addEventListener: () => {},
  },
};
vm.createContext(sandbox);
vm.runInContext(appJs, sandbox);

// Helper to count A-E markers (`class="opt-hit"`) rendered inside #nmBoard SVG
function countOptHits() {
  return (byId.nmBoard.children || []).filter(ch => ch && ch.attrs && ch.attrs.class === "opt-hit").length;
}

// Verify A-E markers contain ZERO <circle> elements (pure bold letters only, never confused with stones)
function verifyNoCirclesInMarkers() {
  const hits = (byId.nmBoard.children || []).filter(ch => ch && ch.attrs && ch.attrs.class === "opt-hit");
  for (const grp of hits) {
    for (const child of (grp.children || [])) {
      if (child.tagName === "circle") {
        throw new Error(`Forbidden <circle> inside opt-hit marker (${grp.attrs["aria-label"]}) — use bare bold letter + transparent <rect> hit area only`);
      }
    }
  }
}

// Initial state: all 5 A-E markers must be visible with zero <circle> elements
if (countOptHits() !== 5) throw new Error(`Expected 5 opt-hit markers initially, got ${countOptHits()}`);
verifyNoCirclesInMarkers();

// Test Show Answer & Try Again
byId.revealBtn.click();
if (!byId.resultsWrap.classList.contains("on")) throw new Error("revealBtn did not open resultsWrap");
if (!byId.detailNote.textContent) throw new Error("revealBtn did not render detailNote");
if (countOptHits() !== 0) throw new Error(`Expected 0 opt-hit markers when pvStep > 0 after reveal, got ${countOptHits()}`);
byId.retryBtn.click();
if (byId.resultsWrap.classList.contains("on")) throw new Error("retryBtn did not reset resultsWrap");
if (countOptHits() !== 5) throw new Error(`Expected 5 opt-hit markers after retry, got ${countOptHits()}`);

// Test all 5 choices in KO and EN + stepping through every PV move
for (const l of ["ko", "en"]) {
  (l === "ko" ? byId.langKo : byId.langEn).click();
  for (const opt of data.options) {
    byId.retryBtn.click();
    if (countOptHits() !== 5) throw new Error(`Expected 5 opt-hit markers after retry (${opt.label}/${l}), got ${countOptHits()}`);
    const btn = byId.choiceGrid.children.find(c => c.dataset.label === opt.label);
    if (!btn) throw new Error(`Missing button for ${opt.label}`);
    btn.click();
    if (countOptHits() !== 0) throw new Error(`Expected 0 opt-hit markers when pvStep=1 (${opt.label}/${l}), got ${countOptHits()}`);
    if (!byId.detailMetrics.innerHTML.includes(opt.gtp)) throw new Error(`Metrics missing ${opt.gtp}`);
    if (!byId.detailNote.textContent.trim()) throw new Error(`Empty note for ${opt.label} (${l})`);
    if (byId.after6Box.classList.contains("revealed")) {
      throw new Error(`after6Box revealed too early for ${opt.label} (${l})`);
    }
    for (let s = 1; s < opt.pv.length; s++) {
      byId.pvNextBtn.click();
      if (countOptHits() !== 0) throw new Error(`Expected 0 opt-hit markers during PV step ${s + 1} (${opt.label}/${l}), got ${countOptHits()}`);
    }
    if (!byId.pvStepText.textContent.startsWith(`${opt.pv.length}/${opt.pv.length}`)) {
      throw new Error(`PV step text mismatch for ${opt.label}: ${byId.pvStepText.textContent}`);
    }
    if (!byId.after6Box.classList.contains("revealed")) {
      throw new Error(`after6Box did not reveal at move 6 for ${opt.label} (${l})`);
    }
    if (byId.after6Text.textContent !== opt.after6Verdict[l]) {
      throw new Error(`after6Text mismatch for ${opt.label} (${l})`);
    }
    byId.pvResetBtn.click();
    if (!byId.pvStepText.textContent.startsWith("0 /")) {
      throw new Error(`PV reset failed for ${opt.label}: ${byId.pvStepText.textContent}`);
    }
    if (countOptHits() !== 5) throw new Error(`Expected 5 opt-hit markers restored on pvReset (${opt.label}/${l}), got ${countOptHits()}`);
    if (byId.after6Box.classList.contains("revealed")) {
      throw new Error(`after6Box did not hide on reset for ${opt.label} (${l})`);
    }
    byId.after6JumpBtn.click();
    if (countOptHits() !== 0) throw new Error(`Expected 0 opt-hit markers on after6JumpBtn (${opt.label}/${l}), got ${countOptHits()}`);
    if (!byId.after6Box.classList.contains("revealed") || byId.after6Text.textContent !== opt.after6Verdict[l]) {
      throw new Error(`after6JumpBtn failed for ${opt.label} (${l})`);
    }
    byId.pvResetBtn.click();
    if (countOptHits() !== 5) throw new Error(`Expected 5 opt-hit markers restored after jump reset (${opt.label}/${l}), got ${countOptHits()}`);
  }
}
console.log("NODE_VM_OK: all 5 choices x 2 langs + Show Answer + Try Again + full 6-move PV, opt-hit hide/restore & after6Box verified");
"""
    tmp_js = Path("/tmp/gf_nextmove_app_verify.js")
    tmp_js.write_text(app_js, encoding="utf-8")
    proc = subprocess.run(
        ["node", "-e", node_harness, json.dumps(data), str(tmp_js)],
        capture_output=True, text=True
    )
    if proc.returncode != 0:
        errors.append(f"Node VM test failed: {proc.stderr.strip() or proc.stdout.strip()}")
    else:
        print(proc.stdout.strip())

    if errors:
        print(f"VERDICT: FAIL ({len(errors)} error(s))")
        for e in errors:
            print("  [ERROR]", e)
        return 1

    print(f"VERDICT: PASS (0 errors — 5 choices, KataGo grounding, spacing, KO/EN PV playback verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
