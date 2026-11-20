#!/usr/bin/env python3
"""fixko.py <in> <out>: rule areas around the mounting holes redrawn with hole radius + 0.3 mm (boards built before build.py was corrected)"""
import sys, math, pcbnew
import config as cfg
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM
n = 0
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetZoneName() == 'mounting hole':
        bb = z.GetBoundingBox(); cx, cy = (bb.GetLeft() + bb.GetRight()) / 2, (bb.GetTop() + bb.GetBottom()) / 2
        o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
        r = MM(cfg.MOUNT_D / 2 + 0.3)
        for k in range(16):
            o.Append(int(cx + r * math.cos(k * math.pi / 8)), int(cy + r * math.sin(k * math.pi / 8)))
        n += 1
pcbnew.SaveBoard(sys.argv[2], b)
import project
project.main(sys.argv[2][:-10]); project.stackup(sys.argv[2][:-10])
print('rule areas redrawn:', n)
