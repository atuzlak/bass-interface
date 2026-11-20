"""LED1_A (front board, B.Cu) passed 0.134 mm from the +5V_F via at 102.75/144.15: diagonal moved 0.08 mm outwards."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('LED1_A', 102.1, 143.3, 103.6, 145.2, layer='B', vias=False)
B.T('LED1_A', 'B', [(102.179, 144.956), (102.479, 145.256), (103.46, 144.275), (103.46, 143.359)])
print('OK removed', n); B.save(sys.argv[2])
