#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - phase pcb_fix (2026-11-24): RP2040 core decoupling at the pins (reviews/pcb.md A2-1).

  C641 (1 uF, VREG_VOUT)  -> beside pin 45, own GND via; +1V1 trunk along x = 93.2 removed
  C643 (100 nF, DVDD)     -> below pin 23, own GND via
  made room for it: SWCLK re-laid (lane under the pin row, via right of C643), MCU_GPIN0 via moved below the
  SWCLK B.Cu line, XTAL_O via moved 0.22 mm, TP706 (+3V3 test pad) moved, the +3V3 via of C636 moved next to C636.
  Nothing in the analog section, no panel part, no plane net other than the +3V3 via of C636 is touched.

Usage (system python3 with pcbnew, from hardware/layout):  fix_rp2040_decoupling.py in.kicad_pcb out.kicad_pcb
Board coordinates (mm, as in docs/05_layout_notes.md); KiCad = board + (100, 40).
"""
import sys, math, pcbnew
import config as cfg

OX, OY = cfg.OX, cfg.OY
b = pcbnew.LoadBoard(sys.argv[1])
F, B = pcbnew.F_Cu, pcbnew.B_Cu
V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
mm = pcbnew.ToMM
P = lambda v: (round(mm(v.x) - OX, 3), round(mm(v.y) - OY, 3))
NET = {n: b.FindNet(n) for n in ('/usb_audio/+1V1', 'GND', '+3V3', '/usb_audio/SWCLK', '/usb_audio/MCU_GPIN0', '/usb_audio/XTAL_O')}
for n, o in NET.items():
    assert o is not None, n
log = []
TRK = [(t, t.GetClass(), t.GetNetname(), t.GetLayer(), P(t.GetStart()), P(t.GetEnd()) if t.GetClass() == 'PCB_TRACK' else None)
       for t in b.GetTracks()]                    # one snapshot; removal happens at the end (pcbnew crashes on re-listing after Remove)
DEAD = []


def near(a, b_, tol=0.006):
    return abs(a[0] - b_[0]) < tol and abs(a[1] - b_[1]) < tol


def del_track(net, layer, a, c):
    """delete the one track of `net` on `layer` between a and c (either direction)"""
    hit = [t for t, k, n, l, s, e in TRK if k == 'PCB_TRACK' and n == net and l == layer and t not in DEAD
           and ((near(s, a) and near(e, c)) or (near(s, c) and near(e, a)))]
    assert len(hit) == 1, (net, layer, a, c, len(hit))
    DEAD.append(hit[0]); log.append(f'- track {net} {b.GetLayerName(layer)} {a} -> {c}')


def del_via(net, at):
    hit = [t for t, k, n, l, s, e in TRK if k == 'PCB_VIA' and n == net and near(s, at)]
    assert len(hit) == 1, (net, at, len(hit))
    DEAD.append(hit[0]); log.append(f'- via {net} {at}')


def track(net, layer, pts, w):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(layer); t.SetNet(NET[net]); b.Add(t)
    log.append(f'+ track {net} {b.GetLayerName(layer)} w{w} ' + ' -> '.join(str(p) for p in pts))


def via(net, at):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(*at)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetWidth(pcbnew.FromMM(0.6))
    v.SetLayerPair(F, B); v.SetNet(NET[net]); b.Add(v); log.append(f'+ via {net} {at}')


def move(ref, at):
    fp = b.FindFootprintByReference(ref); old = P(fp.GetPosition())
    fp.SetPosition(V(*at)); log.append(f'~ {ref} {old} -> {at} (rotation {fp.GetOrientationDegrees():.0f})')


V11, GND, P33, SWC, GP0, XTO = '/usb_audio/+1V1', 'GND', '+3V3', '/usb_audio/SWCLK', '/usb_audio/MCU_GPIN0', '/usb_audio/XTAL_O'

# ---- +1V1: the old route pin 45 -> C641 -> trunk x = 93.2 -> C643 is removed (pin 23 keeps its link under the package)
for a, c in [((88.3, 31.2), (89.2, 31.2)), ((89.2, 31.2), (91.3, 33.3)), ((91.3, 33.3), (93.1, 33.3)), ((93.1, 33.3), (93.2, 33.2)),
             ((93.2, 33.2), (93.2, 30.5)), ((93.2, 38.6), (93.2, 30.4)), ((93.2, 30.4), (92.4, 29.6)), ((92.4, 29.6), (92.4, 29.2)),
             ((92.4, 29.2), (92.425, 29.2)), ((92.4, 39.4), (93.2, 38.6)), ((92.425, 39.4), (92.4, 39.4))]:
    del_track(V11, F, a, c)
# pin 45 escape: the diagonal widened to 0.3 mm, on into C641 pad 1
del_track(V11, F, (87.6, 31.9), (88.3, 31.2))
track(V11, F, [(87.6, 31.9), (88.5, 31.0), (88.525, 31.0)], 0.3)

# ---- C641 beside pin 45; its GND via right of pad 2; the +3V3 via of C636 that stood there moves next to C636
del_via(P33, (90.4, 31.4))
for a, c in [((90.4, 31.4), (90.4, 31.5)), ((90.4, 31.5), (90.8, 31.9)), ((90.8, 31.9), (90.8, 32.0)), ((90.8, 32.0), (90.9, 32.0)),
             ((90.9, 32.0), (90.9, 32.1)), ((90.9, 32.1), (91.0, 32.1)), ((91.0, 32.1), (91.0, 32.2)), ((91.0, 32.2), (91.1, 32.2)),
             ((91.1, 32.2), (91.1, 32.3)), ((91.1, 32.3), (91.2, 32.3)), ((91.2, 32.3), (91.5, 32.6)), ((91.5, 32.6), (92.4, 32.6)),
             ((92.4, 32.6), (92.4, 32.575))]:
    del_track(P33, F, a, c)
move('C641', (89.3, 31.0))                 # pad 1 (+1V1) 88.525 / 31.0, pad 2 (GND) 90.075 / 31.0 (courtyard clear of U604)
via(GND, (91.0, 31.3))
track(GND, F, [(90.075, 31.0), (90.7, 31.0), (91.0, 31.3)], 0.4)
via(P33, (91.4, 32.4))
track(P33, F, [(91.4, 32.4), (91.575, 32.575), (92.4, 32.575)], 0.3)

# ---- C643 below pin 23
move('C643', (87.9, 41.325))               # pad 1 (+1V1) 87.125 / 41.325, pad 2 (GND) 88.675 / 41.325
track(V11, F, [(86.4, 39.438), (86.4, 41.0), (87.125, 41.0), (87.125, 41.325)], 0.25)
via(GND, (88.675, 42.4))
track(GND, F, [(88.675, 41.325), (88.675, 42.4)], 0.4)

# ---- SWCLK: lane at y = 40.575 under the pin row (below RUN), via right of C643, B.Cu to TP604 as before
for a, c in [((86.8, 39.438), (86.8, 40.4)), ((86.8, 40.7), (86.8, 40.4)), ((87.0, 40.9), (86.8, 40.7)), ((88.4, 40.9), (87.0, 40.9))]:
    del_track(SWC, F, a, c)
del_via(SWC, (88.4, 40.9))
for a, c in [((88.7, 41.2), (88.4, 40.9)), ((89.3, 41.2), (88.7, 41.2)), ((93.6, 45.5), (89.3, 41.2))]:
    del_track(SWC, B, a, c)
track(SWC, F, [(86.8, 39.438), (86.8, 40.475), (86.9, 40.575), (89.3, 40.575), (89.6, 40.875), (89.6, 41.2)], 0.2)
via(SWC, (89.6, 41.2))
track(SWC, B, [(89.6, 41.2), (89.6, 41.5), (93.6, 45.5)], 0.2)

# ---- MCU_GPIN0 (to R633, not fitted): F.Cu straight down to a via below the SWCLK B.Cu line, then B.Cu as before
for a, c in [((90.2, 40.6), (90.2, 37.8)), ((89.0, 41.8), (90.2, 40.6))]:
    del_track(GP0, F, a, c)
del_via(GP0, (89.0, 41.8))
del_track(GP0, B, (89.0, 47.5), (89.0, 41.8))
track(GP0, F, [(90.2, 37.8), (90.2, 42.5), (90.0, 42.7)], 0.2)
via(GP0, (90.0, 42.7))
track(GP0, B, [(90.0, 42.7), (89.0, 43.7), (89.0, 47.5)], 0.2)

# ---- XTAL_O: its via 0.22 mm down-left (room for C643 pad 1); same crystal pad, same B.Cu run
del_via(XTO, (86.4, 41.9))
for a, c in [((86.4, 42.5), (86.4, 41.9)), ((86.9, 43.0), (86.4, 42.5))]:
    del_track(XTO, F, a, c)
del_track(XTO, B, (86.4, 41.9), (83.7, 41.9))
via(XTO, (86.3, 42.1))
track(XTO, B, [(83.7, 41.9), (86.1, 41.9), (86.3, 42.1)], 0.2)
track(XTO, F, [(86.3, 42.1), (86.3, 42.4), (86.9, 43.0)], 0.2)

# ---- TP706 (+3V3 test pad) out of the way of the GPIN0 via
for a, c in [((88.3, 43.4), (89.2, 43.4)), ((89.2, 43.4), (89.6, 43.0))]:
    del_track(P33, F, a, c)
move('TP706', (89.3, 43.8))
track(P33, F, [(88.3, 43.4), (88.7, 43.8), (89.3, 43.8)], 0.3)

# ---- stubs left at the old capacitor places: GND of the old C641 pad 2 (the via stays: it serves C637), GND of the old C643 pad 2
for a, c in [((93.975, 29.2), (94.0, 29.2)), ((94.0, 29.2), (94.0, 30.0)), ((94.0, 30.0), (94.2, 30.2)),
             ((93.975, 39.4), (94.0, 39.4)), ((94.0, 39.4), (94.8, 39.4))]:
    del_track(GND, F, a, c)
del_via(GND, (94.8, 39.4))

# ---- silkscreen: nothing on the new pads
def text(ref, which, at=None, visible=None, angle=None):
    fp = b.FindFootprintByReference(ref); t = fp.Reference() if which == 'ref' else fp.Value()
    if at is not None: t.SetPosition(V(*at))
    if angle is not None: t.SetTextAngleDegrees(angle)
    if visible is not None: t.SetVisible(visible)
    log.append(f'~ silk {ref} {which} -> {at} angle {angle} visible {visible}')
text('C643', 'ref', visible=False)                    # no room beside the RP2040 (C641 / C634 / C637 are hidden too); F.Fab keeps it
text('TP706', 'value', at=(90.95, 43.8), angle=90)              # "+3V3" label beside the moved TP706
text('Y601', 'ref', at=(85.35, 41.44))
text('C636', 'ref', at=(91.25, 33.0), angle=90)

for t in DEAD:
    b.Remove(t)
b.Save(sys.argv[2])
print('\n'.join(log))
for ref, pin in (('C641', '45'), ('C643', '23')):
    u = b.FindFootprintByReference('U604'); c = b.FindFootprintByReference(ref)
    pp = [p for p in u.Pads() if p.GetNumber() == pin][0]
    print(f'{ref}: centre {P(c.GetPosition())}, pin {pin} {P(pp.GetPosition())}, distance {math.dist(P(c.GetPosition()), P(pp.GetPosition())):.2f} mm')
