#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - last routing stage for the connections that are still open after route.py.

Works on the routed board (before the planes are added).  The open nets are routed again with rip-up at JLCPCB's fine
geometry: 0.127 mm tracks, 0.10 mm clearance, 0.45 mm / 0.2 mm vias.  Only the nets touched in this stage get that
geometry; everything else stays as route.py left it.  Usage: fixup.py net [net ...]   (or no argument: nets of route_report.json)
"""
import json, sys
import pcbnew
import config as cfg
import route as rt

nets = sys.argv[1:] or sorted({f[0] for f in json.load(open(cfg.OUT + '/route_report.json'))['fail']})
rt.CLR, rt.W0, rt.VIA_D, rt.VIA_DRILL = 0.10, 0.127, 0.45, 0.20
board = pcbnew.LoadBoard(cfg.BOARD)
r = rt.R(board)
r.protected = set(rt.PLANE) | set(rt.FIRST[:4]) | {x for p in rt.PAIRS for x in p} | set(cfg.ROUTED_RAILS)
r.bias = rt.DIR_BIAS
mm = pcbnew.ToMM
for t in board.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        r.vias.append((t.GetNetname(), mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill())))
    else:
        s, e = t.GetStart(), t.GetEnd()
        r.tracks.append((t.GetNetname(), 0 if t.GetLayer() == pcbnew.F_Cu else 1, mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth())))
for t in r.tracks:
    r.stamp_track(t)
for v in r.vias:
    r.stamp_via(v)
r.fail = [(n, '', '', 'open') for n in nets if n not in rt.PLANE]
print('open nets:', [f[0] for f in r.fail], flush=True)
r.repair(lambda n: {}, max_rounds=int(__import__('os').environ.get('ROUNDS', '50')))
for f in r.fail:
    print('  FAIL', f)
r.write()
pcbnew.SaveBoard(cfg.BOARD, board)
import project
project.main(); project.stackup()
json.dump(dict(fail=r.fail, segments=len(r.tracks), vias=len(r.vias)), open(cfg.OUT + '/fixup_report.json', 'w'), indent=1)
print('fixup done: %d segments, %d vias, %d open' % (len(r.tracks), len(r.vias), len(r.fail)))
