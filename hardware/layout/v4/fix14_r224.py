"""bass-(inter)face - prototype v1 - PCB attempt 4: close the last open connection (R224 pad 1, +5V_F).

R224 (1.8 k, series resistor of the "instrument connected" LED D208) moves from the rear face of the front board (59.7/130.25)
to the panel face, directly above D208 (61.3/138.2, upright).  Its LEDC_A end goes 1.9 mm to D208.2 (the old 9.6 mm F.Cu track,
the via 61.47/130.25 and the B.Cu stub disappear: one hole less in In2.Cu).  Its +5V_F end is a single F.Cu track (0.15 mm,
1.2 mA DC) without any via - a +5V_F via in the left half of the front board would be a new plane seed and splits the -10V_F
area in kicad-splitplane - along the lower board edge to the F.Cu annulus of the existing +5V_F plane via at 102.75/144.15.
To let it pass, the 14.4 mm run of F_BUF along the lower edge (Y 147.003) is shifted 0.4 mm up to Y 146.6 (same layer, same
length, no via; 0.25 mm to the new track, 0.40 mm to F_PAD)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
B = s3.Board(sys.argv[1]); b = B.b; mm = pcbnew.ToMM
fp = b.FindFootprintByReference('R224')
fp.SetPosition(s3.P(61.3, 138.2))
fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
for rot in (90, 270):
    fp.SetOrientationDegrees(rot)
    if abs(B.pad('R224', 1)[1] - 137.375) < 0.01: break
p1, p2 = B.pad('R224', 1), B.pad('R224', 2)
assert not fp.IsFlipped() and p1 == (61.3, 137.375) and p2 == (61.3, 139.025), (fp.IsFlipped(), p1, p2)
# old copper
n = B.rm('LEDC_A', 55, 120, 70, 150)
n += B.rm('+5V_F', 58.5, 130, 61, 132.2, layer='B')
k = B.rm('F_BUF', 70.0, 141.0, 93.0, 147.2, layer='F')
print('NOTE removed', n, 'LEDC_A/+5V_F items and', k, 'F_BUF segments')
assert k == 4, k
B.T('F_BUF', 'F', [(70.251, 141.175), (75.676, 146.6), (90.912, 146.6), (92.574, 144.937)])
B.T('LEDC_A', 'F', [p2, (61.3, 139.7125), (62.4875, 140.9)])
B.T('+5V_F', 'F', [p1, (62.3, 137.375), (69.25, 144.325), (69.25, 146.5), (69.753, 147.003), (103.065, 147.003), (103.065, 144.465), (102.75, 144.15)])
print('OK'); B.save(sys.argv[2])
