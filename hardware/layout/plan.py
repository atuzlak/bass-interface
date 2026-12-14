#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - the routing plan of the main board: what is routed, in which order, how wide,
on which layer, with which clearance.  route.py only executes it.

Usage: plan.py in.kicad_pcb out.kicad_pcb

Order (the reasons are in docs/05_layout_notes.md):
 1. USB D+ / D-: fixed geometry (90 ohm pair 0.25 / 0.15 mm on F.Cu over the ground plane), then the four connector pads
 2. Hi-Z input node (IN_TIP, IN_A, IN_HIZ): F.Cu only, no vias, 0.3 mm clearance; afterwards nothing else may come nearer than 0.8 mm
 3. boost converter loop and VBUS path: wide, short, F.Cu
 4. plane vias for every supply pin and bypass capacitor (the vias kicad-splitplane works from), ground vias of ICs and capacitors
 5. analog audio nets, shortest first, F.Cu preferred
 6. everything else, shortest first; long runs go to B.Cu
 7. connections that found no way: rip up what is in the way, route, re-route the ripped nets
 8. ground vias for the remaining ground pads
"""
import sys, time, math, collections
import numpy as np
from scipy import ndimage
import config as cfg, project
from route import Router, RES, N, ci

HIZ = ['/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ']
SWITCHING = ['/power/BOOST_SW', '/power/PUMP_X', '/power/VBOOST', '/power/VPUMP_N']
VBUS = ['/power/VBUS', '/power/VBUS_F', '/power/+5V_IN']
PLANE = cfg.PLANE_NETS
WIDE = {'/power/BOOST_SW': 0.4, '/power/VBOOST': 0.6, '/power/PUMP_X': 0.5, '/power/VPUMP_N': 0.5,
        '/power/VBUS': 1.0, '/power/VBUS_F': 1.0, '/power/+5V_IN': 1.0,        # 3 A trip current of the polyfuse pair (review R2-1)
        'VRAW_P': 0.5, 'VRAW_N': 0.5, '/headphone/VHP_P': 0.5, '/headphone/VHP_N': 0.5, '/headphone/VHP_PM': 0.5, '/headphone/VHP_NM': 0.5,
        '/headphone/HP_L': 0.5, '/headphone/HP_R': 0.5, '/headphone/HPA_OL': 0.5, '/headphone/HPA_OR': 0.5,
        '/power/V5A_IN': 0.3, '/power/V3A_IN': 0.4, '/power/V3A_M': 0.4, 'V_HOLD': 0.3, '/usb_audio/+1V1': 0.2,
        '/power/CM_BP': 0.3, '/power/CM_BN': 0.3,
        '+5V_L': 0.4, '+8V2_B': 0.4, '-7V8_B': 0.4, '-7V8_C': 0.3, '+5VA_M': 0.25, '+3V3_AD': 0.3}
EARLY = ['/usb_audio/QSPI_SS', '/usb_audio/QSPI_SD0', '/usb_audio/QSPI_SD1', '/usb_audio/QSPI_SD2', '/usb_audio/QSPI_SD3', '/usb_audio/QSPI_SCLK',
         '/usb_audio/XIN', '/usb_audio/XOUT', '/usb_audio/XTAL_O']
# master clock and bit clock: F.Cu only, no via, never ripped (checked by checks.py)
I2S_NETS = ['/usb_audio/MCU_MCLK', '/usb_audio/I2S_MCLK', '/usb_audio/I2S_BCK']
# word clock and data: F.Cu only where a planar path exists; the others are routed with the digital nets (they cross the clock lines)
I2S_TRY = ['/usb_audio/MCU_BCK', '/usb_audio/I2S_LRCK', '/usb_audio/MCU_LRCK', '/usb_audio/MCU_DIN', '/usb_audio/I2S_DIN', '/usb_audio/I2S_DO1', '/usb_audio/I2S_DO2',
           '/usb_audio/ADC1_DO', '/usb_audio/ADC2_DO']
LED_NETS = ['LED5_K', 'LED4_K', 'LED3_K', 'LED2_K', 'LED1_K', 'CONN_LED_K']
DIGITAL_SHEETS = ('/usb_audio/',)


def params(name):
    cls = project.CLASS_OF.get(name, 'Default')
    w = WIDE.get(name, project.WIDTH[cls])
    if cls == 'Audio':
        return dict(w=w, clr=0.2, via_cost=45.0, lm=(1.0, 1.15))
    if cls == 'Power':
        return dict(w=w, clr=0.2, via_cost=40.0, lm=(1.0, 1.0))
    if name.startswith(DIGITAL_SHEETS) or name in ('USB_DP', 'USB_DM'):
        return dict(w=min(w, 0.2) if name not in WIDE else w, clr=0.15, via_cost=25.0, lm=(1.0, 1.0))
    return dict(w=w, clr=0.2, via_cost=30.0, lm=(1.0, 1.0))


def hpwl(R, name):
    p = R.netpads[name]
    return max(q['x'] for q in p) - min(q['x'] for q in p) + max(q['y'] for q in p) - min(q['y'] for q in p)


def usb(R):
    """USB receptacle fan-out, ESD array, D+ / D- pair to the series resistors and on to the RP2040: drawn, not searched.
    Pad order at the receptacle (x): VBUS 84.55 | CC2 85.25 | D+ 86.25 | D- 86.75 | D+ 87.25 | D- 87.75 | CC1 88.25 | VBUS 89.45.
    The two D+ pads are joined on F.Cu behind the pads; the inner D- pad (A7) dives through one via pair on B.Cu (no copper under the
    metal shell).  U701 (USBLC6-2) is passed through: D+ column on the left, D- column on the right."""
    x, (y0, y1) = cfg.USB_PAIR_X, cfg.USB_PAIR_Y
    X = cfg.USB_X
    pad = lambda net, ref, pin: next((p['x'], p['y']) for p in R.netpads[net] if p['ref'] == ref and p['pin'] == pin)
    py = pad('USB_DP', 'J701', 'A6')[1]
    p6 = pad('USB_DP', 'U701', '6'); p4 = pad('USB_DM', 'U701', '4'); p5 = pad('/power/VBUS', 'U701', '5'); p2 = pad('GND', 'U701', '2')
    # D+ : left leg straight into the ESD column, right leg (A6) joins through a bar below the D- via
    R.track('USB_DP', 0, [(X - 0.75, py), (X - 0.75, 7.3), (p6[0], 7.3 + abs(X - 0.75 - p6[0])), p6], 0.2)
    R.track('USB_DP', 0, [(X + 0.25, py), (X + 0.25, 7.3), (X + 0.45, 7.5), (X + 0.45, 8.35), (X + 0.25, 8.55), (p6[0] + 0.2, 8.55), (p6[0], 8.75)], 0.2)
    # D- : outer pad (B7) straight into the ESD column; inner pad (A7) through a via, B.Cu, and a second via beside the column
    R.track('USB_DM', 0, [(X + 0.75, py), (X + 0.75, 7.3), (p4[0], 7.3 + abs(p4[0] - X - 0.75)), p4], 0.2)
    R.track('USB_DM', 0, [(X - 0.25, py), (X - 0.25, 7.9)], 0.2); R.via('USB_DM', X - 0.25, 7.9)
    c1 = pad('/power/CC1', 'J701', 'A5')
    R.track('/power/CC1', 0, [c1, (c1[0], 7.3), (c1[0] + 0.35, 7.65), (c1[0] + 0.35, 9.4)], 0.2)
    # VBUS: each pad pair straight down to two vias, the bus runs on B.Cu (1 mm); ESD array pin 5 through its own via
    for sx in (-2.45, 2.45):
        R.track('/power/VBUS', 0, [(X + sx, py), (X + sx, 9.2)], 0.5); R.via('/power/VBUS', X + sx, 8.1); R.via('/power/VBUS', X + sx, 9.2)
        R.track('/power/VBUS', 1, [(X + sx, 8.1), (X + sx, 9.2)], 1.0)       # B.Cu: both vias of the pad pair carry the bus
    R.via('/power/VBUS', p5[0], 9.25); R.track('/power/VBUS', 0, [(p5[0], 9.25), p5], 0.3)
    R.via('GND', p2[0], (p5[1] + p2[1]) / 2); R.track('GND', 0, [(p2[0], (p5[1] + p2[1]) / 2), p2], 0.3)
    for net, mnet, side, pins, rr, mpin in (('USB_DP', '/usb_audio/MCU_DP', -1, ('6', '1'), 'R621', '47'),
                                            ('USB_DM', '/usb_audio/MCU_DM', +1, ('4', '3'), 'R622', '46')):
        a = pad(net, 'U701', pins[0]); b = pad(net, 'U701', pins[1]); r2 = pad(net, rr, '2'); r1 = pad(mnet, rr, '1'); m = pad(mnet, 'U604', mpin)
        xp = x + side * 0.2
        d0 = abs(b[0] - xp)
        d1 = abs(r2[0] - xp)
        R.track(net, 0, [a, b, (b[0], y0 - d0), (xp, y0), (xp, r2[1] - 0.3 - d1), (r2[0], r2[1] - 0.3), r2], 0.25)
        dm = abs(r1[0] - m[0])
        R.track(mnet, 0, [r1, (r1[0], r1[1] + 0.45), (m[0], r1[1] + 0.45 + dm), m], 0.2)


def qspi(R):
    """the six flash lines, drawn: the three right-hand RP2040 pins (SD0, SCLK, SD3) go up into the right pad column of U605,
    the three left-hand pins (SD2, SD1, SS) run left below the flash and come back to its left pad column from outside.  No crossing, no via."""
    pad = lambda net, ref: next((p['x'], p['y']) for p in R.netpads['/usb_audio/' + net] if p['ref'] == ref)
    def tr(net, pts): R.track('/usb_audio/' + net, 0, pts, 0.2)
    m, f = pad('QSPI_SD0', 'U604'), pad('QSPI_SD0', 'U605'); tr('QSPI_SD0', [m, (m[0], f[1]), f])
    xr = f[0] + 0.975                                          # right edge of the flash pads
    m, f = pad('QSPI_SCLK', 'U604'), pad('QSPI_SCLK', 'U605')
    x1 = xr + 0.35; tr('QSPI_SCLK', [m, (m[0], 31.0), (x1, 31.0 - (x1 - m[0])), (x1, f[1] + 0.35), (xr, f[1]), f])
    m, f = pad('QSPI_SD3', 'U604'), pad('QSPI_SD3', 'U605')
    x2 = xr + 0.75; tr('QSPI_SD3', [m, (m[0], 31.2), (x2, 31.2 - (x2 - m[0])), (x2, f[1] + 0.75), (xr, f[1]), f])
    xl = pad('QSPI_SS', 'U605')[0] - 0.975                     # left edge of the flash pads
    for k, net in enumerate(('QSPI_SD2', 'QSPI_SD1', 'QSPI_SS')):
        m, f = pad(net, 'U604'), pad(net, 'U605')
        yh = 30.5 + 0.4 * k; xv = xl - 0.35 - 0.4 * k
        tr(net, [m, (m[0], yh + 0.4), (m[0] - 0.4, yh), (xv + 0.4, yh), (xv, yh - 0.4), (xv, f[1] + 0.4), (xv + 0.4, f[1]), f])


DRAWN = ['/usb_audio/MCU_DP', '/usb_audio/MCU_DM'] + ['/usb_audio/QSPI_' + s for s in ('SS', 'SD0', 'SD1', 'SD2', 'SD3', 'SCLK')]


def ep_vias(R, ref='U604'):
    """the nine ground via positions in the exposed pad of the RP2040 (1.1 mm pitch)"""
    q = next(q for q in R.netpads[cfg.GND] if q['ref'] == ref and q['hx'] > 1.0 and q['hy'] > 1.0)
    return [('v', round(q['x'] + dx, 2), round(q['y'] + dy, 2)) for dx in (-1.1, 0.0, 1.1) for dy in (-1.1, 0.0, 1.1)]


def mark_fixed(R):
    """after loading a routed state: the vias in the exposed pad may never be ripped"""
    R.fixed[cfg.GND] = [it for it in ep_vias(R)]
    for it in R.fixed[cfg.GND]:
        if it not in [tuple(x) for x in R.items.get(cfg.GND, [])]:
            R.add(cfg.GND, it)


def escape(R, ref, length):
    """straight stubs out of every connected pin of a fine-pitch package, so that no pin is walled in by its neighbours' tracks
    (not for the nets whose tracks are drawn); nine ground vias in the exposed pad, kept through every rip-up"""
    pads = [(n, q) for n, ps in R.netpads.items() for q in ps if q['ref'] == ref and not n.startswith('unconnected')]
    cx = sum(q['x'] for n, q in pads) / len(pads); cy = sum(q['y'] for n, q in pads) / len(pads)
    for n, q in pads:
        if q['hx'] > 1.0 and q['hy'] > 1.0:                      # exposed pad
            mark_fixed(R)
            continue
        if n in DRAWN:
            continue
        if q['hy'] > q['hx']:                                    # pad is long in y: pin on the top or bottom side
            s = -1 if q['y'] < cy else 1
            R.track(n, 0, [(q['x'], q['y']), (q['x'], round(q['y'] + s * length, 1))], 0.2)
        else:
            s = -1 if q['x'] < cx else 1
            R.track(n, 0, [(q['x'], q['y']), (round(q['x'] + s * length, 1), q['y'])], 0.2)


def escape_again(R, ref, length):
    """a ripped net of the RP2040 gets its escape stub back"""
    cx = sum(q['x'] for n, ps in R.netpads.items() for q in ps if q['ref'] == ref) / sum(1 for n, ps in R.netpads.items() for q in ps if q['ref'] == ref)
    cy = sum(q['y'] for n, ps in R.netpads.items() for q in ps if q['ref'] == ref) / sum(1 for n, ps in R.netpads.items() for q in ps if q['ref'] == ref)
    for n, ps in R.netpads.items():
        for q in ps:
            if q['ref'] != ref or n in DRAWN or n.startswith('unconnected') or R.items.get(n) or q['hx'] > 1.0: continue
            if q['hy'] > q['hx']:
                s = -1 if q['y'] < cy else 1
                R.track(n, 0, [(q['x'], q['y']), (q['x'], round(q['y'] + s * length, 1))], 0.2)
            else:
                s = -1 if q['x'] < cx else 1
                R.track(n, 0, [(q['x'], q['y']), (round(q['x'] + s * length, 1), q['y'])], 0.2)


def hiz_cost(R):
    """keep-away around the Hi-Z node for all other nets: a high cost, not a wall (their own pads stand next to the node)"""
    R.extra_ok = set(HIZ)
    R.ring = np.zeros((2, N, N), bool)
    for n in HIZ:
        i = R.id(n)
        m = (R.pad[0] == i) | (R.trk[0] == i)
        R.costmap[0][ndimage.distance_transform_edt(~m) * RES < 1.0] = 240
        m = R.pad[1] == i                           # B.Cu: the through-hole pads of the node (jack tip, film capacitor): a 2 mm ring without tracks
        R.ring[1] |= ndimage.distance_transform_edt(~m) * RES < 2.0 + 0.15
    R.costmap[1][R.ring[1]] = 240                   # as a cost for every search; as a wall (R.extra) where a net can be laid outside it


def ripup(R, rounds, log):
    """connections that found no way: search again with other nets' tracks passable at a cost, rip up what the path crosses, lay it, re-route
    the ripped nets.  A net that has been ripped costs more to cross each time, so the search does not swing between two solutions."""
    for rnd in range(rounds):
        failed = [n for n in dict.fromkeys(R.failed) if ':' not in n and n not in I2S_NETS]      # the I2S nets stay on F.Cu or stay open
        keep_open = [n for n in dict.fromkeys(R.failed) if n in I2S_NETS]
        R.failed = list(keep_open)
        if not failed: break
        for n in failed:
            p = params(n)
            if rnd >= 10 and p['w'] <= 0.25: p['w'] = 0.15          # last resort: the minimum track width of the design rules
            for attempt in range(8):
                lab, org, pl, access = R.groups(n)
                labels = sorted(set(pl.values()))
                if len(labels) <= 1: break
                cnt = collections.Counter(pl.values()); start = max(labels, key=lambda q: cnt[q])
                srcc = R.cells_of(n, lab, org, {start}); tgt = R.cells_of(n, lab, org, set(labels) - {start})
                path = R.search(n, srcc, tgt, p['w'], 0.15, p['via_cost'], p['lm'], R.window(n, margin=40.0), soft=True)
                if not path:
                    print('   no way even through other tracks:', n); break
                victims = R.crossed(n, path, p['w'], 0.15) - R.hard
                for v in victims:
                    R.rip(v)
                R.commit(n, path, p['w'])
                for v in victims:
                    if v in PLANE or v == cfg.GND:
                        R.fanout(v, quiet=True)
                    else:
                        R.route_net(v, quiet=True, **params(v))
            lab, org, pl, access = R.groups(n)
            if len(set(pl.values())) > 1: R.failed.append(n)
        log('rip-up round %d: still failing:' % (rnd + 1), sorted(set(R.failed)))


def net_len(R, n):
    return sum(math.hypot(it[4] - it[2], it[5] - it[3]) for it in R.items.get(n, []) if it[0] == 't'), sum(1 for it in R.items.get(n, []) if it[0] == 'v')


def tidy(R, log, factor=2.2):
    """every signal net whose copper is longer than `factor` x the half perimeter of its pads (and longer than 25 mm) is ripped and searched
    again with all other nets in place; the new route is kept only if it is complete and shorter"""
    better = tried = 0
    cand = []
    for n in list(R.items):
        if n in R.hard or n in PLANE or n == cfg.GND or n not in R.netpads or len(R.netpads[n]) < 2: continue
        L, v = net_len(R, n); h = hpwl(R, n)
        if L > 25 and L > factor * max(h, 5.0): cand.append((L / max(h, 5.0), n))
    for _, n in sorted(cand, reverse=True):
        old = list(R.items[n]); L0, v0 = net_len(R, n); tried += 1
        R.rip(n); R.ripcount[n] -= 1
        nf = len(R.failed)
        fails = R.route_net(n, quiet=True, **params(n))
        del R.failed[nf:]
        L1, v1 = net_len(R, n)
        if fails or L1 + 3 * v1 >= L0 + 3 * v0:
            R.rip(n); R.ripcount[n] -= 1
            for it in old: R.add(n, tuple(it))
        else:
            better += 1
    log('tidy pass: %d nets tried, %d shortened' % (tried, better))


def run(src, dst):
    t0 = time.time()
    R = Router(src)
    log = lambda *a: print('[%5.0f s]' % (time.time() - t0), *a, flush=True)
    nets = [n for n in R.netpads if len(R.netpads[n]) > 1 and not n.startswith('unconnected')]

    # 1 ---- USB
    usb(R)
    for n in ('USB_DP', 'USB_DM'):
        R.route_net(n, w=0.2, clr=0.15, via_cost=8.0, lm=(1.0, 1.0))
    R.route_net('/usb_audio/MCU_DP', w=0.2, clr=0.15); R.route_net('/usb_audio/MCU_DM', w=0.2, clr=0.15)
    for n in ('/power/CC1', '/power/CC2'):
        R.route_net(n, w=0.2, clr=0.2)
    R.route_net('/power/VBUS', w=1.0, clr=0.2, via_cost=60.0, lm=(3.0, 1.0))
    # flash and crystal: short, straight from the RP2040 pins, before any supply via can stand in their way
    escape(R, 'U604', 1.0)
    for u in ('U601', 'U602', 'U603'):
        escape(R, u, 0.6)
    qspi(R)
    for n in EARLY:
        R.route_net(n, w=0.2, clr=0.15, via_cost=25.0)
    # I2S: master clock, bit clock, word clock and the data lines on F.Cu ONLY, directly over the ground plane, no via (review M3)
    I2S = list(I2S_NETS)
    for n in I2S_NETS:
        R.route_net(n, w=0.2, clr=0.2, via_cost=-1.0, layers=(0,))
    for n in I2S_TRY:
        if R.route_net(n, w=0.2, clr=0.15, via_cost=-1.0, layers=(0,), quiet=True):
            R.rip(n); R.ripcount[n] = 0; R.failed.remove(n)        # no planar path: later, with the other digital nets
            if n.startswith('/usb_audio/MCU_') or True:
                pass
        else:
            I2S.append(n)
    escape_again(R, 'U604', 1.0)
    R.route_net('/usb_audio/+1V1', w=0.2, clr=0.15, via_cost=10.0)
    log('USB, flash, crystal, I2S done; failed:', R.failed)
    # 2 ---- Hi-Z node
    R.extra_ok = set(HIZ)
    for n in HIZ:
        R.route_net(n, w=0.25, clr=0.3, via_cost=-1.0, layers=(0,))
    hiz_cost(R)
    R.hard = set(HIZ) | {'USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM'} | set(SWITCHING) | set(VBUS) | set(EARLY) | set(I2S)
    log('Hi-Z done, failed so far:', R.failed)
    # 3 ---- switching loop and VBUS path
    for n in SWITCHING + VBUS[1:]:
        R.route_net(n, w=WIDE[n], clr=0.15 if n == '/power/BOOST_SW' else 0.2, via_cost=60.0, layers=(0, 1))
    log('boost / VBUS done, failed so far:', R.failed)
    # 4 ---- plane vias: bypass capacitors first, then the rest; ground vias of ICs and capacitors
    caps = {p['ref'] for n in PLANE for p in R.netpads[n] if p['ref'].startswith('C')}
    for n in PLANE:
        R.fanout(n, w=0.4 if n == '+5V' else 0.3, refs=caps)
    for n in PLANE:
        R.fanout(n, w=0.4 if n == '+5V' else 0.3)
    supply = set(PLANE) | set(cfg.BRANCH_NETS) | {'VRAW_P', 'VRAW_N', '/power/VBOOST', '/power/VPUMP_N', '/headphone/VHP_P', '/headphone/VHP_N', '/usb_audio/+1V1'}
    bypass = {q['ref'] for n in supply for q in R.netpads[n] if q['ref'].startswith('C')}
    gnd_first = {p['ref'] for p in R.netpads[cfg.GND] if p['ref'][0] == 'U' or p['ref'] in bypass or p['ref'].startswith(('D70', 'Y', 'Q70'))}
    R.fanout(cfg.GND, w=0.3, maxlen=4.0, refs=gnd_first, quiet=True)
    log('plane vias done: %d tracks, %d vias' % R.stats()[:2])
    # 4b ---- supply branches and the other supply tracks: the backbone on B.Cu, laid before the signals and not ripped for them
    BACKBONE = list(cfg.BRANCH_NETS) + ['VRAW_P', 'VRAW_N', '/headphone/VHP_P', '/headphone/VHP_N', '/headphone/VHP_PM', '/headphone/VHP_NM', 'V_HOLD']
    for n in BACKBONE:
        R.route_net(n, w=WIDE.get(n, 0.4), clr=0.2, via_cost=15.0, lm=(1.6, 1.0))
    R.hard |= set(BACKBONE)
    # 4c ---- the six LED lines to the panel header: slow DC lines, laid as a bundle on B.Cu along the front edge before the pot pins are fenced in
    LEDS = ['LED5_K', 'LED4_K', 'LED3_K', 'LED2_K', 'LED1_K', 'CONN_LED_K']
    for n in LEDS:
        R.route_net(n, w=0.2, clr=0.2, via_cost=20.0, lm=(1.8, 1.0))
    R.sticky |= set(LEDS)                         # DC lines: they keep their bundle; crossing it in a rip-up search costs as much as it can
    log('supply branches done; failed:', R.failed)
    # 5 / 6 ---- signals
    done = set(HIZ + SWITCHING + VBUS + ['USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM']) | set(PLANE) | {cfg.GND} | set(BACKBONE) | set(EARLY) | {'/power/CC1', '/power/CC2'} | set(LEDS) | set(I2S) | {'/usb_audio/+1V1'}
    audio = sorted([n for n in nets if n not in done and project.CLASS_OF.get(n) == 'Audio'], key=lambda n: hpwl(R, n))
    clocks = []
    rest = sorted([n for n in nets if n not in done and n not in audio and n not in clocks], key=lambda n: hpwl(R, n))
    order = clocks + audio + rest
    for n in order:
        R.route_net(n, **params(n))
    log('first pass done: %d tracks, %d vias, %.0f mm; failed:' % R.stats(), sorted(set(R.failed)))
    # 7 ---- rip-up and retry
    ripup(R, 30, log)
    # 7b ---- tidy: nets that came out much longer than they need to be are taken out and laid again on the finished board
    tidy(R, log)
    # 8 ---- remaining ground pads
    R.fanout(cfg.GND, w=0.3, maxlen=3.0, quiet=True)
    f = R.fanout(cfg.GND, w=0.2, clr=0.15, maxlen=12.0)                 # second chance for the pads that found no via site nearby
    log('ground vias: %d pads without a via of their own (left to the F.Cu / B.Cu ground fill)' % f)
    for n in PLANE:
        R.fanout(n)
    log('total: %d tracks, %d vias, %.0f mm' % R.stats())
    R.write(dst)
    R.dump(dst[:-10] + '_route.json')
    log('written', dst, 'open:', sorted(set(R.failed)))


def repair(src, route_json, dst, drc_json):
    """second stage: take the routed state, rip the signal nets that KiCad's DRC reports (clearance, shorts, open connections), route them again"""
    import json, re
    t0 = time.time()
    log = lambda *a: print('[%5.0f s]' % (time.time() - t0), *a, flush=True)
    R = Router(src)
    for name, its in json.load(open(route_json)).items():
        for it in its:
            R.add(name, tuple(it))
    hiz_cost(R); mark_fixed(R)
    R.hard = set(HIZ) | {'USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM'} | set(SWITCHING) | set(VBUS) | set(EARLY) | set(cfg.BRANCH_NETS) | set(I2S_NETS) | set(LED_NETS)
    d = json.load(open(drc_json))
    bad = collections.Counter()
    for key in ('violations', 'unconnected_items'):
        for v in d.get(key, []):
            if v['type'] not in ('clearance', 'shorting_items', 'unconnected_items', 'hole_clearance', 'solder_mask_bridge', 'tracks_crossing'): continue
            for it in v['items']:
                m = re.search(r'\[([^\]]+)\]', it['description'])
                if m: bad[m.group(1)] += 1
    todo = [n for n in bad if n in R.netpads and len(R.netpads[n]) > 1 and n not in PLANE and n != cfg.GND and n not in R.hard]
    log('nets named by the DRC:', dict(bad), '-> re-routing', todo)
    for n in todo:
        R.rip(n)
    for n in todo:
        R.route_net(n, quiet=True, **params(n))
    for n in [cfg.GND] + PLANE:
        if n in bad:
            R.fanout(n, quiet=True)
    ripup(R, 30, log)
    R.fanout(cfg.GND, w=0.3, maxlen=3.0, quiet=True)
    R.fanout(cfg.GND, w=0.2, clr=0.15, maxlen=12.0)
    for n in PLANE:
        R.fanout(n)
    log('total: %d tracks, %d vias, %.0f mm' % R.stats())
    R.write(dst); R.dump(dst[:-10] + '_route.json')
    log('written', dst, 'open:', sorted(set(R.failed)))


if __name__ == '__main__':
    if sys.argv[1] == 'repair':
        repair(*sys.argv[2:6])
    else:
        run(sys.argv[1], sys.argv[2])
