#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - prune.py <in> <out>: remove copper that connects nothing (left by the rip-up passes).
Signal nets only (ground and supply tracks / vias are never touched: guard track, plane vias):
  exact duplicate and zero-length tracks (all nets);  track / via islands without a pad;  dead-end tracks: a track attached at one point only is removed, a free tail beyond the outermost
  attachment (pad, via, end of another track) is trimmed, repeatedly;  vias with copper on one layer only."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
import config as cfg
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
PLANE = set(['GND'] + cfg.RAILS) | {'CHASSIS'}
dead = []; cnt = dict(dup=0, zero=0, island=0, stub=0, via=0, trim=0)
def kill(t, why): b.Remove(t); dead.append(t); cnt[why] += 1
seen = set()
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_VIA_T:
        k = ('v', t.GetNetname(), t.GetPosition().x, t.GetPosition().y)
    else:
        e = sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
        if e[0] == e[1]: kill(t, 'zero'); continue
        k = (t.GetNetname(), t.GetLayer(), tuple(e))      # same ends: keep the first (widths differ by necking only)
    if k in seen: kill(t, 'dup')
    else: seen.add(k)
nets = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        n = p.GetNetname()
        if not n or n in PLANE: continue
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if p.IsOnLayer(L):
                ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, L, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE); o = ps.Outline(0)
                nets.setdefault(n, []).append(['pad', L, Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]), None, True])
for t in b.GetTracks():
    n = t.GetNetname()
    if n in PLANE or n not in nets: continue
    if t.Type() == pcbnew.PCB_VIA_T:
        nets[n].append(['via', None, Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2), t, True])
    else:
        s, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
        nets[n].append(['trk', t.GetLayer(), LineString([s, e]).buffer(mm(t.GetWidth()) / 2 - 0.002), t, True, None, None, s, e, mm(t.GetWidth())])
for n, its in nets.items():
    def on(i, L): return i[4] and (i[1] is None or i[1] == L)
    # islands without a pad
    par = list(range(len(its)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        idx = [i for i, it in enumerate(its) if on(it, L)]
        gs = [its[i][2] for i in idx]
        if not gs: continue
        tr = STRtree(gs)
        for k, g in enumerate(gs):
            for j in tr.query(g):
                if j > k and g.intersects(gs[j]): par[f(idx[k])] = f(idx[j])
    haspad = {f(i) for i, it in enumerate(its) if it[0] == 'pad'}
    for i, it in enumerate(its):
        if it[0] != 'pad' and f(i) not in haspad: it[4] = False; kill(it[3], 'island')
    def contacts(it, L):
        """parameters 0..1 along track `it` where other live copper of the net is attached (KiCad's rule: an anchor inside the shape)"""
        (x0, y0), (x1, y1) = it[7], it[8]; ln = LineString([it[7], it[8]]); w2 = it[9] / 2; out = []
        for o in its:
            if o is it or not on(o, L): continue
            if o[0] == 'trk':
                for e in (o[7], o[8]):
                    if ln.distance(Point(e)) <= w2 + 0.003: out.append(ln.project(Point(e), normalized=True))
                for e, t in ((it[7], 0.0), (it[8], 1.0)):          # my own anchor inside the other track
                    if LineString([o[7], o[8]]).distance(Point(e)) <= o[9] / 2 + 0.003: out.append(t)
            else:
                g = o[2].intersection(ln)
                if not g.is_empty:
                    for c in (g.geoms if hasattr(g, 'geoms') else [g]):
                        out += [ln.project(Point(p), normalized=True) for p in c.coords]
        return out
    changed = True
    while changed:
        changed = False
        for it in its:
            if it[0] != 'trk' or not it[4]: continue
            c = contacts(it, it[1])
            if not c: it[4] = False; kill(it[3], 'stub'); changed = True; continue
            lo, hi = min(c), max(c); L_ = LineString([it[7], it[8]]).length
            if hi - lo < 1e-6 or (hi - lo) * L_ < 0.02:        # attached at one point only: a dead end
                it[4] = False; kill(it[3], 'stub'); changed = True; continue
            if lo * L_ > 0.02 or (1 - hi) * L_ > 0.02:          # free tail(s): trim to the outermost attachment
                (x0, y0), (x1, y1) = it[7], it[8]
                a_ = (x0 + (x1 - x0) * lo, y0 + (y1 - y0) * lo) if lo * L_ > 0.02 else it[7]
                b_ = (x0 + (x1 - x0) * hi, y0 + (y1 - y0) * hi) if (1 - hi) * L_ > 0.02 else it[8]
                it[7], it[8] = a_, b_; it[2] = LineString([a_, b_]).buffer(it[9] / 2 - 0.002)
                it[3].SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a_[0]), pcbnew.FromMM(a_[1]))); it[3].SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b_[0]), pcbnew.FromMM(b_[1])))
                cnt['trim'] += 1; changed = True
        for it in its:
            if it[0] == 'via' and it[4]:
                c = Point(it[2].centroid)
                lay = [any(o is not it and on(o, L) and ((o[0] == 'pad' and o[2].intersects(it[2])) or (o[0] == 'trk' and (min(c.distance(Point(o[7])), c.distance(Point(o[8]))) <= 0.3 or LineString([o[7], o[8]]).distance(c) <= o[9] / 2 + 0.003))) for o in its) for L in (pcbnew.F_Cu, pcbnew.B_Cu)]
                if not all(lay): it[4] = False; kill(it[3], 'via'); changed = True
pcbnew.SaveBoard(sys.argv[2], b)
import project
project.main(sys.argv[2][:-10]); project.stackup(sys.argv[2][:-10])
print('OK pruned', cnt); sys.stdout.flush(); os._exit(0)
