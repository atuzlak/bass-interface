#!/bin/bash
# chain.sh <tag> <fr passes> <fr timeout s> : placement -> board -> scripted routing -> ground -> split -> Freerouting -> ground fan-out -> DRC
# everything under out/pcb/v2/<tag>_*; progress in out/pcb/v2/<tag>_chain.log
cd "$(dirname "$0")"; V=../../.venv/bin/python; O=../../out/pcb/v2; T=$1
{
$V place2.py $O/${T}_placement 0.0 2>&1 | grep -a -E "OVERLAP|^placed|no room|Error|^signal" | cut -c1-200
$V build.py $O/${T}_placement.json $O/${T}_unrouted.kicad_pcb 2>&1 | tail -1
$V route2.py $O/${T}_unrouted.kicad_pcb $O/${T}_pre.kicad_pcb ${MODE:-power} 2>&1 | grep -a -E "^total|^after fanout|^usb|critical" | cut -c1-400
$V finish.py gnd $O/${T}_pre.kicad_pcb $O/${T}_gnd.kicad_pcb 2>&1 | tail -1
$V finish.py split $O/${T}_gnd.kicad_pcb $O/${T}_split.kicad_pcb $O/${T}_splitplane_report.md 2>&1 | grep -a -E "^  !|exit code" | cut -c1-120
N=8 ./drc.sh $O/${T}_split.kicad_pcb 2>&1 | grep -a -v "unconnected_items |" | cut -c1-230 | head -12
rm -f $O/${T}_fr.frlog $O/${T}_fr.ses
$V fr2.py $O/${T}_pre.kicad_pcb $O/${T}_split.kicad_pcb $O/${T}_fr.kicad_pcb ${2:-12} ${3:-5400} 2>&1 | grep -a -v -E "swig|frozen" | cut -c1-200
grep -a -E "pass #|stage completed" $O/${T}_fr.frlog | cut -c66-180 | tail -3
echo FR_DONE
echo CHAIN_DONE
} > $O/${T}_chain.log 2>&1
./tail.sh $T
