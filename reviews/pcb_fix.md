# Review: phase `pcb_fix` (round-1 preparation, attempt 1)

bass-(inter)face · prototype v1. Reviewer: independent, 2026-11-24.
Scope: `hardware/bass-interface.kicad_pcb`, `hardware/pcb_fix_report.md`, `hardware/layout/fix_rp2040_decoupling.py`, `hardware/splitplane_report.md`, `hardware/bass-interface.step`, `jlcpcb/` (gerbers.zip, bom.csv, cpl.csv, stock check, src/drill_report.txt, rotation_check.*), DECISIONS.md "Phase: pcb_fix" (C-F01..C-F04), `docs/11_risks.md` must-check 5, `docs/05_layout_notes.md` §4.
Source finding: `reviews/pcb.md` A2-1 / §8 item 7. Not in scope: measurement_kit files (docs/measurements/, assumptions §11, toolchain §9, C-M*).

## What I did myself

- Ran `.venv/bin/python scripts/phase.py check pcb_fix`: **34/34 PASS** (includes the pcb and jlcpcb checks, DRC with `--refill-zones --schematic-parity`: 0 violations, 0 unconnected, 0 parity issues).
- Confirmed `out/pcb_fix/before.kicad_pcb` is byte-identical to `git show HEAD:hardware/bass-interface.kicad_pcb`.
- Diffed the old and new boards with pcbnew (footprints, pad nets, tracks/vias, zones, outline).
- Re-exported all Gerbers and both drill files from the current board with the `export_gerbers.sh` options into a scratch dir and compared them with the contents of `jlcpcb/gerbers.zip` (ignoring comment/date lines): **all 12 layer/drill files identical**.
- Ran DRC at all severities on old and new board: same 33 silkscreen warnings (6 overlap, 8 over copper, 19 edge clearance), no new kind.
- `git diff HEAD` / `git status` on `scripts/`, `SPEC.md`, `sim/` (incl. `sim/limits.json`), `hardware/*.kicad_pro`, `hardware/*.kicad_dru`, `hardware/*.kicad_sch`, `enclosure/`, `hardware/panel_positions.json`, `jlcpcb/bom.csv`, `jlcpcb/stock_check.csv`: **no changes**.

## Requirement table

| Req. | Status | Evidence |
|---|---|---|
| Task 1: C641 ≤ 3 mm from RP2040 (U604) pin 45 VREG_VOUT | ✅ | Recomputed: C641 centre (89.3, 31.0) to pin 45 pad (87.6, 32.562) = **2.309 mm** (before 6.53 mm). Pad 1 to pin pad 1.82 mm. Route: pin stub 0.2 mm × 0.74 mm inside the pin row, then 1.27 mm of 0.3 mm diagonal into pad 1, no via. Own GND via at (91.0, 31.3) via 0.4 mm track, about 1 mm from pad 2. |
| Task 1: C643 ≤ 3 mm from pin 23 DVDD | ✅ | C643 centre (87.9, 41.325) to pin 23 (86.4, 39.438) = **2.411 mm** (before 6.80 mm). Route 1.562 + 0.725 + 0.325 = **2.61 mm** of 0.25 mm F.Cu track, no via. Own GND via at (88.675, 42.4) via 0.4 mm track. |
| RP2040 hardware design guide | ✅ | Guide: 1 µF on VREG_VOUT placed close to the pin, 100 nF at each DVDD pin. Pin map checked on the board: 43 ADC_AVDD / 44 VREG_IN = +3V3, 45 VREG_VOUT = +1V1, 23 and 50 DVDD = +1V1. C641 = 1 µF X5R, C643 = 100 nF X7R, values unchanged. The old 22 mm +1V1 trunk at x = 93.2 is gone. C642 at pin 50 stays 6.46 mm away (not part of the task, recorded). |
| Analog section / panel parts untouched | ✅ | Only footprints moved: C641, C643, TP706 (+3V3 test pad, not fitted). No pad changed net. Changed copper is only in x 83.7…94.8, y 29.2…47.5 (RP2040 corner). Nets touched: +1V1, GND, +3V3 (one via of C636), SWCLK, MCU_GPIN0, XTAL_O (one via, 0.22 mm). No analog net, no USB, MCLK or I²S net. `panel_positions.json` unchanged. |
| SPEC 24: one PCB ≤ 100 × 100 mm, 4 layers, all parts top | ✅ | Edge bounding box identical to HEAD (100.0 × 100.0 mm); flipped footprints: none; 4 copper layers. |
| SPEC 24: In1.Cu uninterrupted GND | ✅ | One GND zone on In1.Cu, 0 tracks, filled area 8760.3 mm² before and after (only via antipads change). |
| SPEC 25: In2.Cu split with kicad-splitplane, clean | ✅ | `splitplane_report.md` line 1 `EXIT_CODE: 0`; re-run with the same MCP call (`use_rules`, `keepouts`, `report`, `edge=1.0`), `ok: true`, no warnings. Board: six supply zones on In2.Cu, each filled as **one piece**; outline areas identical to HEAD (+3V3 934.3, +3V3A 1386.9, +5V 1244.6, +5VA 707.0, +8V2 3019.2, −7V8 1772.6 mm²); the seven no-fill rule areas unchanged. Moved +3V3 via (91.4, 32.4) stays in the +3V3 area. |
| SPEC 28: JLCPCB rules, DRC clean, no loosened rules | ✅ | Gate DRC 0/0/0 with schematic parity (my run). `.kicad_pro` and `.kicad_dru` unchanged versus HEAD. New vias 0.6/0.3 mm like the rest; narrowest new gap ≈ 0.175 mm (SWCLK lane to C643 pad / +1V1 track), well above JLCPCB's 4-layer minimum. |
| SPEC 26/29: package regenerated from the new board | ✅ | Gerbers/drill identical to my fresh export; drill report 943 → 944 vias (+2 GND, −1). CPL: only C641 → (89.3, −31.0) and C643 → (87.9, −41.325) changed, matching the board; rotations unchanged. BOM identical (76 lines); BOM/CPL designators match; 10 Extended types (≤ 15); stock check covers everything, nothing short. `rotation_check.json` changes only `-0.0` → `0.0` at the two rows; `rotation_check.md` unchanged. |
| Cost | ✅ | No part, part type or process added; CHF 62.50 per unit unchanged (below the CHF 80 hard limit; the 60 target overrun is pre-existing and already accepted). |
| Task 6: report, DECISIONS, risks, layout notes | ✅ | `pcb_fix_report.md` has before/after distances, moved items, DRC, files regenerated. C-F01..C-F04 have date, phase, SPEC, alternatives and reason, plus the running cost. Must-check 5 is marked done, the old text is kept, and "one look in KiCad's GUI" is still open. `05` §4 now has the corrected +1V1 figures. |
| Tooling rules | ✅ | `scripts/`, `SPEC.md`, `sim/limits.json` unchanged. The edit script is in `hardware/layout/`. The README warns that pcbnew's Save overwrites `.kicad_pro` with default rules, and the delivered `.kicad_pro` is unchanged. |
| Version marking | ✅ | Report and DECISIONS say "prototype v1"; board silkscreen is unchanged apart from the hidden C643 designator. |

## Findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| F1 | minor | Report §1 gives C641's routed length as 1.96 mm. From the board, pin-pad centre to C641 pad centre along the tracks is 0.04 + 0.70 + 1.27 + 0.03 = **2.03 mm**. Bookkeeping only; the gate value (centre distance 2.31 mm) is correct. | Write "≈ 2.0 mm" in the report, `05` §4 and must-check 5 the next time they are edited. |
| F2 | minor | C643's silkscreen designator is now hidden (4 of the RP2040-corner capacitors have no visible designator). Bring-up probing of the +1V1 ripple (test plan A2-1) has to rely on F.Fab or the assembly drawing. | In the assembly guide / test plan, mark C641 and C643 on a picture of the corner (or show the designator in a free spot next time the board is touched). |
| F3 | minor | SWCLK now runs in a lane between the bottom pin row and C643, ≈ 0.18–0.2 mm from C643 pad 1 and the +1V1 track. SWCLK is idle in normal operation, so this is harmless. Keep it in mind if SWD is ever used while measuring. | None needed; note it if debugging with SWD shows +1V1 disturbance. |
| F4 | minor (carry-over) | C642 at pin 50 (6.46 mm, 11.4 mm routed) and the 0.2 mm +1V1 link under the package are unchanged. N1, A2-3 and A2-4 are left open with sound reasons (analog section / split-plane necks). All are recorded in `11_risks.md` for the next revision and covered by the test plan. | Next revision, as recorded. |
| F5 | minor (carry-over) | The board was again edited by script and never opened in KiCad's GUI. Must-check 5 correctly keeps that open. | Do the one GUI look before ordering, as listed. |

No blocker or major finding. The fix does what A2-1 asked for and follows the RP2040 design guide. It stays inside the RP2040 corner, keeps all board rules (stackup, planes, top-side, outline, DRC with parity), and the JLCPCB package provably matches the new board.

VERDICT: PASS
