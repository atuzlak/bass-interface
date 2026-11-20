#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - quick copper preview of a board window (review aid): view.py x0 y0 x1 y1 out.png [board]"""
import sys
import pcbnew
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Circle
import config as cfg
x0, y0, x1, y1 = map(float, sys.argv[1:5])
b = pcbnew.LoadBoard(sys.argv[6] if len(sys.argv) > 6 else cfg.BOARD)
mm = pcbnew.ToMM
fig, ax = plt.subplots(figsize=(16, 16 * (y1 - y0) / (x1 - x0)))
col = {pcbnew.F_Cu: (0.85, 0.1, 0.1), pcbnew.B_Cu: (0.1, 0.25, 0.9)}
def inwin(x, y): return x0 - 2 <= x <= x1 + 2 and y0 - 2 <= y <= y1 + 2
for fp in b.GetFootprints():
    p = fp.GetPosition()
    if not inwin(mm(p.x), mm(p.y)) and len(list(fp.Pads())) < 5:
        continue
    for pad in fp.Pads():
        for L in (pcbnew.B_Cu, pcbnew.F_Cu):
            if pad.IsOnLayer(L):
                ps = pcbnew.SHAPE_POLY_SET(); pad.TransformShapeToPolygon(ps, L, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
                o = ps.Outline(0)
                ax.add_patch(MP([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())], fc=col[L], alpha=0.35, ec='none'))
    if inwin(mm(p.x), mm(p.y)):
        ax.text(mm(p.x), mm(p.y), fp.GetReference(), fontsize=5, ha='center', va='center', color='k')
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        c = t.GetPosition()
        if inwin(mm(c.x), mm(c.y)):
            ax.add_patch(Circle((mm(c.x), mm(c.y)), 0.25, fc='g', alpha=0.8))
    else:
        s, e = t.GetStart(), t.GetEnd()
        if inwin(mm(s.x), mm(s.y)) or inwin(mm(e.x), mm(e.y)):
            ax.plot([mm(s.x), mm(e.x)], [mm(s.y), mm(e.y)], color=col[t.GetLayer()], lw=mm(t.GetWidth()) * 72 * 16 / (x1 - x0) / 1.0, alpha=0.7, solid_capstyle='round')
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect('equal'); ax.grid(True, lw=0.2)
plt.tight_layout(); plt.savefig(sys.argv[5], dpi=100)
