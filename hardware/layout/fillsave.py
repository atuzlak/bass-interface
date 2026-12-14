#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - fills all zones and saves the board (kicad-splitplane writes unfilled zones; the gate DRC refills
in memory only, so the fills must be stored in the file that is delivered).  Reports every zone with its filled area and the number of
separate copper pieces per layer.

Usage: fillsave.py in.kicad_pcb out.kicad_pcb
"""
import sys, os, pcbnew


def main(src, dst):
    b = pcbnew.LoadBoard(src)
    zones = list(b.Zones())
    pcbnew.ZONE_FILLER(b).Fill(zones)
    bad = 0
    for z in zones:
        if z.GetIsRuleArea(): continue
        for l in z.GetLayerSet().Seq():
            poly = z.GetFilledPolysList(l)
            n = poly.OutlineCount()
            area = poly.Area() / 1e12
            parts = sorted((abs(poly.Outline(i).Area()) / 1e12 for i in range(n)), reverse=True)
            # a plane is "in one piece" if nothing but slivers (< 1 mm2, e.g. between the pins of a connector, held by a pin of the net) is apart
            split = [round(a, 1) for a in parts[1:] if a >= 1.0]
            print('%-10s %-8s pieces %3d  area %8.1f mm2  largest other piece %.2f mm2  (%s)' % (
                z.GetNetname(), b.GetLayerName(l), n, area, parts[1] if n > 1 else 0.0, z.GetZoneName()))
            if n == 0 or (b.GetLayerName(l) in ('In1.Cu', 'In2.Cu') and split):
                bad += 1
    pcbnew.SaveBoard(dst, b)
    print('saved', dst, '- zones with a problem:', bad)
    sys.stdout.flush()
    os._exit(1 if bad else 0)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
