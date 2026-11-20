#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 5 (review M2): move bypass capacitors to the supply pin they belong to.

capmove.py <in.kicad_pcb> <out.kicad_pcb> CAP:IC:PIN[:opt,...] ...      opt: maxd=<mm> search radius (default 4.5), side=F|B, novia,
                                                                        at=x/y aim at this point instead of the pin,
                                                                        noconn = place only (connection by ../v3/rr.py / ../gndfan.py afterwards)

For every job, in the order given:
 1. candidate positions for the capacitor on a 0.25 mm grid round the pin, both faces, four rotations.  A candidate is legal
    if its courtyard box is free of other courtyards on that face, its pads keep 0.17 mm to every foreign copper item on their
    layer (pads, tracks, vias, through-hole pads), and it is inside the board and outside the rule areas;
 2. both pads must get a connection (0.25 mm track, narrowed to 0.2 mm if needed), in this order of preference:
      a) straight to the supply pin itself (same face),
      b) straight to existing copper of the same net on that layer within 2.5 mm (track, via ring, pad),
      c) plane nets only (GND and the In2.Cu rails): an own via 0.6 / 0.3 mm 0.85 ... 1.5 mm from the pad; a rail via must lie
         inside the In2.Cu area of its rail (0.6 mm from the border), every via keeps 0.17 mm copper / 0.56 mm hole-to-hole;
 3. the legal candidate with the smallest distance supply pad -> pin (pad centres; + 0.4 mm per new via) is taken.
The old pads may have been junctions: track ends of the net inside an old pad are joined by short segments before the part
leaves.  Old stubs that then dangle are removed afterwards by clean5.py (DRC-driven).  Nothing else on the board is touched.
"""
import sys, os, math, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
mm, MM = pcbnew.ToMM, pcbnew.FromMM
B = s3.Board(sys.argv[1]); b = B.b
CLR, VIA_R, HOLE2HOLE = 0.17, 0.30, 0.56
PLANE = {'GND', '+5V', '+3V3', '+3V3A', '+10V', '-10V', '+5V_F', '+10V_F', '-10V_F'}
LAY = {pcbnew.F_Cu: 0, pcbnew.B_Cu: 1}; LAYN = ['F', 'B']

def padpoly(p, l):
    ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, l, 0, MM(0.005), pcbnew.ERROR_INSIDE); o = ps.Outline(0)
    return Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
def crt(fp):
    out = {}
    for side, cl in ((0, pcbnew.F_CrtYd), (1, pcbnew.B_CrtYd)):
        c = fp.GetCourtyard(cl)
        if c.OutlineCount():
            r = c.BBox(); out[side] = box(mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom()))
    return out

class World:
    def __init__(self, skip_ref):
        self.cu = [[], []]; self.crt = [[], []]; self.vias = []; self.nopad = [[], []]
        for fp in b.GetFootprints():
            if fp.GetReference() == skip_ref: continue
            for s_, g in crt(fp).items(): self.crt[s_].append(g)
            for p in fp.Pads():
                for l, i in LAY.items():
                    if p.IsOnLayer(l): self.cu[i].append((p.GetNetname(), padpoly(p, l), 'pad', fp.GetReference() + '.' + p.GetNumber()))
                if p.HasHole():
                    for i in (0, 1): self.crt[i].append(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(max(p.GetSize().x, p.GetSize().y)) / 2 + 0.25))
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                c = (mm(t.GetPosition().x), mm(t.GetPosition().y)); self.vias.append(c)
                for i in (0, 1): self.cu[i].append((t.GetNetname(), Point(c).buffer(VIA_R), 'via', ''))
            elif t.GetLayer() in LAY:
                a, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
                g = LineString([a, e]).buffer(mm(t.GetWidth()) / 2) if a != e else Point(a).buffer(mm(t.GetWidth()) / 2)
                self.cu[LAY[t.GetLayer()]].append((t.GetNetname(), g, 'trk', ''))
        self.tree = [STRtree([g for _, g, _, _ in self.cu[i]]) for i in (0, 1)]
        self.ctree = [STRtree(self.crt[i]) if self.crt[i] else None for i in (0, 1)]
        ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, False); polys = []
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i); sh = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
            holes = [[(mm(ps.Hole(i, h).CPoint(k).x), mm(ps.Hole(i, h).CPoint(k).y)) for k in range(ps.Hole(i, h).PointCount())] for h in range(ps.HoleCount(i))]
            polys.append(Polygon(sh, holes))
        self.inside = unary_union(polys).buffer(-0.5)
        self.rule = []; self.rail = {}
        for z in b.Zones():
            o = z.Outline().Outline(0); pg = Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())])
            if z.GetIsRuleArea(): self.rule.append(pg)
            elif z.IsOnLayer(pcbnew.In2_Cu): self.rail[z.GetNetname()] = pg.buffer(-0.6)
        self.rule = unary_union(self.rule) if self.rule else Polygon()
    def clear(self, g, layer, net, clr=CLR):
        """g keeps clr to all copper of other nets on the layer"""
        gb = g.buffer(clr)
        for k in self.tree[layer].query(gb):
            n, og, _, _ = self.cu[layer][k]
            if n != net and og.intersects(gb): return False
        return True
    def same(self, pt, layer, net, rmax):
        """existing copper of the net on the layer near pt: [(distance, nearest point on it, kind)]"""
        out = []; P_ = Point(pt)
        for k in self.tree[layer].query(P_.buffer(rmax)):
            n, og, kind, ref = self.cu[layer][k]
            if n == net:
                c = og.centroid if kind != 'trk' else og.centroid
                q = (c.x, c.y) if kind in ('via', 'pad') else None
                if q is None:      # track: nearest point of its centre line ~ nearest point of the polygon pulled in
                    from shapely.ops import nearest_points
                    q0 = nearest_points(og.buffer(-0.05) if not og.buffer(-0.05).is_empty else og, P_)[0]; q = (q0.x, q0.y)
                d = math.dist(pt, q)
                if d <= rmax: out.append((d, q, kind, ref))
        return sorted(out)
    def ok_area(self, g): return self.inside.contains(g) and not self.rule.intersects(g)
    def via_ok(self, c, net, extra_vias=()):
        g = Point(c).buffer(VIA_R)
        if not self.ok_area(g.buffer(0.2)): return False
        if not (self.clear(g, 0, net) and self.clear(g, 1, net)): return False
        if any(math.dist(c, v) < HOLE2HOLE for v in list(self.vias) + list(extra_vias)): return False
        for i in (0, 1):      # not on anybody's SMD pad
            for k in self.tree[i].query(g):
                if self.cu[i][k][2] == 'pad' and self.cu[i][k][1].intersects(g): return False
        if net != 'GND' and (net not in self.rail or not self.rail[net].contains(Point(c))): return False
        return True
    def seg_ok(self, a, e, w, layer, net):
        g = LineString([a, e]).buffer(w / 2)
        return self.ok_area(g) and self.clear(g, layer, net)

def connect(W, pt, poly, layer, net, pin_pt=None, pin_layer=None, novia=False, taken=()):
    """-> (cost, [segments (layer, a, e, w)], [vias]) or None"""
    targets = []
    if pin_pt is not None and pin_layer == layer: targets.append((math.dist(pt, pin_pt), pin_pt, 'pin', ''))
    targets += W.same(pt, layer, net, 2.5)
    for d, q, kind, ref in targets[:12]:
        if poly.contains(Point(q)) or d < 0.05: return (0.0, [], [])       # the pad already lies on copper of its net
        for w in (0.25, 0.2):
            if W.seg_ok(pt, q, w, layer, net): return (0.0, [(layer, pt, q, w)], [])
    if net in PLANE and not novia:
        for rad in (0.85, 1.0, 1.2, 1.5):
            for k in range(24):
                c = (round(pt[0] + rad * math.cos(k * math.pi / 12), 3), round(pt[1] + rad * math.sin(k * math.pi / 12), 3))
                if W.via_ok(c, net, taken) and W.seg_ok(pt, c, 0.25, layer, net): return (0.4, [(layer, pt, c, 0.25)], [c])
    return None

def job(spec):
    f = spec.split(':'); cap, ic, pin = f[:3]; opt = dict(o.split('=') if '=' in o else (o, '1') for o in (f[3].split(',') if len(f) > 3 else []))
    maxd = float(opt.get('maxd', 4.5)); fp = b.FindFootprintByReference(cap); icf = b.FindFootprintByReference(ic)
    pp = [p for p in icf.Pads() if p.GetNumber() == pin]; net = pp[0].GetNetname()
    pin_pt = (mm(pp[0].GetPosition().x), mm(pp[0].GetPosition().y)); pin_layer = 1 if icf.IsFlipped() else 0
    if 'at' in opt: pin_pt = tuple(float(v) for v in opt['at'].split('/')); pin_layer = -1      # aim at a point instead of the pin (pin still names the net)
    pads = list(fp.Pads()); sp = [p for p in pads if p.GetNetname() == net]; gp = [p for p in pads if p.GetNetname() == 'GND']
    assert len(sp) == 1 and len(gp) == 1, (cap, [p.GetNetname() for p in pads])
    # old pads: join track ends that met inside them
    old_layer = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
    for p in pads:
        poly = padpoly(p, old_layer).buffer(0.01); ends = []
        for t in b.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == p.GetNetname() and t.GetLayer() == old_layer:
                for q in (t.GetStart(), t.GetEnd()):
                    if poly.contains(Point(mm(q.x), mm(q.y))): ends.append(((round(mm(q.x), 4), round(mm(q.y), 4)), mm(t.GetWidth())))
        pts = sorted(set(e[0] for e in ends))
        if len(pts) >= 2:
            w = min(e[1] for e in ends)
            for q in pts[1:]: B.T(p.GetNetname(), LAYN[LAY[old_layer]], [pts[0], q], w)
            print('NOTE %s: old pad %s was a junction of %d track ends, joined' % (cap, p.GetNumber(), len(pts)))
    old = (mm(fp.GetPosition().x), mm(fp.GetPosition().y), fp.IsFlipped(), fp.GetOrientationDegrees())
    d_old = math.dist(pin_pt, (mm(sp[0].GetPosition().x), mm(sp[0].GetPosition().y)))
    W = World(cap); best = None
    n = int(maxd / 0.25) + 3
    cand = sorted(((i * 0.25, j * 0.25) for i in range(-n, n + 1) for j in range(-n, n + 1)), key=lambda d: d[0] ** 2 + d[1] ** 2)
    sides = [0, 1] if 'side' not in opt else [LAYN.index(opt['side'])]
    for side in sides:
        if fp.IsFlipped() != (side == 1): fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        layer = pcbnew.B_Cu if side else pcbnew.F_Cu
        for rot in (0, 90, 180, 270):
            fp.SetOrientationDegrees(rot)
            for dx, dy in cand:
                x, y = round(pin_pt[0] + dx, 2), round(pin_pt[1] + dy, 2)
                fp.SetPosition(s3.P(x, y))
                s_pt = (mm(sp[0].GetPosition().x), mm(sp[0].GetPosition().y)); g_pt = (mm(gp[0].GetPosition().x), mm(gp[0].GetPosition().y))
                d = math.dist(s_pt, pin_pt)
                if d > maxd or (best and d + 0.0 >= best[0]): continue
                if math.dist(g_pt, pin_pt) < d: continue                    # supply pad towards the pin
                cy = crt(fp).get(side)
                if cy is None or not W.ok_area(cy): continue
                if any(W.crt[side][k].intersects(cy) for k in W.ctree[side].query(cy)): continue
                s_poly, g_poly = padpoly(sp[0], layer), padpoly(gp[0], layer)
                if not (W.clear(s_poly, side, net) and W.clear(g_poly, side, 'GND')): continue
                if 'noconn' in opt:
                    if best is None or d < best[0]: best = (d, d, side, rot, x, y, (0, [], []), (0, [], []))
                    continue
                c1 = connect(W, s_pt, s_poly, side, net, pin_pt, pin_layer, 'novia' in opt)
                if c1 is None: continue
                # the new supply copper is an obstacle for the ground connection
                extra = [LineString([a, e]).buffer(w / 2 + CLR) for (_, a, e, w) in c1[1]] + [Point(v).buffer(VIA_R + CLR) for v in c1[2]]
                c2 = connect(W, g_pt, g_poly, side, 'GND', taken=c1[2])
                if c2 is None: continue
                if extra and any(LineString([a, e]).buffer(w / 2).intersects(unary_union(extra)) for (_, a, e, w) in c2[1]) or any(Point(v).buffer(VIA_R).intersects(unary_union(extra)) for v in c2[2]) if extra else False: continue
                if any(s_poly.buffer(CLR).intersects(LineString([a, e]).buffer(w / 2)) for (_, a, e, w) in c2[1]) or any(g_poly.buffer(CLR).intersects(LineString([a, e]).buffer(w / 2)) for (_, a, e, w) in c1[1]): continue
                cost = d + c1[0] + c2[0]
                if best is None or cost < best[0]: best = (cost, d, side, rot, x, y, c1, c2)
    if best is None:
        fp.SetOrientationDegrees(0)
        if fp.IsFlipped() != old[2]: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetPosition(s3.P(old[0], old[1])); fp.SetOrientationDegrees(old[3])
        print('WARN %s -> %s.%s (%s): no legal position within %.1f mm, stays at %.2f mm' % (cap, ic, pin, net, maxd, d_old)); return False
    cost, d, side, rot, x, y, c1, c2 = best
    if fp.IsFlipped() != (side == 1): fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot); fp.SetPosition(s3.P(x, y))
    for (netn, c) in ((net, c1), ('GND', c2)):
        for (l, a, e, w) in c[1]: B.T(netn, LAYN[l], [a, e], w)
        for v in c[2]: B.V(netn, v[0], v[1])
    print('NOTE %s -> %s.%s (%s): %.2f -> %.2f mm, now %s %.2f/%.2f rot %d; supply: %d seg %d via, ground: %d seg %d via' % (
        cap, ic, pin, net.split('/')[-1], d_old, d, LAYN[side], x, y, rot, len(c1[1]), len(c1[2]), len(c2[1]), len(c2[2])))
    return True

ok = [job(a) for a in sys.argv[3:]]
print('OK' if all(ok) else 'WARN some capacitors not moved'); B.save(sys.argv[2])
