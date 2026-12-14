#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 2: the reviewed routing is kept and changed where the review asked for it
(reviews/pcb.md M1, M3, N2 - N6, N10); a complete re-run of the search did not converge with the added rules.

  M1  nine ground vias in the exposed pad of the RP2040 (kept through every rip-up); whatever ran under the pad on B.Cu is laid again
  M3  MCU_MCLK, I2S_MCLK, MCU_BCK, I2S_BCK ripped and laid on F.Cu only, without a via (other nets give way)
  N2  C621 moved to the PCM5102A (prep_a2.py): its nets and whatever crossed its new pads are laid again
  N3  VBUS: B.Cu copper between the two vias of each receptacle pad pair
  N4  the drawn D- via that ended up unused is removed; unused escape stubs are removed
  N5  Q102 on its own branch -7V8_C from net tie NT706
  N6  no B.Cu track within 2 mm of the through-hole pads of the Hi-Z node
  N10 no track or via copper within 2.4 mm of the slot edges

Usage: surgery.py unrouted.kicad_pcb old_route.json out.kicad_pcb
"""
import sys, json, collections
import numpy as np
import config as cfg, plan
from route import Router, N, RES, VIA_D

t0 = __import__('time').time()
log = lambda *a: print('[%5.0f s]' % (__import__('time').time() - t0), *a, flush=True)
R = Router(sys.argv[1])
state = json.load(open(sys.argv[2]))
# N4: the drawn second D- via and its stub (connected on one layer only)
p3 = next((p['x'], p['y']) for p in R.netpads['USB_DM'] if p['ref'] == 'U701' and p['pin'] == '3')
state['USB_DM'] = [it for it in state['USB_DM'] if not (it[0] == 'v' and abs(it[1] - (p3[0] + 0.8)) < 0.01 and abs(it[2] - p3[1]) < 0.01)
                   and not (it[0] == 't' and abs(it[2] - (p3[0] + 0.8)) < 0.01 and abs(it[3] - p3[1]) < 0.01 and abs(it[4] - p3[0]) < 0.01)]
for name, its in state.items():
    if name not in R.netpads: continue
    for it in its:
        R.add(name, tuple(it))
plan.hiz_cost(R)
R.extra |= R.band                                     # nothing new within 2.5 mm of the slot edges
BASE_HARD = set(plan.HIZ) | {'USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM'} | set(plan.SWITCHING) | set(plan.VBUS) | set(plan.EARLY)
R.hard = set(BASE_HARD)
full = (slice(0, N), slice(0, N))
victims = set()
# copper of the old routing that now lies on a pad of another net, on the widened edge strips, or inside the B.Cu ring of the Hi-Z pads
for l in (0, 1):
    P, T = R.pad[l], R.trk[l]
    bad = (T != 0) & (P != 0) & (P != T)
    victims |= {R.nname[int(v)] for v in np.unique(T[bad])}
# M1: what is in the way of the nine vias in the exposed pad
for (_, x, y) in plan.ep_vias(R):
    j, i = int(round(y / RES)), int(round(x / RES)); r = int((VIA_D / 2 + 0.2) / RES) + 1
    for l in (0, 1):
        T = R.trk[l][j - r:j + r + 1, i - r:i + r + 1]
        victims |= {R.nname[int(v)] for v in np.unique(T[(T != 0) & (T != R.id(cfg.GND))])}
CLOCKS = ('/usb_audio/MCU_BCK', '/usb_audio/MCU_MCLK', '/usb_audio/I2S_MCLK', '/usb_audio/I2S_BCK')
victims |= {'-7V8_B', '/usb_audio/DAC_CAPP', '/usb_audio/DAC_CAPM'} | set(CLOCKS)
victims -= BASE_HARD
log('nets taken out:', sorted(victims))
for v in victims:
    R.rip(v); R.ripcount[v] = 0
plan.mark_fixed(R)                                   # nine ground vias in the exposed pad
# N3: both vias of each VBUS pad pair carry the bus on B.Cu
for sx in (-2.45, 2.45):
    R.track('/power/VBUS', 1, [(cfg.USB_X + sx, 8.1), (cfg.USB_X + sx, 9.2)], 1.0)
# M3: master clock and bit clock on F.Cu only
victims -= set(CLOCKS)
for n in CLOCKS:      # the short pin-to-resistor pieces first
    for attempt in range(12):
        if not R.route_net(n, w=0.2, clr=0.2, via_cost=-1.0, layers=(0,), quiet=True):
            break
        R.failed.remove(n)
        lab, org, pl, access = R.groups(n)
        labels = sorted(set(pl.values())); cnt = collections.Counter(pl.values()); start = max(labels, key=lambda q: cnt[q])
        path = R.search(n, R.cells_of(n, lab, org, {start}), R.cells_of(n, lab, org, set(labels) - {start}), 0.2, 0.15, -1.0, (1.0, 1.0), full,
                        soft=True, layers=(0,))
        if not path:
            log('no F.Cu path for', n, '- routed with the other digital nets'); R.rip(n); victims.add(n); break
        vs = R.crossed(n, path, 0.2, 0.15) - R.hard
        for v in vs: R.rip(v)
        victims |= vs
        R.commit(n, path, 0.2)
    if n not in victims: R.hard.add(n)
    L, nv = plan.net_len(R, n)
    log('%-22s on F.Cu: %.1f mm, %d vias' % (n, L, nv))
R.hard |= set(cfg.BRANCH_NETS) - {'-7V8_B', '-7V8_C'}
# everything that was taken out, shortest first; supply and ground stubs through the fan-out
todo = sorted({v for v in victims if v not in R.hard} | {'-7V8_C'}, key=lambda n: plan.hpwl(R, n) if n in R.netpads else 0)
for n in todo:
    if n == cfg.GND or n in cfg.PLANE_NETS:
        continue
    R.route_net(n, quiet=True, **plan.params(n))
for n in [cfg.GND] + cfg.PLANE_NETS:
    R.fanout(n, quiet=True)
log('re-routed; failing:', sorted(set(R.failed)))
plan.ripup(R, 30, log)
plan.tidy(R, log)
# N6 / N10: nets with copper in the 2 mm ring around the Hi-Z through-hole pads (B.Cu) or within 2.5 mm of the slot edges are laid again
# with these areas closed; a net for which that finds no way keeps its old route (listed)
hiz = [R.id(n) for n in plan.HIZ]
wall = R.band.copy(); wall[1] |= R.ring[1]
cand = set()
for l in (0, 1):
    T = R.trk[l]
    cand |= {R.nname[int(v)] for v in np.unique(T[(T != 0) & wall[l] & ~np.isin(T, hiz)])}
cand -= R.hard | {cfg.GND} | set(cfg.PLANE_NETS)
kept = []
for n in sorted(cand):
    old = list(R.items[n])
    R.rip(n); R.ripcount[n] -= 1
    R.extra |= wall
    nf = len(R.failed)
    fails = R.route_net(n, quiet=True, **plan.params(n))
    del R.failed[nf:]
    R.extra[:] = R.band
    if fails:
        R.rip(n); R.ripcount[n] -= 1
        for it in old: R.add(n, tuple(it))
        kept.append(n)
log('ring / edge strips: %d nets laid again outside them, %d keep their route: %s' % (len(cand) - len(kept), len(kept), kept))
R.fanout(cfg.GND, w=0.3, maxlen=3.0, quiet=True); R.fanout(cfg.GND, w=0.2, clr=0.15, maxlen=12.0, quiet=True)
for n in cfg.PLANE_NETS:
    R.fanout(n, quiet=True)
log('total: %d tracks, %d vias, %.0f mm' % R.stats())
R.write(sys.argv[3]); R.dump(sys.argv[3][:-10] + '_route.json')
log('written; open:', sorted(set(R.failed)))
