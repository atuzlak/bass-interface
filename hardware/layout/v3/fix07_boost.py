"""Boost converter switch node.  Before: BOOST_SW was 0.15 mm wide and ran round the top of L701 to reach D701, because the
+5V_SW feed of L701.1 passed through the 1.45 mm gap between L701.2 and D701.2.  Now:
  BOOST_SW  U705.5 -> L701.2 straight (0.4 mm), L701.2 -> D701.2 straight through the gap (1.0 mm), tap to the flying capacitor
            C718.1 from the diode pad round the top right of L701 (0.3 mm; pump current only);
  +5V_SW    feed of L701.1 leaves the IN pin (U705.6) upwards, runs in the channel between the U705 pads and L701.2 and up the
            left side of L701 (0.3 mm)."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('BOOST_SW', 130, 60, 145, 85)
n += B.rm('+5V_SW', 135.9, 71.3, 138.4, 78.76, layer='F')
n += B.rm('BOOST_SS', 135.6, 76.7, 135.85, 77.7, layer='F')
B.T('BOOST_SW', 'F', [(137.675, 77.588), (137.675, 75.4)], 0.4)
B.T('BOOST_SW', 'F', [(137.0, 75.0), (140.0, 74.95)], 1.0)
B.T('BOOST_SW', 'F', [(139.63, 74.3), (139.63, 72.94), (138.25, 71.56), (138.25, 70.3), (138.0, 70.05), (136.6, 70.05), (136.15, 69.6), (136.15, 68.7)], 0.3)
B.T('+5V_SW', 'F', [(137.15, 78.75), (137.025, 78.6), (137.025, 76.6), (136.8, 76.37), (134.0, 76.37), (133.75, 76.12), (133.75, 72.2), (134.3, 71.65), (135.0, 71.4)], 0.3)
print('OK removed', n); B.save(sys.argv[2])
