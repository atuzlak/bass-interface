#!/bin/bash
# finds the seedless pockets of the In2.Cu split with the tool's own check (necks.py) at the tool's DEFAULT grid resolution (0.5 mm) and
# closes them with "no fill" rule areas, until kicad-splitplane has nothing left to warn about.
# Input: out/pcb/s3_zones.kicad_pcb, output: out/pcb/s4_keepouts.kicad_pcb.  RES can be set to look at another resolution; the delivered
# board must be clean at 0.5.
cd "$(dirname "$0")/../.."
RES=${RES:-0.5}
P=out/pcb; rm -f $P/pockets_*.json $P/split_ok.txt; LIST=""
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  python3 hardware/layout/keepouts.py $P/s3_zones.kicad_pcb $LIST $P/s4_keepouts.kicad_pcb 2>&1 | grep -v -i swig
  rm -f $P/s4_keepouts.kicad_pcb.pockets.json
  .venv/bin/python hardware/layout/necks.py $P/s4_keepouts.kicad_pcb $RES 1.0 > $P/necks.log 2>&1
  [ -f $P/s4_keepouts.kicad_pcb.pockets.json ] || { echo "round $i: tool stopped at res $RES:"; tail -2 $P/necks.log; exit 1; }
  echo "round $i, res $RES:"; grep -v "Runtime\|^!" $P/necks.log | cut -c1-200
  if grep -q "no warnings" $P/necks.log; then echo "clean at res $RES" > $P/split_ok.txt; break; fi
  n=$(python3 -c "import json;print(len(json.load(open('$P/s4_keepouts.kicad_pcb.pockets.json'))))")
  [ "$n" = "0" ] && { echo "warnings left that are not seedless pockets"; grep "^!" $P/necks.log; grep island $P/necks.log; exit 1; }
  cp $P/s4_keepouts.kicad_pcb.pockets.json $P/pockets_$i.json; LIST="$LIST $P/pockets_$i.json"
done
