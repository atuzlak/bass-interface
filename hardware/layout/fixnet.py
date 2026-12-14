#!/usr/bin/env python3
"""fixnet.py unrouted route.json out net [net ...] - lays the named nets (again) on a routed state, with rip-up if needed"""
import sys, json, time
import config as cfg, plan
from route import Router
R = Router(sys.argv[1])
for name, its in json.load(open(sys.argv[2])).items():
    if name in R.netpads:
        for it in its: R.add(name, tuple(it))
plan.hiz_cost(R); plan.mark_fixed(R); R.extra |= R.band
R.hard = set(plan.HIZ) | {'USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM'} | set(plan.SWITCHING) | set(plan.VBUS) | set(plan.EARLY) | set(plan.I2S_NETS)
R.hard |= (set(cfg.BRANCH_NETS) | {'VRAW_P', 'VRAW_N', 'V_HOLD', '/headphone/VHP_P', '/headphone/VHP_N', 'BASS', 'BUF_OUT', 'VOL_L', 'VOL_R', 'MIX_L', 'MIX_R'}) - set(sys.argv[4:])
t0 = time.time(); log = lambda *a: print('[%5.0f s]' % (time.time() - t0), *a, flush=True)
import os, route
if os.environ.get('PITCH'): route.VIA_PITCH = float(os.environ['PITCH'])      # last resort for a walled-in pin: vias closer than 1.1 mm
for n in sys.argv[4:]:
    R.rip(n); R.ripcount[n] = 0
    f = R.route_net(n, quiet=True, **plan.params(n)); log(n, 'failed pieces' if f else 'routed', plan.net_len(R, n))
plan.ripup(R, 30, log)
R.write(sys.argv[3]); R.dump(sys.argv[3][:-10] + '_route.json'); log('open:', sorted(set(R.failed)))
