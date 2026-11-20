#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - last routing stage: ground vias for the ground pads that were left open on purpose.

gndfan.py <routed.kicad_pcb> <out.kicad_pcb>
Loads the routed board (all tracks and vias become fixed obstacles), then gives every ground pad that has no copper yet a
stub to the nearest existing ground via / ground pad copper, or its own via to In1.Cu where room is left.
"""
import json, sys, math
import numpy as np
import pcbnew
from shapely.geometry import Point
import config as cfg, plan
cfg.TERRITORY_MAIN = plan.TERR_MAIN; cfg.TERRITORY_FRONT = plan.TERR_FRONT; cfg.PLANE_NETS = ['GND'] + cfg.RAILS
import route as RT
RT.PLANE = set(cfg.PLANE_NETS); RT.FANOUT_W = 0.25

src, dst = sys.argv[1], sys.argv[2]
board = pcbnew.LoadBoard(src)
r = RT.R(board)
mm = pcbnew.ToMM
lay = {pcbnew.F_Cu: 0, pcbnew.B_Cu: 1}
old = []
for t in board.GetTracks():
    net = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        v = (net, mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill()))
        r.vias.append(v); r.stamp_via(v)
        if net in RT.PLANE:
            r.planevia.setdefault(net, np.zeros((RT.H, RT.W), np.uint8))[RT.cy(v[2]), RT.cx(v[1])] = 1
    elif t.GetLayer() in lay:
        s = (net, lay[t.GetLayer()], mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()))
        r.tracks.append(s); r.stamp_track(s)
n_old_t, n_old_v = len(r.tracks), len(r.vias)
# ground pads that already have copper are done
ends = [(s[1], Point(s[2], s[3])) for s in r.tracks if s[0] == 'GND'] + [(s[1], Point(s[4], s[5])) for s in r.tracks if s[0] == 'GND']
vp = [Point(v[1], v[2]) for v in r.vias if v[0] == 'GND']
todo = 0
for (ref, num, layers, poly, pos) in r.pads.get('GND', []):
    if len(layers) == 2:
        continue
    pb = poly.buffer(0.02)
    if any(l == layers[0] and pb.contains(p) for l, p in ends) or any(pb.contains(p) for p in vp):
        r.fanned.add((ref, num, round(pos[0], 2), round(pos[1], 2)))
    else:
        todo += 1
r.fanout('GND')
# new copper only: append to the board (the loaded tracks stay exactly as they are)
MMi = pcbnew.FromMM
L = (pcbnew.F_Cu, pcbnew.B_Cu)
import route2tails
for (net, l, x0, y0, x1, y1, w) in r.tracks[n_old_t:] + route2tails.tails(r, r.tracks[n_old_t:]):
    if (x0, y0) == (x1, y1):
        continue
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(MMi(float(x0)), MMi(float(y0)))); t.SetEnd(pcbnew.VECTOR2I(MMi(float(x1)), MMi(float(y1))))
    t.SetWidth(MMi(w)); t.SetLayer(L[l]); t.SetNet(board.FindNet(net)); board.Add(t)
for (net, x, y, vd, vdr) in r.vias[n_old_v:]:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(MMi(float(x)), MMi(float(y)))); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetDrill(MMi(vdr)); v.SetWidth(pcbnew.F_Cu, MMi(vd)); v.SetNet(board.FindNet(net)); board.Add(v)
pcbnew.SaveBoard(dst, board)
import project
project.main(dst[:-10]); project.stackup(dst[:-10])
print('ground pads without copper: %d, new segments %d, new vias %d, still open: %s' % (todo, len(r.tracks) - n_old_t, len(r.vias) - n_old_v, r.fail))
json.dump(dict(todo=todo, new_vias=len(r.vias) - n_old_v, fail=r.fail), open(dst[:-10] + '_gndfan.json', 'w'), indent=1)
