#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - attempt 2 of the PCB phase: placement = the placement of the reviewed board (read back from its
routed file) with the changes the review asked for: net tie NT706 (own branch of the Hi-Z clamp) and the charge-pump capacitor
C621 moved to the PCM5102A pins (note N2).

Usage: prep_a2.py routed_attempt1.kicad_pcb out_placement.json
"""
import sys, json, math
import pcbnew
import config as cfg, place, fplib

b = pcbnew.LoadBoard(sys.argv[1])
old = {}
for f in b.GetFootprints():
    r = f.GetReference()
    if r.startswith('FID'): continue
    old[r] = [round(pcbnew.ToMM(f.GetPosition().x) - cfg.OX, 3), round(pcbnew.ToMM(f.GetPosition().y) - cfg.OY, 3), int(round(f.GetOrientationDegrees())) % 360]
pl = place.Placer()
pl.keepouts()
for (fx, fy) in cfg.FIDUCIALS:
    pl.occ[int((fy - 1.6) / place.RES):int((fy + 1.6) / place.RES), int((fx - 1.6) / place.RES):int((fx + 1.6) / place.RES)] = True
place.ESCAPE.clear()                                   # the free rings were for the first routing; now every free spot at a pin may be used
for r, (x, y, a) in old.items():
    pl.stamp(r, x, y, a)
new = [r for r in pl.comps if r not in pl.place]
print('new parts:', new)
for r in new:
    c, x, y, a = pl.best(r); pl.stamp(r, x, y, a); print('  placed', r, x, y, a)
# moved by hand (review N2): the flying capacitor of the PCM5102A charge pump, to the free place beside pins 2 / 4
MOVE = {'C621': (62.9, 48.2, 0)}
for r, (x, y, a) in MOVE.items():
    x0, y0, a0 = pl.place[r]
    pl.unstamp_all_and_restamp(r)
    cands = sorted(((abs(dx) + abs(dy), x + dx, y + dy, aa) for dx in [i * 0.2 for i in range(-12, 13)] for dy in [i * 0.2 for i in range(-12, 13)] for aa in (a, a + 90)))
    for d, cx, cy, aa in cands:
        if pl.free(pl.comps[r]['fp'], cx, cy, aa, pl.reg_mask['any']):
            pl.stamp(r, round(cx, 2), round(cy, 2), aa); print('  moved', r, 'from', (x0, y0), 'to', (round(cx, 2), round(cy, 2), aa)); break
    else:
        pl.stamp(r, x0, y0, a0); print('  nothing free within 2.4 mm for', r, (x, y))
json.dump(pl.place, open(sys.argv[2], 'w'), indent=0)
