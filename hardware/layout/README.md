# bass-(inter)face · prototype v1 — layout scripts (PCB phase, attempts 2 to 4)

**State 2026-11-20: the board in `hardware/` is the result of attempt 5**: zones filled and saved, gate DRC 0 violations / 0 open / parity 0 with and without `--refill-zones`, kicad-splitplane exit code 0, `phase.py check pcb` 12/12. How it was finished: sections "Attempt 4" and "Attempt 5" at the end; the description of the board is `docs/05_layout_notes.md`. The sections before them describe the chain of attempt 2 and the surgery of attempt 3 and are kept for whoever has to repeat or change a step.

State of the chain description: 2026-11-20. Everything is scripted (no display for KiCad). Every stage reads one board file and writes a **new** one under `out/pcb/v2/<tag>_*`; only `finalize.sh` writes `hardware/bass-interface.kicad_pcb`, and only if the gate's DRC is clean and the split report says `EXIT_CODE: 0`. Run from this directory; `pcbnew` prints thousands of swig lines, so always log to a file.

## Flow

`MODE=early ./chain.sh <tag> <freerouting passes> <timeout s>` runs stages 1–7, then `./tail.sh <tag>` runs 8–13. Logs: `out/pcb/v2/<tag>_chain.log`, `<tag>_tail.log`. Start it with `setsid nohup … &` (a session restart kills ordinary background jobs).

| # | Script | Does | Output `<tag>_…` |
|---|---|---|---|
| 1 | `place2.py` | cluster placement from `plan.py` (pinned ICs, `STICK` parts at their pin, decoupling at the supply pin, regions, side rules); prints `PINNED OVERLAP` and metrics | `placement.json/.png` |
| 2 | `build.py` | board from netlist + placement, outline, bridges, fiducials, rule areas (mounting holes, slots), 3D models from `out/pcb/v2/step_models.json` | `unrouted` |
| 3 | `route2.py … early` | USB pair as drawn geometry; Hi-Z nets + guard; 0.5 mm escape stubs on every signal pin of `plan.ESCAPE_PARTS`; `plan.EARLY_NETS`; supply stubs + vias inside `plan.TERR_*`; ground vias for ICs / decoupling / connectors (other ground pads deferred); pad-centre tails. Modes: `early` (used), `minimal`, `power`, `noanalog`, `full` | `pre`, `pre_route.json` |
| 4 | `finish.py gnd` | In1.Cu ground zone, VHP_N island under U401, silkscreen | `gnd` |
| 5 | `finish.py split` | kicad-splitplane on the planned vias (`plan.SPLIT_NETS`, `SPLIT_OPTIONS`) | `split`, `splitplane_report.md` |
| 6 | `drc.sh` | gate DRC on any board (`N=<lines>`, `SEV=warning`) | `*.drc.json` |
| 7 | `fr2.py pre split fr` | Freerouting 2.5.0 headless; telemetry forced off and verified; islands of ground / rails as complete nets; planes on In1 / In2 in the DSN; after the session import the supply / ground copper, the locked nets and the escape stubs are copied back. `FR_IMPORT_ONLY=1` repeats only the import | `fr` |
| 8 | `closeopen.py` (`SKIP_GND=1`) | open connections: path search in free space | `c1` |
| 9 | `gndfan.py` | ground stubs / vias for the deferred ground pads | `gf` |
| 10 | `widen.py` | Freerouting necks tracks to 75 % of the class width at pins (0.1125 mm): set to 0.15 mm | `w` |
| 11 | `fixlocal.py` (twice) | per DRC item: remove the net and lay it again; if needed together with the nets around its pads; keeps a step only if everything involved is complete | `fx`, `fx2` |
| 12 | `finish.py split` | final split on the finished board | `fin`, `fin_splitplane.md` |
| 13 | `drc.sh`, then `finalize.sh <tag>_fin.kicad_pcb` | copy to `hardware/`, project file, split report, `panel.py`, `measure.py`, STEP export | |

Other tools: `necks.py <board>` (where are the necks kicad-splitplane reports; `SP_edge`, `SP_min_neck`, `SP_gap` to try settings), `measure.py` (hand-over distances, statistics), `padpos.py`, `view.py x0 y0 x1 y1 out.png board`, `stepfit.py` / `stepapply.py` (3D models, run once), `fixko.py`, `repair.py` (global rip-up: diverges, not used).

## Results so far (for whoever continues)

| Chain | Conditions | Freerouting open after last pass | After tail |
|---|---|---|---|
| B | 95 mm depth, 0.2 mm tracks, via at every ground pad (438 vias) | 32 after 14 passes | – |
| D | 100 mm, 0.15 mm, deferred ground vias (209), neck-down on | 22 after 12 passes | 1 clearance error + 8 open (U706 pins, UART_TX, QSPI_SCLK, 3 ground pads) |
| E / F | as D + neck-down off, + power nets pre-routed (E) | 90–167, not converging | stopped |
| H | as D + corrected placement (U703, U706), early nets, escape stubs, rule areas | 41 after 14 passes | **best candidate `H_fin2.kicad_pcb`**: 1 clearance error + 9 open, split exit code 1 (necks +10V at X 21 Y 58, +5V_F at X 44 Z 15). Not copied to `hardware/` |

## Things that cost time (do not repeat)

- Freerouting does not credit plane connections and treats a power layer **without a plane as a signal layer**: `fr2.py` exports islands as nets and adds planes. A track counts as connected only if it **ends in the pad centre**. The session import **replaces all tracks**; nets it does not know (the island nets) are lost unless copied back.
- `--router.automatic_neckdown=false` together with 0.4 / 0.5 mm classes: the autorouter cannot enter fine-pitch pads and thrashes. Leave neck-down on and widen afterwards.
- Pre-routing many nets with the grid router makes Freerouting much worse (its jagged tracks block channels).
- Never `pkill -f <pattern>` with a pattern that also occurs in the calling command line (heredoc text counts). Use `pkill -f "freerouting-2.5.0.ja[r]"` alone in its own command.
- Removing zones through the pcbnew API segfaults.

## Attempt 3 (2026-11-20): finishing the candidate by local surgery — `v3/`

Attempt 3 did not re-run the chain. It took `candidates/attempt2_H_fin2.kicad_pcb` and changed it stage by stage; every stage is a
new file `out/pcb/v3/s<N>.kicad_pcb` with its own gate DRC (`s<N>.drc.json`) and log (`s<N>.fix.log`). `v3/STAGES.md` lists what
each stage did. Coordinates in `v3/` are KiCad absolute mm (as the DRC reports them).

| Tool (`v3/`) | Does |
|---|---|
| `s3.py` | library for explicit-coordinate edits (`T` track, `V` via, `rm` window removal, `move`), `s3.py dump <board> x0 y0 x1 y1` text list of a window |
| `stage.sh <fix> <in> <out>` | run one fix script, then the gate DRC |
| `fix01 … fix10*.py` | one purpose-built fix each (docstring = what and why) |
| `rr.py <in> <out> NET…` | connection-level rip-up: joins the copper pieces of a net; first in free space, then by cutting only the foreign *segments* in the way and re-joining those nets (recursion `RR_DEPTH`, retries `RR_TRIES`, `RR_FREE=net` un-protects a supply net). Debug pictures: `RR_DBG=x0,y0,x1,y1,png` (passable cells per layer), `RR_REACH=…` (what a pad can reach) |
| `prune.py <in> <out>` | removes duplicate tracks, pad-less islands, dead ends (trimmed to the last attachment), one-layer vias; signal nets only |
| `netinfo.py`, `chain.py` | copper pieces of a net / ordered vertex chains with length, vias, widths |
| `neckview.py <board> <net> x0 y0 x1 y1 png` | the In2.Cu copper kicad-splitplane will see for a net, lost slivers in red |
| `silkfix.py` | hides reference designators the DRC reports on pads / other silkscreen |
| `finalize3.sh <board>` | as `../finalize.sh` (refuses unless DRC exit 0 and `EXIT_CODE: 0`), for `out/pcb/v3` |

Things learned in attempt 3:

- pcbnew crashes when the Python wrapper of a removed track is garbage-collected: keep removed items in a list and leave with `os._exit(0)` after saving.
- KiCad reports every pad-less track island as an open connection and joins two tracks only if an *end point* of one lies inside the other: cut pieces must be pruned, and a dead end must be trimmed, not deleted, when another track ends on it.
- kicad-splitplane is very sensitive to single vias: a signal via in a narrow part of an area gives a "neck", one that cuts a tail off gives an "island", and moving a via somewhere else can change the whole partition (the last-routed net loses its corridor). Test every via move on a copy with `../necks.py` before making it.
- `U603` is the PCM1865, `U605` the RP2040 (the notes of attempt 2 had them the other way round in places).

**Result of attempt 3:** candidate `candidates/attempt3_sD.kicad_pcb` (= `out/pcb/v3/sD.kicad_pcb`): gate DRC 0 violations, **1 open connection** (R224 pad 1 → +5V_F), parity clean; kicad-splitplane exit code 0 on the routed board (`candidates/attempt3_sD_splitplane.md`). Not copied to `hardware/` (`v3/finalize3.sh` refuses). What is left and why: `docs/05_layout_notes.md` §15.4. Stages s20 – s28 (track instead of a plane via for R224) are dead ends kept for reference.

## Attempt 4 (2026-11-20): last connection, clean-up, hand-over — `v4/`

Start `candidates/attempt3_sD.kicad_pcb`; stages under `out/pcb/v4/` (list: `v4/STAGES.md`), decisions D-142 … D-146.

| Tool (`v4/`) | Does |
|---|---|
| `findspot.py <board>` | lists free 0603 positions (courtyard, pads against tracks / vias / pads with 0.2 mm) near existing +5V_F copper — diagnosis |
| `fix14_r224.py <in> <out>` | R224 to the panel face above D208; LEDC_A 2.4 mm; +5V_F as one F.Cu track without via along the lower edge; F_BUF run shifted 0.4 mm |
| `silkplace.py <in> <out>` | moves board texts the DRC reports to free silkscreen area (test-pad labels stay at their own pad; front-board product line: rear face first, then panel face) |
| `fix15_clean.py <in> <out> <drc.json> <netlist.xml>` | removes the dangling track pieces of the given warning-level DRC report (never BUF_OUT: the guard trace is a dead end by design) and copies the footprint fields from the schematic netlist (`kicad-cli sch export netlist --format kicadxml`); repeat on its own result until no dead end is left |
| `stage.sh <fix> <in tag> <out tag>` | one fix script, then the gate DRC (`SEV=warning` for the warning list) |
| `sections.py <board> <main.kicad_pcb> <front.kicad_pcb>` | per-section board copies with closed outlines for the STEP export |
| `stepinfo.py <step> …` | solids and bounding boxes (CadQuery) |
| `finalize4.sh <tag>` | refuses unless `<tag>_splitplane.md` says `EXIT_CODE: 0` and the gate DRC is clean; then copies the board to `hardware/`, runs `project.py`, `panel.py`, `measure.py`, `sections.py` and exports `hardware/bass-interface.step` (panel, origin = enclosure X / Y of the main board), `hardware/step/main.step`, `hardware/step/front.step` |

Order used: `fix14` → gate DRC → trial split → `silkplace` → `fix15` (× 6) → `../finish.py split` on the last stage (`fin`) → gate DRC → `finalize4.sh fin` → `../finish.py split` once more on `hardware/bass-interface.kicad_pcb` (same outlines; that run plus the generating run are `hardware/splitplane_report.md`) → `phase.py check pcb`.

`../panel.py [board] [out.json]` was extended: it now asserts that every panel part sits where `config.py` says, reads the mounting holes and the FFC connectors from the board and writes the coordinate system, hole shapes, seating planes and the placement transforms of the two sections.

Records of the delivered board (because `out/` is not under version control): `candidates/attempt4_final.drc.json` (gate command), `attempt4_final.drc_warnings.json` (37 warnings), `attempt4_final_measure.json`, `attempt4_final_stepinfo.txt`.

Things learned in attempt 4:

- A supply net can reach a far pad as a **single-layer track ending on the ring of an existing plane via**: no new plane seed, kicad-splitplane does not notice it.
- `RR_REACH` of `v3/rr.py` shows in one picture whether a net can leave its pocket at all; here it showed that the pocket was closed by one analog track and the board edge, which a 0.4 mm shift opened.
- Do not delete everything the DRC calls "dangling": guard traces and plane-only vias are dead ends by design.
- The parity *warnings* came from missing `Description` / `Datasheet` fields; one pass over the kicadxml netlist removes them. KiCad reports only the first differing field per footprint, so a DRC-driven fix needs several rounds.
- `kicad-cli pcb export step --user-origin 36.7x121.7mm` (main, panel) and `36.7x159.5mm` (front section) put the STEP files into enclosure coordinates; the board body is 1.52 mm thick in the export.

(`v4/finalize4.sh` is superseded by `v5/finalize5.sh`: it did not save the zone fills.)

## Attempt 5 (2026-11-20): review findings — stored fills, VOL_R, bypass capacitors — `v5/`

Start: the attempt-4 board; stages under `out/pcb/v5/` (list: `v5/STAGES.md`), decisions D-147 … D-152, review `reviews/pcb.md`.

| Tool (`v5/`) | Does |
|---|---|
| `decoup.py <board> [json] [--all]` | supply pin → nearest bypass capacitor (pad centres) for every `U*` part |
| `hizscan.py <board> [mm]` | every net with copper within 3 mm of IN_TIP / IN_A / IN_HIZ copper on the same layer |
| `thtnear.py <board> [mm]` | SMD parts with a pad within 1.4 mm of a through-hole solder joint on their face (hand-over for the assembly order) |
| `fix20_volr.py` | `VOL_R` round the input jack, explicit coordinates |
| `capmove.py <in> <out> CAP:IC:PIN[:opt]…` | moves a bypass capacitor to the legal position nearest its pin and connects both pads (straight to the pin / to copper of the net / own via inside the rail's In2.Cu area); `noconn` places only, `at=x/y` aims at a point, `side=`, `maxd=` |
| `clean5.py`, `cleanloop.sh <in> <out>` | removes or trims the dead ends the DRC reports, gate DRC after every round |
| `fix22_swdio.py`, `fix23_bridge.py` | superseded SWDIO via; In2.Cu rule area over the break-off bridges |
| `fillsave.py <in> <out>` | **fills all zones and saves the board; fails if a zone has no fill or is in more than one piece** |
| `drc_norefill.sh <board>` | the gate DRC command without `--refill-zones` (checks the fills as stored) |
| `splitreport.py` | kicad-splitplane once more on the delivered file, outline comparison, writes `hardware/splitplane_report.md` |
| `finalize5.sh <tag>` | the only step that writes into `hardware/`; enforces: stored fill for every zone, gate DRC clean with **and without** `--refill-zones`, split report `EXIT_CODE: 0`, plain Gerber export of In1 / In2 = `--check-zones` export, board file byte-identical before and after all exports |

`../v3/rr.py` got two options: `RR_AVOID_HIZ=<mm>` (no new copper within that distance of the Hi-Z copper on the same layer) and `RR_NOTAILS=1` (do not add pad-centre tails for every net of the board when writing).

Order to repeat after any copper change: stage scripts → gate DRC → `../finish.py split <last stage> <tag>_sp.kicad_pcb <tag>_splitplane.md` (must be exit 0; try via moves on a copy with `../necks.py` first) → `fillsave.py <tag>_sp.kicad_pcb <tag>.kicad_pcb` → `finalize5.sh <tag>` → `phase.py check pcb`. **Never save the board with anything else after `fillsave.py`** (`project.py` only writes the project file). Gerber export: always with `--check-zones`.

Things learned in attempt 5:

- `kicad-cli pcb drc --severity-warning` reports warnings only. An open connection is an error and is **not** in that report: run the gate command (error level) after every change, also inside clean-up loops.
- kicad-splitplane leaves its zones unfilled and the gate refills in memory: a board can pass the gate with empty planes on disk. The file must be filled and saved last, and checked with the DRC without `--refill-zones`.
- A dead end must be trimmed to its last attachment, not deleted, when another track ends on it (attempt 3 had written this down; the first clean-up of attempt 5 ignored it and cut SWDIO).
- kicad-splitplane has no keep-out: a KiCad rule area "no zone fill" on In2.Cu removes copper where the tool should not have put it (break-off bridges); connectivity is then checked by the DRC.
- A rail via far from the other vias of its rail (tested: +10V_F at the lower left of the front board) still breaks the split; bypass capacitors there can only be connected by tracks.

Records of the delivered board: `candidates/attempt5_final*` (DRC with refill, DRC without refill at error and at warning level, `measure.py`, decoupling table, Hi-Z scan, STEP check, through-hole neighbours).
