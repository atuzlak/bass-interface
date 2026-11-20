#!/bin/bash
# tail.sh <tag> : stages after Freerouting.  close open connections in free space -> ground fan-out -> widen necked tracks ->
# local repair (twice) -> final split of In2.Cu -> DRC.   Log: out/pcb/v2/<tag>_tail.log
cd "$(dirname "$0")"; V=../../.venv/bin/python; O=../../out/pcb/v2; T=$1
{
N=0 ./drc.sh $O/${T}_fr.kicad_pcb | head -3 | cut -c1-200
SKIP_GND=1 $V closeopen.py $O/${T}_fr.kicad_pcb $O/${T}_fr.drc.json $O/${T}_c1.kicad_pcb 2>&1 | grep -a -E "^open" | cut -c1-300
$V gndfan.py $O/${T}_c1.kicad_pcb $O/${T}_gf.kicad_pcb 2>&1 | grep -a -E "^ground" | cut -c1-400
$V widen.py $O/${T}_gf.kicad_pcb $O/${T}_w.kicad_pcb 2>&1 | grep -a widened
N=0 ./drc.sh $O/${T}_w.kicad_pcb | cut -c1-200
$V fixlocal.py $O/${T}_w.kicad_pcb $O/${T}_w.drc.json $O/${T}_pre_route.json $O/${T}_fx.kicad_pcb 2>&1 | grep -a -E "^fixlocal" | cut -c1-900
N=0 ./drc.sh $O/${T}_fx.kicad_pcb | cut -c1-200
$V fixlocal.py $O/${T}_fx.kicad_pcb $O/${T}_fx.drc.json $O/${T}_pre_route.json $O/${T}_fx2.kicad_pcb 2>&1 | grep -a -E "^fixlocal" | cut -c1-900
$V finish.py split $O/${T}_fx2.kicad_pcb $O/${T}_fin.kicad_pcb $O/${T}_fin_splitplane.md 2>&1 | grep -a -E "^  !|exit code|^OK|error" | cut -c1-150 | head -12
N=14 ./drc.sh $O/${T}_fin.kicad_pcb 2>&1 | cut -c1-230 | head -24
echo TAIL_DONE
} > $O/${T}_tail.log 2>&1
