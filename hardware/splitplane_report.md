EXIT_CODE: 0

# bass-(inter)face · prototype v1 — kicad-splitplane result for In2.Cu (phase pcb_fix, re-run 2026-11-24)

**Re-run in phase `pcb_fix` (2026-11-24).** C641 / C643 were moved to RP2040 pins 45 / 23 (`hardware/pcb_fix_report.md`). That moved one
supply via (+3V3 via of C636: (90.4, 31.4) -> (91.4, 32.4), board coordinates) and changed GND and signal vias in the RP2040 corner, so In2.Cu
was split again with **the same call as the delivered attempt-2 run** (below), through the MCP server, on the edited board. Result:
`ok: true`, no warnings, 70 seeds, the six zone areas identical to the attempt-2 run to the digit (the moved via stays inside the +3V3 area).
`hardware/layout/finalize.sh` then filled and stored all zones (every In2.Cu zone one piece, In1.Cu unchanged apart from the via clearances)
and ran the gate DRC: 0 violations, 0 unconnected, 0 parity issues, with and without `--refill-zones`. The JSON below is the 2026-11-24 result
(it is the same as the 2026-11-22 one apart from the log line "removed 6 existing zone(s)", which the tool writes when it replaces the old zones).

Original heading of this report: PCB attempt 2, final run, 2026-11-22.

Tool: kicad-splitplane 0.6.0, called through its MCP server (`list_power_nets`, then `split_plane`), following the `kicad-splitplane` skill.
`EXIT_CODE: 0` because the tool returned `ok: true` with an empty warning list.

Call (the grid resolution is **not given: the tool's default, 0.5 mm**; `min_neck` default 1.0 mm):

```
list_power_nets(board_path="hardware/bass-interface.kicad_pcb")
split_plane(board_path="hardware/bass-interface.kicad_pcb",
            nets=["+5V", "+3V3", "+3V3A", "+5VA", "+8V2", "-7V8"],
            layer="In2.Cu", use_rules=True, keepouts=True, report=True, edge=1.0)
```

`edge=1.0`: the plane ends 1.0 mm from the board edges (the long edges run in the slots of the box). Input: the routed board with every supply via in place and seven "no fill" rule areas on In2.Cu.

## `list_power_nets` (as returned)

```json
{"board": "hardware/bass-interface.kicad_pcb",
 "copper_layers": ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"],
 "nets": [{"name": "+3V3", "vias_tht": 22, "smd": 28}, {"name": "+5V", "vias_tht": 12, "smd": 13},
          {"name": "+8V2", "vias_tht": 10, "smd": 11}, {"name": "-7V8", "vias_tht": 9, "smd": 11},
          {"name": "/power/VBUS", "vias_tht": 5, "smd": 8}, {"name": "/supervisor/PWR_BAD_N", "vias_tht": 8, "smd": 5},
          {"name": "/power/VBUS_F", "vias_tht": 0, "smd": 4}]}
```

The tool's name filter does not list `+3V3A` (9 seeds) and `+5VA` (8 seeds); both are supply nets of the plane and were given to `split_plane` by name. VBUS and VBUS_F are routed as tracks, PWR_BAD_N is a signal: not on the plane. Also not on the plane, by design (`docs/05_layout_notes.md` §6, §7): GND (its own plane, In1.Cu), the raw rails, and the six branch nets behind net ties.

## `split_plane` result (as returned)

```json
{
  "ok": true,
  "layer": "In2.Cu",
  "nets": ["+3V3", "+3V3A", "+5V", "+5VA", "+8V2", "-7V8"],
  "zones": {
    "+3V3":  {"parts": 1, "area_mm2": 934.24,  "seeds": 22},
    "+3V3A": {"parts": 1, "area_mm2": 1386.99, "seeds": 9},
    "+5V":   {"parts": 1, "area_mm2": 1244.6,  "seeds": 12},
    "+5VA":  {"parts": 1, "area_mm2": 706.76,  "seeds": 8},
    "+8V2":  {"parts": 1, "area_mm2": 3018.99, "seeds": 10},
    "-7V8":  {"parts": 1, "area_mm2": 1772.35, "seeds": 9}
  },
  "warnings": [],
  "log": [
    "design rules: gap 0.15 mm (clearance 0.15 mm; net classes +5V=Power, +3V3=Power, +3V3A=Power, +5VA=Power, +8V2=Power, -7V8=Power), edge 1 mm (copper-to-edge 0.3 mm)",
    "  note: custom rules in bass-interface.kicad_dru are not read; check the gap against them",
    "70 seeds on In2.Cu: +5V=12, +3V3=22, +3V3A=9, +5VA=8, +8V2=10, -7V8=9",
    "7 keepout area(s) on In2.Cu left free",
    "routing order: +5V -> +5VA -> -7V8 -> +3V3 -> +3V3A -> +8V2",
    "OK: one connected zone per net, no thin necks",
    "removed 6 existing zone(s) of these nets on In2.Cu"
  ],
  "keepouts": 7,
  "gap": 0.15,
  "edge": 1.0,
  "files": {
    "board": "hardware/bass-interface_splitplane.kicad_pcb",
    "preview": "hardware/bass-interface_splitplane.png",
    "project": ["hardware/bass-interface_splitplane.kicad_pro", "hardware/bass-interface_splitplane.kicad_prl"],
    "report": "hardware/bass-interface_splitplane_report.html"
  }
}
```

The custom rules file has no clearance rule (hole size, annular ring, USB track width, no tracks on the inner layers), so the 0.15 mm gap is the board's rule.

## The same input at other grid resolutions (command line, `--rules --keepouts --edge 1.0 --json`, copies in `out/pcb/sp/`)

Recorded because the review of attempt 1 found that a resolution had been chosen without stating what the default gives. The delivered board is made for the default; nothing was tuned for the other values.

| `--res` | Exit code | Result |
|---|---:|---|
| **0.5 (default)** | **0** | **`ok: true`, no warnings** |
| 0.55 | 1 | `+3V3A: has a neck narrower than 1.0 mm` |
| 0.6 | 1 | `-7V8: has a neck narrower than 1.0 mm` |
| 0.45 | 1 | `+3V3A: has a neck narrower than 1.0 mm` |
| 0.4 | 1 | `+3V3A: has a neck narrower than 1.0 mm` |
| 0.3 | 1 | `+8V2: has a neck narrower than 1.0 mm` |
| 0.25 | 1 | `+3V3: has a neck narrower than 1.0 mm`, `+5VA: has a neck narrower than 1.0 mm` |
| 0.35 | – | the tool stops with a shapely `TopologyException` (smoothing step), no result |
| 0.65 | 0 | `ok: true`, no warnings |
| 0.7 | 0 | `ok: true`, no warnings |

**pcb_fix re-run (2026-11-24, review A2-5):** all nine values above were run again on the edited board (scratch copies in `out/pcb_fix/res/`);
every line of this table is the 2026-11-24 result and is the same as the reviewer's figures for the attempt-2 board. The rows 0.25, 0.35, 0.65 and
0.7 were missing from the attempt-2 report. No resolution gives islands; 0.35 stops with an exception, which the earlier sentence here
("no resolution ... stops with an exception") had wrongly excluded. **The result is clean at the default resolution only.** The rule areas were found with the tool's neck check at the default grid; the necks reported at the other grids were not examined one by one, so it is not established whether they are further seedless pockets of the kind described below or narrow places in a supply path. The zones as KiCad fills and stores them are one piece per net.

## How the warnings were removed (attempts 1 and 2)

| Stage | Tool result | What was changed (as the skill describes) |
|---|---|---|
| every supply pin of the six rails with its own via | 2 … 5 islands per net, zones over foreign vias, necks | **Vias grouped:** only the consumers at each source keep plane vias; the others are on branch nets behind net ties (C-106, C-116); placement keeps +8V2 parts left of x = 32 mm and −7V8 parts right of it; rail test points inside their areas |
| after that | +5V in 2 islands | **Vias moved:** U702 and R704 to the border of the +5V and +3V3 areas |
| after that | one zone per net; "neck narrower than 1.0 mm" on several nets | each neck located with the tool's own check (`hardware/layout/necks.py`): pockets of 1 … 5 mm² **without any supply pin**, enclosed by pot pins, by the front jacks' outer pin rows next to the slot edges, or by groups of signal vias. **Keep-outs** (`keepouts=True`): six fixed rule areas (three pot pin fields, the header, two edge strips at the front jacks) and one over a via group at (71, 34); `min_neck` left at 1.0 mm |
| final (attempt 2, default resolution) | **`ok: true`, no warnings** | – |

Attempt 1 had recorded its final run at `res=0.55` with the remark that the tool stops with an exception at 0.5 mm. That was true for an intermediate board only; on the board delivered then, 0.5 mm completed with two neck warnings (review M2). This report replaces it.

After the split: zones filled and stored with KiCad (`hardware/layout/fillsave.py`: every In2.Cu zone one piece), gate DRC with schematic parity 0 violations / 0 unconnected / 0 parity issues with and without `--refill-zones`.
