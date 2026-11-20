# bass-(inter)face · prototype v1 — enclosure sources

Parametric CadQuery model of the four machined parts, fit check against the board STEP files, drawings, laser-marking artwork and mock-up render.
Design notes: `docs/08_enclosure_notes.md`. Order package: `enclosure/order/`.

```
.venv/bin/python enclosure/build.py              # everything (about 15 minutes with the two Blender mock-ups)
.venv/bin/python enclosure/build.py --no-render  # without Blender
.venv/bin/python enclosure/build.py --skip-fit   # reuse enclosure/out/fit_report.json (the fit check takes about 7 minutes)
```

| File | What it does |
|---|---|
| `params.py` | All dimensions. Positions of every panel opening are read from `hardware/panel_positions.json`; the rest (walls, pockets, hardware) is defined here with its reason |
| `pcb.py` | Places `hardware/step/main.step` and `front.step` with the transforms of the JSON; measures what the enclosure needs on the placed models (XLR axis and fixing holes, jack noses, USB shell, pot faces, LED tops). Cached in `out/pcb_measured.json` |
| `parts.py` | Tray, lid, front panel, rear panel as solids; the feature lists of both panels (also used by the drawings) |
| `hardware.py` | Screws, nuts, washers, knobs, feet, light pipes as reference solids |
| `fit.py` | Intersection volumes, fit items F1 – F8, every opening against its part, closest approaches, label clearances → `out/fit_report.md` |
| `labels.py` | Label texts and positions, contact rings, foot locators; text → outlines |
| `drawings.py` | PDF drawings (hidden-line projections of the solids + dimensions), DXF / SVG drilling drawings, marking DXF / SVG |
| `render_mockup.py` | Blender (Cycles) mock-up from the STL files and the marking outlines |
| `build.py` | Runs all of the above |
| `build/` | Small inspection scripts used while designing (slices through part models, timing) |
| `concept/` | Concept model of the architecture phase (kept for reference; superseded) |

Changing a hole: edit the board (PCB phase regenerates `panel_positions.json`) or the size in `params.py`, run `build.py`, read `out/fit_report.md`.
