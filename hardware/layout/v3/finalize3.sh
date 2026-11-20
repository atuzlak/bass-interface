#!/bin/bash
# finalize3.sh <verified board under out/pcb/v3> : the only step that writes hardware/bass-interface.kicad_pcb.
# Refuses unless the gate's DRC command is clean on the candidate and its split report says EXIT_CODE: 0.
set -e
cd "$(dirname "$0")/.."; ROOT="$(cd ../.. && pwd)"; V=$ROOT/.venv/bin/python; B="$1"; S="${B%.kicad_pcb}"
head -1 "${S}_splitplane.md" | grep -q "EXIT_CODE: 0" || { echo "split report not clean: $(head -1 ${S}_splitplane.md)"; exit 1; }
N=0 ./drc.sh "$B" | tee /dev/stderr | grep -q "^exit 0" || { echo "DRC not clean"; exit 1; }
cp "$B" $ROOT/hardware/bass-interface.kicad_pcb
$V project.py $ROOT/hardware/bass-interface.kicad_pcb > /dev/null 2>&1
cp "${S}_splitplane.md" $ROOT/hardware/splitplane_report.md
[ -f "${S}.png" ] && cp "${S}.png" $ROOT/hardware/splitplane_preview.png
$V panel.py $ROOT/hardware/bass-interface.kicad_pcb > /dev/null 2>&1
$V measure.py $ROOT/hardware/bass-interface.kicad_pcb $ROOT/out/pcb/v3/final_measure.json > /dev/null 2>&1
(cd $ROOT && kicad-cli pcb export step --subst-models --force -o hardware/bass-interface.step hardware/bass-interface.kicad_pcb > out/pcb/v3/final_step.log 2>&1; grep -c "Could not add" out/pcb/v3/final_step.log || true)
echo FINALIZED
