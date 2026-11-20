# bass-(inter)face · prototype v1 — Enclosure notes

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 08 – Enclosure design notes (SPEC 30, 31, 32; Phil. Compact, Cost, Branding, Version marking; deliverable 8) |
| Phase / date | enclosure · 2026-11-20 |
| Sources | `enclosure/*.py` (CadQuery; `enclosure/build.py` regenerates everything), parameters from `hardware/panel_positions.json` |
| Results | `enclosure/out/enclosure.step`, `pcb_placed.step`, `hardware.step`, `fit_report.md`, drilling drawings (`*_drilling.dxf`, `*_drawing.pdf`), `label_layout_*.svg`, `mockup_front.png`, `mockup_back.png` |
| Order package | `enclosure/order/` (four STEP files, drawings, marking artwork, order settings, cost estimate, hardware list) |

![Mock-up, front](../enclosure/out/mockup_front.png)
![Mock-up, rear](../enclosure/out/mockup_back.png)

The mock-ups are rendered from the real part solids, the board parts that show through the openings, the bought hardware and the marking outlines of the order files (`enclosure/render_mockup.py`, Blender 5.3, Cycles).

## 1. Process: recap and final choice [30]

The comparison is in `03_enclosure_concept.md` §2 (decision D-028); it was re-checked against the finished board and stands.

| | Sheet metal, 2 bent parts | CNC unibody + lid | **CNC, 4 simple parts (chosen)** |
|---|---|---|---|
| Look and feel | bend radii, corner seams, 2 mm edges | best | flat faces, crisp chamfers, visible screws: a machined instrument |
| Weight | 5052 2 mm ≈ 150 g (slides and tips); steel has no anodised finish | ≈ 350 g | **393 g**, floor thickness free |
| Precision | ±0.3 mm per bend on two faces carrying 28 openings | ±0.1 mm | ±0.1 mm, each panel is a flat plate drilled in one set-up |
| What the finished board adds | the three pots need **2.1 mm deep pockets** and the light pipes a 2.0 mm panel: not possible in bent sheet | jack bushings on both ends: cannot be assembled | pockets and the recessed USB bay are ordinary milled features |
| Cost per set at 5 sets (estimate) | ≈ 35 – 50 USD | ≈ 90 – 130 USD | **≈ 103 USD** |
| Lead time (published) | 2 – 5 business days | from 3 business days | from 3 business days + finish |

**Choice: CNC machining in aluminium 6061, four 2.5-D parts, bead-blasted and black anodised, laser-marked.** Sheet metal would save about 55 USD per unit; it is rejected because it cannot hold the panel-part alignment, is too light in aluminium, cannot take the pot pockets the board needs, and looks like a project box.
Inside the CNC process cost is cut by: four part numbers only; no closed deep pocket (the tray is an open channel); each panel machined from one face; the board bosses machined with the channel instead of four standoffs; no foot recesses (one set-up less); button-head screws instead of countersinks; ISO 2768-m with only five tighter dimensions; one material and one finish batch; contact areas made by the marking laser instead of masking (D-180 … D-188).

## 2. Final dimensions and what limits them (Phil. "Compact")

**120 × 40 × 100 mm (W × H × D)** without feet (3.5 mm), connector bushings at the rear (5 mm), toggle levers (11.7 mm) and knobs (23.5 mm). These are the upper limits of the SPEC; each is set by the board and could not be reduced:

| Dimension | Value | Limited by |
|---|---|---|
| Width | 120.0 | main board 113.4 + 2 × 0.6 clearance + 2 × 2.7 wall. The board width is the rear connector row: 0.53 mm wall–Line L, 0.50 mm between the jack bodies (16.25 mm pitch), 1.9 / 1.3 / 1.7 / 1.8 mm round XLR, lift switch and USB-C (fit report F6) |
| Depth | 100.0 | main board 93.4 + 2 × 0.3 + 2 × 3.0 panel; the board depth is front jack (27 mm) + routing strip + rear jacks (22 mm), D-123 |
| Height | 40.0 | floor 6.0 + bosses 3.5 + board 1.6 + XLR housing 25.5 (highest point Z 36.58) + 0.4 → lid underside Z 37.0, lid 3.0, with a 1 mm relief over the XLR boss. The toggle above the front jack (top Z 35.57) and the front board (Z 36.1) need the same height |
| Wall / floor / lid / panels | 2.7 / 6.0 / 3.0 / 3.0 | walls: 0.5 mm to the Line L jack; floor: mass and M3 threads in the end faces; panels: toggle bushing (5 mm) = 3 mm panel + 2 mm nut |

Going smaller would need a narrower rear pitch (plugs collide), a lower XLR (there is none for PCB mounting) or a thinner floor (less mass, no thread). None is acceptable under the philosophy.

## 3. Parts

| No. | Part | Envelope | Mass | Features |
|---|---|---|---|---|
| BIF-P1-01 | **Tray** | 120 × 94 × 37 | 227 g | floor 6 mm, two walls 2.7 mm, open channel 114.6 × 31; four board bosses Ø 7 × 3.5 joined to the walls (R5.5), M3 × 6; 2 × M3 × 6.5 in each end face; C0.8 on the two lower edges; underside: version line and four foot rings (laser) |
| BIF-P1-02 | **Lid** | 120 × 93.9 × 9 | 102 g | plate 3 mm; two rails 3.5 × 6 with a 5 × 8 thread boss at each end (M3 × 5.5); relief 1.0 deep over the XLR boss; C0.8 on the two upper edges; no marking |
| BIF-P1-03 | **Front panel** | 120 × 40 × 3 | 33 g | 17 through holes (2 jacks Ø 11.4, 2 toggles Ø 5.2, 3 pots Ø 9.4, 6 light pipes Ø 2.92, 4 screws Ø 3.4); inside: 3 pot pockets 13.2 × 12.3 × 2.1, 2 light-pipe reliefs 1.0 deep; outside: labels |
| BIF-P1-04 | **Rear panel** | 120 × 40 × 3 | 31 g | 11 through holes (3 jacks Ø 10.0, Thru Ø 12.9, XLR Ø 22.0, 2 × Ø 3.2, 4 screws Ø 3.4); outside: recessed bay 21.3 × 7.2 × 2.1 with USB slot 9.64 × 3.90 and lever slot 5.5 × 2.5; labels and 7 contact rings |
| | **Aluminium, total** | | **393 g** | |

Bought hardware (`enclosure/order/hardware_parts.csv`): 8 panel screws M3 × 8 (button head, black), 4 board screws M3 × 6, 4 feet 3M SJ5012, 3 knobs, 3 pot nuts M9 × 0.75, 2 M5 washers, 6 light pipes Bivar PLP2-350, 1 insulating shoulder washer, 2 XLR screws ST2.9 × 9.5 with 2.5 mm spacers, nuts of toggles and rear jacks, FFC jumper.

Exact masses are in `enclosure/out/fit_report.md` §7.

## 4. Front panel: how the front board meets it

The front board carries toggles, pots and LEDs on one face, 8.0 mm behind the inner panel face (`panel_positions.json`). Measured on the part models and checked against the manufacturers' drawings, the parts do **not** all end at that plane (fit report §6):

| Part | Above the front board | Consequence in the panel |
|---|---|---|
| Toggles (Dailywell 2MS1 / 2MD3) | body 6.78 mm, thread from 8.0 to 13.0 mm | Ø 5.2 hole; the bushing stands 2.0 mm in front of the panel (nut 1.8 mm). A **1.0 mm M5 washer** sits on the neck behind the panel |
| Pots (Alps RK09L, vertical; single and dual) | mounting face **10.0 mm** (Alps drawing; model 10.08), M9 × 0.75 bushing 7 mm, shaft end 30 mm (L1 = 20 mm) | **pocket 2.1 mm deep** on the inside (floor 0.9 mm), Ø 9.4 hole, M9 nut outside. The bushing stands 6 mm, the shaft 19 mm in front of the panel |
| LEDs 0603 | top 1.18 mm | light pipe ends 0.92 mm above them |
| J301 (FFC), C206, R224 | up to 2.6 mm | 5.4 mm of air to the panel: no relief needed. R224 is 2.7 mm above the centre of D208; the light pipe (Ø 2.8) ends 0.9 mm in front of the board and does not touch it |

`panel_positions.json` lists the pots with 6.5 / 9.05 mm body height and Ø 7.5 mm holes; that would leave the M9 bushing no way through the panel and is corrected here (D-181, risk E-R1).
**The three pot faces on the pocket floors are the datum of the front board** (D-182): tightening the toggle nuts pulls the board forward until the pots seat; the washers stop the ears 0.2 mm before they would bend. Each pot is then clamped with its own nut.

Knobs: catalogue aluminium knobs for a 6 mm D shaft, Ø 13 × 17 mm (Gain, Mix) and Ø 19 × 17 mm (Volume), bore at least 13 mm deep. They sit 6.5 mm above the panel, over the nut and the end of the bushing; the knob faces are 23.5 mm in front of the panel. Edge-to-edge spacing: Gain–Mix 8.5 mm, Mix–Volume 8.0 mm, Gain to a 16 mm plug in the input jack 7.0 mm, Volume to a plug in the phones jack 8.5 mm (F7). A 15 mm shaft variant of the pots would lower the knobs by 5 mm (v2, E-R1).

Front jacks: the Neutrik nose (Ø 10 in the model) enters a Ø 11.4 hole centred on the **model's** nose axis, Z 19.32 (JSON: 18.63), and ends 0.05 mm behind the outer face; the body shoulder rests on the inner face. With the model's 3 mm nose there is no room for a nut (E-R3).

## 5. Rear panel

| Opening | Size | Part | Notes |
|---|---|---|---|
| Line L, Line R, Sub | Ø 10.0 | Amphenol ACJS-MHOM, bushing 3/8-32 (9.53 mm), 8 mm long | body on the inner face, nut outside on a bare ring: these three nuts are the chassis bond |
| Thru | Ø 12.9 | same jack | insulated: nylon shoulder washer outside (shoulder Ø 12.7 in the hole), 1.6 mm of air round the bushing, no bare ring (D-186) |
| XLR | Ø 22.0 at X 82.15, **Z 23.78** | Neutrik NC3MAAH | axis from the placed model (JSON: Z 20.1). The barrel (Ø 21.8) ends flush with the inner panel face, the flange is 2.7 mm behind it: a cable connector (Ø 19) passes the hole with 1.5 mm all round and plugs in 3 mm deeper than on a flange-mounted connector. Two Ø 3.2 holes at (72.25, 13.88) and (92.05, 33.68) for ST2.9 × 9.5 screws with 2.5 mm spacers into the housing (D-184, E-R2) |
| Recessed bay | 21.3 × 7.2, 2.1 deep, R2 | – | one recess for USB-C and the lift switch (D-185) |
| USB-C slot | 9.64 × 3.90, R1.6, in the bay floor | HRO TYPE-C-31-M-12, shell 8.94 × 3.20 | mouth 2.05 mm behind the outer face, flush with the bay floor; the bay takes the largest overmould of the Type-C specification (12.35 × 6.5) with 0.35 mm all round |
| Lever slot | 5.5 × 2.5, in the bay floor | SK12D07VG4, lever 2.0 × 1.5, travel 2.0, 2.6 long | lever 1.7 mm above the bay floor, 0.4 mm below the outer face: reachable with a fingertip, not moved by accident. The STEP model has no lever; its size is from `panel_positions.json` |

## 6. Light pipes [Front panel; 31]

Six **Bivar PLP2-350** rigid press-fit light pipes (clear polycarbonate): pipe Ø 2.8 mm, press ribs Ø 3.1 mm, flat flange Ø 3.3 × 0.8 mm, 8.9 mm long. Data sheet (PLP2-XXX rev. Y): mounting hole Ø 0.115 in +0.003/−0.002 = **Ø 2.92 +0.08/−0.05 mm**, panel 1.2 – 2.36 mm.
The 3 mm panel is therefore thinned to 2.0 mm from the inside: one slot-shaped relief 4.5 × 22.5 mm behind the five meter LEDs (pitch 4.5 mm) and one Ø 4.5 mm relief behind the "instrument connected" LED. The pipes are pressed in from the front after anodising; no glue, no sticker, nothing for JLCCNC to do but drill.
The pipes end 0.92 mm above the LED tops (Bivar recommends a small gap). Neighbouring pipes are 1.7 mm apart; a little cross-talk between meter steps is possible and harmless.

## 7. How the boards are fixed

- **Main board:** lies on the four tray bosses (top at Z 9.5 = underside of the 1.6 mm board; top face at Z 11.1) and is held by four M3 × 6 pan-head screws through its unplated Ø 3.6 holes (±0.3 mm float). Nearest component to a screw head 1.58 mm; nearest bottom-side part to a boss 1.22 mm; lowest solder pin 1.18 mm above the floor.
- **Datum in X / Z:** the rear panel. The bushings of Line L, Line R and Sub sit in Ø 10.0 holes and are clamped with their nuts; the tray follows through the panel screws.
- **Front board:** hangs on the front panel (two toggle nuts, three pot nuts), 1.0 mm above the main board; the FFC is its only link to the main board. The board passes over the front jacks (0.53 mm above their bodies, F4) and beside the lid rail bosses (0.70 mm, F5).
- **Lid:** no screws of its own; held by the four upper panel screws in its rail ends. It is 0.1 mm shorter than the tray so that the panels clamp on the tray.

Assembly order (details belong to `09_assembly_guide.md`):
1. Cut the front board from the main board, file the bridges. Press the six light pipes into the front panel from outside.
2. Front board to front panel: washers on the toggle necks, toggles and pots through the panel, toggle nuts hand-tight until the pot faces seat in their pockets, then the three pot nuts.
3. Pre-form the FFC (2.5 mm rod) and plug it into J301.
4. Rear panel onto the main board: jack bushings and USB shell through their openings; nuts on Line L, Line R, Sub; shoulder washer and nut on Thru; XLR screws with spacers, gently.
5. Slide the front panel assembly onto the two front jack noses from the front (nothing on the main board is in the way: no part stands in the strip under the front board), plug the FFC into J302.
6. Lower boards and panels into the tray; four board screws; four lower panel screws.
7. Lid on (rails between the walls), four upper panel screws. Knobs, feet on the rings.

Opening the unit later: four upper screws.

## 8. Grounding, chassis bonding, anodising

Anodising insulates, so every contact is designed (architecture §9, layout §8: `CHASSIS` joins `GND` at the rear edge only):

| Contact | How |
|---|---|
| Board ground → rear panel | sleeve bushings of **Line L, Line R, Sub**: their nuts sit on laser-ablated bare rings (Ø 12.4, hidden under the 12.7 mm nuts) on the **outside** face. The jack body inside is plastic, so the concept's inside rings would have touched nothing (D-187) |
| Rear / front panel → tray and lid | eight M3 button-head screws: head on a bare ring (Ø 5.2 under a Ø 5.7 head), thread free of anodising (plugged or re-tapped; order remark) |
| Thru jack | **insulated**: Ø 12.9 hole, shoulder washer, no ring; the 10 Ω in its sleeve stays effective |
| XLR | plastic housing; its shell contact is soldered to `CHASSIS` on the board. The two fixing screws carry no current |
| USB-C shell | soldered to `CHASSIS`; does not touch the panel (0.35 mm slot clearance) |
| Front jacks | plastic noses, insulated (assumption A16) |

No masking is ordered: the rings are part of the laser-marking artwork (filled areas) with the note "down to bare metal". JLCCNC states a marking depth of 0.03 – 0.1 mm; the anodic layer is 10 – 15 µm. Fallback if the rings are not conductive: scrape them with a fibre-glass pen (they are hidden) and run a tap through the threads. Target after assembly: < 0.1 Ω between any two enclosure parts and the USB shell (test plan; risk E-R6).

## 9. Mass and stability (Phil. "heavy enough … grippy rubber feet")

| | Mass |
|---|---|
| Tray / lid / front panel / rear panel | 227 / 102 / 33 / 31 g = **393 g** (6061, 2.70 g/cm³, from the solids) |
| Both boards with all parts (estimate: 37 g FR-4, ≈ 55 g connectors, ≈ 25 g pots and switches, rest) | ≈ 150 g |
| Knobs, screws, nuts, feet (estimate) | ≈ 40 g |
| **Complete unit** | **≈ 0.58 kg** |

No ballast insert: there is no room under the board (1.2 mm between pins and floor) and the 6 mm floor (≈ 175 g) already puts the centre of gravity about 14 mm above the desk, below every jack axis (D-188).

Four **3M Bumpon SJ5012** feet (polyurethane, Ø 12.7 × 3.5 mm) at (10, 10), (110, 10), (10, 90), (110, 90) mm, placed on laser-marked rings. Weight 5.7 N:

| Load case | Force needed | Typical load |
|---|---|---|
| Sliding (friction 0.8 – 1.0 on a desk) | 4.6 – 5.7 N sideways | an instrument cable hanging from the desk pulls 1 – 2 N |
| Tipping forward by a horizontal pull on a front plug (axis 22.8 mm above the desk, front feet 40 mm in front of the centre of gravity) | ≈ 10 N: the box slides first | – |
| Tipping forward by weight on a front plug, 20 mm in front of the panel (lever 30 mm about the front feet, restoring lever 40 mm) | ≈ 7.6 N downward (0.78 kg) | a 3 m cable hanging from the plug weighs ≈ 0.15 kg |
| Tipping backward by weight on a rear plug, 25 mm behind the panel | ≈ 6.5 N (0.66 kg) | XLR cable ≈ 0.3 kg hanging free |

Both jack rows are mounted low (front axis 19.3 mm, rear 17.6 mm above the tray underside), as the SPEC asks.

## 10. Labelling [31, Phil. "Branding", "Version marking"]

Method: **laser marking on the black anodised surface** by JLCCNC in the same order; light mark on black. No stickers, no print.
Artwork: `enclosure/order/BIF-P1-0x_…_marking.dxf` (and `.svg`): closed contours on layer `MARKING`, part outline and holes on separate layers for positioning, 1:1 in mm. **Text is converted to outlines** (Noto Sans Medium), so no font is needed at the manufacturer. JLCCNC accepts DWG / DXF for laser marking and asks for 1:1 artwork with position dimensions (sheets 6 – 8 of `drawings.pdf`).
Cap height 2.0 mm for all labels (JLCCNC publishes no minimum for CNC laser marking; its sheet-metal rule is 2.0 mm), product name 2.4 mm.

| Face | Text | Where | Meaning |
|---|---|---|---|
| Front | `bass-(inter)face` | top, above Gain and the meter | product name, once |
| Front | `–10 dB` / `0 dB` | right of the pad toggle, at lever up / down | pad on / off |
| Front | `HI` / `LO` | left of the phones toggle, at lever up / down | headphone gain. The switch has three positions (on-off-on): **up = high, centre = low, down = low**; `LO` stands at the lower position and the centre needs no mark (D-189) |
| Front | `CLIP` | right of the red meter LED | – |
| Front | `INPUT` · `GAIN` · `BASS ‹ MIX › USB` · `VOLUME` · `PHONES` | one row, baseline 9 mm above the lower edge, each under its control | Mix: left = direct bass, right = computer playback |
| Rear | `LINE L` · `LINE R` · `SUB` · `THRU` · `DI OUT` · `LIFT` · `USB-C` | 2.4 mm above each connector (above the bay for LIFT and USB-C) | – |
| Underside | `bass-(inter)face · prototype v1 · 2026-11-20` | centre of the tray underside, 2.0 mm | the discreet version mark; nothing about the version on the front |
| Underside | four thin rings Ø 13.3 | at the feet | locate the feet, covered by them |

The "instrument connected" LED has no label (it sits beside the input jack). No current rating at USB-C: the unit draws about 300 mA from a default port and up to about 600 mA from a 1.5 A / 3 A source, so one number would be wrong for half the cases.
Smallest distances (fit report §5): label to the nearest feature ≥ 0.5 mm, to the panel edge ≥ 2.3 mm (`DI OUT`, product name). JLCCNC mentions a margin of "usually 3 mm" round a marking area; if the review insists, `DI OUT` moves below the XLR and the product name down by 0.6 mm (`enclosure/labels.py`).
Lever directions are assumptions until checked on a board (E-R8).

## 11. JLCCNC design guidelines used [30]

Read on 2026-11-20: **CNC Machining Design Guideline** (jlccnc.com/help/article/cnc-machining-design-guideline), **CNC Machining Capabilities** (jlccnc.com/capabilities/cnc-machining-service), **CNC Machining Order Guidelines** (jlccnc.com/help/article/cnc-machining-ordering-guidelines), **How to Design for UV Printing and Laser Marking** (jlccnc.com/help/article/uv-printing-laser-marking-design).

| Guideline (page) | Rule | This design | OK |
|---|---|---|---|
| Thin walls (Design Guideline; Capabilities) | metal: recommended ≥ 0.8 mm, absolute minimum 0.5 mm | thinnest sections: 0.9 mm floors of the pot pockets and of the bay; 1.0 mm beside the M3 threads in the lid rail bosses; 1.15 mm rib between light-pipe relief and Gain pocket; 1.4 mm between XLR hole and its screw holes; walls 2.7, floor 6.0, lid 3.0, panels 3.0 | yes |
| Internal corners (Design Guideline) | R ≥ H/10 + 0.5 (H = depth), tool Ø = H/5; table: tool Ø 10 reaches 50 mm, min R 5.5 | tray boss-to-wall corners, H 31: R5.5 (rule 3.6). Lid rail corners, H 6: R1.5 (rule 1.1). Pot pockets, H 2.1: R1.5 (rule 0.71). Bay, H 2.1: R2.0. Lid relief, H 1.0: R2.0. USB slot through 0.9 mm: R1.6; lever slot R1.25. Floor-to-wall corners are bottom corners of the cutter (sharp, allowed) | yes |
| Cavity depth (Design Guideline; Capabilities) | best at 2 – 3 × tool Ø; ≥ 5 × needs special tools | tray channel 31 deep, 114.6 wide, open at both ends: 1.9 × D with a Ø 16 tool, 3.1 × D for the Ø 10 tool that finishes the eight boss corners. All other features ≤ 6 mm deep | yes (3.1 × at eight corners) |
| Threads (Design Guideline; Order Guidelines) | standard threads; M3 tap drill Ø 2.5 in the model; depth ≤ 3 × D; blind holes: ≥ 0.5 × D unthreaded at the bottom; "Threads – YES" and a 2D drawing | 12 × M3-6H: bosses 6.0 deep (drill 7.5), tray ends 6.5 (8.0), lid rails 5.5 (7.0): ≤ 9 mm, 1.5 mm unthreaded each. Modelled as Ø 2.5 holes, called out on the drawings | yes |
| Tolerances (Order Guidelines; Capabilities) | ISO 2768-m by default; ±0.1 / ±0.05 / ±0.02 available when marked on the drawing | ISO 2768-m; ±0.1 on hole positions and outer sizes; ±0.05 on boss height, pocket and bay floors, lid relief; Ø 2.92 +0.08/−0.05 for the light pipes | yes |
| Size (Capabilities) | 5 × 5 × 1 mm … 950 × 560 × 120 mm | largest part 120 × 94 × 37 | yes |
| Files (Order Guidelines) | STEP per part; 2D drawing as PDF with the same name; thread, tolerance and marking information on the drawing | `BIF-P1-0x_….step` / `.pdf` | yes |
| Edges (Order Guidelines) | outer edges deburred / C0.2 by default | drawn chamfers C0.8 (four long edges, panel corners) and C0.4 (panel faces); rest default | yes |
| Finish (Order Guidelines; Capabilities) | anodising excludes blasting unless the combined option is chosen; rack marks in hidden places; colour may vary between batches | "bead blasting + anodising", black; all four parts in one order; visible faces named in the order remark | yes |
| Laser marking (UV Printing and Laser Marking) | DWG / DXF, 1:1, position dimensions, depth 0.03 – 0.1 mm, margin "usually 3 mm", single tone given by the finish | DXF with outlines, positions on sheets 6 – 8; margin 2.3 mm at two texts (see §10) | yes, one remark |

## 12. Tolerance stack of the panel openings

| Interface | Play available | What uses it |
|---|---|---|
| Rear jacks (datum) | Ø 10.0 hole / Ø 9.53 bushing: ±0.24 | hole positions ±0.1, jack-to-jack on the board ±0.1 |
| Thru jack | ±1.6 (centred by the shoulder washer) | – |
| USB-C shell | ±0.35 | board to rear panel ±0.24 after the jacks are clamped, part ±0.1 → 0.01 left: the slot is the tightest opening; if the shell touches, loosen the three nuts and re-seat |
| XLR | ±1.5 for the plug; fixing holes Ø 3.2 / screw 2.9: ±0.15 | ±0.24 from the datum: if a screw does not find its hole, open the two holes to Ø 3.5 |
| Lift lever | ±0.75 in X (beyond travel), ±0.5 in Z | ±0.34 |
| Front panel to rear panel | panel screws M3 in Ø 3.4: ±0.2 at each end; tray length 94 ±0.1 | the front panel centres itself on the two jack noses (±0.7) |
| Front board to front panel | toggles ±0.19, pot bushings ±0.2, pot bodies in pockets ±0.45 | part positions on the board ±0.15, hole positions ±0.1 |
| LEDs to light pipes | pipe Ø 2.8 over a 1.6 × 0.8 emitter | up to ±0.4: the pipe still covers the emitter |
| Board in the tray | 0.60 to each wall, 0.30 to each panel, ±0.3 at the board screws | E-R10 |

## 13. Fit check (summary; full tables in `enclosure/out/fit_report.md`)

`enclosure/out/pcb_placed.step` holds every solid of `hardware/step/main.step` and `hardware/step/front.step` (596 solids), placed with the transforms of `panel_positions.json`; nothing is removed, resized or wrapped in a cavity. `hardware/bass-interface.step` (flat panel) is not used.

| Check | Result |
|---|---|
| Intersection enclosure × boards (the gate) | **0.0001 mm³** (limit 1 mm³) |
| Hardware × enclosure, hardware × boards, FFC corridor × enclosure | 0.0000 mm³ each |
| F1 jack top → toggle body | 0.66 mm (≥ 0.5) |
| F2 toggle body → lid | 1.43 mm |
| F3 front board → lid / → main board | 0.90 / 1.00 mm; board height 24.0 mm |
| F4 front board over the front jacks | 0.53 mm above, 0.60 mm beside |
| F5 lid rail bosses → toggle bodies / front board | 3.16 and 1.13 / 0.70 mm |
| F6 rear row | smallest gaps 0.53 (wall – Line L) and 0.50 mm (jack – jack) |
| F7 knobs | 8.5 and 8.0 mm between knobs; 7.0 mm to a 16 mm plug |
| F8 XLR → lid | 1.42 mm inside the relief, ≥ 1.1 mm elsewhere |
| Smallest opening clearances | toggle thread 0.16 mm radial, rear jack bushing 0.17, pot bushing 0.20, USB shell 0.35 (0.2 at the model's flared mouth), jack nose 0.70 |
| Seats (distance 0 by design) | rear jack bodies and lift switch on the rear panel; front jack shoulders and pot faces (0.02) on the front panel |

Nothing had to be excluded from the check. Three openings follow the placed models instead of the JSON heights (XLR, front jacks, USB-C; fit report §6); the lever of the lift switch and the real length of the pot bushings and shafts are not in the board models and are checked as part of `hardware.step`.

## 14. Must be checked before ordering

1. Measure on the delivered board (calliper): pot face height (10.0), bushing length (7); toggle body (6.8) and bushing end (13.0); Neutrik nose Ø / length / axis height (10 / 3.0 / 8.2); XLR axis height (12.7), flange to board edge, fixing-hole depth; USB shell centre height (1.8). Compare with fit report §6. **E-R1 … E-R4.**
2. Lever directions of both toggles and of the lift switch against the labels. **E-R8.**
3. Get the JLCCNC instant quote; answer DFM questions on the 0.9 mm floors and the contact rings. **E-R5, E-R6, E-R11.**
4. Order one set first.

Open risks: `11_risks.md`, E-R1 … E-R13.
