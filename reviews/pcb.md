# bass-(inter)face · prototype v1 — Review of phase `pcb`, attempt 2

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) |
| Reviewed | `hardware/bass-interface.kicad_pcb` (KiCad 10.0.8, file of 2026-11-22 23:53, md5 `42979132…`), `.kicad_pro`, `.kicad_dru`, `hardware/splitplane_report.md`, `hardware/panel_positions.json`, `hardware/bass-interface.step`, `docs/05_layout_notes.md` (§4, §6, §8, §13, §14), `DECISIONS.md` C-114 … C-118, `docs/11_risks.md` L1–L8, `hardware/layout/README.md`, `checks.py` |
| Date | 2026-11-23 |
| Reviewer | independent reviewer subagent; only this file and `out/drc.json` / `out/erc.json` were written |
| Previous attempt | attempt 1, 2026-11-21: VERDICT FAIL (majors M1–M3, minors N1–N13); record in section 5 |

## 1. What I ran and measured myself

All measurements were made with my own scripts (pcbnew, shapely) on a scratch copy of the board. The project board has the same checksum before and after the review.

| Check | Result |
|---|---|
| `.venv/bin/python scripts/phase.py check pcb` | 13/13 passed |
| `.venv/bin/python scripts/phase.py check schematic` | 206/206 passed |
| Gate DRC (`--severity-error --schematic-parity --refill-zones`) | 0 violations, 0 unconnected, 0 parity issues |
| DRC at all severities | 33 warnings: 19 silkscreen at the board edge, 8 silkscreen over pads, 6 silkscreen overlaps. No copper, hole, clearance, courtyard, dangling-track or dangling-via item. No exclusions in the project file |
| ERC, error level and all severities | 0 violations |
| `git diff HEAD` for `scripts/`, `sim/limits.json`, `SPEC.md`, `state/`, `tools/` | no change. `support/power_budget.py`: two comment / label lines only (N12). `sim/inrush.cir`: the bead values of attempt 1 only |
| Rule severities in `.kicad_pro` against HEAD | none changed. Rule values changed only towards stricter (clearance 0.127 → 0.15, hole clearance 0.2 → 0.25, edge 0.25 → 0.3, via 0.5 → 0.6 mm, text line 0.12 → 0.15 mm) |
| kicad-splitplane 0.6.0, command line, scratch copies, `--rules --keepouts --edge 1.0 --json` | default resolution: exit 0, `ok: true`, no warnings, 7 keep-outs, areas identical to the report to the digit. Other resolutions: section 4 |
| `hardware/layout/checks.py` (read first, then run) | all pass; every figure it prints was also measured independently |
| JLCPCB public capability page | read on 2026-11-23 (values in section 3) |
| Torex XC6206 data sheet, Raspberry Pi "Hardware design with RP2040" (public PDFs) | read for the regulator and decoupling questions (section 6, A2-1, N1) |

Measured on the board: outline 100.0 × 100.0 mm; 411 footprints (408 + 3 fiducials), all on F.Cu; 943 vias, all 0.6 / 0.3 mm; 6620 track segments, widths 0.15 … 1.0 mm, F.Cu and B.Cu only; In1.Cu one GND zone (8758.5 mm² plus four slivers at J901), no track; In2.Cu six zones, one piece each, 7 no-fill rule areas, no track.

## 2. Requirements

| Req | Result | Evidence |
|---|---|---|
| 24 one board ≤ 100 × 100 mm, 4 layers, all parts on top, one uninterrupted ground layer | ✅ | measured as above. In1.Cu: one net, no track, no rule area. It is not cut by via clearance rows: eroded for necks up to 0.5 mm, no region larger than 5 mm² separates from the plane; the longest opening made by vias alone is 2.7 mm (three vias); section 3 |
| 25 split power plane made with kicad-splitplane, every warning fixed | ✅ | clean at the tool's default resolution, reproduced by me; the results at other resolutions are recorded truthfully; no supply via sits behind a narrow passage in the stored copper (section 4) |
| 26 Economic PCBA, one side, Extended ≤ 15, through-hole stated | ✅ | all parts on top; SMD Extended types counted from `bom_schematic.csv`: 11, unchanged; 19 through-hole parts hand-soldered |
| 27 lead-free HASL | ✅ | stack-up and finish in the board file unchanged |
| 28 JLCPCB rules, standard stack-up, 90 Ω pair | ✅ | JLC04161H-7628 unchanged. Pair: 0.25 mm tracks at x = 86.8 / 87.2 (gap 0.15 mm), straight from y = 14.2 to 22.3 on F.Cu, D+ without a via, In1.Cu unbroken under the coupled section. Calculator value is a recorded one (AP6): pre-order list |
| 21 noise, separation, grounding | ✅ | RP2040 pad: nine ground vias (M1). MCLK and BCK on F.Cu over unbroken ground, 0.00 mm of them over any opening of In1.Cu (M3). Hi-Z nets: F.Cu only, no via; boost switch node 73 mm, BCK 30 mm, MCLK 34 mm away. Remaining weaknesses are minor: N1, A2-1, A2-3 |
| 19, 33 VBUS protection, ESD parts, EMC measures in the layout | ✅ | VBUS path 1.0 mm, all five VBUS vias carry copper on both layers; series resistors (33 Ω) on MCLK, BCK, LRCK and data; clocks referenced to ground; ESD parts and chassis bonds unchanged from attempt 1 |
| 22, 23 jacks and pots solid on the board | ✅ | footprints unchanged except J901 (pads 1.05 mm, holes 0.65 mm, ring 0.20 mm, 0.22 mm between pads) |
| 30, 31 fits the box and the panels | ✅ (on assumptions) | no pad and no track or via copper in x < 2.0 or x > 98.0 (nearest pad 2.03 mm, nearest copper 2.00 mm: N10); only the courtyards of J101, J401, J503 reach into the strips. `panel_positions.json` agrees with the board for all eleven panel parts (recomputed from the footprint positions). STEP file written after the board, contains the panel parts. Box unverified (A41): pre-order list |
| Version marking | ✅ | F.SilkS "bass-(inter)face · prototype v1 · 2026-11-21", 1.3 mm, in a strip with no silkscreen conflict; B.SilkS "bass-(inter)face · prototype v1" 3.0 mm; title block revision "prototype v1" |
| 15–17 firmware pin map | ✅ | RP2040 pin 2 / 3 UART TX / RX (GPIO0 / 1), 13 BCK (GPIO10), 14 LRCK (11), 15 / 16 capture data (12 / 13), 17 DAC data (14), 18 XSMT (15), 32 MCLK (21), 31 to R633 only, 46 / 47 USB: unchanged |
| Cost | ✅ | attempt 2 adds one net tie (copper only) and changes one footprint; no part type, no surcharge item; CHF 57.6 (C-113) stands |
| Workflow rules | ✅ | no script, limit or SPEC edited; no rule loosened; the statements of `05` that were wrong in attempt 1 are corrected, the open points are listed in `05` §13. Remaining inaccuracies: A2-2 |

## 3. JLCPCB manufacturability

| Quantity | JLCPCB (public page, 2026-11-23) | Board (measured) | |
|---|---|---|---|
| Track / space | 0.09 / 0.09 mm | ≥ 0.15 / 0.15 mm | ✅ |
| Via | 0.15 / 0.25 mm minimum, 0.2 mm hole preferred | 0.3 / 0.6 mm, one size | ✅ |
| Via hole to via hole | 0.2 mm | smallest centre distance 0.80 mm (one GND pair), i.e. 0.50 mm between holes; 90 pairs below 1.05 mm, 16 below 0.9 mm, none below 0.8 mm | ✅ |
| Via pads of different nets | spacing 0.09 mm | closest 0.806 mm centre to centre: 0.206 mm copper to copper (rule 0.15 mm) | ✅ |
| Pad hole to hole | 0.45 mm | via to shell slot of J701 ≥ 0.46 mm (same net, pessimistic figure); J901 0.62 mm | ✅ |
| Annular ring of plated holes | 0.20 mm recommended, 0.15 mm minimum | 0.20 mm (J901, USB shell), larger elsewhere | ✅ |
| Inner copper to via hole | 0.2 mm | 0.30 mm | ✅ |
| Copper web between clearance holes in the planes | 0.09 mm | ≥ 0.2 mm (zone minimum width; narrower webs are not filled) | ✅ |
| Copper to routed edge | 0.2 mm | ≥ 0.4 mm outer, 0.5 / 1.0 mm inner | ✅ |
| Legend | 0.15 mm line, 1.0 mm high | 0.15 mm line; 97 designators 1.0 mm, 45 at 0.8 mm | minor, N8 |
| Vias in SMD pads | – | only the nine in the RP2040 ground pad | ✅ |

**Via clearance holes in the planes (asked for).** Vias 0.8 … 1.05 mm apart merge their clearance holes (0.9 mm each), so the web between them is missing. In1.Cu: 62 openings contain two or more vias, 5 contain three or four; the longest is 2.7 mm at (57–60, 80–82), next 2.5 mm at (82–84, 41–42) and (72–74, 49–51). All openings longer than 3 mm belong to through-hole parts (J901 9.1 mm, line jacks 6.3 mm, slide switch 5.9 mm, pots 3.5 … 4.5 mm). In2.Cu: longest via opening 4.3 mm, the 3 × 3 ground via field under the RP2040 in the +3V3 area; all others ≤ 3.5 mm. No region of either layer is cut off. `MCU_MCLK`, `I2S_MCLK`, `I2S_BCK`, the QSPI lines, D+ and XIN cross no opening of In1.Cu at all; D− crosses 0.85 mm at its drawn via pair.

**The four In1.Cu slivers** (0.34 … 0.49 mm², x 55.7 … 60.3, y 92.3 … 93.5) lie between the two pin rows of J901, inside the 9.1 × 3.8 mm opening the fourteen header pins make. They are ground copper at the header's ground pins that does not reach the plane on this layer; the pins reach ground through the outer fills (0 unconnected items). Harmless, manufacturable (≥ 0.2 mm wide).

## 4. The split plane: a real weakness or discretisation?

My runs of the tool on scratch copies of the delivered board:

| `--res` | Exit | Result | Where the neck is (tool's own check, `necks.py` read first) |
|---|---:|---|---|
| **default (0.5)** | **0** | **`ok: true`, no warnings** | – |
| 0.55 / 0.45 / 0.4 | 1 | +3V3A neck | three pockets of 1.3 … 3.0 mm² at (80.5, 62.0 / 64.2 / 66.8), between pins of the DIP-8 U401; **no +3V3A via in or within 1 mm of any of them** |
| 0.6 | 1 | −7V8 neck | one pocket of 2.5 mm² at (34.8, 87.0), between signal vias beside the Gain pot; no −7V8 via |
| 0.3 | 1 | +8V2 neck | a lobe of 64 mm² at (38, 94) between the Gain and Mix pots; no +8V2 via |
| 0.25 (not in the report) | 1 | +3V3 and +5VA necks | 1.0 mm² at (86.6, 66.7) between U401 pins; 5.1 mm² at (62.3, 57.5) between LRCK / ground vias; no own via in either |
| 0.65, 0.7 (not in the report) | 0 | `ok: true`, no warnings | – |
| 0.35 (not in the report) | 1 | shapely `TopologyException`, no result | – |

Two things follow. First, **each resolution produces a different partition**: the pockets at 0.55 … 0.25 are in zone outlines that were never written to the board (for example +3V3A reaching between the pins of U401, which the delivered +3V3A outline does not do). Second, every one of them is copper without a supply via, a dead-end lobe, not a passage between a source and a load.

**The delivered copper, measured on the fill as KiCad stores it** (signal-via clearance holes included; 70 seeds, all vias): each of the six zones is one piece. Opened for necks below 1.0, 0.8, 0.6, 0.5, 0.4 and 0.3 mm, **all 70 supply vias stay on the main piece of their zone at every width**. Only two seedless lobes hang on passages between 0.8 and 1.0 mm: 1.5 mm² of +3V3A at (64.2, 70.9) and 3.8 mm² of +5V at (66.2, 28.4). No supply pin is fed through a narrow passage. Highest zone currents are about 0.5 A (+5V) and 0.1 A (+3V3); the narrowest path to any via is wider than 1.0 mm.

Verdict on M2: harmless discretisation pockets; clean at the default; the other results are recorded in the report and in C-117 without embellishment. Closed. (Note A2-5 for the three resolutions the report does not list.)

## 5. Findings of attempt 1 and what became of them

| No. | Attempt 1 | Attempt 2, as measured | Status |
|---|---|---|---|
| **M1** | RP2040 ground pad without a via | nine GND vias inside pad 57 (x 84.7 / 85.8 / 86.9, y 34.9 / 36.0 / 37.1) | **closed** |
| **M2** | split clean only at `res=0.55`, record wrong | section 4 | **closed** |
| **M3** | MCLK / BCK on B.Cu across plane gaps | `MCU_MCLK` 14.1 mm, `I2S_MCLK` 54.2 mm, `I2S_BCK` 73.4 mm: F.Cu only, no via, over unbroken ground. What remains is judged in section 6 | **closed; remainder minor (A2-3, A2-4)** |
| N1 | bypass capacitors not at the pins | not moved; `05` now states the distances. Judged in section 6: stays minor, +1V1 see A2-1 | open, minor |
| N2 | C621 8.3 mm from the PCM5102A | 3.4 mm; `DAC_CAPP` on F.Cu without a via | closed |
| N3 | one working VBUS via per pad pair | five VBUS vias, each with 1.0 mm copper on both layers | closed |
| N4 | dead stubs, dangling via | no dangling item in the DRC at warning level | closed |
| N5 | Q102 reference shared with U301 | `-7V8_C`: NT706 → Q102 only, 81 mm of 0.3 mm track, carries leakage current only; ERC and parity clean | closed |
| N6 | B.Cu tracks beside the Hi-Z through-hole pads | nearest foreign B.Cu track 2.07 mm (`LED2_K` at the tip pad), 2.4 mm at C102 | closed |
| N7 | meandering nets | mixed, judged in section 6 | open, minor |
| N8 | designators 0.8 mm / 0.12 mm | all lines 0.15 mm; 45 designators still 0.8 mm high | open, minor |
| N9 | J901 ring 0.175 mm | 0.20 mm | closed |
| N10 | `LDLY_Q` on the slot line | unchanged: copper edge exactly 2.00 mm from the left edge on B.Cu; `HPS_B`, `VOL_R`, ground within 2.4 mm | open, minor (depends on the box, A41) |
| N11 | boost loop could be tighter | unchanged | open, minor |
| N12 | `power_budget.py` label | updated, figures unchanged | closed |
| N13 | 11 mm knobs must exist | enclosure phase | handed on |
| §7.3 | DIN-327 flange against the board | not re-verified; stated openly in `05` §10.2 | pre-order list |

## 6. Judgement of what was left open

**I²S (M3 remainder).** Every clock and data line has its 33 Ω series resistor at the source (R623 … R626, R612, R613); the firmware does not raise the RP2040's drive strength or slew rate, so edges are a few nanoseconds.
- `MCU_BCK`, 4.1 mm on B.Cu over the +3V3 area (the driver's own supply, bypassed to ground within 3 … 5 mm), no second area. Harmless.
- `I2S_LRCK`, 27.5 mm on B.Cu: 18.2 mm over +3V3A, 5.3 mm over +5VA, one gap crossing; nearest ground via 1.3 … 2.2 mm from each layer change. One edge every 10.4 µs, synchronous with the sample clock: what it injects between the two converter supplies falls on the sampling frequency and its multiples, not in the audio band; its spectrum at 30 MHz and above is three orders of magnitude below that of MCLK. Minor.
- Data lines (≤ 1.5 MHz) each over one area, `ADC1_DO` / `ADC2_DO` over two. Minor.
- EMC [33]: the two lines that matter above 30 MHz are on F.Cu 0.21 mm over solid ground, inside an aluminium box with copper-backed panels. Nothing here stands against the class B target; the measurement is the pre-compliance plan's job.

**Neighbours of the 73 mm BCK route (asked for).** On F.Cu within 0.5 mm: `+3V3_AD` 15.6 mm (ADC logic supply), `I2S_MCLK` 12.7 mm at 0.2 mm, `ADC2_R` 4.5 mm at 0.37 mm, `ADC1_VREF` 3.1 mm at 0.2 mm (and 0.2 mm past pin 1 of U601, 0.25 mm past pin 1 of U602), `ADC2_L` 1.0 mm, `ADC2_VREF` 1.1 mm. Estimate: mutual capacitance of these runs is of the order of 0.02 … 0.05 pF. Against 10 µF + 100 nF on each VREF pin that is nanovolts. `ADC2_R` / `ADC2_L` are the converter pins behind 2.2 µF from the anti-alias node, low impedance at 3 MHz: tens of microvolts at 64 fs, which is the modulator's own clock and aliases to DC. BCK ↔ MCLK: about 1 % (40 mV) of crosstalk between two synchronous clocks. None of this is a functional risk; it is not how one would draw it: note A2-3 with a test.

**Regulator input capacitors (N1).**
- U702 (XC6206, +3V3): input pin on the +5V plane area through a via 0.7 mm from the pin; nearest +5V capacitor 17.6 mm (1 µF), 10 µF at 22.6 mm, all through the plane: a few nanohenries. Output capacitor C706 at 2.1 mm. Torex states the XC6206 is stable without external capacitors and asks for an input capacitor only where the input wiring is long. Harmless.
- U703 (XC6206, +3V3A): input fed through R705 (2.2 Ω) with C707 (100 µF) on the regulator side; routed path C707 → pin 3 is 24.5 mm of 0.4 mm track with one via pair (about 10 nH, 30 mΩ). Output 100 nF + 10 µF at 2.1 mm. Harmless for the same reason; costs a little high-frequency rejection of the RC filter, which the output capacitors and the PCM5102A's own regulators cover.
- U705 (78L05): input capacitor 6.3 mm of track, output 100 nF at 2.1 mm and 10 µF at 4.0 mm. Meets the data sheet.
- Analog ICs at 6 … 7 mm (U101 +8V2, U601, PCM5102A AVDD, flash): each pin has its plane via within 0.8 … 2 mm (PCM5102A pin 8: 4.3 mm); the capacitor is reached through the plane. Works; test plan measures the ripple.

**Long supply nets (N7).** Measured, all at one width per net:
- `VRAW_P`: 276 mm of **0.5 mm** track (the notes say 0.4 mm), 31 vias. Longest series path from the filter (FB702, C717 at 11 mm, C716 at 35 mm) to Q702 169 mm = 0.17 Ω, to the headphone supply resistors 150 mm. At 150 mA that is 25 mV on a raw rail ahead of a capacitance multiplier and of 100 Ω series resistors: no effect on headroom or noise. As an aggressor it stays 16 mm from the Hi-Z copper.
- `-7V8_B`: 255 mm of 0.4 mm; path to U301 171 mm = 0.21 Ω at about 10 mA, U301 has 100 nF at 2.7 mm and 10 µF at 4.6 mm. Millivolts against an op-amp's supply rejection. Harmless.
- `LED1_K` 249 mm of 0.2 mm (0.6 Ω at a few mA), 17 mm from the Hi-Z copper, 4.3 mm from `MCU_MCLK` at the nearest point. `LED4_K` is now 20 mm or more from MCLK and from D−. Harmless; the meter-into-monitor crosstalk test of L6 covers it.

None of these is more than minor.

## 7. Findings

**Blockers: none. Majors: none.**

Minor notes (N numbers are those of attempt 1 still open; A2 are new):

| No. | Owner | Note and fix |
|---|---|---|
| A2-1 | pcb (hand fix before ordering, recommended), docs | **RP2040 +1V1: the routed distances are longer than the straight-line 5.9 … 6.4 mm in `05` §4.** Along the track: VREG_VOUT (pin 45) → C641 (1 µF) **11.4 mm**, pin 50 → C642 11.4 mm, **pin 23 → nearest capacitor 22.3 mm**, all 0.2 mm wide (net: 39.7 mm, 4 vias; attempt 1 had 70 mm and 10 vias). Raspberry Pi's design guide asks for the 1 µF "close to" VREG_VOUT and 100 nF at the DVDD pins. 11 mm adds about 5 nH and 28 mΩ: inside what a 1 µF ceramic regulator output tolerates, and the three DVDD pins are joined on the die, so I expect it to work; it is the weakest spot of the digital corner and bears on the MCLK jitter risk (P2). Fix: when the board is opened in KiCad (L5), move C641 to pin 45 and C643 to pin 23, or widen the net to 0.4 mm. Test plan: +1V1 ripple at the capacitors, USB enumeration over 100 cold starts. Correct the figures in `05` §4 |
| A2-2 | pcb / docs | Statements that do not match the board, none with a consequence: `05` §8 gives `VRAW_P` as 0.4 mm (it is 0.5 mm, 0.27 Ω in total); 142 designators are visible on F.SilkS, not 150 (plus 8 function labels on test points); the silkscreen date is 2026-11-21 for a board of 2026-11-22; **`05` §3.2 / §3.4 and risk L2 still say a different slot depth is handled by changing `JACK_IN_X` / `JACK_HP_X` and re-running `run.sh`. Since C-118 the scripts no longer reproduce the board and two full re-runs did not converge: a change of the box dimensions now means manual re-layout.** Say so in `05` §3.4 and in L1 / L2 |
| A2-3 | pcb, docs | Clock and data lines beside converter analog pins: `I2S_BCK` 0.2 mm from `ADC1_VREF` over 3.1 mm and 0.37 mm from `ADC2_R` over 4.5 mm (F.Cu); `ADC1_DO` (ahead of its series resistor) 0.27 mm beside `ADC1_R` over 6.6 mm on B.Cu. Estimated harmless (section 6). Test plan: capture all four channels with shorted inputs and look for idle tones and for a noise floor that changes with the signal on the other converter. Hand fix if the board is touched: 0.5 mm spacing or a ground track between them |
| A2-4 | – | `I2S_LRCK` crosses the +3V3A / +5VA gap on B.Cu and no ground via was added at the I²S layer changes (nearest 0.9 … 4.2 mm). Acceptable at 48 kHz (section 6); a ground via beside each of the six LRCK vias is the cheap improvement |
| A2-5 | pcb | The report lists five other resolutions; I also get 0.25 (two necks), 0.35 (the tool stops with a shapely `TopologyException`), 0.65 and 0.7 (clean). The report's sentence "no resolution … stops with an exception" holds for the values it lists only. Add these lines when the report is next touched |
| A2-6 | docs | Silkscreen: 142 of 408 designators; the through-hole parts C102 and SW501 have none (both unique on the board; SW501's outline is drawn). Eight outline segments or texts lie over pads (pot outlines over J901 pins, SW501 outline over C511, "REAR" / "FRONT" on B.SilkS over two pins); JLCPCB removes legend from pads, so this costs a few clipped lines only. The assembly drawing from F.Fab is a required deliverable of the docs phase |
| A2-7 | – | On F.Cu `LED3_K` passes 0.97 mm and `LED5_K` 0.90 mm from Hi-Z pads (J101 tip, R101), slightly inside the 1.0 mm rule of `05` §5. Slow, filtered lines; no effect expected |
| N1 | pcb | Bypass capacitors 6 … 7 mm from U101 pin 4, U601 pins 3 / 4, PCM5102A pin 8, flash pin 8; regulator inputs 6 … 25 mm. Works through the plane (section 6). First candidates for a hand correction |
| N7 | pcb | `VRAW_P`, `-7V8_B`, `LED1_K`, `+5V_L`, `VOL_R` wander 200 … 276 mm. Electrically harmless (section 6) |
| N8 | pcb | 45 designators 0.8 mm high, below JLCPCB's stated 1.0 mm: may print poorly, no function affected |
| N10 | pcb | `LDLY_Q` copper ends exactly on the 2.00 mm strip line (B.Cu, left edge). Matters only if the verified slot is deeper than 2.0 mm, and then the board changes anyway |
| N11 | pcb | Boost loop about 5 × 4.5 mm, unchanged; acceptable at 0.7 A peak |

## 8. Must check before ordering (user, on real parts or in the GUI)

1. The box: slot width, slot depth, height (A41, L1). **A different box now means manual re-layout, not a script run (A2-2).**
2. 1:1 print with the parts: PJ-611C handedness, DIN-327 pins and locks, NMJ6HCD2, one RK09L, header J901 between the pots (`05` §10.6).
3. DIN-327 flange against the board edge: does the lower edge of the flange stay at or above the board's top face (`05` §10.2)? If not, the rear edge needs a notch and the copper there must be checked.
4. Pot terminal 1 = counter-clockwise end, with an ohmmeter.
5. Header J901 row order and mating depth against J902 (AP3); slide-switch lever (AP5).
6. JLCPCB impedance calculator for 0.25 / 0.15 mm on JLC04161H-7628 in the browser (AP6).
7. Open the board once in KiCad (L5). While there, recommended: C641 to RP2040 pin 45 and C643 to pin 23 (A2-1); optional: N1, A2-3, A2-4.
8. Knobs of 11 mm for 6 mm shafts exist at the chosen source (N13).

## 9. For the later phases

| Phase | Item |
|---|---|
| jlcpcb | X601, R629, R633 carry the DNP attribute but **not** "exclude from position files" / "exclude from BOM" (measured): export with DNP parts excluded and check that all three are absent from BOM and CPL (FO-2). Net ties NT701–NT706, test pads and fiducials must not appear as parts |
| jlcpcb | Check the Gerbers: In1.Cu and In2.Cu as filled (six areas, 0.15 mm gaps), tented vias, the nine vias in the RP2040 pad; drill file one via size 0.3 mm |
| jlcpcb | USB receptacle overhangs the edge by 1.3 mm: order note (L7). 0.4 mm QFN on lead-free HASL (P6). Main board solder mask colour as in the board file |
| jlcpcb | Both pot types and the polyfuse: stock and data sheet (N-10, N-11); RK09L1220A1B centre detent yes / no |
| jlcpcb | Cost: unchanged from C-113 (CHF 57.6, 11 Extended types); confirm with the real quote |
| enclosure | Panel positions from `hardware/panel_positions.json` (verified against the board). Rear, seen from the rear: USB-C 16.0, LINE R 37.0, LINE L 54.0, ground lift 69.0, XLR 88.0. Front: 14.35, 32.95, 49.1, header 59.575, 70.05, 91.65 |
| enclosure | J902 against J901: pin 1 / 2 at panel x = 63.385 seen from the front, odd row on top; 0.68 mm to each pot body |
| enclosure | DIN-327 flange and fixing screws (item 3 of section 8); knob diameters 11 / 11 / 17 mm (N13); `LDLY_Q` at 2.00 mm if the slot is deeper than assumed |
| docs | Assembly drawing from F.Fab with all 408 designators (A2-6); "header before pots"; C102 and SW501 named in the assembly guide |
| docs | Test plan: +1V1 ripple and repeated cold starts (A2-1); supply ripple at U101 pin 4, U601 pin 3 and the inputs of U702 / U703 (N1); idle tones and inter-converter crosstalk with shorted inputs (A2-3); meter-into-monitor crosstalk (L6); sample-rate accuracy (crystal load) |
| docs | Risks: correct L1 / L2 and `05` §3.2 / §3.4 (no script re-run, A2-2); add A2-1; compliance text hold 1.5 A / trip 3 A |

## 10. Answers to the coordinator's points

1. M1: nine ground vias in the pad, confirmed.
2. M2: default clean and reproduced; every neck at the other resolutions located; all are seedless pockets of other partitions; on the stored copper no supply via is behind a passage narrower than 1.0 mm. Acceptable.
3. M3: the three clock nets are on F.Cu without vias over unbroken ground. What remains (LRCK gap crossing, 4 mm of `MCU_BCK`, data lines, BCK beside VREF and ADC inputs) is minor for this system.
4. Minors: N2, N3, N4, N5, N6, N9, N12 closed as claimed. N1, N7, N10, N11 open and still minor; regulators stable by their data sheets; +1V1 is the weakest item (A2-1), recommended hand fix.
5. Via spacing: 0.50 mm hole to hole at worst against JLCPCB's 0.2 mm; planes not cut; four In1.Cu slivers are ground copper between the header pins.
6. Silkscreen: 142 designators, version line present on both sides; all 33 warnings are legend items.
7. Regressions: gate DRC, ERC, pin map, top-side placement, slot strips, panel positions, STEP, DNP attributes, USB pair, Hi-Z area, cost and Extended count: unchanged or better. No edit to `scripts/`, `sim/limits.json`, `SPEC.md`.

VERDICT: PASS
