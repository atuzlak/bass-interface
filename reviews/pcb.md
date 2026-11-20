# bass-(inter)face · prototype v1 — review of phase `pcb` (attempt 5)

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 |
| Phase / attempt | pcb · attempt 5 (re-review after the attempt-4 findings B1, M1, M2, N1–N9) |
| Review date | 2026-11-20 |
| Reviewed files | `hardware/bass-interface.kicad_pcb` (saved 08:53), `.kicad_pro`, `.kicad_dru`, `hardware/splitplane_report.md`, `hardware/panel_positions.json`, `hardware/bass-interface.step`, `hardware/step/main.step`, `hardware/step/front.step`, `docs/05_layout_notes.md`, `DECISIONS.md` D-147…D-152, `docs/11_risks.md` (P-R1, P-R10), `hardware/layout/v5/` |
| Compared against | attempt-4 board, commit `03d5e7f` |
| Scratch (scripts, renders, reports) | `out/review_pcb/a5/` |
| Coordinates below | KiCad board coordinates in mm (main board: enclosure X = x − 36.7, Y = 121.7 − y) |

## 1. Summary

The three blocking findings of attempt 4 are fixed, and I verified each on the delivered file rather than from the notes.

- **B1:** all ten copper zones are now stored filled. DRC gives the same clean result with and without `--refill-zones`, and a plain Gerber export is byte-identical to a `--check-zones` export apart from header comments.
- **M1:** `VOL_R` no longer passes the input tip pad. No foreign net lies within 3 mm of `IN_TIP`, `IN_A` or `IN_HIZ` copper on F.Cu.
- **M2:** nine bypass capacitors were moved to their pins. The remaining outliers are four pins between 5 and 9 mm, each documented with a reason and a bench check.

The change set is small and local: 9 footprints moved, 17 of 261 nets touched, no panel part moved, the USB pair is untouched, and rules, net classes and the schematic are unchanged. I found no regression and no new blocking or major defect. What remains are documented bench risks of a script-routed board; the user still has to look at it in KiCad before ordering (section 6).

## 2. What I ran and checked myself

| Check | Result |
|---|---|
| `.venv/bin/python scripts/phase.py check pcb` | 12/12 pass |
| `.venv/bin/python scripts/phase.py check schematic` | 149/149 pass (schematic unchanged) |
| DRC, all severities, **without** `--refill-zones` | 0 errors, 0 unconnected, 0 parity; 39 warnings |
| DRC, all severities, with `--refill-zones` | identical: 0 / 0 / 0; 39 warnings |
| Warnings by class | 27 silk-edge, 6 silk-over-copper, 5 via-dangling, 1 track-dangling. Two more than attempt 4: the J301 silkscreen outline over the two pads of C206 |
| Stored fills | 10 `filled_polygon` entries; every zone one piece, none flagged for refill. No non-GND via has stored GND copper within 0.35 mm of its centre (attempt 4: 357) |
| Gerber export In1 / In2 / B.Cu, plain vs `--check-zones` | 744 521 / 796 353 / 217 247 bytes in both; 0 differing lines |
| Rules, net classes, exclusions | `.kicad_pro`, `.kicad_dru`, schematic sheets and `scripts/` have no diff against `03d5e7f`; no exclusions |
| kicad-splitplane re-run on a copy, documented settings (`--res 0.3 --gap 0.3 --min-neck 0.4 --edge 1.2`) | exit code 0, 89 seeds, "one connected zone per net, no thin necks"; all eight outlines vertex-identical to the delivered ones; matches `hardware/splitplane_report.md`. Settings unchanged since attempt 2 |
| Board file untouched by the review | SHA-256 of `.kicad_pcb`, `.kicad_pro`, `.kicad_dru` identical before and after |

## 3. Resolution of the attempt-4 findings

| ID | Finding | Status | Evidence (measured on the delivered board) |
|---|---|---|---|
| B1 | Zone fills stale / missing in the saved file | ✅ fixed | See section 2. `v5/finalize5.sh` now refuses a board that is not clean without refill (D-147) |
| M1 | `VOL_R` 0.18 mm from the J101 tip pad | ✅ fixed | Neighbours within 3 mm on F.Cu are now only the node's own parts: `IN_TIP` → GND 0.33, `IN_A` 0.85; `IN_HIZ` → `BUF_OUT` guard 0.15, clamp supply pads `−10V` 0.15 / `+10V` 0.66, `GAIN_C` 1.1, `GAIN_INV` 1.5, `PAD_OUT` 2.2, `BASS` 2.3. On B.Cu: `IN_SN` 1.73 mm from the tip pad (jack switch line, DC). `VOL_R` now runs round the left of the pad at x 52.85, about 3.9 mm from it (D-148) |
| M2 | Missing local decoupling | ✅ fixed, with documented exceptions | U302 pins 8 / 4: 22.9 / 18.8 → **1.7 / 4.4 mm**. U301 pin 4: 13.5 → **1.8**. U605 pins 45 / 50: 10.4 / 9.8 → **1.1 / 1.8** (1 µF C642). U705 pin 6: 11.6 → **5.2**, with C710 now beside L701 pin 1. U501 pins 8 / 4: 100 nF at **0.6 / 2.7**. Unchanged: U201 pin 4 8.6, U706 pins 1 / 5 7.3 / 8.8. No schematic change (D-149, D-150) |
| N1 | `F_GAIN_W` beside LED lines | open, documented | Geometry unchanged (`LED5_K` 0.15 mm at 86.1 / 136.8, `LED4_K` 0.19 mm at 81.5 / 130.9). Not re-routed on the last attempt (D-152); in `05` §15 with a bench test |
| N2 | Mix wipers beside LED anode lines | open, documented | Unchanged (`MIX_WR` / `LED4_A` 7.6 mm at 91.7 / 132.0). D-152 |
| N3 | Boost loop not tight | partly improved | Input capacitor now 3.6 mm from the inductor pad; `BOOST_SW` unchanged (16.8 mm) |
| N4 | Long / unbalanced analog routes | open, documented | `ADC_1P` / `ADC_1M`, `ADC_2`, `BUF_OUT`, `VOL_L` unchanged; `VOL_R` is now 156.4 mm / 6 vias. D-152 |
| N5 | In2 copper in the middle bridge | ✅ fixed | A rule area on In2.Cu (y 117.9–123.9, no zone fill) removes it. In the gap strip only In1.Cu ground remains, x 103.6–106.9 at the middle bridge (D-151) |
| N6 | SMD parts beside through-hole joints | handed over | List in `05` §16a (29 parts at the limit used there) |
| N7 | Documentation errors | ✅ fixed | `05` now says: fills stored and how that is enforced; decoupling table §9a for every IC; ground web 3.4 mm; no In2 copper in the bridges; `VOL_R` history. Spot-checked numbers are correct: 5078 segments (F 2403 / B 2675), 666 vias (214 ground), parts per side 163 / 248 main and 14 / 62 front, 39 warnings by class, capacitor distances |
| N8 | Known weaknesses | unchanged, documented | |
| N9 | Tools | unchanged | `v3/rr.py` gained two opt-in switches for attempt 5 (keep-out round the Hi-Z node, no tails); recorded in D-148 / D-149 and the layout README |

## 4. Regression check against attempt 4

- **Footprints moved (9):** C206, C307, C308, C309, C310, C517, C518, C642, C710. Nothing else, and no panel part.
- **Nets with changed copper (17 of 261):** `+10V`, `+10V_F`, `+3V3`, `+5V_F`, `−10V` (one more via), `−10V_F`, `HPA_OL`, `HP_EN`, `M_N1`, `M_T3`, `M_VREF`, `F_VOL_R`, `+5V_SW`, `+1V1` (22.0 → 29.7 mm, 1 → 2 vias), `SWDIO`, `GND` (208 → 214 vias), `VOL_R`. For the eight signal nets other than `VOL_R`, `+1V1` and `SWDIO` length and via count are unchanged (stub clean-up only).
- **USB pair:** `USB_DP`, `USB_DM`, `MCU_DP`, `MCU_DM` have identical copper to attempt 4.
- **Zones:** `+10V`, `−10V`, `+10V_F`, `−10V_F`, `+5V_F` outlines changed slightly (one new `−10V` seed, moved front-board vias); `+5V`, `+3V3`, `+3V3A` identical. One new In2.Cu rule area.
- **Board outline and silkscreen texts:** identical.
- **Mechanics:** all 20 entries of `panel_positions.json` still match position and rotation of their footprints; the only change in the file is C206 added to the panel-face list, which matches the board. STEP files were regenerated after the board was saved; solid counts and bounding boxes are as in attempt 4.
- **C206 on the panel face:** it sits at (87.36, 141.82), which the DRC flags as J301 silkscreen over its pads. I checked the connector's 3D model: the housing's rear wall is at y 143.23, so the capacitor is about 0.96 mm clear of the body and 0.3 mm beside the tail of pin 24. No collision; the silkscreen outline is simply drawn wider than the housing.
- **Coupling scan** (analog nets within 0.6 mm of digital, switching or LED nets on the same layer): same list as attempt 4, nothing new.

## 5. Requirement table

| Req | Verdict | Evidence |
|---|---|---|
| 21 Noise / separation / grounding | ✅ with documented bench risks | Hi-Z node clear of foreign nets within 3 mm and guarded on `BUF_OUT`; input 80 mm from the boost converter; one solid ground plane; chassis bond only at R701 / R702 / C701; U401 pad on `VHP_N`; bypass capacitors at the pins except four documented pins. Open bench risks: N1, N2, N3, N4, P-R10 |
| 22 High-retention input jack | ✅ | J101 Neutrik NMJ6HCD2, unchanged |
| 23 Robust jacks | ✅ | Through-hole jacks, threaded bushings at the rear, four unplated mounting holes |
| 24 One inner layer = uninterrupted GND plane | ✅ | In1.Cu: one GND zone, stored fill 11 592 mm², one piece, no tracks, no other nets, antipads only |
| 25 Split power plane by kicad-splitplane, clean, filled | ✅ | Eight zones on In2.Cu, tool exit code 0 reproduced, zones stored filled, each one piece, no tracks on the layer |
| 26 Parts assembled by JLCPCB | ✅ (layout view) | Unchanged; stock is for the jlcpcb phase |
| 27 Top side if possible / justify Standard PCBA | ✅ | 163 / 248 on the main board, 14 / 62 on the front board; justification D-082 / D-122 accepted as in attempt 4 |
| 28 JLCPCB 4-layer rules, standard stackup, 90 Ω USB | ✅ | JLC04161H-7628; minimum track and clearance 0.15 mm; one via type 0.6 / 0.3 mm (666, all tented); USB pair 0.25 / 0.15 mm, 40.3 mm coupled, over unbroken ground, unchanged |
| Deliverable 5: 4 layers, DRC clean | ✅ | Clean as saved |
| Version marking on silkscreen | ✅ | Unchanged: both sections carry name, "prototype v1" and the date |

## 6. Findings

### Blocking

None.

### Non-blocking

**N1 (minor, bench risk, carried over).** `F_GAIN_W` (gain-stage inverting node, front board F.Cu) at 0.15–0.30 mm from `LED5_K`, `LED4_K`, `LED3_A`, `LED4_A`, `M_T3` for a few millimetres around (75–86, 129–137). My estimate is a pulse of a few mV at the gain-stage output when the amber or red LED switches, masked by the signal that causes it. Fix if the front board is ever re-routed by hand: flank `F_GAIN_W` with `F_BASS` and `F_GAIN_B` over its whole length.

**N2 (minor, bench risk, carried over).** `MIX_WR` / `MIX_B` beside `LED2_A` … `LED5_A` at (91–102, 124–135). Nothing audible expected.

**N3 (minor, carried over).** `BOOST_SW` 16.8 mm of copper with the tap to C718; output loop about 5 × 8 mm.

**N4 (minor, carried over).** `VOL_R` 156.4 mm / 6 vias round the board edge; `ADC_1P` 13.7 mm against `ADC_1M` 47.1 mm; `ADC_2` 66.6 mm; `BUF_OUT` 96.5 mm. All low-impedance driven except the ADC inputs behind their 1 kΩ protection.

**N10 (minor, new).** Four supply pins keep a bypass distance above 5 mm (U706 pins 1 / 5, U201 pin 4, U705 pin 6), and RP2040 pin 50 has no 100 nF of its own. Reasons are in D-150 and risk P-R10; none is a functional defect by my assessment. Fix by hand in KiCad: C722 / C720 to U706.

**N11 (note, new).** C206 is 0.3 mm beside the pin-24 tail of J301. Fine for assembly, awkward for rework.

**N12 (note).** The five plane-only `+10V` vias and the open end of the `BUF_OUT` guard trace remain as warnings, both deliberate.

## 7. What the user must inspect in KiCad before ordering

1. Open the board and look at In1.Cu and In2.Cu as stored (do not refill first): one ground plane with antipads at every via, eight supply areas. Compare with `hardware/splitplane_preview.png`.
2. Highlight `VOL_R` and follow it from J302 pin 11 round J101 to C507; a shorter hand route is worth the time.
3. Front board, x 75–90 / y 128–141: `F_GAIN_W` against the `LED*` nets (N1); x 90–105 / y 124–135: the mix wipers (N2).
4. U706 at (139.7, 54.7): input capacitors C722 / C720 (N10). U605 pins 45 / 50 at (128.0 / 126.0, 70.7): C642 on the bottom.
5. Boost converter, x 132–142 / y 66–80: `BOOST_SW`, C710, C714 / C715.
6. `ADC_1P` against `ADC_1M`, and `ADC_2`, from the protection block to U603.
7. J301 with C206 at (87.4, 141.8) on the panel face of the front board.
8. The middle break-off bridge at x 105.2 on In1.Cu.
9. The remaining list in `docs/05_layout_notes.md` §16 (analog nets one by one, `D_PWR` / `D_MON`, `I2S_LRCK`).

After any edit: split, fill, save, then `hardware/layout/v5/finalize5.sh`.

## 8. Hand-over

**JLCPCB phase**
- Export Gerbers with `--check-zones` and look at the In1 / In2 files before zipping (about 745 kB / 796 kB; an In2 file of about 27 kB means no plane copper).
- Standard PCBA, both sides. State the hand soldering of the 16 through-hole parts beside bottom-side SMD parts (list in `05` §16a) in the order notes and the cost estimate.
- Two designs in one outline joined by mouse-bite bridges: check JLCPCB's current rule and fee and state it (risk P-R6). The front section has no fiducials of its own.
- Whether edge rails are needed for assembly.
- Confirm from the datasheets that C262726 is a bottom-contact connector and that cable C42434354 is type B.
- Check that "·" in the silkscreen text plots correctly.
- C517 / C518 are now on the bottom of the main board and C206 on the panel face of the front board: the position file must come from the delivered board.

**Enclosure phase**
- Use `hardware/step/main.step` and `front.step` with the transforms in `panel_positions.json`; they are consistent with the board.
- Tallest point of the main board is the XLR at Z ≈ 36.6 mm: the lid may be at most about 3.4 mm thick there. Front board upper edge at Z 36.1.
- The FFC leaves J301 downwards and passes through the 1.0 mm gap under the front board's lower edge, 25 mm wide at X 51.5–76.5: keep the gap free and check the bend at the connector.
- Panel-face parts of the front board besides pots, toggles and LEDs: J301, R224 (above D208) and now C206 (0.8 mm high, beside J301).
- Dual-gang pot body height and toggle seating (risk P-R2).

**Docs phase**
- Assembly guide: cut the three bridges with side cutters and file the edges; only the middle one carries copper (ground, one layer). FFC orientation and fold.
- Test plan: playback-to-bass-track crosstalk at +40 dB gain with a passive bass or a 100 kΩ source; meter-toggle clicks at maximum gain (N1); 1.2 MHz ripple on `+5V_SW`, the raw rails and ±10 V (N3, N10); RP2040 core rail; rail voltages at U101 and J302.

**Orchestrator**
- `hardware/~bass-interface.kicad_pro.lck` appeared in the working tree during this review and was gone again at the end; make sure no lock file is committed.

## 9. Verdict

No blocker and no major finding. B1, M1, M2 and N5 are fixed and verified on the delivered file; the rest is documented and non-blocking.

VERDICT: PASS
