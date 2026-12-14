#!/bin/bash
# after run.sh: repair what KiCad's DRC still reports, designators, outer ground fills.  Result: hardware/bass-interface.kicad_pcb, ready for
# kicad-splitplane (MCP server: list_power_nets, split_plane) -> finalize.sh
cd "$(dirname "$0")"
P=../../out/pcb
cp $P/s1_routed.kicad_pcb $P/r0.kicad_pcb; cp $P/s1_routed_route.json $P/r0_route.json
for i in 1 2 3 4 5; do
  j=$((i-1))
  cp $P/r$j.kicad_pcb ../bass-interface.kicad_pcb; python3 project.py ../bass-interface.kicad_pcb
  ./drc.sh hardware/bass-interface.kicad_pcb out/drc_r$j.json > $P/r$j.drc.txt
  python3 - ../../out/drc_r$j.json <<'PY' && break
import json, sys, re
d = json.load(open(sys.argv[1]))
plane = ('+5V', '+3V3', '+3V3A', '+5VA', '+8V2', '-7V8', 'GND')
bad = len(d.get('violations', []))
for v in d.get('unconnected_items', []):
    m = re.search(r'\[([^\]]+)\]', v['items'][0]['description'])
    if not m or m.group(1) not in plane: bad += 1
print('repair round: items to fix =', bad)
sys.exit(0 if bad == 0 else 1)
PY
  python3 plan.py repair $P/s0_unrouted.kicad_pcb $P/r${j}_route.json $P/r$i.kicad_pcb ../../out/drc_r$j.json 2>&1 | grep -v -i "swig\|^$\|no way" | tail -3
done
python3 silk.py $P/r$j.kicad_pcb $P/s2_silk.kicad_pcb 2>&1 | grep -v -i swig | tail -1
python3 zones.py $P/s2_silk.kicad_pcb $P/s3_zones.kicad_pcb 2>&1 | grep -v -i swig | tail -1
cp $P/s3_zones.kicad_pcb ../bass-interface.kicad_pcb; python3 project.py ../bass-interface.kicad_pcb
rm -f ../bass-interface_splitplane*
N=10 ./drc.sh
