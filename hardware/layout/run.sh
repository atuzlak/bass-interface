#!/bin/bash
# placement -> board -> routing (stages s0, s1 in out/pcb); the result is copied to hardware/ for the DRC
cd "$(dirname "$0")"
set -e
[ "$1" = "noplace" ] || python3 place.py ../../out/pcb/placement.json 2 2>&1 | grep -v -i swig | grep -c OVERFLOW || true
python3 build.py ../../out/pcb/placement.json ../../out/pcb/s0_unrouted.kicad_pcb 2>&1 | grep -v -i swig | tail -1
python3 -u plan.py ../../out/pcb/s0_unrouted.kicad_pcb ../../out/pcb/s1_routed.kicad_pcb > ../../out/pcb/route.log 2>&1
grep -v -i "swig\|^$\|no way\|   FAIL" ../../out/pcb/route.log | tail -${TAILN:-6}
cp ../../out/pcb/s1_routed.kicad_pcb ../bass-interface.kicad_pcb
python3 project.py ../bass-interface.kicad_pcb
