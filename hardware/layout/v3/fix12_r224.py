"""R224.1 (+5V_F, LED series resistor): plane via back on its original B.Cu stub (x = 60.6), but 2.9 mm further down at
61.0 / 142.0 (below D208; 60.6 / 141.9 makes the tool stop with a GEOS topology exception).  With the via at the attempt-2 position 60.6 / 139.1 kicad-splitplane splits the -10V_F area in two on
the routed board; positions between Y 140.4 and 142.0 were tried with necks.py and all give one area per net.
(Stages s20-s25 - a track instead of a plane via - are not used: every +5V_F via further up had the same effect.)"""
import sys, s3
B = s3.Board(sys.argv[1])
B.T('+5V_F', 'B', [(60.6, 131.8), (60.6, 141.6), (61.0, 142.0)], 0.3); B.V('+5V_F', 61.0, 142.0)
print('OK'); B.save(sys.argv[2])
