"""Two In2.Cu slivers between via clearance holes (kicad-splitplane 'neck' warnings):
+10V at 58.3 / 63.5: via LINE_L_DRV 57.711/63.909 -> 57.75/64.05;   +5V_F at 80.7 / 144.6 (front board): via M_HW 80.389/145.227 -> 80.389/145.477."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('LINE_L_DRV', 57.2, 63.55, 58.05, 63.95)
B.T('LINE_L_DRV', 'F', [(57.285, 63.909), (57.426, 64.05), (57.75, 64.05)]); B.V('LINE_L_DRV', 57.75, 64.05)
B.T('LINE_L_DRV', 'B', [(58.013, 63.607), (57.75, 63.87), (57.75, 64.05)])
n += B.rm('M_HW', 80.3, 145.2, 80.45, 145.25, touch=True)
B.T('M_HW', 'F', [(79.469, 145.227), (80.139, 145.227), (80.389, 145.477)]); B.V('M_HW', 80.389, 145.477)
B.T('M_HW', 'B', [(80.389, 145.477), (80.639, 145.227), (82.177, 145.227)])
print('OK removed', n); B.save(sys.argv[2])
