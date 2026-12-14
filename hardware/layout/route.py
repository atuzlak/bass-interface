#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - scripted routing of the main board (PCB phase).

Why own code: no display is available in this run, so KiCad's interactive router cannot be used, and Freerouting did
not converge on the premium board (git show premium-v1:hardware/layout/README.md).  Every net is therefore routed by
this script under explicit instructions (plan.py: order, width, clearance, layer, via policy, fixed geometry for the
USB pair); the path search between two points (router_core.c, a grid search kept from premium-v1) only finds a
clearance-correct 45-degree path that obeys them.

Model: 0.1 mm grid in board coordinates, two routing layers (F.Cu, B.Cu).  Copper is rasterised 0.05 mm oversize;
a track centre may use a cell if the nearest foreign copper is at least width / 2 + clearance + 0.03 mm away.
"""
import ctypes, json, math, os, subprocess, sys, time, collections
import numpy as np
from scipy import ndimage
import pcbnew
import config as cfg

RES = 0.1
N = int(round(cfg.W / RES)) + 1
INFL = 0.05
MARG = 0.03
SHRINK = 0.04
VIA_D, VIA_DRILL = 0.6, 0.3
VIA_PITCH = 1.1           # smallest centre distance of two vias: leaves a 0.2 mm web of the inner planes between their clearance holes
MM = pcbnew.FromMM
LAYER = [pcbnew.F_Cu, pcbnew.B_Cu]

so = cfg.OUT + '/router_core.so'
if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(cfg.HERE + '/router_core.c'):
    subprocess.check_call(['gcc', '-O2', '-shared', '-fPIC', '-o', so, cfg.HERE + '/router_core.c', '-lm'])
lib = ctypes.CDLL(so)
u8p = np.ctypeslib.ndpointer(np.uint8, flags='C_CONTIGUOUS')
i32p = np.ctypeslib.ndpointer(np.int32, flags='C_CONTIGUOUS')
f32p = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
lib.route.restype = ctypes.c_int
lib.route.argtypes = [ctypes.c_int, ctypes.c_int, u8p, u8p, u8p, ctypes.c_void_p, ctypes.c_int, i32p, ctypes.c_float, ctypes.c_float,
                      f32p, i32p, i32p, ctypes.c_int, ctypes.c_int]


def ci(v):
    return int(round(v / RES))


class Router:
    def __init__(self, board_path):
        self.board = pcbnew.LoadBoard(board_path)
        self.pad = np.zeros((2, N, N), np.int16)       # pads and keep-outs (never ripped): net id, -1 = closed for everybody
        self.trk = np.zeros((2, N, N), np.int16)       # tracks and vias
        self.conn = np.zeros((2, N, N), np.int16)      # all copper, rasterised 0.04 mm UNDERSIZE: what really touches (connectivity)
        self.smd = np.zeros((N, N), bool)              # SMD pads (no via may touch them)
        self.hole = np.zeros((N, N), bool)             # drilled holes
        self.extra = np.zeros((2, N, N), bool)         # closed for every net not listed in self.extra_ok (Hi-Z surroundings)
        self.extra_ok = set()
        self.costmap = np.zeros((2, N, N), np.uint8)   # extra cost per step for every net not in extra_ok (surroundings of the Hi-Z node)
        self.ripcount = collections.Counter()
        self.sticky = set()                            # nets that are ripped only as the last resort (highest crossing cost)
        self.hard = set()                              # nets whose tracks are never crossed in a rip-up search
        self.nid = {}; self.nname = {}
        self.netpads = collections.defaultdict(list)   # net -> [dict(x, y, layers, ref, pin, smd, hx, hy)]
        self.items = collections.defaultdict(list)     # net -> [('t', layer, x0, y0, x1, y1, w) | ('v', x, y)]
        self.exact = {}                                # (net, j, i) -> exact pad centre
        self.band = np.zeros((2, N, N), bool)          # 2.5 mm strips along the slot edges: applied through self.extra where a net allows it
        xb = int(round((cfg.STRIP + 0.25) / RES)) + 1
        self.band[:, :, :xb] = True; self.band[:, :, N - xb:] = True
        self.failed = []
        self.fixed = collections.defaultdict(list)     # items that survive a rip-up of their net (vias in the RP2040's exposed pad)
        self.load()
        self.conn_pads = self.conn.copy()

    # ------------------------------------------------------------------ raster
    def id(self, name):
        if name not in self.nid:
            self.nid[name] = len(self.nid) + 1; self.nname[self.nid[name]] = name
        return self.nid[name]

    def stamp_rect(self, arr, x, y, hx, hy, val, INFL=INFL):
        i0, i1 = max(0, int(math.ceil((x - hx - INFL) / RES - 1e-6))), min(N - 1, int(math.floor((x + hx + INFL) / RES + 1e-6)))
        j0, j1 = max(0, int(math.ceil((y - hy - INFL) / RES - 1e-6))), min(N - 1, int(math.floor((y + hy + INFL) / RES + 1e-6)))
        if i1 >= i0 and j1 >= j0:
            arr[j0:j1 + 1, i0:i1 + 1] = val

    def stamp_seg(self, arr, x0, y0, x1, y1, r, val, INFL=INFL):
        r = max(r + INFL, 0.02)
        i0, i1 = max(0, int((min(x0, x1) - r) / RES)), min(N - 1, int((max(x0, x1) + r) / RES) + 1)
        j0, j1 = max(0, int((min(y0, y1) - r) / RES)), min(N - 1, int((max(y0, y1) + r) / RES) + 1)
        if i1 < i0 or j1 < j0: return
        X = np.arange(i0, i1 + 1)[None, :] * RES; Y = np.arange(j0, j1 + 1)[:, None] * RES
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
        if L2 < 1e-12:
            d2 = (X - x0) ** 2 + (Y - y0) ** 2
        else:
            t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
            d2 = (X - x0 - t * dx) ** 2 + (Y - y0 - t * dy) ** 2
        sub = arr[j0:j1 + 1, i0:i1 + 1]
        sub[d2 <= r * r] = val

    def load(self):
        b = self.board
        # outer-layer copper keep-out: slot strips left / right, 0.4 mm at the front / rear edge
        for l in (0, 1):
            xs = int(round((cfg.STRIP - 0.15) / RES)) + 1       # track and via copper ends 2.0 mm from the slot edges; Router.band is the stricter 2.5 mm
            self.pad[l][:, :xs] = -1; self.pad[l][:, N - xs:] = -1
            self.pad[l][:3, :] = -1; self.pad[l][N - 3:, :] = -1
        for (x0, y0, x1, y1) in cfg.KEEPOUT_F:          # no top-layer copper under metal bodies that sit on the board
            self.pad[0][max(0, ci(y0)):ci(y1) + 1, ci(x0):ci(x1) + 1] = -1
        for fp in b.GetFootprints():
            ref = fp.GetReference()
            for p in fp.Pads():
                x, y = pcbnew.ToMM(p.GetPosition().x) - cfg.OX, pcbnew.ToMM(p.GetPosition().y) - cfg.OY
                bb = p.GetBoundingBox(); sx, sy = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())   # covers custom shapes (SOT-89 tab)
                bx, by = pcbnew.ToMM(bb.GetCenter().x) - cfg.OX, pcbnew.ToMM(bb.GetCenter().y) - cfg.OY
                attr = p.GetAttribute()
                name = p.GetNetname()
                n = self.id(name) if name else -2
                dr = pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y))
                if ref.startswith('FID'):                 # fiducial: 2 mm mask opening and 0.6 mm pad clearance, both layers of the search
                    self.stamp_seg(self.pad[0], x, y, x, y, 1.25, -1)
                    continue
                if attr == pcbnew.PAD_ATTRIB_NPTH:
                    for l in (0, 1):
                        self.stamp_seg(self.pad[l], x, y, x, y, dr / 2 + 0.12, -1)
                    self.stamp_seg(self.hole, x, y, x, y, dr / 2, True)
                    continue
                tht = attr == pcbnew.PAD_ATTRIB_PTH
                layers = (0, 1) if tht else (0,)
                circ = p.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE
                for l in layers:
                    if circ:
                        self.stamp_seg(self.pad[l], x, y, x, y, sx / 2, n)
                        if n > 0: self.stamp_seg(self.conn[l], x, y, x, y, sx / 2, n, -SHRINK)
                    else:
                        self.stamp_rect(self.pad[l], bx, by, sx / 2, sy / 2, n)
                        if n > 0: self.stamp_rect(self.conn[l], bx, by, sx / 2, sy / 2, n, -SHRINK)
                if tht:
                    self.stamp_seg(self.hole, x, y, x, y, dr / 2, True)
                else:
                    self.stamp_rect(self.smd, bx, by, sx / 2, sy / 2, True)
                if name and not ref.startswith('FID'):
                    self.netpads[name].append(dict(x=x, y=y, layers=layers, ref=ref, pin=p.GetNumber(), smd=not tht, hx=sx / 2, hy=sy / 2))
                    for l in layers:
                        self.exact[(n, l, ci(y), ci(x))] = (x, y)

    def restamp_tracks(self):
        self.trk[:] = 0
        self.conn[:] = self.conn_pads                  # connectivity raster: the pads as loaded, tracks follow
        for name, its in self.items.items():
            n = self.id(name)
            for it in its:
                self._stamp_item(n, it)

    def _stamp_item(self, n, it):
        if it[0] == 't':
            _, l, x0, y0, x1, y1, w = it
            self.stamp_seg(self.trk[l], x0, y0, x1, y1, w / 2, n)
            self.stamp_seg(self.conn[l], x0, y0, x1, y1, 0.055, n, 0.0)       # centre line only: a track is connected where its centre line lies in copper
        else:
            _, x, y = it
            for l in (0, 1):
                self.stamp_seg(self.trk[l], x, y, x, y, VIA_D / 2, n)
                self.stamp_seg(self.conn[l], x, y, x, y, 0.055, n, 0.0)
            self.stamp_seg(self.hole, x, y, x, y, VIA_DRILL / 2, True)

    def add(self, name, it):
        self.items[name].append(it)
        self._stamp_item(self.id(name), it)

    def track(self, name, layer, pts, w):
        """explicit geometry (board coordinates)"""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if abs(x0 - x1) + abs(y0 - y1) > 1e-6:
                self.add(name, ('t', layer, x0, y0, x1, y1, w))

    def via(self, name, x, y):
        self.add(name, ('v', x, y))

    def rip(self, name):
        its = self.items.pop(name, [])
        if not its: return
        self.ripcount[name] += 1
        keep = [it for it in its if it in self.fixed.get(name, [])]
        if keep: self.items[name] = list(keep)
        its = [it for it in its if it not in keep]
        if not its: return
        vias = [it for it in its if it[0] == 'v']
        self.restamp_tracks()
        if vias:                                   # rebuild the hole raster without this net's vias
            self.hole[:] = False
            for fp in self.board.GetFootprints():
                for p in fp.Pads():
                    dr = pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y))
                    if dr > 0:
                        x, y = pcbnew.ToMM(p.GetPosition().x) - cfg.OX, pcbnew.ToMM(p.GetPosition().y) - cfg.OY
                        self.stamp_seg(self.hole, x, y, x, y, dr / 2, True)
            for nm, its2 in self.items.items():
                for it in its2:
                    if it[0] == 'v':
                        self.stamp_seg(self.hole, it[1], it[2], it[1], it[2], VIA_DRILL / 2, True)

    # ------------------------------------------------------------------ connectivity of one net
    def groups(self, name):
        """labels of the copper pieces of a net: returns (lab[2] arrays over the net window, window, pad -> label, set of labels with plane access)"""
        n = self.id(name)
        pads = self.netpads[name]
        xs = [p['x'] for p in pads] + [v for it in self.items.get(name, []) for v in ((it[2], it[4]) if it[0] == 't' else (it[1],))]
        ys = [p['y'] for p in pads] + [v for it in self.items.get(name, []) for v in ((it[3], it[5]) if it[0] == 't' else (it[2],))]
        i0, i1 = max(0, ci(min(xs)) - 20), min(N, ci(max(xs)) + 21)
        j0, j1 = max(0, ci(min(ys)) - 20), min(N, ci(max(ys)) + 21)
        win = (slice(j0, j1), slice(i0, i1))
        lab = []; off = 0
        for l in (0, 1):
            m = self.conn[l][win] == n
            la, k = ndimage.label(m, structure=np.ones((3, 3)))
            la[la > 0] += off; off += k; lab.append(la)
        parent = list(range(off + 1))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        def union(a, b_):
            a, b_ = find(a), find(b_)
            if a != b_: parent[b_] = a
        access = set()
        links = [(it[1], it[2]) for it in self.items.get(name, []) if it[0] == 'v'] + [(p['x'], p['y']) for p in pads if len(p['layers']) == 2]
        for (x, y) in links:
            a, b_ = lab[0][ci(y) - j0, ci(x) - i0], lab[1][ci(y) - j0, ci(x) - i0]
            if a and b_:
                union(a, b_); access.add(a)
        root = np.array([find(k) for k in range(off + 1)])
        lab = [root[la] for la in lab]
        access = {int(root[a]) for a in access}
        pl = {}
        for k, p in enumerate(pads):
            pl[k] = int(lab[p['layers'][0]][ci(p['y']) - j0, ci(p['x']) - i0])
        return lab, (j0, i0), pl, access

    def cells_of(self, name, lab, org, labels):
        """centre-line cells (layer, j, i) of the copper pieces with these labels: pad centres, track centre lines, vias"""
        j0, i0 = org; out = []
        def ok(l, j, i):
            jj, ii = j - j0, i - i0
            return 0 <= jj < lab[l].shape[0] and 0 <= ii < lab[l].shape[1] and lab[l][jj, ii] in labels
        for p in self.netpads[name]:
            for l in p['layers']:
                if ok(l, ci(p['y']), ci(p['x'])): out.append((l, ci(p['y']), ci(p['x'])))
        for it in self.items.get(name, []):
            if it[0] == 'v':
                for l in (0, 1):
                    if ok(l, ci(it[2]), ci(it[1])): out.append((l, ci(it[2]), ci(it[1])))
            else:
                _, l, x0, y0, x1, y1, w = it
                k = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / RES))
                for s in range(k + 1):
                    x, y = x0 + (x1 - x0) * s / k, y0 + (y1 - y0) * s / k
                    if abs(x / RES - round(x / RES)) < 0.02 and abs(y / RES - round(y / RES)) < 0.02 and ok(l, ci(y), ci(x)):
                        out.append((l, ci(y), ci(x)))
        return out

    # ------------------------------------------------------------------ search
    def masks(self, name, w, clr, win, soft=False):
        """pass[2], viaok over the window; with soft=True foreign tracks are not obstacles (returned separately as cost).
        The distances are computed on the window plus a 1.2 mm halo: copper just outside the window still counts."""
        n = self.id(name)
        HALO = 12
        js, is_ = win
        J0, J1, I0, I1 = max(0, js.start - HALO), min(N, js.stop + HALO), max(0, is_.start - HALO), min(N, is_.stop + HALO)
        big = (slice(J0, J1), slice(I0, I1))
        crop = (slice(js.start - J0, js.stop - J0), slice(is_.start - I0, is_.stop - I0))
        ps = []; dist = []
        hard = [self.id(h) for h in self.hard if h != name] if (soft and self.hard) else None
        for l in (0, 1):
            a = self.pad[l][big]; b = self.trk[l][big]
            f = (a != 0) & (a != n)
            if not soft:
                f |= (b != 0) & (b != n)
            elif hard:
                f |= np.isin(b, hard)
            if name not in self.extra_ok:
                f |= self.extra[l][big]
            d = ndimage.distance_transform_edt(~f)[crop] * RES
            dist.append(d)
            ps.append(d >= w / 2 + clr + MARG)
        dsmd = ndimage.distance_transform_edt(~self.smd[big])[crop] * RES
        dh = ndimage.distance_transform_edt(~self.hole[big])[crop] * RES
        viaok = (dist[0] >= VIA_D / 2 + clr + MARG) & (dist[1] >= VIA_D / 2 + clr + MARG) & (dsmd >= VIA_D / 2 + 0.1) & (dh >= VIA_PITCH - VIA_DRILL / 2 - INFL)
        return np.stack(ps).astype(np.uint8), viaok.astype(np.uint8)

    def fdist(self, l, n, win, HALO=12):
        """distance (mm) to the nearest track / via of another net, over the window, with the same halo"""
        js, is_ = win
        J0, J1, I0, I1 = max(0, js.start - HALO), min(N, js.stop + HALO), max(0, is_.start - HALO), min(N, is_.stop + HALO)
        b = self.trk[l][J0:J1, I0:I1]; f = (b != 0) & (b != n)
        crop = (slice(js.start - J0, js.stop - J0), slice(is_.start - I0, is_.stop - I0))
        if not f.any():
            return None, None
        d, idx = ndimage.distance_transform_edt(~f, return_indices=True)
        return d[crop] * RES, b[idx[0], idx[1]][crop]

    def search(self, name, src, tgt_cells, w, clr, via_cost, lm, win, tgt_mask=None, soft=False, layers=(0, 1), turn=0.3, maxexp=3000000):
        (js, is_) = win; j0, i0 = js.start, is_.start; H, W = js.stop - j0, is_.stop - i0
        ps, viaok = self.masks(name, w, clr, win, soft)
        cost = None
        if name not in self.extra_ok and self.costmap[:, js, is_].any():
            cost = np.ascontiguousarray(self.costmap[:, js, is_])
        if soft:                                    # foreign tracks cost, do not block
            n = self.id(name)
            if cost is None: cost = np.zeros((2, H, W), np.uint8)
            lut = np.full(len(self.nid) + 2, 90, np.uint8)        # crossing a net that was ripped before costs more each time
            for nm, k in self.ripcount.items():
                lut[self.id(nm)] = min(250, 90 + 50 * k)
            for nm in self.sticky:
                lut[self.id(nm)] = 250
            vf = np.zeros((H, W), bool)
            for l in (0, 1):
                d, ids = self.fdist(l, n, win)
                if d is None: continue
                near = d < w / 2 + clr + MARG
                cost[l][near] = np.maximum(cost[l][near], lut[ids][near])
                vf |= d < VIA_D / 2 + clr + MARG
            viaok = (viaok.astype(bool) & ~vf).astype(np.uint8)
        for l in (0, 1):
            if l not in layers: ps[l][:] = 0
        target = np.zeros((2, H, W), np.uint8)
        for (l, j, i) in tgt_cells:
            if 0 <= j - j0 < H and 0 <= i - i0 < W and l in layers:
                target[l, j - j0, i - i0] = 1
        if tgt_mask is not None:
            target[0] |= (tgt_mask & viaok.astype(bool) & ps[0].astype(bool)).astype(np.uint8)
        if not target.any(): return None
        s = np.array([(l, j - j0, i - i0) for (l, j, i) in src if 0 <= j - j0 < H and 0 <= i - i0 < W and l in layers], np.int32)
        if len(s) == 0: return None
        tj, ti = np.nonzero(target.any(0))
        tb = np.array([ti.min(), tj.min(), ti.max(), tj.max()], np.int32)
        out = np.zeros(3 * 20000, np.int32)
        lmul = np.array([lm[0], lm[0], lm[0], lm[1], lm[1], lm[1]], np.float32)
        k = lib.route(W, H, np.ascontiguousarray(ps), np.ascontiguousarray(viaok), target, cost.ctypes.data if cost is not None else None,
                      len(s), np.ascontiguousarray(s.reshape(-1)), float(via_cost), float(turn), lmul, tb, out, 20000, maxexp)
        if k <= 0: return None
        path = [(int(out[3 * q]), int(out[3 * q + 1]) + j0, int(out[3 * q + 2]) + i0) for q in range(k)]
        return path

    def commit(self, name, path, w, end_via=False):
        """path: cells from target back to source"""
        n = self.id(name)
        runs = []; cur = [path[0]]
        for c in path[1:]:
            if c[0] != cur[-1][0]:
                runs.append(cur); self.via(name, c[2] * RES, c[1] * RES); cur = [c]
            else:
                cur.append(c)
        runs.append(cur)
        for run in runs:
            l = run[0][0]
            pts = [(c[2] * RES, c[1] * RES) for c in run]
            simp = [pts[0]]
            for a, b_ in zip(pts[1:], pts[2:] + [None]):
                if b_ is None:
                    simp.append(a)
                else:
                    d1 = (round(a[0] - simp[-1][0], 4), round(a[1] - simp[-1][1], 4)); d2 = (round(b_[0] - a[0], 4), round(b_[1] - a[1], 4))
                    if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 1e-9 or d1[0] * d2[0] + d1[1] * d2[1] < 0:
                        simp.append(a)
            for end in (0, -1):
                c = run[end]
                e = self.exact.get((n, l, c[1], c[2]))
                if e and (abs(e[0] - simp[end][0]) + abs(e[1] - simp[end][1])) > 1e-6:
                    if end == 0: simp.insert(0, e)
                    else: simp.append(e)
            self.track(name, l, simp, w)
        if end_via:
            c = path[0]
            self.via(name, c[2] * RES, c[1] * RES)

    def window(self, name, extra_pts=(), margin=12.0):
        pads = self.netpads[name]
        xs = [p['x'] for p in pads] + [p[0] for p in extra_pts]; ys = [p['y'] for p in pads] + [p[1] for p in extra_pts]
        for it in self.items.get(name, []):
            if it[0] == 't': xs += [it[2], it[4]]; ys += [it[3], it[5]]
            else: xs.append(it[1]); ys.append(it[2])
        i0, i1 = max(0, ci(min(xs) - margin)), min(N, ci(max(xs) + margin) + 1)
        j0, j1 = max(0, ci(min(ys) - margin)), min(N, ci(max(ys) + margin) + 1)
        return (slice(j0, j1), slice(i0, i1))

    def route_net(self, name, w=0.2, clr=0.2, via_cost=30.0, lm=(1.0, 1.0), layers=(0, 1), soft=False, only=None, quiet=False):
        """connect all copper pieces of the net.  Returns the number of connections that failed."""
        fails = 0
        for attempt in range(200):
            lab, org, pl, access = self.groups(name)
            labels = sorted(set(pl.values()))
            if only is not None:
                labels = sorted({pl[k] for k, p in enumerate(self.netpads[name]) if (p['ref'], p['pin']) in only or p['ref'] in only})
            if len(labels) <= 1: break
            # start from the piece with the most pads
            cnt = collections.Counter(pl.values())
            start = max(labels, key=lambda q: cnt[q])
            src = self.cells_of(name, lab, org, {start})
            tgt = self.cells_of(name, lab, org, set(labels) - {start})
            path = None
            for margin in (4.0, 12.0, 40.0):
                win = self.window(name, margin=margin)
                path = self.search(name, src, tgt, w, clr, via_cost, lm, win, soft=soft, layers=layers)
                if path: break
            if not path and clr > 0.16 and not soft:
                path = self.search(name, src, tgt, w, 0.15, via_cost, lm, self.window(name, margin=40.0), layers=layers)
            if not path:
                fails += 1
                if not quiet: print('   FAIL', name, 'pieces left:', len(labels) - 1)
                self.failed.append(name)
                break
            self.commit(name, path, w)
        return fails

    def crossed(self, name, path, w, clr):
        """all nets that have a track or via within clearance of a soft path (every one of them, not only the nearest)"""
        n = self.id(name); out = set()
        for k, c in enumerate(path):
            l = c[0]
            isvia = (k > 0 and path[k - 1][0] != l) or (k + 1 < len(path) and path[k + 1][0] != l)
            lim = (VIA_D / 2 if isvia else w / 2) + clr + MARG
            r = int(math.ceil(lim / RES))
            j0, j1, i0, i1 = max(0, c[1] - r), min(N, c[1] + r + 1), max(0, c[2] - r), min(N, c[2] + r + 1)
            b = self.trk[l][j0:j1, i0:i1]
            if not b.any(): continue
            jj, ii = np.nonzero((b != 0) & (b != n))
            if len(jj) == 0: continue
            d2 = (jj + j0 - c[1]) ** 2 + (ii + i0 - c[2]) ** 2
            for v in np.unique(b[jj, ii][d2 * RES * RES < lim * lim]):
                out.add(self.nname[int(v)])
        return out

    def fanout(self, name, w=0.3, clr=0.2, maxlen=6.0, refs=None, quiet=False):
        """plane nets: give every copper piece of the net a connection to its plane (a via, or a through-hole pad of the net).
        A piece is joined on F.Cu to a neighbouring piece that already has access if that is nearer than a free via site."""
        fails = 0; skip = set()
        for attempt in range(600):
            lab, org, pl, access = self.groups(name)
            todo = [k for k, p in enumerate(self.netpads[name]) if pl[k] not in access and k not in skip and (refs is None or p['ref'] in refs)]
            if not todo: break
            k = todo[0]; p = self.netpads[name][k]
            src = self.cells_of(name, lab, org, {pl[k]})
            tgt = self.cells_of(name, lab, org, access) if access else []
            cx, cy = p['x'], p['y']
            win = (slice(max(0, ci(cy - maxlen)), min(N, ci(cy + maxlen) + 1)), slice(max(0, ci(cx - maxlen)), min(N, ci(cx + maxlen) + 1)))
            H, W = win[0].stop - win[0].start, win[1].stop - win[1].start
            path = None
            for (ww, cc) in ((w, clr), (w, 0.15), (0.2, 0.15)):
                path = self.search(name, src, tgt, ww, cc, -1.0, (1.0, 1.0), win, tgt_mask=np.ones((H, W), bool), layers=(0,), turn=0.1)
                if path: break
            if not path:
                fails += 1; skip.add(k)
                if not quiet: print('   no plane access:', name, p['ref'], p['pin'], '(%.1f, %.1f)' % (cx, cy))
                continue
            end = path[0]; n = self.id(name)
            jj, ii = end[1] - org[0], end[2] - org[1]
            inside = 0 <= jj < lab[0].shape[0] and 0 <= ii < lab[0].shape[1]
            on_copper = inside and lab[0][jj, ii] in access
            self.commit(name, path, ww, end_via=not on_copper)
        return fails

    # ------------------------------------------------------------------ output
    def prune_stubs(self):
        """escape stubs (straight, 0.5 ... 1.3 mm, from a pad centre) whose outer end nothing else of the net uses and on which nothing is attached: removed"""
        removed = 0
        for name, its in self.items.items():
            n = self.id(name)
            ends = collections.Counter()
            for it in its:
                if it[0] == 't':
                    ends[(round(it[2], 3), round(it[3], 3))] += 1; ends[(round(it[4], 3), round(it[5], 3))] += 1
                else:
                    ends[(round(it[1], 3), round(it[2], 3))] += 1
            keep = []
            for it in its:
                if it[0] == 't' and it[1] == 0 and self.exact.get((n, 0, ci(it[3]), ci(it[2]))) == (it[2], it[3]):
                    far = (round(it[4], 3), round(it[5], 3)); L = math.hypot(it[4] - it[2], it[5] - it[3])
                    straight = abs(it[4] - it[2]) < 1e-6 or abs(it[5] - it[3]) < 1e-6
                    if ends[far] == 1 and self.pad[0][ci(it[5]), ci(it[4])] != n and 0.5 < L < 1.3 and straight:
                        def on(px, py):
                            return (abs((px - it[2]) * (it[5] - it[3]) - (py - it[3]) * (it[4] - it[2])) < 1e-6 and
                                    min(it[2], it[4]) - 1e-6 <= px <= max(it[2], it[4]) + 1e-6 and min(it[3], it[5]) - 1e-6 <= py <= max(it[3], it[5]) + 1e-6 and
                                    math.hypot(px - it[2], py - it[3]) > 0.35)
                        mid = any(o is not it and ((o[0] == 't' and (on(o[2], o[3]) or on(o[4], o[5]))) or (o[0] == 'v' and on(o[1], o[2]))) for o in its)
                        def seg_d(px, py, o):                 # distance of the stub's far end to another track of the net (T-junction onto it)
                            dx, dy = o[4] - o[2], o[5] - o[3]; L2 = dx * dx + dy * dy
                            t = 0 if L2 == 0 else max(0, min(1, ((px - o[2]) * dx + (py - o[3]) * dy) / L2))
                            return math.hypot(px - o[2] - t * dx, py - o[3] - t * dy)
                        lands = any(o is not it and o[0] == 't' and o[1] == 0 and seg_d(it[4], it[5], o) < 0.02 for o in its)
                        covered = any(o is not it and o[0] == 't' and o[1] == 0 and seg_d(it[2], it[3], o) < 0.02 and seg_d(it[4], it[5], o) < 0.02
                                      and math.hypot(o[4] - o[2], o[5] - o[3]) > L for o in its)       # lies completely on a longer track of the net
                        if covered or (not mid and not lands):
                            removed += 1; continue
                keep.append(it)
            self.items[name] = keep
        self.restamp_tracks()
        return removed

    def write(self, path):
        b = self.board
        nets = b.GetNetsByName()
        for name, its in self.items.items():
            ni = nets[name]
            for it in its:
                if it[0] == 't':
                    _, l, x0, y0, x1, y1, w = it
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(pcbnew.VECTOR2I(MM(x0 + cfg.OX), MM(y0 + cfg.OY))); t.SetEnd(pcbnew.VECTOR2I(MM(x1 + cfg.OX), MM(y1 + cfg.OY)))
                    t.SetWidth(MM(w)); t.SetLayer(LAYER[l]); t.SetNet(ni); b.Add(t)
                else:
                    _, x, y = it
                    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x + cfg.OX), MM(y + cfg.OY)))
                    v.SetWidth(pcbnew.F_Cu, MM(VIA_D)); v.SetDrill(MM(VIA_DRILL)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
                    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(ni); b.Add(v)
        pcbnew.SaveBoard(path, b)

    def dump(self, path):
        json.dump({k: v for k, v in self.items.items()}, open(path, 'w'))

    def stats(self):
        nt = sum(1 for its in self.items.values() for it in its if it[0] == 't')
        nv = sum(1 for its in self.items.values() for it in its if it[0] == 'v')
        L = sum(math.hypot(it[4] - it[2], it[5] - it[3]) for its in self.items.values() for it in its if it[0] == 't')
        return nt, nv, L
