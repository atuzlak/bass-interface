"""R617.2 (GND, B.Cu, pull-down of I2S_BCK) had no ground via: B.Cu is closed by +3V3 / I2C_SDA / the I2S_LRCK loop, F.Cu by the
ADC_BCK track.  ADC_BCK is shifted 0.2 mm to the left between Y 69.3 and 70.4; a ground via then fits at 98.05 / 69.75."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('ADC_BCK', 97.6, 68.8, 97.8, 71.25, layer='F', vias=False)
B.T('ADC_BCK', 'F', [(97.7, 71.2), (97.7, 70.6), (97.5, 70.4), (97.5, 69.3), (97.75, 68.875)])
B.V('GND', 98.05, 69.75)
B.T('GND', 'B', [(98.05, 69.75), (97.75, 69.4), (97.75, 68.925)], 0.25)
print('OK removed', n); B.save(sys.argv[2])
