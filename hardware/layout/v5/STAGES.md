# bass-(inter)face · prototype v1 — PCB attempt 5: stages (2026-11-20)

Start: the delivered board of attempt 4 = `out/pcb/v5/s0.kicad_pcb`. Reason: review `reviews/pcb.md` (B1 stale zone fills, M1 `VOL_R`
at the input jack, M2 bypass capacitors, N5 supply copper in the bridges). Every stage is a new file `out/pcb/v5/s<N>.kicad_pcb`
with its gate DRC (`s<N>.drc.json`) and log (`s<N>.fix.log`). Coordinates are KiCad absolute mm.

| Stage | Tool (`hardware/layout/v5/`) | What | Gate DRC after it (violations / open / parity) |
|---|---|---|---|
| – | `decoup.py`, `hizscan.py` | measurement: supply pin → nearest bypass for every IC; everything within 3 mm of the Hi-Z copper | – |
| s1 | `fix20_volr.py` | `VOL_R` round the left of the J101 tip pad (X 52.85) and between the grounded pads R / S (Y 111.5) instead of 0.18 mm past the tip pad; F.Cu, no new via; 145.8 → 156.4 mm | 0 / 0 / 0 |
| (tried) | `../v3/rr.py`, `RR_AVOID_HIZ=3.1 RR_DEPTH=0` | complete re-lay of `VOL_R` in free space: 135 mm, 10 vias, 1 mm from the `GAIN_INV` pad — not used | – |
| s2 | `capmove.py` | C309 → U302.8 (1.72 mm), C310 → U302.4 (4.36), C308 → U301.4 (1.77), C307 → U301.8 (4.00), C206 → U205.8 (3.34, panel face), C517 → U501.8 (0.57, bottom), C518 → U501.4 (2.72, bottom, own −10V via); C201 → U201.4: no legal position | 0 / 0 / 0; trial split exit 0 |
| (tried) | trial vias + `../necks.py` | a +10V_F via for C201 at 72.6 / 146.2 or 70.9 / 145.0: kicad-splitplane necks −10V_F — C201 stays | – |
| s3a, s3g, s3b | `capmove.py … noconn`, `../gndfan.py`, `../v3/rr.py` (`RR_DEPTH=2 RR_NOTAILS=1`) | C642 placed on the bottom under RP2040 pins 45 / 50 (128.25 / 69.66), ground via by `gndfan.py`, `+1V1` joined by `rr.py` (via 129.85 / 68.8; `SWDIO` cut and re-laid) | 0 / 0 / 0 |
| s4 | `capmove.py … at=133.75/75.0,side=F` | C710 to the +5V_SW feed between U705 pin 6 and L701 (132.5 / 74.0) | 0 / 0 / 0 |
| s5, s7 | `cleanloop.sh` (`clean5.py` until nothing changes, **gate DRC after every round**) | old stubs of the moved capacitors and of `SWDIO` removed or trimmed | 0 / 0 / 0 after every round |
| s6 | `fix22_swdio.py` | superseded `SWDIO` via 128.55 / 76.18 and its stubs removed (was 0.17 mm from the new via: hole-to-hole warning) | 0 / 0 / 0 |
| s8 | `fix23_bridge.py` | rule area on In2.Cu ("no zone fill") over the strip between the sections; last +5V_F stub at the old place of C206 removed | 0 / 0 / 0 |
| sp | `../finish.py split` | kicad-splitplane on s8 (final copper): **exit code 0**, 89 seeds, no neck | – |
| fin | `fillsave.py` | all 10 copper zones filled (each one piece) and **saved** | **0 / 0 / 0 with `--refill-zones` and without**; 39 warnings |
| – | `finalize5.sh fin` | checks the invariants (stored fills, DRC in both modes, split report, plain Gerber = `--check-zones`), copies to `hardware/`, split report from a run on the delivered file (`splitreport.py`), `panel.py`, `measure.py`, `decoup.py`, `hizscan.py`, section boards and three STEP files, checks the delivered file again | delivered board: 0 / 0 / 0 in both modes |

Two things that went wrong on the way and were discarded:

- A first clean-up loop deleted whole "dangling" segments and so cut `SWDIO` at a T-junction. It was not noticed at once because
  `kicad-cli pcb drc --severity-warning` lists **only warnings** — an open connection (an error) is not in that report. The stages
  were deleted; `clean5.py` now trims to the last attachment and `cleanloop.sh` runs the gate command after every round.
- `rr.py` adds pad-centre tails for every net of the board when it writes; with `RR_NOTAILS=1` only the joined net changes.

Not done (documented in `docs/05_layout_notes.md` §9a / §15): C720 / C722 at U706, C201 at U201 pin 4, C643 at RP2040 pin 50,
review items N1, N2, N4 (re-routing analog nets on the front board and at the ADC).
