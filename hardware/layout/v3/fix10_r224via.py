"""R224.1 (+5V_F, LED series resistor): its plane via moves from 60.6/139.1 (removed in fix09) to the top left corner of the front
board, 58.0/125.0 - the only tried position of a left-hand +5V_F via with which kicad-splitplane still gives one -10V_F area
(tried with necks.py: 60.6/139.1, 60.6/131.8, 59.6/130.85 split the -10V_F area in two).  rr.py lays the stub from the pad."""
import sys, s3
B = s3.Board(sys.argv[1])
B.V('+5V_F', 58.0, 125.0)
print('OK'); B.save(sys.argv[2])
