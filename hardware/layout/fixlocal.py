#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - local repair of the last DRC items.   fixlocal.py <board> <drc.json> <pre_route.json> <out>

For every net named in a DRC item (open connection, clearance, width, edge, rule area) that is not ground, a supply rail or
a script-drawn net:  (A) remove the net and lay it again in free space (0.15 mm, class width for wide nets);  if that
fails  (B) remove it together with the unprotected nets that pass within 1.2 mm of its pads, lay it first and the neighbours
after it.  A step is kept only if every net involved is complete afterwards; otherwise the previous copper is restored.
Open ground pads: stub + via, with step (B) if needed.
"""
import json, sys
import numpy as np
import pcbnew
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
import config as cfg, plan
cfg.TERRITORY_MAIN = plan.TERR_MAIN; cfg.TERRITORY_FRONT = plan.TERR_FRONT; cfg.PLANE_NETS = ['GND'] + cfg.RAILS
import route as RT, route2tails
RT.PLANE = set(cfg.PLANE_NETS)
RT.W0 = 0.15
RT.WIDTH = {n: w for n, w, _ in plan.CRIT_NETS if w >= 0.4}
RT.WIDTH.update(plan.ANALOG_WIDTH)
RT.FANOUT_W = 0.25
src, drc, rj, dst = sys.argv[1:5]
board = pcbnew.LoadBoard(src)
r = RT.R(board)
locked = set(json.load(open(rj)).get('locked_nets', plan.USB_NETS + [c[0] for c in plan.CRIT_NETS[:3]]))
r.protected = set(cfg.PLANE_NETS) | locked | set(plan.USB_NETS) | {'BUF_OUT'}
mm = pcbnew.ToMM
lay = {pcbnew.F_Cu: 0, pcbnew.B_Cu: 1}
for t in board.GetTracks():
    net = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        v = (net, mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill())); r.vias.append(v); r.stamp_via(v)
        if net in RT.PLANE:
            r.planevia.setdefault(net, np.zeros((RT.H, RT.W), np.uint8))[RT.cy(v[2]), RT.cx(v[1])] = 1
    elif t.GetLayer() in lay:
        s = (net, lay[t.GetLayer()], mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())); r.tracks.append(s); r.stamp_track(s)


def mark_gnd_done():
    r.fanned = set()
    ends = [(s[1], Point(s[2], s[3])) for s in r.tracks if s[0] == 'GND'] + [(s[1], Point(s[4], s[5])) for s in r.tracks if s[0] == 'GND']
    vp = [Point(v[1], v[2]) for v in r.vias if v[0] == 'GND']
    todo = []
    thru = [(ref, poly) for (ref, num, layers, poly, pos) in r.pads.get('GND', []) if len(layers) == 2]
    for (ref, num, layers, poly, pos) in r.pads.get('GND', []):
        if len(layers) != 1:
            continue
        pb = poly.buffer(0.02)
        if any(rf == ref and pb.intersects(q) for rf, q in thru):      # exposed pad with its own through-hole vias
            r.fanned.add((ref, num, round(pos[0], 2), round(pos[1], 2))); continue
        if any(l == layers[0] and pb.contains(p) for l, p in ends) or any(pb.contains(p) for p in vp):
            r.fanned.add((ref, num, round(pos[0], 2), round(pos[1], 2)))
        else:
            todo.append((ref, num, poly))
    return todo


def netof(d):
    return d[d.find('[') + 1:d.find(']')] if '[' in d else None


def lay_net(n):
    b0 = len(r.fail)
    r.route_net(n)
    ok = len(r.fail) == b0
    r.fail = r.fail[:b0]
    return ok


def neighbours(geom, exclude):
    g = geom.buffer(1.2)
    out = set()
    for t in r.tracks:
        if t[0] not in r.protected and t[0] not in exclude and t[0] not in out and LineString([(t[2], t[3]), (t[4], t[5])]).distance(g) == 0:
            out.add(t[0])
    for v in r.vias:
        if v[0] not in r.protected and v[0] not in exclude and v[0] not in out and Point(v[1], v[2]).distance(g) < 0.3:
            out.add(v[0])
    return out


def attempt(nets_first, extra, gnd=False):
    """rip nets_first + extra, lay nets_first, (ground fan-out), lay extra; keep only if everything is complete"""
    st = (list(r.tracks), list(r.vias), set(r.fanned), {k: v.copy() for k, v in r.planevia.items()}, {k: v.copy() for k, v in r.ptree.items()})
    for n in list(nets_first) + list(extra):
        r.rip(n)
    r.rebuild()
    ok = all(lay_net(n) for n in nets_first)
    if ok and gnd:
        b0 = len(r.fail); r.fanout('GND'); ok = len(r.fail) == b0; r.fail = r.fail[:b0]
    if ok:
        ok = all(lay_net(n) for n in sorted(extra, key=lambda q: RT.hpwl(r.pads[q])))
    if not ok:
        r.tracks, r.vias, r.fanned, r.planevia, r.ptree = st[0], st[1], st[2], st[3], st[4]
        r.rebuild()
    return ok


j = json.load(open(drc))
prob = []
for it in j['violations'] + j['unconnected_items']:
    for x in it['items']:
        n = netof(x['description'])
        if n and n not in r.protected and n in r.pads and n not in prob:
            prob.append(n)
log = []
for n in prob:
    padgeom = unary_union([p[3] for p in r.pads[n]])
    if attempt([n], []):
        log.append((n, 'A')); continue
    nb = neighbours(padgeom, {n})
    if nb and len(nb) <= 14 and attempt([n], nb):
        log.append((n, 'B', len(nb))); continue
    # (C) wider: also the nets along the straight lines between the pads of this net
    pts = [p[4] for p in r.pads[n]]
    lines = unary_union([LineString([pts[0], q]) for q in pts[1:]] + [padgeom]) if len(pts) > 1 else padgeom
    nb2 = neighbours(lines.buffer(0.4), {n})
    if nb2 and len(nb2) <= 30 and attempt([n], nb2):
        log.append((n, 'C', len(nb2))); continue
    log.append((n, 'FAILED', len(nb), len(nb2)))
# ground pads without copper
for (ref, num, poly) in mark_gnd_done():
    b0 = len(r.fail); r.fanout('GND'); ok = len(r.fail) == b0; r.fail = r.fail[:b0]
    if ok:
        log.append(('GND ' + ref, 'A')); mark_gnd_done(); continue
    nb = neighbours(poly, set())
    ok = bool(nb) and len(nb) <= 14 and attempt([], nb, gnd=True)
    log.append(('GND ' + ref, 'B' if ok else 'FAILED', len(nb)))
    mark_gnd_done()
r.tracks += route2tails.tails(r, r.tracks)
r.write()
pcbnew.SaveBoard(dst, board)
import project
project.main(dst[:-10]); project.stackup(dst[:-10])
print('fixlocal:', log)
json.dump(log, open(dst[:-10] + '_fixlocal.json', 'w'))
