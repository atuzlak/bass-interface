#!/usr/bin/env python3
"""view.py board.kicad_pcb x0 y0 x1 y1 out.png  - picture of a window in board coordinates (F.Cu red, B.Cu blue, pads grey with net names)"""
import sys, pcbnew, config as cfg
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6])
mm = pcbnew.ToMM
fig, ax = plt.subplots(figsize=(16, 16 * (y1 - y0) / (x1 - x0)))
sc = 16 * 72 / (x1 - x0)
for fp in b.GetFootprints():
    for p in fp.Pads():
        x, y = mm(p.GetPosition().x) - cfg.OX, mm(p.GetPosition().y) - cfg.OY
        if not (x0 - 3 < x < x1 + 3 and y0 - 3 < y < y1 + 3): continue
        bb = p.GetBoundingBox(); w, h = mm(bb.GetWidth()), mm(bb.GetHeight())
        tht = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc='#b0b0b0' if not tht else '#d0c070', ec='k', lw=0.3, zorder=3))
        n = p.GetNetname().split('/')[-1]
        if not n.startswith('unconnected'):
            ax.text(x, y, n, fontsize=max(3, min(7, sc * 0.5)), ha='center', va='center', zorder=6)
    x, y = mm(fp.GetPosition().x) - cfg.OX, mm(fp.GetPosition().y) - cfg.OY
    if x0 < x < x1 and y0 < y < y1:
        ax.text(x, y - 0.5, fp.GetReference(), fontsize=6, color='green', ha='center', zorder=7)
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        x, y = mm(t.GetPosition().x) - cfg.OX, mm(t.GetPosition().y) - cfg.OY
        ax.add_patch(Circle((x, y), 0.3, fc='#40c040', ec='k', lw=0.3, zorder=5, alpha=0.8))
    else:
        c = '#e03030' if t.GetLayer() == pcbnew.F_Cu else '#3050e0'
        ax.plot([mm(t.GetStart().x) - cfg.OX, mm(t.GetEnd().x) - cfg.OX], [mm(t.GetStart().y) - cfg.OY, mm(t.GetEnd().y) - cfg.OY], color=c,
                lw=mm(t.GetWidth()) * sc, solid_capstyle='round', alpha=0.6, zorder=4 if t.GetLayer() == pcbnew.F_Cu else 2)
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect('equal'); ax.grid(lw=0.2)
fig.savefig(sys.argv[6], dpi=70, bbox_inches='tight')
