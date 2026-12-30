---
name: go-commentary-master
description: Standard Go Fellow pipeline for writing accurate, plain-English and Korean Go game review commentary backed by KataGo 2-pass facts, deterministic rule checks, modern AI joseki matching, curated proverbs, and strict automated verification.
---

# Go Commentary Master (`Go Fellow`)

Use this skill whenever writing, editing, or reviewing Go game commentary for:
- Daily interactive review boards (`review-*.html`)
- `$10` Custom AI Game Review PDFs (`build_review_pdf.py`)
- Monthly magazine deep reviews

## Mandatory End-to-End Pipeline

1. **Extract Deterministic Rule Facts (`go_rules_facts.py`)**
   - Compute liberties, atari, captures, connections, cuts, ko, and shape tags (`empty_triangle`, `hane`, `peep`, `keima`, `first_line`, `second_line`, `tenuki`, etc.).
   - Never guess legality, stone color, or capture counts from raw prose or memory.

2. **Match Opening Corner Joseki (`joseki_match.py`)**
   - Run: `python3 tools/joseki_match.py --sgf <game.sgf> --out <joseki.json> --max-move 30`
   - Normalizes all 4 corners (UR/UL/LR/LL) with 8 symmetries + color inversion against:
     - `tools/go_knowledge/ai_joseki_names.json` (50 curated modern AI joseki)
     - `tools/go_knowledge/vendor/JosekiExtraction/` (MIT KataGo training/rating trees)
   - If a corner deviates early within moves 1–30, never stop at a one-line "deviated from joseki" label — fall back immediately to `KataGo` early score swing + `boardmatcher` / `go_rules_facts.py` shape tags.
   - For rare unnamed AI sequences, describe shape and intent plainly instead of inventing fake joseki names.

3. **Weave Go Knowledge Bases (`tools/go_knowledge/`)**
   - `proverbs.json` (60 curated original KO/EN proverbs matched by `go_rules_facts.py` tags)
   - `endgame_guide.json` (4-tier priority: Double Sente → Sente → Reverse Sente → Large Gote + classic yose values)
   - Cite at most one fitting proverb per key turning point so prose stays natural and unforced.

4. **Draft Client-Perspective 3-Tier Hybrid Prose**
   - Structure every turning-point note in 3 beats:
     1. **Hook** — one vivid, human sentence capturing the paradox or strategic moment.
     2. **Grounded Fact** — deterministic rule fact (`captures`, `atari`, `shape`, `joseki`) and why it matters.
     3. **KataGo Counterfactual** — best alternative, score difference (`pts` / `집`), and transition to the next phase.
   - **Static PDF / Magazine 3-Tier Notation Priority**:
     1. Move number on the stone (`116`, `117`) when visible
     2. Diagram symbol (`▲`, `A`, `B`) when unnumbered
     3. Coordinate (`Q18`, `S15`) when spelling out PV/variations or preventing clutter
     *(Never invent fake markers like `'B位'`. For 30s Reels, never read coordinates aloud.)*
   - Always frame advice from the reader's perspective when writing a Custom Review PDF (`Black` / `White` or client ID).

5. **Run Automated Verification (`verify_commentary.py --strict`)**
   - Block any unverified coordinates, wrong colors, hallucinated winrates/score swings, or illegal claims.
   - If verification fails, regenerate only the flagged cards (max 2 retries).

6. **Render Final Deliverable (`build_review_pdf.py` / interactive board)**
   - Inject verified JSON cleanly into the Warm Hanji (`#F2ECE0` / `#171614` / `#A83226`) template.
   - Editor performs a quick final visual scan before delivery or publish.

## License & Attribution Safety
- Permitted vendor datasets in `tools/go_knowledge/vendor/`: `yusaaki/JosekiExtraction` (MIT) and `SabakiHQ/boardmatcher` (MIT).
- Never copy prose from `Kogo`, `Josekipedia`, `Sensei's Library`, or `JosekiSage` (CC-BY-NC-SA).
