#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - cluster placement (PCB attempt 2).

Order: (0) panel parts and ICs pinned in plan.py; (1) the pinned small parts of plan.STICK at the pin they serve, top side;
(2) supply decoupling capacitors at the supply pin of their IC, same side as the IC; (3) transistors, diodes, test pads and
other top-only parts by connection length inside their block region; (4) the remaining chip resistors/capacitors, top side
if a place next to their pins is free, otherwise bottom side under their circuit.
Main board: bottom side carries chip passives only.  Front board: all SMD parts on the rear face, panel side = pots,
toggles, LEDs, FFC connector.
Writes <out>.json (+ .png) and prints the placement metrics.   place2.py [out_stem] [bottom_penalty_mm]
"""
import json, math, sys
import numpy as np
import pcbnew
import config as cfg, plan, fplib, netlist

OUTSTEM = sys.argv[1] if len(sys.argv) > 1 else cfg.OUT + '/v2/placement'
BOT_PEN = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
RES = 0.05
X0, Y0 = 38.0, 22.0
W, H = int(120 / RES), int(128 / RES)
STEP = 4
GAP = 0.25                      # half of the minimum courtyard gap -> 0.5 mm between parts: room for one track and vias beside pads
EXTRA_GAP = {'U605': 2.2, 'U603': 1.0, 'U604': 1.0, 'U401': 0.8, 'U706': 1.5, 'U606': 0.5, 'U101': 0.3, 'U705': 1.0, 'U704': 0.7, 'U702': 0.4, 'U703': 0.4, 'J302': 0.8, 'J301': 0.6}
CLEAR_BELOW = {'U605': 1.5, 'U603': 0.3, 'U604': 0.3, 'U401': 1.0, 'U706': 0.8, 'U101': 1.5, 'U705': 0.5}
RAILS = set(cfg.RAILS) | {'GND'}
CRIT = {'/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', 'GAIN_INV', '/power/BOOST_SW', '/power/PUMP_X', '/supervisor/D_PWR', '/supervisor/D_MON',
        '/usb_audio/ADC_XI', '/usb_audio/ADC_XO', '/usb_audio/XIN', '/usb_audio/XTAL_O', '/power/ILIM', '/power/BOOST_FB', '/power/BOOST_COMP'}

comps, nets = netlist.load(cfg.NETLIST)
blocks = json.load(open(cfg.BLOCKS))
pn = {(r, p): n for n, nodes in nets.items() for r, p, f in nodes}
block_of = {r: i for i, b in enumerate(blocks) for r in b['refs']}
_g, _scratch, _keep = {}, pcbnew.BOARD(), []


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
        bx = [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())]
        for p in fp.Pads():          # some library courtyards are smaller than the pads (FFC connector): the box always contains every pad
            q = p.GetBoundingBox()
            bx = [min(bx[0], mm(q.GetLeft()) - 0.1), min(bx[1], mm(q.GetTop()) - 0.1), max(bx[2], mm(q.GetRight()) + 0.1), max(bx[3], mm(q.GetBottom()) + 0.1)]
        _g[k] = dict(bbox=tuple(bx), pads=pads, th=th)
    return _g[k]


def cx(x): return int(round((x - X0) / RES))
def cy_(y): return int(round((y - Y0) / RES))


def rect_mask(rects, shrink=0.0):
    m = np.zeros((H, W), bool)
    for (a, b, c, d) in rects:
        m[max(0, cy_(b + shrink)):cy_(d - shrink), max(0, cx(a + shrink)):cx(c - shrink)] = True
    return m


main_k, front_k = [cfg.main_rect_k()], cfg.front_rects_k()
board_mask = {'main': rect_mask(main_k, 0.7), 'front': rect_mask(front_k, 0.6)}
blocked = {'F': np.zeros((H, W), bool), 'B': np.zeros((H, W), bool)}


def block_rect(side, a, b, c, d):
    blocked[side][max(0, cy_(b)):max(0, cy_(d)) + 1, max(0, cx(a)):max(0, cx(c)) + 1] = True


def mrect(r):       # enclosure rect -> KiCad rect
    a, b, c, d = r
    x0, y1 = cfg.mk(a, b); x1, y0 = cfg.mk(c, d)
    return (x0, y0, x1, y1)


def frect(r):
    a, b, c, d = r
    x0, y1 = cfg.fk(a, b); x1, y0 = cfg.fk(c, d)
    return (x0, y0, x1, y1)


for r in plan.KEEPOUT_TOP_MAIN:
    block_rect('F', *mrect(r))
for (X, Y) in cfg.MOUNT_HOLES:
    x, y = cfg.mk(X, Y)
    block_rect('F', x - 3.4, y - 3.4, x + 3.4, y + 3.4); block_rect('B', x - 4.0, y - 4.0, x + 4.0, y + 4.0)
for (X, Y) in cfg.FIDUCIALS:
    x, y = cfg.mk(X, Y)
    for s_ in 'FB':
        block_rect(s_, x - 1.7, y - 1.7, x + 1.7, y + 1.7)
for X in cfg.BRIDGES_X:
    x, y = cfg.mk(X, cfg.MY0)
    for s in 'FB':
        block_rect(s, x - 3.5, y - 2.5, x + 3.5, y + 5.5)
# USB pair corridor on the top side (centre line in plan.USB_PATH), 1.2 mm each side
for (a, b), (c, d) in zip(plan.USB_PATH, plan.USB_PATH[1:]):
    n = int(max(abs(c - a), abs(d - b)) / 0.4) + 1
    for i in range(n + 1):
        x, y = cfg.mk(a + (c - a) * i / n, b + (d - b) * i / n)
        block_rect('F', x - 1.1, y - 1.1, x + 1.1, y + 1.1)

placed, net_pts = {}, {}


def commit(ref, x, y, rot, side):
    c = comps[ref]
    g = G(c['fp'], side, rot)
    placed[ref] = (round(x, 4), round(y, 4), rot, side)
    gp = GAP + (0.2 if len(g['pads']) >= 8 else 0.0) + EXTRA_GAP.get(ref, 0.0)
    a, b, cc, d = g['bbox']
    block_rect(side, x + a - gp, y + b - gp, x + cc + gp, y + d + gp)
    if ref in CLEAR_BELOW:
        e = CLEAR_BELOW[ref]
        block_rect('B', x + a + 0.6 - e, y + b + 0.6 - e, x + cc - 0.6 + e, y + d - 0.6 + e)
    for (a, b, cc, d) in g['th']:
        for s in 'FB':
            block_rect(s, x + a - 0.6, y + b - 0.6, x + cc + 0.6, y + d + 0.6)
    for num, pts in g['pads'].items():
        n = pn.get((ref, num))
        if n and not n.startswith('unconnected'):
            for (px, py) in pts:
                net_pts.setdefault(n, []).append((x + px, y + py, ref, num))


_boxes = []
for ref, (bd, x, y, rot, side) in plan.FIXED.items():
    g = G(comps[ref]['fp'], side, rot)
    bx = (x + g['bbox'][0], y + g['bbox'][1], x + g['bbox'][2], y + g['bbox'][3], side, ref)
    for o in _boxes:
        if o[4] == side and min(bx[2], o[2]) - max(bx[0], o[0]) > 0.02 and min(bx[3], o[3]) - max(bx[1], o[1]) > 0.02:
            print('PINNED OVERLAP', ref, o[5], 'dx %.2f dy %.2f' % (min(bx[2], o[2]) - max(bx[0], o[0]), min(bx[3], o[3]) - max(bx[1], o[1])))
    _boxes.append(bx)
    commit(ref, x, y, rot, side)


def is_ic(ref):
    return ref[0] == 'U' or len(G(comps[ref]['fp'], 'F', 0)['pads']) >= 5


def regions(ref, side):
    c = comps[ref]
    title = blocks[block_of[ref]]['title']
    if c['fields']['Board'] == 'main':
        for k, (top, bot) in plan.REG.items():
            if title.startswith(k):
                return [mrect(r) for r in (top if side == 'F' else bot)]
    else:
        for k, rects in plan.REG_FRONT.items():
            if title.startswith(k):
                return [frect(r) for r in rects]
    raise KeyError(title)


def is_decoupling(ref):
    c = comps[ref]
    if ref[0] != 'C' or 'CP_Elec' in c['fp']:
        return None
    ns = [pn.get((ref, p)) for p in ('1', '2')]
    rails = [n for n in ns if n in RAILS and n != 'GND']
    return rails[0] if rails and all(n in RAILS for n in ns) else None


def pad_targets(ref):
    c = comps[ref]
    g0 = G(c['fp'], 'F', 0)
    out = {}
    st = plan.STICK.get(ref)
    if st and st[0] in placed:
        aref, apad, w = st
        mine = {num: pn.get((ref, num)) for num in g0['pads']}
        for num, n in mine.items():
            if not n:
                continue
            pts = [(x, y) for (x, y, r, p) in net_pts.get(n, []) if r == aref and (apad is None or p == apad)]
            if not pts and n not in RAILS:
                pts = [(x, y) for (x, y, r, p) in net_pts.get(n, []) if r == aref]
            if pts:
                out[num] = (w, np.array(pts))
        if out:
            return out
        ax, ay = placed[aref][:2]
        return {next(iter(g0['pads'])): (st[2], np.array([(ax, ay)]))}
    rail = is_decoupling(ref)
    for num in g0['pads']:
        n = pn.get((ref, num))
        if not n or n.startswith('unconnected'):
            continue
        if n in RAILS:
            if rail and n == rail:
                cands = [(x, y) for (x, y, r, p) in net_pts.get(n, []) if is_ic(r) and block_of.get(r) == block_of[ref]]
                if not cands:
                    cands = [(x, y) for (x, y, r, p) in net_pts.get(n, []) if is_ic(r) and comps[r]['sheet'] == c['sheet']]
                if cands:
                    used = decap_used.get(n, [])
                    free = [p for p in cands if p not in used] or cands        # one capacitor per supply pin first
                    out[num] = (6.0, np.array(free))
            continue
        pts = [(x, y) for (x, y, r, p) in net_pts.get(n, []) if r != ref]
        if pts:
            out[num] = ((4.0 if n in CRIT else 1.0) * (1.0 if len(nets[n]) <= 4 else 0.5), np.array(pts))
    return out


decap_used = {}


def integral(side):
    return np.pad(np.cumsum(np.cumsum(blocked[side].astype(np.int32), 0), 1), ((1, 0), (1, 0)))


_S = {}
def refresh(sides='FB'):
    for s in sides:
        _S[s] = integral(s)


def try_place(ref, side, rects, targets, anchor, side_pen, rots=(0, 90, 180, 270)):
    c = comps[ref]
    bd = c['fields']['Board']
    S = _S[side]
    best = None
    for rot in rots:
        g = G(c['fp'], side, rot)
        a, b, cc, d = g['bbox']
        ia, ib, ic, id_ = int(math.floor((a - GAP) / RES)), int(math.floor((b - GAP) / RES)), int(math.ceil((cc + GAP) / RES)), int(math.ceil((d + GAP) / RES))
        for (rx0, ry0, rx1, ry1) in rects:
            xs = np.arange(max(cx(rx0) - ia, 1), min(cx(rx1) - ic, W - 2), STEP)
            ys = np.arange(max(cy_(ry0) - ib, 1), min(cy_(ry1) - id_, H - 2), STEP)
            xs = xs[(xs + ic + 1 < W) & (xs + ia >= 0)]; ys = ys[(ys + id_ + 1 < H) & (ys + ib >= 0)]
            if len(xs) == 0 or len(ys) == 0:
                continue
            yy0, yy1, xx0, xx1 = ys + ib, ys + id_ + 1, xs + ia, xs + ic + 1
            cnt = S[np.ix_(yy1, xx1)] - S[np.ix_(yy0, xx1)] - S[np.ix_(yy1, xx0)] + S[np.ix_(yy0, xx0)]
            bm = board_mask[bd]
            ok = (cnt == 0) & bm[np.ix_(ys + ib, xs + ia)] & bm[np.ix_(ys + id_, xs + ic)] & bm[np.ix_(ys + ib, xs + ic)] & bm[np.ix_(ys + id_, xs + ia)]
            if not ok.any():
                continue
            X = X0 + xs * RES; Y = Y0 + ys * RES
            cost = np.zeros((len(ys), len(xs)))
            for num, (w, pts) in targets.items():
                px, py = g['pads'][num][0]
                dx = np.abs((X + px)[None, :, None] - pts[None, None, :, 0])
                dy = np.abs((Y + py)[:, None, None] - pts[None, None, :, 1])
                cost += w * (dx + dy).min(axis=2)
            cost += 0.04 * (np.abs(X - anchor[0])[None, :] + np.abs(Y - anchor[1])[:, None]) + side_pen
            cost[~ok] = 1e9
            i = np.unravel_index(np.argmin(cost), cost.shape)
            if cost[i] < 1e8 and (best is None or cost[i] < best[0]):
                best = (float(cost[i]), float(X[i[1]]), float(Y[i[0]]), rot)
    return best


def tier(ref):
    c = comps[ref]
    if ref in plan.STICK:
        return 1
    if is_decoupling(ref):
        return 2
    if not chip_passive(ref):
        return 3
    return 4


def chip_passive(ref):
    fp = comps[ref]['fp']
    return ref[0] in 'RCLF' and any(k in fp for k in ('R_0603', 'C_0603', 'C_0805', 'R_0805', 'L_0603', 'C_1206'))


def score(ref):
    g0 = G(comps[ref]['fp'], 'F', 0)
    s = 0
    for num in g0['pads']:
        n = pn.get((ref, num))
        if n and n not in RAILS and not n.startswith('unconnected') and any(r != ref for (_, _, r, _) in net_pts.get(n, [])):
            s += 2 if n in CRIT else 1
    return s


def stick_ready(ref):
    st = plan.STICK.get(ref)
    return st is None or st[0] in placed


todo = [r for r in comps if r not in placed]
area = {r: (lambda b: (b[2] - b[0]) * (b[3] - b[1]))(G(comps[r]['fp'], 'F', 0)['bbox']) for r in todo}
stats = {'F': 0, 'B': 0, 'spill': []}
while todo:
    refresh()
    todo.sort(key=lambda r: (tier(r) if stick_ready(r) else 9, -(plan.STICK[r][2] if r in plan.STICK else 0), -(score(r) * 10 + (5 if is_ic(r) else 0)), -area[r], r))
    ref = todo[0]
    c = comps[ref]
    bd = c['fields']['Board']
    t = tier(ref)
    targets = pad_targets(ref)
    small = chip_passive(ref) or any(k in c['fp'] for k in ('SOT-23', 'D_SOD-123')) and not is_ic(ref)
    pen = {1: 1.0, 2: 1.5, 3: 0.8, 4: BOT_PEN}[t]
    if bd == 'front':
        sides = ['B']
    elif (t == 1 and ref not in plan.ANY_SIDE) or not small:
        sides = ['F']
    else:
        sides = ['F', 'B']
    if targets:
        allp = np.vstack([p for (_, p) in targets.values()])
        ideal = (float(allp[:, 0].mean()), float(allp[:, 1].mean()))
    else:
        r0 = regions(ref, sides[0])[0]
        ideal = ((r0[0] + r0[2]) / 2, (r0[1] + r0[3]) / 2)
    section = main_k if bd == 'main' else front_k
    cands = []
    for side in sides:
        if t <= 2 and targets:           # pinned parts and decoupling: a window around the pin, the block region does not matter
            for rad in (4.0, 8.0, 16.0):
                rects = [(max(s[0], ideal[0] - rad), max(s[1], ideal[1] - rad), min(s[2], ideal[0] + rad), min(s[3], ideal[1] + rad)) for s in section]
                rects = [w for w in rects if w[2] - w[0] > 1 and w[3] - w[1] > 1]
                b = try_place(ref, side, rects, targets, ideal, (3.0 if (t == 1 and placed[plan.STICK[ref][0]][3] != side) else (pen if (side == 'B' and t != 1) else 0.0)))
                if b:
                    break
        else:
            b = try_place(ref, side, regions(ref, side), targets, ideal, pen if (side == 'B' and bd == 'main') else 0.0)
        if b:
            cands.append((side, b))
    if not cands:
        for side in sides:
            for grow in (4.0, 9.0, 200.0):
                rects = [(max(s[0], r[0] - grow), max(s[1], r[1] - grow), min(s[2], r[2] + grow), min(s[3], r[3] + grow)) for r in regions(ref, side) for s in section]
                rects = [w for w in rects if w[2] - w[0] > 1 and w[3] - w[1] > 1]
                b = try_place(ref, side, rects, targets, ideal, 0.0)
                if b:
                    break
            if b:
                cands.append((side, b)); break
        if not cands:
            raise SystemExit('no room for ' + ref)
        stats['spill'].append(ref)
    side, (cost, x, y, rot) = min(cands, key=lambda t_: t_[1][0])
    commit(ref, x, y, rot, side)
    rail = is_decoupling(ref)
    if rail and targets:
        for num, (w, pts) in targets.items():
            px, py = G(c['fp'], side, rot)['pads'][num][0]
            d = np.abs(pts[:, 0] - (x + px)) + np.abs(pts[:, 1] - (y + py))
            decap_used.setdefault(rail, []).append(tuple(pts[int(np.argmin(d))]))
    stats[side] += 1
    todo.remove(ref)

json.dump({r: list(v) for r, v in placed.items()}, open(OUTSTEM + '.json', 'w'), indent=0)

# ---------------------------------------------------------------- metrics
def hp(n):
    pts = net_pts.get(n, [])
    if len(pts) < 2: return 0.0
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))
sig = [n for n in net_pts if n not in RAILS]
tot = sum(hp(n) for n in sig)
side_cnt = {}
for r, v in placed.items():
    k = (comps[r]['fields']['Board'], v[3]); side_cnt[k] = side_cnt.get(k, 0) + 1
print('TP', [(r, round(v[0] - cfg.OX, 1), round(cfg.OY - v[1], 1)) for r, v in placed.items() if r[:2] == 'TP'])
print('placed', len(placed), 'sides', side_cnt, 'spill', stats['spill'])
print('signal-net half-perimeter total %.0f mm over %d nets; longest:' % (tot, len(sig)), sorted(((round(hp(n)), n.split('/')[-1]) for n in sig), reverse=True)[:12])
def dist(a, b):
    return math.hypot(placed[a][0] - placed[b][0], placed[a][1] - placed[b][1])
worst = sorted(((round(dist(r, st[0]), 1), r, st[0]) for r, st in plan.STICK.items()), reverse=True)
print('pinned parts, centre distance to anchor part (mm), worst 14:', worst[:14])
# pin density per 10 mm cell (main board, both sides)
dens = {}
for n, pts in net_pts.items():
    for (x, y, r, p) in pts:
        if comps[r]['fields']['Board'] == 'main':
            k = (int((x - cfg.OX) // 10), int((cfg.OY - y) // 10)); dens[k] = dens.get(k, 0) + 1
print('pads per 10x10 mm cell, top 8 (X0, Y0, pads):', sorted(((v, k[0] * 10, k[1] * 10) for k, v in dens.items()), reverse=True)[:8])
json.dump(dict(sides={'%s/%s' % k: v for k, v in side_cnt.items()}, hpwl=tot, stick=worst), open(OUTSTEM + '_metrics.json', 'w'), indent=1)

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
        g = G(comps[ref]['fp'], s, rot)
        if s != side and not g['th']:
            continue
        a, b, c2, d = g['bbox']
        ax.add_patch(Rectangle((x + a, y + b), c2 - a, d - b, fc=cols[block_of[ref] % 20], ec='k', lw=0.3, alpha=0.75 if s == side else 0.15))
        if (c2 - a) * (d - b) > 12 or ref[0] in 'UQ':
            ax.text(x + (a + c2) / 2, y + (b + d) / 2, ref, fontsize=4, ha='center', va='center')
    ax.set_xlim(38, 156); ax.set_ylim(148, 22); ax.set_aspect('equal'); ax.set_title('top' if side == 'F' else 'bottom (seen through the board)')
plt.tight_layout(); plt.savefig(OUTSTEM + '.png', dpi=100)
