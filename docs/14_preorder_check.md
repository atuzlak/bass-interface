# 14 · Pre-order check, order round 1 (prototype v1)

Independent review before the round-1 order of **bass-(inter)face · prototype v1**. Scope (user decision C-R01): main PCB only, PCB qty 5, Economic PCBA qty 2, main-board through-hole parts for one unit, Alps pots for five units. No box, no front panel, no rear panel.

Date: 2026-11-26. Reviewed: the uncommitted working tree on top of `071f29e`. Nothing was committed, ordered or uploaded. This file is the only one I wrote. Scratch outputs are in the session scratchpad; the DRC and ERC reports are in `out/drc_preorder.json` and `out/erc_preorder.json`.

## 1. What I checked and what I found

| # | Item | Result | Evidence (re-run by me unless stated) |
|---|---|---|---|
| A1 | DRC, errors only, `--schematic-parity --refill-zones` | ✅ 0 violations, 0 unconnected, 0 parity issues, exit 0 | `kicad-cli` 10.0.8 → `out/drc_preorder.json` |
| A2 | ERC, errors only | ✅ 0 violations, exit 0 | `out/erc_preorder.json` |
| A3 | DRC or zone refill writes the board? | ✅ no | sha256 of `.kicad_pcb`, `.kicad_pro` and all 10 `.kicad_sch` are the same before and after DRC, ERC and the phase checks. `git status` is unchanged. |
| A4 | `scripts/phase.py check pcb` / `jlcpcb` / `pcb_fix` | ✅ 13/13, 15/15, 34/34 | re-run |
| A5 | Only silkscreen changed in `.kicad_pcb` | ✅ | `git diff`: 2 hunks, 0 removed lines, only 12 added items: 4 `gr_poly` on B.SilkS, 7 `gr_text` on B.SilkS, 1 `gr_text` on F.SilkS. |
| A6 | Gerbers: only silk layers differ from HEAD | ✅ | I unzipped the HEAD and current `gerbers.zip` and compared them with `G04`/`%TF` lines ignored. Only `B_Silkscreen.gbo` and `F_Silkscreen.gto` differ. Copper (4 layers), mask, paste, outline, PTH and NPTH are identical. Same file list. |
| A7 | `gerbers.zip` matches the current board | ✅ | Fresh export with the exact flags of `export_gerbers.sh` into scratch. All 11 Gerber layers match the zip, comments excluded. |
| A8 | DRC warnings (all severities) before and after | ✅ the same 33 pre-existing silk warnings (19 edge clearance, 8 silk over copper, 6 overlap). None is new. | HEAD board vs current board, scratch copies. 11 extra `lib_footprint_issues` came from my scratch copy without `lib/`; they are not on the real board. |
| A9 | `.kicad_pro` change | ✅ harmless | Semantic JSON diff: keys reordered, net classes reordered (all 5 classes identical by name), and one added default key `min_groove_width: 0.0`. No rule or net-class value changed. |
| A10 | Text sizes, font, mirror | ✅ | via pcbnew: all 7 B-side texts are 1.2 mm high, 1.0 mm wide, 0.18 mm stroke, KiCad stroke font (no TTF), not bold or italic, `mirror` true, justify left/top. Anchor at x 187.75 with the text extending towards smaller x, so it reads left to right from below. `hi :)` is 1.0 / 1.0 / 0.15 mm, not mirrored, F.SilkS. |
| A11 | Exact strings | ✅ | `bass-(inter)face · prototype v1`, `designed by Aleksandar Tuzlak`, `power plane made with kicad-splitplane`, `made using Claude`, `If you can read this, the solder mask is working`, `2026-11`, `Designed in Zürich`, `hi :)`. The ü is present in the Gerber read-back. |
| A12 | Clearances, B side (shapely on pcbnew polygons) | ✅ | nearest pad copper 0.837 mm (J502 TN); nearest pad/NPTH hole edge 1.262 mm (C505); board edge 12.37 mm; existing silk 12.9 mm |
| A13 | Clearances, `hi :)` | ✅ | inside U101's F.CrtYd. Nearest pad 0.613 mm (pads 3/4/5); right row 0.715 mm. Glyph bbox centre x = 131.149 vs row midpoint 131.20, i.e. 0.05 mm off centre, effectively centred. Along the rows (90°). It does not cross any via drill (0.063 mm clear) but it does cross 2 tented via annuli. |
| A14 | Swiss cross | ✅ | Square 137.9…141.9 × 59.5…63.5 = 4.0 × 4.0 mm. The cross is left open: 2.5 mm overall, arms 0.75 mm wide, arm length 0.875 mm, so 0.875 / 0.75 = 7/6 (1/6 longer than wide). The 4 pinwheel polygons cover exactly the square minus the cross: I checked each quadrant and arm gap, there are no overlaps or holes. No via under the cross. |
| A15 | Bottom text over vias | ⚠️ 25 via drills and 27 via annuli lie under strokes | See finding N1. Vias are tented on both sides (`tenting front yes / back yes`). The mask Gerbers are unchanged, so there are no openings there. |
| A16 | Gerber read-back images | ✅ | `silk_bottom.png` and `silk_bottom_zoom.png`: read correctly from below, ü correct, cross open, nothing on pads. `u101_easter_egg.png`: between the rows, clear of the pads. |
| D1 | BOM ↔ CPL | ✅ | 76 BOM lines, 358 designators (all unique), Quantity column = designator count on every line, 76 distinct LCSC numbers all `C\d+`. CPL has 358 unique rows, all `top`, identical set to the BOM. `bom.csv` and `cpl.csv` are byte-identical to HEAD. |
| D2 | Stock file coverage | ✅ | `stock_check.csv` has the same 76 LCSC numbers as the BOM: 65 Basic, 10 Extended, 1 Preferred Extended (C25190). Every row is `OK`. Stock ≥ 2 × the 5-board need on every line. Compared with HEAD, only stock, price, date and source changed; `library_type` is unchanged on all 76 lines and all 17 loose lines. |
| D3 | Live stock snapshot | ✅ plausible (not re-queried) | `preorder_live_2026-11-26.json` has 93 entries (76 + 17). Spot checks match `preorder_stock_check.md`, e.g. PJ-611C LCSC `minBuyNumber` 5, SK12D07VG4 20, NJM4556AD LCSC stock 74, OPA1679 2 279. I did not query JLCPCB or LCSC again. |
| D4 | Extended ≤ 15; ≤ 100 × 100 mm; top side only | ✅ | 10 Extended (11 if C25190 is charged as Extended). Edge.Cuts 100.0 × 100.0 mm (100.1 including line width). 0 footprints on B.Cu. |
| B1 | Round-1 docs: no front panel or box items | ✅ | `lcsc_round1.csv` has 11 lines, all `main board`. The 6 front-panel lines (SW901/SW902/J902/D901–D906) are removed. Each remaining row matches `loose_parts.csv` in MPN and designators. The README "What to order" lists only the main board. `order_settings.md` has a round-1 banner listing the sections to skip; I checked each section reference against the file and they point to the right items. |
| B2 | Quantities | ✅ | PCB 5, PCBA 2 (README table and "Settings that differ") |
| B3 | Cost arithmetic | ✅ | Loose parts 10.674 + 24.42 = 35.09 USD. PCBA fees 8.18 + 1.53 + 30.70 + 3.03 + 0.45 = 43.89. Goods 125.94 USD = 105.79 CHF. VAT 8.1 % × 126.79 = 10.27. Clearance 16 + 3.80 = 19.80. Total 105.79 + 21.00 + 10.27 + 19.80 = **156.86 CHF**. Everything is marked as an estimate. I did not recompute the SMD line (31.96); the pre-order check gives 30.55–31.73 from newer data. |
| B4 | LCSC MOQs reflected? | ⚠️ only in `jlcpcb/preorder_stock_check.md` | See N2 |
| B5 | Testing without the front panel | ✅ documented | README "Consequence for testing": J901 hand-wiring table, affected test-plan sections, J901 pin-7/8 short warning (also risk R1-1 in `docs/11_risks.md`). The skipped box gate and its consequence are stated. |
| C1 | Renders: 10 PNGs, sizes | ✅ | 4 square images at 2400 × 2400, 6 at 2400 × 1600. Views: top, bottom, angle, iso, RP2040 close-up, each in 2 light sets. |
| C2 | Renders: content and look | ✅ | I opened all 10. PCB only, nothing cut off. Studio dark has a dark grey background; neutral has a light grey background with soft light. The bottom view is mirrored correctly (USB-C and rear jacks on the mirrored side) and all six credit lines plus "Designed in Zürich" are legible at 100 %. Close-up is on U604 with U604 in focus. `qc.json`: 0 % of board pixels have any channel ≥ 250 (max 224). |
| C3 | Render source | ✅ | The board sha256 `0f6e5fcf…c2c691` named in `renders/pcb_v1/README.md` equals the current board. |
| G1 | "prototype v1" | ✅ | on both board sides (old and new silk), round-1 README, order_settings, renders README |
| G2 | Nothing measured invented | ✅ | Stock values are fetched data with timestamps. All costs are marked E / FEE / DB. No bench values. |
| G3 | Decisions recorded | ✅ | C-F05, C-R01 and C-D04 are present with date, SPEC numbers, alternatives and reasons. Risks updated. |

## 2. Findings

### Blocking (NO-GO)

None.

### Non-blocking. Fix before clicking "order" (documentation only, minutes)

**N0. Stale board hash in the order documents.** `orders/round1/README.md`, step 2 of "Before you click order", tells you to upload only files generated from "the board you order (sha256 of the board in `jlcpcb/order_settings.md`, header table)". That header still says `551eac73…36e290`. This hash belongs to neither HEAD (`62ec4eab…`) nor the current board (`0f6e5fcf…c2c691`); it has been stale since phase `pcb_fix`. The same step still says "`jlcpcb/` is being regenerated", but the regeneration is finished. The uploaded files themselves are correct (A6, A7). The danger is that a careful check gives a false "mismatch", or that a stale package later passes unnoticed.
*Fix:* in `jlcpcb/order_settings.md`, set the header to sha256 `0f6e5fcfd70d994bc56f0a0d5708efbc3e156f62369d3fc91550bc22f9b2c691` and date 2026-11-26. In the README, replace "is being regenerated" with "was regenerated (`hardware/pcb_fix_report.md` §6)". While editing, change "all 943 vias" in `order_settings.md` §3 to 944.

### Non-blocking recommendations

**N1. The bottom credits block crosses 25 tented via holes (and 27 via annuli).** It meets the stated hard limits: pads ≥ 0.5 mm, pad, NPTH and mounting holes ≥ 1 mm, edge ≥ 1 mm. It does not meet a literal reading of "≥ 1 mm from holes" if via holes count as holes. Printability assessment:
- The vias are tented on both sides and the mask Gerbers have no openings there. JLCPCB prints the legend on the mask and does not clip it at tented vias.
- Worst case: a tent that is not fully closed leaves a dot of about 0.3 mm with missing or uneven ink inside a 1.2 mm glyph. That is cosmetic only. The Gerber read-back and the renders show the text legible with the via dots inside it.
- Nothing is electrically affected: the legend is not conductive and the vias stay tented.
- The search for a via-free area of 38 × 11.5 mm is documented (none exists among 944 vias). The cross itself is via-free.

*Acceptable for a prototype.* If perfect lettering matters, the only cheap alternative is smaller text. I don't recommend it, because 1.2 mm is already the minimum the brief allows.

**N2. LCSC minimum order quantities are not in the round-1 order files.** PJ-611C has a minimum of 5 (CSV: 2) and SK12D07VG4 a minimum of 20 (CSV: 6). This is recorded only in `jlcpcb/preorder_stock_check.md`. `orders/round1/lcsc_round1.csv` and the README cost table still use 2 and 6. The cost effect is +USD 1.63, and NMJ6HCD2 is +USD 0.95 at the 1–9 price tier. The pre-order check shows the total stays within ±1.4 %. If the CSV is pasted into LCSC's BOM tool as it is, the cart rounds up or warns.
*Fix:* set `qty_round1` to 5 and 20 in the CSV, and add one sentence about the MOQs to the README "What to order" table.

**N3. The `order_settings.md` banner does not name §4 "PCBA Qty 5" or the §0 "assemble all 5" advice** among the items that differ in round 1. The banner text itself says "PCBA qty 2" and the README says it explicitly, so the risk is low. *Fix:* add "§4 PCBA Qty → 2" to the banner.

**N4. Renders are slightly darker than asked for.** The brief asked for studio dark at 1–1.5 stops below the old renders. The measured value is 1.57 stops (top) and 1.80 stops (bottom), and these are lower bounds because the old renders clip. They are not underexposed: the board is clearly readable. Purely cosmetic. If you want to change it, raise studio dark's exposure by about 0.3 EV in a later re-render. `hi :)` is hidden under U101 in all renders, as on a real assembled board. That is documented.

**N5. Hygiene before committing.** Several untracked items are not part of this change: `Claude outputs/`, `exports/`, `docs/15_*.pdf`, `docs/16_*.pdf`, `docs/article_src/`, `docs/report_src/`, `docs/ai_process/`. Don't sweep them in with `git add -A` by accident. Do commit the new scripts and inspection images together with the board: `add_silk_round1.py`, `compare_boards.py`, `render_silk_inspection.py`, `render_pcb_v1.py`, `qc_pcb_v1.py`, `jlcpcb/inspection/*`.

**N6. Items still open from the must-check list, already documented.** These are not new findings; I list them here for completeness:
- One look at the board in KiCad's GUI.
- Run JLCPCB's impedance calculator for the USB pair.
- Check the 35 polarised placements in JLCPCB's placement preview.
- Do the 1:1 print fit check of the jacks, pots, XLR and slide switch.
- Re-check stock if the order is placed after 2026-11-27.
- The box gate (must-check 1) is skipped on purpose. The round-1 boards are valid for electrical tests, but their jack positions assume the JLCMC box.

## 3. Verdict

The board change is silkscreen only, and I proved it three ways: file diff, Gerber diff and a fresh re-export. DRC, ERC and the three phase checks are clean. The silk geometry meets the brief. BOM, CPL and stock are consistent and within the JLCPCB Economic PCBA limits. The round-1 scope, quantities and cost arithmetic are correct, and the renders meet the brief. The only things to touch before clicking "order" are the stale hash and wording in the order documents (N0), and optionally the MOQ quantities in the CSV (N2). Neither affects what JLCPCB manufactures.

VERDICT: GO

---
**Addendum (orchestrator, 2026-11-26, after the verdict):** N0, N2 and N3 were applied. In `jlcpcb/order_settings.md`: the board sha256 is updated to `0f6e5fcf…c2c691`, the via count to 944, and the round-1 banner now says PCBA Qty 2. In `lcsc_round1.csv`: PJ-611C is set to 5 and SK12D07VG4 to 20 (LCSC minimum quantities), with a note in the README. The README now says "was regenerated". `phase.py check jlcpcb` was re-run: 15/15. The verdict is unchanged.
