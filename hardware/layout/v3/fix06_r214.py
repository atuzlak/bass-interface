"""M_T3 (meter ladder node U204.3 / R213.2 / R214.1) was open over 20 mm: R214 had been placed at the lower edge of the front board,
next to R215.  R214 moves into the free pocket on B.Cu below U204 (79.9 / 132.62, upright, pad 1 on top); M_T3 and M_T2 are
then laid by rr.py."""
import sys, s3, pcbnew
B = s3.Board(sys.argv[1])
fp = B.b.FindFootprintByReference('R214')
fp.SetPosition(s3.P(79.9, 132.62))
for rot in (90, 270):
    fp.SetOrientationDegrees(rot)
    if B.pad('R214', 1)[1] < B.pad('R214', 2)[1]: break
print('OK R214 pads', B.pad('R214', 1), B.pad('R214', 2), fp.GetOrientationDegrees()); B.save(sys.argv[2])
