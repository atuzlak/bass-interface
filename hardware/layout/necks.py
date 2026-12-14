#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - where are the necks kicad-splitplane warns about?  Runs the tool's own partition and check
(its Python module, read-only) on a board and lists, per net, the pieces of copper that hang on a passage narrower than min_neck:
position in BOARD coordinates, area, and the nearest vias / pins of other nets that pinch the passage.

Usage (project venv): necks.py board.kicad_pcb [res] [min_neck] [gap] [edge]
Writes <board>.pockets.json: bounding boxes (board coordinates, 0.3 mm margin) of the pieces that contain no seed of their net.
"""
import sys
from shapely.geometry import Point
from shapely.ops import unary_union
import kicad_splitplane as ks

sys.path.insert(0, __file__.rsplit('/', 1)[0])
OX, OY = 100.0, 40.0
NETS = ['+5V', '+3V3', '+3V3A', '+5VA', '+8V2', '-7V8']
board = sys.argv[1]; res = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
mn = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
gap = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15; edge = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
r = ks.compute(open(board).read(), 'In2.Cu', NETS, gap=gap, edge=edge, min_neck=mn, res=res, keepouts=True)
print('\n'.join(l for l in r.log if l.startswith('!')) or 'no warnings')
import json
pockets = []
for net, reg in sorted(r.regions.items()):
    isl = sorted(ks._parts(reg), key=lambda p: -p.area)
    if len(isl) > 1:
        for p in isl:
            c = p.representative_point()
            print('   %s island %.0f mm2 at (%.1f, %.1f), bounds %s, seeds %s' % (net, p.area, c.x - OX, c.y - OY,
                  [round(v - o, 1) for v, o in zip(p.bounds, (OX, OY, OX, OY))],
                  [(round(x - OX, 1), round(y - OY, 1)) for x, y, n in r.seeds if n == net and p.buffer(0.5).contains(Point(x, y))][:6]))
    filled = ks.simulate_fill(reg, net, r.holes, gap / 2, 0.5, r.seeds)
    copper = unary_union(filled)
    opened = copper.buffer(-mn / 2).buffer(mn / 2)
    parts = sorted(ks._parts(opened), key=lambda p: -p.area)
    if len(parts) <= len(ks._parts(copper)): continue
    print(net, ': %d pieces after opening by %.1f mm; main %.0f mm2' % (len(parts), mn, parts[0].area))
    for p in parts[1:]:
        c = p.representative_point()
        seeds = [(round(x - OX, 1), round(y - OY, 1)) for x, y, n in r.seeds if n == net and p.buffer(1.0).contains(Point(x, y))]
        near = sorted(((h.shape.distance(p), h) for h in r.holes if h.net != net), key=lambda t: t[0])[:4]
        if not seeds:
            x0, y0, x1, y1 = p.bounds; pockets.append([round(x0 - OX - 0.3, 2), round(y0 - OY - 0.3, 2), round(x1 - OX + 0.3, 2), round(y1 - OY + 0.3, 2), net])
        print('   piece %.1f mm2 at (%.1f, %.1f)  own seeds in it: %s  pinched by: %s' % (
            p.area, c.x - OX, c.y - OY, seeds, ', '.join('%s(%.1f,%.1f)' % ((h.net or '-').split('/')[-1], h.x - OX, h.y - OY) for d, h in near)))
json.dump(pockets, open(board + '.pockets.json', 'w'))
print('pockets without a seed:', len(pockets))
