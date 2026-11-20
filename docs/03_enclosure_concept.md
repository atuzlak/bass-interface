# bass-(inter)face · prototype v1 — Enclosure concept

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 03 – Enclosure concept and manufacturing method (SPEC 30, 31; deliverable 8, concept part) |
| Phase / date | architecture · 2026-11-12 · revision 3 (toggle holes, knob spacing, chassis bond, explicit fit checks, datum corrected) |

> **Note of the enclosure phase, 2026-11-20:** the final enclosure is **120 × 40 × 100 mm** (depth 100 mm, not 95 mm). Several details of this concept changed when the model was rebuilt on the real board
> (side walls 2.7 mm, board bosses machined into the tray, pots in pockets with Ø 9.4 mm holes, XLR and front-jack openings at the heights of the part models, recessed bay for USB-C and the lift switch,
> contact rings on the outside faces, labels). The final design, the fit results for F1 – F8 and the order package are in `docs/08_enclosure_notes.md`, `enclosure/out/fit_report.md` and `enclosure/order/`.

![Concept mock-up, front and rear](../enclosure/out/mockup_concept.png)

Mock-up: `enclosure/out/mockup_concept.png` (also `mockup_concept_front.png`, `mockup_concept_back.png`). It is rendered from the concept model
`enclosure/concept/concept_model.py` (CadQuery) with `enclosure/concept/render_concept.py` (Blender 5.3, Cycles); all positions come from
`enclosure/concept/concept_params.py`. It shows proportions, layout and finish, not final detail (the toggle nuts, for example, are drawn larger than the real 5/16 in nuts): the enclosure phase rebuilds the model from the real PCB and renders it again.

## 1. Result

| | |
|---|---|
| **Process** | **CNC machining at JLCCNC**, aluminium 6061, four parts, 2.5-D features only |
| Finish | bead-blasted, black anodised (matte); labels **laser-marked** by JLCCNC; no stickers [31] |
| Envelope | **120 × 40 × 100 mm** (W × H × D) without feet (3 mm) and knobs (11 mm) — depth changed from 95 to 100 mm in the PCB phase (2026-11-20, DECISIONS D-123), see section 4 |
| Mass | ≈ 390 g aluminium (from the concept model) + ≈ 170 g electronics, knobs and hardware ≈ **0.56 kg** |
| Parts | tray (floor + side walls), lid (with two rails), front panel, rear panel; 8 × M3 panel screws, 4–5 × M3 standoffs, 4 rubber feet |
| Version mark | laser-marked on the underside of the tray: `bass-(inter)face · prototype v1 · 2026-11-12` |

## 2. Manufacturing options compared [30]

Source for capabilities: the JLCCNC website on 2026-11-12 (CNC machining capabilities, sheet metal capabilities, sheet metal service page).
Prices: JLCCNC shows binding prices only after a model is uploaded from a logged-in account, which this run must not do. The cost rows are
therefore estimates built from the published "from" prices, material volume and machining complexity; **get the instant quote before ordering.**

| | A — Sheet metal, 2 bent parts (U-chassis + U-cover) | B — CNC "unibody" tub + lid | **C — CNC, 4 simple parts (tray, lid, 2 panels)** |
|---|---|---|---|
| Material / thickness | Aluminium 5052 2 mm, or cold-rolled steel 1.5–2 mm (JLCCNC offers 0.5–6 mm) | 6061 block, 3 mm walls | 6061: 6 mm floor, 3 mm walls, 3 mm lid, 3 mm panels |
| Published tolerance | cutting ±0.1 mm, **bending ±0.3 mm**, general ±0.2 mm | ISO 2768-m; ±0.1 / ±0.05 mm on request | ISO 2768-m; ±0.1 mm on the hole patterns |
| Look and feel | visible bend radii (outside radius ≈ 2 × thickness), open corner seams, thin edges; reads as "project box" unless welded and ground | best: one seamless body | crisp flat faces, 0.8 mm chamfers, four visible screws per panel; reads as a machined instrument |
| Finishes offered | 5052: anodising, powder coat, silkscreen, laser marking. Steel: powder coat, silkscreen, laser marking (no anodising) | bead blasting, anodising, hard/conductive anodising, laser marking, UV printing | same as B |
| Labels [31] | laser marking on anodised 5052 is good; on powder-coated steel only silkscreen looks clean | laser marking on anodised 6061: sharp, permanent | same as B |
| Weight and stability | 5052, 2 mm: ≈ 150 g → too light, slides and tips with cables. Steel 2 mm: ≈ 640 g, good, but then no anodising | ≈ 350 g | ≈ 390 g; floor thickness is a free parameter for mass |
| Precision where it matters | 20 holes on the two *bent-up* faces must meet board-mounted jacks, pots, switches and LEDs: ±0.3 mm per bend plus flatness; needs oversize holes and visible gaps | excellent | excellent: front and rear are flat plates, all holes in one set-up |
| Panel stiffness for nut-mounted jacks | 2 mm sheet flexes when a cable is pulled | good | good (3 mm plate) |
| Can it be assembled? | yes | **no**: jack noses protrude at the front *and* the rear, so the board cannot be lowered into a closed tub; slots open to the top would ruin the look | yes: panels are fitted to the board first, the assembly drops into the tray |
| Machining effort | laser cutting + 4–6 bends | deep pocket (34 mm) with closed internal corners, long tools, large chip volume | open channel (no closed corners), plates with through-holes, M3 threads ≤ 8 mm deep |
| Lead time (published) | 2–5 business days | from 3 business days | from 3 business days |
| Cost estimate per unit at 5 pcs | ≈ 35–50 USD | ≈ 90–130 USD | **≈ 70–110 USD (planning figure 85)** |

### Decision

**Option C, CNC-machined aluminium in four simple parts.**

Sheet metal (A) is the cheaper process by roughly 40 USD per unit and was the first candidate under the cost rule of the design philosophy.
It was rejected because it compromises four things the philosophy protects: alignment of twenty panel features with board-mounted parts on two bent faces (±0.3 mm bend tolerance),
mass and stability (aluminium sheet is too light, steel cannot have the anodised, laser-marked finish), panel stiffness around nut-mounted jacks, and the premium feel (bend radii, corner seams).
The unibody (B) is the most beautiful and the most expensive, and it cannot be assembled with nut-mounted connectors on both faces.
Option C keeps the precision and feel of machined aluminium and removes the expensive machining features.

How cost is kept down inside the CNC process:
- Every part is 2.5-D: machined from one side (plates) or as an open channel (tray, lid). No 5-axis work, no closed deep pockets, no undercuts.
- JLCCNC design guidelines respected: walls ≥ 3 mm (minimum 0.8 mm for metal), cavity depth of the tray (34 mm) reachable with a Ø 12 mm tool within the 3 × diameter guideline because the channel is open at both ends, thread depth ≤ 3 × diameter (M3 × 8), internal radii ≥ 3 mm.
- Standard tolerance ISO 2768-m everywhere; ±0.1 mm only on the two panel hole patterns and the panel screw positions.
- One material and one finish for all four parts, so they are blasted and anodised in one batch and match in colour.
- No threaded inserts, no welding, no separate brackets. Standoffs, screws, feet and knobs are catalogue parts.

## 3. Construction

```
        lid: 3 mm plate with two 5 x 6 mm rails underneath
   ┌──────────────────────────────────────────────┐   z = 40
   │▓▓                                          ▓▓│   rails carry the upper panel screws (M3 into rail ends)
   │ │        front board (vertical)            │ │
   │ │   toggles, pots, LEDs                    │ │   side walls 3 mm (part of the tray)
   │ │  ┌───────── main board ───────────────┐  │ │   board top at z = 11.1
   │ │  ╧══╤═══════════════════════════╤═════╧  │ │   M3 standoffs 3.5 mm
   └─┴─────┴───────────────────────────┴────────┴─┘   floor 6 mm: mass + lower panel screws (M3 into floor end faces)
     ●                                          ●     4 rubber feet
   front panel and rear panel: 3 mm plates, 120 x 40 mm, cover the full end faces
```

| Part | Function | Features |
|---|---|---|
| **Tray** | floor + two side walls, the heavy part | 120 × 89 × 37 mm; 6 mm floor, 3 mm walls; 4 × M3 in the floor end faces (2 front, 2 rear); 4–5 × M3 for the board standoffs; 4 shallow recesses for the feet; version text laser-marked underneath |
| **Lid** | closes the top | 120 × 89 × 3 mm plate with two rails, 5 mm wide and 6 mm high, that sit inside the side walls; M3 in both ends of each rail (1 mm of wall on each side of the thread). The lid has no screws of its own on the top face: it is held by the upper panel screws |
| **Front panel** | carries the user interface | 120 × 40 × 3 mm; holes for 2 jacks (Ø 11.4), 2 toggles (Ø 5.2 for the 10-48 UNS bushing), 3 pot shafts, 6 light pipes; 4 screw holes; all front labels |
| **Rear panel** | carries the connectors | 120 × 40 × 3 mm; holes for 3 jacks (Ø 10), the insulated Thru jack (oversize, for the shoulder washers), XLR (Ø 22 + 2 × M3), USB-C slot, lift-switch slot; 4 screw holes; all rear labels |

### How weight and stability are achieved (Phil. "heavy enough")
- Mass ≈ 0.56 kg, of which ≈ 175 g is the 6 mm floor: the centre of gravity is below the jack axes.
- Four soft rubber (silicone/PU) feet, Ø 12 mm, at the corners: with a friction coefficient of 0.8–1.0 the unit resists ≈ 4.5–5.5 N of sideways cable pull before it slides.
- Tipping: the jack axes are only 17.6–18.6 mm above the floor and the feet sit as far out as possible (centres 9 mm from the front and rear edges). A forward pull on a front plug slides the box before it tips
  (tipping would need ≈ 10 N at that height, sliding starts at ≈ 5 N), and a downward load on a plug 20 mm in front of the panel needs ≈ 7.5 N (a 0.75 kg weight hanging on the cable) to lift the rear feet.
- All jacks are mounted low: this is the SPEC's own measure, and it is why the board sits only 3.5 mm above the floor.
- If the prototype feels too light on the desk, the floor can go to 8 mm (+60 g) without changing any other part except the screw positions; a steel floor plate would double the mass but needs a second material and finish. Not planned.

### How the board mounts and how the panel parts line up
1. **One datum.** The rear panel is the datum for the main board: the three panel-bonded rear jacks (Line L, Line R, Sub; metal nuts) and the XLR (two M3 screws) locate the board in X and Z, and their shoulders locate it in Y. The Thru jack sits in an oversize hole with insulating shoulder washers and the USB-C receptacle in a clearance slot; neither is a datum.
2. The front jacks' noses pass through the front panel and are clamped with their nuts; the Neutrik nose has 3 mm of axial adjustment (washers), which absorbs the length tolerance between the two panels.
3. The front board is held by the two toggle bushings (nuts on the panel) and by its header; the pot shafts and light pipes pass through clearance holes.
4. The board + panels assembly is lowered into the tray and the four lower panel screws are fitted. The board's standoff holes are Ø 3.6 mm for M3 (±0.3 mm float), so the standoffs support the board but do not fight the panels.
5. The lid goes on, the four upper panel screws go in. Opening the unit later means removing four screws.
6. Hole positions on both panels are generated from `hardware/panel_positions.json` (exported from the PCB) by the enclosure phase, never typed by hand.
   Clearances: jacks +0.3 mm on diameter over the bushing, pot shafts Ø 7.5 mm for Ø 6 mm shafts (hidden under the knob), light pipes press-fit per their data sheet.

### Grounding of the enclosure
Anodising is an insulator, so every electrical contact is designed, not left to chance:
- **Bond point.** The Amphenol rear jacks have a metal bushing that is their sleeve contact. The rear panel is therefore bonded to the board's ground at the Line L, Line R and Sub jacks, and it also carries the XLR shell and the USB-C shell. This rear-edge zone is the only chassis bond (`02_architecture.md` §9).
  The enclosure phase adds laser-ablated bare rings on the inside of the rear panel around those three jack holes and the XLR screw holes (laser marking removes the anodic layer), plus toothed washers, so the contact does not depend on scratching through the coating.
- **Thru jack: insulated.** Its hole is oversize and the jack is mounted with a pair of nylon shoulder washers for a 3/8 in bushing, so the panel does not short the 10 Ω in its sleeve (ground-compensated output). No bare ring there.
- **Front jacks.** The Neutrik noses are plastic and assumed insulated; the front panel is connected to the rest of the enclosure through its screws only.
- **Part-to-part.** The four parts are bonded through the eight panel screws; drawing note: "threads free of anodising" (cut or masked after anodising). Target: < 0.1 Ω between any two parts and the USB shell.

## 4. Dimensions and what limits them (Phil. "Compact")

| Dimension | Value | Limited by |
|---|---|---|
| Width | 120 mm (the upper limit) | **Rear panel:** USB-C (9) + lift switch (5) + XLR flange (25.3) + 4 jacks at 16.25 mm pitch (65) + gaps = 114 mm inside 3 mm walls. Front: five columns at ≈ 23 mm, the minimum for comfortable knob spacing next to plugged-in cables |
| Height | 40 mm (the upper limit) | **Bass and headphone columns:** floor 6 + standoff 3.5 + board 1.6 + jack 15.7 + toggle body 8.1 + clearance + lid 3. The XLR (top at 32.9 mm) is *not* the limit |
| Depth | **100 mm** (the SPEC limit; was 95 mm in the concept) | front panel 3 + front jack 26.5 + ≈ 41 mm of board for power, converters, MCU + rear connectors 25 + rear panel 3. **Changed in the PCB phase (D-123):** with the 95 mm depth the strip between the front and rear jack bodies was 42.8 mm and the board could not be routed on two signal layers (SPEC 24 / 25 reserve both inner layers); the main board is now 113.4 × 93.4 mm. Only this dimension changed: width, height, panel layouts (X / Z positions) and the construction are as described here. Rear-panel parts move 5 mm back with the rear panel; the exact positions are in `hardware/panel_positions.json`. The enclosure phase designs to 100 mm. |

Going smaller would mean: narrower rear pitch (plugs collide), dropping the toggle-above-jack arrangement the SPEC asks for, or a thinner floor (less mass, no thread engagement). None is acceptable under the philosophy.

## 5. Panel layout (concept positions, mm from the left edge / from the bottom)

Front, left to right — knobs in the upper-middle area, jacks low, no buttons:

| Element | X | Z | Hole | Label |
|---|---|---|---|---|
| Pad toggle | 13.5 | 31.5 | Ø 5.2 | `-10 dB` |
| Bass input jack | 13.5 | 18.6 | Ø 11.4 | `BASS` |
| "Connected" LED | 25.0 | 18.6 | light pipe | – |
| Gain knob (Ø 13) | 35.0 | 24.0 | Ø 7.5 | `GAIN` |
| Meter, 5 LEDs, 4.5 mm pitch | 45.5 | 14.0 … 32.0 | light pipes | `CLIP` at the top LED |
| Mix knob (Ø 13) | 56.5 | 24.0 | Ø 7.5 | `MIX`, `BASS` ◂ ▸ `USB` |
| Volume knob (Ø 19) | 80.5 | 24.0 | Ø 7.5 | `VOLUME` |
| Phones gain toggle | 106.5 | 31.5 | Ø 5.2 | `HI` / `LO` |
| Headphone jack | 106.5 | 18.6 | Ø 11.4 | `PHONES` |
| Product name | 45.75 (centre) | 36.2 | – | `bass-(inter)face` |

Free space between neighbouring elements at the panel surface (edge to edge): bass jack nut → Gain knob 8.6 mm · Gain knob → Mix knob 8.5 mm (the meter column stands in this gap) ·
Mix knob → Volume knob 8.0 mm · Volume knob → headphone jack nut 10.1 mm. The Volume knob was reduced from Ø 21 to Ø 19 mm and the Gain/Mix knobs moved left to get at least 8 mm everywhere;
it is still clearly the largest knob. A plugged-in cable (plug body Ø 15–16 mm) reduces the gap next to each jack to ≈ 7–8 mm, which is the price of five columns on 120 mm.

Rear, as seen from behind, left to right: `USB-C` · `LIFT` · `DI OUT` (XLR) · `THRU` · `SUB` · `LINE R` · `LINE L`.
USB and the lift switch sit behind the headphone side of the board, diagonally opposite the bass input, which keeps the digital and switching corner as far as possible from the Hi-Z input.

## 6. Labelling [31, Phil. "Branding", "Version marking"]

- Method: **laser marking on the black anodised surface** (light grey on black), done by JLCCNC as part of the same order. Artwork is delivered as vector files (DXF/SVG, single-line or outline fonts as JLCCNC requires) by the enclosure phase.
- Front: product name `bass-(inter)face` once; one word per control; nothing else. Rear: one word per connector, `5 V  0.5 A` under USB-C.
- Underside of the tray: `bass-(inter)face · prototype v1 · 2026-11-12`, small. Nothing about the version on the front panel.
- Fallback if JLCCNC cannot laser-mark a face in the same order: UV printing (also offered for CNC parts). Stickers are not used.

## 7. Enclosure cost estimate (per unit, batch of 5)

| Item | Estimate (USD) |
|---|---|
| Tray (largest part, ≈ 220 g, open channel) | 30–45 |
| Lid | 12–18 |
| Front panel, incl. laser marking | 12–20 |
| Rear panel, incl. laser marking | 12–20 |
| Bead blasting + black anodising (often a per-batch minimum) | included above, ± 5 |
| **Four CNC parts** | **≈ 70–110, planning figure 85** |
| 3 aluminium knobs, 4 feet, 8 + 5 screws, standoffs, 6 light pipes, washers | ≈ 12 |
| Shipping share | ≈ 5 |
| **Enclosure per unit** | **≈ 100 USD** |

The enclosure is the largest single cost of the product (about half). The sheet-metal alternative would bring it to about 60 USD; the reasons for not taking that saving are in §2.

## 8. Handed to the enclosure phase

- Rebuild the model parametrically from `hardware/panel_positions.json` and the PCB STEP; keep the four-part construction and the wall, floor and panel thicknesses unless the fit check forces a change.
- Take every hole size from the part drawings, not from this concept (toggle bushing 10-48 UNS → Ø 5.2 mm; Neutrik Ø 11.4 mm; Amphenol Ø 10 mm; XLR Ø 22 mm).
- Decide the light pipe part and its press-fit hole, the shoulder-washer set for the Thru jack and its hole, and knobs for the Alps shaft type actually ordered.
- Get the JLCCNC instant quote for both CNC (option C) and, as a cross-check of the estimate, a sheet-metal variant.

**Explicit fit-check items** (each is at or near zero margin in the concept and must be reported with its measured clearance):

| # | Check | Concept value | Required |
|---|---|---|---|
| F1 | Gap between the top of the front jack body (z = 26.8 mm) and the underside of the toggle body above it (z = 27.4 mm) | 0.65 mm | ≥ 0.5 mm, otherwise raise the toggles (up to 0.9 mm is available under the lid) or lower the board standoffs |
| F2 | Gap between the toggle body top (z = 35.6 mm) and the lid underside (z = 37 mm) | 1.4 mm | ≥ 0.5 mm |
| F3 | Front board height: from 1 mm above the main board (z = 12.1 mm) to the lid underside | 24.9 mm available, board ≈ 24 mm | ≥ 0.5 mm top and bottom; the board must not exceed 24 mm |
| F4 | Front board corners notched over the front jacks; header fits between the jacks | 76 mm free width | no contact with jack bodies |
| F5 | Toggle bodies clear the lid rails. The DPDT phones toggle is 9.14 mm wide (x = 101.9…111.1 mm); a 6 mm wide rail would start at x = 111 mm and touch it, so the rails are **5 mm wide** (x = 3…8 and 112…117 mm) | 0.9 mm | ≥ 0.5 mm |
| F6 | Rear row: 114.0 mm of parts and gaps in 114.0 mm | 0 mm slack | every gap ≥ 1.0 mm after tolerances; otherwise reduce the lift-switch slot or the wall locally |
| F7 | Knob-to-knob and knob-to-plug clearances with the real knobs | ≥ 8 mm between knobs, ≈ 7 mm to a Ø 16 mm plug | ≥ 8 mm between knobs; ≥ 6 mm to a Ø 16 mm plug |
| F8 | XLR flange (top at z = 32.9 mm) clears the lid and its rails | 4.1 mm | ≥ 1 mm |
