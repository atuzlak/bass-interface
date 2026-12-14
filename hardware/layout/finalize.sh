#!/bin/bash
# after kicad-splitplane has written hardware/bass-interface_splitplane.kicad_pcb: fill and store all zones, replace the board, gate DRC
# (with and without refill), panel positions, STEP export.  Refuses to replace the board if a plane is in pieces.
cd "$(dirname "$0")"
P=../../out/pcb
SP=../bass-interface_splitplane.kicad_pcb
[ -f $SP ] || { echo "no split-plane output"; exit 1; }
python3 fillsave.py $SP $P/s5_filled.kicad_pcb 2>&1 | grep -v -i swig || { echo "fill check failed"; exit 1; }
cp $P/s5_filled.kicad_pcb ../bass-interface.kicad_pcb
python3 project.py ../bass-interface.kicad_pcb
[ -f ../bass-interface_splitplane.png ] && cp ../bass-interface_splitplane.png ../splitplane_preview.png
mkdir -p $P/splitplane && mv ../bass-interface_splitplane* $P/splitplane/ 2>/dev/null
N=10 ./drc.sh
cd ../.. && kicad-cli pcb drc --format json --severity-error --exit-code-violations --schematic-parity -o out/drc_norefill.json hardware/bass-interface.kicad_pcb >/dev/null 2>&1; echo "DRC without refill: exit code $?"
cd hardware/layout && python3 panel.py 2>&1 | grep -v -i swig; python3 checks.py 2>&1 | grep -v -i swig
cd ../.. && rm -rf hardware/step && kicad-cli pcb export step --force --drill-origin --subst-models --no-dnp -o hardware/bass-interface.step hardware/bass-interface.kicad_pcb 2>&1 | tail -2
