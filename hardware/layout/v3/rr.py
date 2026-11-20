#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 3: connection-level rip-up and re-lay (uses the grid search of ../route.py).

  rr.py <in.kicad_pcb> <out.kicad_pcb> NET [NET ...]      env: RR_DEPTH (default 2), RR_TRIES (4), RR_FREE="net,net" (un-protect), RR_KEEP="prefix,prefix" (never cut)

For every named net: join its copper clusters.  First in free space; if that fails, search with foreign unprotected tracks
passable at a high price, remove only the foreign SEGMENTS / vias that are then closer than the clearance, and join the
clusters of every net cut that way again (recursively, RR_DEPTH levels).  A step is kept only if every net involved is one
piece afterwards, otherwise all copper is restored and the path is retried with the failing victim closed.  Pads, plane nets,
locked nets (USB pair, Hi-Z nets, early nets) and the nets of ANALOG_KEEP are never cut.
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import numpy as np
import pcbnew
from shapely.geometry import Point, LineString
from shapely.strtree import STRtree
import config as cfg, plan
cfg.TERRITORY_MAIN = plan.TERR_MAIN; cfg.TERRITORY_FRONT = plan.TERR_FRONT; cfg.PLANE_NETS = ['GND'] + cfg.RAILS
import route as RT, route2tails
RT.PLANE = set(cfg.PLANE_NETS); RT.W0 = 0.15
WIDTH = {n: w for n, w, _ in plan.CRIT_NETS if w >= 0.4}; WIDTH.update(plan.ANALOG_WIDTH)
NOVIA = set()          # filled from RR_NOVIA below: these nets are joined on one layer, without new vias (a supply via would be a new plane seed)
DEPTH = int(os.environ.get('RR_DEPTH', '2')); TRIES = int(os.environ.get('RR_TRIES', '4'))
src, dst, nets = sys.argv[1], sys.argv[2], sys.argv[3:]
board = pcbnew.LoadBoard(src)
r = RT.R(board)
names = {p.GetNetname() for fp in board.GetFootprints() for p in fp.Pads()}
def full(n):
    if n in names: return n
    c = [k for k in names if k.endswith('/' + n)]; assert len(c) == 1, (n, c); return c[0]
nets = [full(n) for n in nets]
free = {full(n) for n in os.environ.get('RR_FREE', '').split(',') if n}
NOVIA |= {full(n) for n in os.environ.get('RR_NOVIA', '').split(',') if n}
locked = set(plan.USB_NETS) | {'/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', '/usb_audio/+1V1', '/power/+5V_SW', 'VRAW_P', 'VRAW_N', 'BUF_OUT', 'GAIN_INV',
                               '/power/BOOST_SW', '/supervisor/D_PWR', '/supervisor/D_MON', '/usb_audio/XIN', '/usb_audio/XOUT', '/usb_audio/ADC_XI', '/usb_audio/ADC_XO'}
keep = [k for k in os.environ.get('RR_KEEP', '').split(',') if k]          # RR_KEEP="F_,M_": nets whose short name starts so are never cut
kept = {n for n in names if any(n.split('/')[-1].startswith(k) for k in keep)}
r.protected = ((set(cfg.PLANE_NETS) | locked | kept) - free) - set(nets)
mm = pcbnew.ToMM
lay = {pcbnew.F_Cu: 0, pcbnew.B_Cu: 1}
for t in board.GetTracks():
    net = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        v = (net, mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill())); r.vias.append(v); r.stamp_via(v)
    elif t.GetLayer() in lay:
        s = (net, lay[t.GetLayer()], mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()))
        if s not in r.tracks[-8:]: r.tracks.append(s); r.stamp_track(s)      # the repair passes of attempt 2 left exact duplicates

if os.environ.get('RR_DBG'):          # RR_DBG=x0,y0,x1,y1,out.png : passable cells for the first net (red F.Cu, blue B.Cu, green dots: via allowed)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    a = os.environ['RR_DBG'].split(','); x0, y0, x1, y1 = [float(v) for v in a[:4]]
    n = r.nid(nets[0]); ys, xs = slice(RT.cy(y0), RT.cy(y1)), slice(RT.cx(x0), RT.cx(x1))
    o = r.own[:, ys, xs]; base = (o == 0) | (o == n); mine = (o == n)
    from scipy import ndimage
    ev = int(round((RT.VIA_D - RT.W0) / 2 / RT.RES + 0.49))
    viaok = ndimage.binary_erosion(base[0] & base[1], np.ones((2 * ev + 1, 2 * ev + 1), bool)) & ~r.nohole[ys, xs] & ~r.novia[ys, xs]
    fig, ax = plt.subplots(1, 2, figsize=(20, 10 * (y1 - y0) / (x1 - x0) + 0.5))
    for l in (0, 1):
        img = np.ones(base[l].shape + (3,)); img[~base[l]] = (0.25, 0.25, 0.25); img[mine[l]] = (1, 0.6, 0.1); img[viaok & base[l]] = (0.6, 1, 0.6)
        ax[l].imshow(img, extent=(x0, x1, y1, y0), interpolation='nearest'); ax[l].set_title('FB'[l] + ' ' + nets[0]); ax[l].grid(True, lw=0.3)
    plt.tight_layout(); plt.savefig(a[4], dpi=80); os._exit(0)

if os.environ.get('RR_REACH'):        # RR_REACH=x0,y0,x1,y1,out.png : what the first net can reach in free space from each of its pads
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from scipy import ndimage
    a = os.environ['RR_REACH'].split(','); x0, y0, x1, y1 = [float(v) for v in a[:4]]
    n = r.nid(nets[0]); ys, xs = slice(RT.cy(y0), RT.cy(y1)), slice(RT.cx(x0), RT.cx(x1))
    o = r.own[:, ys, xs]; base = (o == 0) | (o == n)
    ev = int(round((RT.VIA_D - RT.W0) / 2 / RT.RES + 0.49))
    viaok = ndimage.binary_erosion(base[0] & base[1], np.ones((2 * ev + 1, 2 * ev + 1), bool)) & ~r.nohole[ys, xs] & ~r.novia[ys, xs]
    lab = [ndimage.label(base[l], structure=np.ones((3, 3)))[0] for l in (0, 1)]
    off = lab[0].max() + 1; par = list(range(off + lab[1].max() + 1))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p, q in set(zip(lab[0][viaok].tolist(), (lab[1][viaok] + off).tolist())): par[f(p)] = f(q)
    root = np.array([f(i) for i in range(len(par))])
    comp = [root[lab[0]], root[lab[1] + off]]
    cols = [(1, .2, .2), (.2, .4, 1), (.2, .8, .2), (1, .6, 0)]
    fig, ax = plt.subplots(2, 1, figsize=(18, 2 * 18 * (y1 - y0) / (x1 - x0) + 1))
    seeds = []
    for (ref, num, layers, poly, pos) in r.pads[nets[0]]:
        cy_, cx_ = RT.cy(pos[1]) - ys.start, RT.cx(pos[0]) - xs.start
        if 0 <= cy_ < base.shape[1] and 0 <= cx_ < base.shape[2]: seeds.append((ref + '.' + num, comp[layers[0]][cy_, cx_]))
    print('REACH seeds', seeds)
    for l in (0, 1):
        img = np.ones(base[l].shape + (3,)); img[~base[l]] = (0.3, 0.3, 0.3)
        for k, (nm, c) in enumerate(seeds): img[(comp[l] == c) & base[l]] = cols[k % 4]
        ax[l].imshow(img, extent=(x0, x1, y1, y0), interpolation='nearest'); ax[l].set_title('FB'[l] + ' reach ' + nets[0] + ' ' + str([s[0] for s in seeds])); ax[l].grid(True, lw=0.3)
    plt.tight_layout(); plt.savefig(a[4], dpi=70); os._exit(0)


def tgeom(t): return (LineString([(t[2], t[3]), (t[4], t[5])]) if (t[2], t[3]) != (t[4], t[5]) else Point(t[2], t[3])).buffer(max(t[6] / 2 - 0.002, 0.01))


def clusters(net):
    """[(cells, has_plane_via, n_pads, items)] : connected copper pieces of the net on F.Cu / B.Cu"""
    its = []
    for (ref, num, layers, poly, pos) in r.pads.get(net, []):
        its.append(('pad', {l: poly for l in layers}, (ref, num, layers, poly, pos)))
    for t in r.tracks:
        if t[0] == net: its.append(('trk', {t[1]: tgeom(t)}, t))
    for v in r.vias:
        if v[0] == net: c = Point(v[1], v[2]).buffer(v[3] / 2); its.append(('via', {0: c, 1: c}, v))
    par = list(range(len(its)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for L in (0, 1):
        idx = [i for i, it in enumerate(its) if L in it[1]]
        gs = [its[i][1][L] for i in idx]
        if not gs: continue
        tr = STRtree(gs)
        for k, g in enumerate(gs):
            for j in tr.query(g):
                if j > k and g.intersects(gs[j]): par[f(idx[k])] = f(idx[j])
    if net in RT.PLANE:                      # the plane joins every piece that has a via or a through-hole pad
        hub = [i for i, it in enumerate(its) if it[0] == 'via' or (it[0] == 'pad' and len(it[2][2]) == 2)]
        for i in hub[1:]: par[f(i)] = f(hub[0])
    cl = {}
    for i in range(len(its)): cl.setdefault(f(i), []).append(its[i])
    out = []
    for c in cl.values():
        cells = []
        for kind, g, d in c:
            if kind == 'pad':
                for l in d[2]: cells += [(l, int(y), int(x)) for (y, x) in r.cells_in(d[3], 0.06)]
            elif kind == 'via':
                cells += [(0, RT.cy(d[2]), RT.cx(d[1])), (1, RT.cy(d[2]), RT.cx(d[1]))]
            else:
                n_ = max(1, int(math.dist((d[2], d[3]), (d[4], d[5])) / RT.RES))
                cells += [(d[1], RT.cy(d[3] + (d[5] - d[3]) * k / n_), RT.cx(d[2] + (d[4] - d[2]) * k / n_)) for k in range(n_ + 1)]
        out.append((cells, sum(1 for k in c if k[0] == 'pad'), c))
    return sorted(out, key=lambda c: (c[1] == 0, len(c[0])))


def useful(c): return c[1] > 0           # a piece without a pad is a leftover stub: nothing to connect


AVOID = None
if os.environ.get('RR_AVOID_HIZ'):      # attempt 5: RR_AVOID_HIZ=<mm>: no new copper within <mm> of IN_TIP / IN_A / IN_HIZ copper on the same layer
    from shapely.ops import unary_union as _uu
    _d = float(os.environ['RR_AVOID_HIZ']); AVOID = np.zeros((2, RT.H, RT.W), np.uint8)
    _hz = ('/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ')
    for _l in (0, 1):
        _g = [poly for n_ in _hz for (ref, num, layers, poly, pos) in r.pads.get(n_, []) if _l in layers]
        _g += [tgeom_(t) for t in r.tracks if t[0] in _hz and t[1] == _l] if False else [LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2) for t in r.tracks if t[0] in _hz and t[1] == _l and (t[2], t[3]) != (t[4], t[5])]
        if _g:
            _u = _uu(_g).buffer(_d + 0.08); _w = r.window(_u); AVOID[_l, _w[0]:_w[1], _w[2]:_w[3]][r.mask(_u, _w)] = 255
    print('NOTE keep-out round the Hi-Z node: %.2f mm, %d cells' % (_d, int((AVOID == 255).sum())))


def search(net, sa, sb, relaxed, closed=None):
    w = WIDTH.get(net, 0.15)
    if AVOID is not None:
        closed = AVOID if closed is None else np.maximum(closed, AVOID)
    r.relaxed = relaxed
    try:
        for margin in (2.0, 5.0, 12.0, 40.0):
            m = int(margin / RT.RES)
            ys = [c[1] for c in sa + sb]; xs = [c[2] for c in sa + sb]
            win = (max(0, min(ys) - m), min(RT.H, max(ys) + m + 1), max(0, min(xs) - m), min(RT.W, max(xs) + m + 1))
            target = np.zeros((2, RT.H, RT.W), np.uint8)
            a = np.array(sb); target[a[:, 0], a[:, 1], a[:, 2]] = 1
            for ww in ([0.3, 0.2] if net in RT.PLANE else [w, 0.15] if w > 0.15 else [0.15]):      # a supply stub that had to be moved stays >= 0.2 mm
                path = r.search(net, sa, target, win, ww, -1.0 if net in NOVIA else RT.VIA_COST, [1.0, 1.0], costmap=closed)
                if path: return path, ww
    finally:
        r.relaxed = False
    return None, None


def cut_victims(net, nt, nv):
    """foreign unprotected copper closer than the clearance to the copper added for `net`: tracks are cut back to the part that
    keeps the clearance (the rest of the segment stays), vias are removed; returns the nets concerned"""
    from shapely.ops import unary_union
    raw = [tgeom(t) for t in r.tracks[nt:] if t[0] == net] + [Point(v[1], v[2]).buffer(v[3] / 2) for v in r.vias[nv:] if v[0] == net]
    if not raw: return set()
    raw = unary_union(raw); u = raw.buffer(RT.CLR + 0.012)
    hole = unary_union([Point(v[1], v[2]).buffer(v[4] / 2 + 0.25 + 0.15) for v in r.vias[nv:] if v[0] == net] or [Point(0, 0)])
    out = set(); kt, kv = [], []
    for i, t in enumerate(r.tracks):
        if i < nt and t[0] != net and t[0] not in r.protected and tgeom(t).intersects(u):
            out.add(t[0])
            if (t[2], t[3]) != (t[4], t[5]):
                rest = LineString([(t[2], t[3]), (t[4], t[5])]).difference(raw.buffer(RT.CLR + t[6] / 2 + 0.06))
                for g in (list(rest.geoms) if hasattr(rest, 'geoms') else [rest]):
                    if g.geom_type == 'LineString' and g.length > 0.08:
                        (xa, ya), (xb, yb) = g.coords[0], g.coords[-1]
                        kt.append((t[0], t[1], round(xa, 4), round(ya, 4), round(xb, 4), round(yb, 4), t[6]))
        else: kt.append(t)
    for i, v in enumerate(r.vias):
        if i < nv and v[0] != net and v[0] not in r.protected and (Point(v[1], v[2]).buffer(v[3] / 2).intersects(u) or Point(v[1], v[2]).intersects(hole)): out.add(v[0])
        else: kv.append(v)
    # keep the new copper at the end of the lists (the callers slice by position)
    r.tracks = kt
    r.vias = kv
    return out


def close_nets(closed, which):
    if not which: return
    for t in r.tracks:
        if t[0] in which:
            g = tgeom(t).buffer(RT.CLR + 0.11); win = r.window(g); m = r.mask(g, win); closed[t[1], win[0]:win[1], win[2]:win[3]][m] = 255
    for v in r.vias:
        if v[0] in which:
            g = Point(v[1], v[2]).buffer(v[3] / 2 + RT.CLR + 0.11); win = r.window(g); m = r.mask(g, win); closed[:, win[0]:win[1], win[2]:win[3]][:, m] = 255


LOG = []
def join(net, depth, tabu):
    """make the net one piece; True / False.  On False the caller restores the copper."""
    for _ in range(40):
        cl = [c for c in clusters(net) if useful(c)]
        if len(cl) <= 1: return True
        sa = cl[0][0]; sb = [c for k in cl[1:] for c in k[0]]
        path, w = search(net, sa, sb, False)
        if path:
            r.commit(net, path, w); continue
        if depth >= DEPTH: return False
        ok = False; shut = set(tabu) - {net}
        bak = (r.hard, r.hard_nohole, set(r.protected))
        try:
            for attempt in range(TRIES):
                # the nets this repair is being done for, and the victims that could not be re-laid, become fixed obstacles
                r.hard, r.hard_nohole = bak[0].copy(), bak[1].copy(); r.protected = bak[2] | shut
                for t in r.tracks:
                    if t[0] in shut: r.stamp_track(t)
                for v in r.vias:
                    if v[0] in shut: r.stamp_via(v)
                r.rebuild()
                path, w = search(net, sa, sb, True)
                if not path: break
                st = (list(r.tracks), list(r.vias))
                r.commit(net, path, w)
                vic = cut_victims(net, len(st[0]), len(st[1]))
                r.rebuild()
                failed = None
                for v in sorted(vic):
                    if not join(v, depth + 1, tabu | {net} | vic):
                        failed = v; break
                if failed is None:
                    LOG.append('%s%s: cut %s' % ('  ' * depth, net, sorted(vic))); ok = True; break
                r.tracks, r.vias = st
                shut.add(failed)
                LOG.append('%s%s: try %d failed on %s' % ('  ' * depth, net, attempt, failed))
        finally:
            r.hard, r.hard_nohole, r.protected = bak
            r.rebuild()
        if not ok: return False
    return False


res = {}
for net in nets:
    st = (list(r.tracks), list(r.vias)); l0 = len(LOG)
    ok = join(net, 0, {net})
    if not ok:
        r.tracks, r.vias = st; r.rebuild()
    res[net] = ok
    print('NOTE %s: %s' % (net, 'joined' if ok else 'FAILED'), '|', ' ; '.join(LOG[l0:])[:1500], flush=True)
if not os.environ.get('RR_NOTAILS'):      # attempt 5: RR_NOTAILS=1 leaves the pad-centre tails away (they are added for EVERY net of the board)
    r.tracks += route2tails.tails(r, r.tracks)
r.write()
pcbnew.SaveBoard(dst, board)
import project
project.main(dst[:-10]); project.stackup(dst[:-10])
print('OK saved', res); sys.stdout.flush(); os._exit(0)
