"""bass-(inter)face - prototype v1 - PCB attempt 5 (review N5): no supply copper in the break-off bridges.
kicad-splitplane has no keep-out option and treated the three bridges as board area: +10V and +10V_F copper ran into the middle
bridge.  A rule area on In2.Cu only ("no zone fill") now covers the strip between the two sections (KiCad Y 117.9 ... 123.9, full
width); the zone filler removes the In2.Cu copper there.  In1.Cu is not affected: the ground web across the middle bridge stays.
Also removes one 0.8 mm +5V_F stub (82.10 / 139.10 -> 138.30) left at the old place of C206."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
B = s3.Board(sys.argv[1]); b = B.b; mm = pcbnew.ToMM
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetLayer(pcbnew.In2_Cu); z.SetZoneName('no supply copper in the break-off bridges')
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
o = z.Outline(); o.NewOutline()
for x, y in ((40.0, 117.9), (153.4, 117.9), (153.4, 123.9), (40.0, 123.9)): o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
b.Add(z)
dead = []; n = 0
for t in list(b.GetTracks()):
    if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == '+5V_F' and t.GetLayer() == pcbnew.B_Cu:
        a, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if {(round(a[0], 2), round(a[1], 2)), (round(e[0], 2), round(e[1], 2))} == {(82.1, 139.1), (82.1, 138.3)}: b.Remove(t); dead.append(t); n += 1
print('NOTE rule area added; removed', n, '+5V_F stub segments'); print('OK'); B.save(sys.argv[2])
