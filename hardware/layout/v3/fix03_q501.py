"""Q501.2 (GND, B.Cu) had no way to a ground via: LL_B wraps round the pad on B.Cu and C503 / R504 cover the top side.  C503 moves
0.77 mm to the right (courtyard of U501) along its own two tracks; a ground via fits between R504 and C503 at 54.17 / 62.0, 0.25 mm stub on B.Cu."""
import sys, s3
B = s3.Board(sys.argv[1])
B.move('C503', 0.77, 0)
B.V('GND', 54.17, 62.0)
B.T('GND', 'B', [(54.17, 62.0), (53.8, 61.6), (53.55, 61.288)], 0.25)
print('OK'); B.save(sys.argv[2])
