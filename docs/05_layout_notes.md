# bass-(inter)face · prototype v1 — PCB layout notes

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | 05 – Layout notes of the main board (SPEC 21–28, 30, 31, 33; deliverable 5) |
| Phase / date | pcb · 2026-11-22, attempt 2 (after `reviews/pcb.md`; what changed is in §14) |
| Board | `hardware/bass-interface.kicad_pcb` (KiCad 10.0.8), rules in `hardware/bass-interface.kicad_pro` and `.kicad_dru` |
| Replaces | the layout notes of the premium board (`git show premium-v1:docs/05_layout_notes.md`); nothing of that board is left in `hardware/` |

Numbers in square brackets are SPEC requirement numbers. Coordinates are **board coordinates** unless stated: x from the left board edge seen from the front, y from the rear edge (0) to the front edge (100), in mm; KiCad coordinates = board + (100, 40). Decisions C-101 … C-118 are in `DECISIONS.md`.

## 1. Result in one table

| | |
|---|---|
| Outline | **100.0 × 100.0 mm**, 1.6 mm, corners R 0.5 mm; one board, **all 408 footprints and 3 fiducials on the top side** [24, 26] |
| Layers | F.Cu signal + ground fill / **In1.Cu one ground zone over the whole board, no track, no other net** / **In2.Cu six supply areas written by kicad-splitplane** / B.Cu signal + ground fill [24, 25] |
| Stack-up | JLCPCB JLC04161H-7628, lead-free HASL [27, 28] |
| USB pair | 0.25 mm tracks, 0.15 mm gap on F.Cu over In1.Cu: 90 Ω [28] |
| Tracks / vias | 6620 track segments, 7.4 m (F.Cu 3.8 m, B.Cu 3.6 m); 943 vias 0.6 / 0.3 mm, of them 193 ground vias and 70 supply vias to In2.Cu |
| Split plane | kicad-splitplane 0.6.0 through its MCP server, **at the tool's default resolution**: +5V, +3V3, +3V3A, +5VA, +8V2, −7V8, **one connected zone each, `ok: true`, no warnings, `EXIT_CODE: 0`** |
| DRC | `kicad-cli pcb drc --severity-error --schematic-parity`: **0 violations, 0 unconnected items, 0 parity issues**, with `--refill-zones` and on the fills as stored. At warning level 33, all of them silkscreen (§13); no copper item |
| Layout checks | `hardware/layout/checks.py`: nine ground vias in the RP2040 pad, MCLK / BCK on F.Cu only, every VBUS via used on both layers, nothing in the slot strips: all pass |
| Check | `.venv/bin/python scripts/phase.py check pcb`: 13/13 |

## 2. Stack-up, design rules, USB impedance [27, 28]

JLCPCB standard stack-up **JLC04161H-7628** (no surcharge), written into the board file:

| Layer | Thickness | Material | Use |
|---|---|---|---|
| F.Cu | 0.035 mm (1 oz) | | parts, signals, ground fill |
| prepreg | 0.2104 mm | 7628, εr 4.4 | |
| In1.Cu | 0.0152 mm (0.5 oz) | | ground plane |
| core | 1.065 mm | FR-4, εr 4.6 | |
| In2.Cu | 0.0152 mm (0.5 oz) | | split power plane |
| prepreg | 0.2104 mm | 7628 | |
| B.Cu | 0.035 mm (1 oz) | | signals, ground fill |

Finish lead-free HASL: the finest pitch is the RP2040's 0.4 mm QFN, which JLCPCB assembles on HASL; no part needs ENIG [27].

**Design rules against JLCPCB's 4-layer capabilities** (capabilities as recorded on 2026-11-18, AP6; set in the project file and in `bass-interface.kicad_dru`):

| Quantity | JLCPCB limit | Rule on this board | Used |
|---|---|---|---|
| Track width / spacing | 0.09 / 0.09 mm | 0.15 / 0.15 mm | 0.2 mm signals (0.15 mm only where the search needed its last resort, see §8), 0.25 mm audio and USB, 0.3–0.5 mm supplies, 1.0 mm VBUS path; spacing 0.2 mm wherever there was room |
| Via drill / pad | 0.2 / 0.45 mm (0.3 / 0.6 mm without surcharge) | 0.3 / 0.6 mm, the only via | 0.3 / 0.6 mm, tented |
| Annular ring of plated holes | 0.13 mm | 0.15 mm | 0.20 mm at the 1.27 mm header (project footprint with 1.05 mm pads, review N9) and at the USB shell pads; smallest ring on the board 0.20 mm (`measure.py`) |
| Hole to hole | 0.25 mm | 0.25 mm | |
| Copper to board edge | 0.2 mm | 0.3 mm | ≥ 0.4 mm front / rear, 2.0 mm at the slot edges (outer layers), inner planes 0.5 / 1.0 mm |
| Legend | 0.15 mm line, 1.0 mm high | 0.15 mm line / 0.8 mm high | designators 1.0 mm / 0.15 mm where they fit (102), 0.8 mm / 0.15 mm elsewhere (48, below JLCPCB's stated height); product line 1.3 mm |
| Tracks on In1.Cu / In2.Cu | – | forbidden by custom rule | none |

**90 Ω pair.** JLCPCB's impedance calculator, model "edge-coupled coated microstrip", F.Cu over In1.Cu, JLC04161H-7628, target 90 Ω: gap 0.15 mm → width **0.2474 mm → 0.25 mm used** (value recorded on 2026-11-18 for this same stack-up in the premium layout notes; the calculator's client talks to a vendor interface and was not run again, C-108, AP6). Cross-check with the closed-form microstrip formulas (h = 0.2104 mm, t = 0.035 mm, εr = 4.4): single-ended 60.6 Ω, differential 2 · 60.6 · (1 − 0.48 · e^(−0.96 · 0.15 / 0.2104)) = **92 Ω**. The pair is a custom rule (`USB90`: 0.2 … 0.3 mm, optimum 0.25 mm).

Geometry on the board (drawn by `plan.py`, not searched): from the ESD array U701 the pair runs straight on F.Cu at x = 86.8 (D+) and 87.2 (D−) from y = 14.2 to y = 22.7 (8.5 mm coupled) to the series resistors R621 / R622, in a corridor kept free of parts; from the resistors 0.2 mm tracks at 0.4 mm pitch go on to RP2040 pins 47 / 46 (7.5 mm). In1.Cu is unbroken under all of it. The four D pads of the receptacle are joined behind the pads: the two D+ pads on F.Cu, the inner D− pad (A7) through one via pair on B.Cu, because the metal shell allows no copper in front of the pads. The bus is full speed (12 Mbit/s); none of these stubs matters electrically, the pair is 90 Ω because [28] asks for it.

## 3. Outline, panel parts, what sets the size [22, 23, 24, 30, 31, Phil. Compact]

### 3.1 Final dimensions and their limits

**100.0 × 100.0 mm, the largest board the SPEC allows, and it cannot be smaller with this box:**

- **Width 100.0 mm** = the assumed slot width of the box (A41). It is also what the front panel needs: two jacks (18.2 mm bodies), three pots (10.7 mm bodies) and the 2 × 7 header (8.9 mm) in one row are 77.5 mm of parts, 2 × 2 mm slot strips, and 18.5 mm of gaps between them.
- **Depth 100.0 mm** = the length of the shortest profile sold; the board carries connectors on both ends that must reach both panels, so it is exactly as long as the profile. Electrically about 80 mm would do (the parts cover 67 % of the area available between the connectors).
- A smaller board needs a smaller box; none that is 100 mm long or shorter and at least 45 mm high was found (`03` §2).

### 3.2 Front edge (y = 100.0 = inner face of the front panel)

| Part | Board x | Panel x | Axis above board | Remarks |
|---|---:|---:|---:|---|
| J101 bass input, Neutrik NMJ6HCD2 | 11.35 | 14.35 | 7.5 | body shoulder on the panel face; pin rows at x = 3.24 and 19.47 |
| RV101 Gain, RK09L | 29.95 | 32.95 | 6.5 | mounting surface on the panel face, pins at y = 95.0 / 92.5, legs at y = 89.2 |
| RV301 Mix, RK09L | 46.10 | 49.10 | 6.5 | |
| J901 header 2 × 7, 1.27 mm | 56.575 | 59.575 | 1.9 | body face y = 95.0, pin tips y = 99.0; 0.68 mm to each pot body |
| RV302 Volume, RK09L | 67.05 | 70.05 | 6.5 | |
| J401 headphones, NMJ6HCD2 | 88.65 | 91.65 | 7.5 | |

**The front jacks stand 1.85 mm further in than in the concept (C-104, closes N-17 without an exception).** The outer pin row of the NMJ6HCD2 is 8.1 mm from its axis: with the axis 9.5 mm from the edge the soldered pins would stand 1.4 mm from the board edge and the body 0.4 mm, i.e. inside any slot deeper than about 0.6 mm. With the axis at 11.35 mm (and 2.4 mm pads) pad copper ends 2.03 mm and the body 2.25 mm from the edge: **nothing is in the 2 mm strips, on either long edge, along the whole board.**

Price: free gaps beside the knobs, measured to a 16 mm plug:

| Between | 11 / 11 / 17 mm knobs | 12 / 12 / 18 mm knobs |
|---|---:|---:|
| bass plug – Gain | 5.10 | 4.60 |
| Gain – Mix | 5.15 | 4.15 |
| Mix – Volume | 6.95 | 5.95 |
| Volume – phones plug | 5.10 | 4.60 |

The concept's own rule (5.5 mm) is missed by 0.4 mm with the smaller knobs; the Mix – Volume distance (20.95 mm) is fixed by the header and the courtyards. The enclosure phase chooses the knobs (risk L2). If the verified box has plain slots that do not reach over the board, `JACK_IN_X` / `JACK_HP_X` in `hardware/layout/config.py` go back to 9.5 / 90.5 mm (placement and routing are re-run by `run.sh`; the jack positions are parameters, not drawn-in constants).

**Header and pots (closes N-22 / R2-9).** The Alps drawing shows the body 10.7 mm wide over its 9.15 mm depth and 12.1 mm only across the two mounting legs, 10.8 mm behind the mounting surface. The header (body 8.89 mm) stands beside the bodies, not beside the legs: 0.68 mm free on each side (the concept had counted 0.8 mm with a 9.8 mm body). KiCad's pot footprint draws a 14.3 mm wide rectangular courtyard; the project's copy has the same pads and a courtyard that follows the drawing (C-105), otherwise the DRC reports an overlap that does not exist. Assembly order: header first, then the pots.

### 3.3 Rear edge (y = 0 = inner face of the rear panel)

Seen from the rear, left to right (panel x from the left panel edge seen from the rear = 103 − board x):

| Part | Board x | Rear panel x | Axis above board | Remarks |
|---|---:|---:|---:|---|
| J701 USB-C, HRO TYPE-C-31-M-12 | 87.0 | 16.0 | 1.63 | mouth 1.3 mm outside the board edge (0.3 mm behind the panel's outer face), C-110 |
| J502 LINE R, HOOYA PJ-611C | 66.0 | 37.0 | 6.3 | front shoulder on the panel face, M11 nose 8.7 mm |
| J501 LINE L, PJ-611C | 49.0 | 54.0 | 6.3 | |
| SW501 ground lift, SK12D07VG4 | 34.0 | 69.0 | 1.9 | body flush with the board edge; lever 1.0 mm proud of a 1.6 mm panel |
| J503 DI, HOOYA DIN-327 | 15.0 | 88.0 | 12.5 | flange (2.7 mm) with its front face on the panel face; fixing holes ± 9.9 mm |

**This is the mirror image of the concept's rear table (C-107).** The concept put the USB connector behind the bass input; the architecture (§9) asks for the digital corner diagonally opposite it. As built, seen from above: bass input front left, DI output rear left (behind the input stage, 60 mm from the nearest clock), USB / RP2040 / boost converter rear right, headphone stage front right next to its supply. The order seen from the rear is the order of the SPEC's list. LINE L is on the listener's left seen from the front.

All positions, hole sizes, seating faces, the header pins and the assumptions are in **`hardware/panel_positions.json`** (written by `hardware/layout/panel.py` from the board file and checked against `config.py`).

### 3.4 Every dimension that depends on the unverified box (A41, risk E1)

| Dimension on the board | Depends on | If the box is different |
|---|---|---|
| Board width 100.0 mm | slot-to-slot width | narrower slot: reduce the width; the 2 mm strips hold no part, pad or outer copper. Wider: board held by the panels (`03` §5 case 4) |
| Slot strips 2.0 mm (x < 2, x > 98), front jack axes 11.35 / 88.65 mm | slot depth and lips | shallower: jacks may go back out (parameter); deeper than 2 mm: narrower board, front row re-spaced |
| Board depth 100.0 mm, parts seated on y = 0 and y = 100 | profile length, panels directly on the profile ends, panel thickness 1.6 mm | a gap or a thicker panel changes the reach of the USB mouth, the slide lever, the jack noses and the header |
| Header pin tips 1.0 mm before the panel | socket J902 height 4.3 mm on the panel | enclosure phase: other socket height |
| Nothing on the board | slot height (9.0 mm assumed) | only the vertical hole positions of the panels move |
| Highest part 25.3 mm (XLR) | free height above the board (42 mm assumed) | – |

## 4. Placement [21, 33]

![placement](../hardware/layout/placement.png)

(The picture is written by `place.py`; rear edge at the top.)

| Area | Where (x, y) | Contents |
|---|---|---|
| Hi-Z input | 20–40, 62–86 | J101 tip pad → R102 / R101 → C101 → C102 (film) → Q101, Q102, R103 → U101 pin 3; U101, pad, gain leg, meter rectifier |
| Meter | 2–38, 44–62 | U201 (TL072), three LM393, ladder, LED filters |
| Supply regulation (analog) | 2–38, 32–42 | capacitance multipliers Q702 / Q703 with their 470 µF filters: the star point of the analog rails |
| DI output | 2–39, 5–32 | divider, 47 µF / 63 V, clamps, directly behind the XLR pins |
| Line outputs | 39–73, 25–35 | 680 Ω, mute pairs, clamps, directly in front of the two jacks |
| Mix / Volume | 41–62, 62–90 | U301 between the Mix and Volume pots, header |
| Supervisor, mute drivers | 38–52, 44–66 and 2–21, 62–76 | comparators, delays, hold-up reservoir |
| Converters | 52–75, 35–62 | two PCM1808 (analog pins towards the analog side, clocks towards the RP2040), PCM5102A, +5VA and +3V3A regulators |
| RP2040 | 75–98, 27–58 | RP2040, flash directly above its QSPI pins, crystal below, +3V3 regulator on the border to the +5V area |
| Boost converter, inverter | 73–84, 1–27 | in the rear pocket between LINE R and USB |
| USB entry | 82–98, 2–27 | receptacle, ESD array, polyfuses, beads, soft switch |
| Headphone amplifier | 62–98, 58–86 | NJM4556AD (DIP-8) with its 470 µF reservoirs and supply resistors, mute pairs, J401 |

Distances that matter (centre to centre, from the board file): Hi-Z node (U101 pin 3) to the boost inductor L701 **81 mm**, to the RP2040 68 mm, to the USB receptacle 92 mm, to the crystal 64 mm, to the nearest converter (U601) 40 mm. The boost converter is the part furthest from the bass input on the whole board.

- **Boost converter loop, placed by hand:** SW pin 5 → inductor pad 1.5 mm; SW → D702 anode → cathode → C713 → GND pin 4 is a loop of about 5 × 4 mm on F.Cu with the ground plane 0.21 mm below; input capacitor C709 at the VIN pins; the inverter (C718, D703, D704, C719) hangs on the inductor's SW pad. The inductor is in the rear right corner, next to the rear panel, 81 mm from the input stage.
- **Bypass capacitors:** the placement script puts each 100 nF at the free place nearest to its supply pin. That is not at the pin everywhere: measured distances and what follows from them are in the paragraph at the end of this section.
- **ESD parts at the connectors** [33]: U701 4 mm behind the USB pads, passed through by D+ / D−; BAV99 clamps and series resistors of the line, DI, headphone and input pins stand at their jacks.
- **Bypassed analog reference parts** (M-15 / N-15): the 100 µF / 6.3 V X5R capacitors on `ADC_CHI`, `ADC_CLO` and `V3A_IN` stand at their dividers and at U703; nothing else follows from their voltage derating.
- **Crystal** (M-8 / N-8): Y601 4 mm below the RP2040's XIN / XOUT pins, both load capacitors at the crystal, ground vias at the capacitors; track lengths 5–6 mm, about 0.5 pF each. The load stays about 14 pF against 20 pF (some tens of ppm fast): the layout adds nothing to it; the test plan measures the sample rate, 33 pF is the alternative value (same 0603 pads).
- **Inductor** (M-14 / N-14): SWPA4030S on its own footprint, switch-node copper kept to the pad and a 0.4 mm link; nothing in the layout depends on its saturation current. Note for bring-up: 1.5 A rated / 2.4 A saturation against the converter's 2.0–3.2 A switch limit; in operation the peak is ≤ 0.72 A.

**Bypass capacitor distances as measured (review N1; this replaces any statement above that every capacitor is the nearest part at its pin).** Pad centre to pad centre: U101 6.0 mm (+8V2) / 3.4 mm (−7V8); U301 2.7 / 2.7 mm; U601 5.8 mm (+5VA) / 6.9 mm (logic); U602 2.5 / 2.8 mm; PCM5102A 2.3 mm (CPVDD, DVDD) / 6.8 mm (AVDD); flash 6.3 mm; RP2040 +1V1: **since phase `pcb_fix` (2026-11-24) pin 45 (VREG_VOUT) → C641 pad 1.8 mm (1.96 mm routed, no via) and pin 23 (DVDD) → C643 pad 2.0 mm (2.61 mm routed, no via), each capacitor with its own ground via; pin 50 → C642 6.4 mm (11.4 mm routed, unchanged)** (`hardware/pcb_fix_report.md`; before the fix the review measured 11.4 / 22.3 mm routed, not the 5.9 … 6.4 mm straight-line figures written here earlier); U702 input 17.6 mm and U703 input 11.5 mm to the nearest capacitor of their input nets. **These were not moved in attempt 2** (C641 / C643 were moved in phase `pcb_fix`). The places next to those pins are taken by the Hi-Z parts (U101), by the other converter (U601) and by the escape ring of the RP2040; moving them means a new placement and a new routing of the whole board, and that did not converge in two tries (§14). Pin and capacitor each reach the supply area and the ground plane through vias, so the connection is not a long track, but 6 mm is not "at the pin" and the regulator inputs at 11 … 18 mm are a weakness of this layout. Test plan: supply ripple at U101 pin 4, U601 pin 3, the RP2040 +1V1 pins and the inputs of U702 / U703 on the first unit; risk L5.

**PCM5102A charge pump (review N2):** the flying capacitor C621 was moved from 8.3 mm to 3.4 mm from pins 2 / 4; `DAC_CAPP` is 3.5 mm of F.Cu without a via, `DAC_CAPM` 12 mm with one via pair.

**Boost converter loop (review N11): not changed.** D702 and C713 are held where they are by the courtyards of J502 (LINE R) and L701; turning them towards pin 4 needs the converter moved as a block.

## 5. Grounding, star point, chassis [21, 33]

- **One ground net, one plane.** In1.Cu is a single zone from edge to edge (0.5 mm from the front and rear edges, 1.0 mm from the slot edges, 0.15 mm clearance around holes); no track, no other net, no slot, no split, no rule area. Its only openings are the clearance holes of vias and through-hole pins. A custom DRC rule forbids tracks on In1.Cu and In2.Cu.
- **Separation is by placement, not by cuts** (A09): the return current of every track flows in the plane directly under it. Digital and switching currents circulate in the rear right quarter; nothing analog is routed through that quarter and nothing digital leaves it except the I²S / ADC data lines to the converters, which sit on the border.
- **Where external grounds enter:** USB shell and ground pins, both line-jack sleeves, XLR ground contact and the ground-lift switch are all on the rear edge. Current between two connected devices (computer ↔ monitors) crosses only the rear 25 mm of the plane, not the input stage. The two front jacks carry floating loads (instrument, headphones).
- **Star points of the supplies** (C-106): the plane areas are small islands around each source; consumers further away are fed by one branch track each from a net tie at the source: `+5V_L` (comparators, supervisor, panel LEDs) leaves `+5V` at NT701 next to the soft switch, so LED and logic currents never share supply copper with the analog rails; `+8V2_B` / `-7V8_B` (U301, line clamps, mute bias) leave at the capacitance multiplier outputs (NT702, NT703); `+5VA_M` (meter thresholds) at NT704; `+3V3_AD` (ADC logic supply) at NT705.
- **Headphone stage** [5]: the supply resistors, both 470 µF reservoirs, the amplifier and the jack sleeve are within 25 mm; output current flows reservoir → amplifier → 10 Ω → jack → sleeve → plane → reservoir ground via, a loop that stays in the front right corner. The feed from the raw rails is a 0.5 mm track pair (≤ 75 mA through 100 Ω: its length is irrelevant).
- **Ground fills on F.Cu and B.Cu** tie every ground pad to the plane through 193 ground vias; through-hole ground pins have thermal reliefs (0.5 mm spokes, 0.25 mm gap) on all layers so that they can be soldered by hand, SMD pads are connected solidly.
- **Chassis:** the frames of the three pots are ground (pin MP, C-103), soldered to the board and clamped to the front panel's copper by their nuts; the PJ-611C noses (sleeve) and the XLR ground contact bond the rear panel; the USB shell is soldered to the plane. TP710 ("GND spring") is the unpopulated pad for a spring finger to the rear panel.
- **Hi-Z node guard:** the three nets `IN_TIP`, `IN_A`, `IN_HIZ` are routed first, on F.Cu only, without a via, 0.25 mm wide with 0.3 mm clearance; total length from the jack's tip pad to U101 pin 3 5.3 mm (`IN_TIP`) + 4.6 mm (`IN_A`) + the film capacitor + 15.2 mm of track on `IN_HIZ` in all, its branches to the two clamp transistors and to R103 included. No other track may come closer than 1.0 mm on F.Cu except to reach its own pad at the node (cost in the search, `plan.py hiz_cost`); what surrounds the node is the ground fill on F.Cu and the plane 0.21 mm below, which shields it from every B.Cu track. Nearest foreign copper: `GAIN_INV` 0.45 mm (it leaves the neighbouring pins of U101), `+8V2` 0.73 mm (at Q101), `BUF_OUT` 0.95 mm (the buffer's own output, in phase with the node); everything else is further than 1 mm.

**Changes of attempt 2.** `-7V8_C`, the reference of the negative Hi-Z clamp Q102 only, leaves the −7V8 rail at its own net tie NT706 and runs as its own track (68 mm, 0.3 mm), so no supply current of U301 flows in the clamp's reference (review N5). The ground plane does not shield the three through-hole pads of the Hi-Z node (jack tip, both pins of C102), which are on B.Cu as well (review N6): a ring of 2 mm around them on B.Cu is kept free of foreign tracks (measured on the board: none nearer than 2.0 mm). The Hi-Z nets themselves: `IN_TIP` 5.3 mm, `IN_A` 4.6 mm, `IN_HIZ` 15.2 mm, F.Cu only, no via; nearest foreign F.Cu copper `V_HOLD` (DC) 0.53 mm and `BUF_OUT` 0.69 mm.

## 6. Split power plane [25]

Tool: **kicad-splitplane 0.6.0 through its MCP server** (`list_power_nets`, then `split_plane` with `layer="In2.Cu"`, `use_rules=True`, `keepouts=True`, `report=True`, `edge=1.0`; **grid resolution and `min_neck` not given: the tool's defaults, 0.5 mm and 1.0 mm**), following the `kicad-splitplane` skill. The tool wrote a copy (`bass-interface_splitplane.kicad_pcb`); the copy was reviewed (preview `hardware/splitplane_preview.png`), filled, checked and then replaced the board (`hardware/layout/finalize.sh`). Full output of the final run: `hardware/splitplane_report.md`.

![split plane](../hardware/splitplane_preview.png)

**Nets on the plane (all supply nets that share In2.Cu):**

| Net | Seeds (vias) | Filled area | Where | Who is on it |
|---|---:|---:|---|---|
| +8V2 | 10 | 2751 mm² | left third (x < 32) | Q702 output and its capacitors, U101 (V+), Q101, U201 (V+), TP703 |
| −7V8 | 9 | 1575 mm² | strip x 32–50 | Q703 output and its capacitors, U101 (V−), U201 (V−), TP704 |
| +5VA | 8 | 624 mm² | centre | U705 and its capacitors, both PCM1808 (VCC), ADC clamp divider, TP705 |
| +3V3A | 9 | 1248 mm² | centre right to the front | U703, PCM5102A (three supply pins), TP707 |
| +5V | 12 | 1093 mm² | rear right | soft switch output, boost converter, inductor, both 3.3 V regulator inputs, TP708 |
| +3V3 | 22 | 855 mm² | right | U702 output, RP2040, flash, oscillator option, TP706 |

Every zone is one piece in the stored fill (`fillsave.py`); gap between zones 0.15 mm (the board's clearance rule, taken by `use_rules`), 1.0 mm to the board edges.

**What it took to get a clean result** (table in `hardware/splitplane_report.md`):

1. *Power vias first, then the first run:* with a via at every supply pin of the board the tool returned 2 to 5 islands per net. The supply pins of six rails are interleaved all over a mixed-signal board; no planar split exists for that.
2. *Vias grouped (the skill's remedy), by design:* only the consumers that stand at each source keep their plane vias. The others are on six **branch nets** that leave their rail at one **net tie** each and are routed as tracks (C-106, C-116). A via of a branch net is not a seed. Placement keeps the +8V2 parts left of x = 32 mm and the −7V8 parts right of it; the rail test points stand inside their areas; U702 stands on the border of the +5V and +3V3 areas.
3. *Necks:* what was left were "neck narrower than 1.0 mm" warnings. `hardware/layout/necks.py` runs the tool's own check and shows each one: pockets of 1 … 5 mm² of plane copper **without any supply pin**, enclosed by the pins of a pot, of a front jack next to the slot edge, or by a group of signal vias. Seven "no fill" rule areas on In2.Cu (three pot pin fields, the header, the two edge strips at the front jacks, one over a group of signal vias) remove them, with `keepouts=True`. `min_neck` stayed at 1.0 mm.
4. *Resolution (review M2):* the delivered board is clean **at the default resolution**. Attempt 1 had delivered a run at `res=0.55` and stated that the tool stops with an exception at 0.5 mm; that was true for an intermediate board, not for the delivered one, on which 0.5 mm completed with two neck warnings. **The present board is clean at 0.5 mm only.** The same input at 0.55, 0.6, 0.45, 0.4 and 0.3 mm completes without islands but returns `ok: false` with one neck warning each (+3V3A, −7V8, +3V3A, +3V3A, +8V2; list in the report). The rule areas were found with the tool's check at the default grid; whether the necks other grids report are further seedless pockets or narrow places in a supply path was **not examined one by one**. The filled zones as KiCad stores them are one piece per net.

Signals on B.Cu have In2.Cu as their nearest plane and many cross the gaps between two supply areas. Those are audio-band, DC and logic lines up to the 48 kHz word clock and the 3 MHz data lines; **the 12.288 MHz master clock and the 3.072 MHz bit clock to the converters are not among them (§8)**. The USB pair and the Hi-Z node are on F.Cu, directly over the ground plane.

## 7. Power vias and supply routing

Every supply pin and every bypass capacitor of the six plane nets got its via before any signal was routed (`plan.py` step 4: capacitors first, then the IC pins, each pin joined on F.Cu to its capacitor or to its own via). These vias and the through-hole pins are the seeds kicad-splitplane works from. Supplies that are not on the plane:

| Net | How | Width |
|---|---|---|
| VBUS, VBUS_F, +5V_IN (connector → polyfuses → beads → soft switch) | tracks, B.Cu bus from two vias per receptacle pad pair, the two vias of each pair now joined by 1.0 mm copper on B.Cu (review N3; in attempt 1 only one via per pair carried current) | 1.0 mm (0.5 mm at the 0.6 mm receptacle pads) |
| BOOST_SW, VBOOST, PUMP_X, VPUMP_N | F.Cu, drawn positions | 0.4–0.6 mm |
| VRAW_P, VRAW_N, VHP_P, VHP_N and their mid nodes | tracks | 0.5 mm |
| branch nets `+5V_L`, `+8V2_B`, `-7V8_B` | tracks from the net ties | 0.4 mm |
| `+5VA_M`, `+3V3_AD`, `+1V1`, V_HOLD, V5A_IN, V3A_IN | tracks | 0.2–0.4 mm |

**VBUS path and fault current (R2-1, C-101).** Protection as built: two SMD1206P075TFT in parallel, hold about 1.5 A, trip about 3.0 A at 25 °C. Rated for the trip current: receptacle 3 A, bead pair 4 A (FB701 ∥ FB704), Q701 4 A. Copper: 1.0 mm on 1 oz carries about 2.3 A at 10 K rise and 3.3 A at 20 K (IPC-2221, outer layer); the 0.5 mm stubs at the receptacle pads are two parallel paths of 2.6 mm (1.5 A each), each with two vias. A fault of 3 A warms the path by about 20 K until the fuses open.

## 8. Routing [21, 28]

No display is available, so KiCad's interactive router could not be used; Freerouting was not used at all (C-109). Every net was routed by `plan.py` / `route.py` under explicit instructions: order, width, clearance, layer, via cost. The path search itself (`router_core.c`) only finds a 45° path on a 0.1 mm grid that keeps the clearances. **No analog audio net was left to an autorouter's own priorities**: the order and rules below are the deliberate part, and the three most critical groups are drawn or constrained by hand.

| Step | Nets | Rule |
|---|---|---|
| 1 | USB receptacle fan-out, D+ / D− pair, RP2040 side | drawn geometry (§2) |
| 1 | six flash lines | drawn: three straight up into the right pad column of U605, three around its left side; no crossing, no via |
| 1 | RP2040 pins | 1.0 mm straight escape stub on every connected pin, **nine ground vias in the exposed pad** (1.1 mm pitch), kept through every rip-up and counted by `checks.py` (review M1) |
| 2 | Hi-Z node | F.Cu only, no via, 0.3 mm clearance, first on an empty board (§5) |
| 3 | boost loop, VBUS path | wide, shortest, before any via exists |
| 4 | plane vias, ground vias of ICs and capacitors | §7 |
| 5 | I²S clocks (MCLK, BCK, LRCK) | first of the signals: shortest path, over unbroken ground like everything else (the plane has no openings) |
| 5 | analog audio nets, shortest first | 0.25 mm, 0.2 mm clearance, vias expensive, F.Cu preferred |
| 6 | everything else, shortest first | 0.2 mm; digital nets around the RP2040 0.15 mm clearance |
| 7 | connections that found no way | rip-up: search with other tracks passable at a cost, remove what is crossed, route, re-route the removed nets; then repair rounds driven by KiCad's DRC |

Attempt 1 ended with 244 nets connected after up to 30 rip-up rounds; the figures of the delivered board are in "State after attempt 2" below.

After the search two pads still had no way to their plane (R105 ground, C624 +3V3A): `patch.py` joined them to copper of their net that has a via (C624 on F.Cu without a new via), ripping and re-routing one net each.


**State after attempt 2.** 245 nets, all connected; 450 of the 6620 segments use the last-resort width of 0.15 mm (the rule minimum). The routes are correct, not tidy (risk L5).

**I²S clocks (review M3).** In attempt 1 the master clock ran 31 mm on B.Cu over three supply areas and crossed two of their gaps; the notes wrongly said its return path was under the track. Now (figures from `hardware/layout/measure.py` and `checks.py`):

| Net | Length | Layer | Vias | Reference plane |
|---|---:|---|---:|---|
| `MCU_MCLK` (pin 32 → R623) | 14.1 mm | F.Cu | 0 | In1.Cu ground, 0.21 mm below |
| `I2S_MCLK` (R623 → both ADCs, 12.288 MHz) | 54.2 mm | F.Cu | 0 | In1.Cu |
| `I2S_BCK` (R624 → both ADCs and the DAC, 3.072 MHz) | 73.4 mm | F.Cu | 0 | In1.Cu |
| `MCU_BCK` (pin 13 → R624) | 9.0 mm, 4.1 mm of it on B.Cu | F.Cu + B.Cu | 2 | B.Cu part over the +3V3 area; about a third of it over openings of that area (via clearances), no second supply area |
| `I2S_LRCK` (48 kHz) | 46.6 mm, 27.5 mm of it on B.Cu | both | 6 | B.Cu part over +3V3A and +5VA, **crosses the gap between them**; left as routed |
| `MCU_LRCK`, `I2S_DIN`, `I2S_DO1`, `I2S_DO2` | 12 … 20 mm, 7 … 15 mm on B.Cu | both | 2 each | each over one supply area (+3V3 or +3V3A) and its openings; left as routed |

The two clock nets are longer than the direct distance (about 40 mm) because on F.Cu they wind between the parts; the search did not find a shorter F.Cu path, and a person routing by hand probably would. `MCU_BCK` has no F.Cu path between the fixed tracks at its pin. Word clock and data cannot all be on F.Cu (they cross the clocks); they were left. No ground via was added at their layer changes.

After the search a few pads had no way to their plane or their net (U601 pin 2 and U603 pin 16 ground, C614 +5VA, `ADC2_DO`, two RP2040 lines): `patch.py` / `fixnet.py` joined them, with vias allowed down to 0.8 mm centre distance instead of 1.1 mm for these.

**Long nets (review N7): partly better, partly worse.** `VOL_L` went from 290 mm / 21 vias to 111 mm / 10 and `LED4_K` from 213 mm / 29 vias to 77 mm / 6. But the local re-routing of attempt 2 made others longer: `VRAW_P` 172 → 276 mm (31 vias), `LED1_K` 151 → 249 mm (25 vias), `-7V8_B` 194 → 255 mm; `+5V_L` (226 mm) and `VOL_R` (203 mm) are unchanged. These are DC or audio-band nets; `VRAW_P` is the raw rail ahead of the capacitance multiplier (0.4 mm × 276 mm of 35 µm copper is about 0.33 Ω). No effect on function is expected, none was simulated, and these are the tracks to redo first by hand in KiCad.

## 9. Items handed to this phase

| Item | Closed how |
|---|---|
| **R2-1** polyfuse pair / bead | Second bead FB704 in parallel (C-101): beads 4 A against 3 A trip. Hold ≈ 1.5 A, trip ≈ 3.0 A stated here (§7), in `04` §17 and `DECISIONS.md`. VBUS tracks 1.0 mm. Schematic changed through `hardware/gen/`, `phase.py check schematic` 206/206, `support/power_budget.py` unchanged (it keeps the higher path resistance: 382 / 493 / 491 / 489 mA stay valid), `inrush.cir` re-run and inside its limits. The compliance document must quote 1.5 A / 3 A (docs phase) |
| **R2-5** C506 / C508 | Moved behind the 47 µF capacitors (C-102); placed at the capacitors |
| **N-22 / R2-9** header between the pots, stale concept values | §3.2: 0.68 mm per side, verified against the Alps drawing; positions in `panel_positions.json`; `03` §6 carries a correction note and `enclosure/concept/concept_params.py` the built values (2 × 7 header, PJ-611C, mirrored rear) |
| **M-12 / N-12** footprints | §10 |
| **M-13 / N-13** J901 / J902 | §10.5 |
| **N-17** jack bodies at the board edge | No exception needed: jacks moved 1.85 mm in (C-104, §3.2); the dependent dimensions are listed in §3.4; the positions are parameters |
| **M-8** crystal load | §4: layout adds about 0.5 pF per side; 33 pF fits the same pads; measurement in the test plan |
| **M-14** inductor saturation | §4: note for bring-up, no layout dependence |
| **M-15** capacitor derating | §4: the three 100 µF parts stand at their nodes |
| **N-11** RK09L12B0A31 possibly obsolete | The footprint is KiCad's standard RK09L double horizontal pad pattern (6 pins 2.5 mm, two legs 9.5 mm apart, 3.3 mm behind the rear row); only the courtyard was redrawn. Any RK09L horizontal dual with a 15 mm shaft and M9 bushing fits; stock is the JLCPCB phase's check |
| **FO-1** (firmware) | R633 (0603, not fitted) from `OSC_OUT` to GPIO20 (C-111); routed. **X601, R629, R633 carry the DNP attribute in schematic and board** and are excluded from the position file. No other RP2040 pin changed (GPIO0 / 1 UART, 10 BCK, 11 LRCK, 12 / 13 capture data, 14 DAC data, 15 XSMT, 21 MCLK) |

## 10. Footprint verification (M-12, N-12, N-13)

Checked on 2026-11-20 / 21 against the manufacturers' drawings (HOOYA drawings linked on the public JLCPCB part pages C309280 and C309324; Alps `rk09l.pdf`, page "9-type metal shaft", horizontal 1-shaft 2-unit).

### 10.1 HOOYA PJ-611C (`bassface:Jack_6.35mm_HOOYA_PJ-611C_Horizontal`), drawing of 2017-12-22

| Drawing | Footprint | |
|---|---|---|
| pin rows 11.1 mm apart, 4.15 mm and 6.95 mm from the axis | x = −4.15 and +6.95 | ✔ |
| locating pegs 11.3 mm apart (4.25 / 7.05), 13.75 mm from the rear face of the 21.1 mm body | (−4.25, −7.35), (7.05, −7.35), 2.2 mm unplated | ✔ |
| first pin row 4.15 mm behind the front shoulder, pitch 6.4 mm | y = −4.15, −10.55, −16.95 | ✔ |
| pins 1.4 × 0.5 mm blades; pegs dia 1.8 | holes 1.8 mm, pads 3.0 mm; pegs 2.2 mm | ✔ |
| body 15.8 wide, axis 6.5 mm from the narrow side; 12.6 high; nose M11 × 8.7 | body −6.5 … +9.3; axis **6.3 mm** above the board (half the body height; the flanges sit on the board) | ✔ (height not dimensioned in the drawing) |
| schematic: 2 sleeve, 3 its switch, 4 ring, 5 its switch, 6 tip, 7 its switch; rows 3-5-7 / 2-4-6 | S, SN, R, RN, T, TN on the same positions | ✔ |
| handedness | the end view (bushing towards the viewer, pins down) has the narrow side on the left; the footprint, nose towards the viewer, has it on the left: the "P.C.B layout" view is the component side | ✔ by two views; **confirm with a 1:1 print** |

### 10.2 HOOYA DIN-327 (`bassface:Jack_XLR_HOOYA_DIN-327_Horizontal`), drawing of 2016-12-12

| Drawing ("PCB-Layout (component side)") | Footprint | |
|---|---|---|
| pins 1 and 2: 8 mm apart, pin 3 on the axis, all 17.8 mm behind the flange (12.8 + 5) | (−17.8, +4), (−17.8, −4), (−17.8, 0) | ✔ |
| ground contact 12.8 mm behind the flange on the axis | (−12.8, 0) | ✔ |
| board locks 7.4 mm apart, 4 mm and 9 mm behind the flange; the 4 mm one on pin 2's side | (−4, −3.7), (−9, +3.7) | ✔ |
| holes 4 × 1.6 mm (pins 1, 2, locks), 2 × 1.2 mm (pin 3, ground) | same | ✔ |
| body 12.5 + 12.8 mm about the axis, flange 2.7 mm; axis 12.5 mm above the board | −12.5 … +12.8; 12.5 mm | ✔ |
| **pin numbering**: front view with the board down: pin 1 left, pin 2 right, pin 3 towards the board | seen from the mating side pin 1 is at +y, pin 2 at −y of the footprint | ✔ |
| symbol → pad: 1 `DI_PIN1` (shield, ground lift), 2 `DI_HOT`, 3 `DI_COLD`, G ground | pads 1, 2, 3, G | ✔ (netlist) |

**Flange against the board (remark in `reviews/pcb.md` §7).** The remark: a 25.3 mm flange centred on an axis 12.5 mm above the board would reach 0.15 mm below the board's top face. As read from the HOOYA drawing in attempt 1, the outline is dimensioned 12.5 mm from the axis towards the board and 12.8 mm towards the top, not 25.3 / 2, which puts the lower edge of the flange at the board's top face. **The drawing was not opened again in attempt 2 and the part has not been measured**: the enclosure phase and the user check on the part that nothing of the flange reaches below the board's top face. If it does, the board needs a notch in the rear edge under the flange; the layout was not checked for the copper such a notch would cut.

### 10.3 Alps RK09L double horizontal (`bassface:Potentiometer_Alps_RK09L_Double_Horizontal` = KiCad's pads)

| Drawing | Footprint | |
|---|---|---|
| 6 holes dia 1.0, 2.5 mm pitch, two rows 2.5 mm apart; first row 5.0 mm behind the mounting surface | pins 1–3 at x = 0, 4–6 at x = 2.5; mounting surface at x = −5.0 | ✔ |
| mounting legs 3.3 mm behind the rear row, slots 1.8 × 1.1 mm, 11.3 mm over all | (5.8, −2.25), (5.8, 7.25), slots 1.1 × 1.8 mm, centres 9.5 mm | ✔ |
| shaft axis 6.5 mm above the board; body 10.7 × 9.15 mm, 12.1 mm across the legs; M9 × 0.75, 5 mm; shaft 15 mm | used for the panel positions and the 3D model | ✔ |
| **terminal numbering**: front view (shaft towards the viewer, pins down) reads "1 2 3" from left to right, shaft drawn in the full CCW position; with Alps terminal 1 is the CCW end | pin 1 is the leftmost pin seen from the front on the board | ✔ |
| what the schematic expects | Gain: 1 = `GAIN_INV`, wiper to 3: resistance and gain rise clockwise. Volume: 1 = GND, 3 = `MIX`: louder clockwise. Mix: 1 = `BASS`, 3 = `DAC`: CCW = bass, CW = computer | ✔ |

The drawing shows the terminal numbers, not which end is "CCW" in words; that 1 is the CCW end is Alps' convention for this series (resistance 1–2 rises clockwise). **Check with an ohmmeter on the first pot before soldering three of them** (risk L3).

### 10.4 Other panel parts

NMJ6HCD2: KiCad footprint (pads reduced to 2.4 mm, 1.4 mm holes unchanged), shoulder 16.75 mm in front of the tip pin, axis 7.5 mm above the board. USB receptacle: KiCad footprint. SK12D07VG4: footprint and model from the part's EasyEDA data (premium-v1); lever geometry read from the model (AP5).

### 10.5 J901 (main board) and J902 (panel): pin 1 and mirroring (M-13)

J901 is the right-angle header `PinHeader_2x07_P1.27mm_Horizontal`, pins pointing at the front panel.

- **Seen from the front, through the panel: pin 1 / 2 are at the right end (board x = 60.385, panel x = 63.385), pin 13 / 14 at the left end (board x = 52.765, panel x = 55.765).**
- Odd pins (1, 3, … 13) are soldered in the row further from the panel (y = 92.23) and are the **upper** row at the mating face; even pins (y = 93.50) the lower row (KiCad model; AP3).
- J902 sits on the inside of the panel, facing the board. Seen from the inside of the panel (from the board), left and right are swapped: there pin 1 / 2 are at the **left** end. The enclosure phase must place J902 so that its pad n has the panel x of `pin_x_on_front_panel[n]` in `panel_positions.json` and the odd row on top; a socket footprint simply rotated without this check puts the audio pins on the LED pins.
- Net per pin: 1 `PAD_SW`, 2 GND, 3 GND, 4 `HPG_SW_L`, 5 `HPG_SW_R`, 6 GND, 7 GND, 8 `+5V_L` (the panel's LED supply; same node as +5V), 9 `CONN_LED_K`, 10–14 `LED1_K` … `LED5_K`.

### 10.6 What the user still has to check on a 1:1 print with the parts

1. PJ-611C: pins and both pegs drop into the holes with the nose pointing at the rear edge (handedness).
2. DIN-327: pins, ground contact and both locks; flange flush with the board edge.
3. One RK09L: fits; ohmmeter between pin 1 and pin 2 falls to zero at the CCW stop.
4. NMJ6HCD2: all six pins in the 2.4 mm pads, body 2.25 mm from the board edge.
5. Header J901 between the Mix and Volume pots; socket J902 on the panel meets it (row order, depth).
6. Slide switch: lever height and reach through the rear panel.
7. The box itself: slot width, depth, height (§3.4).

## 11. Silkscreen, fiducials, assembly [26]

- **Product line on F.SilkS:** "bass-(inter)face · prototype v1 · 2026-11-21", 1.3 mm high, in a strip kept free of parts (x 2–38, y 41.6–43.9). The same line 3 mm high and the date on B.SilkS, with "FRONT" / "REAR".
- **Added 2026-11-26 (pcb_fix follow-up, silkscreen only):** on B.SilkS a six-line credits block (board x 32.9–87.6, y 19.3–30.8, 1.2 mm stroke font) with a 4 × 4 mm Swiss cross (open cross) and "Designed in Zürich"; on F.SilkS "hi :)" between the pad rows of U101 (hidden under the part after assembly). Text crosses 25 tented vias; no pad, hole or edge within the limits. Details and proof that nothing else changed: `hardware/pcb_fix_report.md` §6.
- **Designators:** sizes and counts of the delivered board are in the paragraph "Attempt 2" at the end of this section. Through-hole parts (soldered by hand) are placed first and labelled, **except C102 (the film capacitor at the bass jack) and SW501 (the slide switch), for which no free place was found**; both are the only part of their kind on the board. Test points show their function.
- **Fiducials:** three on the top side, 1 mm copper in a 2 mm mask opening: (3.8, 25.4), (95.6, 4.0), (76.2, 97.0). JLCPCB adds its own tooling holes for Economic PCBA if it needs them; no part is closer than 2.2 mm to a board edge except the connectors that belong there.
- **Do not place:** X601, R629, R633 (DNP attribute; §9). Net ties NT701–NT706 and the 22 test pads are copper only.
- **Hand soldering:** J101, J401, J501, J502, J503, SW501, RV101, RV301, RV302, J901, U401 (DIP-8), C102, C407, C409, C505, C507, C722, C725, C731. All their pads have thermal reliefs to the ground and supply copper.

**Attempt 2 (review N8):** designators are 1.0 mm high with 0.15 mm lines (JLCPCB's stated minimum) where that fits and 0.8 mm / 0.15 mm where only that fits; none across a pad or a footprint's own outline lines. 150 of the 408 parts and pads have a designator on the board (102 at 1.0 mm, 48 at 0.8 mm), 258 are on F.Fab only: fewer than in attempt 1, because the larger text fits in fewer places. **The assembly drawing (F.Fab) is therefore needed from the docs phase.** Net ties are NT701–NT706. DNP: X601, R629, R633 (the JLCPCB phase exports with DNP parts excluded).

## 12. Files

| File | Content |
|---|---|
| `hardware/bass-interface.kicad_pcb` | the board, zones filled and stored |
| `hardware/bass-interface.kicad_pro`, `.kicad_dru` | design rules, net classes, custom rules |
| `hardware/splitplane_report.md`, `hardware/splitplane_preview.png` | kicad-splitplane result |
| `hardware/panel_positions.json` | positions for the enclosure phase |
| `hardware/bass-interface.step` | board with parts, origin = board corner (rear left), for the fit check |
| `hardware/lib/bassface.pretty`, `bassface.3dshapes` | project footprints and the STEP models of pot, PJ-611C, DIN-327 (envelope models from the drawings, `hardware/layout/models3d.py`) |
| `hardware/layout/` | the scripts that produced the board (README there) |

## 13. Not verified

- **The box** (A41, E1): every mechanical dimension of §3.4.
- **Footprints against real parts**: §10.6; pot terminal 1 = CCW end is Alps' convention, not a statement of the drawing; the DIN-327 flange against the board (§10.2).
- **JLCPCB's impedance calculator was not run again**; the value is the one recorded on 2026-11-18 (AP6). The capability figures in §2 were not re-read from JLCPCB's page in attempt 2.
- **Nobody has looked at the board in KiCad's GUI.** The checks are KiCad's DRC (errors: none; 33 warnings: 6 silkscreen overlaps, 8 silkscreen over pads, 19 silkscreen clipped at the board edge), the tool's own check of the split at its default resolution, `checks.py`, and the scripts' measurements quoted above.
- **The split plane at other grid resolutions** reports one neck each (§6); those were not examined.
- **In1.Cu** is one zone and one net with no rule area. In the stored fill it has five polygons: the plane (8760 mm²) and four slivers of at most 0.5 mm²; where the slivers are was not looked up in attempt 2.
- **Bypass capacitor distances** (§4) and the long supply and LED nets (§8) are as measured, not as one would draw them by hand; three of the long nets got longer in attempt 2.
- **Via spacing:** 90 via pairs are closer than 1.05 mm centre to centre and 16 closer than 0.9 mm (the search uses 1.1 mm; the rest are drawn vias, same-net pairs and the pins joined by `patch.py`). All pass the 0.25 mm hole-to-hole rule; the web left in the inner planes between them was not checked.
- **Thermal behaviour, EMC and noise** are not simulated; the test plan measures them.
- **The 3D models** of pot, PJ-611C and DIN-327 are envelope models built from the drawings, good for the fit check only.
- The header's row order and mating depth (AP3) and the slide switch lever (AP5).

## 14. Review of attempt 1 (`reviews/pcb.md`): what was done

Attempt 2 keeps the reviewed placement and routing and changes them where the review asked (C-118). A complete new run of placement and search with all new rules at once was tried twice first and left 7 and 15 connections open after 30 rip-up rounds, so the changes were made locally (`hardware/layout/prep_a2.py`, `surgery.py`, `fixnet.py`, `patch.py`).

| No. | Finding | Done | Where |
|---|---|---|---|
| **M1** | RP2040 exposed pad without a via | **Fixed.** Nine ground vias in the pad. Cause in attempt 1: the drawn vias were lost when the ground stubs were ripped and re-laid. They are now kept through every rip-up and counted by `checks.py` | §8, C-114 |
| **M2** | Split clean only at `res=0.55`; record wrong about 0.5 | **Fixed for the default resolution**: `ok: true`, no warnings, through the MCP server; report rewritten from that run. **At every other resolution tried the tool reports one neck** (in the report and §6); C-117 replaces C-112 | §6, report |
| **M3** | MCLK / BCK on B.Cu across plane gaps | **Fixed for `MCU_MCLK`, `I2S_MCLK`, `I2S_BCK`**: F.Cu only, no via, checked. **Not as short as possible** (54 and 73 mm for about 40 mm). `MCU_BCK` (4 mm on B.Cu), word clock and data not changed; the word clock still crosses one gap. Return-path sentence replaced by the table in §8 | §8, C-115 |
| N1 | Bypass capacitors not at every pin | **Not fixed.** Distances listed and the wrong sentence superseded in §4 | §4 |
| N2 | C621 8.3 mm from the PCM5102A | Fixed: 3.4 mm | §4 |
| N3 | One working VBUS via per pad pair; dangling vias | Fixed: B.Cu copper between the two vias of each pair; all five VBUS vias used on both layers (`checks.py`) | §7 |
| N4 | Dead stubs on RP2040 pins, dangling `USB_DM` via | Fixed: the unused drawn D− via removed, unused escape stubs removed (`Router.prune_stubs`); the DRC at warning level has no copper item | §13 |
| N5 | Q102 clamp supply shared with U301 | Fixed: own branch `-7V8_C` from net tie NT706 (schematic regenerated through `hardware/gen/`; schematic check 206/206) | §5, C-116 |
| N6 | B.Cu tracks beside the Hi-Z through-hole pads | Fixed: no foreign B.Cu track within 2.0 mm | §5 |
| N7 | Meandering nets, `LED4_K` beside MCLK / D− | **Partly.** `VOL_L` and `LED4_K` much shorter; `VRAW_P`, `LED1_K`, `-7V8_B` longer than before. Whether `LED4_K` still runs beside the master clock or D− was not measured again | §8 |
| N8 | Designators 0.8 mm / 0.12 mm | Line width 0.15 mm everywhere; 1.0 mm high where it fits, 48 remain 0.8 mm | §11 |
| N9 | J901 ring 0.175 mm | Fixed: project footprint with 1.05 mm pads, smallest ring on the board 0.20 mm | §2 |
| N10 | `LDLY_Q` on the 2.0 mm slot line | **Not fixed.** `LDLY_Q`, `HPS_B`, `VOL_R` and ground copper still end between 2.0 and 2.4 mm from the slot edges; the search found no other route. Nothing is inside the 2.0 mm strip (`checks.py`) | §3.4 |
| N11 | Boost loop could be tighter | **Not changed** | §4 |
| N12 | `power_budget.py` label | Label and comment updated; figures unchanged | – |
| N13 | 11 mm knobs must exist | For the enclosure phase | – |
| §7 | DIN-327 flange below the board top? | Not re-verified; reading of the drawing and open check recorded | §10.2 |
