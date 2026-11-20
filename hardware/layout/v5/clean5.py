"""bass-(inter)face - prototype v1 - PCB attempt 5: remove what the capacitor moves and the re-laid nets left behind.
clean5.py <in> <out> <warning-level drc json of <in>>
For every track the DRC reports as dangling (never BUF_OUT: the open end of the guard trace is deliberate): find its free end (the
end that touches no pad, via or other track of its net).  If other copper of the net is attached somewhere along the segment (a
T-junction), the segment is TRIMMED back to the attachment nearest the free end; only if nothing is attached between the ends is
it removed.  (Deleting whole segments cut SWDIO at a T-junction in a first run; note that `kicad-cli pcb drc --severity-warning`
lists warnings only, so an open connection does not show in that report - the gate command must be run after every round.)
Vias reported as connected on one layer only are removed, except the five plane-only +10V vias at KiCad Y 117.2.
Run on its own result until nothing is left."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
from shapely.geometry import Point, LineString, Polygon
B = s3.Board(sys.argv[1]); b = B.b; mm = pcbnew.ToMM
d = json.load(open(sys.argv[3])); dead = []; nt = ntr = nv = 0
want = {x['items'][0]['uuid']: x['type'] for x in d['violations'] if x['type'] in ('track_dangling', 'via_dangling')}
def padpolys(net, layer):
    out = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net and p.IsOnLayer(layer):
                ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE); o = ps.Outline(0)
                out.append(Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]))
    return out
tracks = list(b.GetTracks())
for t in tracks:
    k = want.get(t.m_Uuid.AsString())
    if k == 'via_dangling' and t.Type() == pcbnew.PCB_VIA_T and not (t.GetNetname() == '+10V' and abs(mm(t.GetPosition().y) - 117.2) < 0.01):
        print('NOTE via', t.GetNetname(), '%.2f/%.2f' % (mm(t.GetPosition().x), mm(t.GetPosition().y))); b.Remove(t); dead.append(t); nv += 1
    if k != 'track_dangling' or t.GetNetname() == 'BUF_OUT' or t.Type() == pcbnew.PCB_VIA_T: continue
    net, lay = t.GetNetname(), t.GetLayer()
    A, E = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)); seg = LineString([A, E]) if A != E else None
    pts = []            # points where other copper of the net touches this segment
    for o in tracks:
        if o is t or o.GetNetname() != net or o in dead or want.get(o.m_Uuid.AsString()) == 'track_dangling': continue      # another dead end is no attachment
        if o.Type() != pcbnew.PCB_VIA_T and o.GetLayer() == lay:      # an exact duplicate of this segment is no attachment either
            oa, oe = (mm(o.GetStart().x), mm(o.GetStart().y)), (mm(o.GetEnd().x), mm(o.GetEnd().y))
            if {(round(oa[0], 3), round(oa[1], 3)), (round(oe[0], 3), round(oe[1], 3))} == {(round(A[0], 3), round(A[1], 3)), (round(E[0], 3), round(E[1], 3))}: continue
        if o.Type() == pcbnew.PCB_VIA_T: cand = [((mm(o.GetPosition().x), mm(o.GetPosition().y)), mm(o.GetWidth(pcbnew.F_Cu)) / 2)]
        elif o.GetLayer() == lay: cand = [((mm(q.x), mm(q.y)), mm(t.GetWidth()) / 2) for q in (o.GetStart(), o.GetEnd())]
        else: cand = []
        for q, r in cand:
            if seg is None: continue
            if seg.distance(Point(q)) <= r + 1e-4: pts.append(seg.project(Point(q)))
        if o.Type() != pcbnew.PCB_VIA_T and o.GetLayer() == lay and seg is not None:      # an end of t lying on the body of o
            og = LineString([(mm(o.GetStart().x), mm(o.GetStart().y)), (mm(o.GetEnd().x), mm(o.GetEnd().y))])
            for s_, q in ((0.0, A), (seg.length, E)):
                if og.distance(Point(q)) <= mm(o.GetWidth()) / 2 + 1e-4: pts.append(s_)
    for pg in padpolys(net, lay):
        if seg is None: continue
        for s_, q in ((0.0, A), (seg.length, E)):
            if pg.buffer(0.01).contains(Point(q)): pts.append(s_)
        if pg.intersects(seg): c = pg.intersection(seg); pts.append(seg.project(c.centroid))
    L = seg.length if seg is not None else 0.0
    a_free = not any(s_ < 0.02 for s_ in pts); e_free = not any(s_ > L - 0.02 for s_ in pts)
    desc = '%s %s %.2f/%.2f -> %.2f/%.2f' % (net, b.GetLayerName(lay), A[0], A[1], E[0], E[1])
    if seg is None or not pts or (a_free and e_free and not pts):
        print('NOTE remove', desc); b.Remove(t); dead.append(t); nt += 1
    elif a_free and not e_free:
        s_ = min(pts)
        if s_ > L - 0.02: print('NOTE remove', desc); b.Remove(t); dead.append(t); nt += 1
        else: q = seg.interpolate(s_); t.SetStart(s3.P(round(q.x, 4), round(q.y, 4))); print('NOTE trim start of', desc, 'to %.2f/%.2f' % (q.x, q.y)); ntr += 1
    elif e_free and not a_free:
        s_ = max(pts)
        if s_ < 0.02: print('NOTE remove', desc); b.Remove(t); dead.append(t); nt += 1
        else: q = seg.interpolate(s_); t.SetEnd(s3.P(round(q.x, 4), round(q.y, 4))); print('NOTE trim end of', desc, 'to %.2f/%.2f' % (q.x, q.y)); ntr += 1
    elif a_free and e_free:
        q0, q1 = seg.interpolate(min(pts)), seg.interpolate(max(pts))
        if max(pts) - min(pts) < 0.02: print('NOTE remove', desc); b.Remove(t); dead.append(t); nt += 1
        else: t.SetStart(s3.P(round(q0.x, 4), round(q0.y, 4))); t.SetEnd(s3.P(round(q1.x, 4), round(q1.y, 4))); print('NOTE trim both ends of', desc); ntr += 1
    else: print('NOTE left alone (both ends attached)', desc)
print('NOTE removed %d tracks, trimmed %d, removed %d vias' % (nt, ntr, nv)); print('OK'); B.save(sys.argv[2])
