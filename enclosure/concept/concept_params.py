"""bass-(inter)face - prototype v1 - enclosure CONCEPT parameters (architecture phase).

Single source of truth for the concept mock-up and for docs/03_enclosure_concept.md.
All dimensions in mm. Origin: front-left-bottom corner of the enclosure body
(feet not included). X = width (left -> right seen from the front), Y = depth
(front -> back), Z = height.

These are concept values. The enclosure phase re-derives every panel position
from hardware/panel_positions.json once the PCB exists.
"""

# ---- outer envelope -------------------------------------------------------
W, D, H = 120.0, 95.0, 40.0          # width, depth, height
PANEL_T = 3.0                        # front / rear panel plates
FLOOR_T = 6.0                        # tray floor (mass + M3 threads in its end faces)
WALL_T = 3.0                         # tray side walls
LID_T = 3.0                          # lid plate
RAIL = 6.0                           # lid rail height (rails carry the upper panel screws)
RAIL_W = 5.0                         # lid rail width: 5 mm so the 9.14 mm wide DPDT toggle clears it
FOOT_D, FOOT_H = 12.0, 3.0

# ---- stack-up inside ------------------------------------------------------
STANDOFF = 3.5                       # floor -> PCB underside (THT pins need >= 2.5)
PCB_T = 1.6
PCB_TOP = FLOOR_T + STANDOFF + PCB_T          # 11.1

# ---- connector data taken from the manufacturer drawings -------------------
NMJ_AXIS = 7.53      # Neutrik NMJ6HCD2: jack axis above PCB (15.67 - 8.14)
NMJ_W, NMJ_H = 18.2, 15.67
NMJ_HOLE = 11.4
ACJS_AXIS = 6.5      # Amphenol ACJS-MHOM: jack axis above PCB
ACJS_W, ACJS_H = 15.75, 12.7
ACJS_HOLE = 10.0
XLR_AXIS = 9.0       # Neutrik NC3MAAH: axis above PCB top (12.5 - 3.5)
XLR_FLANGE = 25.3
XLR_HOLE = 22.0
USB_AXIS = 1.7       # USB-C receptacle mid-plane above PCB

Z_FRONT_JACK = PCB_TOP + NMJ_AXIS             # 18.63
Z_REAR_JACK = PCB_TOP + ACJS_AXIS             # 17.6
Z_XLR = PCB_TOP + XLR_AXIS                    # 20.1
Z_USB = PCB_TOP + USB_AXIS                    # 12.8
Z_TOGGLE = 31.5                               # toggles sit above the jacks (front board)
Z_KNOB = 24.0

# ---- front panel, left -> right -------------------------------------------
X_BASS = 13.5
X_BASS_LED = 25.0
X_GAIN = 35.0
X_METER = 45.5
METER_Z = [14.0, 18.5, 23.0, 27.5, 32.0]      # 3 green, amber, red (bottom -> top)
X_MIX = 56.5
X_VOL = 80.5
X_PHONES = 106.5
KNOB_SMALL_D, KNOB_LARGE_D, KNOB_LEN = 13.0, 19.0, 11.0
TOGGLE_HOLE = 5.2      # Dailywell 2MS1/2MD1 bushing is 10-48 UNS (4.83 mm), from the drawing
TOGGLE_BUSHING = 4.8
TOGGLE_NUT_AF = 7.9    # 5/16 in hex nut

# ---- rear panel (global X; seen from behind the order is mirrored) --------
X_LINE_L = 12.55
X_LINE_R = 28.80
X_SUB = 45.05
X_THRU = 61.30
X_XLR = 83.35
X_LIFT = 101.0
X_USB = 111.0
REAR_JACK_PITCH = 16.25
