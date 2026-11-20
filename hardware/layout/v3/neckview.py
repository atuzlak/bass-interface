#!/usr/bin/env python3
"""neckview.py <board> <net> x0 y0 x1 y1 out.png : simulated In2.Cu copper of one net (as kicad-splitplane computes it) in a window,
with the part that survives a min-neck opening in dark green, lost slivers in red, all vias as circles (KiCad mm)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../../../tools/kicad-splitplane')
import kicad_splitplane as sp, plan, pcbnew
from shapely.ops import unary_union
from shapely.geometry import box
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
o = plan.SPLIT_OPTIONS
kw = dict(res=float(o[o.index('--res') + 1]), gap=float(o[o.index('--gap') + 1]), min_neck=float(os.environ.get('SP_min_neck', o[o.index('--min-neck') + 1])), edge=float(o[o.index('--edge') + 1]))
net = sys.argv[2]; x0, y0, x1, y1 = map(float, sys.argv[3:7]); W = box(x0, y0, x1, y1)
r = sp.compute(open(sys.argv[1]).read(), 'In2.Cu', plan.SPLIT_NETS, **kw)
fig, ax = plt.subplots(figsize=(12, 12 * (y1 - y0) / (x1 - x0)))
def draw(g, **k):
    for p in sp._parts(g):
        if not p.is_empty and p.geom_type == 'Polygon': ax.fill(*p.exterior.xy, **k); [ax.fill(*i.xy, fc='w') for i in p.interiors]
for n, reg in r.regions.items():
    cu = unary_union(sp.simulate_fill(reg, n, r.holes, kw['gap'] / 2, 0.5, r.seeds)).intersection(W)
    if n == net:
        op = cu.buffer(-kw['min_neck'] / 2).buffer(kw['min_neck'] / 2)
        draw(cu, fc=(1, 0.3, 0.3)); draw(op, fc=(0.3, 0.7, 0.3))
    else: draw(cu, fc={'+5V_F': (1, 0.85, 0.6), '+10V_F': (0.7, 0.8, 1.0)}.get(n, (0.85, 0.85, 0.95)))
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        if x0 <= x <= x1 and y0 <= y <= y1:
            ax.add_patch(plt.Circle((x, y), 0.3, fill=False, ec='b' if t.GetNetname() == net else 'k', lw=1.5)); ax.text(x, y, t.GetNetname().split('/')[-1], fontsize=6, ha='center')
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.HasHole():
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            if x0 <= x <= x1 and y0 <= y <= y1: ax.text(x, y, fp.GetReference() + '.' + p.GetNumber() + ' ' + p.GetNetname().split('/')[-1], fontsize=6, ha='center', color='m')
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect('equal'); ax.grid(True, lw=0.3); plt.tight_layout(); plt.savefig(sys.argv[7], dpi=70)
sys.stdout.flush(); os._exit(0)
