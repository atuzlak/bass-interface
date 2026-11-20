#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - scripted routing of the board (PCB phase).

No GUI is available in this run, so KiCad's interactive router cannot be used.  Every net is therefore routed by this
script under explicit, per-net instructions (ROUTING PLAN below: order, width, preferred layer, via policy, coupling);
the path search between two points of a net (router_core.c) only finds a clearance-correct 45-degree path that obeys
those instructions.  Supply and ground pads get their plane vias first (SPEC 25).

Reads hardware/bass-interface.kicad_pcb (placed, unrouted), writes tracks and vias into it and out/pcb/route_report.json.
"""
import ctypes, json, math, sys, time
import numpy as np
import pcbnew, shapely
from shapely.geometry import Polygon, Point, LineString, box
from scipy import ndimage
import config as cfg

RES = 0.05
X0, Y0 = 38.0, 22.0
W, H = int(120 / RES), int(130 / RES)
CLR = 0.15            # copper clearance of the Default net class
W0 = 0.20             # reference track width of the clearance halo
MARG = 0.025
VIA_D, VIA_DRILL = 0.60, 0.30
EDGE = 0.30
HOLE2HOLE = 0.25

lib = ctypes.CDLL(cfg.OUT + '/router_core.so')
lib.route.restype = ctypes.c_int
u8p = np.ctypeslib.ndpointer(np.uint8, flags='C_CONTIGUOUS')
i32p = np.ctypeslib.ndpointer(np.int32, flags='C_CONTIGUOUS')
f32p = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
lib.route.argtypes = [ctypes.c_int, ctypes.c_int, u8p, u8p, u8p, ctypes.c_void_p, ctypes.c_int, i32p, ctypes.c_float, ctypes.c_float,
                      f32p, i32p, i32p, ctypes.c_int, ctypes.c_int]

# ------------------------------------------------------------------------------------------------ ROUTING PLAN
PLANE = set(cfg.PLANE_NETS)
# 1. short, sensitive or noisy nets first, on the top layer over the ground plane, no vias if avoidable
FIRST = ['/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', '/input/IN_SN', '/power/BOOST_SW', '/power/PUMP_X', '/power/VBOOST',
         '/power/BOOST_FB', '/power/BOOST_FBT', '/power/BOOST_COMP', '/power/ILIM', '/power/ILIM_A', '/power/ILIM_B', '/power/ILIM_SW',
         '/supervisor/HR_A', '/supervisor/HR_B', '/supervisor/D_PWR', '/supervisor/D_MON', '/usb_audio/ADC_XI', '/usb_audio/ADC_XO',
         '/usb_audio/XIN', '/usb_audio/XOUT', 'GAIN_INV', 'GAIN_B', 'BASS', 'PAD_OUT', 'BUF_OUT']
PAIRS = [('USB_DP', 'USB_DM'), ('/usb_audio/USB_DP_M', '/usb_audio/USB_DM_M')]
# 2. widths (mm).  Wide nets neck down to 0.2 mm within 1.2 mm of their own pads where a wide track does not fit.
WIDE = {0.5: ['/power/VBUS', '/power/+5V_SW', '/power/VBOOST', '/power/BOOST_SW', '/power/PUMP_X', '/power/VPUMP_N', 'VRAW_P', 'VRAW_N',
              'CHASSIS'],
        0.4: ['/headphone/VHP_P', '/headphone/VHP_N', '/headphone/HP_L', '/headphone/HP_R', '/headphone/HPA_OL', '/headphone/HPA_OR'],
        0.3: ['/supervisor/+5V_HOLD', '/mix_monitor/HDR_P10', '/mix_monitor/HDR_N10', '/mix_monitor/HDR_P5', '/usb_audio/+1V1',
              '/usb_audio/VCLP', '/usb_audio/VCLN', '/outputs/THRU_SLV', '/outputs/THRU_HOT', '/outputs/DI_HOT', '/outputs/DI_COLD',
              '/outputs/DI_PIN1', '/outputs/LINE_L_HOT', '/outputs/LINE_L_COLD', '/outputs/LINE_R_HOT', '/outputs/LINE_R_COLD',
              '/outputs/SUB_HOT', '/outputs/SUB_COLD'],
        0.25: ['USB_DP', 'USB_DM', '/usb_audio/USB_DP_M', '/usb_audio/USB_DM_M']}
WIDTH = {n: w for w, ns in WIDE.items() for n in ns}
WIDTH.update(cfg.ROUTED_RAILS)
FANOUT_W = 0.3
VIA_COST = 70.0       # in cells: a via costs as much as 3.5 mm of track
TURN = 0.35
# 3. the escape zone of the fine-pitch ICs is expensive for nets that have no pin on that IC (they go round it)
RING_PARTS = ['U605', 'U603', 'U604', 'U401', 'U706', 'U101', 'U606', 'J301', 'J302']
RING_W = 3.0
RING_COST = 24
# ... and the innermost part of that zone is closed for them (width in mm; there are no other parts inside it)
RING_HARD = {'U605': 3.0, 'U603': 1.2, 'U604': 1.2, 'U401': 1.5, 'U706': 1.0, 'U606': 0.5, 'U101': 0.5}
# 4. preferred directions for everything after the plane vias: F.Cu left-right, B.Cu front-back
DIR_BIAS = 1.7
# ------------------------------------------------------------------------------------------------


def cx(x): return int(round((x - X0) / RES))
def cy(y): return int(round((y - Y0) / RES))


class R:
    def __init__(self, board):
        self.board = board
        self.own = np.zeros((2, H, W), np.int32)       # 0 free, n = inside the clearance halo of net n only, -1 = blocked
        self.hard = None                               # the same without the tracks that may be ripped up
        self.protected = set()
        self.forced = {}
        self.nohole = np.zeros((H, W), bool)           # a via drill may not be centred here
        self.novia = np.zeros((H, W), bool)            # a via may not be centred here (would overlap an SMD pad)
        self.netid = {}
        self.tracks, self.vias = [], []                # (net, layer, x0, y0, x1, y1, w), (net, x, y)
        self.pads = {}                                 # net -> [(ref, num, layers, poly, (x, y))]
        self.planevia = {}                             # plane net -> uint8 map of via centres
        self.fail = []
        self.fanned = set()
        self.bias = 1.0
        self.relaxed = False
        self.last_geom = []
        self.fine_nets = set()
        self.rings = {}                                # ref -> (window, nets on that part)
        self.ringhard = {}
        self.ringsum = np.zeros((2, H, W), np.uint8)
        gx = X0 + np.arange(W) * RES; gy = Y0 + np.arange(H) * RES
        self.gx, self.gy = gx, gy
        inside = np.zeros((H, W), bool)
        for (a, b, c, d) in [cfg.main_rect_k()] + cfg.front_rects_k():
            s = EDGE + W0 / 2 + MARG
            inside[cy(b + s) + 1:cy(d - s), cx(a + s) + 1:cx(c - s)] = True
        # the inner corner strips of the front board (between the ear strip and the centre part) are inside the board too
        (ex0, ey0, ex1, ey1), (cx0, cy0, cx1, cy1) = cfg.front_rects_k()
        s = EDGE + W0 / 2 + MARG
        inside[cy(ey1 - s) - 1:cy(cy0 + s) + 2, cx(cx0 + s) + 1:cx(cx1 - s)] = True
        self.own[:, ~inside] = -1
        for d in board.GetDrawings():
            if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                c = d.GetCenter(); r = pcbnew.ToMM(d.GetRadius())
                p = Point(pcbnew.ToMM(c.x), pcbnew.ToMM(c.y))
                self.stamp(p.buffer(r), EDGE + W0 / 2 + MARG, -1, (0, 1))
                self.mark(self.nohole, p.buffer(r + HOLE2HOLE + VIA_DRILL / 2 + MARG))
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                self.add_pad(fp, pad)
            # vias are allowed again inside the pad ring of a fine-pitch part (between the pads and the thermal pad, or
            # under the body between the two pad rows): half of the pins can escape inwards
            fine = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and min(p.GetSize(pcbnew.F_Cu).x, p.GetSize(pcbnew.F_Cu).y) <= pcbnew.FromMM(0.42)]
            if len(fine) >= 8:
                xs = [pcbnew.ToMM(p.GetPosition().x) for p in fine]; ys = [pcbnew.ToMM(p.GetPosition().y) for p in fine]
                if max(xs) - min(xs) > 3.0 and max(ys) - min(ys) > 3.0:
                    inner = box(min(xs) + 0.75, min(ys) + 0.75, max(xs) - 0.75, max(ys) - 0.75)
                    win = self.window(inner)
                    m = self.mask(inner, win)
                    self.novia[win[0]:win[1], win[2]:win[3]] &= ~m
                    for p in fp.Pads():
                        if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                            ps = pcbnew.SHAPE_POLY_SET()
                            p.TransformShapeToPolygon(ps, pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
                            o = ps.Outline(0)
                            self.mark(self.novia, Polygon([(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(VIA_D / 2 + 0.05))
            if fp.GetReference() in RING_PARTS:
                bb = fp.GetBoundingBox(False)
                g = box(pcbnew.ToMM(bb.GetLeft()) - RING_W, pcbnew.ToMM(bb.GetTop()) - RING_W, pcbnew.ToMM(bb.GetRight()) + RING_W, pcbnew.ToMM(bb.GetBottom()) + RING_W)
                win = self.window(g)
                self.rings[fp.GetReference()] = (win, {p.GetNetname() for p in fp.Pads()})
                if fp.GetReference() in RING_HARD:
                    hw = RING_HARD[fp.GetReference()]
                    xs_ = [pcbnew.ToMM(p.GetPosition().x) for p in fp.Pads()]; ys_ = [pcbnew.ToMM(p.GetPosition().y) for p in fp.Pads()]
                    self.ringhard[fp.GetReference()] = (self.window(box(min(xs_) - hw, min(ys_) - hw, max(xs_) + hw, max(ys_) + hw)), {p.GetNetname() for p in fp.Pads()})
                self.ringsum[:, win[0]:win[1], win[2]:win[3]] += RING_COST
            for z in fp.Zones():           # rule areas inside footprints (e.g. under the metal body of the pots)
                if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                    o = z.Outline().Outline(0)
                    poly = Polygon([(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())])
                    ls = [l for l, L in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if z.IsOnLayer(L)]
                    if z.GetDoNotAllowTracks():
                        self.stamp(poly, W0 / 2 + MARG, -1, ls)
                    self.mark(self.novia, poly.buffer(VIA_D / 2 + MARG))

        self.hard = self.own.copy()
        self.hard_nohole = self.nohole.copy()
        self.territory = {}
        for net, rects in cfg.TERRITORY_MAIN.items():
            m = np.zeros((H, W), bool)
            for (xa, ya, xb, yb) in rects:
                (kx0, ky1), (kx1, ky0) = cfg.mk(xa, ya), cfg.mk(xb, yb)
                m[max(0, cy(ky0)):cy(ky1), max(0, cx(kx0)):cx(kx1)] = True
            self.territory[net] = m
        for net, rects in cfg.TERRITORY_FRONT.items():
            m = np.zeros((H, W), bool)
            for (xa, za, xb, zb) in rects:
                (kx0, ky1), (kx1, ky0) = cfg.fk(xa, za), cfg.fk(xb, zb)
                m[max(0, cy(ky0)):cy(ky1), max(0, cx(kx0)):cx(kx1)] = True
            self.territory[net] = m
        self.ptree = {}

    def nid(self, name):
        if name not in self.netid:
            self.netid[name] = len(self.netid) + 1
        return self.netid[name]

    def window(self, geom, extra=0.0):
        a, b, c, d = geom.bounds
        return (max(0, cy(b - extra) - 1), min(H, cy(d + extra) + 2), max(0, cx(a - extra) - 1), min(W, cx(c + extra) + 2))

    def mask(self, geom, win):
        y0, y1, x0, x1 = win
        if y1 <= y0 or x1 <= x0:
            return np.zeros((0, 0), bool)
        xx, yy = np.meshgrid(self.gx[x0:x1], self.gy[y0:y1])
        return shapely.contains_xy(geom, xx, yy)

    def mark(self, arr, geom):
        win = self.window(geom)
        m = self.mask(geom, win)
        arr[win[0]:win[1], win[2]:win[3]] |= m

    def stamp(self, geom, r, n, layers, hard=False):
        g = geom.buffer(r)
        win = self.window(g)
        m = self.mask(g, win)
        for arr in ([self.own, self.hard] if (hard and self.hard is not None) else [self.own]):
            for l in layers:
                o = arr[l, win[0]:win[1], win[2]:win[3]]
                if n < 0:
                    o[m] = -1
                else:
                    o[m & (o != 0) & (o != n)] = -1
                    o[m & (o == 0)] = n

    def stamp_track(self, s):
        n = self.nid(s[0]); hard = s[0] in self.protected
        g = LineString([(s[2], s[3]), (s[4], s[5])]).buffer(s[6] / 2) if (s[2], s[3]) != (s[4], s[5]) else Point(s[2], s[3]).buffer(s[6] / 2)
        self.stamp(g, CLR + W0 / 2 + MARG, n, (s[1],), hard)

    def stamp_via(self, v):
        n = self.nid(v[0]); hard = v[0] in self.protected
        self.stamp(Point(v[1], v[2]).buffer(v[3] / 2), CLR + W0 / 2 + MARG, n, (0, 1), hard)
        g = Point(v[1], v[2]).buffer(v[4] / 2 + HOLE2HOLE + VIA_DRILL / 2 + MARG)
        self.mark(self.nohole, g)
        if hard:
            self.mark(self.hard_nohole, g)

    def rebuild(self):
        self.own = self.hard.copy(); self.nohole = self.hard_nohole.copy()
        for s in self.tracks:
            if s[0] not in self.protected:
                self.stamp_track(s)
        for v in self.vias:
            if v[0] not in self.protected:
                self.stamp_via(v)

    def rip(self, net):
        self.tracks = [t for t in self.tracks if t[0] != net]
        self.vias = [v for v in self.vias if v[0] != net]

    def add_pad(self, fp, pad):
        mm = pcbnew.ToMM
        layers = [l for l, L in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if pad.IsOnLayer(L)]
        pos = (mm(pad.GetPosition().x), mm(pad.GetPosition().y))
        drill = mm(pad.GetDrillSize().x), mm(pad.GetDrillSize().y)
        net = pad.GetNetname()
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            p = Point(pos).buffer(max(drill) / 2)
            self.stamp(p, 0.25 + W0 / 2 + MARG, -1, (0, 1))
            self.mark(self.nohole, p.buffer(HOLE2HOLE + VIA_DRILL / 2 + MARG))
            return
        if not layers:
            return
        ps = pcbnew.SHAPE_POLY_SET()
        pad.TransformShapeToPolygon(ps, pcbnew.F_Cu if 0 in layers else pcbnew.B_Cu, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
        o = ps.Outline(0)
        poly = Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
        n = self.nid(net) if net else -1
        self.stamp(poly, (0.65 if fp.GetReference().startswith('FID') else CLR) + W0 / 2 + MARG, n, layers)
        if max(drill) > 0:
            self.mark(self.nohole, Point(pos).buffer(max(drill) / 2 + HOLE2HOLE + VIA_DRILL / 2 + MARG))
            self.mark(self.novia, poly.buffer(0.05))
        else:
            minx, miny, maxx, maxy = poly.bounds
            fine = min(maxx - minx, maxy - miny) <= 0.42
            # no vias in the escape zone of fine-pitch pads: every pin first gets out radially, vias follow further out
            self.mark(self.novia, poly.buffer(1.0 if fine else VIA_D / 2 + 0.05))
            if fine and net:
                self.fine_nets.add(net)
        if net:
            self.pads.setdefault(net, []).append((fp.GetReference(), pad.GetNumber(), tuple(layers), poly, pos))

    # -------------------------------------------------------------------------------------------- search
    def cells_in(self, poly, shrink):
        g = poly.buffer(-shrink) if shrink > 0 else poly
        if g.is_empty:
            g = poly
        win = self.window(g)
        m = self.mask(g, win)
        ys, xs = np.nonzero(m)
        if len(ys) == 0:
            c = poly.centroid
            return np.array([[cy(c.y), cx(c.x)]])
        return np.stack([ys + win[0], xs + win[2]], 1)

    def search(self, net, src, target, win, width, via_cost, layer_mul, costmap=None, near=None, max_expand=4000000, via_region=None):
        """src: list of (l, y, x) global cells; target: uint8 (2, H, W) global.  returns path [(l, y, x)] global or None"""
        n = self.nid(net)
        y0, y1, x0, x1 = win
        o = self.own[:, y0:y1, x0:x1]
        base = (o == 0) | (o == n)
        if self.relaxed:
            # rip-up mode: only pads, board edges and protected nets are obstacles; crossing other tracks is expensive
            oh = self.hard[:, y0:y1, x0:x1]
            pen = np.where(base, 0, 250).astype(np.int32)
            base = (oh == 0) | (oh == n)
            cmw = pen if costmap is None else pen + costmap[:, y0:y1, x0:x1]
            full = np.zeros((2, H, W), np.uint8)
            full[:, y0:y1, x0:x1] = np.minimum(cmw, 254)
            if costmap is not None:
                full[:, y0:y1, x0:x1][costmap[:, y0:y1, x0:x1] == 255] = 255
            costmap = full
        extra = int(round((width - W0) / 2 / RES + 0.49)) if width > W0 + 1e-6 else 0
        if extra:
            wide = np.stack([ndimage.binary_erosion(base[l], np.ones((2 * extra + 1, 2 * extra + 1), bool)) for l in (0, 1)])
            if near is not None:
                wide |= base & near[:, y0:y1, x0:x1]
            pas = wide
        else:
            pas = base
        ev = int(round((VIA_D - W0) / 2 / RES + 0.49))
        both = base[0] & base[1]
        viaok = ndimage.binary_erosion(both, np.ones((2 * ev + 1, 2 * ev + 1), bool)) & ~(self.hard_nohole if self.relaxed else self.nohole)[y0:y1, x0:x1] & ~self.novia[y0:y1, x0:x1]
        if via_region is not None:
            viaok &= via_region[y0:y1, x0:x1]
        tg = np.ascontiguousarray(target[:, y0:y1, x0:x1])
        if not tg.any():
            return None
        ty, tx = np.nonzero(tg[0] | tg[1])
        tb = np.array([tx.min(), ty.min(), tx.max(), ty.max()], np.int32)
        s = np.array([(l, y - y0, x - x0) for (l, y, x) in src if y0 <= y < y1 and x0 <= x < x1], np.int32)
        if len(s) == 0:
            return None
        out = np.zeros(3 * 60000, np.int32)
        hh, ww = y1 - y0, x1 - x0
        cm = None
        if costmap is not None:
            cmarr = np.ascontiguousarray(costmap[:, y0:y1, x0:x1])
            cm = cmarr.ctypes.data_as(ctypes.c_void_p)
        k = lib.route(ww, hh, np.ascontiguousarray(pas.astype(np.uint8)), np.ascontiguousarray(viaok.astype(np.uint8)), tg, cm,
                      len(s), np.ascontiguousarray(s.ravel()), via_cost, TURN, np.array(self.dirmul(layer_mul), np.float32), tb, out, 60000, max_expand)
        if k <= 0:
            return None
        p = out[:3 * k].reshape(k, 3)
        return [(int(l), int(y) + y0, int(x) + x0) for (l, y, x) in p]

    def dirmul(self, layer_mul):
        # preferred directions keep channels open: top layer runs left-right, bottom layer front-back (bias only, short
        # connections are not affected much); bias 1.0 = no preference
        b = self.bias
        return [layer_mul[0], layer_mul[0] * b, layer_mul[0] * (1 + b) / 2 * 1.0, layer_mul[1] * b, layer_mul[1], layer_mul[1] * (1 + b) / 2]

    def commit(self, net, path, width, tree=None, near=None):
        """turn a cell path into segments and vias, stamp them, add them to the net's tree"""
        n = self.nid(net)
        if width > W0 + 1e-6:
            extra = int(round((width - W0) / 2 / RES + 0.49))
            def wide_ok(l, y, x):
                o = self.own[l, y - extra:y + extra + 1, x - extra:x + extra + 1]
                return bool(((o == 0) | (o == n)).all())
        segs = []
        i = 0
        P = path
        def pt(c): return (round(X0 + c[2] * RES, 4), round(Y0 + c[1] * RES, 4))
        while i < len(P) - 1:
            a, b = P[i], P[i + 1]
            if a[0] != b[0]:
                self.vias.append((net, *pt(a), VIA_D, VIA_DRILL))
                i += 1
                continue
            d = (b[1] - a[1], b[2] - a[2])
            wa = width if (width <= W0 + 1e-6 or (wide_ok(*a) and wide_ok(*b))) else W0
            j = i + 1
            while j < len(P) - 1 and P[j + 1][0] == a[0] and (P[j + 1][1] - P[j][1], P[j + 1][2] - P[j][2]) == d:
                wb = width if (width <= W0 + 1e-6 or (wide_ok(*P[j]) and wide_ok(*P[j + 1]))) else W0
                if wb != wa:
                    break
                j += 1
            segs.append((net, a[0], *pt(a), *pt(P[j]), wa))
            i = j
        for s in segs:
            self.tracks.append(s)
            self.stamp_track(s)
        for c in path:
            if tree is not None:
                tree[c[0], c[1], c[2]] = 1
        for k in range(len(path) - 1):
            if path[k][0] != path[k + 1][0]:
                x, y = pt(path[k])
                self.stamp_via((net, x, y, VIA_D, VIA_DRILL))
                if tree is not None:
                    tree[:, path[k][1], path[k][2]] = 1

    def add_via(self, net, x, y):
        v = (net, round(float(x), 4), round(float(y), 4), VIA_D, VIA_DRILL)
        self.vias.append(v)
        self.stamp_via(v)

    # -------------------------------------------------------------------------------------------- strategies
    def fanout(self, net, only=None):
        """plane nets: every SMD pad gets a short stub to its own via, to an adjacent via of the same net, or to a pad of the
        same net that already reaches the plane (thermal pad with vias, through-hole pad)"""
        pv = self.planevia.setdefault(net, np.zeros((H, W), np.uint8))
        n = self.nid(net)
        pads = sorted(self.pads.get(net, []), key=lambda p: (p[4][0], p[4][1]))
        if not hasattr(self, 'pconn'):
            self.pconn = {}
        if net not in self.pconn:
            pc = np.zeros((2, H, W), np.uint8)
            connected = [p for p in pads if len(p[2]) == 2]
            changed = True
            while changed:
                changed = False
                for p in pads:
                    if not any(p is q for q in connected) and any(q[0] == p[0] and q[3].buffer(0.02).intersects(p[3]) for q in connected):
                        connected.append(p); changed = True
            for p in connected:
                for (y, x) in self.cells_in(p[3], 0.05):
                    for l in p[2]:
                        pc[l, y, x] = 1
            self.pconn[net] = (pc, connected)
        pc, connected = self.pconn[net]
        if net not in self.ptree:
            self.ptree[net] = pc.copy()
        pt_ = self.ptree[net]
        order = pads
        if net in self.territory:
            ter = self.territory[net]
            order = sorted(pads, key=lambda p: (0 if ter[min(H - 1, cy(p[4][1])), min(W - 1, cx(p[4][0]))] else 1, p[4][0], p[4][1]))
        pads_iter = order
        for P_ in pads_iter:
            (ref, num, layers, poly, pos) = P_
            if any(P_ is q for q in connected):
                continue
            key = (ref, num, round(pos[0], 2), round(pos[1], 2))
            if key in self.fanned:
                continue
            l = layers[0]
            minx, miny, maxx, maxy = poly.bounds
            w = FANOUT_W if min(maxx - minx, maxy - miny) >= 0.45 else W0
            src = [(l, int(y), int(x)) for (y, x) in self.cells_in(poly, min(w / 2, 0.08))]
            done = False
            for reach, newvia in ((1.7, False), (2.5, True), (5.0, True), (9.0, True)):      # first try to share a via of this net that is already there
                win = self.window(poly, reach)
                y0, y1, x0, x1 = win
                o = (self.hard if self.relaxed else self.own)[:, y0:y1, x0:x1]
                base = (o == 0) | (o == n)
                ev = int(round((VIA_D - W0) / 2 / RES + 0.49))
                viaok = ndimage.binary_erosion(base[0] & base[1], np.ones((2 * ev + 1, 2 * ev + 1), bool)) & ~(self.hard_nohole if self.relaxed else self.nohole)[y0:y1, x0:x1] & ~self.novia[y0:y1, x0:x1]
                target = np.zeros((2, H, W), np.uint8)
                if net in self.territory:
                    viaok &= self.territory[net][y0:y1, x0:x1]
                target[l, y0:y1, x0:x1] = (viaok if newvia else False) | (pv[y0:y1, x0:x1] > 0) | (pc[l, y0:y1, x0:x1] > 0)
                if not target.any():
                    continue
                path = self.search(net, src, target, win, w, -1.0, [1.0, 1.0])
                if path:
                    end = path[0]
                    self.commit(net, path, w, pt_)
                    pt_[:, end[1], end[2]] = 1
                    for (l_, y_, x_) in src:
                        pt_[l_, y_, x_] = 1
                    if not pv[end[1], end[2]] and not pc[l, end[1], end[2]]:
                        self.add_via(net, X0 + end[2] * RES, Y0 + end[1] * RES)
                        pv[end[1], end[2]] = 1
                    done = True
                    break
            if not done and net in self.territory and pt_.any():
                # supply pin away from the plane area of its net: a track on the outer layers to the nearest copper of the
                # net that reaches the plane; layer changes only inside the net's own plane area
                sy = [c[1] for c in src]; sx = [c[2] for c in src]
                ty, tx = np.nonzero(pt_[0] | pt_[1])
                d2 = (ty - sy[0]) ** 2 + (tx - sx[0]) ** 2
                k = int(np.argmin(d2))
                for margin in (6.0, 15.0, 200.0):
                    m = int(margin / RES)
                    win = (max(0, min(ty[k], min(sy)) - m), min(H, max(ty[k], max(sy)) + m + 1), max(0, min(tx[k], min(sx)) - m), min(W, max(tx[k], max(sx)) + m + 1))
                    path = self.search(net, src, pt_, win, w, VIA_COST, [1.0, 1.0], via_region=self.territory[net])
                    if path:
                        self.commit(net, path, w, pt_)
                        for (l_, y_, x_) in src:
                            pt_[l_, y_, x_] = 1
                        done = True
                        break
            if done:
                self.fanned.add(key)
            else:
                self.fail.append((net, ref, num, 'fanout', round(pos[0], 1), round(pos[1], 1)))

    def route_net(self, net, via_cost=VIA_COST, layer_mul=(1.0, 1.0), costmap=None):
        pads = self.pads.get(net, [])
        if len(pads) < 2:
            return True
        cm = self.ringsum.copy()
        for ref, (win, rnets) in self.rings.items():
            if net in rnets:
                cm[:, win[0]:win[1], win[2]:win[3]] -= RING_COST
        if costmap is not None:
            cm = np.minimum(cm.astype(np.int32) + costmap, 254).astype(np.uint8)
        for ref, (win, rnets) in self.ringhard.items():
            if net not in rnets:
                cm[:, win[0]:win[1], win[2]:win[3]] = 255
        costmap = cm
        width = WIDTH.get(net, W0)
        near = None
        if width > W0:
            near = np.zeros((2, H, W), bool)
            for (ref, num, layers, poly, pos) in pads:
                g = poly.buffer(1.2); win = self.window(g); m = self.mask(g, win)
                for l in layers:
                    near[l, win[0]:win[1], win[2]:win[3]] |= m
        tree = np.zeros((2, H, W), np.uint8)
        def padcells(p):
            cells = self.cells_in(p[3], 0.08)
            return [(l, int(y), int(x)) for l in p[2] for (y, x) in cells]
        # start with the pad closest to the centroid, then always connect the pad that is closest to the connected set
        cxm = sum(p[4][0] for p in pads) / len(pads); cym = sum(p[4][1] for p in pads) / len(pads)
        rest = sorted(pads, key=lambda p: abs(p[4][0] - cxm) + abs(p[4][1] - cym))
        first = rest.pop(0)
        conn = [first]
        for (l, y, x) in padcells(first):
            tree[l, y, x] = 1
        ok = True
        restarted = False
        while rest:
            rest.sort(key=lambda p: min(abs(p[4][0] - q[4][0]) + abs(p[4][1] - q[4][1]) for q in conn))
            p = rest.pop(0)
            src = padcells(p)
            if any(tree[l, y, x] for (l, y, x) in src) or any(q[0] == p[0] and set(q[2]) & set(p[2]) and q[3].buffer(0.02).intersects(p[3]) for q in conn):
                for (l, y, x) in src:
                    tree[l, y, x] = 1
                conn.append(p); continue
            ty, tx = np.nonzero(tree[0] | tree[1])
            sy = [s[1] for s in src]; sx = [s[2] for s in src]
            path = None
            for margin in (4.0, 12.0, 200.0):
                m = int(margin / RES)
                win = (max(0, min(ty.min(), min(sy)) - m), min(H, max(ty.max(), max(sy)) + m + 1),
                       max(0, min(tx.min(), min(sx)) - m), min(W, max(tx.max(), max(sx)) + m + 1))
                path = self.search(net, src, tree, win, width, via_cost, list(layer_mul), costmap, near)
                if path:
                    break
            if path:
                self.commit(net, path, width, tree, near)
                for (l, y, x) in src:
                    tree[l, y, x] = 1
            elif len(conn) == 1 and not restarted:
                # the starting pad itself may be the one that is boxed in: start the tree from this pad instead
                restarted = True
                rest.append(conn[0]); conn = [p]
                tree[:] = 0
                for (l, y, x) in src:
                    tree[l, y, x] = 1
                continue
            else:
                self.fail.append((net, p[0], p[1], 'route', round(p[4][0], 1), round(p[4][1], 1)))
                ok = False
            conn.append(p)
        return ok

    def victims(self, net, since_t, since_v):
        """nets (not protected) whose copper is closer than the clearance to the copper added for `net` since the given list positions"""
        new = [LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2 + CLR + 0.01) for t in self.tracks[since_t:] if t[0] == net]
        new += [Point(v[1], v[2]).buffer(v[3] / 2 + CLR + 0.01) for v in self.vias[since_v:] if v[0] == net]
        if not new:
            return set()
        u = shapely.unary_union(new)
        out = set()
        for t in self.tracks[:since_t]:
            if t[0] != net and t[0] not in out and t[0] not in self.protected:
                if LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2).intersects(u):
                    out.add(t[0])
        for v in self.vias[:since_v]:
            if v[0] != net and v[0] not in out and v[0] not in self.protected:
                if Point(v[1], v[2]).buffer(v[3] / 2).intersects(u):
                    out.add(v[0])
        return out

    def repair(self, kw_of, max_rounds=120):
        """failed connections: route the net again in rip-up mode, remove the nets it had to cross, route those again"""
        queue = list(dict.fromkeys(f[0] for f in self.fail))
        failpads = {}
        for f in self.fail:
            failpads.setdefault(f[0], set()).add((f[1], f[2]))
        self.fail = []
        rounds = 0
        while queue and rounds < max_rounds:
            net = queue.pop(0); rounds += 1
            self.forced[net] = self.forced.get(net, 0) + 1
            if self.forced[net] > 3:
                self.fail.append((net, '', '', 'gave up'))
                continue
            nt, nv = len(self.tracks), len(self.vias)
            before = len(self.fail)
            self.relaxed = True
            if net in PLANE:
                self.fanout(net, only=failpads.get(net))
            else:
                self.rip(net); self.rebuild()
                nt, nv = len(self.tracks), len(self.vias)
                self.route_net(net, **kw_of(net))
            self.relaxed = False
            vic = self.victims(net, nt, nv)
            newfail = self.fail[before:]
            self.fail = self.fail[:before]
            for v in vic:
                self.rip(v)
            self.rebuild()
            for f in newfail:
                failpads.setdefault(f[0], set()).add((f[1], f[2]))
                if net not in queue:
                    queue.append(net)
            for v in sorted(vic, key=lambda q: hpwl(self.pads[q])):
                b2 = len(self.fail)
                self.route_net(v, **kw_of(v))
                if len(self.fail) > b2:
                    self.fail = self.fail[:b2]
                    if v not in queue:
                        queue.append(v)
            print('   repair %-28s crossed %d nets, queue %d' % (net, len(vic), len(queue)), flush=True)
        for net in queue:
            self.fail.append((net, '', '', 'unresolved'))

    def hug_cost(self, net):
        """cost map that pulls the second line of a pair to the first (pitch = width + gap)"""
        m = np.zeros((H, W), bool)
        for (n, l, x0, y0, x1, y1, w) in self.tracks:
            if n == net:
                g = LineString([(x0, y0), (x1, y1)]).buffer(0.1)
                self.mark(m, g)
        if not m.any():
            return None
        d = ndimage.distance_transform_edt(~m)
        c = np.clip((d - 9) * 2, 0, 24).astype(np.uint8)
        return np.stack([c, c])

    # -------------------------------------------------------------------------------------------- output
    def write(self):
        b = self.board
        MMi = pcbnew.FromMM
        lay = (pcbnew.F_Cu, pcbnew.B_Cu)
        for t in list(b.GetTracks()):
            b.Remove(t)
        for (net, l, x0, y0, x1, y1, w) in self.tracks:
            if (x0, y0) == (x1, y1):
                continue
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(MMi(float(x0)), MMi(float(y0)))); t.SetEnd(pcbnew.VECTOR2I(MMi(float(x1)), MMi(float(y1))))
            t.SetWidth(MMi(w)); t.SetLayer(lay[l]); t.SetNet(b.FindNet(net)); b.Add(t)
        for (net, x, y, vd, vdr) in self.vias:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(MMi(float(x)), MMi(float(y)))); v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetDrill(MMi(vdr)); v.SetWidth(pcbnew.F_Cu, MMi(vd))
            v.SetNet(b.FindNet(net)); b.Add(v)


def hpwl(pads):
    xs = [p[4][0] for p in pads]; ys = [p[4][1] for p in pads]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))


def run(prio):
    t0 = time.time()
    board = pcbnew.LoadBoard(cfg.OUT + '/unrouted.kicad_pcb')
    r = R(board)
    # thermal pad of the RP2040 (GND): four vias in the pad
    for (ref, num, layers, poly, pos) in r.pads.get('GND', []):
        if ref == 'U605' and poly.area > 6:
            for dx, dy in ((-0.8, -0.8), (0.8, -0.8), (-0.8, 0.8), (0.8, 0.8)):
                r.add_via('GND', pos[0] + dx, pos[1] + dy)
    done = set()
    kws = {}
    r.protected = set(PLANE) | set(FIRST[:4]) | {x for p in PAIRS for x in p}
    def do(net, **kw):
        if net in done or net not in r.pads or net in PLANE or net.startswith('unconnected'):
            return
        done.add(net)
        kws[net] = kw
        r.route_net(net, **kw)
    # 1. the sensitive / noisy nets, top layer preferred, vias expensive
    for net in FIRST:
        do(net, via_cost=VIA_COST * 3, layer_mul=(1.0, 1.6))
    for a, b in PAIRS:
        if a in r.pads and b in r.pads:
            do(a, via_cost=VIA_COST * 3, layer_mul=(1.0, 2.5))
            do(b, via_cost=VIA_COST * 3, layer_mul=(1.0, 2.5), costmap=r.hug_cost(a))
    # 1b. nets that found no path in an earlier pass, then the signals of the fine-pitch ICs (shortest first): they leave
    #     their pins before plane vias and other nets take the space
    for net in prio:
        do(net)
    for net in sorted([n for n in r.fine_nets if n in r.pads and len(r.pads[n]) > 1 and n not in PLANE], key=lambda n: hpwl(r.pads[n])):
        do(net)
    # 2. plane vias: decoupling and supply pins, then ground
    for net in ['+3V3', '+3V3A', '+10V', '+5V_F', 'GND']:
        r.fanout(net)
    r.bias = DIR_BIAS
    # 2b. the rails that are not on the plane: trees of wide tracks, laid before the signals and never ripped up
    r.protected |= set(cfg.ROUTED_RAILS)
    for net in cfg.ROUTED_RAILS:
        do(net)
    # 3. everything else, shortest first
    rest = sorted([n for n in r.pads if n not in done and n not in PLANE and not n.startswith('unconnected') and len(r.pads[n]) > 1],
                  key=lambda n: hpwl(r.pads[n]))
    for net in rest:
        do(net)
    print('first pass: %.0fs, %d segments, %d vias, %d failures' % (time.time() - t0, len(r.tracks), len(r.vias), len(r.fail)), flush=True)
    for f in r.fail:
        print('   first-pass fail', f, flush=True)
    r.repair(lambda n: kws.get(n, {}), max_rounds=30)
    if r.fail:
        # last resort for the connections that are still open: JLCPCB's finer geometry (0.15 mm track, 0.127 mm clearance)
        print('tight pass for %d open connections' % len(r.fail), flush=True)
        global CLR, W0
        CLR, W0 = 0.127, 0.15
        r2 = R(board)
        r2.protected = r.protected; r2.tracks = r.tracks; r2.vias = r.vias; r2.planevia = r.planevia; r2.bias = r.bias; r2.fanned = r.fanned; r2.ptree = r.ptree; r2.pconn = r.pconn
        for t in r2.tracks:
            r2.stamp_track(t)
        for v in r2.vias:
            r2.stamp_via(v)
        r2.fail = [f for f in r.fail]
        r2.repair(lambda n: kws.get(n, {}), max_rounds=30)
        r = r2
    print('pass with %d priority nets: %.0fs, %d segments, %d vias, %d failures' % (len(prio), time.time() - t0, len(r.tracks), len(r.vias), len(r.fail)), flush=True)
    return r, board


def main():
    pf = cfg.OUT + '/route_priority.json'
    prio = json.load(open(pf)) if (len(sys.argv) > 1 and sys.argv[1] == 'keep') else []
    best = None
    for it in range(int(sys.argv[2]) if len(sys.argv) > 2 else 1):
        r, board = run(prio)
        if best is None or len(r.fail) < len(best[0].fail):
            best = (r, board, list(prio))
        if not r.fail:
            break
        new = [f[0] for f in r.fail if f[0] not in prio and f[0] not in PLANE]
        if not new:
            # the failing nets are already first: shuffle them to the very front in a different order
            new = []
            prio = [f[0] for f in r.fail if f[0] not in PLANE] + [p for p in prio if p not in [f[0] for f in r.fail]]
            if it > 4:
                break
        else:
            prio = list(dict.fromkeys(new + prio))
    r, board, prio = best
    for f in r.fail:
        print('  FAIL', f)
    json.dump(prio, open(pf, 'w'))
    r.write()
    pcbnew.SaveBoard(cfg.BOARD, board)
    import project
    project.main(); project.stackup()
    json.dump(dict(fail=r.fail, segments=len(r.tracks), vias=len(r.vias), priority=prio), open(cfg.OUT + '/route_report.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
