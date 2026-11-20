"""R224.1 (+5V_F): rr.py had joined it to the +5V_F copper at U204 with a 30 mm track along the top edge and six vias (stage s21).
Kept: the hop out of the M_HW loop (vias 59.6/130.85 and 57.05/130.85) and the B.Cu track towards the top left corner; it now
ends in a plane via at 57.0/125.85.  Removed: the track along the top edge and its three vias near U204."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('+5V_F', 58.3, 124.2, 76.4, 125.75, layer='F')                    # top-edge trunk
n += B.rm('+5V_F', 76.1, 124.2, 83.9, 130.3, layer='F')                    # trunk end at U204
n += B.rm('+5V_F', 76.1, 125.4, 79.7, 126.3)                               # two vias + B.Cu link
n += B.rm('+5V_F', 83.1, 129.9, 83.9, 130.3)                               # via at U204.8 + its stub
n += B.rm('+5V_F', 54.4, 124.2, 58.6, 128.5, touch=True)                   # diagonal to the old end via
B.T('+5V_F', 'B', [(54.5, 129.4), (54.5, 128.35), (57.0, 125.85)], 0.2); B.V('+5V_F', 57.0, 125.85)
print('OK removed', n); B.save(sys.argv[2])
