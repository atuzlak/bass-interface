#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 5 (review B1): fill every zone on the final copper and SAVE the filled board.
fillsave.py <in.kicad_pcb> <out.kicad_pcb>
kicad-splitplane writes its zones unfilled and the gate's DRC refills in memory only, so attempt 4 delivered a board whose stored
fills were stale (In2.Cu empty, In1.Cu without the antipads of 357 vias).  This is the LAST step that writes a board file.
Prints one line per copper zone (layer, net, pieces, filled area) and fails if a zone has no fill or is in more than one piece."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
zones = b.Zones()
ok = pcbnew.ZONE_FILLER(b).Fill(zones)
bad = 0; n = 0
for z in zones:
    if z.GetIsRuleArea(): continue
    n += 1
    for l in z.GetLayerSet().Seq():
        fp = z.GetFilledPolysList(l); pieces = fp.OutlineCount(); area = fp.Area() / 1e12
        print('ZONE %-7s %-22s pieces %d  filled %.1f mm2' % (b.GetLayerName(l), z.GetNetname(), pieces, area))
        if pieces != 1 or area <= 0 or not z.IsFilled(): bad += 1
print('zones', n, 'not filled / not one piece:', bad)
if bad: sys.exit(1)
pcbnew.SaveBoard(sys.argv[2], b)
import project
project.main(sys.argv[2][:-10]); project.stackup(sys.argv[2][:-10])
print('OK filled and saved', sys.argv[2]); sys.stdout.flush(); os._exit(0)
