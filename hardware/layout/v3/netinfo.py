#!/usr/bin/env python3
"""netinfo.py <board> <net> [-v]: connected copper clusters of one net (pads, tracks, vias; F.Cu / B.Cu geometry, vias join layers;
plane layers ignored).  -v lists every track of every cluster."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
mm = pcbnew.ToMM
def clusters(b, name):
    its = []   # (kind, label, {layer: geom})
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != name: continue
            g = {}
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                if p.IsOnLayer(L):
                    ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, L, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                    o = ps.Outline(0); g[L] = Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
            its.append(('pad', '%s.%s@%.2f,%.2f%s' % (fp.GetReference(), p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y), '' if len(g) > 1 else ('F' if pcbnew.F_Cu in g else 'B')), g))
    for t in b.GetTracks():
        if t.GetNetname() != name: continue
        if t.Type() == pcbnew.PCB_VIA_T:
            c = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2)
            its.append(('via', 'via@%.2f,%.2f' % (mm(t.GetPosition().x), mm(t.GetPosition().y)), {pcbnew.F_Cu: c, pcbnew.B_Cu: c}))
        else:
            s, e = t.GetStart(), t.GetEnd()
            ls = LineString([(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]) if (s.x, s.y) != (e.x, e.y) else Point(mm(s.x), mm(s.y))
            its.append(('trk', '%s %.3f,%.3f>%.3f,%.3f w%.2f' % ('F' if t.GetLayer() == pcbnew.F_Cu else 'B', mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth())), {t.GetLayer(): ls.buffer(mm(t.GetWidth()) / 2 - 0.002)}))
    par = list(range(len(its)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        idx = [i for i, it in enumerate(its) if L in it[2]]
        gs = [its[i][2][L] for i in idx]
        if not gs: continue
        tr = STRtree(gs)
        for k, g in enumerate(gs):
            for j in tr.query(g):
                if j > k and g.intersects(gs[j]): par[f(idx[k])] = f(idx[j])
    cl = {}
    for i in range(len(its)): cl.setdefault(f(i), []).append(its[i])
    return list(cl.values())
if __name__ == '__main__':
    b = pcbnew.LoadBoard(sys.argv[1]); name = sys.argv[2]
    if b.FindNet(name) is None:
        c = {p.GetNetname() for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname().endswith('/' + name)}; name = c.pop()
    for c in sorted(clusters(b, name), key=len, reverse=True):
        pads = [i[1] for i in c if i[0] == 'pad']; vias = [i[1] for i in c if i[0] == 'via']; tr = [i[1] for i in c if i[0] == 'trk']
        print('CL pads:', ' '.join(pads), '| vias:', ' '.join(vias), '| tracks:', len(tr))
        if '-v' in sys.argv or len(tr) <= 4:
            for t in tr: print('     ', t)
    sys.stdout.flush(); os._exit(0)
