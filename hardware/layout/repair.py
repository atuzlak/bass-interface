#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - rip-up and re-route for the last open connections.   repair.py <board> <drc.json> <pre_route.json> <out>

Loads the routed board, protects ground, the supply rails and the nets the script drew (USB pair, Hi-Z, early supply nets),
then for every net with an open connection: route it again allowed to cross unprotected tracks, remove the nets it crossed
and route those again (route.R.repair).  0.15 mm default width, net-class widths for the supply / wide nets.
"""
import json, sys, re
import numpy as np
import pcbnew
from shapely.geometry import Point
import config as cfg, plan
cfg.TERRITORY_MAIN = plan.TERR_MAIN; cfg.TERRITORY_FRONT = plan.TERR_FRONT; cfg.PLANE_NETS = ['GND'] + cfg.RAILS
import route as RT, route2tails
RT.PLANE = set(cfg.PLANE_NETS)
RT.W0 = 0.15
RT.WIDTH = {n: w for n, w, _ in plan.CRIT_NETS if w >= 0.4}
RT.WIDTH.update(plan.ANALOG_WIDTH)
for n in ('CHASSIS', '/usb_audio/VCLP', '/usb_audio/VCLN', '/supervisor/+5V_HOLD'):
    RT.WIDTH[n] = 0.3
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
ends = [(s[1], Point(s[2], s[3])) for s in r.tracks if s[0] == 'GND'] + [(s[1], Point(s[4], s[5])) for s in r.tracks if s[0] == 'GND']
vp = [Point(v[1], v[2]) for v in r.vias if v[0] == 'GND']
for (ref, num, layers, poly, pos) in r.pads.get('GND', []):
    pb = poly.buffer(0.02)
    if len(layers) == 1 and (any(l == layers[0] and pb.contains(p) for l, p in ends) or any(pb.contains(p) for p in vp)):
        r.fanned.add((ref, num, round(pos[0], 2), round(pos[1], 2)))
open_nets = []
for it in json.load(open(drc))['unconnected_items']:
    d = it['items'][0]['description']; net = d[d.find('[') + 1:d.find(']')]
    if net in cfg.RAILS or net in locked:
        print('not handled here (supply rail or locked net):', net, it['items'][0]['pos']); continue
    if net not in open_nets:
        open_nets.append(net)
r.fail = [(n, '', '', 'open') for n in open_nets]
print('open nets:', open_nets, flush=True)
r.repair(lambda n: {}, max_rounds=int(sys.argv[5]) if len(sys.argv) > 5 else 60)
r.tracks += route2tails.tails(r, r.tracks)
r.write()
pcbnew.SaveBoard(dst, board)
import project
project.main(dst[:-10]); project.stackup(dst[:-10])
print('after repair: %d segments, %d vias, still failing: %s' % (len(r.tracks), len(r.vias), r.fail))
