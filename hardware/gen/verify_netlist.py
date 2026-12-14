#!/usr/bin/env python3
"""Compare the netlist KiCad extracts from the generated schematic with the design description."""
import json, subprocess, sys, tempfile, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kisch import parse, kids, kid
out = Path(os.environ.get("TMPDIR", "/tmp")) / "bassface.net"
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(HERE.parent / "bass-interface.kicad_sch")], check=True, capture_output=True)
t = parse(out.read_text())
got = {}
for n in kids(kid(t, "nets"), "net"):
    name = str(kid(n, "name")[1])
    got[name] = sorted((str(kid(x, "ref")[1]), str(kid(x, "pin")[1])) for x in kids(n, "node"))
want = json.loads((HERE / "netlist_intended.json").read_text())
# parts on the front panel PCB are excluded from this board (on_board = no) and do not appear in KiCad's netlist
panel = {r for r, p in want["bom"].items() if p.get("board") == "panel"}
wn = {k: sorted(set(t for t in map(tuple, v) if t[0] not in panel)) for k, v in want["nets"].items()}
wn = {k: v for k, v in wn.items() if v}
def key(nodes): return tuple(nodes)
gset = {key(v): k for k, v in got.items()}
bad = 0
for k, v in wn.items():
    if key(v) not in gset:
        bad += 1
        print("MISMATCH", k, "intended", v[:8], "..." if len(v) > 8 else "")
        cand = [gk for gk, gv in got.items() if set(gv) & set(v)]
        for c in cand[:3]:
            print("     kicad net", c, got[c][:8])
ncpins = {tuple(x) for x in want["nc"]}
multi = [k for k, v in got.items() if len(v) == 1 and tuple(v[0]) not in ncpins and not k.startswith("unconnected")]
comps = kids(kid(t, "components"), "comp")
print(f"components in KiCad netlist: {len(comps)}; intended nets: {len(wn)}; KiCad nets: {len(got)}; mismatches: {bad}")
print("single-pin nets:", multi)
nofp = [str(kid(c, 'ref')[1]) for c in comps if not kid(c, 'footprint') or not kid(c, 'footprint')[1]]
print("components without footprint:", nofp)
sys.exit(1 if bad else 0)
