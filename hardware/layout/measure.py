#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - figures quoted in docs/05_layout_notes.md, read from the board file.

Usage: measure.py [board.kicad_pcb]
"""
import sys, math, collections
import pcbnew
import config as cfg

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else cfg.BOARD)
mm = pcbnew.ToMM
P = lambda v: (mm(v.x) - cfg.OX, mm(v.y) - cfg.OY)
tr = collections.defaultdict(list); vias = collections.Counter(); widths = collections.Counter(); layer_len = collections.Counter()
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == 'PCB_VIA':
        vias[n] += 1
    else:
        a, e = P(t.GetStart()), P(t.GetEnd()); L = math.hypot(a[0] - e[0], a[1] - e[1])
        tr[n].append((b.GetLayerName(t.GetLayer()), a, e, mm(t.GetWidth()), L))
        widths[round(mm(t.GetWidth()), 2)] += 1; layer_len[b.GetLayerName(t.GetLayer())] += L
print('track segments:', sum(len(v) for v in tr.values()), ' vias:', sum(vias.values()), ' length by layer:', {k: round(v) for k, v in layer_len.items()})
print('widths:', dict(sorted(widths.items())))
print('ground vias:', vias['GND'], ' plane-net vias:', {n: vias[n] for n in cfg.PLANE_NETS})
fps = {f.GetReference(): f for f in b.GetFootprints()}
print('footprints:', len(fps), ' on B.Cu:', [r for r, f in fps.items() if f.GetLayer() != pcbnew.F_Cu])


def pad(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num: return P(p.GetPosition())


def dist(a, c): return math.hypot(a[0] - c[0], a[1] - c[1])


hz = pad('U101', '3')
for name, pt in (('L701 centre', P(fps['L701'].GetPosition())), ('U704 SW pin', pad('U704', '5')), ('U604 centre', P(fps['U604'].GetPosition())),
                 ('Y601', P(fps['Y601'].GetPosition())), ('J701', P(fps['J701'].GetPosition())), ('U601', P(fps['U601'].GetPosition()))):
    print('U101 pin 3 (Hi-Z) to %-12s %5.1f mm' % (name, dist(hz, pt)))
for n in ('/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', '/usb_audio/I2S_MCLK', '/usb_audio/MCU_MCLK', '/usb_audio/I2S_BCK', '/usb_audio/I2S_LRCK',
          'USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM', '/power/BOOST_SW', '/usb_audio/XIN', '/usb_audio/XTAL_O'):
    print('%-22s %6.1f mm  layers %s  vias %d' % (n, sum(s[4] for s in tr[n]), dict(collections.Counter(s[0] for s in tr[n])), vias[n]))
# nearest foreign track / via to the Hi-Z copper on F.Cu
hiz = ('/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ')
def seg_d(p, a, e):
    dx, dy = e[0] - a[0], e[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
pts = []
for n in hiz:
    for (l, a, e, w, L) in tr[n]:
        k = max(1, int(L / 0.1))
        pts += [(a[0] + (e[0] - a[0]) * i / k, a[1] + (e[1] - a[1]) * i / k) for i in range(k + 1)]
best = []
for n, segs in tr.items():
    if n in hiz or n == 'GND': continue
    for (l, a, e, w, L) in segs:
        if l != 'F.Cu': continue
        d = min(seg_d(p, a, e) for p in pts) - w / 2 - 0.125
        best.append((d, n))
best.sort()
print('nearest foreign F.Cu tracks to the Hi-Z tracks (edge to edge):', [(round(d, 2), n) for d, n in best[:6]])
shown = sum(1 for f in fps.values() if f.Reference().IsVisible() or f.Value().IsVisible())
print('designators / labels visible on silkscreen:', shown, 'of', len([r for r in fps if not r.startswith('FID')]))
tht = [r for r, f in fps.items() if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads())]
print('through-hole parts:', sorted(tht))
print('through-hole parts without visible designator:', [r for r in tht if not fps[r].Reference().IsVisible()])
print('DNP:', sorted(r for r, f in fps.items() if f.IsDNP()))
mn = min((mm(p.GetSize(pcbnew.F_Cu).x) - mm(p.GetDrillSize().x)) / 2 for f in fps.values() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH)
print('smallest annular ring of a plated pad: %.2f mm' % mn)
