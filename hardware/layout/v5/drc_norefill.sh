#!/bin/bash
# drc_norefill.sh <board.kicad_pcb> : the gate DRC command WITHOUT --refill-zones (checks the fills as stored in the file).  Report: <board>.drc_norefill.json
B="$1"; ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SCH="$ROOT/hardware/bass-interface.kicad_sch"
D="$(dirname "$B")"; S="$(basename "$B" .kicad_pcb)"
# schematic parity needs the schematic next to the board under the same name: link it for boards outside hardware/
if [ "$D" != "$ROOT/hardware" ]; then for f in "$ROOT"/hardware/*.kicad_sch; do n="$(basename "$f")"; [ "$n" = "bass-interface.kicad_sch" ] && n="$S.kicad_sch"; ln -sf "$f" "$D/$n"; done; mkdir -p "$D/lib"; [ -e "$D/lib/bassface.pretty" ] || { ln -sfn "$ROOT/hardware/lib/bassface.pretty" "$D/lib/bassface.pretty"; ln -sfn "$ROOT/hardware/lib/bassface_ee.pretty" "$D/lib/bassface_ee.pretty"; ln -sfn "$ROOT/hardware/lib/bassface_ee.3dshapes" "$D/lib/bassface_ee.3dshapes"; }; ln -sfn "$ROOT/hardware/lib/bassface.3dshapes" "$D/lib/bassface.3dshapes"; for t in fp-lib-table sym-lib-table; do [ -e "$ROOT/hardware/$t" ] && ln -sf "$ROOT/hardware/$t" "$D/$t"; done; fi
kicad-cli pcb drc --format json --severity-${SEV:-error} --exit-code-violations --schematic-parity -o "$D/$S.drc_norefill.json" "$B" > "$D/$S.drc_norefill.log" 2>&1
echo "exit $?"
"$ROOT/.venv/bin/python" - "$D/$S.drc_norefill.json" <<'P'
import json, sys, collections
d = json.load(open(sys.argv[1]))
for k in ('violations', 'unconnected_items', 'schematic_parity'):
    v = d.get(k, [])
    c = collections.Counter((x['type'], x['severity']) for x in v)
    print(k, len(v), dict(c))
    for x in v[:int(__import__('os').environ.get('N', '6'))]:
        it = x.get('items', [])
        print('   ', x['type'], '|', x['description'][:70], '|', ' ; '.join(i['description'][:60] for i in it[:2]), '|', (it[0]['pos'] if it else ''))
P
