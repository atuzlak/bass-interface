"""bass-(inter)face - prototype v1 - layout configuration (PCB phase, 2026-11-18).

Single source of truth for the mechanical frame of the PCB: enclosure coordinates, board outlines, the positions of
every panel part, keep-outs and the floor plan (one region per schematic block).

Enclosure coordinates (docs/03_enclosure_concept.md): X = width from the left edge seen from the front, Y = depth from
the outer front face, Z = height from the underside of the tray.  All in mm.
KiCad coordinates: main board seen from above with the front edge at the bottom; front board seen from the panel side.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
ROOT = os.path.dirname(HW)
OUT = ROOT + '/out/pcb'
NETLIST = OUT + '/netlist.net'
BLOCKS = OUT + '/blocks.json'
BOARD = HW + '/bass-interface.kicad_pcb'
DATE = '2026-11-18'

# ---- enclosure frame (concept values that the board is built to)
PANEL_T = 3.0
ENC_D = 100.0                        # attempt 2: 5 mm deeper than the concept (upper limit of the SPEC), see DECISIONS D-123
Y_FRONT_IN = PANEL_T                 # inner face of the front panel
Y_REAR_IN = ENC_D - PANEL_T          # inner face of the rear panel = 92.0
PCB_TOP_Z = 11.1                     # floor 6 + standoff 3.5 + board 1.6

# ---- main board outline (enclosure X/Y)
MX0, MX1 = 3.3, 116.7                # 0.3 mm to the 3 mm side walls
MY0, MY1 = 3.3, ENC_D - 3.3                 # 0.3 mm to the panels
# ---- front board outline (enclosure X/Z); top side faces the front panel
FX0, FX1 = 8.5, 111.5
FZ0, FZ1 = 12.1, 36.1                # 1.0 mm above the main board, 0.9 mm below the lid
F_NOTCH_X0, F_NOTCH_X1 = 23.2, 96.8  # outside these the board exists only above F_NOTCH_Z (ears over the front jacks)
F_NOTCH_Z = 27.3
FRONT_FACE_Y = Y_FRONT_IN + 8.0      # top face of the front board: seat of the toggle bushing shoulder (8.0 mm, from the STEP model)

OX, OY = 36.7, 121.7                 # main:  kx = X + OX, ky = OY - Y
FOY = 159.5                          # front: kx = X + OX, ky = FOY - Z   (5.0 mm between the sections: the jack noses overhang the main board)


def mk(X, Y):
    return (round(X + OX, 4), round(OY - Y, 4))


def fk(X, Z):
    return (round(X + OX, 4), round(FOY - Z, 4))


def main_rect_k():
    return (MX0 + OX, OY - MY1, MX1 + OX, OY - MY0)           # x0, y0, x1, y1 in KiCad


def front_rects_k():
    """front board as a union of rectangles in KiCad coordinates"""
    return [(FX0 + OX, FOY - FZ1, FX1 + OX, FOY - F_NOTCH_Z),                 # full-width top strip (ears)
            (F_NOTCH_X0 + OX, FOY - F_NOTCH_Z, F_NOTCH_X1 + OX, FOY - FZ0)]  # centre part


# break-off bridges between main front edge and front-board top edge (X centres); the middle one carries the ground strand
BRIDGES_X = [27.0, 68.5, 93.0]
BRIDGE_W = 4.0
GND_BRIDGE = 68.5

MOUNT_HOLES = [(8.0, 31.0), (112.0, 31.0), (8.0, 65.5), (113.3, 68.8)]      # enclosure X/Y, dia 3.6 mm, M3 standoffs
MOUNT_D = 3.6
FIDUCIALS = [(25.6, 12.7), (94.6, 12.7), (5.6, 43.5)]      # main board, enclosure X/Y, top and bottom (1 mm copper, 2 mm mask opening)

# ---- panel parts: fixed placements.  ref: (board, kx, ky, rot, side)
NMJ_SHOULDER = 16.75      # KiCad footprint x of the body face that seats on the panel (pad T = origin)
NMJ_AXIS_Y = 8.115
XLR_FRONT = 20.5          # KiCad footprint y of the flange front (pad 1 = origin)
USB_FRONT = 3.7           # KiCad footprint y of the shell mouth
USB_INTO_PANEL = 1.0      # the shell mouth sits 1.0 mm inside the 3 mm rear panel
X_BASS, X_PHONES = 13.5, 106.5
X_LINE_L, X_LINE_R, X_SUB, X_THRU, X_XLR, X_LIFT, X_USB = 12.55, 28.80, 45.05, 61.30, 82.15, 100.5, 111.0
X_GAIN, X_METER, X_MIX, X_VOL, X_CONN_LED = 35.0, 45.5, 56.5, 80.5, 25.0
Z_KNOB, Z_TOGGLE = 24.0, 31.5
METER_Z = [14.0, 18.5, 23.0, 27.5, 32.0]
Z_CONN_LED = 18.6
X_FFC = 64.0
Y_FFC_MOUTH = 30.0        # main-board connector: cable mouth towards the front
Z_FFC = 16.1              # front-board connector: body centre; mouth downwards at Z = 12.7

ky_front_in = OY - Y_FRONT_IN
ky_rear_in = OY - Y_REAR_IN

FIXED = {
    # main board
    'J101': ('main', X_BASS + OX + NMJ_AXIS_Y, ky_front_in - NMJ_SHOULDER, 270, 'F'),
    'J401': ('main', X_PHONES + OX + NMJ_AXIS_Y, ky_front_in - NMJ_SHOULDER, 270, 'F'),
    'J501': ('main', X_LINE_L + OX, ky_rear_in, 270, 'F'),
    'J502': ('main', X_LINE_R + OX, ky_rear_in, 270, 'F'),
    'J503': ('main', X_SUB + OX, ky_rear_in, 270, 'F'),
    'J504': ('main', X_THRU + OX, ky_rear_in, 270, 'F'),
    'J505': ('main', X_XLR + OX + 3.81, ky_rear_in + XLR_FRONT, 180, 'F'),
    'SW501': ('main', X_LIFT + OX, ky_rear_in + 2.25, 0, 'F'),
    'J701': ('main', X_USB + OX, ky_rear_in - USB_INTO_PANEL + USB_FRONT, 180, 'F'),
    'J302': ('main', X_FFC + OX, OY - Y_FFC_MOUTH - 3.4, 180, 'F'),
    # front board
    'SW301': ('front', X_BASS + OX, FOY - Z_TOGGLE, 180, 'F'),
    'SW302': ('front', X_PHONES + OX, FOY - Z_TOGGLE, 0, 'F'),
    'RV301': ('front', X_GAIN + OX + 2.5, FOY - Z_KNOB - 7.5, 270, 'F'),
    'RV302': ('front', X_MIX + OX + 2.5, FOY - Z_KNOB - 10.0, 270, 'F'),
    'RV303': ('front', X_VOL + OX + 2.5, FOY - Z_KNOB - 10.0, 270, 'F'),
    'D203': ('front', X_METER + OX, FOY - METER_Z[0], 0, 'F'),
    'D204': ('front', X_METER + OX, FOY - METER_Z[1], 0, 'F'),
    'D205': ('front', X_METER + OX, FOY - METER_Z[2], 0, 'F'),
    'D206': ('front', X_METER + OX, FOY - METER_Z[3], 0, 'F'),
    'D207': ('front', X_METER + OX, FOY - METER_Z[4], 0, 'F'),
    'D208': ('front', X_CONN_LED + OX, FOY - Z_CONN_LED, 0, 'F'),
    'J301': ('front', X_FFC + OX, FOY - Z_FFC, 180, 'F'),
}


def M(ref, X, Y, rot=0, side='F'):
    FIXED[ref] = ('main', X + OX, OY - Y, rot, side)


def F(ref, X, Z, rot=0, side='F'):
    FIXED[ref] = ('front', X + OX, FOY - Z, rot, side)


# ---- pinned ICs and tall parts (enclosure X/Y of the footprint origin = body centre)
M('U101', 30.5, 22.0, 90)       # input buffer + gain stage, next to the tip contact of J101
M('C108', 17.4, 35.0, 90)      # 470 uF gain-leg capacitors (10.5 mm tall): behind the bass jack
M('C109', 29.2, 35.0, 90)
M('U401', 87.5, 29.5, 90)       # OPA1622, between the FFC (HPIN) and the phones jack
M('U501', 19.5, 56.5, 0)        # line driver L/R
M('U502', 43.5, 60.0, 0)        # sub driver
M('U503', 60.5, 62.0, 0)        # thru driver
M('C530', 76.0, 63.5, 0)       # DI phantom-blocking capacitors (10.5 mm tall), in front of the XLR
M('C531', 89.9, 63.5, 0)
M('U603', 58.0, 45.5, 90)       # PCM1865: analog/digital border
M('Y601', 58.8, 38.9, 0)        # ADC crystal directly in front of pins 9/10
M('U604', 71.5, 46.5, 90)       # PCM5102A
M('U605', 89.5, 47.5, 0)        # RP2040
M('U606', 81.5, 43.5, 90)        # flash
M('Y602', 90.2, 38.6, 0)        # RP2040 crystal in front of pins 20/21
M('C717', 110.8, 44.8, 90)      # boost output 470 uF
M('C721', 110.8, 58.4, 90)      # inverter output 470 uF
M('C809', 104.5, 78.0, 0)       # hold-up 470 uF
M('U705', 101.0, 50.5, 0)       # TPS61085
M('L701', 101.0, 44.0, 0)
M('U706', 99.5, 62.5, 0)        # TPS7A39


# test pads that must stay reachable with the lid off (firmware hand-over): BOOT next to GND, UART TX close to them
M('TP601', 84.0, 56.6)          # BOOT
M('TP602', 86.6, 56.6)          # GND
M('TP606', 79.6, 56.6)          # UART TX
TP_LABELS = {'TP601': 'BOOT', 'TP602': 'GND', 'TP606': 'TX'}
# parts that must sit at a given IC (firmware hand-over: I2S series resistors at the ADC, DIN series resistor at the RP2040)
STICK_TO = {'R619': 'U603', 'R620': 'U603', 'R621': 'U603', 'R622': 'U603', 'R633': 'U605'}

# ---- floor plan: block title prefix -> list of rects (enclosure X0, Y0, X1, Y1) on the TOP side; bottom side is overflow
REGIONS_MAIN = {
    'Bass input jack': [(23.3, 16.6, 50.5, 29.6), (23.3, 3.8, 33.5, 8.8)],
    'Gain stage': [(23.3, 16.6, 50.5, 42.0), (11.4, 27.6, 23.3, 42.0)],
    'Instrument-connected': [(23.3, 3.8, 40.0, 8.8)],
    'Board-to-board': [(70.0, 36.8, 80.5, 42.5)],
    'Headphone amplifier': [(77.8, 16.6, 97.0, 40.5), (97.0, 27.6, 116.2, 38.5), (77.8, 3.8, 97.0, 8.8)],
    'Line output L': [(3.8, 42.5, 20.5, 69.6)],
    'Line output R': [(19.5, 42.5, 36.5, 69.6)],
    'Line drivers': [(14.0, 42.5, 52.0, 69.6)],
    'Thru output': [(52.0, 55.5, 69.2, 69.6)],
    'DI output': [(69.0, 55.5, 97.0, 69.3)],
    'ADC input protection': [(36.0, 37.2, 57.0, 55.5)],
    'PCM1865': [(50.0, 37.2, 68.0, 55.5)],
    'PCM5102A': [(64.0, 37.2, 80.0, 55.5)],
    'RP2040': [(79.5, 40.5, 97.0, 60.0)],
    'USB-C receptacle': [(97.0, 70.0, 116.2, 87.5)],
    '3.3 V regulators': [(93.0, 62.0, 108.0, 72.0)],
    'USB budget guard': [(97.0, 66.0, 116.2, 80.0)],
    'Boost converter': [(96.5, 38.5, 116.2, 62.5)],
    '+/-10 V dual': [(93.0, 58.0, 108.0, 70.0)],
    'References, VBUS': [(80.0, 55.5, 97.0, 69.3), (97.0, 62.0, 116.2, 80.0)],
    'Mute lines': [(69.0, 55.5, 97.0, 69.3), (36.0, 37.2, 52.0, 44.0)],
    'Type-C current': [(97.0, 62.0, 116.2, 84.0)],
}
REGIONS_FRONT = {      # enclosure X0, Z0, X1, Z1
    'Full-wave': [(23.6, 12.6, 50.0, 35.6)],
    'Threshold ladder': [(36.0, 12.6, 62.0, 35.6), (23.6, 12.6, 50.0, 22.0)],
    'Board-to-board': [(48.0, 12.6, 82.0, 22.0)],
    'Pad switch': [(9.0, 27.8, 40.0, 35.6)],
    'Mix cross-fader': [(48.0, 12.6, 75.0, 35.6)],
    'Volume and phones': [(72.0, 12.6, 111.0, 35.6)],
}

# ---- keep-outs for parts (enclosure X0, Y0, X1, Y1), main board
KEEPOUT_TOP_MAIN = [
    (22.8, 9.0, 97.2, 16.4),      # under the front board and where the FFC drops
    (48.0, 26.6, 80.0, 30.0),     # room to insert the FFC into J302
]
KEEPOUT_BOT_MAIN = []
KEEPOUT_TOP_FRONT = []            # X0, Z0, X1, Z1

# In2.Cu carries the supplies that can each be laid out as ONE continuous area: +3V3 (digital corner), +3V3A (converters),
# +10V (analog area) on the main board and +5V_F on the front board.  The other rails are routed as tracks on the outer
# layers: -10V and -10V_F (needed side by side with the positive rail at every op-amp: two such nets cannot both be
# continuous on one layer between 800 via barrels), +10V_F (same on the front board) and +5V (its loads are spread over the
# whole board; the split tool reports trapped vias and six islands for it).  See docs/05_layout_notes.md section 7.
PLANE_NETS_MAIN = ['GND', '+3V3', '+3V3A', '+10V']
PLANE_NETS_FRONT = ['GND', '+5V_F']
PLANE_NETS = sorted(set(PLANE_NETS_MAIN + PLANE_NETS_FRONT))
SPLIT_NETS = ['+3V3', '+3V3A', '+10V', '+5V_F']
SPLIT_OPTIONS = ['--res', '0.3', '--gap', '0.3', '--min-neck', '0.3']
ROUTED_RAILS = {'+5V': 0.5, '-10V': 0.3, '+10V_F': 0.3, '-10V_F': 0.3}     # track widths in mm
TERRITORY_MAIN = {}
TERRITORY_FRONT = {}

CRITICAL = ['/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ', 'GAIN_INV', 'USB_DP', 'USB_DM', '/power/BOOST_SW', '/power/PUMP_X']

# ---- attempt 2: nets the autorouter never sees (ground, all supply rails; the script-routed critical nets are appended by the routing stage)
RAILS = ['+5V', '+3V3', '+3V3A', '+10V', '-10V', '+5V_F', '+10V_F', '-10V_F']
FR_EXCLUDE = ['GND'] + RAILS
