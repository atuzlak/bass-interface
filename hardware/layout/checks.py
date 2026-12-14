#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - layout checks the DRC does not make (review of attempt 1: M1, M3, N3, N10).  Exit code 1 if one fails.

  1. at least nine ground vias inside the exposed pad of the RP2040 (U604 pad 57)
  2. the I2S clock and data nets have no copper on B.Cu and no via
  3. every via of VBUS has copper on both outer layers
  4. no track or via copper in the 2.0 mm slot strips; the nets that come nearer than 2.4 mm are listed (review N10)

Usage: checks.py [board.kicad_pcb]
"""
import sys, pcbnew
import config as cfg, plan

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else cfg.BOARD)
mm = pcbnew.ToMM
bad = 0
def result(ok, text):
    global bad
    print(('PASS  ' if ok else 'FAIL  ') + text); bad += not ok

u = next(f for f in b.GetFootprints() if f.GetReference() == 'U604')
ep = next(p for p in u.Pads() if p.GetNumber() == '57'); bb = ep.GetBoundingBox()
n = sum(1 for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND' and bb.Contains(t.GetPosition()))
result(n >= 9, 'ground vias inside the RP2040 exposed pad: %d' % n)
for net in plan.I2S_NETS:
    segs = [t for t in b.GetTracks() if t.GetNetname() == net]
    nb = sum(1 for t in segs if t.GetClass() != 'PCB_VIA' and t.GetLayer() != pcbnew.F_Cu); nv = sum(1 for t in segs if t.GetClass() == 'PCB_VIA')
    L = sum(mm(t.GetLength()) for t in segs if t.GetClass() != 'PCB_VIA')
    result(nb == 0 and nv == 0 and L > 0, '%-22s F.Cu only: %.1f mm, %d segments on B.Cu, %d vias' % (net, L, nb, nv))
vb = [t for t in b.GetTracks() if t.GetNetname() == '/power/VBUS']
for v in [t for t in vb if t.GetClass() == 'PCB_VIA']:
    lay = {t.GetLayer() for t in vb if t.GetClass() != 'PCB_VIA' and (t.HitTest(v.GetPosition()))}
    result(pcbnew.F_Cu in lay and pcbnew.B_Cu in lay, 'VBUS via at (%.2f, %.2f) used on both layers' % (mm(v.GetPosition().x) - cfg.OX, mm(v.GetPosition().y) - cfg.OY))
worst = 99; near = set()
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        xs = [mm(t.GetPosition().x) - cfg.OX]; r = 0.3
    else:
        xs = [mm(t.GetStart().x) - cfg.OX, mm(t.GetEnd().x) - cfg.OX]; r = mm(t.GetWidth()) / 2
    d = min(min(xs) - r, cfg.W - max(xs) - r)
    worst = min(worst, d)
    if d < 2.4: near.add(t.GetNetname())
result(worst >= 1.99, 'track / via copper to the slot edges: %.2f mm (strip 2.0 mm); nets nearer than 2.4 mm: %s' % (worst, sorted(near)))
sys.exit(1 if bad else 0)
