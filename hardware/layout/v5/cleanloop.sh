#!/bin/bash
# cleanloop.sh <in tag> <out tag> : clean5.py on its own result until it changes nothing; the gate DRC (errors) is checked after EVERY round
cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; O=$R/out/pcb/v5; P=$R/.venv/bin/python
cp $O/$1.kicad_pcb $O/_c0.kicad_pcb; cp $O/$1.kicad_pro $O/_c0.kicad_pro 2>/dev/null
i=0
while [ $i -lt 25 ]; do
  N=0 SEV=warning ./drc.sh $O/_c$i.kicad_pcb > /dev/null; j=$((i+1))
  $P v5/clean5.py $O/_c$i.kicad_pcb $O/_c$j.kicad_pcb $O/_c$i.drc.json > $O/_c$j.fix.log 2>&1; grep "^NOTE removed" $O/_c$j.fix.log
  N=3 ./drc.sh $O/_c$j.kicad_pcb | grep -q "^exit 0" || { echo "GATE DRC NOT CLEAN after round $j"; N=3 ./drc.sh $O/_c$j.kicad_pcb | cut -c1-240; exit 1; }
  grep -q "removed 0 tracks, trimmed 0, removed 0 vias" $O/_c$j.fix.log && break
  i=$j
done
cp $O/_c$j.kicad_pcb $O/$2.kicad_pcb; cp $O/_c$j.kicad_pro $O/$2.kicad_pro; cat $O/_c*.fix.log | grep "^NOTE" | grep -v "^NOTE removed" > $O/$2.fix.log; echo "rounds $j -> $2"
