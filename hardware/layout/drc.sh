#!/bin/bash
# gate DRC (the command of scripts/check.py) on hardware/bass-interface.kicad_pcb, with a summary by type.  SEV=warning for the warning list.
cd "$(dirname "$0")/../.." && mkdir -p out
B=${1:-hardware/bass-interface.kicad_pcb}; O=${2:-out/drc.json}
kicad-cli pcb drc --format json --severity-${SEV:-error} --exit-code-violations --schematic-parity --refill-zones -o "$O" "$B" >/dev/null 2>&1
echo "exit code $?"
python3 - "$O" "${N:-6}" <<'P'
import json, sys, collections
d = json.load(open(sys.argv[1])); n = int(sys.argv[2])
for key in ('violations', 'unconnected_items', 'schematic_parity'):
    c = collections.Counter(v['type'] for v in d.get(key, []))
    print(key, len(d.get(key, [])), dict(c))
    seen = collections.Counter()
    for v in d.get(key, []):
        seen[v['type']] += 1
        if seen[v['type']] <= n:
            print('   ', v['type'], '|', v['description'][:90], '|', '; '.join('%s @(%.2f,%.2f)' % (i['description'][:60], i['pos']['x'] - 100, i['pos']['y'] - 40) for i in v['items']))
P
