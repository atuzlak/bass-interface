#!/bin/bash
# stage.sh <fix script> <in tag> <out tag> : run one fix script (in -> out under out/pcb/v5), then the gate DRC on the result
cd "$(dirname "$0")"; R="$(cd ../../.. && pwd)"; O=$R/out/pcb/v5
$R/.venv/bin/python "$1" $O/$2.kicad_pcb $O/$3.kicad_pcb > $O/$3.fix.log 2>&1 || { echo FIX FAILED; tail -5 $O/$3.fix.log; exit 1; }
grep -E '^(OK|NOTE|WARN)' $O/$3.fix.log
N=${N:-12} SEV=${SEV:-error} ../drc.sh $O/$3.kicad_pcb
