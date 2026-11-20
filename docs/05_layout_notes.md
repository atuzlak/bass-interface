# bass-(inter)face · prototype v1 — PCB layout notes

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 05 – PCB layout notes (SPEC 21–28, deliverable 5) |
| Phase / date | pcb · final state after attempt 5 · 2026-11-20 |
| Board files | `hardware/bass-interface.kicad_pcb`, `.kicad_pro` (rules, net classes), `.kicad_dru` (custom rules), `hardware/fp-lib-table` |
| Hand-over files | `hardware/splitplane_report.md`, `hardware/panel_positions.json`, `hardware/bass-interface.step` (panel as manufactured), `hardware/step/main.step`, `hardware/step/front.step` (the two sections), `hardware/lib/bassface.3dshapes/` |
| Scripts | `hardware/layout/` (`README.md` describes every tool and stage) |

> **Status (measured on the delivered file `hardware/bass-interface.kicad_pcb`, 2026-11-20, SHA-256 `5daf6fc14cd4cac4…`).** The file is saved **with all ten copper zones filled**. Gate DRC (`kicad-cli pcb drc --severity-error --exit-code-violations --schematic-parity`), **with and without `--refill-zones`: 0 violations, 0 open connections, 0 parity issues**. A plain `kicad-cli pcb export gerbers` gives the same In1 / In2 files as one with `--check-zones`. kicad-splitplane on the delivered board: **exit code 0**, "one connected zone per net, no thin necks". `phase.py check pcb`: 12/12. The board was laid out without a display, mostly by an autorouter and scripts; **section 16 lists what a person must look at in KiCad before an order is placed** (risk P-R1), section 15 the known weaknesses, among them **four supply pins whose bypass capacitor is further than 5 mm away**.

Every number in this document was measured on the delivered board or printed by the tools named next to it. Records: `hardware/layout/candidates/attempt5_final*` (DRC reports with and without refill, `measure.py`, the decoupling table of `v5/decoup.py`, the Hi-Z neighbour scan of `v5/hizscan.py`, STEP check, list of SMD parts beside through-hole joints).

## 1. What was built

One KiCad board with two sections. It is manufactured as one piece; the user separates the sections at three break-off bridges.

| Section | Size | Carries |
|---|---|---|
| **Main board** | **113.4 × 93.4 mm**, 1.6 mm, four unplated Ø 3.6 mm holes for M3 standoffs | all jacks, XLR, USB-C, lift switch, power, RP2040, converters, input stage, output drivers, headphone amplifier, supervisor, FFC connector J302 |
| **Front board** | **103.0 × 24.0 mm**; below Z 27.3 only 73.6 mm wide (the two "ears" with the toggles reach over the front jacks) | three pots, two toggles, six LEDs, pad network, mix and volume buffers, level meter, FFC connector J301 |

In the product the front board stands upright behind the front panel; a 24-pin FFC joins it to the main board (section 6). In the KiCad file and in `hardware/bass-interface.step` it lies flat, 5 mm in front of the main board.

Layers: **F.Cu** signals and parts · **In1.Cu** one ground zone, net `GND`, no track, no other net · **In2.Cu** eight supply areas written by kicad-splitplane · **B.Cu** signals and small parts.

**What sets the size.** Width: the rear connector row (four jacks at 16.25 mm pitch, XLR, lift switch, USB-C) fills the 114 mm between the side walls of the 120 mm enclosure. Depth: the bodies of the front jacks and of the rear jacks leave a strip between them that has to hold about 400 parts and all their wiring on **two** signal layers, because SPEC 24 / 25 reserve both inner layers for planes. At the 95 mm enclosure depth of the concept this strip was 42.8 mm and the autorouter left 32–40 of about 650 connections open; at **100 mm** (the upper limit of the SPEC, decision D-123) the strip is 47.8 mm and the board could be completed. Final envelope 120 × 40 × 100 mm. Noise-relevant distances were not traded for size: the Hi-Z input is 80 mm from the boost converter and 111 mm from the USB receptacle (section 9). `docs/03_enclosure_concept.md` still says 95 mm; `hardware/panel_positions.json` is the reference for the enclosure phase.

## 2. Stack-up and the 90 Ω pair [28]

JLCPCB standard stack-up **JLC04161H-7628** (no surcharge), nominal 1.6 mm, written into the board file:

| Layer | Thickness | Material |
|---|---|---|
| F.Cu | 0.035 mm (1 oz) | |
| prepreg | 0.2104 mm | 7628, RC 49 %, εr 4.4 |
| In1.Cu | 0.0152 mm (0.5 oz) | ground |
| core | 1.065 mm | FR-4, εr 4.6 |
| In2.Cu | 0.0152 mm (0.5 oz) | supplies |
| prepreg | 0.2104 mm | 7628 |
| B.Cu | 0.035 mm (1 oz) | |

Finish ENIG, black solder mask, white silkscreen.

**Impedance.** Calculated on 2026-11-18 with JLCPCB's impedance calculator (queried through the calculator client of kicad-jlcpcb-tools; model "edge-coupled coated microstrip", F.Cu over In1.Cu, target 90 Ω, JLC04161H-7628): gap 0.15 mm → track **0.2474 mm → 0.25 mm used**; gap 0.18 mm → 0.2762 mm; gap 0.20 mm → 0.2907 mm.

**Geometry on the board (decision D-127).** The pair is drawn by `route2.py` as geometry along a fixed centre line (`plan.USB_PATH`), not found by a search:

- J701 pads → U701 (USBLC6-2, 2.9 mm from the pads): B6 and B7 run straight into pins 6 and 4; A6 is linked to B6 behind the pad row (under the receptacle body), A7 to B7 in front of it. Through the ESD part the two lines are 1.9 mm apart (its pin spacing): about 4 mm of the length is not coupled. That is the unavoidable part of a flow-through ESD array.
- U701 → R631 / R632: **0.25 mm tracks, 0.152 mm gap, F.Cu only, no via, In1.Cu ground under the whole run**; six 45° bends. The 0.002 mm above the calculated gap keeps the mitred corners above the 0.15 mm clearance after coordinate rounding.
- R631 / R632 sit 1.9 mm behind RP2040 pins 47 / 46; the `MCU_DP` / `MCU_DM` nets are two 0.2 mm tracks of 2.1 mm converging on the 0.4 mm pitch pins.

Measured: whole nets `USB_DP` 53.1 mm, `USB_DM` 52.2 mm of copper (including the links at the receptacle and through U701), 0 vias on all four nets; coupled section U701 → R631 / R632: D+ 40.69 mm, D− 41.02 mm (0.33 mm mismatch, measured in attempt 2; the pair has not been touched since). The device is USB full speed (12 Mbit/s); a mismatch below 1 mm is 5 ps.

## 3. Design rules [28]

JLCPCB multilayer capabilities (read 2026-11-18) are the hard limits; the board setup and net classes stay above them. No rule, severity or net class was relaxed after routing; the project stores no DRC exclusions.

| Rule | JLCPCB limit | Board setup (minimum) | Used |
|---|---|---|---|
| Track width | 0.09 mm | 0.15 mm | Default 0.15 mm, HiZ 0.2 mm, USB90 0.25 mm, Wide 0.3 mm (lines to the jacks, FFC supply feeds, chassis, clamp rails, hold rail), Power 0.5 mm necking to 0.2 mm at fine-pitch pads |
| Clearance | 0.09 mm | 0.127 mm | 0.15 mm in every net class |
| Via | 0.15 mm drill / 0.25 mm pad | 0.3 mm drill / 0.5 mm pad | one via type: **0.3 mm drill / 0.6 mm pad** |
| Hole to hole | 0.2 mm | 0.25 mm | ≥ 0.25 mm |
| Hole to copper | 0.2 mm | 0.2 mm | ≥ 0.2 mm |
| Copper to board edge | 0.2 mm | 0.25 mm | ≥ 0.3 mm (In2.Cu: 1.2 mm) |
| Silkscreen text | 0.8 mm / 0.12 mm | 0.8 mm / 0.12 mm | ≥ 0.8 mm |

`.kicad_dru` adds: via ≥ 0.3 / 0.5 mm, annular ring of plated holes ≥ 0.15 mm, width window of the USB pair (0.2 … 0.3 mm), "no tracks on In1.Cu". Rule areas (no tracks, no vias) lie around the four mounting holes and over the slots and break-off bridges between the two sections.

## 4. Placement and partition [21, 27]

**Main board** (enclosure coordinates: X from the left seen from the front, Y from the front face). The signal flow follows the connectors:

| Area | Where | Why there |
|---|---|---|
| Hi-Z input, gain stage | front left, X 24–48, Y 17–43 | next to the tip contact of J101; far corner from power and USB |
| Supervisor (references, VBUS monitor, mute lines), hold-up capacitor | front centre, X 37–80, Y 17–41 | slow DC signals only; megohm nodes far from the switch node |
| Headphone amplifier | front right, X 78–97, Y 17–36 | between the FFC (volume lines) and the phones jack; filtered rails and returns a few mm long |
| FFC connector J302 | centre, Y 26–35 | hub between front board, converters and outputs |
| ADC protection, PCM1865 (U603), PCM5102A | centre, Y 36–56 | analog inputs to the west, I²S to the east |
| RP2040 (U605), flash, crystal, test pads | centre right, X 78–97, Y 38–63 | USB pins towards the receptacle, I²S towards the converters |
| Line / sub / thru / DI drivers | rear, Y 56–75 and under the rear jacks | each driver in front of its jack |
| Power: TPS2553 and 3.3 V regulators (Y 28–41), boost and charge pump (Y 36–59), ±10 V LDO (Y 59–75), USB input and Type-C detector (Y 75–91) | right column, X 97–117 | supply enters at the rear right corner and stays in that column |

Analog (left and front), digital (centre right) and power (right column) do not overlap; the only signals that cross are I²S (converters ↔ RP2040) and the static control lines.

**Clusters.** Every IC is pinned with a chosen rotation in `hardware/layout/plan.py`. The parts named in the hand-over lists of the schematic phase are pinned to the pin they serve; the Hi-Z cluster, the boost hot loop and the USB series resistors have hand-set coordinates. Decoupling: the placement script put one capacitor per supply pin first, but the later stages did not keep all of them there. After the review of attempt 4 nine capacitors were moved to their pins (section 8); the measured distance for **every** IC is in section 9a. 40 of 60 supply pins have their bypass within 3 mm, 54 within 5 mm; the six exceptions are explained there.

**Front board.** Panel face (F.Cu): pots, toggles, LEDs, FFC connector J301, one resistor (R224, section 8) and one bypass capacitor (C206, at U205 from the opposite face). Rear face: the 62 SMD parts of the pad network, buffers and meter.

Kept clear on the top of the main board: the strip under the front board (Y 9–16.4 between the front jacks) and the insertion room in front of J302.

## 5. Parts per side: why Standard PCBA [27]

| | Top / panel face | Bottom / rear face |
|---|---|---|
| Main board | 163 | 248 (111 chip resistors, 103 chip capacitors, 24 SOT-23, 8 diodes, 2 ferrites) |
| Front board | 14 | 62 |

One-sided assembly (Economic PCBA) is not possible at this board size: after the ICs, connectors, electrolytics, test pads and pinned parts the top of the main board is 85 % blocked (connectors and keep-clear areas included), with no room for the remaining passives; a larger board is excluded by the enclosure depth limit of the SPEC. The rule that was applied (decision D-122): main board top = all ICs, connectors, electrolytics, crystals, inductor, test pads and all pinned parts; main board bottom = chip resistors, chip capacitors, ferrites and SOT-23 / SOD-123 parts only (≤ 1.3 mm high; 3.5 mm are free under the board). The front board needs both faces in any case, because the panel parts occupy the panel face. Cost effect: risk P-R4, JLCPCB phase.

## 6. Mechanics, FFC link and how the sections are placed

All positions come from `hardware/layout/config.py` / `plan.py`; `hardware/layout/panel.py` checks them against the footprints of the delivered board (largest deviation 0.0000 mm) and writes `hardware/panel_positions.json`: coordinate system, envelope, both outlines, the four mounting holes (measured on the board), every panel part with axis position, hole shape and size, axis height, seating plane, the two FFC connectors, and the placement transforms below.

- **Main board**: X 3.3 … 116.7 mm, Y 3.3 … 96.7 mm, top surface at Z = 11.1 mm. Rear jacks seat on the inner rear face (Y = 97), front jacks on the inner front face (Y = 3). Mounting holes at (8.0, 31.0), (112.0, 31.0), (8.0, 65.5), (113.3, 68.8), unplated.
- **Front board**: X 8.5 … 111.5 mm, Z 12.1 … 36.1 mm, panel face (F.Cu) 8.0 mm behind the inner front face (Y = 11.0, toggle shoulder). No screw holes: it is held by the two toggle bushings and guided by the pot shafts.
- **Front panel parts**: J101 X 13.5, SW301 above it, connected LED 25.0 / 18.6, Gain 35.0, meter 45.5 (Z 14.0 … 32.0), Mix 56.5, Volume 80.5, SW302 and J401 at 106.5; knobs at Z 24.0, toggles at Z 31.5. Knob spacing is that of the enclosure concept (≥ 8 mm between neighbours).
- **Rear panel parts**: Line L 12.55, Line R 28.80, Sub 45.05, Thru 61.30, XLR 82.15, lift switch 100.5, USB-C 111.0.
- **Pots**: pin 1 of the Alps footprints is the counter-clockwise end. **Toggles**: PAD lever up = pad on; PHONES lever up = High; to be checked on a part before the panel is marked (risk S-R9).
- **Break-off bridges**: sections 5 mm apart, three 4 mm bridges at X 27.0, 68.5 and 93.0 with 0.5 mm mouse-bite holes. `GND` is one zone on In1.Cu over both sections; it crosses the **middle bridge** as a web about 3.4 mm wide (KiCad X 103.5 … 106.9). **In2.Cu has no copper in any bridge**: a rule area on In2.Cu ("no zone fill", KiCad Y 117.9 … 123.9 over the full width) removes it when the zones are filled (kicad-splitplane itself has no keep-out option and had run +10V and +10V_F into the middle bridge in attempt 4); measured on the stored fill: no In2.Cu vertex between Y 118.45 and 123.35, the +10V fill ends at Y 117.90, the +10V_F fill starts at Y 123.90. The cut through the middle bridge therefore meets **one** copper layer (the ground web on In1.Cu): cut it with side cutters, do not snap, and look at the cut edge. After separation the seven ground conductors of the FFC join the two ground planes.
- **Fiducials**: three 1 mm fiducials per side on the main section (KiCad library `Fiducial`, now in `fp-lib-table`).

**FFC link.** Two identical 24-pin 1.0 mm FFC connectors (JUSHUO AFA07-S24FCA-00, LCSC C262726, bottom contact) and a 50 mm type-B jumper (LCSC C42434354, loose part). J301 sits on the panel face of the front board under the Mix and Volume pots (centre X 64.0, Z 16.1), mouth downwards; J302 on the top of the main board (centre X 64.0, Y 33.4), mouth to the front. Pin n of J301 is pin n of J302. The three supply conductors pass 2.2 Ω / 10 Ω resistors at J302 and have their bulk capacitors at J301. Background: `04_schematic_notes.md` §17.

**Placing the sections in the enclosure model.** `hardware/bass-interface.step` shows the flat panel as manufactured and must not be put into the enclosure as it is. Use the two section files (the board body in the STEP files is 1.52 mm thick, the stack-up without solder mask; nominal 1.6 mm):

| File | Frame of the file | Transform to enclosure coordinates |
|---|---|---|
| `hardware/step/main.step` | x = X, y = Y, z = 0 at the bottom face, F.Cu face at z = 1.52 | translate only: (X, Y, Z) = (x, y, z + 9.58) → F.Cu face at Z = 11.1 |
| `hardware/step/front.step` | x = X, y = Z (height), z = board normal, 0 at the rear face, F.Cu face at z = 1.52, panel parts towards +z | rotate +90° about the X axis, then translate: (X, Y, Z) = (x, 12.52 − z, y) → F.Cu face at Y = 11.0, pointing to the front panel; lower edge at Z = 12.1 (1.0 mm above the main board), upper edge at Z = 36.1 |
| `hardware/bass-interface.step` | flat panel; the main section is in the same frame as `main.step`, the front section lies at y = Z − 37.8 | manufacturing view and renders only |

The same text and the matrix are in `panel_positions.json` → `placement_for_enclosure`.

## 7. Planes [24, 25]

**In1.Cu**: one zone, net `GND`, over both sections, stored fill one piece of 11 592 mm² (with the antipads of all vias); no track; no other net.

**In2.Cu**: one area per supply voltage for **all eight rails**, written by kicad-splitplane 0.4.1. Result on the delivered board (`hardware/splitplane_report.md`): 89 seeds (+5V 16, +3V3 20, +3V3A 5, +10V 17, −10V 16, +5V_F 6, +10V_F 3, −10V_F 6), "one connected zone per net, no thin necks", **exit code 0**. The run was repeated on the delivered file itself; it reproduces the same eight outlines.

**Fills are stored in the file (review finding B1 of attempt 4).** kicad-splitplane writes its zones unfilled, and the gate's DRC refills in memory only; the attempt-4 file therefore had empty In2.Cu zones and a ground fill without the antipads of 357 vias, although the gate passed. Now `hardware/layout/v5/fillsave.py` fills all zones on the final copper and saves the board as the **last** step, and `v5/finalize5.sh` refuses a board unless (1) it holds a stored fill for every copper zone, (2) the gate DRC is clean with `--refill-zones`, (3) the same command **without** `--refill-zones` is clean, (4) a plain Gerber export of In1 / In2 equals a `--check-zones` export (744 521 / 796 353 bytes, identical apart from the header comments). Every filled zone is one piece (table below). **Whoever exports Gerbers must still use `--check-zones`** (and look at the In1 / In2 files): it costs nothing and catches a board edited after the last fill.

**Power vias first (decision D-125).** `plan.py` gives every rail a territory; a supply pin gets a stub and a via only inside the territory of its rail (pins outside it get a track to it), and neighbouring pins of one rail share a via. The split tool then only has to draw the borders. It was run on the planned vias before signal routing (exit code 0) and again on the finished copper, where the signal vias are obstacles; the last run is the one that counts.

| Rail | Filled area on In2.Cu | Where (enclosure X / Y) | Consumers |
|---|---|---|---|
| +10V | 4746 mm² | outer shape: everything behind Y 63 on the left 99 mm, the left block, the strip along the front edge | all op-amps (pin 8), clamps, FFC feed |
| +5V | 1955 mm² | rear right block (USB input, Type-C detector), strip along the right edge, stripe Y 30–35 from the right edge to X 48 | TPS2553, both 3.3 V regulators, supervisor comparators, FFC feed |
| −10V | 1711 mm² | inner shape: front strip X 30–81 / Y 17–29, corridor X 30–50 up to Y 62, stripe Y 57–62 to the regulator | all op-amps (pin 4), clamps, FFC feed |
| +3V3 | 622 mm² | X 63–97, Y 43–56 and the corner in front of the RP2040 | RP2040, flash, digital side of both converters |
| +3V3A | 195 mm² | stripe X 50–82, Y 36–42 | analog side of both converters |
| +10V_F | 586 mm² | front board: top stripe and ears | mix and volume buffers, meter |
| −10V_F | 630 mm² | front board: middle stripe | same |
| +5V_F | 231 mm² | front board: bottom strip under J301 and the meter corner (right half only) | comparators, LEDs |

+10V and −10V are needed side by side at every op-amp. They are two nested shapes; every op-amp is turned so that pin 8 looks into the +10V shape and pin 4 into the −10V shape, and the TPS7A39 has +10V behind and −10V in front of it. Five plane-only +10V vias along the front edge of the main board make that strip part of the +10V area (they are the five "via connected on only one layer" warnings).

**Settings and why min-neck is 0.4 mm (decisions D-126, D-139).** `--res 0.3 --gap 0.3 --min-neck 0.4 --edge 1.2`, unchanged since attempt 2. `--edge 1.2` ends the copper before the pin rows of the edge-mounted switches and pots and before the bridges (no slivers behind them). `--min-neck 0.4` is set by footprints, not by routing: the web between two through-hole pads of the 2.0 mm pitch toggle and pot terminals on the front board is 0.4 mm wide after the 0.3 mm isolation gap, and those pins cannot be moved. 0.45, 0.5 and 0.6 mm were tried on the routed board and warn exactly at those webs. A 0.4 mm web of 0.5 oz copper between two pads is a fraction of a millimetre long and carries no supply current of its own (the area continues on both sides).

**kicad-splitplane and single vias.** The tool is very sensitive to single vias: one signal via in a narrow part of an area gives a neck, and a supply via far from the other vias of its rail forces a corridor through the neighbouring areas. Every via move was therefore tried on a copy with `hardware/layout/necks.py` first. For the same reason there is **no +5V_F via in the left half of the front board** (section 8, R224).

Not on the plane, as wide tracks on the outer layers: `VRAW_P`, `VRAW_N` (raw ±11.7 V, 0.5 mm), `VHP_P`, `VHP_N` (0.4 mm, 3 mm long), `VBUS`, `+5V_SW`, the 1.1 V core rail, the clamp rails and the hold rail. Each has one source and one or two loads next to it.

## 8. Routing of the critical nets, grounding, chassis [21]

**Grounding.** One ground net, one plane (In1.Cu), no split between analog and digital ground: the separation is by placement (section 4), so that the return currents of the digital and power blocks flow under those blocks and not under the input stage. 214 ground vias tie pads to the plane. **Star point** = the plane at the USB receptacle on the rear right corner, where VBUS return, shield bond and regulator grounds meet. No ground pours on the outer layers.

**Chassis.** `CHASSIS` is the net of the USB shell, the sleeve contacts of Line L / R / Sub, the XLR shell and the lift switch. It joins `GND` in one place: R701 / R702 (0 Ω) and C701 at the USB receptacle on the rear edge (3.8 / 3.8 / 2.7 mm from the shell pads). There is no chassis pour; the mounting holes are unplated, the standoffs bond nothing. `THRU_SLV` (insulated thru jack) is an ordinary net with 0.15 mm clearance to everything, including `CHASSIS`.

**Hi-Z input.** `IN_TIP` (4.9 mm), `IN_A` (4.5 mm) and `IN_HIZ` (13.5 mm) are on the top layer only, without a via, over unbroken ground. A guard trace on `BUF_OUT` (the buffer output, same potential as the input) follows the `IN_HIZ` copper where other pads leave room: a **partial ring**, 31.6 mm of a 37.8 mm outline (route report of attempt 2; unchanged since). Its open end at KiCad 68.2 / 103.8 is the one "track has unconnected end" warning. The clamp transistors sit on the input side of U101, away from the gain-stage output pins. `GAIN_INV` (inverting node, to J302 pin 23): 36.0 mm, no via.

**`VOL_R` moved away from the tip pad (review finding M1, decision D-148).** In attempt 4 `VOL_R` (monitor mix after the volume pot, line level) passed between the tip pad and the ring pad of J101, 0.18 mm from the tip pad. That piece is redrawn (`v5/fix20_volr.py`, F.Cu, explicit coordinates, no new via): the track leaves its column at KiCad Y 96.75, goes round the **left** of the tip pad at X 52.85, passes between the two grounded pads R and S of the jack at Y 111.5 and rejoins its run along the front edge at 69.25 / 108.25. `VOL_R` is now 156.4 mm with 6 vias (before 145.8 mm). A shorter route was looked for (`rr.py` with a 3.1 mm keep-out round the Hi-Z copper, free space): 135 mm, 10 vias, through the gain stage 1 mm from the `GAIN_INV` pad of U101 — worse, not used. `VOL_R` stays a long net round the board edge (section 15).

**What is within 3 mm of the Hi-Z copper on the same layer** (`v5/hizscan.py` on the delivered board; Hi-Z copper = pads, tracks of `IN_TIP` / `IN_A` / `IN_HIZ`, the through-hole tip pad on both outer layers; two planes lie between F.Cu and B.Cu):

| Net | Layer | Smallest distance | What it is |
|---|---|---|---|
| `BUF_OUT` | F.Cu | 0.15 mm | the guard trace and pins 1 / 2 of U101 (buffer output = guard potential) |
| `−10V` | F.Cu | 0.15 mm | clamp transistor Q102 and pin 4 of U101 with their stub and via (supply, AC ground) |
| `GND` | F.Cu | 0.33 mm | C101, R101, R103 of the input network and their via |
| `+10V` | F.Cu | 0.66 mm | clamp transistor Q101 and pin 8 of U101 with stub and via |
| `GAIN_C` | F.Cu | 1.10 mm | R106 (gain network) and its track to U101 |
| `GAIN_INV` | F.Cu | 1.50 mm | pin 6 of U101 and R106: the inverting node of the same op-amp, driven by the input signal itself |
| `IN_SN` | B.Cu | 1.73 mm | R108 and its track: the switch contact of J101 for the "instrument connected" LED, a DC level (100 kΩ to +5V, 100 nF); the only foreign signal, and it is static |
| `GND` | B.Cu | 2.14 mm | a ground via |
| `PAD_OUT`, `BASS` | F.Cu | 2.20 / 2.34 mm | pins 5 and 7 of U101 (second half of the same op-amp: pad output in, gain-stage output) |

No other net is within 3 mm; `VOL_R` is not in the list any more. `GAIN_C`, `GAIN_INV`, `PAD_OUT` and `BASS` are pins of U101 itself and carry the bass signal; they cannot be further away than the package allows.

**Bypass capacitors moved to their pins (review finding M2, decision D-149).** `v5/capmove.py` searched, for each capacitor, the legal position nearest to its supply pin on both faces (courtyards, 0.17 mm to all foreign copper, inside the board) that can also be connected: straight to the pin, to existing copper of the net, or — plane nets only — with an own via inside the In2.Cu area of the rail. Moved: C309 / C310 to U302, C308 / C307 to U301, C206 to U205 (panel face, opposite the pin), C517 / C518 to U501 (bottom, opposite the pins), C710 to the +5V_SW feed between U705 pin 6 and L701, C642 under RP2040 pins 45 / 50. For C642 `+1V1` had to be brought to B.Cu: `rr.py` laid 5 mm of track and one via from pin 45 and re-laid `SWDIO` for it (18.7 mm, 2 vias; before 17.3 mm, 2 vias). Six new ground vias, one new −10V via. Not moved, with the reason: section 9a.

**Headphone amplifier.** `VHP_P` / `VHP_N` filters 3 mm from the OPA1622, outputs `HP_L` 20.7 mm / `HP_R` 22.6 mm in the Power class, returns straight into the plane beside the jack.

**Boost converter (decision D-137).** `BOOST_SW` runs straight U705.5 → L701.2 (0.4 mm) → D701.2 (1.0 mm), 16.8 mm of copper including the tap to the flying capacitor and the parts inside pads, no via; the `+5V_SW` feed of L701 runs round the left of the inductor.

**R224 / D208, the last connection (attempt 4, decisions D-142, D-143).** R224 (1.8 kΩ, series resistor of the "instrument connected" LED D208, 1.2 mA) is at the left end of the front board, 20 mm from all other +5V_F copper. A +5V_F plane via there splits or necks the −10V_F area in kicad-splitplane (seven positions tried in attempt 3), and a track needs to cross the nets that enclose the LED. Solution: R224 moved from the rear face to the **panel face, directly above D208** (KiCad 61.3 / 138.2; X 24.6, Z 21.3; 0.45 mm high, lower than the LED). Its LED end is now 2.4 mm of track (before: 12.0 mm and one via — one hole less in the planes). Its +5V_F end is **one F.Cu track without any via**, 0.15 mm, 50.0 mm (0.16 Ω, 0.2 mV at 1.2 mA), along the lower edge of the front board to the F.Cu ring of the existing +5V_F plane via at KiCad 102.75 / 144.15. To let it pass, the 14.4 mm run of `F_BUF` along that edge was shifted 0.4 mm inwards (same layer, no via, same length; 0.25 mm edge to edge from the new track, 0.40 mm from `F_PAD`). The neighbour of `F_BUF` over those 14.4 mm is now a DC supply track instead of the board edge. No schematic change.

**Which net was laid by what** (no display: nothing was drawn interactively; decision D-128):

| How | Nets |
|---|---|
| Drawn geometry / explicit coordinates (`route2.py`, `v3/fix*.py`, `v4/fix14_r224.py`) | USB pair; `BOOST_SW` and the `+5V_SW` feed; the escapes at U706 (`VRAW_P` leg, `LDO_EN`, `LDO_SS`); `RUN` / `SWCLK` / `ADC_INT` at the RP2040 corner; `LEDC_A`, the +5V_F feed of R224 and the shifted run of `F_BUF`; single moved vias and segments |
| Grid search under per-net width / layer / via rules (`route.py`), before the autorouter | `IN_TIP`, `IN_A`, `IN_HIZ` (top layer, no via), guard trace, 1.1 V rail, `+5V_SW`, `VRAW_P`, `VRAW_N`; stub + via of every supply pin; ground vias of ICs, decoupling, crystals, connectors; boost output, pump nets, `VBUS`, headphone rails and outputs, crystal nets |
| **Freerouting 2.5.0**, headless (`fr2.py`; telemetry forced off and verified before and after every run, decision D-132; inner layers closed, everything above locked) | all other nets: digital, supervisor and **the remaining analog audio nets** (between op-amps, FFC, converters and jacks) |
| Grid search with connection-level rip-up (`v3/rr.py`, attempt 3) | `MUTE_PWR_C`, `LDO_EN` (rest), `M_T2`, `M_T3`, `I2C_SDA`, `ADC_INT` (rest), and the nets cut and re-laid for them, among them the analog nets `DAC_OL`, `DAC_OR`, `DAC_VNEG`, `F_GAIN_B`, `F_GAIN_W`, `F_PAD`, `F_BASS` |
| `gndfan.py` | ground end of the remaining small parts: stub to an existing ground via within 1.7 mm or an own via |
| Attempt 5: explicit coordinates (`v5/fix20_volr.py`), position search with straight connections (`v5/capmove.py`), `rr.py` for one net | `VOL_R` round the input jack; the stubs and vias of the nine moved bypass capacitors; `+1V1` to C642 and, cut and re-laid for it, `SWDIO` |

**Plainly:** the requirement "route all analog audio nets deliberately, not by autorouter" is met for the input node, the supplies, the headphone outputs and the USB pair, and **not** for the other analog nets. What constrains those is the placement (short point-to-point nets inside each block), the net classes, the solid ground plane directly under the top layer and the fact that the autorouter could not touch the inner layers. Nobody has looked at them one by one (risk P-R1, section 16).

## 9. Hand-over items of the schematic phase, measured

Distances are between the pad of the small part and the pad of the IC or connector on the same net (pad centres, mm; F = top, B = bottom), from `measure.py` on the delivered board.

| Item | Result |
|---|---|
| P1 header | replaced by the FFC (section 6) |
| P2 ACJS-MHOM footprint | verified against Amphenol drawing 55010411-000-1 |
| P3 pot pin order, toggle direction | pin 1 = counter-clockwise end checked on the footprints; lever direction not verified on a part (risk S-R9) |
| P4 U401 exposed pad is `VHP_N` | pad and its five vias on `VHP_N`, 23.0 mm² `VHP_N` island on B.Cu under the part (section 10). R413 4.6, R414 4.6, C409 2.9, Q401 4.6 from pin 8; C405 3.1 / C407 3.2 from pins 2 / 4, all on top |
| P4 TPS2553 `ILIM` parts at the pin | R705 3.0, R707 4.0 from pin 5 (top); R706 / R708 directly under them (bottom, 0.4 / 0.0); Q701 2.5 from R708; C709 5.8, C710 5.7 |
| P4 clamp references as local supplies | VCLP / VCLN are 0.3 mm nets (class Wide) inside the protection block |
| P4 `THRU_SLV` clear of chassis copper | no chassis pour exists; ordinary net, 0.15 mm clearance |
| P5 `GAIN_INV`, C107 / R105 at U101 | C107 2.0, R105 3.6, R106 3.4 from pin 6 (top); `GAIN_INV` 36.0 mm, 0 vias |
| P5 input node | R102 2.8 and R101 3.3 from the tip contact; C102 3.3, R103 2.5, Q101 3.4, Q102 3.3 from pin 3; three input nets on top, 0 vias; guard: section 8 |
| P6 `D_PWR`, `D_MON` (megohm nodes) | parts 0.6 … 4.3 from Q801 / Q803; `D_PWR` 15.3 mm, `D_MON` 9.5 mm, **2 vias each**: "no vias" is not met (section 15) |
| P7 FFC ground pins | each ground pad has a stub and a via to In1.Cu |
| P8 ground on two sections | one In1.Cu zone, web across the middle bridge |
| Chassis bond at the rear edge | R701 3.8, R702 3.8, C701 2.7 from the shell pads of J701; CC resistors 9.0 / 10.8 from the CC pads; U701 2.9 from the D± pads |
| TP601 / TP602 / TP606 | top side: BOOT–GND 2.6 mm, GND–TX 6.6 mm; silkscreen `BOOT`, `GND`, `TX` above their pads |
| R619–R622 at the ADC, R633 at the RP2040 | 3.3 … 4.1 from the ADC pins; R633 4.5 from the RP2040 pin; R631 / R632 1.9 |
| BCK / LRCK | `ADC_BCK` 3.7 mm, `ADC_LRCK` 4.3 mm (ADC to series resistor); `I2S_BCK` 32.5 mm / 2 vias, `I2S_LRCK` 45.7 mm / 4 vias (section 15) |
| Crystals | Y601 3.1 from the ADC pins, Y602 5.4 from the RP2040 pins |
| Boost hot loop | D701 3.7 and L701 3.1 from the switch pin, C714 3.1 from the diode; `BOOST_SW` see section 8. Input capacitor C710 (10 µF) now on the +5V_SW feed 1.25 mm beside it, 5.2 mm from U705 pin 6 and 5.0 mm from the centre of the L701 pad (before 12.2 mm / 18 mm) |
| Distances from the tip contact of J101 (nearest pads) | L701 82.2 mm, U705 80.0 mm, J701 111.1 mm, Y602 70.5 mm, Y601 40.9 mm; U101 to the RP2040 56.4 mm |

## 9a. Supply pin to nearest bypass capacitor, every IC

`hardware/layout/v5/decoup.py` on the delivered board: for every supply pin of every `U*` part (the eight In2.Cu rails and the local rails `VRAW_P/N`, `VHP_P/N`, `+1V1`, `+5V_SW`, `VBUS`, `ADC_LDO`, `DAC_LDOO`, `DAC_VNEG`) the distance from the pin's pad centre to the pad centre of the nearest capacitor between that net and ground. 60 supply pins on 24 ICs; the four CJ431 shunt references (U202, U601, U602, U801) have no supply pin. One row per IC, sorted by its worst pin; the full pin list is `hardware/layout/candidates/attempt5_final_decoup.txt`.

| IC | Type | Supply pins | Worst pin (net) | Its nearest bypass | Distance mm | Other supply pins: pin distance |
|---|---|---|---|---|---|---|
| U706 | TPS7A3901DSCR | 4 | 5 (VRAW_N) | C720 10u | **8.82** | 1 7.3, 6 2.6, 10 2.4 |
| U201 | TLV9304IDR | 2 | 4 (+10V_F) | C201 100n | **8.56** | 11 3.2 |
| U704 | TPS2553DBVR | 3 | 3 (+5V) | C709 1u | **6.06** | 1 4.8, 6 3.0 |
| U705 | TPS61085DGKR | 1 | 6 (+5V_SW) | C710 10u | **5.24** | – |
| U701 | USBLC6-2SC6 | 1 | 5 (VBUS) | C702 100n | **5.14** | – |
| U604 | PCM5102APWR | 5 | 5 (DAC_VNEG) | C623 2u2 | **4.67** | 18 3.2, 8 1.8, 1 1.5, 20 1.4 |
| U603 | PCM1865DBTR | 4 | 11 (ADC_LDO) | C618 100n | **4.59** | 13 2.8, 14 2.2, 8 2.1 |
| U302 | OPA1678IDGKR | 2 | 4 (-10V_F) | C310 100n | **4.36** | 8 1.7 |
| U401 | OPA1622IDRCR | 3 | 11 (VHP_N) | C408 100n | **4.09** | 4 2.3, 2 2.0 |
| U301 | OPA1678IDGKR | 2 | 8 (+10V_F) | C307 100n | **4.00** | 4 1.8 |
| U605 | RP2040 | 12 | 23 (+1V1) | C644 100n | **3.78** | 42 3.6, 33 3.1, 10 2.9, 1 2.9, 49 2.8, 44 2.8, 48 2.8, 43 2.8, 22 2.8, 50 1.8, 45 1.1 |
| U205 | LM393DR2G | 1 | 8 (+5V_F) | C206 100n | **3.34** | – |
| U703 | LP5907MFX-3.3 | 3 | 1 (+5V) | C705 1u | **3.02** | 3 2.7, 5 0.1 |
| U101 | OPA1678IDGKR | 2 | 8 (+10V) | C105 10u | **2.88** | 4 2.8 |
| U501 | OPA1678IDGKR | 2 | 4 (-10V) | C518 100n | **2.72** | 8 0.6 |
| U204 | LM393DR2G | 1 | 8 (+5V_F) | C207 100n | **2.39** | – |
| U203 | LM393DR2G | 1 | 8 (+5V_F) | C208 100n | **2.32** | – |
| U802 | LM393DR2G | 1 | 8 (+5V) | C805 100n | **2.03** | – |
| U702 | LP5907MFX-3.3 | 3 | 1 (+5V) | C703 4u7 | **0.80** | 3 0.1, 5 0.1 |
| U606 | W25Q16JVSSIQ | 1 | 8 (+3V3) | C645 10u | **0.31** | – |
| U503 | OPA1692IDR | 2 | 4 (-10V) | C524 100n | **0.05** | 8 0.0 |
| U502 | OPA1692IDR | 2 | 4 (-10V) | C514 100n | **0.05** | 8 0.0 |
| U804 | LM393DR2G | 1 | 8 (+5V) | C817 100n | **0.03** | – |
| U803 | LM393DR2G | 1 | 8 (+5V) | C806 100n | **0.03** | – |

**Summary:** 40 pins ≤ 3 mm, 14 pins between 3 and 5 mm, **6 pins above 5 mm**. Before attempt 5 the worst were U302 22.9 / 18.8 mm, U301 13.5 mm, U705 11.6 mm, RP2040 pins 45 / 50 10.4 / 9.8 mm, U501 7.3 … 14 mm.

**The six pins above 5 mm, one by one:**

| Pin | Distance | Why it is not closer | Assessment |
|---|---|---|---|
| U706 pin 5 (`VRAW_N`), C720 10 µF | 8.82 mm | the capacitor lies **in line** on the 0.5 mm feed track (the current passes its pad before it reaches the pin). The nearest free 0805 position is 5.2 mm away on the bottom and cannot be connected without re-laying `LDO_EN`, `LDO_SS` and the raw-rail escapes at U706 — the corner that needed three fix stages in attempt 3 | LDO input, no switching current. **Open weakness**: check the LDO for stability and the −10 V rail for ripple on the bench; move C720 / C722 by hand in KiCad if the area is re-routed |
| U706 pin 1 (`VRAW_P`), C722 10 µF | 7.33 mm | same | same |
| U201 pin 4 (`+10V_F`), C201 100 nF | 8.56 mm | meter rectifier (quad op-amp, not in the audio path) at the lower left of the front board. Its pin 4 is fed by a 0.3 mm track along the lower edge; under the IC that edge strip is full (two vias of `M_O1`, one of `M_DET`, a ground via, `F_CONN_K`). No legal position within 7.5 mm on the rear face. On the panel face the capacitor would need a +10V_F via, and a +10V_F via there makes kicad-splitplane neck the −10V_F area (tested at 72.6 / 146.2 and 70.9 / 145.0) | pin 11 (−10V_F) has C202 at 3.2 mm. **Open weakness**: the meter may show a little more supply noise; no effect on the audio path |
| U704 pin 3 (`+5V`), C709 1 µF | 6.06 mm | pin 3 is the **enable** input of the TPS2553, tied to the input rail; the supply pin (pin 1) has C707 at 4.8 mm | not a supply pin; no action |
| U705 pin 6 (`+5V_SW`), C710 10 µF | 5.24 mm | C710 was moved from 12.2 mm to the feed track between the IN pin and the inductor; the positions tried nearer the pin (aim points 133.75 / 76.2 and 134.5 / 76.0) give 5.1 mm and are further from the inductor | the ripple current of the boost flows capacitor → L701 (5.0 mm to the pad centre, about 3 mm to the pad edge); bench: 1.2 MHz ripple on `+5V_SW` and the raw rails |
| U701 pin 5 (`VBUS`), C702 100 nF | 5.14 mm | USBLC6-2 ESD array at the receptacle; pin 5 is its clamp rail, C702 sits at the VBUS pins of J701 | no supply current; no action |

**RP2040 core rail (`+1V1`).** Pin 45 (regulator output) has C642 (1 µF) at 1.1 mm and pin 50 (core) the same capacitor at 1.8 mm, both through 5 mm of 0.15 / 0.2 mm track and one via to the bottom side; pin 23 has C644 (100 nF) at 3.8 mm and C643 (100 nF) behind it at 5.5 mm. The hardware design guide asks for 1 µF at pin 45 and 100 nF at each core pin; **C643 could not be placed at pin 50** — no legal 0603 position within 4.5 mm on either face once C642 is there (the bottom side under that corner holds the +3V3 capacitors C633 / C635). Pin 50 is served by the 1 µF. Bench: core rail at pins 45 / 50.

**Between 3 and 5 mm** (14 pins): U302 pin 4 4.4 mm and U301 pin 8 4.0 mm (free positions exist at 2.5 / 2.7 mm on the panel face, but the search found no connection for them there), U205 pin 8 3.3 mm, U604 / U603 regulator and charge-pump pins 3.3 … 4.7 mm, U401 pin 11 4.1 mm (second `VHP_N` pin; pin 4 has 2.3 mm), RP2040 +3V3 pins 3.1 … 3.6 mm, U704 pins 1 / 6, U703 pin 1, U201 pin 11.

## 10. Thermal

- **OPA1622 (U401)**: the exposed pad is on `VHP_N` as the datasheet requires, with five vias to a `VHP_N` copper island on the bottom layer (filled, one piece of 23.0 mm², no clearance item against `GND` in the DRC); it is not connected to ground. Worst-case dissipation about 0.3 W (schematic notes §6).
- TPS7A39 (U706): thermal pad on ground with vias into In1.Cu; about 0.25 W at full load.
- TPS61085 / SS14: about 0.2 W together; wide copper on the switch node and output, ground vias at the output capacitors.
- No part needs more than the planes provide; nothing that gets warm sits under the electrolytic capacitors.

## 11. 3D models and STEP [deliverable 5]

The KiCad 3D library is not installed and the EasyEDA models have their own origins. `stepfit.py` finds the pins of each EasyEDA model, matches them to the through-hole pads of the KiCad footprint, and `stepapply.py` writes the model in footprint coordinates to `hardware/lib/bassface.3dshapes/`; the footprints reference these files with zero offset and rotation (decision D-131).

| Part | Model | Pads matched | Pin error | Check against dimensions |
|---|---|---|---|---|
| NMJ6HCD2 (J101, J401) | EasyEDA | 6 / 6 | 0.00 mm | body 18.2 mm wide, 15.6 mm high (drawing 18.2 × 15.67) |
| NC3MAAH (J505) | EasyEDA | 4 / 6 (two pads are unplated pegs) | 0.24 mm | flange 20.5 mm in front of the pin row, 25.4 mm high |
| RK09L pots (RV301–RV303) | EasyEDA RK09L1140A5P | 5 / 5 single, 5 / 8 dual | 0.16 mm | **shaft cut to 20.0 mm** (the model is the 25 mm version); **the dual-gang parts use the single-gang body** (theirs is about 2.5 mm deeper: use `panel_positions.json`, risk P-R2) |
| TYPE-C-31-M-12 (J701) | EasyEDA | 6 / 6 | 0.01 mm | shell 8.94 × 3.25 mm |
| 2MS1 / 2MD3 toggles (SW301, SW302) | EasyEDA | 3 / 3, 6 / 6 | 0.00 mm | seating plane = model z 0; lever tip 22.6 mm above the board |
| SK12D07VG4 (SW501) | EasyEDA | 5 / 5 | 0.05 mm | 8.6 × 4.4 mm body |
| ACJS-MHOM (J501–J504) | **envelope built from the Amphenol drawing** (no vendor model): body 22.0 × 15.75 × 12.7 mm, axis 6.5 mm above the board, bush Ø 9.5 × 8 mm | – | – | |
| TPS7A39 (U706) | plain 3 × 3 × 0.8 mm body | – | – | |

Exports of the delivered board (`kicad-cli pcb export step --subst-models`, no "could not add" / error / warning line in the three logs), read back with CadQuery (`hardware/layout/v4/stepinfo.py`):

| File | Solids | Bounding box (file frame, mm) |
|---|---|---|
| `hardware/bass-interface.step` | 595 | x 3.23 … 116.70, y −25.70 … 105.00, z −2.40 … 27.00 (113.47 × 130.70 × 29.40); board body x 3.30 … 116.70, y −25.70 … 96.70, z 0 … 1.52 |
| `hardware/step/main.step` | 460 | x 3.23 … 116.70, y 0.05 … 105.00, z −2.40 … 27.00; board body 113.40 × 93.40 × 1.52 |
| `hardware/step/front.step` | 136 | x 8.50 … 111.50, y 12.10 … 36.10, z −2.19 … 24.23; board body 103.00 × 24.00 × 1.52 |

493 footprints, 468 of them reference a model, all model files exist; the 25 without a model are the 19 test pads and 6 fiducials (bare copper). 460 + 136 = 595 + 1 (the board body is one solid in the panel and two in the section files). The 105.0 mm in y is the bushing of the rear jacks reaching through the rear panel; 0.05 mm the nose of the front jacks.

## 12. Silkscreen

- Main board, top: "bass-(inter)face · prototype v1" 1.5 mm and "2026-11-20  main board" 1.2 mm near the front edge, free of pads and outlines.
- Front board, panel face, top left between SW301 and the Gain pot: "bass-(inter)face · prototype v1 · 2026-11-20" 0.9 mm. On the rear face no strip of 33 mm is free of pads; the line was moved to the panel face in attempt 4 (`v4/silkplace.py`), where it is readable until the board is mounted behind the panel.
- Test-pad labels `TX`, `BOOT`, `GND`, `RX` moved to the free side of their own pad (above it); `RUN`, `DIO`, `CLK` unchanged. None touches a pad or another silkscreen item any more.
- Reference designators that lay on pads are hidden (attempt 3); the assembly data come from the position file, not from the silkscreen.

## 13. Result (measured on the delivered board)

| | |
|---|---|
| Gate DRC, with `--refill-zones` and without | **exit code 0 both: 0 violations, 0 open connections, 0 parity issues** |
| DRC at warning level (fills as stored) | **39 warnings**, 0 parity warnings (section 14) |
| kicad-splitplane | **exit code 0**, 89 seeds, eight areas, no neck |
| Stored zone fills | 10 of 10 copper zones, each one piece: `VHP_N` island 19.7 mm², `GND` 11 592 mm², In2.Cu see section 7 |
| Gerber check | plain export of In1 / In2 = `--check-zones` export |
| `phase.py check pcb` / `check schematic` | 12/12 · 149/149 |
| Tracks | 5078 segments: F.Cu 2403, B.Cu 2675, none on the inner layers. By width: 0.15 mm 3049 · 0.2 mm 349 · 0.225 mm 35 · 0.25 mm 393 · 0.26 / 0.28 mm 5 · 0.3 mm 1049 · 0.4 mm 45 · 0.5 mm 150 · 1.0 mm 3 (many are short pieces from the grid search) |
| Vias | 666, all 0.6 mm pad / 0.3 mm drill; 214 of them ground |
| Parts | 487 schematic parts + 6 fiducials; per side: section 5 |

## 14. Remaining DRC warnings, by class

| Class | Count | What they are | Action |
|---|---|---|---|
| Silkscreen near / over the board edge | 27 | body outlines of the edge-mounted connectors and switches (ten connectors, SW301, SW302, SW501) that overhang the edge by design | none: the manufacturer clips silkscreen at the edge |
| Via connected on one layer only | 5 | the five plane-only +10V vias along the front edge (section 7) | deliberate |
| Silkscreen over pads | 6 | library outline of SW301 over two of its own pins; outline of SW501 over the pads of R704 next to it; outline of J301 over the two pads of C206, which now sits 0.5 mm beside the connector on the panel face | none: clipped by the solder-mask opening; no text involved |
| Track with unconnected end | 1 | open end of the `BUF_OUT` guard trace (section 8) | deliberate |

Unchanged against attempt 4 except the two J301 / C206 items. The leftovers of the capacitor moves (old stubs) were removed with `v5/clean5.py`, which trims a dead end back to the last attachment instead of deleting the segment; the gate DRC was run after every round. Removed in attempt 4: 5 silkscreen overlaps and 6 silkscreen-over-pad items of board texts; 6 "footprint library not in the table"; leftover track pieces on `+3V3`, `MCU_XSMT`, `DAC_OL`; 199 parity warnings (footprint fields copied from the schematic).

## 15. Known weaknesses

| Item | Measured | Why it is as it is | Consequence |
|---|---|---|---|
| **Analog nets laid by the autorouter / rip-up search** | see table in section 8; e.g. `DAC_OL` 16.7 mm / 4 vias, `DAC_OR` 24.1 mm / 2 vias, `F_BASS` 57.5 mm / 3 vias, `F_GAIN_B` 35.8 mm / 1 via | no interactive routing possible in this run | detours and layer changes a hand layout would not have; possible parallel runs next to digital nets. Risk P-R1 |
| `D_PWR`, `D_MON` (megohm nodes of the supervisor) | 15.3 mm / 2 vias, 9.5 mm / 2 vias | D804 lies beyond a B.Cu bundle from Q801 / D803 / C811; the parts of `D_MON` are on both faces and the −10V track runs between Q803 and C812 | more leakage path than "no via"; both are slow DC nodes 75 mm from the switch node. Fix = re-placing four parts |
| I²S clocks | `I2S_BCK` 32.5 mm / 2 vias, `I2S_LRCK` 45.7 mm / 4 vias (the placement would allow 20–25 mm) | LRCK goes round the via of `I2S_DO2` (12 mm loop) | bit-clock edges of a few MHz over unbroken ground: no signal-integrity problem expected, but more radiating length than needed |
| Hi-Z guard ring | partial: 31.6 of 37.8 mm | pads of the input cluster leave no room for the rest | where the ring is open the node faces its own network and U101; the nearest foreign signal is the static `IN_SN` line on B.Cu at 1.7 mm from the through-hole tip pad (table in section 8) |
| Bypass capacitors further than 5 mm | U706 pins 1 / 5 (7.3 / 8.8 mm), U201 pin 4 (8.6 mm), U705 pin 6 (5.2 mm); C643 not at RP2040 pin 50 | section 9a | bench checks named there; hand re-work of the U706 corner would fix the first |
| `VOL_R`, `VOL_L` | 156.4 mm / 6 vias, 69.3 mm / 5 vias | `VOL_R` runs round the front edge of the main board; no shorter route without passing the gain stage | line level from a buffer; more pickup area than needed. Bench: crosstalk playback → bass track at +40 dB gain |
| `F_GAIN_W` beside LED lines on the front board (review N1), mix wipers beside LED anode lines (N2) | 0.15 … 0.30 mm for a few mm each | not re-routed in attempt 5: the front board is where kicad-splitplane reacts to every via move | possible click of a few mV at the gain-stage output when the amber / red LED switches; bench: listen at +40 dB gain while the meter toggles |
| `ADC_1P` 13.7 mm against `ADC_1M` 47.1 mm; `ADC_2` 66.6 mm / 3 vias; `BUF_OUT` 96.5 mm (review N4) | – | autorouter | less common-mode rejection at the differential ADC input than a paired route; bench: noise floor and hum of the bass channel |
| `LDO_EN` | 77.3 mm, 5 vias | laid in free space after the escape at U706 was opened | static enable line with R817 / C808 on the net; a long line into the enable pin of the LDO |
| `ADC_INT`, `I2C_SDA` | 41.5 mm / 6 vias, 55.9 mm / 6 vias | joined by rip-up in attempt 3 | slow lines; cosmetic |
| +5V_F feed of R224 | 50 mm of 0.15 mm track along the lower edge of the front board, beside `F_BUF` for 14.4 mm | section 8 | DC only; none expected |
| Front-board product line on the panel face | section 12 | no room on the rear face | hidden once mounted |
| Standard instead of Economic PCBA | section 5 | board size | cost |

## 16. What to inspect in KiCad before ordering

0. Press B (fill all zones) and look at In1.Cu and In2.Cu: the picture must not change (the fills are stored). `hardware/splitplane_preview.png` shows the eight areas.
1. **Analog nets one by one** (risk P-R1): highlight the nets of the sheets `input`, `mix_monitor`, `headphone`, `outputs` and the DAC / ADC analog pins; re-route by hand what runs beside I²S, QSPI, the crystal nets or the switch node, and remove needless vias (`DAC_OL`, `F_BASS`, `F_GAIN_B`). Follow `VOL_R` round the board; look at `F_GAIN_W` against the `LED*` nets on the front board (KiCad X 75–90 / Y 128–141) and at `ADC_1P` / `ADC_1M`.
1a. The U706 corner (KiCad X 133–146 / Y 47–61): C720 / C722 and the raw rails; RP2040 pins 45 / 50 with C642 on the bottom; U201 pin 4.
2. `D_PWR` / `D_MON`: decide whether to re-place D804 and the bottom-side parts of `D_MON` to get both nodes onto one layer.
3. `I2S_LRCK`: shorten the loop at KiCad X 98.6 … 104.
4. In2.Cu: look at the eight areas (`hardware/splitplane_preview.png`), especially the long narrow parts of −10V and +5V (risk P-R5) and the front-board stripes.
5. The front board around D208 / R224 and its lower edge (new in attempt 4): `F_BUF`, the +5V_F track and the board edge.
6. Silkscreen on both boards after any change; mechanical seating planes against real parts (risk P-R2) before the enclosure is ordered.

After any edit: gate DRC, kicad-splitplane on the final copper (`hardware/layout/finish.py split`), **fill and save** (`hardware/layout/v5/fillsave.py`), then `hardware/layout/v5/finalize5.sh` (README) — it refuses a board whose stored fills are stale.

## 16a. Hand-over to the JLCPCB phase

- **Gerber export must use `--check-zones`** although the fills are stored, and the In1 / In2 files must be looked at before zipping (size about 745 kB / 796 kB; In2 without zone copper is about 27 kB).
- Standard PCBA, both faces (section 5).
- **SMD parts beside through-hole solder joints** (review N6): 29 SMD parts have a pad within 1.4 mm (edge to edge) of a through-hole pad on the face where that joint is soldered (`hardware/layout/v5/thtnear.py`; the review counted 33 with a slightly wider limit). Wave or selective soldering is not possible there; the through-hole parts must be hand-soldered or the order will be queried:

```
J501   C505 (1.28), Q502 (1.36), R507 (1.36)
J502   C511 (1.28), Q504 (1.31), R514 (1.23), R515 (1.38)
J503   C520 (1.28), Q505 (1.23)
J504   C527 (1.23), R531 (1.39)
J505   C532 (1.38), C533 (1.38), R536 (1.35)
RV301  C201 (1.33), R204 (1.38), R209 (1.27), U201 (1.35), U204 (1.35)
RV302  R211 (1.39), R216 (1.28), R220 (1.25), U202 (1.28), U205 (1.35)
RV303  C310 (1.23), R309 (1.38), U302 (1.28)
SW301  R304 (1.33)
SW302  R311 (1.34)
29 SMD parts within 1.4 mm of a through-hole solder joint on their face
```

- The two sections are one outline joined by mouse-bite bridges (risk P-R6); the front section has no fiducials of its own.
- Check that the "·" of the silkscreen text plots correctly.

## 17. History in one paragraph

Attempt 1 (2026-11-19) ended with an unfinished board at 95 mm depth. Attempt 2 rebuilt placement, plane plan and routing flow at 100 mm depth (decisions D-121 … D-133) and ended with 1 clearance error, 9 open connections and two plane necks. Attempt 3 (D-134 … D-141) closed all but one connection by local, scripted changes with a connection-level rip-up tool and brought kicad-splitplane to exit code 0. Attempt 4 (D-142 … D-146) closed the last connection (R224) and cleaned the warnings, but delivered the file with stale zone fills. Attempt 5 (D-147 … D-152) stores the fills, moved `VOL_R` away from the input jack, moved nine bypass capacitors to their pins and took the supply copper out of the break-off bridges. The stage-by-stage record is in `hardware/layout/README.md`, `hardware/layout/v3/STAGES.md`, `v4/STAGES.md` and `v5/STAGES.md`.
