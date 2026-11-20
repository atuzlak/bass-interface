#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - component placement (PCB phase).

Panel parts, ICs and tall parts are pinned in config.py (the floor plan).  The remaining parts (mostly chip passives and
SOT-23) are put down one after the other, most-connected first, each at the free spot inside its block's region that
minimises the length of its signal connections; supply decoupling capacitors are pulled to the supply pin they serve.
Chip passives that find no good spot on the top side go to the bottom side under their circuit.

Writes out/pcb/placement.json and out/pcb/placement.png.
"""
import json, math, sys
import numpy as np
import pcbnew
import config as cfg, fplib, netlist

RES = 0.05
X0, Y0 = 38.0, 28.0
W, H = int(120 / RES), int(122 / RES)
STEP = 5                       # candidate pitch in cells (0.25 mm)
GAP = {'F': 0.3, 'B': 0.3}     # half of the minimum gap between courtyards
EXTRA_GAP = {'U605': 4.0, 'U603': 1.6, 'U604': 1.6, 'U401': 2.0, 'U706': 1.6, 'U606': 0.8, 'U101': 0.8, 'U705': 0.8, 'J302': 1.6, 'J301': 0.4}   # escape room around fine-pitch parts
CLEAR_BELOW = {'U605': 3.5, 'U603': 1.0, 'U604': 1.0, 'U401': 1.5, 'U706': 1.0}   # no bottom-side parts under these (vias of the escape routing land there)
PASSIVE = ('R_0603', 'C_0603', 'C_0805', 'R_0805', 'L_0603', 'C_1206', 'D_SOD-123')

comps, nets = netlist.load(cfg.NETLIST)
blocks = json.load(open(cfg.BLOCKS))
pn = {}
for n, nodes in nets.items():
    for r, p, f in nodes:
        pn[(r, p)] = n
block_of = {}
for i, b in enumerate(blocks):
    for r in b['refs']:
        block_of[r] = i

_g = {}
_scratch = pcbnew.BOARD()
_keep = []
def G(fpid, side, rot):
    k = (fpid, side, rot)
    if k not in _g:
        fp = fplib.load(fpid)
        _scratch.Add(fp); _keep.append(fp)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        if side == 'B':
            fp.Flip(pcbnew.VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        cy = fp.GetCourtyard(pcbnew.F_CrtYd if side == 'F' else pcbnew.B_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        mm = pcbnew.ToMM
        pads, th = {}, []
        for p in fp.Pads():
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            if p.GetNumber():
                pads.setdefault(p.GetNumber(), []).append((x, y))
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                bbp = p.GetBoundingBox()
                th.append((mm(bbp.GetLeft()), mm(bbp.GetTop()), mm(bbp.GetRight()), mm(bbp.GetBottom())))
        _g[k] = dict(bbox=(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), pads=pads, th=th)
    return _g[k]


def cx(x): return int(round((x - X0) / RES))
def cy_(y): return int(round((y - Y0) / RES))


def rect_mask(rects, shrink=0.0):
    m = np.zeros((H, W), bool)
    for (a, b, c, d) in rects:
        m[max(0, cy_(b + shrink)):cy_(d - shrink), max(0, cx(a + shrink)):cx(c - shrink)] = True
    return m


main_k = [cfg.main_rect_k()]
front_k = cfg.front_rects_k()
board_mask = {'main': rect_mask(main_k, 0.7), 'front': rect_mask(front_k, 0.6)}
# front board: the two inner corners of the outline need no extra care (rect union shrunk per rect is conservative enough)
blocked = {'F': np.zeros((H, W), bool), 'B': np.zeros((H, W), bool)}


def block_rect(side, a, b, c, d):
    blocked[side][max(0, cy_(b)):max(0, cy_(d)) + 1, max(0, cx(a)):max(0, cx(c)) + 1] = True


for (a, b, c, d) in cfg.KEEPOUT_TOP_MAIN:
    x0, y1 = cfg.mk(a, b); x1, y0 = cfg.mk(c, d)
    block_rect('F', x0, y0, x1, y1)
for (X, Y) in cfg.MOUNT_HOLES:
    x, y = cfg.mk(X, Y)
    block_rect('F', x - 3.4, y - 3.4, x + 3.4, y + 3.4)
    block_rect('B', x - 4.0, y - 4.0, x + 4.0, y + 4.0)
for (X, Y) in cfg.FIDUCIALS:
    x, y = cfg.mk(X, Y)
    for s_ in 'FB':
        block_rect(s_, x - 1.7, y - 1.7, x + 1.7, y + 1.7)
for X in cfg.BRIDGES_X:        # keep parts away from the break-off bridges on both boards
    x, y = cfg.mk(X, cfg.MY0)
    for s in 'FB':
        block_rect(s, x - 3.5, y - 2.5, x + 3.5, y + 5.5)

placed = {}        # ref -> (x, y, rot, side)
net_pts = {}       # net -> list of (x, y, ref)


def commit(ref, x, y, rot, side):
    c = comps[ref]
    g = G(c['fp'], side, rot)
    placed[ref] = (round(x, 4), round(y, 4), rot, side)
    gp = GAP[side] + (0.25 if len(g['pads']) >= 8 else 0.0) + EXTRA_GAP.get(ref, 0.0)
    a, b, cc, d = g['bbox']
    block_rect(side, x + a - gp, y + b - gp, x + cc + gp, y + d + gp)
    if ref in CLEAR_BELOW:
        e = CLEAR_BELOW[ref]
        block_rect('B', x + a - e, y + b - e, x + cc + e, y + d + e)
    for (a, b, cc, d) in g['th']:
        for s in 'FB':
            block_rect(s, x + a - 0.5, y + b - 0.5, x + cc + 0.5, y + d + 0.5)
    for num, pts in g['pads'].items():
        n = pn.get((ref, num))
        if n and not n.startswith('unconnected'):
            for (px, py) in pts:
                net_pts.setdefault(n, []).append((x + px, y + py, ref))


for ref, (bd, x, y, rot, side) in cfg.FIXED.items():
    commit(ref, x, y, rot, side)

PLANE = {'GND', '+5V', '+3V3', '+3V3A', '+10V', '-10V', '+10V_F', '-10V_F', '+5V_F'}     # all rails: no pull between parts
CRIT = set(cfg.CRITICAL)


def is_ic(ref):
    return ref[0] == 'U' or len(G(comps[ref]['fp'], 'F', 0)['pads']) >= 5


def regions(ref):
    c = comps[ref]
    title = blocks[block_of[ref]]['title']
    bd = c['fields']['Board']
    table = cfg.REGIONS_MAIN if bd == 'main' else cfg.REGIONS_FRONT
    for k, rects in table.items():
        if title.startswith(k):
            if bd == 'main':
                return [(*cfg.mk(a, d), *cfg.mk(c2, b)) for (a, b, c2, d) in rects]
            return [(*cfg.fk(a, d), *cfg.fk(c2, b)) for (a, b, c2, d) in rects]
    raise KeyError(title)


def pad_targets(ref):
    """per pad number: (weight, array of target points)"""
    c = comps[ref]
    g0 = G(c['fp'], 'F', 0)
    out = {}
    padnets = {num: pn.get((ref, num)) for num in g0['pads']}
    two = len(g0['pads']) == 2
    for num, n in padnets.items():
        if not n or n.startswith('unconnected'):
            continue
        if n in PLANE:
            if two and n != 'GND' and ref[0] == 'C':
                # decoupling: nearest supply pin of an IC on this rail, same block first, then same sheet
                cands = [(x, y) for (x, y, r) in net_pts.get(n, []) if is_ic(r) and block_of.get(r) == block_of[ref]]
                if not cands:
                    cands = [(x, y) for (x, y, r) in net_pts.get(n, []) if is_ic(r) and comps[r]['sheet'] == c['sheet']]
                if cands:
                    out[num] = (2.5, np.array(cands))
            continue
        pts = [(x, y) for (x, y, r) in net_pts.get(n, []) if r != ref]
        stick = cfg.STICK_TO.get(ref)
        if stick:
            sp = [(x, y) for (x, y, r) in net_pts.get(n, []) if r == stick]
            if sp:
                out[num] = (8.0, np.array(sp))
            continue
        if pts:
            out[num] = (4.0 if n in CRIT else 1.0, np.array(pts))
    return out


def integral(side):
    return np.pad(np.cumsum(np.cumsum(blocked[side].astype(np.int32), 0), 1), ((1, 0), (1, 0)))


_S = {}
def refresh():
    for s in 'FB':
        _S[s] = integral(s)


def try_place(ref, side, rects, targets, anchor, side_pen):
    """best (cost, x, y, rot) on this side inside rects (KiCad coordinates)"""
    c = comps[ref]
    bd = c['fields']['Board']
    S = _S[side]
    best = None
    gp = GAP[side]
    for rot in (0, 90, 180, 270):
        g = G(c['fp'], side, rot)
        a, b, cc, d = g['bbox']
        ia, ib, ic, id_ = int(math.floor((a - gp) / RES)), int(math.floor((b - gp) / RES)), int(math.ceil((cc + gp) / RES)), int(math.ceil((d + gp) / RES))
        for (rx0, ry0, rx1, ry1) in rects:
            xs = np.arange(max(cx(rx0) - ia, 1), min(cx(rx1) - ic, W - 2), STEP)
            ys = np.arange(max(cy_(ry0) - ib, 1), min(cy_(ry1) - id_, H - 2), STEP)
            if len(xs) == 0 or len(ys) == 0:
                continue
            xs = xs - xs[0] % STEP + (STEP if xs[0] % STEP else 0)
            ys = ys - ys[0] % STEP + (STEP if ys[0] % STEP else 0)
            xs = xs[(xs + ic + 1 < W) & (xs + ia >= 0)]; ys = ys[(ys + id_ + 1 < H) & (ys + ib >= 0)]
            if len(xs) == 0 or len(ys) == 0:
                continue
            yy0, yy1, xx0, xx1 = ys + ib, ys + id_ + 1, xs + ia, xs + ic + 1
            cnt = S[np.ix_(yy1, xx1)] - S[np.ix_(yy0, xx1)] - S[np.ix_(yy1, xx0)] + S[np.ix_(yy0, xx0)]
            # the whole courtyard must be on the board section
            bm = board_mask[bd]
            ok = (cnt == 0) & bm[np.ix_(ys + ib, xs + ia)] & bm[np.ix_(ys + id_, xs + ic)] & bm[np.ix_(ys + ib, xs + ic)] & bm[np.ix_(ys + id_, xs + ia)]
            if not ok.any():
                continue
            X = X0 + xs * RES; Y = Y0 + ys * RES
            cost = np.zeros((len(ys), len(xs)))
            for num, (w, pts) in targets.items():
                for (px, py) in g['pads'][num][:1]:
                    dx = np.abs((X + px)[None, :, None] - pts[None, None, :, 0])
                    dy = np.abs((Y + py)[:, None, None] - pts[None, None, :, 1])
                    cost += w * (dx + dy).min(axis=2)
            cost += 0.04 * (np.abs(X - anchor[0])[None, :] + np.abs(Y - anchor[1])[:, None]) + side_pen
            cost[~ok] = 1e9
            i = np.unravel_index(np.argmin(cost), cost.shape)
            if cost[i] < 1e8 and (best is None or cost[i] < best[0]):
                best = (float(cost[i]), float(X[i[1]]), float(Y[i[0]]), rot)
    return best


def score(ref):
    c = comps[ref]
    g0 = G(c['fp'], 'F', 0)
    s = 0
    for num in g0['pads']:
        n = pn.get((ref, num))
        if n and n not in PLANE and not n.startswith('unconnected') and any(r != ref for (_, _, r) in net_pts.get(n, [])):
            s += 2 if n in CRIT else 1
    return s


todo = [r for r in comps if r not in placed]
area = {r: (lambda b: (b[2] - b[0]) * (b[3] - b[1]))(G(comps[r]['fp'], 'F', 0)['bbox']) for r in todo}
stats = {'F': 0, 'B': 0, 'spill': []}
while todo:
    refresh()
    # most connected first; ICs before passives at equal score; parts without any placed neighbour wait
    todo.sort(key=lambda r: (-(score(r) * 10 + (5 if is_ic(r) else 0)), -area[r], r))
    batch = todo[:1]
    ref = batch[0]
    c = comps[ref]
    bd = c['fields']['Board']
    rects = regions(ref)
    anchor = (sum((r[0] + r[2]) / 2 for r in rects[:1]), sum((r[1] + r[3]) / 2 for r in rects[:1]))
    targets = pad_targets(ref)
    if targets:
        allp = np.vstack([p for (_, p) in targets.values()])
        ideal = (float(allp[:, 0].mean()), float(allp[:, 1].mean()))
        anchor = ideal
    else:
        ideal = anchor
    section = main_k if bd == 'main' else front_k
    best = try_place(ref, 'F', rects, targets, anchor, 0.0)
    cands = [('F', best)] if best else []
    # bottom side allowed for every SMD part that is not pinned, except test pads, LEDs, electrolytics and crystals
    passive = (not G(c['fp'], 'F', 0)['th']) and not any(k in c['fp'] for k in ('TestPoint', 'LED', 'CP_Elec', 'Crystal'))
    if passive:
        win = [(max(s[0], ideal[0] - 14), max(s[1], ideal[1] - 14), min(s[2], ideal[0] + 14), min(s[3], ideal[1] + 14)) for s in section]
        win = [w for w in win if w[2] - w[0] > 2 and w[3] - w[1] > 2]
        bb = try_place(ref, 'B', win, targets, anchor, 2.5 if bd == 'main' else 0.5)
        if bb:
            cands.append(('B', bb))
    if not cands:      # last resort: anywhere on the section, top side
        best = try_place(ref, 'F', section, targets, anchor, 0.0)
        if best is None:
            raise SystemExit('no room for ' + ref)
        cands = [('F', best)]
        stats['spill'].append(ref)
    side, (cost, x, y, rot) = min(cands, key=lambda t: t[1][0])
    commit(ref, x, y, rot, side)
    stats[side] += 1
    todo.remove(ref)

json.dump({r: list(v) for r, v in placed.items()}, open(cfg.OUT + '/placement.json', 'w'), indent=0)
print('placed', len(placed), 'auto top', stats['F'], 'auto bottom', stats['B'], 'outside their region', stats['spill'])

# ---- preview
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
fig, axs = plt.subplots(1, 2, figsize=(26, 14))
cols = plt.cm.tab20(np.linspace(0, 1, 20))
for ax, side in zip(axs, 'FB'):
    for (a, b, c2, d) in main_k + front_k:
        ax.add_patch(Rectangle((a, b), c2 - a, d - b, fill=False, ec='k'))
    for ref, (x, y, rot, s) in placed.items():
        if s != side and not G(comps[ref]['fp'], s, rot)['th']:
            continue
        g = G(comps[ref]['fp'], s, rot)
        a, b, c2, d = g['bbox']
        ax.add_patch(Rectangle((x + a, y + b), c2 - a, d - b, fc=cols[block_of[ref] % 20], ec='k', lw=0.3, alpha=0.75 if s == side else 0.15))
        if (c2 - a) * (d - b) > 12 or ref[0] in 'UQ':
            ax.text(x + (a + c2) / 2, y + (b + d) / 2, ref, fontsize=4, ha='center', va='center')
    ax.set_xlim(38, 156); ax.set_ylim(148, 28); ax.set_aspect('equal'); ax.set_title('top' if side == 'F' else 'bottom (seen through the board)')
plt.tight_layout(); plt.savefig(cfg.OUT + '/placement.png', dpi=110)
