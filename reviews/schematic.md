# bass-(inter)face · prototype v1 — Review: schematic (attempt 2)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | Independent review of the schematic phase, revision after attempt 1 |
| Date | 2026-11-18 |
| Reviewed | `hardware/bass-interface.kicad_pro`, top sheet and eight sub-sheets, `hardware/gen/`, `hardware/lib/`, `hardware/bom_schematic.csv`, `sim/*.cir`, `sim/models.inc`, `sim/limits.json`, `docs/04_schematic_notes.md`, `docs/11_risks.md`, `docs/00_assumptions.md`, `DECISIONS.md` (D-055…D-080), `support/power_budget.py` |

## 1. What was checked and how

- `.venv/bin/python scripts/phase.py check schematic` re-run: **149/149 PASS** (attempt 1: 139; ten measurements added).
- ERC re-run with `--severity-all --exit-code-violations`: **0 violations**; no severity overrides, no exclusions in the project file.
- Netlist exported again (487 components, 304 nets) and **diffed by connectivity against the attempt-1 netlist**: the only differences are the changes listed in §2. Nothing else moved. `verify_netlist.py`: 0 mismatches, no single-pin nets, every part with footprint and LCSC number (test pads excluded as before).
- Each changed circuit traced and recomputed by hand (§3).
- `sim/limits.json` compared entry by entry with the values recorded in attempt 1 (§4).
- `sim/power_sequence.cir` read line by line for the EN model and run directly with ngspice; `lf_response`, `negative_rail`, `meter_detector`, `input_buffer` re-run.
- `support/power_budget.py`: 498 mA maximum on a default port, unchanged.
- Stock (live, 2026-11-18): C908283 210 (Extended), C15008 100 µF 2.27 M (Basic), C7250 10 MΩ (Basic).
- Input sheet re-rendered and looked at.

## 2. Resolution of the attempt-1 findings

| ID | Finding | Resolution found in the netlist / decks | Status |
|---|---|---|---|
| B1 | OPA1622 enabled while its supplies ramp | `HP_EN` = R413 100 kΩ from **`+10V`**, R414 33 kΩ and C409 100 nF to ground, Q401 drain on `HP_EN`, gate through R415 from `MUTE_PWR_C`. No path from `+3V3` any more. EN = 2.48 V when enabled (threshold 0.95 V over temperature; pin current ≈ 2.5 µA). EN can only be non-zero when the regulated rail exists, and the supervisor enables that rail only after the raw rails are complete; Q401 has been conducting for over 0.5 s by then. D-075 | ✅ resolved, see §3.1 |
| N1 | Bass bleed through the Mix track-end capacitors | C304/C305/C306 = 100 µF 6.3 V X5R (C15008, Basic). Recomputed with −20 % capacitance: 64 Ω + 47 Ω against 10 kΩ → −42 dB at 31 Hz; deck `mix_leak_31hz_db` = −42.0 dB, new limit −40 dB. Wiper-side capacitors rejected with a reason (D-076). Remark R1 | ✅ |
| N2 | Un-mute timing depended on the AO3401A threshold; monitor line not simulated | D_PWR now charges from `+10V` (R819 2.2 MΩ, C811 1 µF), clamped to `+5V_HOLD` by D804, discharged by `FAULT_BUS` through D803: the delay starts with the regulated rail by construction. D_MON is held low by Q802 while `MUTE_PWR_C` is high and released through R821 220 kΩ afterwards. Hand calculation: Q801 releases 0.5 … 1.25 s after the rail starts, the monitors 0.28 … 0.49 s later. Deck corners: earliest 0.39 s / 0.62 s after 99 % of the rail, latest 1.41 s. D-077 | ✅ |
| N3 | LM393 inputs at the edge of the common-mode range | U802A against `VREF_H` = 1.2475 V with 47 k / 20 k (trip at VBUS = 4.18 V); timer U803B against `ST_REF` 1.83 V with R814 470 kΩ (0.29 s); clip hold U205B against `M_T5` 2.02 V (0.52 s by hand, 0.54 s simulated, inside 0.4 … 1.2 s). Every pair now has one input ≤ VCC − 2 V. D-078 | ✅ |
| N4 | Floating I²S clock lines | R617 / R618 100 kΩ from `I2S_BCK` / `I2S_LRCK` to ground | ✅ |
| N5 | No DC path on the jack side of C102 | R101 10 MΩ from `IN_TIP` to ground, bias R103 3 MΩ: 2.31 MΩ in parallel; `zin_100hz` 2.28 MΩ, `zin_1khz` 1.28 MΩ, high-pass 0.53 Hz. D-079 | ✅ |
| N6 | SW302 stock 5 of 5 | SW302 = 2MD3T1B1M2QES-5 (C908283, on-off-on, 210 in stock), same footprint and wiring. D-080, A42. Remark R2 | ✅ |
| N7 | Negative rail simulated to 110 mA only | `headroom_290ma_v` = 0.99 V against a new limit of 0.7 V (mute threshold 0.59 ± 0.09 V) | ✅ |
| N8 | Readability, overlapping texts | Power units and transistor references no longer collide (input sheet re-rendered). The sheets remain label-connected by design (D-055); signal-flow figures are a docs hand-over (D3) | ✅ as far as this phase can go |
| N9 | Text errors | "Q103 sinks the LED" corrected; notes updated. Title-block date is still 2026-11-12 on all nine sheets (A40); remark R3 | ✅ / R3 |
| N10 | DI shunt wording | Corrected in the notes | ✅ |

## 3. Changed circuits: correctness and regressions

### 3.1 OPA1622 enable (B1)

- **Deck against schematic:** `power_sequence.cir` lines 89–94 are the schematic: 100 kΩ from the regulated rail node, 33 kΩ, 100 nF, a switch to ground controlled by the mute line with a 2N7002 threshold parameter (default 2.5 V, the maximum).
- **Is the measurement meaningful?** Yes. `enbad` = V(EN) gated by "raw supply of the amplifier below 20 V total"; its maximum is taken over the whole 10 s run (power-up, overload cycles, recovery, power-down) and in both tolerance corners. Result 0.024 V in all three (limit 0.65 V; logic-low threshold 0.78 V / 0.65 V over temperature). `en_after_rails_s` = 0.75 s: EN rises only after the regulated rails are at 99 %.
- **Hand check:** power-up: `+10V` = 0 until `RAILS_EN`, so EN = 0 regardless of Q401. Rail ramp: EN would cross 0.8 V at about 3.3 V on the rail, but `MUTE_PWR_C` is at +4 V then and Q401 holds EN low. Un-mute: Q401 releases, EN rises with 2.5 ms. Mute: Q401 discharges 100 nF directly (sub-microsecond, within the pulse rating). Power-down and overload: the mute acts within 0.1 ms, before either rail moves. Gate of Q401 at −10 V when open: inside ±20 V.
- No regression found.

### 3.2 Mute timing network (N2)

- Q801 gate never exceeds source by more than a diode drop (D804); `+10V` is loaded with 4.5 µA.
- After a power loss D_PWR has no charge path (its source is the regulated rail), so the mute stays on for as long as `+5V_HOLD` lasts: better than before.
- A short fault discharges D_PWR, drops `RAILS_EN` and restarts the full sequence: consistent with D-053.
- Side effects, all acceptable and documented: overload cycle 1.35 s (limit 0.5 … 4 s), sound about 2 … 2.5 s after plug-in.

### 3.3 Comparator references (N3)

- `VREF_H` divider loads the CJ431 with 125 µA; at the 4.18 V trip point the reference still gets about 1.26 mA. `CC_REF` (56 k / 20 k from `VREF`) is unchanged at 0.657 V.
- `M_T5` now feeds two comparator inputs: at most 0.5 µA into a 3.2 kΩ node, under 2 mV, i.e. under 0.01 dB on the red threshold.

### 3.4 Phones switch (N6)

| Lever | Contacts | Result |
|---|---|---|
| End position A | 2–1 and 5–4 closed: 4.7 kΩ shorted | High, +12.1 dB |
| Centre | open | Low, −6.0 dB |
| End position B | 2–3 and 5–6 closed, pins 3 / 6 not connected | Low, −6.0 dB |

The amplifier input is never open in any position (680 Ω shunt), so no pop. Against the SPEC ("headphone gain toggle switch, low / high"): the function is met; the third, redundant position is a cosmetic deviation caused by stock, recorded in A42 and D-080. Acceptable for prototype v1; see R2.

### 3.5 Unchanged and still correct

Everything verified in attempt 1 (pin maps against datasheets, amplifier polarity, clamp references, header mapping, jack contacts, mute polarity, USB-C sink, RP2040 circuit, meter with five LEDs plus the connected LED, S1–S8) is untouched according to the netlist diff.

## 4. Limits

All 103 limits of attempt 1 are present with **identical** values (compared file against the attempt-1 listing). Added, none replacing an older one: `mix_leak_31hz_db` ≤ −40 dB, `headroom_290ma_v` ≥ 0.7 V, `unmute_mon_delay_s` 0.3 … 2.5 s, `en_rails_low_v` ≤ 0.65 V, `en_after_rails_s` ≥ 0.1 s, `unmute_early_s` / `unmute_mon_early_s` ≥ 0.1 s, `en_rails_low_early_v` / `en_rails_low_late_v` ≤ 0.65 V, `unmute_late_s` ≤ 3 s. `unmute_delay_s` is now measured from 99 % instead of 95 % of the rail, which is stricter. No check was weakened.

## 5. Requirement table

| SPEC item | Result | Evidence |
|---|---|---|
| 1 Input | ✅ | 2.31 MΩ (10 MΩ ∥ 3 MΩ), pad −9.94 dB, 0 … +40.2 dB, 0.53 Hz, EIN −118 dBu (behavioural) |
| 2 Bass centred | ✅ | Both Mix gangs fed from `MIX_B` |
| 3 Headroom | ✅ with the documented deviation | 8.2 dB / 7.6 dB above ADC full scale (A35, S-R2) |
| 4 Meter | ✅ | 3 green, 1 amber, 1 red with 0.54 s hold; thresholds unchanged |
| 5 Low end | ✅ | DC-coupled outputs; Mix corner now 0.3 Hz |
| 6, 7 Analog monitoring, standalone | ✅ | No firmware in the path; clock lines defined without firmware |
| 8 Headphones, gain switch | ✅ | High / Low as before; three lever positions (§3.4) |
| 9, 11 Monitor and sub mute | ✅ | Q804 → D_MON → Q803 → `MUTE_MON_C` |
| 10, 12, 13 Outputs | ✅ | Unchanged |
| 14 Pop suppression | ✅ | B1 resolved; EN, both mute lines and tolerance corners are now simulated and limited |
| 15, 16, 17 USB audio | ✅ | Unchanged |
| 18, 19, 20 Power | ✅ | 498 mA maximum, idle 247 / 376 mA |
| 21 Noise | ✅ at schematic level | Unchanged |
| 22, 23 Jacks | ✅ | Unchanged |
| 26 JLCPCB parts | ✅ | 110 part types: 67 Basic, 5 Preferred Extended, 38 Extended; no part with stock below the batch need |
| 27 Top side | ✅ (PCB phase) | `Board` field on every symbol |
| Deliverable 4 | ✅ | KiCad 10 project, ERC clean, values justified and consistent with the netlist |
| CLAUDE.md | ✅ | Title blocks carry product, "prototype v1" and a date; D-075…D-080 recorded; no check weakened |

## 6. Blocking findings

None.

## 7. Remaining remarks (non-blocking)

| ID | Where | Remark | Action |
|---|---|---|---|
| R1 | `mix_monitor` C304 | A 6.3 V capacitor sits on `F_BASS`, which swings up to ±8.9 V. In operation the capacitor only sees the drop across itself (under 0.3 V at 10 Hz), and the DC on both sides is millivolts, so the rating is not reached. It would be exceeded only if U101 latched to a rail with a DC fault | None for v1; a 10 V or 16 V type if one is Basic at order time |
| R2 | SW302 | Three lever positions, two of them "Low" | Enclosure and docs phases label and explain it (E1, D3). If C908282 has stock at order time it is a drop-in |
| R3 | all sheets | Title-block date 2026-11-12, last change 2026-11-18 | Set the date of the last change at the next regeneration |
| R4 | models | Behavioural models only (S-R3); start-up at the worst-case corner (S-R1); efficiency (A20) | Bench items, D2 |
| R5 | cost | 38 Extended types | J2 |

## 8. Hand-over

### PCB phase
- **P1** Verify the J301/J302 row swap with the 3D models before routing (a wrong mapping swaps +10 V and −10 V on the front board). S-R5.
- **P2** Verify the own ACJS-MHOM footprint against the Amphenol STEP model or drawing. S-R4.
- **P3** Pin 1 = CCW on the Alps footprints; lever direction of both toggles (SW302: which end is "High"). S-R9.
- **P4** U401 thermal pad is `VHP_N`, not ground; R413 / R414 / C409 and Q401 next to pin 8; TPS2553 ILIM parts at the pin; clamp references as local supplies; `THRU_SLV` clear of chassis copper.
- **P5** `GAIN_INV` crosses the header: shortest route, ground on both sides, C107 and R105 at U101. `IN_TIP`, `IN_A`, `IN_HIZ` (now with R101 10 MΩ) within a few millimetres, guard on `BUF_OUT`.
- **P6** `D_PWR` and `D_MON` are megohm nodes: short, away from the switch node, no flux-trapping vias.
- **P7** LED return current shares the header ground pins with the Volume reference: all eight ground pins tied to the planes on both boards.
- **P8** `GND` on two board sections (S-R8): decide and document. Other items: notes §13.

### Firmware phase
- **F1** PCM1865 register plan of notes §8; confirm bit values against the datasheet.
- **F2** GPIO10 / GPIO11 are inputs (I²S slave, 100 kΩ pull-downs) until the ADC is master; GPIO15 high only while a playback stream runs; 0 dBFS = +10.0 dBu.
- **F3** Configure the ADC without waiting for USB enumeration.

### JLCPCB phase
- **J1** Re-check stock: TPS7A3901 (30), ACJS-MHOM (68), TLV9304, OPA1622, C908283; C908282 as an alternative if back in stock.
- **J2** 38 Extended feeder fees in the cost estimate; try Basic green / amber LEDs and a Basic zener.
- **J3** "Standard PCBA only" flags; through-hole parts on the top side.

### Enclosure phase
- **E1** Phones toggle has three positions: label the "High" end and mark centre / other end as "Low"; labels only after lever direction is confirmed (P3). Six light pipes.
- **E2** Thru jack insulated; Line L / R / Sub and the XLR shell bond the rear panel.

### Docs phase
- **D1** Headphone power table (three columns) into the test plan.
- **D2** Bring-up: 4.5 V through 0.15 Ω, watch TP801 / TP802 (S-R1); scope on the headphone jack during plug-in, overload and unplug (B1 proof on hardware); un-mute timing of both lines; converter efficiency; plug-in pop with an active bass.
- **D3** One signal-flow figure per schematic sheet; tell the user about the gain law, the 2 … 2.5 s start time, the mute-and-restart behaviour on overload and the three-position phones switch.

### Orchestrator
- Check for stray files before `git add -A` (`.claude/settings.local.json` is untracked).

## 9. Verdict

The one blocking finding of attempt 1 is resolved in the netlist and covered by a meaningful, limited measurement; all ten non-blocking findings were addressed without regressions and without loosening any limit.

VERDICT: PASS
