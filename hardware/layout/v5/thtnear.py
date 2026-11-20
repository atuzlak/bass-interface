#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 5 (review N6): SMD parts on the solder side of through-hole joints.
thtnear.py <board> [limit mm, default 1.4]   lists every SMD part on the face where a through-hole part is soldered (the face
opposite to its body) that has a pad within <limit> (edge to edge) of that through-hole pad - hand-over for the assembly order."""
import sys, collections
import pcbnew
from shapely.geometry import Polygon
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 1.4
def poly(p, l):
    ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, l, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE); o = ps.Outline(0)
    return Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
tht = []; smd = []
for fp in b.GetFootprints():
    side = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu; other = pcbnew.F_Cu if fp.IsFlipped() else pcbnew.B_Cu
    for p in fp.Pads():
        if p.HasHole() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: tht.append((fp.GetReference(), other, poly(p, other)))
        elif not p.HasHole(): smd.append((fp.GetReference(), side, poly(p, side)))
res = collections.defaultdict(lambda: (9e9, ''))
for r, l, g in smd:
    for tr, tl, tg in tht:
        if tl == l and tr != r:
            d = g.distance(tg)
            if d < LIM and d < res[r][0]: res[r] = (d, tr)
by = collections.defaultdict(list)
for r, (d, tr) in res.items(): by[tr].append('%s (%.2f)' % (r, d))
for tr in sorted(by): print('%-6s %s' % (tr, ', '.join(sorted(by[tr]))))
print(len(res), 'SMD parts within %.1f mm of a through-hole solder joint on their face' % LIM)
