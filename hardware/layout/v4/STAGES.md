# bass-(inter)face · prototype v1 — PCB attempt 4: stages (2026-11-20)

Start: `hardware/layout/candidates/attempt3_sD.kicad_pcb` = `out/pcb/v4/s0.kicad_pcb` (0 violations, 1 open connection: R224 pad 1 → +5V_F,
kicad-splitplane exit code 0). Every stage is a new file `out/pcb/v4/s<N>.kicad_pcb` with its gate DRC in `s<N>.drc.json` and its log in
`s<N>.fix.log`; the candidate was never edited in place. Coordinates are KiCad absolute mm.

| Stage | Tool (`hardware/layout/v4/`) | What | Errors / open / warnings after it |
|---|---|---|---|
| – | `findspot.py`, `../v3/rr.py` with `RR_REACH` | diagnosis: no free 0603 position next to existing +5V_F copper nearer than X 86; in free space the LED net reaches only the left 15 mm of the front board (enclosed by `F_BUF` on F.Cu and by the lower board edge) | – |
| s1 | `fix14_r224.py` | R224 from the rear face (59.7 / 130.25) to the panel face above D208 (61.3 / 138.2, upright). Old `LEDC_A` copper (9.6 mm F.Cu, via 61.47 / 130.25, B.Cu stub) and the +5V_F stub at the old pad removed. `LEDC_A`: 2.4 mm on F.Cu. +5V_F: one 0.15 mm F.Cu track, no via, pad 1 → 62.3 / 137.375 → 69.25 / 144.325 → 69.25 / 146.5 → along Y 147.003 → 103.065 / 144.465 → ring of the +5V_F via 102.75 / 144.15 (50.0 mm). `F_BUF` run along the lower edge moved from Y 147.003 to Y 146.6 (X 75.68 … 90.91) | **0 / 0** / – |
| s1_split | `../finish.py split` | kicad-splitplane on s1: exit code 0 (check before the clean-up) | – |
| s2 | `silkplace.py` | board texts off pads / outlines: `TX`, `BOOT`, `GND`, `RX` from below to above their test pads; product line of the front board from the rear face (on the pads of R208, R209, SW301) to the panel face (F.Silkscreen), 6.75 mm to the right | 0 / 0 / 47 |
| s3 … s7 | `fix15_clean.py` (run on its own result until the DRC reports no removable dead end) | dangling pieces removed: +3V3 0.05 mm, MCU_XSMT 0.12 and 0.69 mm, DAC_OL 5 pieces (2.5 mm spur). `BUF_OUT` is skipped: its open end is the end of the guard trace. Footprint fields `Description` / `Datasheet` copied from the schematic netlist (566 values) | 0 / 0 / 43, parity warnings 199 → 19 |
| s8 | `fix15_clean.py` | field `MPN` (empty in the schematic) added to the 19 test pads | 0 / 0 / 43, parity warnings **0** |
| – | `hardware/fp-lib-table` | KiCad library `Fiducial` added (6 "library not in table" warnings gone) | 0 / 0 / **37** |
| fin | `../finish.py split` | kicad-splitplane on s8 (final copper): **exit code 0**, 88 seeds, no neck → `fin.kicad_pcb`, `fin_splitplane.md` | **0 / 0 / 37**, parity 0 |
| – | `finalize4.sh fin` | copies `fin` to `hardware/bass-interface.kicad_pcb`, project file, `panel_positions.json` (`../panel.py`), measurements (`../measure.py`), section boards (`sections.py`) and the three STEP files (`stepinfo.py` prints solids and bounding boxes) | – |
| – | `../finish.py split` on `hardware/bass-interface.kicad_pcb` | repeat on the delivered file: exit code 0, same eight outlines; this run is `hardware/splitplane_report.md` (with the s8 run appended) | – |

A first run of the clean-up followed the DRC's "dangling" list without the `BUF_OUT` exception and began to eat the guard trace piece by
piece (stages deleted, nothing of it is in the delivered board): a guard trace is a dead end by design.
