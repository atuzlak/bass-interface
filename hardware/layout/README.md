# bass-(inter)face · prototype v1 — layout scripts of the main board (cost-first revision)

State 2026-11-21. Everything is scripted (no display for KiCad in this run). The description of the board itself is `docs/05_layout_notes.md`; why these scripts exist instead of an existing tool: `DECISIONS.md` C-109. The scripts of the premium board are in `git show premium-v1:hardware/layout/`; only `netlist.py`, `fplib.py` and `router_core.c` were kept.

All scripts work in **board coordinates** (x from the left edge seen from the front, y from the rear edge to the front edge, mm); KiCad coordinates are board + (100, 40). Run them from this directory with the system `python3` (it has `pcbnew`); `models3d.py` with `.venv/bin/python` (CadQuery).

| Step | Script | Does | Writes |
|---|---|---|---|
| – | `config.py` | the mechanical frame: outline, slot strips, every panel part, keep-outs, plane nets and branch nets | – |
| 1 | `place.py out.json passes` | placement: floor plan (`REGIONS`), hand-set positions (`ANCHOR`), groups, placement order; every other part goes to the free place nearest to the pins it connects to, bypass capacitors to their supply pin | `out/pcb/placement.json`, `.png` |
| 2 | `build.py placement.json board` | board from the schematic netlist (`out/pcb/netlist.net`, `kicad-cli sch export netlist`): footprints, nets, fields, symbol links, outline, fiducials, In1.Cu ground zone, board texts | `out/pcb/s0_unrouted.kicad_pcb` |
| 3 | `plan.py in out` | the routing plan (order, widths, clearances, drawn geometry of USB and flash lines) executed by `route.py` (0.1 mm grid, F.Cu / B.Cu) with `router_core.c` (path search) | `out/pcb/s1_routed.kicad_pcb`, `_route.json` |
| 1–3 | `run.sh [noplace]` | steps 1–3, copies the result to `hardware/` and writes the project rules (`project.py`) | |
| 4 | `plan.py repair unrouted route.json out drc.json` | rips and re-routes the nets KiCad's DRC names | `out/pcb/r<n>.kicad_pcb` |
| 5 | `silk.py in out` | designators on the silkscreen where they have room | `out/pcb/s2_silk.kicad_pcb` |
| 6 | `zones.py in out` | ground fills on F.Cu and B.Cu | `out/pcb/s3_zones.kicad_pcb` |
| 4–6 | `post.sh` | repair loop, steps 5 and 6, result to `hardware/bass-interface.kicad_pcb` | |
| 6a | `patch.py unrouted route.json out` | joins supply / ground pads that found no via site to copper of their net that has one (F.Cu only for plane nets) | `out/pcb/r9.kicad_pcb` |
| 6b | `pockets.sh` (`necks.py` with the project venv, `keepouts.py`) | runs kicad-splitplane's own check, lists the seedless pockets behind its neck warnings and closes them with "no fill" rule areas on In2.Cu until nothing is left; notes the grid resolution that worked | `out/pcb/s4_keepouts.kicad_pcb`, `split_res.txt` |
| 7 | kicad-splitplane (MCP server: `list_power_nets`, `split_plane`) | In2.Cu split; writes `hardware/bass-interface_splitplane.kicad_pcb`, never the input | |
| 8 | `finalize.sh` | checks the split result, fills and saves all zones (`fillsave.py`), gate DRC, replaces the board, STEP export, `panel.py` | `hardware/bass-interface.kicad_pcb`, `.step`, `panel_positions.json` |

Order used for the delivered board: `run.sh` → `patch.py` on the routed state → `post.sh` (with the patched state as `s1_routed`) → `pockets.sh` → copy `s4_keepouts.kicad_pcb` to `hardware/` → `split_plane` (MCP, `res` from `split_res.txt`, `edge=1.0`, `use_rules`, `keepouts`, `report`) → `finalize.sh` → `measure.py`.

Helpers: `measure.py` (figures quoted in the notes), `drc.sh [board] [json]` (the gate command of `scripts/check.py` with a summary by type; `SEV=warning`, `N=<lines>`), `view.py board x0 y0 x1 y1 out.png` (picture of a window), `project.py` (design rules, net classes, `.kicad_dru`, stack-up), `models3d.py` (STEP models of pot, PJ-611C and DIN-327 from their drawings), `panel.py` (panel positions for the enclosure phase).

## Things that cost time (for whoever continues)

- **Regenerating the schematic (`hardware/gen/erc.sh`) gives every symbol a new identity only if the description changed its position in the list; after any schematic change export the netlist again and rebuild from step 2**, otherwise the schematic parity check reports the footprints.
- kicad-splitplane takes **every via and through-hole pad of a listed net as a seed**. A supply pin far from its source must not get a via of that net: this is what the branch nets and net ties are for (C-106). Parts of one rail must stand together (`place.py`: regions `inp_p` / `inp_n`, `met_p` / `met_n`, `railp` / `railn`, `dac`, `reg33`).
- kicad-splitplane 0.6.0 stops with a shapely `TopologyException` on this board at some grid resolutions (smoothing step); another `res` avoids it (the MCP tool has no switch for the smoothing).
- Same-net copper that is less than 0.1 mm apart is not connected for KiCad: the router keeps a second, undersize raster for connectivity (`Router.conn`).
- A fine-pitch package needs straight escape stubs on every pin before anything else is routed, and a free ring around it (`place.py` `ESCAPE`), or its pins wall each other in.
- `pcbnew` prints swig warnings on exit; filter them (`grep -v -i swig`).

## Attempt 2 (2026-11-22): how the delivered board was made

The delivered board is not a fresh run of `run.sh`. It is the reviewed routing of attempt 1 (`out/pcb/r10*`) changed locally:

1. `prep_a2.py` – placement read back from the attempt-1 board, NT706 added, C621 moved → `out/pcb/placement_a2.json`; `build.py` → `s0_unrouted.kicad_pcb`
2. `surgery.py` – nine exposed-pad vias, VBUS via pairs joined, clocks on F.Cu only, displaced nets laid again → `a2_s1`
3. `plan.py repair`, `fixnet.py <unrouted> <route.json> <out> <net...>` (single nets; `PITCH=0.8` allows closer vias for a walled-in pin) → `a2_s2 … a2_s2d`
4. `patch.py` (pads without access to their plane; `PITCH=0.8` for the last one) → `a2_s4` = `s1_routed`
5. `post.sh` (DRC repair loop, `silk.py`, `zones.py`), `pockets.sh` (rule areas, tool default resolution 0.5 mm)
6. `split_plane` through the MCP server on `hardware/bass-interface.kicad_pcb`, then `finalize.sh` (fill, DRC, `panel.py`, `checks.py`, STEP)

`place.py` and `plan.py run` contain attempt-2 edits that were tried and did not converge; they do not reproduce the delivered board.

## Phase pcb_fix (2026-11-24): RP2040 core decoupling

`fix_rp2040_decoupling.py in.kicad_pcb out.kicad_pcb` edits the reviewed board directly (C641 / C643 to RP2040 pins 45 / 23 and the local
re-laying around them; `hardware/pcb_fix_report.md`). Save to a file outside `hardware/` and copy only the `.kicad_pcb`: pcbnew's `Save` also
rewrites the `.kicad_pro` next to the target with default rules. Then `split_plane` (MCP, same arguments as before) and `finalize.sh`.
