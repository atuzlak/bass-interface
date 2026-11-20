#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - closes the connections the autorouter left open.   closeopen.py <board> <drc.json> <out board>

Reads the unconnected items of a KiCad DRC report, loads the board with all copper as fixed obstacles and searches a path
for every open connection (0.15 mm track, 0.15 mm clearance, 0.6 / 0.3 mm vias; supply-class nets keep their width where
it fits).  Only free space is used: nothing is ripped up.  Prints what stays open.
"""
import json, sys, math, re, os
import numpy as np
import pcbnew
from shapely.geometry import Point
import config as cfg, plan
cfg.TERRITORY_MAIN = plan.TERR_MAIN; cfg.TERRITORY_FRONT = plan.TERR_FRONT; cfg.PLANE_NETS = ['GND'] + cfg.RAILS
import route as RT, route2tails
RT.PLANE = set(cfg.PLANE_NETS)
RT.W0 = 0.15                      # reference width of the clearance halo = default track width

src, drc, dst = sys.argv[1], sys.argv[2], sys.argv[3]
board = pcbnew.LoadBoard(src)
r = RT.R(board)
mm = pcbnew.ToMM
lay = {pcbnew.F_Cu: 0, pcbnew.B_Cu: 1}
for t in board.GetTracks():
    net = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        v = (net, mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill())); r.vias.append(v); r.stamp_via(v)
    elif t.GetLayer() in lay:
        s = (net, lay[t.GetLayer()], mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())); r.tracks.append(s); r.stamp_track(s)
n_t, n_v = len(r.tracks), len(r.vias)


def cells(item, net):
    """grid cells of a DRC item: pad -> the pad, track / via -> the cell at the reported position"""
    d = item['description']; x, y = item['pos']['x'], item['pos']['y']
    ls = [l for l, nm in ((0, 'F.Cu'), (1, 'B.Cu')) if nm in d] or [0, 1]
    m = re.match(r'(?:PTH pad|Pad) (\S+) \[.*\] of (\S+)', d)
    if m:
        for (ref, num, layers, poly, pos) in r.pads.get(net, []):
            if ref == m.group(2) and num == m.group(1) and abs(pos[0] - x) < 3 and abs(pos[1] - y) < 3:
                return [(l, int(cy_), int(cx_)) for l in layers for (cy_, cx_) in r.cells_in(poly, 0.06)]
    return [(l, RT.cy(y), RT.cx(x)) for l in ls]


open_items = json.load(open(drc))['unconnected_items']
left, done = [], 0
for it in open_items:
    a, b = it['items'][0], it['items'][1]
    net = a['description'][a['description'].find('[') + 1:a['description'].find(']')]
    if net == 'GND' and os.environ.get('SKIP_GND') == '1':
        continue
    if net in cfg.RAILS:
        left.append((net, 'supply net: plane / via problem, not a track')); continue
    sa, sb = cells(a, net), cells(b, net)
    w = 0.15
    path = None
    for margin in (3.0, 8.0, 25.0, 200.0):
        m = int(margin / RT.RES)
        ys = [c[1] for c in sa + sb]; xs = [c[2] for c in sa + sb]
        win = (max(0, min(ys) - m), min(RT.H, max(ys) + m + 1), max(0, min(xs) - m), min(RT.W, max(xs) + m + 1))
        target = np.zeros((2, RT.H, RT.W), np.uint8)
        for (l, y, x) in sb:
            target[l, y, x] = 1
        if net == 'GND':            # any ground via will do
            pv = np.zeros((RT.H, RT.W), np.uint8)
            for v in r.vias:
                if v[0] == 'GND':
                    pv[RT.cy(v[2]), RT.cx(v[1])] = 1
            target[0] |= pv; target[1] |= pv
        path = r.search(net, sa, target, win, w, RT.VIA_COST, [1.0, 1.0])
        if path:
            break
    if path:
        r.commit(net, path, w); done += 1
    else:
        left.append((net, a['description'][:40], b['description'][:40], it['items'][0]['pos']))
MMi = pcbnew.FromMM
L = (pcbnew.F_Cu, pcbnew.B_Cu)
new = r.tracks[n_t:]
for (net, l, x0, y0, x1, y1, w) in new + route2tails.tails(r, new):
    if (x0, y0) == (x1, y1):
        continue
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(MMi(float(x0)), MMi(float(y0)))); t.SetEnd(pcbnew.VECTOR2I(MMi(float(x1)), MMi(float(y1))))
    t.SetWidth(MMi(w)); t.SetLayer(L[l]); t.SetNet(board.FindNet(net)); board.Add(t)
for (net, x, y, vd, vdr) in r.vias[n_v:]:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(MMi(float(x)), MMi(float(y)))); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetDrill(MMi(vdr)); v.SetWidth(pcbnew.F_Cu, MMi(vd)); v.SetNet(board.FindNet(net)); board.Add(v)
pcbnew.SaveBoard(dst, board)
import project
project.main(dst[:-10]); project.stackup(dst[:-10])
print('open connections %d, closed %d, new vias %d, left: %s' % (len(open_items), done, len(r.vias) - n_v, left))
json.dump(dict(open=len(open_items), closed=done, left=left), open(dst[:-10] + '_closeopen.json', 'w'), indent=1)
