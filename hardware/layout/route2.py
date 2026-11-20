#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - scripted routing, PCB attempt 2.     route2.py <unrouted.kicad_pcb> <out.kicad_pcb>

Stages (plan.py holds the lists):
 1. USB D+/D-: drawn as geometry, not searched: 0.25 mm / 0.15 mm gap on F.Cu along plan.USB_PATH, no via.
 2. critical nets (plan.CRIT_NETS): Hi-Z input, switch node, raw rails, headphone outputs, crystals, I2S clocks ...
 3. guard trace on BUF_OUT around the IN_HIZ copper.
 4. supply pins: stub + via into the In2.Cu territory of the rail (plan.TERR_*), ground pins: stub + via to In1.Cu.
 5. analog audio nets, shortest first.
Everything else (digital, supervisor logic) and what stage 5 could not close is left for Freerouting (fr2.py).
"""
import json, sys, math, os
import numpy as np
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import config as cfg, plan, netlist
cfg.TERRITORY_MAIN = plan.TERR_MAIN
cfg.TERRITORY_FRONT = plan.TERR_FRONT
cfg.PLANE_NETS = ['GND'] + cfg.RAILS
import route as RT
RT.PLANE = set(cfg.PLANE_NETS)
RT.WIDTH = {n: w for n, w, _ in plan.CRIT_NETS}
RT.WIDTH.update(plan.ANALOG_WIDTH)
RT.FANOUT_W = 0.3

src, dst = sys.argv[1], sys.argv[2]
board = pcbnew.LoadBoard(src)
r = RT.R(board)
r.protected = set(cfg.PLANE_NETS) | set(plan.USB_NETS) | {n for n, _, _ in plan.CRIT_NETS}
E_ = lambda X, Y: cfg.mk(X, Y)
padpos = {(ref, num): pos for net, lst in r.pads.items() for (ref, num, layers, poly, pos) in lst}
padpoly = {(ref, num): poly for net, lst in r.pads.items() for (ref, num, layers, poly, pos) in lst}


def seg(net, pts, w, layer=0):
    for a, b in zip(pts, pts[1:]):
        t = (net, layer, round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4), w)
        r.tracks.append(t); r.stamp_track(t)


# ---------------------------------------------------------------- 1. USB pair
def usb():
    P = lambda k: padpos[k]
    PW, GAP = 0.25, 0.15
    off = (PW + GAP) / 2 + 0.001          # 0.152 mm gap: the mitred corners stay above the 0.15 mm clearance after rounding
    cl = LineString([E_(*p) for p in plan.USB_PATH[1:]])          # from the point in front of U701 to the series resistors
    # travelling from the connector to the MCU, D+ is on the west side at the start (KiCad: smaller x)
    a = cl.offset_curve(off, join_style=2, mitre_limit=2.0); b = cl.offset_curve(-off, join_style=2, mitre_limit=2.0)
    ca, cb = list(a.coords), list(b.coords)
    if ca[0][0] > cb[0][0]:
        ca, cb = cb, ca
    dp, dm = ca, cb                                                   # dp starts west
    # connector side: B6 -> U701.6, B7 -> U701.4 straight; A6-B6 link behind the pads, A7-B7 link in front of them
    j = {k: P(('J701', k)) for k in ('A6', 'A7', 'B6', 'B7')}
    u = {k: P(('U701', k)) for k in '1346'}
    yf = j['A6'][1] + 1.05          # in front of the pad row (KiCad y grows to the front)
    yr = j['A6'][1] - 1.05          # behind the pad row, under the receptacle body
    seg('USB_DP', [j['B6'], (j['B6'][0], yf + 0.3), (u['6'][0], u['6'][1] - 0.9), u['6']], 0.2)
    seg('USB_DM', [j['B7'], (j['B7'][0], yf + 0.3), (u['4'][0], u['4'][1] - 0.9), u['4']], 0.2)
    seg('USB_DP', [j['A6'], (j['A6'][0], yr), (j['B6'][0], yr), j['B6']], 0.2)
    seg('USB_DM', [j['A7'], (j['A7'][0], yf), (j['B7'][0], yf)], 0.2)
    # through the ESD part: pins 6 -> 1 and 4 -> 3 under the body, then converge into the pair
    seg('USB_DP', [u['6'], u['1'], (u['1'][0], u['1'][1] + 0.7), dp[0]], PW)
    seg('USB_DM', [u['4'], u['3'], (u['3'][0], u['3'][1] + 0.7), dm[0]], PW)
    seg('USB_DP', dp, PW); seg('USB_DM', dm, PW)
    rp, rm = P(('R631', '2')), P(('R632', '2'))
    seg('USB_DP', [dp[-1], (rp[0], dp[-1][1]), rp], PW)
    seg('USB_DM', [dm[-1], (rm[0], dm[-1][1]), rm], PW)
    # MCU side: 1.8 mm from the resistor pads to pins 47 / 46
    for net, rr, pin in (('/usb_audio/MCU_DP', 'R631', '47'), ('/usb_audio/MCU_DM', 'R632', '46')):
        a_, b_ = P((rr, '1')), P(('U605', pin))
        seg(net, [a_, (a_[0], a_[1] + 0.5), (b_[0], b_[1] - 0.85), b_], 0.2)
    la = sum(math.dist(p, q) for p, q in zip(dp, dp[1:])); lb = sum(math.dist(p, q) for p, q in zip(dm, dm[1:]))
    return dict(coupled_len_dp=round(la, 2), coupled_len_dm=round(lb, 2), width=PW, gap=GAP)


rep = {'usb': usb()}

# ---------------------------------------------------------------- thermal pads: vias inside the exposed pad (RP2040: GND)
for (ref, num, layers, poly, pos) in r.pads.get('GND', []):
    if ref == 'U605' and poly.area > 6:
        for dx, dy in ((-0.9, -0.9), (0.9, -0.9), (-0.9, 0.9), (0.9, 0.9)):
            r.add_via('GND', pos[0] + dx, pos[1] + dy)

# ---------------------------------------------------------------- 2a. Hi-Z node first
for net, w, top in plan.CRIT_NETS[:3]:
    r.route_net(net, via_cost=RT.VIA_COST * 40, layer_mul=(1.0, 3.0))
# ---------------------------------------------------------------- 2b. escape stubs of the fine-pitch ICs
# every signal pin of these parts gets a straight 0.5 mm stub outwards before any supply stub or via is placed, so that no
# supply fan-out can close a signal pin in (seen in the first runs: UART_TX, QSPI_SCLK, LDO feedback pins)
stub_nets = set()
for fp in board.GetFootprints():
    if fp.GetReference() not in plan.ESCAPE_PARTS:
        continue
    cxp, cyp = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
    for (net, lst) in r.pads.items():
        if net in cfg.PLANE_NETS or net.startswith('unconnected') or len(lst) < 2 or net in plan.USB_NETS:
            continue
        for (ref, num, layers, poly, pos) in lst:
            if ref != fp.GetReference() or len(layers) != 1 or poly.area > 1.2 or (ref, num) in (('U605', '45'), ('U605', '48')):     # next to the USB pins: the pair fans out over them
                continue
            minx, miny, maxx, maxy = poly.bounds
            wx, wy = maxx - minx, maxy - miny
            if wx >= wy:
                d = (1.0 if pos[0] > cxp else -1.0, 0.0); half = wx / 2
            else:
                d = (0.0, 1.0 if pos[1] > cyp else -1.0); half = wy / 2
            end = (pos[0] + d[0] * (half + 0.5), pos[1] + d[1] * (half + 0.5))
            seg(net, [pos, end], min(0.2, wx, wy), layers[0])
            stub_nets.add(net)
rep['stub_nets'] = sorted(stub_nets)
MODE = sys.argv[3] if len(sys.argv) > 3 else 'full'
if MODE != 'minimal':
    for net in plan.EARLY_NETS:
        n0 = len(r.fail)
        r.route_net(net, via_cost=RT.VIA_COST * 2, layer_mul=(1.0, 1.3))
        if len(r.fail) > n0:
            print('critical net open:', r.fail[n0:], flush=True)
# ---------------------------------------------------------------- 3. guard trace (BUF_OUT) around IN_HIZ
def guard():
    hz = [poly for (ref, num, layers, poly, pos) in r.pads['/input/IN_HIZ'] if 0 in layers]
    hz += [LineString([(x0, y0), (x1, y1)]).buffer(w / 2) for (n, l, x0, y0, x1, y1, w) in r.tracks if n == '/input/IN_HIZ' and l == 0]
    core = unary_union(hz)
    ring = core.buffer(0.15 + 0.1 + 0.03, join_style=1).simplify(0.02).boundary
    other = []
    for net, lst in r.pads.items():
        if net in ('/input/IN_HIZ', 'BUF_OUT'):
            continue
        for (ref, num, layers, poly, pos) in lst:
            if 0 in layers and poly.distance(core) < 1.5:
                other.append(poly)
    for (n, l, x0, y0, x1, y1, w) in r.tracks:
        if l == 0 and n not in ('/input/IN_HIZ', 'BUF_OUT'):
            g = LineString([(x0, y0), (x1, y1)]).buffer(w / 2)
            if g.distance(core) < 1.5:
                other.append(g)
    free = ring.difference(unary_union(other).buffer(0.15 + 0.1 + 0.03))
    pieces = list(free.geoms) if hasattr(free, 'geoms') else [free]
    anchor = unary_union([poly for (ref, num, layers, poly, pos) in r.pads['BUF_OUT'] if ref == 'U101'])
    tot = 0.0
    for p in pieces:
        if p.length > 0.3 and p.buffer(0.1).intersects(anchor):
            seg('BUF_OUT', list(p.coords), 0.2); tot += p.length
    return round(tot, 2), round(ring.length, 2)

try:
    rep['guard_len'], rep['guard_full'] = guard()
except Exception as e:
    rep['guard_error'] = repr(e)

for net, pts in plan.STITCH.items():
    for (X, Y) in pts:
        r.add_via(net, *E_(X, Y))
        r.planevia.setdefault(net, np.zeros((RT.H, RT.W), np.uint8))[RT.cy(E_(X, Y)[1]), RT.cx(E_(X, Y)[0])] = 1
# ---------------------------------------------------------------- 4. supply pins and ground pins
# ground pads of ICs, decoupling / bulk capacitors, crystals and connectors get their via now; the ground end of the other
# small parts (dividers, pull-downs, filter capacitors) is connected after the signal routing, where room is left (gndfan.py)
def gnd_now(ref, num):
    if ref[0] in 'UJYLS' or ref[:2] in ('RV', 'TP', 'FB'):
        return True
    if ref[0] == 'C':
        other = [n for n, lst in r.pads.items() for (rf, nm, *_r) in lst if rf == ref and n != 'GND']
        return any(o in cfg.RAILS or o in POWER_NETS for o in other)
    return False
POWER_NETS = {n for n, w, _ in plan.CRIT_NETS if w >= 0.4} | {'/usb_audio/+1V1', '/supervisor/+5V_HOLD', '/usb_audio/VCLP', '/usb_audio/VCLN'}
deferred = set()
if os.environ.get('GND_DEFER', '1') == '1':
    for (ref, num, layers, poly, pos) in r.pads.get('GND', []):
        if len(layers) == 1 and not gnd_now(ref, num):
            deferred.add((ref, num, round(pos[0], 2), round(pos[1], 2)))
r.fanned |= deferred
rep['gnd_pads_deferred'] = len(deferred)
for net in cfg.RAILS + ['GND']:
    if net in r.pads:
        r.fanout(net)
r.fanned -= deferred
r.bias = RT.DIR_BIAS
rep['fail_after_fanout'] = list(r.fail)
r.bias = 1.0
print('after fanout: %d segments %d vias, open: %s' % (len(r.tracks), len(r.vias), r.fail), flush=True)

# ---------------------------------------------------------------- 2. critical nets
MODE = sys.argv[3] if len(sys.argv) > 3 else 'full'
XTAL = ('/usb_audio/XIN', '/usb_audio/XTAL_O', '/usb_audio/XOUT', '/usb_audio/ADC_XI', '/usb_audio/ADC_XO')
crit = plan.CRIT_NETS[3:]
if MODE in ('minimal', 'early'):       # 'early': only plan.EARLY_NETS (before the fan-out) besides USB and Hi-Z
    crit = []
elif MODE == 'power':          # 0.4 / 0.5 mm supply and output nets, the 1.1 V core rail and the crystal nets; the rest goes to the autorouter under its net class
    crit = [c for c in crit if c[1] >= 0.4 or c[0] in XTAL or c[0] == '/usb_audio/+1V1']
locked = list(plan.USB_NETS) + [c[0] for c in plan.CRIT_NETS[:3]]
locked += plan.EARLY_NETS
crit = [c for c in crit if c[0] not in plan.EARLY_NETS]
for net, w, top in crit:
    locked.append(net)
    if net in r.pads:
        n0 = len(r.fail)
        r.route_net(net, via_cost=RT.VIA_COST * (40 if top else 2), layer_mul=(1.0, 3.0 if top else 1.3))
        if len(r.fail) > n0:
            print('critical net open:', r.fail[n0:], flush=True)

# ---------------------------------------------------------------- 5. analog audio nets
comps, nets = netlist.load(cfg.NETLIST)
blocks = json.load(open(cfg.BLOCKS))
ab = {ref for b in blocks if b['title'].startswith(plan.ANALOG_BLOCKS) for ref in b['refs']}
done = {n for n, _, _ in plan.CRIT_NETS} | set(plan.USB_NETS) | set(cfg.PLANE_NETS)
analog = [n for n, nodes in nets.items() if n not in done and not n.startswith('unconnected') and len(nodes) > 1 and any(rf in ab for rf, _, _ in nodes) and n in r.pads]
analog.sort(key=lambda n: RT.hpwl(r.pads[n]))
if MODE in ('noanalog', 'minimal', 'power', 'early'):
    analog = []
r.bias = RT.DIR_BIAS
n0 = len(r.fail)
for net in analog:
    r.route_net(net)
rep['analog_nets'] = len(analog)
rep['analog_open'] = sorted({f[0] for f in r.fail[n0:]})
rep['scripted_nets'] = sorted(done | set(analog))
rep['fail'] = r.fail
rep['locked_nets'] = [n for n in locked if n not in {f[0] for f in r.fail}]
rep['segments'], rep['vias'] = len(r.tracks), len(r.vias)
# every track end that lies inside a pad is extended to the pad centre (Freerouting only accepts a connection that ends in the
# centre of a pin; KiCad connects by overlap, so this changes nothing electrically)
def tails():
    from shapely.strtree import STRtree
    items = [(net, ref, num, layers, poly, pos) for net, lst in r.pads.items() for (ref, num, layers, poly, pos) in lst]
    tree = STRtree([it[4] for it in items])
    seen, add = set(), []
    for (n, l, x0, y0, x1, y1, w) in list(r.tracks):
        for pt in ((x0, y0), (x1, y1)):
            if (n, l, pt) in seen:
                continue
            seen.add((n, l, pt))
            P_ = Point(pt)
            for i in tree.query(P_):
                net, ref, num, layers, poly, pos = items[i]
                if net == n and l in layers and poly.buffer(0.01).contains(P_) and math.dist(pt, pos) > 1e-3 and poly.contains(Point(pos)):
                    minx, miny, maxx, maxy = poly.bounds
                    add.append((n, l, pt[0], pt[1], round(pos[0], 4), round(pos[1], 4), min(w, max(0.15, min(maxx - minx, maxy - miny)))))
    r.tracks.extend(add)
    return len(add)
rep['pad_centre_tails'] = tails()
# what the script could not close stays open for Freerouting: remove the partial copper of those nets? no - partial trees are kept, the autorouter completes them
r.write()
pcbnew.SaveBoard(dst, board)
import project
project.main(dst[:-10]); project.stackup(dst[:-10])
json.dump(rep, open(dst[:-10] + '_route.json', 'w'), indent=1)
print('usb', rep['usb'], 'guard', rep.get('guard_len'), rep.get('guard_full'), rep.get('guard_error'))
print('analog nets %d, open after script: %s' % (len(analog), rep['analog_open']))
print('total: %d segments, %d vias, %d failures' % (len(r.tracks), len(r.vias), len(r.fail)))
