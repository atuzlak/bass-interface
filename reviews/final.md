# bass-(inter)face · prototype v1 — Final review (whole project)

| | |
|---|---|
| Phase | final (independent reviewer) |
| Date | 2026-11-23 |
| Scope | SPEC.md requirements 1–37, design philosophy, deliverables 1–13, CLAUDE.md file contract and hard rules; all phase outputs at commit `0772e03` |
| Inputs read | SPEC.md, CLAUDE.md, DECISIONS.md, docs/00_assumptions.md, docs/02_architecture.md, docs/11_risks.md, docs/cost_summary.{json,md}, docs/12_compliance.md, docs/13_user_manual.md, README.md, jlcpcb/*, enclosure/order/*, hardware/splitplane_report.md, sim/limits.json, scripts/check.py, all seven phase reviews |
| Result | **PASS**: no blocker, no major finding. 9 minor findings, all either already listed in `docs/11_risks.md` or cosmetic |

## 1. Automatic checks (run by this reviewer)

| Phase | Result |
|---|---|
| architecture | 9/9 PASS |
| schematic | 206/206 PASS (ERC clean, 14 ngspice decks, every `.meas` inside `sim/limits.json`) |
| pcb | 13/13 PASS (DRC with schematic parity and refill: 0 errors; 100 × 100 mm; 4 Cu; In1.Cu only GND, no tracks; In2.Cu ≥ 2 supply nets; no B.Cu footprints; splitplane report `EXIT_CODE: 0`) |
| firmware | 3/3 PASS (build.sh builds; release UF2 unchanged) |
| jlcpcb | 15/15 PASS (BOM/CPL designators match, every line LCSC, stock OK, 10 Extended types) |
| enclosure | 14/14 PASS (fit intersection 0.00 mm³; box 106.0 × 103.2 × 55.0 mm) |
| docs | 12/12 PASS (5 units, CHF 62.50 / unit ≤ 80; warning: above the CHF 60 target; 7 renders) |
| **final** | **272/272 PASS**, exit code 0 |

Integrity of the gate: `scripts/check.py` is unchanged since the initial workflow commits (only `progress.py` and `statusline.py`, which contain no checks, were touched in `62546f5`). `sim/limits.json` is unchanged since the schematic commit `074bdca`; the limits reflect SPEC (Zin ≥ 1 MΩ at 1 kHz and ≥ 2 MΩ at 100 Hz, −0.1 dB at 10 Hz on the buffer, gain 0…+40 dB, LF −0.25 dB at 30 Hz on every output, idle ≤ 380 mA and peak ≤ 500 mA input current, pop ≤ 30 mV); none looks loosened.

## 2. Independent verifications

- **Cost:** sum of the 19 items in `docs/cost_summary.json` = CHF 312.48 → 62.496 / unit; `docs/src/cost_summary.py` reproduces it (and leaves the committed files byte-identical). Reconciliation to the phase documents (310.67 + 1.82 − 0.02 + 0.01) checked.
- **CPL vs board:** `kicad-cli pcb export pos` of the committed board: 380 footprints, all on the top side. All 358 CPL designators exist on the board; the 22 not in the CPL are exactly the 19 THT parts plus DNP X601, R629, R633, as stated in `jlcpcb/order_settings.md:107`. CPL coordinates = board position − aux origin (100, 40) for all 358 parts; rotation deltas 0° (307), 180° (37), 270° (14) are the documented JLCPCB rule-set corrections.
- **U705 / J902:** `jlcpcb/bom.csv:58` U705 = C71136 (78L05G-AB3-R, UTC); `jlcpcb/loose_parts.csv:8` J902 = C2684726 (THT socket, C-J14). Schematic fields still carry C2079 / C3975133 (`hardware/bom_schematic.csv:4`, `:94`): documented as I5. The order files are the correct ones.
- **Stackup / split plane:** report first line `EXIT_CODE: 0`, tool 0.6.0 via MCP, `use_rules=True, report=True`, `warnings: []`, six supply nets, one part per net; GND not on the plane. The honest note that only the default grid resolution is clean is recorded.
- **USB 90 Ω:** closed-form check (h 0.2104 mm, w 0.25, s 0.15, εr 4.4) gives ≈ 92 Ω, consistent with `docs/05_layout_notes.md:56`. The calculator value is from the premium run (AP6); re-checking it is must-check 7.
- **"prototype v1":** main-board silkscreen ("bass-(inter)face · prototype v1 · 2026-11-21", plus B.Silk), all 10 schematic sheets (`rev "prototype v1"` + comment 4), rear panel outside legend and inside face, front panel inside face, every document header, firmware strings and release file names. Rear panel also carries `<name, address, e-mail>`, S/N field, `5 V ⎓ 0.5 A`, crossed-out bin and an empty CE field (seen in `enclosure/out/mockup_back.png`).
- **Order package settings:** main board: 4 layers, 1.6 mm, JLC04161H-7628, LeadFree HASL, Economic PCBA, top side, assemble 5 of 5 (`jlcpcb/order_settings.md:58-72`); panels: 1.6 mm, black mask, white silk, LeadFree HASL, no assembly (`enclosure/order/order_settings.md:44-47`).
- **No hardware test claimed:** `docs/11_risks.md:10` and README state that nothing was built or measured; test plan and README call all figures design / simulation values. No document claims a measurement.

## 3. Traceability (SPEC → evidence → status)

| Req | Where met | Status | Evidence / note |
|---|---|---|---|
| Phil. bass first / analog feel / always-on | 02_architecture, front panel | ✅ met | no buttons, no DSP in path, no power switch |
| Phil. compact, smallest box, dims stated | 03_enclosure_concept, box.md, README | ✅ met | JLCMC BR9210 106 × 55 × 100 mm, limited by the 100 mm board / front controls; flat, rubber feet |
| Phil. front panel layout | front panel PCB, A06 | ⚠ met with deviation | knobs at the same height as the jacks (single board); documented A06 with reasoning |
| Phil. cost ≤ 60 / ≤ 80 | cost_summary | ⚠ met with deviation | CHF 62.50 base case: target missed by 2.50, hard limit kept; all-worst ≈ 82 is stated (K4) with must-check 4 and the LCSC-knob lever |
| Phil. branding, version | panels, silk, docs | ✅ met | see §2 |
| 1 Hi-Z input, LF, gain, noise | input_buffer/input_noise/gain_stage decks | ✅ met (sim) | 2.3 MΩ ∥ 110 pF, −0.014 dB at 10 Hz, 0…+40 dB, EIN ≤ −115 dBu, −9.7 dB pad |
| 2 mono centred | mix_monitor sheet, lf_response | ✅ met | bass on L and R of HP and line |
| 3 headroom | gain_stage headroom_db ≥ 4.9 | ✅ met (sim) | 5.0 dB above ADC FS at low rail, converter clips first |
| 4 fast peak meter | meter_detector.cir | ✅ met (sim) | 0.1 ms attack, clip hold 0.73 s |
| 5 full low end | lf_response, headphone_amp | ✅ met (sim) | ≥ −0.25 dB at 30 Hz on every output; DC-coupled HP amp |
| 6, 7 analog monitoring, standalone | architecture, supervisor | ✅ met | analog path independent of RP2040; test plan covers charger-only |
| 8 HP amp 32–300 Ω, gain switch | headphone_amp.cir, SW902 | ✅ met (sim) | ≥ 30 mW sustained both loads; HIGH/LOW; impedance hints only in manual (D3) |
| 9 HP jack mutes line outs | mute.cir, supervisor | ✅ met (sim) | mute ≥ 70 dB |
| 10 line outs TS | J501/J502 | ✅ met | |
| 12 XLR DI + ground lift | outputs sheet, SW501 | ✅ met | |
| 14 pop suppression | power_sequence, inrush, mute decks | ✅ met (sim) | |
| 15 UAC2 24/48 (96 preferred) | firmware README | ⚠ met with deviation | 48 kHz only; 96 kHz is "preferred", recorded deviation (A01) |
| 16 2 out, bass + loopback in | firmware, 2 × PCM1808 | ✅ met (superset) | 4 in: bass, bass pre-gain, loopback L/R (A03 / C-F02) |
| 17 DFU without opening | firmware README §5 | ✅ met | DFU runtime detach → UF2 boot loader, case closed |
| 18 always on, idle stated | 02_architecture:49 | ✅ met | 243 mA typ (1.21 W) |
| 19 USB-C sink, budget | power sheet, 02:49, 12_compliance §6 | ⚠ met with deviation | 5.1 kΩ Rd, ESD, polyfuses; ≤ 500 mA in the envelope except one worst case (536 mA) and the short-circuit fault; documented S1 / D2 with fix proposals |
| 20 power banks | 02_architecture | ✅ met | ≥ 243 mA continuous draw keeps banks awake |
| 21 noise, grounding, regulators | 02 §8–9, pcb review | ✅ met (design) | fixed 1.2 MHz boost, capacitance multipliers, isolation assessed and rejected with reason |
| 22 robust bass jack | NMJ6HCD2 | ✅ met | Neutrik |
| 23 standard THT parts, mounted solidly | loose_parts, panels | ✅ met | jacks/pots nutted to the panel |
| 24 1 PCB ≤ 100 × 100, 4 L, top only, In1 GND | pcb check, pos export | ✅ met | |
| 25 split plane with kicad-splitplane | splitplane_report.md | ✅ met | MCP, use_rules, report, no warnings, DRC clean |
| 26 Economic PCBA, ≤ 15 Extended, THT decision | jlcpcb/order_settings §0, stock_check | ✅ met | 10 (or 11) Extended; THT hand-soldered with cost comparison (C-J02) |
| 27 lead-free HASL | order settings | ✅ met | ENIG fallback costed (must-check 8) |
| 28 JLCPCB rules, standard stackup, 90 Ω | .kicad_dru, 05_layout_notes:56 | ⚠ met with deviation | calculator value reused from premium run, not re-run; formula check ≈ 92 Ω; must-check 7 |
| 29 one order package | jlcpcb/, enclosure/order | ✅ met | board + both panels + LCSC loose parts in one JLCPCB/LCSC shipment; box separate (A05) |
| 30 standard extruded Al box, LCSC/Swiss | box.md, A04 | ⚠ met with deviation | JLCMC (JLC group) instead of LCSC/Swiss; reasoned (A04: Swiss alternative → CHF 88); no CNC / 3D print |
| 31 PCB panels, black/white, ground copper, no stickers | panels, enclosure review | ✅ met | ground pours both faces, all labels silkscreen |
| 32 enclosure package | enclosure/, box.md, hardware_parts.csv, mockups, fit report | ✅ met | |
| 33 compliance design | 12_compliance §2–4 | ✅ met | LVD/NEV < 75 V stated; WEEE bin, rating, placeholder on rear panel |
| 34 no CE mark, field reserved | rear panel, 12_compliance | ✅ met | |
| 35 compliance doc contents | 12_compliance §2–9 | ✅ met | pre-compliance plan, technical file, draft DoC, Swiss "placing on market" |
| 36 user manual DE/EN | 13_user_manual | ✅ met | 1 091 words, safety notes present |
| 37 before-selling checklist | 12_compliance:203 | ✅ met | all listed items present, CE last |
| D1–D13 deliverables | see file contract below | ✅ met | renders made in Blender 5.3 + pcb2blender (top, bottom, angle, product front/back/open) |

### File contract (CLAUDE.md)

All listed paths exist: docs/00–03, toolchain, DECISIONS.md, cost_summary.json/.md, hardware/bass-interface.kicad_pro/.kicad_sch (+9 sheets)/.kicad_pcb, sim/*.cir + limits.json, hardware/splitplane_report.md, firmware/build.sh + README.md, jlcpcb/{gerbers.zip, bom.csv, cpl.csv, stock_check.csv, order_settings.md, cost_estimate.md}, enclosure/out/{enclosure.step, pcb_placed.step, mockup_front.png, mockup_back.png}, enclosure/panels/{front,rear}, enclosure/order/{2 zips, box.md, hardware_parts.csv, order_settings.md, cost_estimate.md}, docs/08–13, renders/*.png (7), reviews/*.md. Caveat: `enclosure/out/` is git-ignored (minor F1).

### Hard rules

KiCad 10.0.8, venv Python, ngspice batch, checks not weakened, stackup as required, splitplane tool used, Economic PCBA constraints kept, standard extruded box with PCB panels, "prototype v1" everywhere, nothing ordered or pushed. No violation found.

## 4. Consistency of the order path

- **Box gate before PCB order:** must-check 1 (`docs/11_risks.md`), assembly guide §1.3 (R = W), README "Ordering" step 1 and `jlcpcb/order_settings.md` §1 step 1 ("Do not order PCBs before that check is done") all agree. Stale: `jlcpcb/order_settings.md` §0 / §11 list the JLCMC order last (I4) and `box.md:87` still writes R = W − g (I3). Both are documented, and the governing documents are named. Minor F2.
- **Cost figures:** `jlcpcb/cost_estimate.md:39` still says "Finished unit: CHF 57.3" (I1) and README §3 step 3 still points to it. `docs/cost_summary.md` explains and supersedes it. Minor F3.
- **J902 / U705:** order files correct, schematic fields stale (I5). Minor F4.
- Every open item of the seven reviews that requires action before ordering appears in the must-check list (box gate, placement preview, stock/discontinued pots, quote, GUI look + C641/C643 hand fix, 1:1 print, impedance calculator, HASL/ENIG, LCSC combine, VID:PID) or in the "also before ordering" line (polyfuse data sheet, stale order sequence, washers). Nothing hidden found.

## 5. Findings

### Blocker
None.

### Major
None.

### Minor

| # | File:line | Finding | Required fix |
|---|---|---|---|
| F1 | `.gitignore:3` (`out/`) | `enclosure/out/` (enclosure.step, pcb_placed.step, mockups, fit report) is git-ignored, so the file-contract deliverables of the enclosure phase exist on disk but are not in any commit; a clean checkout lacks them (documented N13 / I10) | Before archiving, either commit `enclosure/out/*.step` and the mockups with an explicit `!enclosure/out/` exception or keep the working folder; regeneration path is in `docs/08_enclosure_notes.md` §12 |
| F2 | `enclosure/order/box.md:87`; `jlcpcb/order_settings.md` §0, §11 | Stale gate formula (R = W − g) and box order listed last (I3, I4) | At the next touch: R = W; move the JLCMC order to step 1 in both order documents |
| F3 | `jlcpcb/cost_estimate.md:39`; `README.md:62` | Stale "Finished unit CHF 57.3" and README pointing to it (I1, docs review m2) | Point README §3 step 3 to `docs/cost_summary.md`; mark the line in `jlcpcb/cost_estimate.md` as superseded |
| F4 | `hardware/bom_schematic.csv:4`, `:94`; schematic symbol fields | U705 = C2079, J902 = C3975133 (SMD) while the order files use C71136 / C2684726 (I5) | Update the LCSC fields at the next schematic touch; the order files are authoritative |
| F5 | `docs/13_user_manual.md:23` | "die gelbe LED (−6)" — the fitted LED is orange/amber (docs review m6, not fixed) | "die orange LED (−6)" |
| F6 | `docs/13_user_manual.md:25` | Channel 2 "mindestens 5 dB leiser" is false with the pad engaged (docs review m5, not fixed) | Qualify: "without pad" |
| F7 | `docs/cost_summary.json` | Mandatory flat washers (C-E16) not costed; tape estimate optimistic (D7, D8) | Add a small line item; effect < CHF 1 per unit |
| F8 | `docs/05_layout_notes.md:56` | 90 Ω pair rests on a calculator value from the premium run, not re-run on this stackup (SPEC 28) | Must-check 7 already covers it; run JLCPCB's calculator before ordering |
| F9 | cost | Base case CHF 62.50 misses the CHF 60 target; the all-worst case (≈ 82) breaches the hard limit; ≈ 60 % of the per-unit cost is estimate | Already must-check 4 / K4; get the binding JLCPCB quote and carts, try the LCSC knob before paying |

Notes (no action): the main-board silkscreen date 2026-11-21 (I8) is harmless; a KiCad lock file `hardware/~bass-interface.kicad_pro.lck` appears transiently while the checks run (removed afterwards; it is not in `.gitignore`, so do not commit during a check run). Probability of a forced board revision after the box measurement is roughly one in three (enclosure review); this is correctly framed as a pre-order gate, not hidden.

## 6. Judgement

Every SPEC requirement is either met or met with an explicit, reasoned deviation recorded in `docs/00_assumptions.md` / `docs/11_risks.md` with a concrete pre-order check. The JLCPCB package is consistent with the committed board, the Economic PCBA constraints are kept, the stackup and split plane meet SPEC 24/25, the enclosure is a standard extruded box with PCB panels, "prototype v1" is everywhere, and nothing claims hardware testing that was not done. The remaining items are stale text in superseded documents and small cost lines, all of which are already listed in the risk register.

VERDICT: PASS
