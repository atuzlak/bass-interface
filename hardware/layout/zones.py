#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - ground fills on F.Cu and B.Cu (the In1.Cu plane is written by build.py, the In2.Cu areas by
kicad-splitplane).  The outer-layer fills stay 2.0 mm away from the two slot edges; through-hole pads get thermal reliefs
(hand soldering), SMD pads a solid connection.

Usage: zones.py in.kicad_pcb out.kicad_pcb
"""
import sys, pcbnew
import config as cfg
from build import zone


def main(src, dst):
    b = pcbnew.LoadBoard(src)
    gnd = b.GetNetsByName()[cfg.GND]
    W, H, s = cfg.W, cfg.H, cfg.STRIP
    for layer, name in ((pcbnew.F_Cu, 'GND fill top'), (pcbnew.B_Cu, 'GND fill bottom')):
        z = zone(b, gnd, layer, [(s, 0.5), (W - s, 0.5), (W - s, H - 0.5), (s, H - 0.5)], name, clearance=0.25, minw=0.25)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.25)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    pcbnew.SaveBoard(dst, b)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
