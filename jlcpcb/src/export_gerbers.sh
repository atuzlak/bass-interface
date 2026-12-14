#!/bin/bash
# bass-(inter)face · prototype v1 (cost-first revision) — Gerber + drill export for JLCPCB (kicad-cli, KiCad 10).
# Settings follow JLCPCB's KiCad instructions: Protel extensions, no X2 attributes, no netlist
# attributes, soldermask subtracted from silkscreen, 4.6 mm format, Excellon drill in mm with
# decimal format, drill / place file origin (board corner; the CPL of kicad-jlcpcb-tools uses the same origin), PTH and NPTH in separate files, oval holes as G85 slots
# ("alternate"). --check-zones is mandatory (docs/05 §16a).
# The board is exported from a temporary copy; hardware/ is not written to.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/bassface_gerber_XXXXXX")"
cp "$ROOT/hardware/bass-interface.kicad_pcb" "$ROOT/hardware/bass-interface.kicad_pro" \
   "$ROOT/hardware/bass-interface.kicad_dru" "$ROOT/hardware/fp-lib-table" "$WORK/"
mkdir "$WORK/gerber"
kicad-cli pcb export gerbers -o "$WORK/gerber/" \
  -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
  --no-x2 --no-netlist --subtract-soldermask --exclude-value --check-zones --use-drill-file-origin \
  "$WORK/bass-interface.kicad_pcb"
kicad-cli pcb export drill -o "$WORK/gerber/" --format excellon --drill-origin plot \
  --excellon-zeros-format decimal --excellon-oval-format alternate -u mm --excellon-separate-th \
  --generate-report --report-path "$WORK/drill_report.txt" "$WORK/bass-interface.kicad_pcb"
# the job file is not a layer: keep it out of the archive
mv "$WORK/gerber/bass-interface-job.gbrjob" "$WORK/"
in1=$(stat -c %s "$WORK/gerber/bass-interface-In1_Cu.g1"); in2=$(stat -c %s "$WORK/gerber/bass-interface-In2_Cu.g2")
echo "In1 $in1 bytes, In2 $in2 bytes"
if [ "$in1" -lt 500000 ] || [ "$in2" -lt 500000 ]; then echo "inner layer without plane copper - not zipping" >&2; exit 1; fi
cmp "$ROOT/hardware/bass-interface.kicad_pcb" "$WORK/bass-interface.kicad_pcb"
python3 - "$WORK/gerber" "$ROOT/jlcpcb/gerbers.zip" <<'PY'
import sys, zipfile, pathlib
src, dst = pathlib.Path(sys.argv[1]), sys.argv[2]
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(src.iterdir()):
        z.write(f, f.name)
        print(f"{f.stat().st_size:8d}  {f.name}")
PY
cp "$WORK/drill_report.txt" "$ROOT/jlcpcb/src/drill_report.txt"
echo "work dir: $WORK"
