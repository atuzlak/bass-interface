# bass-(inter)face · prototype v1 — Review: architecture (attempt 3)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | Independent review of the architecture phase, revision 3 |
| Date | 2026-11-12 |
| Reviewed | `docs/00_assumptions.md`, `docs/toolchain.md`, `docs/01_block_diagram.md`, `docs/02_architecture.md` (revision 3), `docs/02_parts_availability.csv`, `docs/03_enclosure_concept.md`, `docs/11_risks.md`, `DECISIONS.md` (D-001…D-054), `support/power_budget.py`, `enclosure/concept/*`, `enclosure/out/mockup_concept*.png` |

## 1. What was checked and how

- `.venv/bin/python scripts/phase.py check architecture` re-run: **9/9 PASS**.
- `support/power_budget.py` run and compared line by line with `docs/02_architecture.md` §8.3, the block diagram, A15 and D-015/D-041: identical figures everywhere (146 / 220 mA analog branch, 243 / 374 mA idle, 496 mA port maximum, 42 mA worst-case margin, 543 / 604 / 672 mA high threshold).
- Clamp circuit of §4 analysed junction by junction, including effects the document does not list (S1).
- CJ431 C3113 looked up in the JLCPCB library: Basic, stock 555 720, **tolerance ±0.5 %**, minimum cathode current 1 mA, 100 mA, 36 V.
- USB Type-C current-advertisement thresholds compared with the Type-C specification values for a 5.1 kΩ Rd sink.
- CSV parsed: new rows C3113 × 3, LM393 × 6, MMBT3904 × 16, 2N7002 × 3 present; MMBT3906 removed.
- `sim/limits.json` does not exist yet (schematic phase).

## 2. Resolution of earlier findings

| Finding | Attempt | Resolution | Status |
|---|---|---|---|
| B1 power budget, limiter tolerance, overload | 1 | Worst-case budget, ±10 V rails, RILIM 88.7 kΩ; still closes after the revision-3 changes (496 mA maximum, 42 mA idle margin at the worst-case corner) | ✅ |
| B2 solder-lug toggle | 1 | C908282 | ✅ |
| B3 ADC clamp to 3.3 V rails | 1 | Clamp at the ground-centred node with shunt references | ✅ |
| B4 MMBFJ111 pinch-off | 1 | MMBFJ113, −10 V gate | ✅ |
| B5 emitter-base junctions over-stressed | 2 | Clamp elements are now collector-base junctions of MMBT3904 with base tied to emitter: emitter-base voltage 0 V, collector-base reverse stress 6.0 V against 60 V. Reference polarity works for both clamps (a shunt regulator can absorb the fault current on the positive side and supply it on the negative side). Junction table added, hand check added to simulation item 7 | ✅ resolved |
| N1 raw-rail tolerance | 2 | +11.7 V raw rail, 0.1 % divider, headroom sensing, tolerance stack in §8.2 (windows ≥ 0.22 V and ≥ 0.20 V) | ✅ |
| N2 overload recovery | 2 | Fault latch drops `RAILS_EN`; recovery is the power-up sequence; boost EN pulse kept as an option; simulation item 5 specified at the worst-case corner | ✅ (to be proven by simulation) |
| N3 "propose a solution" | 2 | Type-C advertisement detection adopted (D-051); both headphone columns handed to the docs phase | ✅ with follow-ups S3, S4 |
| N4 asymmetric overdrive | 2 | Stated, simulation case defined, 470 Ω option | ✅ |
| N5 efficiency / supply-current assumptions | 2 | Risk A20, hand-over in §15 | ✅ |
| N6 meter scale | 2 | One scale on a 2.495 V reference, thresholds ≤ 1.99 V inside the LM393 range at 4.5 V | ✅ |
| N7 PIO timing | 2 | Risk A21, hand-over in §15 | ✅ |
| N8 safety-track wording | 2 | A10 reworded | ✅ |
| N9 cosmetic enclosure text / mock-up nuts | 2 | Left to the enclosure phase | open, E3 |
| N10 stray empty dotfiles | 1, 2 | Not an architect item | open for the orchestrator |

## 3. Requirement table

| SPEC item | Result | Evidence |
|---|---|---|
| Design philosophy | ✅ | No DSP, no buttons, analog meter and supervisor; the Type-C detection is two comparators, invisible to the user |
| Front / back panel lists | ✅ | All elements present, order as specified; knob gaps ≥ 8 mm |
| 1, 2 Input, mono centred | ✅ | 2.2 MΩ, +17 dBu, bass to both Mix gangs |
| 3 Headroom | ✅ | 8.9 dB analog headroom above ADC full scale; clamp transparent below −0.5 dBFS on paper (set-point to be trimmed, S1) |
| 4 Meter | ✅ | One consistent scale |
| 5 Low end | ✅ | DC-coupled outputs with a DC-offset budget |
| 6, 7 Analog monitoring, standalone | ✅ | Unchanged; supervisor and current detection need no firmware |
| 8 Headphones 32–300 Ω | ✅ with a documented limitation | Default-power port: typical 29 / 74 / 135 mW, worst-case corner 1.6 / 3.9 / 15 mW continuous (judgement of attempt 2 stands: acceptable, quantified, caused by the 2.5 W port limit). On 1.5 A / 3 A sources much more, but the stated figures are too high, S4 |
| 9, 11, 14 Muting, pop suppression | ✅ (concept) | Overload and recovery defined as one sequence |
| 10, 12, 13 Outputs | ✅ | Unchanged |
| 15, 16, 17 USB audio | ✅ | Unchanged; five ADC pins protected within ratings |
| 18 Idle power | ✅ | 1.2 W typical, 1.68 W worst case |
| 19 USB-C sink, budget | ✅ | Rd on both CC pins; default-power maximum 342 + 136 + 18 = 496 mA. Using the advertised current is correct sink behaviour: thresholds 0.25–0.61 V (default), 0.70–1.16 V (1.5 A), 1.31–2.04 V (3 A) match the Type-C specification, a 56 kΩ A-to-C cable reads as default, and 826 mA is below the 1.5 A offered. Missing debounce, S3 |
| 20 Power bank | ✅ | ≥ 200 mA idle |
| 21 Noise, grounding | ✅ | One switching frequency; chassis bond decided |
| 22, 23, 26, 27, 28 | ✅ | All parts in stock; three thin (C908282 36, ACJS-MHOM 72, TPS7A3901 174) and recorded |
| 30, 31 Enclosure | ✅ | Unchanged from attempt 2; fit-check list F1–F8 |
| Software and tools, deliverables 1–3, "prototype v1" marking, DECISIONS.md format | ✅ | D-050…D-054 complete; all headers carry the version |

## 4. Blocking findings

None.

## 5. Non-blocking findings, by the phase that should handle them

### Schematic phase

| ID | Finding | Reference | Action |
|---|---|---|---|
| S1 | The clamp tolerance stack leaves 20 mV to the pin's absolute maximum and omits the ohmic drop of the collector-base diode. The base resistance of an MMBT3904 is of the order of 10 Ω, i.e. roughly +60 mV at 6 mA, which would put the pin at about 5.0 V nominal and slightly beyond at the tolerance edge. In the other direction the library lists C3113 at **±0.5 %**, half of the ±1 % assumed, which returns about 16 mV | 02 §4, risk A15 | Simulate item 7 with a transistor model that includes base and collector resistance; trim the set-point (regulated sum ≈ 3.18 V instead of 3.22 V by my estimate, at the price of a few microamps at exactly 0 dBFS) or raise the series resistance. Record the grade of the CJ431 actually used |
| S2 | The CJ431 needs ≥ 1 mA cathode current, plus 1 mA for each tracking diode: about 2 mA or more per clamp reference. The budget allows 2.0 mA per rail for LDO ground current, dividers, clamp references and mute bias together, and lists "3 × CJ431" under the +5 V loads although the negative reference must run from the −10 V rail | 02 §8.3, `support/power_budget.py` | Enter the real bias currents and re-run the script. My estimate: up to about 7 mA more at the port in the worst case (margin 42 → about 35 mA); the 496 mA maximum is not affected by loads behind the limiter, but check the +5 V line |
| S3 | Type-C detection is described as following the advertisement "within microseconds". A PD-capable source sends BMC messages on CC (swings between about 0 V and 1.1 V at 300 kHz) after attach; an unfiltered comparator would switch the limiter threshold with every bit | 02 §8.2, D-051, risk A19 | Add a 10–20 ms filter (well inside the 60 ms allowed), hysteresis, a gate pull-down so the high threshold is off by default, series resistance on the CC sense lines, and keep the capacitance on the TPS2553 ILIM pin small. Correct the wording |
| S4 | The 1.5 A / 3 A headphone figures (121 / 91 mW into 32 Ω, 300 / 227 mW into 80 Ω) use the TPS7A39's 200 mA current *limit* as if it were usable output. The rated output is 150 mA per rail; with 33 mA idle that leaves about 58 mA peak per channel, i.e. roughly 54 mW into 32 Ω and 135 mW into 80 Ω. Beyond that the regulator limits, the ±10 V rails sag for every stage (including the recording channels), and the positive rail is not supervised | 02 §6, §8.3, A14, D-041, script | Correct the figures in the documents and the script; decide what happens at the LDO limit (limit headphone peak current, or supervise both regulated rails); check the 22 µH inductor's saturation current at about 0.8 A peak and the OPA1622 dissipation (about 1 W) |
| S5 | Overload and recovery are still paper claims | 02 §10, §15 item 5, risk A14 | Simulation item 5 exactly as specified, at both thresholds |
| S6 | Efficiency 84 % / 78 % and 25 °C supply currents carry the worst-case margin | risk A20 | As handed over in §15 |
| S7 | §8.2, row "USB-C sink", still says Type-C current detection is "not needed", next to the row that adopts it | 02 §8.2 | Delete the stale sentence when the schematic notes are written |
| S8 | Existing open points: PCM1865 register set and differential routing, pot tapers, slide-switch handle direction, LED types, "Standard PCBA only" flags, PCM5102A capacitive load, Neutrik nose insulation | 02 §15 | As listed |

### Firmware phase

| ID | Finding | Action |
|---|---|---|
| FW1 | PIO I²S slave at 48 MHz has about 15 system clocks per bit clock (risk A21) | Verify sampling margin; raise the system clock if needed (budget allows 50 mA) |
| FW2 | bMaxPower = 500 mA; DAC XSMT released only while a playback stream runs; DFU-runtime detach into the ROM bootloader | Implement as specified in 02 §3 |
| FW3 | Driverless operation on Windows with a full-speed 4-in/2-out UAC2 device is the least proven case (risk A1) | Keep the 2-in/2-out alternate setting as fallback; explicit feedback endpoint is mandatory for the Windows driver |

### PCB phase

| ID | Finding | Action |
|---|---|---|
| P1 | OPA1622 can dissipate about 1 W on a strong source | Thermal pad with vias into the ground plane and copper area |
| P2 | TPS2553 ILIM node now carries a switched second resistor | Shortest possible traces, both resistors and the 2N7002 next to the pin |
| P3 | Clamp references are shared by five pins and carry up to 26 mA in a fault | Route them as local supplies with their own decoupling, returns away from the Hi-Z input |
| P4 | `CHASSIS` joins `GND` only along the rear connector edge; Thru sleeve reaches ground through its 10 Ω only | Keep the Thru sleeve pads off the chassis copper |

### Enclosure phase

| ID | Finding | Action |
|---|---|---|
| E1 | Fit-check items F1–F8 are at or near zero margin | Report each measured clearance |
| E2 | Thru jack is insulated: oversize hole and shoulder washers; bare contact rings only at Line L, Line R, Sub and the XLR screws | Take all hole sizes from the part drawings |
| E3 | Mock-up still shows the large toggle nuts; 03 §3 step 1 lists four rear jacks as locating datum although the Thru jack floats in its hole | Corrected by the rebuilt model and text |

### Docs phase

| ID | Finding | Action |
|---|---|---|
| D1 | Headphone power depends on the source | Test plan carries the default-power column (typical and worst case) and the corrected 1.5 A / 3 A column (S4), plus idle current, converter efficiency and the overload cycle |
| D2 | Deviations the user must know: 48 kHz only, USB unconfigured/suspend current, firmware recovery needs the case opened once in the worst case, rear plug bodies ≤ 16 mm | State them in the user-facing documents and in the risks |
| D3 | A non-compliant cable or source with a wrong Rp can make the unit draw up to 826 mA from a port that cannot supply it | Keep in the risks; mention in the assembly/test guide |

### Orchestrator

- Empty read-only dotfiles (`.bashrc`, `.gitconfig`, `.mcp.json`, `.zshrc`, `.gitmodules` and others) are still untracked in the project root; `git add -A` would commit them.

## 6. Verified and found correct in revision 3

- B5: no junction of the clamp is stressed beyond 10 % of its rating; both reference polarities can handle the fault current direction.
- Default-power port maximum 496 mA and worst-case idle 374 mA reproduce from the script and are consistent across the architecture document, block diagram, assumptions and decisions.
- Tolerance stack of the negative raw rail is arithmetically consistent (11.02 … 11.41 V; headroom ≥ 0.87 V; threshold 0.55 … 0.65 V).
- Type-C thresholds and the right to draw the advertised current are correct; legacy and default ports are unaffected.
- CJ431 C3113 is a Basic part with ample stock and a better tolerance grade than assumed.
- Meter thresholds lie inside the comparator input range at the lowest supply.
- Comparator count (12 = six LM393) matches the CSV.

VERDICT: PASS
