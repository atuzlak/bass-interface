#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - last step of the routing: supply and ground pads that still have no connection to their plane
(no via site within reach) are joined to copper of their net that has one: on F.Cu without a via for the plane nets (a new via would be a
new seed for kicad-splitplane), on either layer for ground.

Usage: patch.py unrouted.kicad_pcb route.json out.kicad_pcb
"""
import sys, json
import numpy as np
import config as cfg, plan
from route import Router, N

R = Router(sys.argv[1])
for name, its in json.load(open(sys.argv[2])).items():
    for it in its:
        R.add(name, tuple(it))
plan.hiz_cost(R); plan.mark_fixed(R)
full = (slice(0, N), slice(0, N))
import os, route
if os.environ.get('PITCH'): route.VIA_PITCH = float(os.environ['PITCH'])      # last resort for a walled-in pin: vias closer than 1.1 mm
left = 0
for net in [cfg.GND] + cfg.PLANE_NETS:
    for attempt in range(20):
        lab, org, pl, access = R.groups(net)
        todo = [k for k, p in enumerate(R.netpads[net]) if pl[k] not in access]
        if not todo: break
        k = todo[0]; p = R.netpads[net][k]
        src = R.cells_of(net, lab, org, {pl[k]}); tgt = R.cells_of(net, lab, org, access)
        path = None
        for (w, clr) in ((0.3, 0.2), (0.2, 0.15), (0.15, 0.15)):
            path = R.search(net, src, tgt, w, clr, 30.0 if net == cfg.GND else -1.0, (1.0, 1.0), full, layers=(0, 1) if net == cfg.GND else (0,))
            if path: break
        if not path:                               # rip-up: through other nets' tracks at a cost, then lay those nets again
            R.hard = set(plan.HIZ) | {'USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM'} | set(plan.SWITCHING) | set(plan.VBUS) | set(plan.EARLY) | set(plan.I2S_NETS) | (set() if os.environ.get('PITCH') else set(plan.LED_NETS) | set(cfg.BRANCH_NETS))
            lay = (0, 1) if net == cfg.GND else (0,)
            path = R.search(net, src, tgt, 0.2, 0.15, 30.0 if net == cfg.GND else -1.0, (1.0, 1.0), full, soft=True, layers=lay)
            if path:
                w = 0.2
                victims = R.crossed(net, path, 0.2, 0.15) - R.hard
                for v in victims: R.rip(v)
                R.commit(net, path, w)
                print('joined', net, p['ref'], p['pin'], 'after ripping', sorted(victims))
                for v in victims:
                    if v in cfg.PLANE_NETS or v == cfg.GND: R.fanout(v, quiet=True)
                    else: R.route_net(v, quiet=True, **plan.params(v))
                plan.ripup(R, 20, lambda *a: print(*a))
                continue
        if not path:
            print('STILL OPEN:', net, p['ref'], p['pin'], round(p['x'], 2), round(p['y'], 2)); left += 1; break
        R.commit(net, path, w)
        print('joined', net, p['ref'], p['pin'], 'with a %.2f mm track of %d cells' % (w, len(path)))
print('unused escape stubs removed:', R.prune_stubs())
R.write(sys.argv[3]); R.dump(sys.argv[3][:-10] + '_route.json')
sys.exit(1 if left else 0)
