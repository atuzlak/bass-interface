#!/usr/bin/env python3
"""Diagnosis only: where are the necks / pieces that kicad-splitplane warns about?  necks.py <board> (uses the tool's own library functions)"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__) + '/../../tools/kicad-splitplane')
import kicad_splitplane as sp
import config as cfg, plan
from shapely.ops import unary_union
o = plan.SPLIT_OPTIONS
kw = dict(res=float(o[o.index('--res') + 1]), gap=float(o[o.index('--gap') + 1]), min_neck=float(o[o.index('--min-neck') + 1]), edge=float(o[o.index('--edge') + 1]) if '--edge' in o else 0.5)
import os
for k_ in ('gap', 'min_neck', 'edge', 'res'):
    if os.environ.get('SP_' + k_): kw[k_] = float(os.environ['SP_' + k_])
r = sp.compute(open(sys.argv[1]).read(), 'In2.Cu', plan.SPLIT_NETS, **kw)
print('\n'.join(l for l in r.log if l.startswith('!') or l.startswith('OK')))
E = lambda x, y: ('main X%.1f Y%.1f' % (x - cfg.OX, cfg.OY - y)) if y < 119 else ('front X%.1f Z%.1f' % (x - cfg.OX, cfg.FOY - y))
for net, reg in r.regions.items():
    copper = unary_union(sp.simulate_fill(reg, net, r.holes, kw['gap'] / 2, 0.5, r.seeds))
    mn = kw['min_neck']
    opened = copper.buffer(-mn / 2).buffer(mn / 2)
    parts = sp._parts(opened)
    if len(parts) > len(sp._parts(copper)):
        lost = copper.difference(opened.buffer(0.05))
        # neck = lost pieces that touch two different opened parts
        for p in sp._parts(lost):
            t = [i for i, q in enumerate(parts) if q.distance(p) < 0.12]
            if len(t) >= 2:
                c = p.centroid
                print('  neck', net, E(c.x, c.y), 'area %.2f' % p.area)
        for q in sorted(parts, key=lambda q: q.area)[:-1]:
            c = q.centroid
            print('  small part', net, E(c.x, c.y), 'area %.1f' % q.area)
