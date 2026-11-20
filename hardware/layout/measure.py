#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - measured facts of a board file for the layout notes.   measure.py <board> [json out]
Hand-over items: distance between the pad of the small part and the pad of the IC / connector on the same net (pad centres)."""
import sys, json, math, collections
import pcbnew
import config as cfg
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
P = collections.defaultdict(list)
side = {}
for fp in b.GetFootprints():
    side[fp.GetReference()] = 'B' if fp.IsFlipped() else 'F'
    for p in fp.Pads():
        P[fp.GetReference()].append((p.GetNetname(), mm(p.GetPosition().x), mm(p.GetPosition().y)))

def d(a, bb, net=None):
    best = None
    for (n1, x1, y1) in P[a]:
        for (n2, x2, y2) in P[bb]:
            if n1 == n2 and n1 and (net is None or n1.endswith(net)) and n1 != 'GND':
                v = math.hypot(x1 - x2, y1 - y2)
                best = v if best is None else min(best, v)
    if best is None:
        best = min(math.hypot(x1 - x2, y1 - y2) for (_, x1, y1) in P[a] for (_, x2, y2) in P[bb])
        return '%.1f*' % best
    return '%.1f' % best

ITEMS = [('C107', 'U101'), ('R105', 'U101'), ('R106', 'U101'), ('R101', 'J101'), ('R102', 'J101'), ('C102', 'U101'), ('R103', 'U101'), ('Q101', 'U101'), ('Q102', 'U101'),
         ('R705', 'U704'), ('R707', 'U704'), ('R706', 'R705'), ('R708', 'R707'), ('Q701', 'R708'), ('C709', 'U704'), ('C710', 'U704'),
         ('R701', 'J701'), ('R702', 'J701'), ('C701', 'J701'), ('R703', 'J701'), ('R704', 'J701'), ('U701', 'J701'),
         ('R413', 'U401'), ('R414', 'U401'), ('C409', 'U401'), ('Q401', 'U401'), ('C405', 'U401'), ('C407', 'U401'),
         ('R619', 'U603'), ('R620', 'U603'), ('R621', 'U603'), ('R622', 'U603'), ('R633', 'U605'), ('R631', 'U605'), ('R632', 'U605'),
         ('Y601', 'U603'), ('Y602', 'U605'), ('C811', 'Q801'), ('D803', 'Q801'), ('R819', 'Q801'), ('C812', 'Q803'), ('R821', 'Q803'), ('R823', 'Q803'), ('R827', 'Q803'),
         ('D701', 'U705'), ('L701', 'U705'), ('C714', 'D701'), ('TP601', 'TP602'), ('TP606', 'TP602'), ('J101', 'L701'), ('J101', 'U705'), ('J101', 'J701'), ('J101', 'Y602'), ('J101', 'Y601'), ('U101', 'U605')]
res = {'pad_distance_mm (* = different nets, nearest pads)': {'%s-%s' % it: d(*it) + ' ' + side.get(it[0], '?') + '/' + side.get(it[1], '?') for it in ITEMS}}
tr = collections.Counter(); via = collections.Counter(); lay = collections.Counter(); ln = collections.defaultdict(float)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        via['%.2f/%.2f' % (mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill()))] += 1
    else:
        tr['%.3f' % mm(t.GetWidth())] += 1; lay[t.GetLayerName()] += 1; ln[t.GetNetname()] += mm(t.GetLength())
res['track_segments_by_width'] = dict(sorted(tr.items())); res['segments_by_layer'] = dict(lay); res['vias'] = dict(via)
res['net_length_mm'] = {n: round(ln[n], 2) for n in ('USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM', '/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', 'GAIN_INV', '/power/BOOST_SW',
                                                      '/supervisor/D_PWR', '/supervisor/D_MON', '/usb_audio/I2S_BCK', '/usb_audio/I2S_LRCK', '/usb_audio/ADC_BCK', '/usb_audio/ADC_LRCK', '/headphone/HP_L', '/headphone/HP_R')}
vn = collections.Counter(t.GetNetname() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T)
res['vias_on_net'] = {n: vn.get(n, 0) for n in ('USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM', '/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', '/supervisor/D_PWR', '/supervisor/D_MON', 'GAIN_INV')}
cnt = collections.Counter()
for fp in b.GetFootprints():
    bd = 'front' if mm(fp.GetPosition().y) > 119.5 else 'main'
    if fp.GetReference().startswith('FID'): continue
    cnt['%s/%s' % (bd, 'B' if fp.IsFlipped() else 'F')] += 1
res['parts_per_side'] = dict(cnt)
bot = collections.Counter(fp.GetFPID().GetLibItemName().wx_str().split('_')[0] for fp in b.GetFootprints() if fp.IsFlipped() and mm(fp.GetPosition().y) < 119.5 and not fp.GetReference().startswith('FID'))
res['main_bottom_kinds'] = dict(bot)
res['zones'] = sorted('%s:%s' % (z.GetLayerName(), z.GetNetname()) for z in b.Zones())
if len(sys.argv) > 2:
    json.dump(res, open(sys.argv[2], 'w'), indent=1)
for k, v in res.items():
    print(k, json.dumps(v))
