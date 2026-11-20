#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 5: supply pin -> nearest bypass capacitor, for EVERY IC on both sections.
decoup.py <board> [out.json]     A bypass capacitor = C* with one pad on the pin's net and the other on GND.  Distance = pad centre
to pad centre (mm).  A supply pin = pad of a U* part on one of the supply nets below (the eight In2.Cu rails and the local rails
that are routed as tracks).  With --all every U* pin whose net has a capacitor to ground is listed (references, timing nodes ...)."""
import sys, json, math, collections
import pcbnew
ALL = '--all' in sys.argv; sys.argv = [a for a in sys.argv if a != '--all']
SUPPLY = {'+5V', '+3V3', '+3V3A', '+10V', '-10V', '+5V_F', '+10V_F', '-10V_F', 'VRAW_P', 'VRAW_N', '/headphone/VHP_P', '/headphone/VHP_N',
          '/usb_audio/+1V1', '/power/+5V_SW', '/power/VBUS', '/usb_audio/ADC_LDO', '/usb_audio/DAC_LDOO', '/usb_audio/DAC_VNEG', '/supervisor/+5V_HOLD', '/power/VBOOST'}
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
caps = collections.defaultdict(list)
for fp in b.GetFootprints():
    r = fp.GetReference()
    if not r.startswith('C') or fp.GetPadCount() != 2: continue
    p = list(fp.Pads()); n = [q.GetNetname() for q in p]
    for i in (0, 1):
        if n[1 - i] == 'GND' and n[i] != 'GND':
            caps[n[i]].append((r, fp.GetValue(), mm(p[i].GetPosition().x), mm(p[i].GetPosition().y), 'B' if fp.IsFlipped() else 'F'))
rows = []
for fp in b.GetFootprints():
    r = fp.GetReference()
    if not r.startswith('U'): continue
    seen = set()
    for p in fp.Pads():
        n = p.GetNetname()
        if n not in caps or (n, p.GetNumber()) in seen or not (ALL or n in SUPPLY): continue
        seen.add((n, p.GetNumber()))
        x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
        c = min(caps[n], key=lambda c: math.dist((x, y), (c[2], c[3])))
        rows.append((round(math.dist((x, y), (c[2], c[3])), 2), r, fp.GetValue(), p.GetNumber(), n, c[0], c[1], ('F' if not fp.IsFlipped() else 'B') + '/' + c[4], round(x, 2), round(y, 2)))
rows.sort(reverse=True)
for w in rows: print('%6.2f  %-5s %-14s pin %-3s %-22s %-5s %-12s %s  @%.1f/%.1f' % w)
print(len(rows), 'supply pins;', sum(1 for w in rows if w[0] > 5), 'above 5 mm;', sum(1 for w in rows if w[0] > 3), 'above 3 mm')
if len(sys.argv) > 2: json.dump([dict(zip(('mm', 'ic', 'value', 'pin', 'net', 'cap', 'cap_value', 'sides', 'x', 'y'), w)) for w in rows], open(sys.argv[2], 'w'), indent=0)
