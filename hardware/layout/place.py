#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - component placement of the main board (PCB phase).

Why own code: there is no placement tool that runs headless on a KiCad board (KiCad's own placement is interactive; the
awesome-kicad list has none).  What is decided by hand is in this file: the floor plan (REGIONS), the position and
orientation of every IC and of the parts whose position matters electrically (ANCHOR), which parts belong together
(GROUP).  The rest is mechanical: every remaining part is put at the free position nearest to the pins it connects to
(bypass capacitors: at their IC's supply pin), inside the region of its block.

Usage: place.py [out.json]   -> out/pcb/placement.json {ref: [x, y, rot]} in BOARD coordinates, and placement.png
"""
import json, math, re, sys, collections
import numpy as np
import config as cfg, fplib, netlist

RES = 0.1
NX, NY = int(cfg.W / RES), int(cfg.H / RES)
GAP = 0.20                      # free distance kept between courtyards (routing channels, via room)
POWER = set(cfg.PLANE_NETS) | set(cfg.BRANCH_NETS) | {cfg.GND, 'VRAW_P', 'VRAW_N', '/headphone/VHP_P', '/headphone/VHP_N', 'V_HOLD'}

# ---------------------------------------------------------------------------------------------------- floor plan
# rear edge (y = 0): XLR | ground lift | LINE L | LINE R | (boost) | USB-C        front edge (y = 100): bass in | Gain | Mix | header | Volume | phones
REGIONS = {
    'input':  [(21.8, 62.0, 40.5, 86.4)],
    # plane-aware sub-regions (In2.Cu): +8V2 consumers stand left of x = 32, -7V8 consumers right of it, from the regulators to U101
    'inp_p':  [(21.8, 62.0, 31.4, 86.4)], 'inp_n': [(32.6, 62.0, 40.5, 86.4)],
    'met_p':  [(22.0, 43.9, 31.4, 61.6)], 'met_n': [(32.6, 43.9, 38.0, 61.6)],
    'railp':  [(13.0, 32.4, 31.4, 41.5)], 'railn': [(32.6, 32.4, 38.9, 41.5), (30.4, 24.0, 38.9, 32.4)],
    'dac':    [(62.6, 43.9, 75.0, 61.0)],
    'reg33':  [(73.3, 27.2, 76.4, 41.0)],
    'meter':  [(2.2, 43.9, 38.0, 61.6)],
    'mix':    [(40.9, 66.0, 62.0, 86.4), (53.7, 86.4, 59.4, 90.6)],
    'hp':     [(62.4, 58.0, 97.8, 75.6), (62.4, 75.6, 78.2, 86.4), (75.4, 47.5, 97.8, 58.0)],
    'line':   [(39.4, 25.0, 72.9, 34.5)],
    'di':     [(2.2, 23.6, 39.0, 32.2), (28.7, 5.0, 38.9, 23.6)],
    'rails':  [(2.2, 32.4, 38.9, 41.5)],     # y 41.6 ... 43.9, x 2 ... 38 stays free: product name on the silkscreen
    'sup':    [(38.4, 43.9, 51.5, 66.0), (2.2, 62.0, 21.6, 75.6)],
    'adc':    [(51.9, 34.9, 62.3, 57.6), (62.3, 34.9, 75.0, 43.7), (39.4, 34.9, 51.9, 43.5), (51.7, 57.6, 62.2, 66.0), (41.0, 58.0, 62.2, 70.0)],
    'mcu':    [(75.4, 27.4, 97.8, 57.6)],
    'pwrin':  [(82.0, 8.0, 97.8, 27.0), (92.7, 2.2, 97.8, 8.0)],
    'boost':  [(73.3, 1.0, 81.6, 27.0), (81.6, 13.5, 91.0, 27.0), (73.3, 27.0, 75.2, 33.5)],
    'tp':     [(2.2, 1.0, 97.8, 61.5), (41.0, 61.5, 97.8, 99.0)],
    'any':    [(2.2, 1.0, 97.8, 99.0)],
}
SHEET_GROUP = {'/input/': 'input', '/meter/': 'meter', '/mix_monitor/': 'mix', '/headphone/': 'hp', '/outputs/': 'line',
               '/usb_audio/': 'mcu', '/power/': 'rails', '/supervisor/': 'sup', '/front_panel/': 'mix'}


def refs(spec):
    out = []
    for part in spec.split():
        m = re.match(r'([A-Z]+)(\d+)-(\d+)$', part)
        if m:
            out += [f'{m.group(1)}{i}' for i in range(int(m.group(2)), int(m.group(3)) + 1)]
        else:
            out.append(part)
    return out


GROUP = {}
for g, spec in {
    'input': 'R201-205 D201 C201',                                              # meter rectifier around U101C/D
    'di': 'C505-511 D505-508 R509-520',
    'adc': 'U601 U602 C601-620 D601-604 R601-613 R627 R628 U705 C728-730 R713 TP705 NT704',
    'dac': 'U603 C621-629 R614-619 U703 C707 C708 R705 TP707',
    'reg33': 'U702 C706 C705 R704',
    'inp_p': 'C103 C105', 'inp_n': 'C104 C106 TP704', 'met_p': 'C202', 'met_n': 'C203',
    'railp': 'Q702 C723 C724 R711 TP703 NT702', 'railn': 'Q703 C726 C727 R712 NT703 NT706',
    'pwrin': 'U701 C701 F701 F702 FB701 FB704 C702 Q701 C703 C704 R703 D701 R701 R702 NT701',
    'boost': 'U704 L701 D702-704 C709-721 R706-710 FB702 FB703 TP708',
    'mcu': 'TP706 NT705',
    'sup': 'D705 R714 C731 C732',
    'hp': 'R305-310 C305 C306',                                                 # headphone gain divider at the amplifier input
}.items():
    for r in refs(spec):
        GROUP[r] = g

# ref: (x, y, rot) - decided by hand (board coordinates)
ANCHOR = {
    'U101': (31.2, 74.6, 0),      # pin 3 (Hi-Z) on the jack side, pins 5-7 towards the Gain pot, meter rectifier pins on the right
    'C102': (23.8, 80.9, 90),     # film capacitor between the tip pad and U101 pin 3
    'U301': (51.6, 77.6, 0),      # Mix followers on the Mix pot side, Volume followers on the Volume pot side
    'U401': (79.6, 60.4, 0),      # DIP-8 behind the headphone jack
    'C407': (93.3, 62.6, 90),     # 470 uF reservoirs next to the amplifier's supply pins
    'C409': (70.0, 70.8, 90),
    'U601': (58.2, 44.4, 90),     # ADCs: analog pins to the left (analog side), clocks to the right (MCU)
    'U602': (58.2, 55.2, 90),
    'U603': (68.4, 50.6, 0),      # DAC: outputs on the left, I2S on the right
    'U604': (85.8, 36.0, 0),      # RP2040: USB pins towards the receptacle, I2S pins towards the converters
    'U605': (81.6, 27.4, 0),      # flash directly above the QSPI pins, in the orientation in which all six lines reach it without crossing
    'Y601': (85.8, 43.8, 0),
    # boost converter in the rear pocket between LINE R and USB, 75 mm from the Hi-Z node.  Switching loop by hand:
    # SW pin 5 -> D702 anode (2 mm) -> cathode -> C713 -> GND pin 4;  L701 between the VIN pins and the SW pin;  C709 at VIN
    'U704': (76.3, 12.0, 0), 'L701': (81.7, 12.6, 270), 'D702': (78.0, 16.8, 0), 'C713': (74.2, 15.6, 90), 'C714': (74.2, 19.2, 270),
    'C709': (79.8, 8.6, 180),
    # inverter on the switch node: C718 at the inductor's SW pad, D703 to ground, D704 and C719 beside it
    'C718': (81.7, 17.4, 270), 'D703': (81.7, 21.6, 90), 'D704': (78.0, 19.3, 180), 'C719': (76.6, 22.3, 90),
    'U701': (87.0, 11.6, 90),     # USB ESD array directly behind the receptacle, flow-through: D+ column left, D- column right
    'R621': (86.2, 24.0, 90),     # USB series resistors in line with the pair, 8 mm before the RP2040 pins 47 / 46 (the flash lines pass below them)
    'R622': (87.8, 24.0, 90),
    'C722': (9.0, 38.8, 90),     # capacitance multiplier filters
    'C725': (18.6, 38.8, 90),
    'C639': (83.8, 23.6, 0),      # 100 nF of the flash, at its supply pin 8
    'U702': (74.9, 31.4, 90),     # +3V3 regulator on the border of the +5V and +3V3 areas: input pin towards the +5V side (rear)
    'R704': (74.9, 28.6, 0),      # feed of the DAC regulator, +5V end in the +5V area
    'U201': (32.0, 56.6, 180),    # TL072: V+ pin on the +8V2 side (left), V- pin on the -7V8 side
    'C731': (45.0, 60.6, 90),     # mute hold-up reservoir at the mute drivers
    'C505': (34.4, 27.9, 0),      # DI coupling capacitors behind the XLR pins
    'C507': (26.4, 27.9, 0),
}
# free ring kept around fine-pitch packages for the escape of their pins (mm beyond the courtyard)
ESCAPE = {'U604': 1.3, 'U603': 0.25, 'U601': 0.15, 'U602': 0.15}
BIGFIRST = ('U', 'L', 'Y', 'X')
# placed first, in this order: the Hi-Z node, the boost converter's switching loop, the USB series resistors, the crystal
PRIORITY = refs('TP703 TP704 TP705 TP706 TP707 TP708 NT701 NT702 NT703 NT704 NT705 NT706 C706 C705 R706 U703 U705 R102 R101 C101 C103 Q101 Q102 R103 R104 R105 C104 C613 C615 C618 C620 C621 C624 C625 C626 C707 C708 C641 C642 C643 C710 R708 R709 C715 R710 R707 C712 C711 FB702 C716 C717 FB703 C720 C721 C630 C631 R620')


# ---------------------------------------------------------------------------------------------------- geometry
def rot(lx, ly, a):
    a = a % 360
    if a == 0: return lx, ly
    if a == 90: return ly, -lx
    if a == 180: return -lx, -ly
    return -ly, lx


def court(fp, x, y, a):
    x0, y0, x1, y1 = fplib.geom(fp)['bbox']
    pts = [rot(px, py, a) for px in (x0, x1) for py in (y0, y1)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return x + min(xs), y + min(ys), x + max(xs), y + max(ys)


def padpos(fp, x, y, a):
    out = {}
    for p in fplib.geom(fp)['pads']:
        gx, gy = rot(p[1], p[2], a)
        out.setdefault(p[0], []).append((x + gx, y + gy))
    return out


class Placer:
    def __init__(self):
        self.comps, self.nets = netlist.load(cfg.NETLIST)
        self.pn = collections.defaultdict(dict)          # ref -> pin -> net
        for n, nodes in self.nets.items():
            for r, p, f in nodes:
                self.pn[r][p] = n
        self.occ = np.zeros((NY, NX), bool)
        self.place = {}
        self.netpads = collections.defaultdict(list)     # net -> [(x, y, ref)]
        self.decap_count = collections.Counter()
        self.reg_mask = {}
        for g, rects in REGIONS.items():
            m = np.zeros((NY, NX), bool)
            for (x0, y0, x1, y1) in rects:
                m[int(y0 / RES):int(y1 / RES), int(x0 / RES):int(x1 / RES)] = True
            self.reg_mask[g] = m

    def keepouts(self):
        for (x0, y0, x1, y1) in cfg.KEEPOUT_PARTS:
            self.occ[int(y0 / RES):int(y1 / RES), int(x0 / RES):int(x1 / RES)] = True

    def group(self, ref):
        if ref in GROUP: return GROUP[ref]
        if ref.startswith('TP'): return 'tp'
        return SHEET_GROUP[self.comps[ref]['sheet']]

    def stamp(self, ref, x, y, a):
        fp = self.comps[ref]['fp']
        x0, y0, x1, y1 = court(fp, x, y, a)
        m = GAP / 2 + ESCAPE.get(ref, 0.0)
        i0, j0 = max(0, int(math.floor((x0 - m) / RES))), max(0, int(math.floor((y0 - m) / RES)))
        i1, j1 = min(NX, int(math.ceil((x1 + m) / RES))), min(NY, int(math.ceil((y1 + m) / RES)))
        self.occ[j0:j1, i0:i1] = True
        self.place[ref] = [round(x, 3), round(y, 3), a]
        for pin, pts in padpos(fp, x, y, a).items():
            n = self.pn[ref].get(pin)
            if n:
                for (px, py) in pts:
                    self.netpads[n].append((px, py, ref))

    def unstamp_all_and_restamp(self, skip):
        self.occ[:] = False
        self.keepouts()
        for (fx, fy) in cfg.FIDUCIALS:
            self.occ[int((fy - 1.6) / RES):int((fy + 1.6) / RES), int((fx - 1.6) / RES):int((fx + 1.6) / RES)] = True
        old = dict(self.place); self.place = {}; self.netpads.clear()
        for r, (x, y, a) in old.items():
            if r != skip:
                self.stamp(r, x, y, a)

    def free(self, fp, x, y, a, mask):
        x0, y0, x1, y1 = court(fp, x, y, a)
        if x0 < cfg.STRIP or x1 > cfg.W - cfg.STRIP or y0 < 0.6 or y1 > cfg.H - 0.6:
            return False
        i0, j0 = int(math.floor((x0 - GAP / 2) / RES)), int(math.floor((y0 - GAP / 2) / RES))
        i1, j1 = int(math.ceil((x1 + GAP / 2) / RES)), int(math.ceil((y1 + GAP / 2) / RES))
        if self.occ[j0:j1, i0:i1].any():
            return False
        return bool(mask[j0:j1, i0:i1].all())

    def decap_pin(self, ref):
        """bypass capacitor (rail to ground): the IC supply pin it belongs to, or None"""
        if not ref.startswith('C'): return None
        nets = list(self.pn[ref].values())
        if len(nets) != 2 or cfg.GND not in nets: return None
        rail = [n for n in nets if n != cfg.GND][0]
        if rail not in POWER and not rail.endswith('+1V1') and 'VREF' not in rail: return None
        g = self.group(ref)
        cands = []
        for (px, py, r) in self.netpads.get(rail, []):
            if r.startswith('U') and r in self.place:
                same = 0 if self.group(r) == g else 1
                cands.append((same, self.decap_count[(r, round(px, 2), round(py, 2))], r, px, py))
        if not cands: return None
        cands.sort()
        return rail, cands[0]

    def targets(self, ref):
        """list of (pin, weight, [(x, y)] candidate points) the part is attracted to"""
        out = []
        dc = self.decap_pin(ref)
        for pin, n in self.pn[ref].items():
            if n.startswith('unconnected'): continue
            if dc and n == dc[0]:
                out.append((pin, 3.0, [(dc[1][3], dc[1][4])]))
            elif n in POWER:
                continue
            else:
                pts = [(x, y) for (x, y, r) in self.netpads.get(n, []) if r != ref]
                if pts:
                    w = 1.0 if len(self.nets[n]) <= 6 else 0.5
                    out.append((pin, w, pts))
        return out, dc

    def best(self, ref):
        """free position (0.2 mm grid, four orientations) with the smallest distance to what the part connects to"""
        fp = self.comps[ref]['fp']
        g = self.group(ref)
        tg, dc = self.targets(ref)
        pads0 = {p[0]: (p[1], p[2]) for p in fplib.geom(fp)['pads']}
        if tg:
            cx = sum(sum(q[0] for q in pts) / len(pts) for _, _, pts in tg) / len(tg)
            cy = sum(sum(q[1] for q in pts) / len(pts) for _, _, pts in tg) / len(tg)
        else:
            rs = REGIONS[g][0]; cx, cy = (rs[0] + rs[2]) / 2, (rs[1] + rs[3]) / 2
        step = 2                                            # cells
        ix = np.arange(0, NX, step); iy = np.arange(0, NY, step)
        X, Y = np.meshgrid(ix * RES, iy * RES)
        best = None
        for mask_name in (g, 'any'):
            bad = self.occ | ~self.reg_mask[mask_name]
            S = np.zeros((NY + 1, NX + 1), np.int32); S[1:, 1:] = bad.cumsum(0).cumsum(1)
            for a in (0, 90, 180, 270):
                x0, y0, x1, y1 = court(fp, 0, 0, a)
                a0, a1 = int(math.floor((x0 - GAP / 2) / RES)), int(math.ceil((x1 + GAP / 2) / RES))
                b0, b1 = int(math.floor((y0 - GAP / 2) / RES)), int(math.ceil((y1 + GAP / 2) / RES))
                I0, I1 = ix[None, :] + a0, ix[None, :] + a1
                J0, J1 = iy[:, None] + b0, iy[:, None] + b1
                ok = (I0 >= 0) & (I1 <= NX) & (J0 >= 0) & (J1 <= NY)
                ok = ok & (X + x0 >= cfg.STRIP) & (X + x1 <= cfg.W - cfg.STRIP) & (Y + y0 >= 0.6) & (Y + y1 <= cfg.H - 0.6)
                I0c, I1c, J0c, J1c = np.clip(I0, 0, NX), np.clip(I1, 0, NX), np.clip(J0, 0, NY), np.clip(J1, 0, NY)
                tot = S[J1c, I1c] - S[J0c, I1c] - S[J1c, I0c] + S[J0c, I0c]
                ok = ok & (tot == 0)
                if not ok.any(): continue
                c = 0.05 * (np.abs(X - cx) + np.abs(Y - cy))
                for pin, w, pts in tg:
                    lx, ly = pads0[pin]; gx, gy = rot(lx, ly, a)
                    d = None
                    for qx, qy in pts:
                        dd = np.abs(X + gx - qx) + np.abs(Y + gy - qy)
                        d = dd if d is None else np.minimum(d, dd)
                    c = c + w * d
                c = np.where(ok, c, 1e9)
                k = int(np.argmin(c)); jj, ii = divmod(k, c.shape[1])
                if c[jj, ii] < 1e8 and (best is None or c[jj, ii] < best[0]):
                    best = (float(c[jj, ii]), float(X[jj, ii]), float(Y[jj, ii]), a)
            if best is not None:
                if mask_name == 'any' and g != 'any':
                    print('  OVERFLOW', ref, 'group', g, '-> placed outside its region at', best[1:3])
                break
        if best is None:
            raise RuntimeError('no room for ' + ref)
        if dc:
            self.decap_count[(dc[1][2], round(dc[1][3], 2), round(dc[1][4], 2))] += 1
        return best

    def score(self, ref):
        s = 0
        for pin, n in self.pn[ref].items():
            if n in POWER or n.startswith('unconnected'): continue
            if any(r != ref for (_, _, r) in self.netpads.get(n, [])):
                s += 1
        return s

    def run(self):
        for ref, (x, y, a) in cfg.FIXED.items():
            self.stamp(ref, x, y, a)
        self.keepouts()
        for (fx, fy) in cfg.FIDUCIALS:                      # fiducials: 3.2 mm squares kept free
            self.occ[int((fy - 1.6) / RES):int((fy + 1.6) / RES), int((fx - 1.6) / RES):int((fx + 1.6) / RES)] = True
        for ref, (x, y, a) in ANCHOR.items():
            if not self.free(self.comps[ref]['fp'], x, y, a, self.reg_mask['any']):
                print('  ANCHOR OVERLAP', ref)
            self.stamp(ref, x, y, a)
        todo = [r for r in self.comps if r not in self.place]
        tps = [r for r in todo if r.startswith('TP')]
        todo = [r for r in todo if not r.startswith('TP')]
        cval = lambda r: self.comps[r]['value']
        for r in PRIORITY:
            (todo if r in todo else tps).remove(r)
            c, x, y, a = self.best(r)
            self.stamp(r, x, y, a)
        while todo:
            # bypass capacitors of placed ICs first (100 nF before the larger ones), then by connectivity
            def key(r):
                dc = self.decap_pin(r)
                big = r.startswith(BIGFIRST) or 'CP_Radial' in self.comps[r]['fp'] or 'DIP' in self.comps[r]['fp']
                return (0 if big else 1, 0 if (dc and cval(r).startswith('100n')) else 1, 0 if dc else 1, -self.score(r), r)
            todo.sort(key=key)
            r = todo.pop(0)
            c, x, y, a = self.best(r)
            self.stamp(r, x, y, a)
        for r in sorted(tps):
            c, x, y, a = self.best(r)
            self.stamp(r, x, y, a)

    def refine(self, passes=1):
        """take each free part out and put it back with all its neighbours in place"""
        for _ in range(passes):
            moved = 0
            for r in list(self.place):
                if r in cfg.FIXED or r in ANCHOR or r in PRIORITY: continue
                old = self.place[r]
                self.unstamp_all_and_restamp(r)
                c, x, y, a = self.best(r)
                self.stamp(r, x, y, a)
                if abs(x - old[0]) + abs(y - old[1]) > 0.05 or a != old[2]:
                    moved += 1
            print('refine pass: moved', moved)

    def wirelength(self):
        tot = 0
        for n, pts in self.netpads.items():
            if n in POWER or len(pts) < 2: continue
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            tot += max(xs) - min(xs) + max(ys) - min(ys)
        return tot


def draw(pl, path):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=(20, 20))
    ax.add_patch(Rectangle((0, 0), cfg.W, cfg.H, fc='#f4f4f4', ec='k'))
    cols = {'input': '#e41a1c', 'meter': '#ff7f00', 'mix': '#984ea3', 'hp': '#377eb8', 'line': '#4daf4a', 'di': '#a65628', 'rails': '#f781bf',
            'sup': '#999999', 'tp': '#555555', 'inp_p': '#e41a1c', 'inp_n': '#e41a1c', 'met_p': '#ff7f00', 'met_n': '#ff7f00', 'railp': '#f781bf', 'railn': '#f781bf', 'dac': '#008080', 'reg33': '#b8860b', 'adc': '#17becf', 'mcu': '#1b3d6e', 'pwrin': '#b8860b', 'boost': '#000000', 'any': '#555555'}
    for g, rects in REGIONS.items():
        if g == 'any': continue
        for (x0, y0, x1, y1) in rects:
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=cols[g], alpha=0.07, ec=cols[g], lw=0.5))
    for r, (x, y, a) in pl.place.items():
        fp = pl.comps[r]['fp']
        x0, y0, x1, y1 = court(fp, x, y, a)
        g = pl.group(r)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec=cols[g], lw=0.8))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, r, fontsize=4.2 if (x1 - x0) < 5 else 7, ha='center', va='center', color=cols[g])
        for pin, pts in padpos(fp, x, y, a).items():
            for (px, py) in pts:
                ax.plot([px], [py], '.', ms=1.5, color='k')
    ax.set_xlim(-2, cfg.W + 2); ax.set_ylim(cfg.H + 5, -4); ax.set_aspect('equal')
    ax.set_xticks(range(0, 101, 10)); ax.set_yticks(range(0, 101, 10)); ax.grid(lw=0.2)
    fig.savefig(path, dpi=110, bbox_inches='tight'); plt.close(fig)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else cfg.OUT + '/placement.json'
    pl = Placer()
    pl.run()
    print('wirelength after greedy pass: %.0f mm' % pl.wirelength())
    pl.refine(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    print('wirelength after refinement: %.0f mm' % pl.wirelength())
    json.dump(pl.place, open(out, 'w'), indent=0)
    draw(pl, out[:-5] + '.png')
    print('placed', len(pl.place), 'parts ->', out)
