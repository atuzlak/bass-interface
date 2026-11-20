"""Changes that make the In2.Cu split come out without necks / islands on the fully routed board (each one was tried first on a
copy with necks.py):
  ADC_VREF via 90.15/79.3 -> 90.55/79.3 (with the ADC_XI via it left a sliver at the tip of the +3V3A area);
  F_GAIN_B the two vias of its 1.7 mm B.Cu hop sat in the only passage of the -10V_F area between RV301 and the +5V_F vias:
           hop moved to 78.6/136.2 and 80.7/138.05 (rr.py lays the B.Cu link);
  +5V_F    the plane via of R224 (LED series resistor, 2 mA) at 60.6/139.1 forced the +5V_F area round the -10V_F area:
           via and its 7.3 mm stub removed, R224.1 is joined to the +5V_F copper by a track (rr.py)."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('ADC_VREF', 90.1, 79.25, 90.6, 79.85, touch=True)
B.T('ADC_VREF', 'F', [(91.0, 79.75), (90.55, 79.3)]); B.V('ADC_VREF', 90.55, 79.3)
B.T('ADC_VREF', 'B', [(90.55, 79.3), (90.35, 79.9), (90.35, 80.125)])
n += B.rm('F_GAIN_B', 78.5, 136.3, 80.3, 138.2, touch=True)          # both hop vias, the B.Cu link, the F.Cu ends at the vias
B.T('F_GAIN_B', 'F', [(78.6, 135.2), (78.6, 136.2)]); B.V('F_GAIN_B', 78.6, 136.2)
B.T('F_GAIN_B', 'F', [(80.7, 138.05), (81.27, 137.48), (82.36, 138.57)]); B.V('F_GAIN_B', 80.7, 138.05)
n += B.rm('+5V_F', 60.5, 131.7, 60.7, 139.2)
print('OK removed', n); B.save(sys.argv[2])
