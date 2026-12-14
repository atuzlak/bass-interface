# bass-(inter)face · prototype v1 — Risks and things to verify before ordering

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | 11 – Risks (SPEC deliverable 11) |
| Status | restarted in the architecture phase on 2026-11-20 for the cost-first revision; every later phase appended to it; **consolidated by the docs phase on 2026-11-23** (this head section: must-check list, status of every earlier risk, docs-phase risks, inconsistencies found, next-revision list). The risk list of the premium design is in `git show premium-v1:docs/11_risks.md` |

> **Nothing of this design has been built or tested on hardware.** ERC, DRC, the ngspice decks, the firmware's host tests, the fit check and the documents are all the evidence there is. Every electrical, mechanical and firmware figure is a design value until `docs/10_test_plan.md` has been run on the first unit.

## OPEN – must be fixed before ordering

*None.* Every phase passed its gate and its review. Item 1 of the next list is a **gate**, not an open defect: if the measured box is in band D, the board must be revised (Route A) before any PCB is ordered.

## Must check before ordering (in this order)

| # | Check | How / where | If it fails |
|---:|---|---|---|
| 1 | **Box gate R = W, before any PCB order.** Order the five JLCMC boxes (`K102-10655-H7-L100`) first; measure the ledge width W (both sides, front end of the lower shell), the slot width S and the rest of `enclosure/order/box.md` §4. Worst-case reach **R = W** (enclosure review n3; `box.md` §4.1 still writes R = W − g, which is 0.1 mm optimistic). **R ≤ 2.40 mm: GO with a 2.5 mm board strip; 2.40 … 2.80 mm: GO with a 2.9 mm strip; > 2.80 mm: NO-GO** | `docs/09_assembly_guide.md` §1.2–1.3 | Band D: **Route A** — move J101 / J401 0.8–1.0 mm inwards by a manual board edit (the layout scripts no longer reproduce the board, C-118), DRC, re-release `jlcpcb/`, re-check the panels. Probability: roughly one in three or more (drawing nominal 2.75 mm, 0.05 mm from band D) |
| 2 | **JLCPCB placement preview of the 35 rule-set placements**: pin-1 for U101, U301, U201, U605, U601, U602; three leads on three pads for Q401–Q404, Q501–Q504, Q703, Q802–Q805, U702, U703, D201, D402, D404, D502, D504–D508, D601–D604; tab on the wide pad for U705 | `jlcpcb/order_settings.md` §8; "Confirm Parts Placement" is in the order | correct the rotation in the preview or in the confirmation reply; note it (J1) |
| 3 | **Stock on the order day.** Update the parts database and run `jlcpcb/src/stock_check.py`; LCSC cart for `loose_parts.csv`. Thin: **NJM4556AD** (172 in JLCPCB's library, LCSC's own stock unknown), **NMJ6HCD2** (405), J902 C2684726 (262 for 6). **Both Alps pots are discontinued** and the **Mix pot RK09L1220A1B has no centre detent**: order them now and consider two spares of each | `jlcpcb/order_settings.md` §1, §9 | plan B of §9 (NJM4556AD from a franchised distributor, + CHF 2.84 per unit); a later build needs a pot redesign (10 kΩ duals) |
| 4 | **Quote against estimate**: bare board (USD 15 estimated), Extended count (10 or 11), parts page (76 lines, U705 reads 78L05G-AB3-R), J701 shell legs (SMT or hand-soldering fee), shipping and the carrier's clearance fee; RS and JLCMC carts | `docs/cost_summary.md` §2, §4 | if the sum heads past CHF 80 per unit: LCSC knobs (− 3.0), fewer spares |
| 5 | **One look at the board in KiCad's GUI** (it was laid out by scripts and never opened by a person, L5), and the recommended hand fix: **move C641 next to RP2040 pin 45 (VREG_VOUT) and C643 next to pin 23** (routed distances 11.4 and 22.3 mm today, `reviews/pcb.md` A2-1); optional: N1, A2-3, A2-4. **Hand fix DONE in phase `pcb_fix` (2026-11-24):** C641 centre 6.53 → 2.31 mm from pin 45 (1.96 mm routed, no via), C643 centre 6.80 → 2.41 mm from pin 23 (2.61 mm routed, no via), own GND via at each; SWCLK, GPIN0, one XTAL_O via, TP706 and the +3V3 via of C636 moved to make room; split plane re-run (clean), gate DRC 0 / 0 / 0, `jlcpcb/` regenerated (only the two CPL rows changed). N1, A2-3, A2-4 left (analog section / split-plane necks), C642 at pin 50 unchanged: `hardware/pcb_fix_report.md`. **Still open: the one look in KiCad's GUI** (also edited by script) | `reviews/pcb.md` §8 item 7; `hardware/pcb_fix_report.md` | after any board edit: DRC, regenerate `jlcpcb/` (`jlcpcb/src/README.md`) |
| 6 | **1:1 print with the real parts**: DIN-327 flange against the board edge (lower flange edge at or above the board's top face) and its holes; PJ-611C handedness and axis height; NMJ6HCD2; pot terminal 1 = counter-clockwise end; J901 / J902 row order and mating; slide-switch lever position and direction | `reviews/pcb.md` §8 items 2–5, `docs/05_layout_notes.md` §10, `docs/09_assembly_guide.md` §2.2 | footprint or panel correction before ordering |
| 7 | **JLCPCB impedance calculator**: 0.25 mm / 0.15 mm differential pair on F.Cu over In1.Cu, stack-up JLC04161H-7628: 90 Ω ± 10 % | jlcpcb.com impedance calculator in a browser (AP6) | adjust width / gap in the board (USB full speed is tolerant, but SPEC 28 asks for 90 Ω) |
| 8 | **Lead-free HASL or ENIG** for the 0.4 mm QFN-56 (RP2040): HASL is JLCPCB's allowed Economic combination and the cost-first choice; ENIG costs about + CHF 3.4 per unit (unit then about CHF 65.9) | `jlcpcb/order_settings.md` §10, `docs/cost_summary.md` §4 | if JLCPCB's review asks for ENIG, accept it |
| 9 | **LCSC "combine with JLCPCB order"** offered at checkout for the JLCPCB order just placed (same account, same currency) | `jlcpcb/order_settings.md` §7 | ask LCSC support before paying; a second parcel costs about CHF 25–30 more for the lot (J8) |
| 10 | **Replace the USB test VID:PID 1209:0001 / 0002 before any unit leaves the bench** (not needed to order, but plan it: pid.codes allocation or a USB-IF vendor ID) | `docs/12_compliance.md` §2.5, §9 | units stay on the bench |

Also before ordering (lower stakes): read the polyfuse data sheet on JLCPCB's part page once (J9); `jlcpcb/order_settings.md` §0 / §11 still list the JLCMC box order last — follow item 1 instead (enclosure review n4); obtain flat washers 9.2–9.5 × 13–16 × ≤ 1 mm for the pot nuts (N9, not in the cost estimate).

**Round 1 (2026-11-26, DECISIONS.md C-R01): main PCB only, no panels, no box.** Must-checks 2–9 apply (must-check 5's hand fix is done, the GUI look is still open); must-check 1 (box gate) does not, but it must be done before the remaining boards or the panels are ordered. Without the front panel PCB the pad, the headphone gain LOW, the six LEDs and test plan §1.3, §6 and §8 cannot be tested as built; the workaround is hand wiring on J901 (`orders/round1/README.md`). New handling risk R1-1: a bridge between J901 pin 7 (GND) and pin 8 (`+5V_L`) while hand-wiring shorts the LED supply — wire unpowered, check with the ohmmeter before power-up.

## Status of every risk recorded by earlier phases (docs phase, 2026-11-23)

"Open" = still true and handled by the named action; "closed" = answered or removed; "accepted" = a consequence that stays; "test" = only the first unit can answer it (`docs/10_test_plan.md` section).

| ID | Status | Note |
|---|---|---|
| E1 | superseded by N1 | the drawing was found; the measurement (must-check 1) is still open |
| E2 | open | JLCMC shipping read in the cart (must-check 4) |
| E3 | closed | C-051, C-053; S2 / S3 remain |
| E4 | open, accepted | J902 now through-hole (C-E14); 14 joints at 1.27 mm on the outside face |
| E5, E7 | accepted | |
| E6 | open | only if the box is rejected |
| P1 | superseded by S1 | |
| P2 | test | §5.2 N3 (FW1) |
| P3, P4, P9, P10, P11, P12, P13 | closed by simulation | measured anyway: §3.1, §5.3, A6, §2.3, A4 |
| P5 | closed by design | test FW7 |
| P6 | superseded by J7 | |
| P7 | test | §5.2 N6 |
| P8 | open | must-check 3 (NJM4556AD) |
| P14 | accepted | line output 680 Ω per leg; A19 |
| P15, P16 | open, in the manual | HIGH / LOW guidance and 0–40 °C in `docs/13_user_manual.md` |
| K1, K3 | superseded by K4 | |
| K2 | open | exchange rate (± 5 % = ± CHF 2 per unit) |
| T1 | **closed** | pcb2blender 2.17.5 works with KiCad 10.0.8 / Blender 5.3.0 through a documented headless wrapper (C-D02) |
| T2, T5, T6 | closed / accepted | |
| T3 | accepted | |
| T4 | open | user checks LCSC and JLCMC in a browser (must-check 3, 4) |
| S1 | test | §5.4: HIGH / 150 Ω hard clipping 536 mA worst case |
| S2 | closed | jlcpcb phase read all prices; J3 remains |
| S3 | open | must-check 6 |
| S4, S5, S6, S12, S13 | test | A4, §2.4, A10, A21, §5.4 |
| S7, S8, S9, S10 | accepted | |
| S11 | closed as documentation | `docs/12_compliance.md` §2.5 |
| N-4, N-7, N-8, N-14, N-19, N-21 | test | §2.3, A23, §3.4, §2.4, A15 / A16, A11 |
| N-6 | next revision (option) | |
| N-10, N-11, N-13, N-18, N-22 | closed | J9, J2, `check_panels.py`, jlcpcb phase, enclosure phase |
| N-12 | open | must-check 6 |
| N-15 | accepted | |
| N-16 | closed | input impedance 2.3 MΩ ∥ 110 pF stated in `README.md` and test A1 |
| N-17 | superseded | `docs/cost_summary.md` |
| FW1–FW8, FW10, FW11, FW13–FW16 | test | `docs/10_test_plan.md` §7 |
| FW9 | open | must-check 10, `docs/12_compliance.md` §9 item 3 |
| FW12 | accepted | |
| FO-1 | closed | R633 link (C-111), not fitted |
| FO-2, FO-3, FO-4, FO-8 | closed | jlcpcb phase; assembly guide §2.1; compliance §2.5; manual |
| FO-5, FO-6, FO-7 | test | §5.3, N4, §4 |
| L1 | open | must-check 1; **text corrected**: a different box means **manual re-layout**, not a script run (C-118, `reviews/pcb.md` A2-2) |
| L2 | open | **text corrected**: going back to `JACK_IN_X` / `JACK_HP_X` by re-running the scripts no longer works (C-118); Route A is a manual edit |
| L3 | open | must-check 6 |
| L4 | partly closed | J902 checked against the files (`panel_check.txt`); mating on real parts: N14 |
| L5 | open | must-check 5 |
| L6 | test | §5.2 N2 |
| L7, J11 | closed | order remarks |
| L8 | closed | assembly drawings `docs/assembly/` (F.Fab, all designators; interactive BOM) |
| J1 | open | must-check 2 |
| J2 | open | must-check 3; redesign in the next-revision list |
| J3, J10 | open | must-check 3, 4 |
| J4 | open, priced | 11 Extended types is the more probable case: + CHF 0.57 per unit (`docs/cost_summary.md` §4) |
| J5 | open | must-check 4 |
| J6 | open | next-revision list (U705 field) |
| J7 | open | must-check 8; test §4 (USB enumeration) |
| J8 | open | must-check 9 |
| J9 | open | read the data sheet once |
| N1, N2 | open | must-check 1 |
| N3 | open | assembly step 4.3 |
| N4 | **closed** | C-J14: `jlcpcb/loose_parts.csv` orders C2684726 |
| N5 | open | superseded by K4 (figures of this summary) |
| N6, N11 | accepted | |
| N7, N8 | test | §6.2, assembly §7.3 |
| N9 | open | flat washers required (assembly §0, §7.2) |
| N10 | open | must-check 6 and assembly §2.2 |
| N12 | open | `docs/12_compliance.md` §9 item 7 |
| N13 | open | `enclosure/out/` and `renders/` inputs are git-ignored build products (D6) |
| N14 | open | assembly §2.2 |
| N15 | open | procedure in `docs/08_enclosure_notes.md` |

## Risks recorded by the docs phase (2026-11-23)

| ID | Risk | Effect | What to do |
|---|---|---|---|
| K4 | **Finished unit CHF 62.50 in the base case: the CHF 60 target is missed by 2.50; the CHF 80 hard limit is kept.** 11 Extended types (more probable): 63.07; ENIG: 65.87; **all estimates at the top of their ranges at once: about CHF 82, over the hard limit** (`docs/cost_summary.md`) | Cost requirement met only at the limit, not at the target | LCSC knobs (− 3.0, would reach 59.5); compare the quote and carts before paying (must-check 4) |
| D1 | Nothing tested on hardware (see the box at the top) | Any figure may be wrong | `docs/10_test_plan.md` on unit 1 before units 2–5 are finished |
| D2 | The input rating `5 V ⎓ 0.5 A` is exceeded in one documented worst case inside normal use (HIGH, 150 Ω, hard clipping: 536 mA) and in fault cases (721 mA) | Rating may need changing before hand-over | Measure (test §5.4); 150 Ω supply resistors (S1) or a new rating (`docs/12_compliance.md` §6) |
| D3 | The panel shows only `HIGH` / `LOW`; the impedance ranges that open item O15 wanted on the panel ("LOW ≤ 80 Ω / HIGH ≥ 150 Ω") are only in the manual | A user may run low-impedance headphones on HIGH (clipping at full volume, more current) | Manual states it; next panel revision adds the ranges |
| D4 | Steel screws PM3X8, PM3X10 and the M3 nuts are listed "not RoHS" in the LCSC library | RoHS evidence incomplete for a hand-over | Replace with stainless A2 or obtain a declaration before hand-over (`docs/12_compliance.md` §3.2) |
| D5 | Regulatory references in `docs/12_compliance.md` were written from knowledge of the texts; no legal text was fetched in this run | An article or a scope detail may have changed | Check on EUR-Lex / fedlex before a hand-over; not needed for own use |
| D6 | Renders and their inputs: `renders/src/` scripts are in git, but their inputs (`out/pcb2blender/`: downloaded wheels, the importer's pinned submodules, the `.pcb3d`) and the enclosure meshes (`enclosure/out/stl/`) are git-ignored build products. The product renders use the fit-check meshes (STEP-derived board, simplified XLR insert added in Blender); U401 is drawn with its footprint's DIP-8 **socket** model although it is soldered directly | Renders need a rebuild after a clean checkout; small differences to the real product | `renders/README.md` gives the commands; the renders are illustrations, the KiCad and STEP files are the reference |
| D7 | Polyimide tape at CHF 3 "from a DIY store" is optimistic (enclosure review n11) | + a few francs | add a roll to the LCSC cart or buy at an electronics shop |
| D8 | The flat washers for the pot nuts (N9) are not in `hardware_parts.csv` nor in the cost | a few francs; a serrated washer would cut tracks | assembly guide §0 |

## Inconsistencies found in earlier outputs (not changed by the docs phase; the docs phase may not edit them)

| # | Where | What | Follow |
|---:|---|---|---|
| I1 | `jlcpcb/cost_estimate.md` §1 | Last line "Finished unit: CHF 57.3" uses the architecture's enclosure planning value (9.29) | `docs/cost_summary.md`: CHF 62.50 |
| I2 | `jlcpcb/cost_estimate.md` §6 / `enclosure/order/cost_estimate.md` item 6 | The "whole parcel" (USD 262.91) still contains the planning knobs and feet; the enclosure remainder was computed against it and against the pre-C-J14 jlcpcb shares; VAT on the clearance fee is missing | recomputed in `docs/cost_summary.md` §2.2 (− 0.02 and + 1.82 for the lot) |
| I3 | `enclosure/order/box.md` §4.1 | Gate formula R = W − g is 0.1 mm optimistic | use **R = W** (must-check 1, assembly guide §1.3) |
| I4 | `jlcpcb/order_settings.md` §0, §1 step 1, §11 step 13 | Box order listed last; §1 points to E1 instead of the go / no-go | follow assembly guide §1 |
| I5 | `hardware/bom_schematic.csv`, schematic / board fields | J902 = C3975133 (SMD) instead of C2684726; U705 = C2079 (CJ78L05) instead of C71136 (UTC) | the order files are right (`jlcpcb/loose_parts.csv`, `bom.csv`); fix the fields at the next schematic touch |
| I6 | `docs/05_layout_notes.md` §3.2 / §3.4, §8; risks L1 / L2 | "re-run `run.sh`" after a box change (no longer reproducible, C-118); `VRAW_P` 0.4 mm (is 0.5 mm); "150 designators" (142) | corrected in the status table above (L1, L2) |
| I7 | `docs/08_enclosure_notes.md` §1 item 2, §11; C-E05; `enclosure/order/order_settings.md` §5 | sentences written before C-J14 ("must get", "still lists the SMD socket") | N4 closed above |
| I8 | Main board silkscreen | date 2026-11-21 for a board of 2026-11-22 | none needed |
| I9 | Front panel legend | O15 impedance ranges missing (D3) | next revision |
| I10 | `enclosure/out/`, `out/` | git-ignored, so mock-ups and STEP files are not in the commits (N13) | regenerate with `docs/08_enclosure_notes.md` §12 and `renders/README.md` |

## Next revision (prototype v2) — collected

| Item | From |
|---|---|
| **Route A**: J101 / J401 0.8–1.0 mm inwards, so no jack joint lies over the slot ledge (removes the tape) | N2, C-E12 |
| **Relief at the outer jack pins**: keep copper and pins ≥ 3 mm from the side edges, or a notch / pin length that clears the rib | N2, N3 |
| J902 hole 0.75 mm with a 1.05 mm pad | enclosure review n8 |
| A notch in the board under J902 so an SMD socket can be used (no solder on the front) | N11 |
| U705 schematic and board field → C71136 (UTC 78L05G-AB3-R); delete the line from `jlcpcb/src/bom_substitutions.csv` | J6, jlcpcb review m4 |
| `hardware/bom_schematic.csv` J902 → C2684726 (and the schematic footprint to the through-hole socket) | enclosure review n1 |
| **Pot redesign**: both Alps types are discontinued; current RK09L duals are 10 kΩ (RK09L12B0A4S log, RK09L122002H linear **with centre detent** for Mix): schematic revision of the gain law and the drive of the pots | J2 |
| `hardware/panel_positions.json`: `panel_z` values built on 9.0 mm; the box puts the board top at 7.8 mm (offset 1.2 mm) | C-E02, enclosure review |
| **Layout reproducibility**: the layout scripts no longer reproduce the board (C-118); either make them converge again or treat the KiCad file as the master and retire the scripts | C-118, A2-2 |
| RP2040 decoupling: ~~C641 at pin 45, C643 at pin 23~~ (done in phase `pcb_fix`, 2026-11-24, `hardware/pcb_fix_report.md`); still open: C642 at pin 50 (6.4 mm, 11.4 mm routed), +1V1 link under the package 0.2 mm; 0.5 mm spacing or a ground track between `I2S_BCK` and `ADC1_VREF` / `ADC2_R`; ground vias beside the six LRCK layer changes | A2-1, A2-3, A2-4 |
| Bypass capacitors at U101 pin 4, U601 pins 3 / 4, PCM5102A pin 8, flash pin 8; input capacitors at U702 / U703 | N1 |
| Panel legend: impedance ranges at HIGH / LOW; official bin artwork; real manufacturer line; CE mark when earned | D3, N12, `docs/12_compliance.md` |
| Panel files: write the project rules before filling so saved fill and zip copper are identical | enclosure review n2 |
| 150 Ω headphone supply resistors or a TL062-class meter op-amp if the measured current at the envelope edge is above 500 mA | S1, N-6, D2 |
| `OSC_OUT` to GPIO20 is prepared (R633); a firmware that clocks from X601 would need it | FO-1, FW10 |
| **Firmware R2-1 … R2-3** (firmware review attempt 2, minor notes): carry them into the next firmware release together with the field results of FW3 / FW4 / FW16 | `reviews/firmware.md` |
| RoHS-declared screws and nuts | D4 |

## Risks recorded by the architecture phase (2026-11-20, revision 3 after review attempts 1 and 2)

Open items O1–O17 named below are listed with their owners in `docs/02_architecture.md` §16.

### Enclosure and mechanics

| ID | Risk | Effect | What to do |
|---|---|---|---|
| E1 | **The inner dimensions of the chosen JLCMC box (106 × 55 × 100 mm, BR9210, part number K102-10655-H7-L100) are not verified**: slot width, slot height, wall thickness, screw-channel positions. The public page gives the outer size, part numbers and prices only. **This run cannot obtain the box's drawing or STEP model** (it may use ordinary public pages only), so **the board outline and both panel PCBs are frozen on assumptions** (A41: slot width 100.0 mm, board top 9.0 mm above the lower panel edge, wall 2.0 mm, screw channels 4 mm from the corners) | Board may not fit the slots; panel screw holes and all vertical hole positions may be wrong; PCBs ordered on wrong assumptions are scrap | **The user must verify the box before ordering any PCB**: download the STEP model from the product page in a browser ("CAD Download" after selecting the part number), or order one sample box (USD 3) and measure it; then correct `enclosure/concept/concept_params.py` and have the panels (and, if the slot is narrower than 100 mm, the board outline) regenerated. `docs/03_enclosure_concept.md` §5 lists the reaction for each outcome (O12) |
| E2 | JLCMC's shipping cost to Switzerland is an estimate (USD 15, A42); the box price (USD 2.9757) was read from the page | ± CHF 2 per unit | Read in the browser before ordering |
| E3 | Shaft height and order codes of the right-angle Alps 9 mm pots, geometry and pin-out of the HOOYA line jacks and XLR socket are taken from the library listing only (A43) | Hole positions, footprints | Schematic phase confirms from datasheets; fallbacks named in `docs/02_architecture.md` §11 |
| E4 | The front panel carries hand-soldered reverse-mount LEDs, wire stubs to two toggles and a 1.27 mm 2 × 7 socket (A07, A08; 2 × 6 until the schematic phase, C-061); the header has about 0.8 mm of clearance to the pot bodies on each side (N-22) | About 25 extra hand-solder joints per unit, 12 of them at 1.27 mm pitch; alignment of the connector with the board | Enclosure phase defines the connector position from the board model; spare position between Volume pot and headphone jack; alternative: have JLCPCB assemble the front panel (+ CHF 2–3 per unit) |
| E6 | The first fallback box (JLCMC BR9204, K106-11050-H7-L100, USD 2.8115) is as unverified inside as the chosen one and probably has a slot wider than 100 mm (board then held by the panels). The only fallback with a public drawing (Bopla Filotec F 1048-100, Swiss distributors, RS 829-5433) costs CHF 31.94 as a set: the unit would cost about CHF 88, over the hard limit. Its groove width (100.5 mm) is read from a catalogue sketch (A47) | If the JLCMC box turns out unusable, the cost limit is broken unless the profile is available without covers for under about CHF 24 | Only relevant if E1 ends badly; then get a quote for order number 97118100 and the product drawing |
| E7 | The box is 8 mm higher than needed (55 instead of 47 mm): the lower profile is sold in 120 mm length only | Product less compact than possible | Accepted; re-check JLCMC's part numbers when ordering |
| E5 | The box weighs about 320 g complete | A pulled cable can slide it | Soft rubber feet; accepted consequence of the cost target |

### Electrical

| ID | Risk | Effect | What to do |
|---|---|---|---|
| P1 | **Superseded by S1 and the statement in `docs/04_schematic_notes.md` §9.5 (schematic phase); the figures in this row are the architecture's.** The 500 mA limit is guaranteed inside the envelope of A12 (idle, music, any sine in LOW into ≥ 32 Ω and HIGH into ≥ 150 Ω: at most 484 mA worst case, line mute included). Outside it (16 Ω, 32–80 Ω on HIGH, shorted output, mono TS plug) the current is bounded by the headphone stage's 100 Ω supply resistors at about **660 mA worst case, 500 mA typical**. The bound and the dissipation figures rest on a simple model and an assumed 2.8 V amplifier dropout | A strict 500 mA port sags and the supervisor mutes at 4.1 V; on a strong source the device keeps running with the amplifier at most at 387 mW (rating 525 mW at 50 °C) and each 1 W supply resistor at most at 0.52 W. The polyfuse does not act in these cases | Schematic phase: O2, including the thermal criterion. Test plan: measure current and case temperature of the amplifier and the supply resistors with both headphone outputs shorted for 10 minutes on a 2 A charger, plus the cases of `docs/02_architecture.md` §8.3 |
| P2 | The audio master clock comes from the RP2040's PLL, not from an oscillator | Jitter-limited noise near high-frequency full-scale tones (calculated: below the ADC noise for bass signals) | Unpopulated footprint for a 12.288 MHz oscillator; measure the ADC noise floor with a 10 kHz tone. *(Correction 2026-11-20, firmware phase: with firmware 2.0.0 the oscillator X601 / R629 cannot be used and must not be fitted, because BCK and LRCK would not be synchronous to it; the footprint is not a remedy for risk P2 on this board, which is settled by measurement. See C-F08, risk FW10, `docs/06_firmware_notes.md` §3.4.)* |
| P3 | Rails from capacitance multipliers are unregulated and slightly asymmetric (+8.2 / −7.8 V) | A few tenths of a dB of headroom tolerance | Simulation of start-up and of the rail voltages at worst-case load in the schematic phase |
| P4 | −37 dB mute depth on the headphone output; back-to-back MOSFET gate drive must float with the source node (O4) | A supply-collapse transient is reduced, not removed; a wrong gate drive distorts negative half-waves | Simulate mute and power-down with ±6 V swing in the schematic phase; measure on the first unit |
| P9 | Headroom is 5.0 dB above ADC full scale with the rails at their low end (+7.9 V), 5.5 dB at nominal rails, set by the OPA1679 input range ((V+) − 2 V); the architecture figure was 5.3 dB | A bass channel driven more than 5 dB past the red LED clips in the analog monitor as well | Simulated at the low end (`gain_stage.cir`, `rails.cir`; `docs/04_schematic_notes.md` §2); the converter always clips first |
| P10 | USB inrush: the boost converter's output and filter capacitors charge from VBUS through inductor and diode at plug-in (O1) | Inrush above the USB limit; a weak port may reset | Schematic phase sums the capacitance and limits it if needed |
| P11 | Input noise estimate (−117 dBu) uses the 1 kHz noise density only; the CMOS op-amp's 1/f noise is not in it (O3) | Real figure a few dB worse at low frequencies | Schematic phase integrates the noise curve; target −115 dBu |
| P12 | XC6206 regulators: 181 mW worst case in a 250 mW package; modest ripple rejection on the DAC's analog supply (O6) | Hot regulator; DAC noise | Schematic phase checks; SOT-89 version or split load if needed |
| P13 | Extended count 11 does not yet include any SMD capacitor or the inductor being Extended (O5) | CHF 0.52 per type per unit; limit is 15 | Large capacitors are through-hole and hand-soldered; schematic phase counts |
| P14 | Line output impedance is 680 Ω per leg (needed for the mute) | 0.57 dB loss into 10 kΩ, more into low-impedance inputs (3.3 dB into 1.5 kΩ) | Stated in the manual; fine for monitor inputs of 10 kΩ and more |
| P5 | Puya P25Q16SH flash instead of the Winbond part the earlier firmware was built for | Boot stage 2 must use the generic read command | Firmware phase |
| P6 | Lead-free HASL under a 0.4 mm pitch QFN-56 (RP2040) (A31) | Solder bridges or opens at assembly | JLCPCB phase checks JLCPCB's current rule; switch to ENIG if required (about CHF 3 per unit, inside the hard limit) |
| P7 | Ground loop hum with TS cables into unbalanced, mains-earthed monitors from an earthed PC; no USB isolation (A28) | Audible hum in that set-up | TRS cables into balanced inputs; measured in the test plan |
| P8 | OPA1679 SOIC-14 stock is 2 518, NMJ6HCD2 561, DPDT toggle 500. **NJM4556AD (DIP-8) stock is thin**: 182 in JLCPCB's library, 0–12 on LCSC's public pages depending on the snapshot; DigiKey lists about 3 400 and marks the part "not recommended for new designs" | Stock can run out before ordering | JLCPCB phase re-checks; alternates: OPA1679IPWR (C2057264, 8 462); NJM4556AD from DigiKey (delivered to Switzerland duty paid) or the SIP-8 version NJM4556AL; an 8-pin socket lets an NE5532P stand in with less output current; Neutrik jack second source in `docs/02_architecture.md` §11 |

### Cost

| ID | Risk | Effect | What to do |
|---|---|---|---|
| K1 | Five lines of the cost estimate are estimates, not quotes: main PCB, panel PCBs, two shipping costs, clearance fee (A44) | CHF 57.6 (after the schematic phase; 56.5 before) becomes **CHF 74.1** (66.6 before; now including doubled prices for the 11 estimated parts) if all come in at the top of their range and four more part types turn out to be Extended; still under CHF 80 | JLCPCB and enclosure phases replace them with figures from the public price pages; the quote page gives the final figure before ordering |
| K2 | Exchange rate 0.84 CHF per USD (A33) | ± 5 % in the rate is ± CHF 2.4 per unit | Recalculate when ordering |
| K3 | Margin to the CHF 60 target is CHF 3.5 | Any added Extended part costs CHF 0.52 per unit | Every phase reports the running estimate in `DECISIONS.md` |

### Tooling

| ID | Risk | Effect | What to do |
|---|---|---|---|
| T1 | pcb2blender's newest release targets KiCad 9.0 / Blender 5.1; installed are KiCad 10.0.8 / Blender 5.3.0 | Importer may fail | Docs phase tests it first; fallback `kicad-cli pcb export glb` + Blender or `kicad-cli pcb render` |
| T2 | In ngspice 45.2 a plain `v(node)` in an AC `.meas` is the real part | Wrong frequency-response limits | Use `vm()` / `vdb()` (`docs/toolchain.md` N1) |
| T3 | ngspice 45.2 is the distribution package; newest upstream release not checked | None expected | – |
| T4 | LCSC's catalogue search and JLCMC's CAD download cannot be used from this machine (public pages only); `support/jlc_parts.py` reads stock and price from JLCPCB's parts-search endpoint, which the public part pages do not show (A48, O11) | Loose-part and box data partly unverified (E1, E3); stock and price not independently confirmed | Browser check by the user before ordering; the JLCPCB quote is binding |
| T5 | build123d 0.12.0 is not the newest (0.13.0 would replace CadQuery's kernel) | None; CadQuery is the tool in use | – |
| T6 | The rear panel must carry a 7 mm bin symbol, a 5 mm CE field and a writable manufacturer line (O9) | Markings too small or no room | Enclosure phase draws the band (65 × 20 mm available) to scale first |
| P15 | Sustained headphone output is limited on purpose to 23–44 mW per ear (16–300 Ω); a sustained full-scale tone at full volume in HIGH into loads below about 250 Ω clips softly (A21, A39) | Less output than the earlier attempts claimed; a user with insensitive 32–80 Ω headphones may find HIGH distorting on held notes at full volume | Stated in the manual with the remedy (Volume down, or LOW); O15 puts the impedance ranges on the panel label |
| P16 | Assumed 50 °C inside the box for the derating of the headphone amplifier | In a hot place (car, direct sun) the margin shrinks: at 70 °C the rating is 385 mW, equal to the absolute bound | Manual: operating temperature up to 40 °C ambient |

## Risks recorded by the schematic phase (2026-11-20)

| ID | Risk | Effect | What to do |
|---|---|---|---|
| S1 | **Worst-case current above 500 mA with hard clipping in HIGH into 150 Ω** (536 mA; 377 mA typical). The architecture's envelope (P1) contained this case with 484 mA. Inside the envelope the worst-case margin is 7–11 mA | A port that limits at 500 mA sags, the supervisor mutes | Statement in `docs/04_schematic_notes.md` §9.5, C-064, C-065. Measure on the first unit. If it matters: 150 Ω supply resistors (three 1206 resistors in series instead of two in each branch) bring it to about 505 mA at the price of 24 mW into 32 Ω; a TL062-class meter op-amp recovers about 20 mA (N-6) |
| S2 | Stock and price of 11 part types were not read (A52), among them both pot types and the line jack | A part may be out of stock or dearer; pots are single-source (Alps) | JLCPCB phase / user before ordering. Substitutes need the same footprint: RK09L12B0A3Z (10 kΩ 3B) does **not** give a usable gain law |
| S3 | Footprints of PJ-611C and DIN-327 are drawn from drawings; orientation (component-side view) and the undimensioned axis height are read, not measured (A53) | Jack does not fit, or the panel holes are off by up to 1 mm | Print the board 1:1 and place a part before ordering; rear-panel holes with 0.6 mm clearance. Fallbacks with library footprints: NMJ6HCD2 (+USD 5.5 per unit), Neutrik NC3MAAH-0 |
| S4 | EIN meets −115 dBu by 0.1 dB with the pessimistic noise model (1.6 dB with the data-sheet curve) | A noisy op-amp lot could measure −114.5 dBu | Still below any pickup's own noise; test plan measures it |
| S5 | Boost converter with a slow feedback network (82 kΩ + 470 nF) and 1 µF soft start is not simulated as a switching circuit (A60) | Start-up overshoot or low-frequency instability | First power-up on a bench supply with current limit; if unstable, omit C (470 nF): the start-up peak then rises to about 0.6 A for 50 ms |
| S6 | The mute pairs add distortion through their nonlinear capacitance on the 680 Ω line outputs: 0.003 % at 1 kHz, 0.016 % at 20 kHz at ±6 V in the model (A58) | Measurable at full level, far below audibility for a bass | Measure THD at the line output; a smaller MOSFET pair would lower it at the price of mute depth |
| S7 | TL072 offset (3 mV typical, 10 mV maximum, two sections) shifts the lowest meter LED between −31 and −44 dBFS | "Signal present" LED early or late | Accepted; the upper four thresholds move by less than 1.2 dB |
| S8 | Silver toggle contacts in dry circuits (R-M10) | Contact resistance of some ohms after years | Tolerated by the circuit (shunt legs ≥ 330 Ω); operate the toggles now and then |
| S9 | Pots are 50 kΩ / 100 kΩ instead of 10 kΩ; Gain uses two log gangs in series | Gain law depends on the 15A taper tolerance (±20 % resistance, taper ±3 dB at mid) | Accepted; maximum gain 38.8–41.2 dB |
| S10 | A phantom-powered XLR pin shorted to ground discharges 54 mJ into three 0603 resistors and 24 mA for milliseconds into the buffer output | Resistor stress in a rare fault | Calculated in `docs/04_schematic_notes.md` §5; use 0805 for R (47 Ω, 300 Ω) if the layout allows |
| S11 | USB 2.0 allows 100 mA before configuration; the device draws 243 mA as soon as it is powered (required for stand-alone use, A12) | Formally not compliant on a host port before enumeration; no practical effect known | Stated in the compliance document (docs phase) |

Changed status of architecture risks: **E3** (pots and jacks to be confirmed) is answered by C-051 and C-053, leaving S2 and S3. **P10** (inrush), **P11** (1/f noise), **P12** (XC6206), **P13** (Extended capacitors), **P4** (mute gate drive) and **P9** (headroom tolerance) are closed by simulation: `docs/04_schematic_notes.md` §13. **P1** is superseded by S1.

## Open items carried forward from the schematic review (attempt 1), by owner

| No. | Owner | Item |
|---|---|---|
| N-4 | docs (test plan) | Converter start during the soft-switch ramp is not simulated: first power-up on a current-limited supply with a scope on the VBUS current |
| N-6 | user / later revision | TL072 costs up to 25 mA worst case at the connector; TL062-class part as an option (one more Extended type) |
| N-7 | docs (test plan) | Mix "computer" end with the DAC without clocks: measure the bass level with and without streaming (10 kΩ defines the node) |
| N-8 | pcb, docs (test plan) | Crystal load capacitance about 14 pF against 20 pF: measure the sample rate |
| N-10 | jlcpcb | Polyfuse: hold current at 50 °C and initial resistance from the data sheet (assumed 0.6 A, 90–290 mΩ; A62) |
| N-11 | jlcpcb (first thing) | **RK09L12B0A31 listed as obsolete by a distributor index**: confirm stock of both pot types before the layout is frozen, or name a second source |
| N-12 | pcb, enclosure | Footprints of PJ-611C and DIN-327, XLR pin numbering, pot pin 1 = counter-clockwise end: verify against parts or a 1:1 print (S3) |
| N-13 | pcb, enclosure | J901 / J902 mirroring: same pin numbers must meet |
| N-14 | pcb, docs (bring-up) | Inductor saturation current (2.4 A) is below the converter's maximum switch limit (3.2 A) |
| N-15 | pcb | 100 µF / 6.3 V X5R capacitors at 5 V have about 30 % of their nominal value |
| N-16 | docs | Input impedance to be stated as 2.3 MΩ ∥ 110 pF |
| N-17 | jlcpcb, docs | 11 part prices are estimates (USD 6.74 per unit): CHF 63.9 per unit if they are twice the estimate; worst case CHF 74.1 |
| N-18 | jlcpcb | Basic status of the passives to be confirmed in the quote |
| N-19 | docs | Per-load headphone table of `docs/04_schematic_notes.md` §6 in manual and test plan |
| N-21 | docs (test plan) | THD at 31 Hz and full level (X5R capacitors in the gain leg and at the ADC pins) |
| N-22 | pcb, enclosure | The panel header is 2 × 7 (about 9.3 mm long) in the 10.95 mm gap between the Mix and Volume pots: 0.8 mm per side instead of the 1.2 mm of the enclosure concept; line jacks are PJ-611C (M11 nose, axis about 6.3 mm above the board, 6.5 mm from the body's side); all three pots have 15 mm shafts and M9 bushings. `docs/03_enclosure_concept.md` §6 and `enclosure/concept/concept_params.py` still carry the architecture values |

Added in attempt 2: **S12** The DI pins' ESD clamp charges a 50 nF reservoir to the phantom voltage; its two 100 nF / 50 V capacitors share 48 V through 10 MΩ each. A leaky capacitor would shift the share: use the same lot for both (assembly does) and measure the mid-point once. **S13** Two polyfuses in parallel share current according to their resistance (90–290 mΩ): in the worst mismatch one carries 76 % (0.55 A of 721 mA), still below its 0.6 A hold current at 50 °C.

## Risks recorded by the firmware phase (2026-11-20)

**Nothing of the firmware has run on hardware.** It compiles, and the hardware-independent logic, the descriptors and the PIO programs pass their tests on the build computer (`docs/06_firmware_notes.md` §10). Every row below is something the first unit has to show; together they are the firmware's list for the test plan. None of them blocks ordering: the analog product works without firmware [6, 7], and the firmware can be changed over USB with the case closed.

| ID | Risk / not verified | Effect if it goes wrong | What to do on the first unit |
|---|---|---|---|
| FW1 | The ADC clock (MCLK 12.288 MHz) comes from the RP2040 PLL and a clock output pin; its jitter is not specified and not measured (details of P2) | Raised noise floor in the recording while loud high-frequency content is present; calculated to stay below the ADC's own noise for bass signals | Record channel 1 with the input shorted, then with a −1 dBFS 10 kHz tone; compare the noise floor between 20 Hz and 5 kHz. Pass: no rise above the 99 dB class of the ADC |
| FW2 | MCLK duty cycle relies on the clock generator's duty-cycle correction for the odd divider (÷ 5); without it the duty cycle would be 40 / 60 %, the PCM1808's limit. Edge quality through 33 Ω to two ADC pins is not simulated | An ADC that does not start or mis-clocks | Scope at U601 pin 6: 12.288 MHz, 45 … 55 %, clean edges; BCK 3.072 MHz and LRCK 48.000 kHz at U603 |
| FW3 | The playback feedback packet format is chosen by guessing the host from its descriptor request order (macOS 3 bytes, others 4 bytes). Heuristic from TinyUSB, never tried by this project on real computers, hubs or virtual machines | Playback clicks or does not start on the mis-guessed system; capture is not affected | `firmware/README.md` §8: check endpoint `0x81` size on each system; 10-minute playback test on macOS. Fallback images `…-fb1014.uf2` / `…-fb1616.uf2` |
| FW4 | Acceptance of the 4-channel capture format and of two capture formats by the Windows and macOS class drivers is not tried | No input device, or a warning sign, on that system | Fallback image `…-2in2out.uf2` (2 channels, own PID); report which system |
| FW5 | PCM1808 start-up with clocks beginning 0.5 s after reset, and the zero padding the alignment check assumes (AF4, AF5) | Silent or misaligned capture channels; the UART log reports re-locks or switches the check off | UART log at power-up, 20 power cycles from a charger and from a computer; record all four channels |
| FW6 | Absence of clicks at stream start / stop, USB suspend and resume, unplug, DFU detach, watchdog reset and supervisor mute during playback is implemented in logic only (`docs/06_firmware_notes.md` §8). The XSMT edge through 1 kΩ / 22 kΩ is slower than a logic edge | Audible click from the DAC path at one of these events (bass monitoring itself is not involved) | Listen and scope `DAC_XSMT` with `DAC_L` for each event; force a reset with TP603 while music plays. Also (review M-1, M-3): a bus reset during playback (re-plug behind a hub, driver reload); the XSMT edge time at U603 pin 17 (the PCM5102A datasheet specifies edges of 20 ns or faster for the soft-mute mode; through R616 1 kΩ it is roughly 0.1 … 0.2 µs, behaviour there is not specified); and the DAC's own analog mute after 1024 zero samples (about 21 ms of digital silence), which acts even with XSMT high |
| FW7 | Boot from the Puya P25Q16SH with the generic `03h` second-stage loader; flash unique-ID command for the USB serial number (closes P5 by design, not by test) | No boot (boot loader drive stays), or all units show the same serial number | First flash; `lsusb -v` serial number on two units |
| FW8 | Feedback loop behaviour, underrun-free playback and the latency figures (about 4 ms in, 6.5 ms out) are design values; TinyUSB's control law is used unchanged and not simulated | Occasional drop-outs on some hosts; latency different from the documentation | 10-minute record / playback test per system with the UART log; loop-back latency measurement |
| FW9 | USB IDs 1209:0001 / 0002 are pid.codes test IDs | Not allowed on a unit that is sold or given away; another test device on the same computer may collide | Request a PID before handing a unit to anyone; change `BF_USB_VID/PID` |
| FW10 | The unpopulated 12.288 MHz oscillator X601 cannot be used with firmware 2.0.0: BCK / LRCK would not be synchronous to it (C-F08) | If fitted: periodic sample slips or mutes on all capture channels; and the oscillator would fight GPIO21 through R623 / R629 | Leave X601 and R629 unfitted. Next board revision: route `OSC_OUT` to GPIO20 or GPIO22 as well |
| FW11 | `i2s.c` (clock output, DMA, supervisor), `main.c` and the TinyUSB callbacks are compiled but executed in no test | A plain bug shows only on the board | UART log and the scope checks of FW2 first; SWD pads TP604 / TP605 allow debugging |
| FW12 | `firmware/build.sh` needs the network on a clean checkout (about 1.4 GB: SDK, TinyUSB, compiler). In this run the dependencies were already present from the earlier run and were verified by commit and checksum, not downloaded again; the pinned tags were confirmed reachable | A later build fails if a download location disappears | Keep `firmware/.deps/` or the release UF2 files; `BF_SYSTEM_TOOLCHAIN=1` uses an installed compiler |
| FW13 | Supply current of the RP2040 at 61.44 MHz with both PLLs running is not measured (budget on +3V3: 38 mA typical, 61 mA worst case, `docs/04_schematic_notes.md` §9) | Idle power slightly different from the stated figure | Measure the +3V3 branch or the total idle current with and without firmware |
| FW14 | DFU detach has not been tried on any system; the WinUSB binding by Microsoft OS 2.0 descriptors on Windows is untested; the TinyUSB patch has to be re-made when TinyUSB is updated | Update needs the BOOT pad (case open) on that system until fixed | `firmware/README.md` §5 on each system |

### Added in firmware attempt 2 (2026-11-20, after the firmware review)

The review's blocking finding B-1 (a blocking UART log line replayed 2 ms of playback audio every 10 s) is fixed in the firmware (C-F10) and covered by `firmware/tests/test_log.c`; what remains of it is the measurement FW15.

| ID | Risk / not verified | Effect if it goes wrong | What to do on the first unit |
|---|---|---|---|
| FW15 | The longest main-loop pass is **estimated** from the code, not measured: about 0.6 ms in normal operation, at most about 1.2 ms with every rare event in one pass, against the 3.0 ms the DAC ring is written ahead (`docs/06_firmware_notes.md` §7.1). The log call's budget of 0.5 ms is an estimate of the formatting time as well | A pass longer than 3 ms replays up to that much audio in the computer playback once (counted as "restart") | The firmware reports its longest pass: a UART line `audio: … loop max=<µs>` appears whenever a pass exceeded 1.5 ms or a counter changed. Pass: no such line during 10 minutes of playback and recording, on each system; note the figure if one appears |
| FW16 | Suspend / resume with open streams: after a resume without SET_INTERFACE the firmware restarts the streams the host had selected (C-F11). Whether the pending endpoint transfers survive a suspend in TinyUSB's RP2040 driver as assumed is not tried | No capture data or silent playback after the computer wakes up, until the application reopens the device | Per system: sleep and wake the computer with a DAW project open and playing; UART shows `usb: suspended` / `usb: resumed` |

### Open items from the firmware review for other phases (must not be lost)

| ID | Owner | Review note | Item |
|---|---|---|---|
| FO-1 | **pcb** (only if routing allows; otherwise next board revision) | M-5 | Optional unpopulated 0603 link from `OSC_OUT` (X601 pin 3) to GPIO20 (RP2040 pin 31, clock input GPIN0, next to GPIO21). Costs no part; would let a later firmware clock everything from the oscillator. If it does not fit, change nothing |
| FO-2 | **jlcpcb** | M-6 | X601 and R629 are do-not-place: check that both are absent from `jlcpcb/bom.csv` and `jlcpcb/cpl.csv` |
| FO-3 | **docs** (assembly guide) | M-6 | "Do not fit X601 / R629" with the reason (FW10) |
| FO-4 | **docs** (`docs/12_compliance.md`, hand-over list) | M-7 | (a) USB IDs 1209:0001 / 0002 are pid.codes test IDs and must be replaced before a unit is sold or given away: a line in the "Before selling or giving away a unit" checklist (FW9). (b) The unit draws about 0.24 A in USB suspend against the 2.5 mA USB 2.0 allows a suspended device (AF3): state it as a known deviation |
| FO-5 | **docs** (test plan) | M-8 | With firmware 2.0.0 the DAC is muted whenever no playback stream is open. Measure the bass level and listen for a click at the monitor output at **stream open and close**, Mix at centre, bass playing (schematic review N-7). If a level step is found, the firmware option to evaluate is "XSMT high whenever the clocks run and the main loop is healthy" |
| FO-6 | **docs** (test plan) | M-9 | DAC-side noise: line output spectrum while playing a −1 dBFS 10 kHz tone and with digital silence; look for a raised noise skirt and for 1 kHz (USB frame) or 48 kHz-related tones (FW1 covers the ADC side only) |
| FO-7 | **docs** (test plan) | M-10 | First-unit cases: behind a high-speed hub (the 588-byte isochronous packet then passes a transaction translator), directly on a USB 3 port, and a bus reset during playback (FW6) |
| FO-8 | **docs** (user manual) | M-11 | The loopback is on capture channels 3 / 4; software that takes the first two channels of a device records "Bass" and "Bass pre-gain", not the monitor mix. Give the channel list and say how to select 3 / 4 |

## Risks recorded by the PCB phase (2026-11-21)

| ID | Risk | Effect | What to do |
|---|---|---|---|
| L1 | Everything mechanical on the board rests on the unverified box (E1, A41, AP1, AP2): board width 100.0 mm, slot strips 2.0 mm, board flush with both profile ends | Board does not slide in, or sits loose | Verify the box first (`03` §5). Narrower slot: reduce the board width, the 2 mm strips are free. Shallower slots: nothing to do |
| L2 | The front jacks stand 1.85 mm further in than in the concept so that nothing is in the slot strips (C-104); the Mix – Volume distance is fixed by the header | Knob gaps 5.1 … 5.2 mm with 11 / 11 / 17 mm knobs, 4.6 … 4.7 mm with 12 / 12 / 18 mm: below the concept's 5.5 mm rule | Enclosure phase chooses the knobs. If the box turns out to have no slot lips, `JACK_IN_X` / `JACK_HP_X` in `hardware/layout/config.py` can go back to 9.5 / 90.5 and the gaps become 5.6 … 6.2 mm (re-run of placement and routing) |
| L3 | Footprints of PJ-611C, DIN-327 (drawn) and the pin-1 sense of the pots were checked against drawings only (S3, N-12) | A jack does not fit, or a control works backwards | Print the board 1:1 and lay the parts on it before ordering; list of what was checked in `docs/05_layout_notes.md` §10 |
| L4 | Header J901: 0.68 mm to each pot body; mating depth and row order of the socket J902 assumed (AP3) | Hard to solder; panel does not plug on | Solder J901 before the two pots. Enclosure phase verifies J902 against `hardware/panel_positions.json` (pin 1 at the right end seen from the front) |
| L5 | Layout by scripts, not looked at in KiCad's GUI by a person; routes found by a grid search are legal but not tidy (about 1000 vias) | A weakness a human reviewer would see is missed | DRC clean with parity; the critical nets are drawn or routed first under explicit rules (`05` §8). Look at the board in KiCad once before ordering |
| L6 | Only the consumers next to each source are on the split plane; the others are fed through 0.4 mm branch tracks from five net ties (C-106) | Supply impedance of U301 and of the comparators is a track, not a plane | Each has its own 100 nF + 10 µF at the pins; currents are a few mA. Test plan: THD and noise at the line outputs, crosstalk of the LED meter into the monitor path |
| L7 | USB receptacle overhangs the board edge by 1.3 mm; its front shell pads are 0.5 mm from the edge | JLCPCB may ask about the overhang in the assembly review | Standard for this part; state "connector overhangs the board edge" in the order notes |
| L8 | Silkscreen: not every designator has room at 0.8 mm text height (see `05` §11) | Part positions must be read from the assembly drawing (F.Fab) | Hand-soldered through-hole parts are all labelled; JLCPCB places the SMD parts from the CPL file |

**PCB attempt 2 (2026-11-22), additions to L5 / L8:** bypass capacitors are 6 … 7 mm from some supply pins and the regulator inputs of U702 / U703 are 18 / 12 mm from their nearest capacitor (`docs/05_layout_notes.md` §4, not changed after the review); `VRAW_P`, `LED1_K` and `-7V8_B` are 250 … 276 mm long; the split plane is clean at the tool's default resolution only (§6); C102 and SW501 have no designator on the board. Measure supply ripple at the listed pins on the first unit before a second order.

## Risks recorded by the JLCPCB phase (2026-11-23)

Order package: `jlcpcb/` (`order_settings.md`, `cost_estimate.md`, `rotation_check.md`, `stock_check.csv`, `loose_parts.csv`). Nothing was ordered or uploaded; no quote was requested.

| ID | Risk | Effect | What to do |
|---|---|---|---|
| J1 | **35 placements of 9 polarised part types could not be checked against JLCPCB's footprint drawings** (no drawing available without querying a vendor interface): BAV99 (13), AO3400A (8), SS8550 (5), XC6206 (2), OPA1679 (2), PCM1808 (2), TL072, flash, 78L05. They are set by rule (`jlcpcb/rotation_check.md` section 2) | A part turned by 90° or 180° on all five boards | "Confirm Parts Placement" is in the order settings; the user checks the listed designators in JLCPCB's preview before paying (`jlcpcb/order_settings.md` section 8) |
| J2 | **Both Alps pot types are discontinued** (RK09L12B0A31: last-time buy 2025-10-31; RK09L1220A1B: not in Alps' current list, RS: discontinued). Stock in JLCPCB's library on 2026-11-22: 1 089 and 1 111. The Mix pot has **no centre detent** | None for this build while the stock lasts. A later build needs a schematic revision: Alps' current horizontal duals are all 10 kΩ (RK09L12B0A4S log, RK09L122002H linear with detent; same footprint) | Order the pots with the first order; consider two spares of each. Closes N-11 as a finding, opens the redesign item for a later revision |
| J3 | **LCSC's own stock, price, minimum quantity and multiple of the 17 loose parts were not read** (LCSC's pages show none to a script). `loose_parts.csv` uses JLCPCB's library stock and prices as indicator | A loose part may be short or dearer at LCSC; ± 30 % on the list is ± CHF 5.0 per unit | The LCSC cart shows the binding figures. NJM4556AD is the thin one (172 in JLCPCB's library): plan B in `order_settings.md` section 9 and `cost_estimate.md` section 7 (+ CHF 2.8 per unit). Answers R-M6, R-M7 |
| J4 | The "Preferred Extended" status of the 27 Ω resistor (C25190) rests on a library snapshot of 2026-11-18; the parts database has no such flag | + USD 3.07 (CHF 0.6 per unit) and 11 instead of 10 Extended types (limit 15) | Read on the parts page of the quote |
| J5 | Bare-board price (USD 15, range 7–30), shipping (USD 25, range 15–35) and the clearance fee (CHF 16 + 3 %) are estimates; attrition quantities are taken from figures recorded on 2026-11-20 | CHF 44.3–52.4 per unit for this order instead of 47.7; worst case with dearer loose parts and 15 Extended types CHF 60.3 (finished unit about CHF 69.6) | Compare the quote with `cost_estimate.md` section 1 before paying |
| J6 | **U705 is ordered as C71136 (UTC 78L05G-AB3-R), but the schematic and board field still say C2079 (CJ78L05)** (cost swap C-J03; this phase may not edit the design files) | Someone regenerating the BOM without `jlcpcb/src/bom_substitutions.csv` orders the Extended part again (USD 3.07, no functional effect). Wrong variant `-AB3-C-R` would have another pin order | Docs phase: name the UTC part in the BOM documents. At the next schematic touch: change the field. Check on the parts page that the line reads 78L05G-AB3-R |
| J7 | Lead-free HASL under the 0.4 mm QFN-56 (P6): JLCPCB's Economic PCBA table allows 0.4 mm pin spacing and does not require ENIG | Possible bridge or open pin under the RP2040 on one of five boards | AOI at JLCPCB; USB enumeration is the first bring-up test; rework with hot air; ENIG as option (+ CHF 3.4 per unit) |
| J8 | The combined shipment depends on LCSC's "combine with JLCPCB order" service (FAQ read 2026-11-23): one JLCPCB order only, same account and currency | If it is not offered at checkout: a second parcel with its own shipping and clearance fee (about CHF 25–30 for the lot) | Ask LCSC support before paying the LCSC order |
| J9 | The polyfuse values (hold 0.75 A, trip 1.5 A, 0.090–0.290 Ω, 0.59 A hold at 50 °C) were read from third-party copies of the manufacturer's table, and they agree with the attributes in the parts database | Low: they match the design assumptions (N-10) | Open the data sheet on JLCPCB's part page once before ordering |
| J10 | The parts database is a daily copy of JLCPCB's library, not a quote; stock moves | A part may be gone on the order day | Re-run `jlcpcb/src/stock_check.py` after updating the database; the quote page is binding (O11) |
| J11 | The USB-C receptacle overhangs the board edge by 1.3 mm; the board is ordered as a single PCB without rails | JLCPCB may ask a question during review | Stated in the PCB and PCBA remarks (`order_settings.md` sections 3, 4) |

Status of items handed to this phase: **FO-2** done (X601, R629, R633 absent from BOM and CPL; net ties, test pads, fiducials absent). **N-10** answered (J9). **N-11** answered (J2). **N-18 / M-18** answered (Basic status of C15008, C1017, C14709, C17901, C6961 confirmed in the database; C38117 is Extended as assumed). **M-17, S2, A52** answered (all eleven prices and stocks read; J3 remains for LCSC's own figures). **R-M6, R-M7** answered (J3). **O10** answered (C-J10). **O11** stays with the user (quote). **P6** → J7. **P8**: OPA1679IDR 2 493, NMJ6HCD2 405, DPDT toggle 492, NJM4556AD 172 on 2026-11-22.

## Risks recorded by the enclosure phase (2026-11-23)

Enclosure package: `enclosure/order/` (`box.md`, `hardware_parts.csv`, `order_settings.md`, `cost_estimate.md`, two Gerber zips), notes in `docs/08_enclosure_notes.md`. Nothing was ordered.

| ID | Risk | Effect | What to do |
|---|---|---|---|
| N1 | **The box is still not measured.** E1 / A41 / L1 are reduced, not closed: the main dimensions now come from the manufacturer's drawing, the ledge, rib and wall face from scaling its picture (± 0.3 mm) | A panel hole pattern or the board's seat is off | **Order one box and measure the eleven items of `enclosure/order/box.md` §4 before ordering any PCB.** The panels are regenerated in a minute; the board is not (C-118) |
| N2 | **Outer pads of both front jacks over the slot ledge** (J101: TN, SN = `IN_SN`, RN; J401: T = `HP_L`, R = `HP_R`, S). Pads from 2.035 mm, holes 2.535 mm, pin blades 3.085 mm from the board edge; the ledge reaches R = 2.65 mm under the board by the drawing (2.35–2.95 over its ± 0.3 mm, with the panel screw play) | A headphone output or the input switch contact shorted to chassis (= ground): a dead function; or, above R = 2.985, the board cannot sit in the slot | **Route B (C-E12)**: 2.5 mm polyimide strip on the board's bottom edges before soldering (2.9 mm in band C), strip on each ledge, normal joints, pins cut to 1.2 mm; **measure the box before any PCB order and apply the go / no-go of `enclosure/order/box.md` §4.1** (band D → Route A board revision first). Electrical check with a plug inserted and pressed down (`docs/08` §3.2). Probability that the measurement forces Route A: substantial (the drawing's nominal is in band C, one tolerance step from D) |
| N3 | **The same six pins, uncut, collide with the rib beside the screw channels** (0.6 mm, 1.06 mm³) | Board does not go in | Cut them to ≤ 1.2 mm (assembly guide). Rib height from the picture: measure |
| N4 | **[CLOSED 2026-11-23 by C-J14: `loose_parts.csv` orders C2684726]** J902 in `jlcpcb/loose_parts.csv` was the SMD socket (C3975133); the panel needs the through-hole XKB X1321FV-2x07-C43D24 (C2684726, C-E14) | The wrong part is ordered | The jlcpcb phase applies the substitution (C3975133 × 6 → C2684726 × 6, + USD 1.53). Closed only when `loose_parts.csv` names C2684726 |
| N5 | **Finished unit CHF 62.1, over the CHF 60 target by 2.1** (hard limit 80 kept); with the worst cases of both orders at once CHF 81.8, over the hard limit | Cost target missed | Look for an LCSC knob (≤ 11.5 mm, 6 mm D shaft) in the LCSC cart before ordering at RS: CHF 59.1. `enclosure/order/cost_estimate.md` §3, §4 |
| N6 | Knob gaps 4.65–5.1 mm with the 11.5 mm knobs (the smallest found); the board was laid out for 11.0 mm (L2) | Tighter than the concept's 5.5 mm rule | Accepted; try on the first unit |
| N7 | Bonding of the panels to the anodised profile relies on the eight screws biting into the screw channels | Shield open: more emission and ESD sensitivity [33] | Ohmmeter on the sample box; thread-forming screws or scrape the channel mouths; part of the EMC pre-compliance check |
| N8 | Clearances of 0.5–0.6 mm between the XLR flange / front jack bodies and the side walls (0.2–0.3 mm with the board pushed to one side); track `LDLY_Q` 0.2 mm under the slot lip | Parts rub when the board is slid in | Slide in gently; panels centre the board. A wall face more than 0.3 mm further in needs a board change (`box.md` §4 items 4, 5) |
| N9 | Ten panel signals run on the outside face under the mask; for about 1 mm they pass 5.9–6.3 mm from the Mix and Volume axes, under the corners of the pot nuts (cannot be rerouted: C-E16) | A nut cutting the mask shorts an LED line or +5 V (LED supply) to ground | Flat washer of ≥ 13 mm outer diameter under each pot nut, never serrated; look at the mask after the first tightening |
| N10 | Screw type for the XLR socket, toggle bushing diameter, lever / slide directions, knob cap, pot nuts: from models and listings (AE4–AE10) | A few francs of extra hardware or a hole to open by hand | Check on the parts before ordering the panels where a hole depends on it (toggle bushing 4.7 mm → hole 5.2 mm) |
| N11 | The 14 solder joints of J902 show on the front between the Mix and Volume knobs | Appearance | Accepted for prototype v1 (cost outranks looks); a later board with a notch under J902 allows the SMD socket |
| N12 | Rear panel carries the placeholder `<name, address, e-mail>`; the bin symbol is a line drawing | Not sufficient on a unit that is sold or given away | Replace before ordering panels for such units ([37] checklist) |
| N13 | `enclosure/out/` (STEP models, mock-ups, reports) is ignored by git (`.gitignore`: `out/`) | Deliverables of [32] are not in the commit | Regenerate with the commands of `docs/08` §12 (deterministic, about 10 minutes), or let the orchestrator exempt the small contract files from the ignore rule |
| N14 | Socket J902 (X1321FV, C2684726): stock 262 in the library data of 2026-11-22; 6 needed. Its mating with header J901 rests on both drawings (same maker, named as mates), not on parts in hand | Out of stock, or a loose fit | Fallback HCTL PM127-2-07-Z-4.3-G0 (C5380276) after reading its drawing; try the pair by hand on arrival before soldering the socket |
| N15 | Panel copper: attempt 1 delivered a front panel without pours (B1). Fixed and now checked on the saved files and the zips (`enclosure/panels/check_copper.py`) | If the panels are edited in the KiCad GUI and plotted without refilling, the pours can be lost again | After any edit: press B (fill all zones), save, then `bash enclosure/panels/run_panels.sh` (its last step fails if a pour is missing) |

## Risks recorded by the sim_validation phase (2026-11-24)

Source: full Monte Carlo run of `sim/validation/` (nominal + 100 units, `sim/validation/out/sim_vs_targets.csv`, README §5). Nothing has been measured.

| ID | Risk / finding | Consequence | Mitigation |
|---|---|---|---|
| V1 | Some test-plan windows are narrower than the spread of in-tolerance parts: **A2-max** 39.5 … 41 dB vs simulated 38.85 … 41.29 dB (pot track ±20 %; the test plan's own note says 38.8 … 41.2); **§3.1** +8V2 8.1 … 8.4 V vs 8.09 … 8.41 V, −7V8 −8.0 … −7.7 V vs −8.01 … −7.67 V; **§3.5** supervisor at the connector, falling 3.93 … 4.02 V vs 3.91 … 4.03 V, rising 4.18 … 4.27 V vs 4.14 … 4.27 V (the same line of the test plan states ±0.09 V tolerance at the node) | A healthy unit can read FAIL in `results.md` | Judge such rows with `sim/validation/compare.py` (band verdict) before reworking a unit; the docs owner may widen the windows in `docs/10_test_plan.md` / `targets.csv` (not done here: limits are not changed by this phase) |
| V2 | Band at the edge of the target: **A12-maxout** +14.45 … +14.84 dBu (≥ +14.6 dBu) and **A7-20kHz at Gain max** −0.60 … −0.30 dB (≥ −0.5 dB, pot +20 % with C107 +10 %) | A few units may miss these targets by up to 0.15 / 0.1 dB with in-tolerance parts | Same as V1; at A7 the measurement at Gain 0 (−0.02 dB) shows whether the HF roll-off is the gain-stage pole |
| V3 | The simulation's limits: no intrinsic op-amp distortion (THD rows are lower bounds), no hum, switching or USB interference, a behavioural boost converter, pops modelled with a 1 V stand-in, test set-up values assumed (AV1) | A unit can be OUTSIDE for reasons the model cannot show; or INSIDE although the set-up differs | `sim/validation/README.md` §2 and §4: model the real set-up, read the verdict kinds (floor / ceiling) |
| V4 | 2 of 101 pop-deck runs needed Gear integration to converge (C-V09) | none on the results (identical to 0.01 %); a future model change could make more runs fail | `run_info.json` lists every repeat; `run_all.py` exits 1 if a metric has fewer than the requested runs |
