#!/bin/bash
# regenerate, re-save in the native KiCad 10 file format (kicad-cli sch upgrade), full ERC summary (all severities)
cd "$(dirname "$0")" && ../../.venv/bin/python design.py 2>&1 | grep -v Runtime
cd .. && for f in *.kicad_sch; do kicad-cli sch upgrade --force "$f" >/dev/null 2>&1 || echo "upgrade failed: $f"; done
kicad-cli sch erc --format json --severity-all -o ../out/erc_all.json bass-interface.kicad_sch
python3 - <<'P'
import json,collections
d=json.load(open('../out/erc_all.json'))
c=collections.Counter(); ex={}
for sh in d['sheets']:
    for v in sh['violations']:
        k=(v['severity'],v['type']); c[k]+=1
        ex.setdefault(k,[]).append(sh['path']+' | '+v['description']+' | '+'; '.join(i['description'] for i in v['items']))
for k,n in c.most_common():
    print(k,n)
    for e in ex[k][:12]: print('     ',e[:260])
P
