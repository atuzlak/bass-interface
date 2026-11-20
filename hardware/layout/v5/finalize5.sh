#!/bin/bash
# finalize5.sh <tag> : the only step of attempt 5 that writes into hardware/.
# <tag>.kicad_pcb under out/pcb/v5 must be: kicad-splitplane output on the final copper (<tag>_splitplane.md, EXIT_CODE: 0),
# then FILLED AND SAVED by fillsave.py.  Invariants enforced here (review B1), before and after the copy:
#   1. the file holds a stored fill for every copper zone (10 filled_polygon blocks at least);
#   2. gate DRC with --refill-zones: exit 0;   3. the same command WITHOUT --refill-zones (fills as stored): exit 0;
#   4. a plain `kicad-cli pcb export gerbers` gives the same In1 / In2 files as one with --check-zones.
set -e
cd "$(dirname "$0")/.."; ROOT="$(cd ../.. && pwd)"; V=$ROOT/.venv/bin/python; O=$ROOT/out/pcb/v5; S=$O/$1; H=$ROOT/hardware/bass-interface.kicad_pcb
check() {   # check <board> <label>
  local n; n=$(grep -c "filled_polygon" "$1" || true)
  [ "$n" -ge 10 ] || { echo "$2: only $n stored zone fills"; exit 1; }
  N=0 ./drc.sh "$1" | grep -q "^exit 0" || { echo "$2: gate DRC (with refill) not clean"; exit 1; }
  N=0 v5/drc_norefill.sh "$1" | grep -q "^exit 0" || { echo "$2: DRC WITHOUT refill not clean - stored fills are stale"; exit 1; }
  echo "$2: $n stored fills, DRC clean with and without --refill-zones"
}
head -1 "${S}_splitplane.md" | grep -q "^EXIT_CODE: 0" || { echo "split report not clean: $(head -1 ${S}_splitplane.md)"; exit 1; }
check "$S.kicad_pcb" "stage $1"
cp "$S.kicad_pcb" $H
$V project.py $H > $O/final_project.log 2>&1
cmp -s "$S.kicad_pcb" $H || { echo "project.py changed the board file after the fill"; exit 1; }
[ -f "$S.png" ] && cp "$S.png" $ROOT/hardware/splitplane_preview.png
$V v5/splitreport.py $H "${S}_splitplane.md" $ROOT/hardware/splitplane_report.md 2>/dev/null | grep "^split on"
head -1 $ROOT/hardware/splitplane_report.md | grep -q "^EXIT_CODE: 0" || { echo "split on the delivered board not clean"; exit 1; }
cmp -s "$S.kicad_pcb" $H || { echo "board file changed"; exit 1; }
$V panel.py $H > $O/final_panel.log 2>&1; grep "^panel_positions" $O/final_panel.log
$V measure.py $H $O/final_measure.json > $O/final_measure.log 2>&1
$V v5/decoup.py $H $O/final_decoup.json > $O/final_decoup.txt 2>/dev/null; tail -1 $O/final_decoup.txt
$V v5/hizscan.py $H > $O/final_hizscan.txt 2>/dev/null
$V v4/sections.py $H $O/main_only.kicad_pcb $O/front_only.kicad_pcb 2>&1 | grep "^OK"
mkdir -p $ROOT/hardware/step
(cd $ROOT && kicad-cli pcb export step --subst-models --force --user-origin 36.7x121.7mm -o hardware/bass-interface.step hardware/bass-interface.kicad_pcb > $O/final_step.log 2>&1
 cd $O && kicad-cli pcb export step --subst-models --force --user-origin 36.7x121.7mm -o $ROOT/hardware/step/main.step main_only.kicad_pcb > final_step_main.log 2>&1
 kicad-cli pcb export step --subst-models --force --user-origin 36.7x159.5mm -o $ROOT/hardware/step/front.step front_only.kicad_pcb > final_step_front.log 2>&1)
echo "STEP messages (could not / error / warning): $(cat $O/final_step*.log | grep -c -i 'could not\|error\|warn' || true)"
$V v4/stepinfo.py $ROOT/hardware/bass-interface.step $ROOT/hardware/step/main.step $ROOT/hardware/step/front.step 2>&1 | grep -v frozen | tee $O/final_stepinfo.txt
# Gerber proof on the delivered file: plain export against --check-zones (on a copy, so that the delivered file is not rewritten)
rm -rf $O/g_plain $O/g_check; mkdir -p $O/g_plain $O/g_check; cp $H $O/gchk.kicad_pcb; cp $ROOT/hardware/bass-interface.kicad_pro $O/gchk.kicad_pro
kicad-cli pcb export gerbers --layers In1.Cu,In2.Cu -o $O/g_plain/ $H > $O/g_plain.log 2>&1
kicad-cli pcb export gerbers --check-zones --layers In1.Cu,In2.Cu -o $O/g_check/ $O/gchk.kicad_pcb > $O/g_check.log 2>&1
for l in In1_Cu In2_Cu; do
  diff <(grep -v '^G04\|TF\.' $O/g_plain/*$l*) <(grep -v '^G04\|TF\.' $O/g_check/*$l*) > /dev/null || { echo "Gerber $l: plain export differs from --check-zones"; exit 1; }
  echo "Gerber $l: plain export = --check-zones export ($(stat -c %s $O/g_plain/*$l*) bytes)"
done
cmp -s "$S.kicad_pcb" $H || { echo "board file changed during finalize"; exit 1; }
check $H "delivered board"
sha256sum $H | cut -c1-64
echo FINALIZED
