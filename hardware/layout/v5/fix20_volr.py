"""bass-(inter)face - prototype v1 - PCB attempt 5 (review M1): VOL_R ran 0.18 mm beside the tip pad of J101 (Hi-Z node) on F.Cu.

Only the piece round the jack is redrawn (explicit coordinates, F.Cu, no new via): instead of passing between the tip pad and
the ring pad, the track leaves its column at Y 96.75, goes round the LEFT of the tip pad at X 52.85 (3.9 mm from the pad edge),
passes between the two grounded pads R and S of the jack at Y 111.5 and rejoins its old run along the front edge at 69.25 / 108.25.
Smallest distance to IN_TIP / IN_A / IN_HIZ copper afterwards: see hizscan.py.

A complete re-lay with ../v3/rr.py (RR_AVOID_HIZ=3.1, free space) was tried first: 135 mm, 10 vias, through the gain stage
1 mm from the GAIN_INV pad of U101 - worse than the 146 mm / 6 via route along the board edge, not used."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3
B = s3.Board(sys.argv[1])
n = B.rm('VOL_R', 55.0, 77.0, 69.5, 108.5, layer='F')          # 55.35/77.10 ... 63.40/108.25 and the start of the edge run
print('NOTE removed', n, 'VOL_R segments')
n += B.rm('VOL_R', 63.3, 108.2, 63.5, 108.3, layer='F', touch=True)       # the edge run 63.40 ... 101.65 / 108.25 (drawn again from 69.25)
assert n == 6, n
B.T('VOL_R', 'F', [(55.35, 77.10), (55.60, 77.35), (55.60, 96.75), (52.85, 99.50), (52.85, 108.70), (55.65, 111.50), (66.00, 111.50), (69.25, 108.25), (101.65, 108.25)])
print('OK'); B.save(sys.argv[2])
