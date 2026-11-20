#!/bin/bash
# finalize4.sh <tag> : the only step of attempt 4 that writes into hardware/.  <tag>.kicad_pcb under out/pcb/v4 must be the
# output of kicad-splitplane on the final copper (<tag>_splitplane.md, first line EXIT_CODE: 0) and pass the gate's DRC command.
set -e
cd "$(dirname "$0")/.."; ROOT="$(cd ../.. && pwd)"; V=$ROOT/.venv/bin/python; O=$ROOT/out/pcb/v4; S=$O/$1
head -1 "${S}_splitplane.md" | grep -q "^EXIT_CODE: 0" || { echo "split report not clean: $(head -1 ${S}_splitplane.md)"; exit 1; }
N=0 ./drc.sh "$S.kicad_pcb" | tee /dev/stderr | grep -q "^exit 0" || { echo "DRC not clean"; exit 1; }
cp "$S.kicad_pcb" $ROOT/hardware/bass-interface.kicad_pcb
$V project.py $ROOT/hardware/bass-interface.kicad_pcb > $O/final_project.log 2>&1
cp "${S}_splitplane.md" $ROOT/hardware/splitplane_report.md
[ -f "$S.png" ] && cp "$S.png" $ROOT/hardware/splitplane_preview.png
$V panel.py $ROOT/hardware/bass-interface.kicad_pcb > $O/final_panel.log 2>&1; grep "^panel_positions" $O/final_panel.log
$V measure.py $ROOT/hardware/bass-interface.kicad_pcb $O/final_measure.json > $O/final_measure.log 2>&1
# STEP: the panel as manufactured, and the two sections separately (frames: see panel_positions.json, placement_for_enclosure)
$V v4/sections.py $ROOT/hardware/bass-interface.kicad_pcb $O/main_only.kicad_pcb $O/front_only.kicad_pcb 2>&1 | grep "^OK"
mkdir -p $ROOT/hardware/step
(cd $ROOT && kicad-cli pcb export step --subst-models --force --user-origin 36.7x121.7mm -o hardware/bass-interface.step hardware/bass-interface.kicad_pcb > $O/final_step.log 2>&1
 cd $O && kicad-cli pcb export step --subst-models --force --user-origin 36.7x121.7mm -o $ROOT/hardware/step/main.step main_only.kicad_pcb > final_step_main.log 2>&1
 kicad-cli pcb export step --subst-models --force --user-origin 36.7x159.5mm -o $ROOT/hardware/step/front.step front_only.kicad_pcb > final_step_front.log 2>&1)
echo "STEP messages (could not / error / warning): $(cat $O/final_step*.log | grep -c -i 'could not\|error\|warn' || true)"
$V v4/stepinfo.py $ROOT/hardware/bass-interface.step $ROOT/hardware/step/main.step $ROOT/hardware/step/front.step 2>&1 | grep -v frozen | tee $O/final_stepinfo.txt
echo FINALIZED
