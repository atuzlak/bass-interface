#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 5: what lies within 3 mm of the Hi-Z input node on the same copper layer?
hizscan.py <board> [limit mm]    Hi-Z copper = pads, tracks, vias of IN_TIP / IN_A / IN_HIZ (the through-hole tip pad of J101 is on
F.Cu and B.Cu).  Prints per foreign net and layer the smallest edge-to-edge distance and whether it is a track / via or only a pad."""
import sys, collections
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
HIZ = ('/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ')
L = {pcbnew.F_Cu: 'F.Cu', pcbnew.B_Cu: 'B.Cu'}
def padpoly(p, l):
    ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, l, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE); o = ps.Outline(0)
    return Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
items = []   # (net, layer, kind, ref, geom)
for fp in b.GetFootprints():
    for p in fp.Pads():
        for l in L:
            if p.IsOnLayer(l): items.append((p.GetNetname(), l, 'pad', fp.GetReference() + '.' + p.GetNumber(), padpoly(p, l)))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2)
        for l in L: items.append((t.GetNetname(), l, 'via', '', g))
    elif t.GetLayer() in L:
        items.append((t.GetNetname(), t.GetLayer(), 'track', '', LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)))
res = collections.defaultdict(lambda: [9e9, set(), None])
for l in L:
    hz = unary_union([g for n, ll, k, r, g in items if n in HIZ and ll == l])
    if hz.is_empty: continue
    for n, ll, k, r, g in items:
        if ll != l or n in HIZ: continue
        d = g.distance(hz)
        if d < LIM:
            e = res[(n, L[l])]; e[1].add(k if k != 'pad' else 'pad ' + r)
            if d < e[0]: e[0] = d; c = g.centroid; e[2] = (round(c.x, 1), round(c.y, 1))
for (n, l), (d, kinds, at) in sorted(res.items(), key=lambda kv: kv[1][0]):
    print('%5.2f mm  %-5s %-24s %s  %s' % (d, l, n or '(no net)', at, ', '.join(sorted(kinds))[:110]))
