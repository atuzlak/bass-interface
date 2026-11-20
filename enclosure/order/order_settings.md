# bass-(inter)face · prototype v1 — enclosure order settings (JLCCNC)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | Enclosure order package: what to select at JLCCNC, step by step (SPEC 32) |
| Phase / date | enclosure · 2026-11-20 |

Nothing in this folder has been uploaded or ordered. Prices appear only after upload from a logged-in account; see `cost_estimate.md`.
Sources for the rules quoted here: JLCCNC "CNC Machining Order Guidelines" (jlccnc.com/help/article/cnc-machining-ordering-guidelines), "CNC Machining Design Guideline"
(jlccnc.com/help/article/cnc-machining-design-guideline) and "How to Design for UV Printing and Laser Marking" (jlccnc.com/help/article/uv-printing-laser-marking-design), read on 2026-11-20.

## 1. Files in this folder

| File | Use |
|---|---|
| `BIF-P1-01_tray.step` + `BIF-P1-01_tray.pdf` + `BIF-P1-01_tray_marking.dxf` | Tray: 3D model, 2D drawing (2 sheets: part, marking), laser-marking artwork for the underside |
| `BIF-P1-02_lid.step` + `BIF-P1-02_lid.pdf` | Lid: 3D model, 2D drawing. No marking |
| `BIF-P1-03_front_panel.step` + `BIF-P1-03_front_panel.pdf` + `BIF-P1-03_front_panel_marking.dxf` | Front panel: 3D model, 2D drawing (part, marking), marking artwork for the outside face |
| `BIF-P1-04_rear_panel.step` + `BIF-P1-04_rear_panel.pdf` + `BIF-P1-04_rear_panel_marking.dxf` | Rear panel: 3D model, 2D drawing (part, marking), marking artwork for the outside face |
| `drawings.pdf` | All eight sheets in one file (assembly, four parts, three marking sheets) — for your own reference and as an attachment to the order remark |
| `*_marking.svg` | The same artwork as SVG (preview / other tools). **JLCCNC takes DWG / DXF for laser marking; upload the DXF** |
| `hardware_parts.csv` | Screws, feet, knobs, nuts, washers, light pipes: not ordered at JLCCNC |
| `cost_estimate.md` | Estimate for 1 set and for 5 sets |

JLCCNC asks for the 3D and the 2D file of a part to carry the same name: they do (`BIF-P1-0x_….step` / `.pdf`).
The 3D model governs the geometry; the 2D drawing governs threads, tolerances, marking and surface notes. Threads are modelled as Ø 2.5 mm tap-drill holes, as JLCCNC asks.
Marking artwork: closed contours on layer `MARKING` (text converted to outlines, Noto Sans Medium, no font needed), part contour and holes on layers `OUTLINE` / `HOLES` for positioning, 1:1 in mm.

## 2. Order steps (repeat steps 2–9 for each of the four parts, in one order so that they are anodised together)

1. Open jlccnc.com → **CNC Machining** → instant quote. Log in with your own account.
2. **Upload** the STEP file of the part. Upload order: `BIF-P1-01_tray`, `BIF-P1-02_lid`, `BIF-P1-03_front_panel`, `BIF-P1-04_rear_panel`.
3. **Material:** Aluminium → **6061** (JLCCNC lists "Aluminum 6061").
4. **Quantity:** 1 per unit to be built (5 for five units; 1 for a first article — see `cost_estimate.md`).
5. **Tolerance:** standard **ISO 2768-m**. Tick "tighter tolerances per 2D drawing" / upload the PDF: the drawings ask for ±0.1 mm on hole positions and overall sizes and ±0.05 mm on four pocket floors, the boss height and the light-pipe holes. **Roughness:** standard Ra 3.2 (as machined before blasting); nothing finer is needed.
6. **Threads:** select **"Threads – YES"** for the tray (8 × M3) and the lid (4 × M3) and upload the PDF of the part. Front and rear panel: **no threads**.

   | Part | Threads | Depth |
   |---|---|---|
   | Tray | 4 × M3-6H in the board bosses (from the top) | thread 6.0, tap drill Ø 2.5 × 7.5 |
   | Tray | 4 × M3-6H in the two end faces (2 per end) | thread 6.5, tap drill Ø 2.5 × 8.0 |
   | Lid | 4 × M3-6H in the ends of the two rails (2 per end) | thread 5.5, tap drill Ø 2.5 × 7.0 |
7. **Surface finish:** **Bead blasting + Anodizing** (the combined option: anodising alone excludes blasting by default). **Colour: black, matte.** All four parts in the same order.
8. **Laser marking:** select laser marking and upload the `…_marking.dxf` of the part (tray, front panel, rear panel; none for the lid). The marked face and the positions are on the second sheet of the part's PDF.
9. **2D drawing:** upload the PDF with the same name as the STEP file.
10. **Remark for the order** (copy this text):

    > Four parts of one enclosure (tray, lid, front panel, rear panel), see assembly sheet 1 of drawings.pdf. They are screwed together: the hole patterns must match, please keep ±0.1 mm on hole positions.
    > Please blast and anodise all four parts in the same batch (colour match). Finish: fine bead blast, black anodising, matte.
    > Visible faces: top face of the lid, outside faces of both panels, outside of the tray walls. No tool marks, no rack / contact marks there; contact points inside the tray channel, on the lid rails and on the inside faces of the panels are fine.
    > Threads M3-6H must be free of anodising: plug them or re-tap after anodising.
    > Laser marking after anodising, light mark on black, per the …_marking.dxf files (layer MARKING = areas to mark, solid fill; text is already outlines). Front face of the front panel, rear face of the rear panel, underside of the tray.
    > The filled rings around the screw holes of both panels and around three jack holes of the rear panel are electrical contact areas: please remove the anodic layer down to bare aluminium there (they are hidden under screw heads and nuts).
    > Front panel: the three pot pockets leave a 0.9 mm floor, the light-pipe holes are Ø 2.92 +0.08/−0.05 measured after anodising. Rear panel: the recessed bay leaves a 0.9 mm floor.
    > Edges: outer edges as drawn (C0.8 and C0.4), everything else deburred, C0.2.
11. **Build time:** Standard. **Shipping:** your choice; the four parts for one unit weigh about 0.4 kg.
12. Check the DFM feedback: the features most likely to be questioned are the 0.9 mm floors (above JLCCNC's 0.8 mm recommended minimum for metal), the 31 mm deep channel of the tray (open at both ends; inside corners R5.5 for a Ø 10 tool) and the contact rings. Answer questions by e-mail promptly: the lead time pauses while a question is open.
13. If JLCCNC cannot ablate to bare metal with the marking laser: leave the rings as ordinary marks and scrape the anodic layer under the three jack nuts and the screw heads with a fibre-glass pen during assembly (hidden areas); see `docs/08_enclosure_notes.md` §8.

## 3. Summary of selections

| Setting | Tray | Lid | Front panel | Rear panel |
|---|---|---|---|---|
| Process | CNC machining (3-axis milling) | same | same | same |
| Material | Aluminium 6061 | same | same | same |
| Envelope (mm) | 120 × 94 × 37 | 120 × 93.9 × 9 | 120 × 40 × 3 | 120 × 40 × 3 |
| Set-ups | top, 2 end faces | underside, 2 end faces | inside face (+ outline) | outside face (+ outline) |
| Threads | 8 × M3 | 4 × M3 | none | none |
| Tightest tolerance | ±0.05 (boss height) | ±0.05 (relief depth) | ±0.05 (pocket floors), Ø 2.92 +0.08/−0.05 | ±0.05 (bay floor) |
| Finish | bead blast + black anodise, matte | same | same | same |
| Laser marking | underside: version line, 4 foot rings | none | outside: product name, 10 labels, 4 contact rings | outside: 7 labels, 7 contact rings |
| Quantity per unit | 1 | 1 | 1 | 1 |

## 4. Before you order

Go through "must be checked before ordering" in `docs/08_enclosure_notes.md` §12 and `docs/11_risks.md` (E-R1 … E-R9). In short: the enclosure is drawn to the 3D models of the connectors, pots and switches; measure one pot, one toggle, one Neutrik jack and the XLR on the delivered board **before** paying for the enclosure, and order one set first.
