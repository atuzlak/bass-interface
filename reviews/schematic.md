# bass-(inter)face · prototype v1 — Review of phase `schematic` (attempt 2, cost-first revision)

| | |
|---|---|
| Reviewer | independent reviewer subagent |
| Date | 2026-11-20 |
| Reviewed | the rework after attempt 1 (findings B-1, B-2, B-3, notes M-1…M-21): regenerated schematic and BOM, changed decks and limits, `docs/04_schematic_notes.md` (§5, §7, §9.5, §9.6, §15, §16), `00`, `01`, `02`, `03`, `11`, C-065…C-068, A62–A64, S12, S13 |
| Result | **PASS**: the three blocking findings are resolved, no new blocking defect; 9 new minor notes (R2-1…R2-9) for later phases, the carried notes N-4…N-22 stand |

## 1. What was checked and how

- `.venv/bin/python scripts/phase.py check schematic`: **206/206 PASS** (run by me; every deck in `ngspice -b`, 158 measurements against `sim/limits.json`).
- ERC at all severities: **0 violations** (KiCad 10.0.8).
- Fresh `kicad-cli sch export netlist`: 409 components, 242 nets. Compared net by net with the export of attempt 1; every difference is listed in section 3 and is one of the announced changes. Nothing else moved (apart from renumbered references on the `usb_audio` sheet).
- `support/power_budget.py` and `support/cost_estimate.py` run; they reproduce 243 / 382, 287 / 435, 335 / 493, 334 / 491, 336 / 489, 377 / 536, 536 / 721 mA and CHF 57.63, 63.92, 74.05.
- Recomputed by hand: path resistance worst case 0.29/2 + 0.05 + 0.06 = 0.255 Ω; node voltage 4.5 − 0.382 × 0.26 = 4.40 V, 4.37 V at 500 mA, 4.31 V at 721 mA; LED current (5 − 2.0 − 0.2)/2.2 k ≈ 1.3–1.5 mA; XSMT levels with 1 k / 22 k; DI clamp thresholds and leakage; signal-current items (see R2-2).
- Grep of `00`, `01`, `02`, `03`, `04`, `11` for the old figures (226, 350, 444, 484, 660, 5.3 dB, 2 × 6, PJ-612, RK09K, "true as written") and for the new requirement-19 sentence.
- JLCPCB public part pages read in attempt 1 (C1017, C38117, C470474, C309280, C6961) still apply; the BLM18PG121SN1 figures (120 Ω, 2 A, 50 mΩ) agree with Murata's series data as I know it. Its Basic status is carried as N-18.
- Nothing but this file was modified.

## 2. Findings of attempt 1

| Finding | Status | Evidence |
|---|---|---|
| **B-1** VBUS ferrite above its rating; path resistance not in the budget | **Resolved** | `FB701` is now BLM18PG121SN1D (C14709, 2 A, 50 mΩ) between `/power/VBUS_F` and `/power/+5V_IN`; GZ2012D601TF remains only as FB702 / FB703 (≤ 0.15 A of 0.5 A). `F701 ∥ F702` in the netlist. The script computes the converter current at the `+5V` node with 0.175 / 0.26 Ω. `04` §9.6 lists every series part against its rating; I re-checked the rows: none above 60 % in envelope or headphone fault. Node 4.40 / 4.37 / 4.31 V against 4.23 V: margin 0.08–0.17 V. `inrush.cir` now runs with the smallest path resistance (the pessimistic side for inrush). The parallel polyfuses: section 4 and R2-1 |
| **B-2** two headphone limits below their documented value | **Resolved** | `limits.json`: `p32_sust_mw` and `p300_sust_mw` min 30, as the deck header says; drive 1.29 V / 3.47 V; results 30.49 and 30.44 mW at the worst corner with THD of the model 4·10⁻⁵ % and 1.4·10⁻⁵ %. The audit of all limits (`04` §15) is judged in section 5 |
| **B-3** requirement-19 statement and changed parts not carried into the documents | **Resolved** | The same sentence (382 / 435 / 493 / 491 / 489 mA inside, 536 mA outside, 721 / 536 mA bound, 243 mA typical idle) is found verbatim once in `00` A12, once in `01`, twice in `02` (§1, §8.3) and once in `04` §9.5. `02` §1 tables are replaced; §2, §5.1–§5.3, §6, §7, §8.2–§8.4, §11, §12, §13 carry dated correction notes above the superseded text; "true as written" is gone. Headroom reads "5.0 dB at the low end, 5.5 dB nominal" in A11, `02` §1, P9. `01` shows the 2×7 header, TL072, soft switch and 78L05 feed. Remaining old figures sit under a correction note or in the chronological decision log. Leftovers: R2-8 |
| M-1 limit definition | Fixed | C-066, `04` §2 |
| M-2 negative clipping at nominal rails | Fixed | `clip_pos_nom_v` 6.26 ≥ 6.0, `clip_neg_nom_v` 7.07 ≥ 6.8: the architecture's figures, now checked |
| M-3 mute source bias | Fixed | R407, R414, R503, R507 = 100 kΩ in the netlist; `vgs_open_*` 0.05 V |
| M-5 XSMT | Fixed | R616 1 kΩ, R617 22 kΩ; GPIO high gives 3.16 V, mute low about 0.6–0.7 V against 1.0 V |
| M-7 DAC nodes | Fixed | R618, R619 10 kΩ from `DAC_L` / `DAC_R` to ground; `mix_leak_dacoff_db` −20.9 dB, `mix_leak_31hz_db` −63.5 dB; measurement carried as N-7 |
| M-9 XLR ESD | Fixed | section 3 |
| M-17 cost range | Fixed | CHF 63.9 with the estimated prices doubled, CHF 74.1 worst case |
| M-20 stale comments | Fixed | |
| M-4, M-6, M-8, M-10…M-16, M-18, M-19, M-21 | Carried as N-4…N-21 with owners | `04` §16, `docs/11_risks.md` |

## 3. Changes in the netlist and what they do

| Change | Check |
|---|---|
| F702 parallel to F701; FB701 new type | as above |
| LED resistors R112, R223–R227 = 2.2 kΩ | `iled_ma` 1.48 mA against the unchanged limit 1.2–2.0 mA. About 15 % less current than before: not a visible difference. Whether 1.3–1.5 mA through a 2 mm panel hole is bright enough was never shown by anything but the number; it is an honest figure, to be looked at on the first unit (R2-4) |
| Mute source bias 100 kΩ | 78 µA per pair from the negative rail, counted in the budget (0.3 mA) |
| XLR clamp: D505 (pin 1 `DI_HOT`, pin 2 `DI_CLP`), D506 (pin 1 GND, pin 2 `DI_HOT`), D507 / D508 the same on `DI_COLD`; pin 3 of each unconnected, so each BAV99 is two junctions in series; C509 / C510 100 nF in series from `DI_CLP` to ground with R519 / R520 10 MΩ | Direction correct. With phantom power the reservoir floats to about 45 V and every diode is reverse-biased; without it the reservoir sits at the signal peak. Largest signal on the pin 0.56 V peak, i.e. 0.28 V per junction: microampere level into 183 Ω, only at the clipping edge of the buffer. Both legs carry identical clamps, so the impedance balance is kept. The clamp returns to circuit ground, not to pin 1: the ground lift is not bypassed. An 8 kV / 150 pF discharge lifts the 50 nF by 24 V. Sound. Rating of the 100 pF capacitors: R2-5 |
| R618 / R619 10 kΩ at the DAC outputs | load on the PCM5102A stays far above its 1 kΩ minimum |
| ADC, meter, supervisor, input, headphone stage | unchanged against attempt 1 (all pin checks of attempt 1 stand) |

## 4. Ruling on the two polyfuses in parallel [19, 33]

- **Sharing.** PTC fuses have a positive temperature coefficient, so a parallel pair is self-balancing below its trip point; paralleling to raise the hold current is accepted practice. The worst resistance mismatch (90 against 290 mΩ) gives 0.55 A in one part at 721 mA (S13), below the assumed 0.6 A hold at 50 °C. In the envelope each carries about 0.25 A. A62 (derating at 50 °C not read from the data sheet) therefore matters little: even a 0.5 A hold would not trip in the envelope.
- **What protects VBUS now.** Hold about 1.5 A, trip about 3 A at 25 °C for the pair. A dead short on the board still trips the pair or is limited by the source; that satisfies "short-circuit and overcurrent protection on VBUS" in the sense of requirement 33. What changed is the window: a board fault that draws between about 1.5 and 3 A from a strong charger is no longer interrupted (with one fuse the window began at 0.75 A), and up to 15 W can go into a fault instead of 7.5 W.
- **Parts between connector and fault in that window.** Receptacle 3 A, Q701 4 A: inside. **Bead FB701 2 A: up to 150 % at 3 A** (0.45 W in an 0603 part). The documents state "every series part of the VBUS path is rated for the fault current"; that is true for the documented headphone fault (721 mA) and not for a board fault short of the trip current. The trip current of the pair is not stated anywhere.
- **Ruling: not blocking.** Protection exists and acts on a short; the uncovered window is a fault-on-a-fault case, not a documented operating case, and a single-fuse design has the same kind of window. But it must be written down and should be closed cheaply: **R2-1**.

## 5. Ruling on the limits changed after a result was seen (`04` §15)

I cannot verify the history beyond what attempt 1's files showed; the list is the subagent's own disclosure and agrees with what I saw. Judged against "never weaken a check":

| Limit | Ruling |
|---|---|
| `p32_sust_mw`, `p300_sust_mw` | was a violation; corrected (B-2) |
| `vneg_low_v` ≤ −7.40, `vpos_low_v` ≥ 7.9, `vrawn_low_v` ≤ −8.25 | **legitimate.** Interface values of one chain: `negative_rail.cir` (−8.296 V) must deliver what `rails.cir` assumes (−8.25 V), which must deliver what the headroom decks assume (+7.9 / −7.4 V). Verified in the decks. The requirement-derived limit at the end of the chain, `headroom_db` ≥ 4.9 dB (architecture 5.3 dB − 0.4 dB of O14), did not move and is met with 5.02 dB; the negative side is not the limiting one. Now recorded (C-066) |
| `pop_line_up_mv` 0.3 → 30 mV, new `pop_line_muted_mv` ≤ 0.3 mV | **legitimate, with a condition for the test plan.** The 0.3 mV figure came from the mute depth and describes the muted state; it is kept for exactly that quantity (0.08 mV) and for power-down (0.07 mV). The 13 mV event is the charge injection of the closing switch, shorter than 0.1 ms, 4 ms after plug-in, before any stage has a supply. The architecture gives no number for it; 30 mV is the figure it accepts at the headphone jack (§7: a 1 V transient becomes 14 mV) and the offset it accepts there (25 mV). Requirement 14 asks for suppression, not for zero, and a 13 mV / 0.1 ms pulse is about 50 dB below the nominal level of a monitor input. The spike rests on modelled MOSFET capacitances, so it must be measured: R2-6 |
| `vdiode_min_v` removed | **legitimate.** It was a proxy (the isolating diode never forward-biased). What requirement 9 / 14 and O4 need is that an open mute neither conducts nor distorts; both are still checked with limits that were tightened, not loosened: `vgs_open_1k_v`, `vgs_open_20k_v` ≤ 0.3 V (0.05 V, against a 0.65 V minimum threshold) and `thd_open_*` ≤ 0.01 % / 0.05 % at ±6 V in the low-threshold corner. A diode that carries microamperes on negative peaks is visible in those two measurements if it matters. The removal is disclosed |
| `iq_hold_ua` 60 → 80 → 74 | **legitimate now**: derived (150 µA budget for 5 s of hold-up minus 76 µA of the drivers), result 64 µA |
| `t_ramp_ms` 3–40 → 20–300 | **legitimate**: the band followed a design change made to meet the 100 mA USB limit; the requirement behind it (ramp finished well before the 1 s un-mute) holds with 191 ms |
| `i78_min_ma` 0.5 → 1.0 → 0.1 | **legitimate**: the requirement is "greater than zero" (no current pushed into the 78L05); 0.49 mA |
| `led_rise_ms`, `vgs_step_v`, `vgs_open_20k_v` | tightened |

No limit in `sim/limits.json` is now below a SPEC or architecture figure. The EIN (−115.08 against −115.0 dBu, pessimistic model) and `vpos_low_v` (7.919 against 7.90 V) passes remain narrow and honest.

## 6. Requirements

| Req | Result | Evidence |
|---|---|---|
| Phil., panel definitions, title blocks | ✅ | unchanged; all sheets "prototype v1", 2026-11-20 |
| Phil. cost | ✅ | CHF 57.63; CHF 63.92 with the 11 estimated prices doubled (over the target, stated); CHF 74.05 worst case, under the hard limit |
| 1, 2 | ✅ | unchanged |
| 3 headroom | ✅ | 5.0 dB low end, 5.5 dB nominal, same wording everywhere |
| 4 meter | ✅ | unchanged; LED current 1.48 mA |
| 5, 8 headphones | ✅ | 30.5 mW into 32 Ω and 30.4 mW into 300 Ω sustained at 31 Hz, worst corner, limits 30 mW |
| 6, 7 stand-alone | ✅ | unchanged; Mix law now defined without clocks (10 kΩ) |
| 9, 10, 12, 14 | ✅ | mute bias 100 kΩ; DI level and balance unchanged with the clamp |
| 15–17 | ✅ | XSMT network improved |
| 18, 20 | ✅ | 1.21 W, 243 mA typical |
| 19 | ✅ | one statement, reproduced by the script, with the path resistance; margin 7–11 mA in the stated scenario (R2-2); the excluded case and the bound are stated; solution options named (150 Ω resistors, TL062, limiter) |
| 21, 22, 23 | ✅ | unchanged |
| 26 | ✅ | recounted: 76 machine-assembled types = 64 Basic + 1 Preferred Extended + **11 Extended**; 357 parts |
| 33 | ✅ | bead inside its rating in every documented case; ESD clamp on every connector pin now including the XLR; polyfuse pair: section 4, R2-1 |
| Tools, deliverable 4 | ✅ | 15 decks, 158 measurements |
| Workflow rules | ✅ | limits audited and disclosed; C-065…C-068 complete in form |

## 7. BLOCKING findings

None.

## 8. MINOR notes of this attempt (each with its owner; N-4…N-22 of `04` §16 remain valid and are not repeated)

| # | Req | Owner | Note and fix |
|---|---|---|---|
| R2-1 | 33 | jlcpcb (part choice), pcb (tracks), docs (compliance) | Polyfuse pair: hold ≈ 1.5 A, trip ≈ 3 A. A board fault drawing 1.5–3 A from a strong charger is not interrupted and loads FB701 (2 A) up to 150 %. Fix, in order of preference: one polyfuse with 1.0–1.1 A hold and ≤ 0.12 Ω maximum resistance (1812 size) once the library can be searched, keeping the budget's 0.26 Ω; or a bead of ≥ 3 A. In any case: VBUS tracks from connector to Q701 sized for 3 A, and the hold and trip currents of the fitted protection stated in `04` §9.6 and in `docs/12_compliance.md` instead of "0.75 A" |
| R2-2 | 19 | docs (statement wording, test plan) | The signal-current item was reduced from a flat 4 mA to 2.6 mA per rail for the scenario "bass at ADC full scale, 0 dB gain, pad off". With the pad engaged and the input at the buffer's limit (5.85 V peak into 607 Ω) the buffer alone averages 3.1 mA per rail: about +2.4 mA per rail, +13 mA at the connector, i.e. about 506 mA instead of 493 mA in the LOW / 32 Ω row. The statement must name its input condition ("bass input up to full scale with the pad off") or carry this row; the test plan measures it. Practically irrelevant (1 % in a stack of every maximum), but the sentence claims a guarantee |
| R2-3 | 19 | docs (test plan) | The in-envelope margin is 7–11 mA and rests on A62 (polyfuse resistance) and on 78 % converter efficiency at a 4.37 V node. Measure input current in the three envelope-edge cases at 4.5 V on the first unit before the "0.5 A" rating is printed as final |
| R2-4 | Front panel | enclosure, docs (bring-up) | LED current 1.3–1.5 mA through reverse-mount LEDs behind 2 mm holes: check visibility in daylight on the first unit; 1.5 kΩ costs about 3 mA at the connector if they are too dim, which the margin of R2-3 does not have to spare in the worst case |
| R2-5 | 12, 33 | jlcpcb, pcb | C506 / C508 (100 pF / 50 V C0G) sit directly on XLR pins 2 and 3 and carry the full phantom voltage (45–49 V DC): at the rating. Use a 100 V C0G part, or move them behind the 47 µF capacitors (also present in attempt 1, not noticed then) |
| R2-6 | 14 | docs (test plan) | Measure the plug-in transient at the line outputs into a 10 kΩ load with a scope (model: 13 mV for < 0.1 ms, then < 0.1 mV) and listen on monitors; the figure rests on modelled MOSFET capacitances (A58) |
| R2-7 | 12 | docs (test plan) | DI clamp: measure THD at the XLR with and without phantom power at the highest input level (model: −69 dB at the buffer's clipping edge without phantom, below −95 dB 10 dB lower); check the reservoir mid-point once (S12) |
| R2-8 | – | docs | Leftovers a reader can still trip over: `00` A25 "1.1 W typical" (now 1.21 W); `02` §15 "CHF 56.5, worst case CHF 66.6" and §13.3 "5.3 dB now" stand without a note; the old table rows of `02` §2, §8.1, §8.3, §11 are correct only together with the note above them. When the docs phase writes the final documents, quote `04`, not these rows |
| R2-9 | Front panel | pcb, enclosure | N-22 confirmed as the first thing for both phases: `docs/03_enclosure_concept.md` and `enclosure/concept/concept_params.py` still hold the 2 × 6 header position and the PJ-612 hole; 0.8 mm per side for the 2 × 7 header between the pots is tight for hand soldering |

Still the most important carried notes: **N-11** (RK09L12B0A31 listed as obsolete by a distributor index; confirm stock or a second source before the layout is frozen), **N-12 / N-13** (hand-drawn footprints, pot pin direction, header / socket mirroring), **N-4** (converter starting while the soft switch ramps: first power-up on a current-limited supply).

## 9. Answers to the coordinator's questions

- **B-1:** resolved; figures reproduced. Parallel polyfuses are acceptable but widen the unprotected board-fault window to about 1.5–3 A, in which the 2 A bead is not covered: R2-1. A62 is not critical. The LED change is honest and small; the signal-current itemisation is defensible for its scenario but the scenario must be named: R2-2.
- **B-2:** resolved. Every disclosed limit change is ruled on in section 5; none is a weakening of a requirement-derived limit as the files stand now. `pop_line_up_mv` at 30 mV and the removal of `vdiode_min_v` are both accepted, the first with a measurement in the test plan.
- **B-3:** resolved; one identical statement in five places, old figures only under dated notes or in the decision log; three small leftovers in R2-8.
- **Minor fixes:** M-1, M-2, M-3, M-5, M-7, M-9, M-17, M-20 verified in the netlist, decks and documents. The XLR clamp neither loads the signal measurably nor defeats the ground lift.
- **Counts and cost:** 11 Extended types; CHF 57.6 / 63.9 / 74.1 reproduced.

VERDICT: PASS
