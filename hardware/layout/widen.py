#!/usr/bin/env python3
"""widen.py <in> <out>: Freerouting necks tracks down to 75 % of the class width at pins (0.1125 mm for 0.15 mm).  Every
track narrower than the 0.15 mm board minimum is set to 0.15 mm; the DRC afterwards shows where that costs clearance."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T and t.GetWidth() < pcbnew.FromMM(0.15):
        t.SetWidth(pcbnew.FromMM(0.15)); n += 1
pcbnew.SaveBoard(sys.argv[2], b)
import project
project.main(sys.argv[2][:-10]); project.stackup(sys.argv[2][:-10])
print('widened', n)
