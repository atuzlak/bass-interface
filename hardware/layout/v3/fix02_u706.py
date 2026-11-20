"""U706 (TPS7A39) pins 2 LDO_EN and 3 LDO_SS were boxed in on F.Cu by the 0.5 mm VRAW_P leg at x=136.75.  The leg is moved 0.58 mm
towards the +3V3 track (x=136.17), which leaves room for one via per pin; C724 (soft-start cap, B.Cu) moves 0.45 mm left so
the vias clear its pad.  Dead escape stubs of pins 1-5 removed."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('VRAW_P', 136.5, 53.6, 138.3, 56.1, layer='F')
n += B.rm('LDO_EN', 137.2, 54.1, 138.3, 54.3, layer='F')
n += B.rm('LDO_SS', 137.2, 54.6, 138.3, 54.8, layer='F')
n += B.rm('VRAW_N', 137.2, 55.6, 138.3, 55.75, layer='F')
B.T('VRAW_P', 'F', [(138.225, 53.7), (136.8, 53.7), (136.17, 54.33), (136.17, 54.62)], 0.2)
B.T('VRAW_P', 'F', [(136.17, 54.62), (136.17, 55.47), (136.75, 56.05)], 0.5)
B.T('VRAW_N', 'F', [(137.94, 55.7), (138.225, 55.7)], 0.2)
B.T('LDO_EN', 'F', [(138.225, 54.2), (137.3, 54.2), (137.0, 54.35)], 0.2); B.V('LDO_EN', 137.0, 54.35)
B.T('LDO_SS', 'F', [(138.225, 54.7), (137.55, 54.7), (137.1, 55.15), (137.0, 55.15)], 0.2); B.V('LDO_SS', 137.0, 55.15)
B.move('C724', -0.45, 0)
B.T('LDO_SS', 'B', [(137.0, 55.15), (136.1, 55.15), (135.7, 54.75), (135.7, 54.725)], 0.2)
B.T('GND', 'B', [(136.15, 56.275), (135.7, 56.275)], 0.25)
print('OK removed', n); B.save(sys.argv[2])
