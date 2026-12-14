#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - rule areas "no copper fill" on In2.Cu over the pockets listed by necks.py: small pieces of plane copper
between through-hole pins or via groups that no supply pin uses and that would hang on a passage narrower than 1 mm.  kicad-splitplane
(keepouts=True) leaves these areas free.

Usage: keepouts.py in.kicad_pcb pockets.json [more.json ...] out.kicad_pcb
"""
import sys, json, pcbnew
import config as cfg

b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM
n = 0
# always: the pin fields of the three pots and of the header, and the strips between the outer jack pin rows and the slot edges
# (drawn out to the board edge: a strip of plane left between a rule area and the edge would be a sliver of its own)
FIXED = [(px - 3.5, 91.4, px + 3.5, 100.0, 'pot') for px in (cfg.POT_GAIN_X, cfg.POT_MIX_X, cfg.POT_VOL_X)]
FIXED += [(cfg.HDR_X - 4.6, 91.4, cfg.HDR_X + 4.6, 100.0, 'header'), (0.0, 78.0, 2.4, 100.0, 'J101'), (97.6, 78.0, 100.0, 100.0, 'J401')]
lists = [FIXED] + [json.load(open(path)) for path in sys.argv[2:-1]]
for lst in lists:
    for (x0, y0, x1, y1, net) in lst:
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In2_Cu); z.SetLayerSet(ls); z.SetZoneName('In2.Cu pocket, no fill')
        o = z.Outline(); o.NewOutline()
        for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(MM(x + cfg.OX), MM(y + cfg.OY))
        b.Add(z); n += 1
pcbnew.SaveBoard(sys.argv[-1], b)
print('rule areas added:', n)
