# bass-(inter)face · prototype v1 — PCB fix before the round-1 order: RP2040 core decoupling

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) |
| Phase | `pcb_fix` (round-1 preparation), attempt 1, 2026-11-24 |
| Source finding | `reviews/pcb.md` A2-1 (§7) and §8 item 7; `docs/11_risks.md` must-check 5 |
| SPEC | 21 (noise, grounding), 24–28 (one board, 4 layers, all parts on top, solid GND In1.Cu, kicad-splitplane In2.Cu, Economic PCBA, JLCPCB rules), 30–31 (panel parts untouched), Cost |
| Board | `hardware/bass-interface.kicad_pcb` (KiCad 10.0.8), edited with `hardware/layout/fix_rp2040_decoupling.py` (pcbnew; input = the reviewed board of commit `45ebfa8`) |

Coordinates are board coordinates in mm (x from the left edge seen from the front, y from the rear edge; KiCad = board + (100, 40)), as in `docs/05_layout_notes.md`.

## 1. Result

Raspberry Pi's "Hardware design with RP2040" puts the 1 µF output capacitor of the internal core regulator close to VREG_VOUT and a 100 nF capacitor at each DVDD pin. The board now does that for VREG_VOUT (pin 45) and DVDD pin 23.

| | Before (commit `45ebfa8`) | After |
|---|---|---|
| **C641** (1 µF X5R 0603, VREG_VOUT) position | (93.2, 29.2) | **(89.3, 31.0)**, rotation unchanged (0°) |
| C641 centre to the centre of pin 45 (87.6, 32.562) | **6.53 mm** | **2.31 mm** (gate: ≤ 3 mm) |
| C641 pad 1 to pin 45, routed | 11.4 mm of 0.2 mm track (review A2-1) | **1.96 mm**: 0.66 mm escape stub 0.2 mm wide (inside the pin row), then 1.30 mm of 0.3 mm track straight into the pad; no via |
| C641 ground | pad 2 into the F.Cu fill and a via shared with C637 | **own GND via at (91.0, 31.3)**, 0.4 mm track, 0.98 mm from the pad centre |
| **C643** (100 nF X7R 0603, DVDD) position | (93.2, 39.4) | **(87.9, 41.325)**, rotation unchanged (0°) |
| C643 centre to the centre of pin 23 (86.4, 39.438) | **6.80 mm** | **2.41 mm** (gate: ≤ 3 mm) |
| C643 pad 1 to pin 23, routed | 22.3 mm (review A2-1: pin 23 → B.Cu under the package → pin 45 → C641 → trunk x = 93.2 → C643) | **2.61 mm** of 0.25 mm track on F.Cu (straight down out of the pin row, then 0.73 mm across into the pad); no via |
| C643 ground | pad 2 → track → via at (94.8, 39.4) | **own GND via at (88.675, 42.4)**, 0.4 mm track, 1.08 mm from the pad centre |
| +1V1 net | 39.7 mm, 4 vias (review) | the 22 mm trunk C641 → x = 93.2 → C643 is gone; the three +1V1 pins stay joined as before through the B.Cu link under the package (pin 23 via (87.1, 38.1) → B.Cu x = 87.5 → via (87.8, 31.6) → pin 45 stub) and pin 50 → C642 |

Electrically: the loop VREG_VOUT → C641 → ground via → In1.Cu → RP2040 ground pad (nine vias) is now about 2 mm of track plus one via instead of 11.4 mm of 0.2 mm track; scaled with the review's own figure (11 mm ≈ 5 nH, about 0.45 nH/mm for this track over In1.Cu), the track part drops to about 1 nH, plus a few tenths of a nanohenry for the ground via (estimate, not measured). DVDD pin 23 gets its own 100 nF within 2.6 mm instead of 22 mm. Nothing has been built: the test plan items for A2-1 (+1V1 ripple at the capacitors, 100 cold starts with USB enumeration) stay as they are.

Not changed (outside the task): **C642 at pin 50** (100 nF, DVDD) stays where it was, 6.45 mm centre to centre, 11.4 mm routed (review A2-1). The three DVDD pins are joined on the die and pin 23 / pin 45 now carry 100 nF and 1 µF at the pins; pin 50 is the remaining one of the three. Moving it would mean re-laying the QSPI escape of the flash (pins 51–56 beside it); noted for the next revision.

## 2. What else moved (all in the RP2040 corner, x 84–95, y 27–48; nothing in the analog section, no panel part)

| Item | Before | After | Why |
|---|---|---|---|
| +3V3 via of C636 (supply via, split-plane seed) | (90.4, 31.4), staircase track to C636 pad 1 | (91.4, 32.4), 1.4 mm of 0.3 mm track to C636 pad 1 | it stood where C641 pad 2 now is; still inside the +3V3 area |
| SWCLK (debug line, pin 24 → TP604) | pin 24 down, F.Cu at y = 40.9 to a via at (88.4, 40.9), B.Cu diagonal to TP604 | pin 24 down, F.Cu lane at y = 40.575 (below RUN, above C643) to a via at (89.6, 41.2), same B.Cu diagonal to TP604 | C643 now occupies the old path below pins 23–26 |
| MCU_GPIN0 (pin 31 → R633, not fitted) | F.Cu x = 90.2 to y = 40.6, diagonal to a via at (89.0, 41.8), B.Cu x = 89.0 | F.Cu x = 90.2 straight down to a via at (90.0, 42.7), B.Cu to x = 89.0 as before | the old via stood where C643 pad 2 is |
| XTAL_O via (crystal side of R620) | (86.4, 41.9) | (86.3, 42.1), same B.Cu run, same crystal pad | 0.22 mm away from C643 pad 1; 0.2 mm longer, no other change to the crystal nets |
| TP706 (+3V3 test pad, not assembled) | (89.6, 43.0), label above | (89.3, 43.8), label "+3V3" to its right, rotated | made room for the GPIN0 via |
| GND stubs of the old C641 / C643 pads | three segments at (94, 29–30), two segments and the via (94.8, 39.4) | removed (the via (94.2, 30.2) stays: it serves C637) | nothing left without a pad |
| Silkscreen | C636 designator, Y601 designator | moved off the new pads; **C643 designator hidden** (C641, C634, C637 next to it are hidden too; F.Fab keeps all four). Visible designators 141 instead of 142 | DRC at warning level: 33 items, the same 33 legend items as before (19 at the board edge, 8 over pads, 6 overlaps; none of them near the RP2040) |

Unchanged: MCU_MCLK and the I²S clocks (F.Cu only, no via, `hardware/layout/checks.py` passes), the USB pair, RUN, SWDIO, XOUT, XIN, −7V8_B, every footprint other than C641, C643 and TP706, the outline (100.0 × 100.0 mm), all parts on F.Cu, In1.Cu (one GND zone, no track), the nine ground vias in the RP2040 pad. Via count 943 → 944 (2 GND vias added, 1 removed; signal vias moved, not added). All vias 0.6 / 0.3 mm.

## 3. Verification

| Check | Result |
|---|---|
| Gate DRC `kicad-cli pcb drc --severity-error --exit-code-violations --schematic-parity --refill-zones` | **exit 0: 0 violations, 0 unconnected items, 0 schematic parity issues**; also 0 / 0 / 0 without `--refill-zones` on the stored fills |
| DRC at warning level | 33 silkscreen items, identical in number and kind to the board before the fix; no copper, courtyard or dangling item. C641's courtyard sits 0.05 mm clear of the RP2040's |
| kicad-splitplane 0.6.0 (MCP `list_power_nets`, `split_plane`, same arguments as the delivered run) | `ok: true`, no warnings, 70 seeds, six zones with the areas of the attempt-2 run to the digit; filled and stored by `finalize.sh`: every In2.Cu zone one piece. Other resolutions in `hardware/splitplane_report.md` (also closes review A2-5) |
| `hardware/layout/checks.py` | all PASS (9 pad vias, MCLK / BCK F.Cu only, VBUS vias, slot strips 2.00 mm) |
| `hardware/panel_positions.json`, `hardware/bass-interface.step` | panel positions unchanged (file identical); STEP re-exported |
| `.venv/bin/python scripts/phase.py check pcb_fix` | passes (it re-runs the `pcb` and `jlcpcb` checks and measures the two distances) |

## 4. Files regenerated

| File | How | Change |
|---|---|---|
| `hardware/bass-interface.kicad_pcb` | `fix_rp2040_decoupling.py` → split plane (MCP) → `finalize.sh` (fill, store, DRC, `panel.py`, `checks.py`, STEP) | as above |
| `hardware/bass-interface.step`, `hardware/splitplane_preview.png` | `finalize.sh` | re-exported |
| `hardware/splitplane_report.md` | this run | re-run section, full resolution table |
| `jlcpcb/gerbers.zip`, `jlcpcb/src/drill_report.txt` | `jlcpcb/src/export_gerbers.sh` | new copper; 944 vias (0.3 mm) instead of 943 |
| `jlcpcb/bom.csv` | `make_bom_cpl.py` | **identical** (76 lines) |
| `jlcpcb/cpl.csv` | `make_bom_cpl.py` | two rows: C641 → (89.3, −31.0), C643 → (87.9, −41.325); rotations unchanged (TP706 is not a placed part) |
| `jlcpcb/src/rotation_check.json` | `rotation_check.py` | positions only; 358 placements, 291 OK, 0 FAIL, as before |
| `jlcpcb/rotation_check.md` | `rotation_report.py` | **identical** (nothing rotated) |
| `jlcpcb/stock_check.csv`, `loose_parts.csv`, `src/stock_summary.json` | `stock_check.py` (parts database of 2026-11-22, unchanged) | identical; no part type added or changed |
| `jlcpcb/inspection/*.png` | `render_gerbers.py` (gerbonara read-back) | re-rendered |
| cost | `cost_estimate.py` | unchanged: no part, no part type, no extra process; CHF 62.50 per finished unit stands |

## 5. Optional items of `reviews/pcb.md` §8 (item 7)

| Item | Done? | Reason |
|---|---|---|
| A2-1 C641 / C643 | **done** | this report |
| A2-5 split-plane report lists only some resolutions | **done** | all nine values re-run on the edited board and recorded |
| A2-2 `05` §4 figures | done for the RP2040 line | `docs/05_layout_notes.md` §4 corrected (the +1V1 distances) |
| N1 bypass capacitors at U101, U601, PCM5102A, flash; regulator inputs | **left** | U101 / U601 / PCM5102A are the analog section (task: don't touch it); the flash and the regulator inputs need a re-placement of the QSPI and power-entry corner, not a nudge. Works through the plane (review §6); the test plan measures the ripple |
| A2-3 BCK beside ADC1_VREF / ADC2_R, ADC1_DO beside ADC1_R | **left** | converter analog pins, i.e. the analog section; the review estimates it harmless and the test plan has the idle-tone / crosstalk test |
| A2-4 ground via beside each of the six LRCK vias | **left** | the vias are in the converter area between the two ADCs; each new GND via cuts In2.Cu between the +3V3A and +5VA areas where the split already had its narrowest places, so it is not "cheap and safe" without a new pocket / keep-out round; acceptable at 48 kHz (review §6) |
| C642 at pin 50 | left | see §1 |

## 6. Follow-up 2026-11-26: silkscreen only (round-1 order preparation)

Scope: add silkscreen; no footprint, track, via, zone, pad, net or rule changed. Tool: `hardware/layout/add_silk_round1.py` (pcbnew; input = the board of commit `071f29e`), placement measured with shapely on pcbnew polygons. KiCad coordinates in this section (board = KiCad − (100, 40)).

### 6.1 What was added

| Layer | Item | Position (KiCad) | Size |
|---|---|---|---|
| B.SilkS | credits block, 6 lines, left-justified as seen from below, mirrored: `bass-(inter)face · prototype v1` / `designed by Aleksandar Tuzlak` / `power plane made with kicad-splitplane` / `made using Claude` / `If you can read this, the solder mask is working` / `2026-11` | anchors x = 187.75, y = 59.5 … 69.5 (pitch 2.0 mm); extent of the whole bottom group x 132.9 … 187.6, y 59.3 … 70.8 (board: 32.9 … 87.6, 19.3 … 30.8; between the rear jacks and the existing branding) | text 1.2 mm high, 1.0 mm wide, stroke 0.18 mm, KiCad stroke font |
| B.SilkS | Swiss cross: filled 4 × 4 mm square made of four width-0 pinwheel polygons, cross left open (32-unit proportions: 20 overall, arms 6 wide, 7 long → 2.5 mm, 0.75 mm, 0.875 mm) | square x 137.9 … 141.9, y 59.5 … 63.5 | 4 × 4 mm |
| B.SilkS | `Designed in Zürich` under the cross (ü renders in the Gerber, see picture) | anchor (147.25, 64.5) | 1.2 / 1.0 / 0.18 mm |
| F.SilkS | easter egg `hi :)` on **U101** (OPA1679, SOIC-14), centred between the pad rows, along the rows (90°) | (131.075, 114.6): 0.125 mm left of the footprint centre (131.2, 114.6) so the strokes clear the tented vias at (130.1, 114.1) and (132.2, 113.8) | 1.0 mm high, stroke 0.15 mm; bbox x 130.31 … 131.99, y 113.12 … 116.08 |

### 6.2 Measured clearances (silk polygons as plotted)

| | Bottom group | `hi :)` |
|---|---|---|
| nearest mask opening / pad copper | 0.84 mm (J502 pad TN) | 0.61 mm (U101 pad 3; pad rows inner edges 129.70 / 132.70) |
| nearest pad hole / NPTH / mounting hole (hole edge) | 1.26 mm (C505 pad 1) | 6.1 mm |
| board edge | 12.5 mm | 24.0 mm |
| existing silkscreen | 12.9 mm | 2.9 mm |
| tented vias whose hole is touched by a stroke | 25 (none under the cross) | 0 (≈ 0.04 mm clear) |

Vias are tented on both sides (board setting `tenting front yes / back yes`, no per-via override), so they have no mask opening and the silk over them is printed on mask. A whole-board search (0.25 mm steps) found no 38 × 11.5 mm area on the bottom free of vias (944 vias); the chosen position is the minimum of via holes under strokes for this layout with all hard limits met (pads ≥ 0.5 mm, holes and edge ≥ 1 mm).

### 6.3 Proof that nothing else changed

- Raw `diff` of the board file before / after: **only added lines** (145 diff lines, 0 removed or changed).
- `python3 hardware/layout/compare_boards.py <before> <after>`: footprints 411, pads 1098, tracks 6602, vias 944, zones 16 (outline, settings and stored fill polygons), nets 246, rules, outline 8, footprint graphics 4488: **all identical** (same SHA-256 per category); board silkscreen drawings 5 → 17 (12 added: 7 texts, 4 polygons, 1 F-side text). Result: "only silkscreen differs".
- Gerbers: of the 13 files only `B_Silkscreen.gbo` and `F_Silkscreen.gto` differ (timestamps ignored); copper, mask, paste, drill, outline identical.

### 6.4 Verification

| Check | Result |
|---|---|
| DRC `--severity-error --exit-code-violations --schematic-parity --refill-zones` | exit 0: 0 violations, 0 unconnected, 0 parity issues |
| DRC all severities, before vs after | the same 33 warnings (6 silk_overlap, 8 silk_over_copper, 19 silk_edge_clearance, all pre-existing); **no new silkscreen warning** |
| ERC `--severity-error --exit-code-violations` | 0 violations |
| `hardware/layout/checks.py` | all PASS |
| `scripts/phase.py check pcb` / `jlcpcb` / `pcb_fix` | 13/13, 15/15, 34/34 passed |

### 6.5 Files regenerated

| File | How | Change |
|---|---|---|
| `jlcpcb/gerbers.zip`, `jlcpcb/src/drill_report.txt` | `export_gerbers.sh` | silkscreen Gerbers only; drill report timestamp |
| `jlcpcb/bom.csv`, `jlcpcb/cpl.csv` | `make_bom_cpl.py` | **identical** (76 BOM lines, 358 CPL rows) |
| `jlcpcb/src/rotation_check.json`, `jlcpcb/rotation_check.md` | `rotation_check.py`, `rotation_report.py` | identical (291 OK, 0 FAIL) |
| `jlcpcb/inspection/*_copper.png`, `*_silk.png` | `render_gerbers.py` | re-rendered |
| `jlcpcb/inspection/silk_bottom.png`, `silk_bottom_zoom.png`, `u101_easter_egg.png` | new `jlcpcb/src/render_silk_inspection.py` (gerbonara read-back: copper, mask openings, silk, drills; bottom mirrored) | new; inspected: text readable from below, ü correct, cross open, nothing on pads |

Not run: stock check and cost (no part change); `jlcpcb/order_settings.md` and `cost_estimate.md` not touched. `hardware/bass-interface.kicad_pro` was already modified in the working tree before this step (KiCad added default keys `min_groove_width` and net-class defaults; same values) and was left as found.
