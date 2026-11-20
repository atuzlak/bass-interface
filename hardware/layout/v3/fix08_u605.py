"""RP2040 (U605) pins 26 RUN / 27 ADC_INT: SWCLK runs below pins 25-28 and up the right side, so only one track fits through the
corner between pins 28 and 29 and only one via inside that loop.  RUN had both; ADC_INT (pin 27) was sealed in.
Now RUN drops straight to its own via under the pin (SWCLK moved 0.15 mm down), and ADC_INT takes the corner path and the
former RUN via position; rr.py lays the rest of ADC_INT."""
import sys, s3
B = s3.Board(sys.argv[1])
n = B.rm('RUN', 127.9, 76.7, 129.5, 78.3)                       # corner path, old via, pin stubs
n += B.rm('RUN', 118.0, 78.0, 129.5, 78.3, layer='B')          # B.Cu run to the old via
n += B.rm('ADC_INT', 128.3, 77.4, 128.5, 78.1)
n += B.rm('SWCLK', 127.1, 77.4, 130.4, 78.95, layer='F', touch=True)
B.T('SWCLK', 'F', [(127.2, 77.537), (127.2, 78.55), (127.65, 79.0), (129.31, 79.0), (130.292, 78.019), (130.292, 77.593), (130.678, 77.207)])
B.T('RUN', 'F', [(128.0, 77.537), (128.0, 78.2), (128.2, 78.43)]); B.V('RUN', 128.2, 78.43)
B.T('RUN', 'B', [(128.2, 78.43), (127.94, 78.168), (118.243, 78.168)])
B.T('ADC_INT', 'F', [(128.4, 77.537), (128.4, 77.05), (128.615, 76.835), (128.935, 76.835), (129.378, 77.278), (129.378, 78.168)]); B.V('ADC_INT', 129.378, 78.168)
print('OK removed', n); B.save(sys.argv[2])
