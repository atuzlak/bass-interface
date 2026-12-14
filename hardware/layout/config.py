"""bass-(inter)face - prototype v1 (cost-first revision) - layout configuration (PCB phase, 2026-11-20).

Single source of the mechanical frame of the main board: outline, the positions of every panel part, the slot strips and
the floor plan.  All layout scripts work in BOARD coordinates and convert to KiCad coordinates only when writing:

    board x: 0 ... 100 mm from the LEFT board edge, seen from the front (= from above with the front panel towards you)
    board y: 0 ... 100 mm from the REAR board edge (rear panel) to the FRONT board edge (front panel)
    KiCad:   kx = x + OX, ky = y + OY   (the board is drawn with the rear edge at the top)
    panels:  front panel x (seen from the front, from its left edge)  = x + 3.0
             rear panel x  (seen from the rear,  from its left edge)  = 103.0 - x
             height above the lower panel edge = height above the board's top face + PCB_TOP_Z (9.0 mm, ASSUMED, A41)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
ROOT = os.path.dirname(HW)
OUT = ROOT + '/out/pcb'
NETLIST = OUT + '/netlist.net'
BOARD = HW + '/bass-interface.kicad_pcb'
DATE = '2026-11-21'
OX, OY = 100.0, 40.0

W, H = 100.0, 100.0          # board: width = assumed slot width of the box (A41), depth = length of the profile
STRIP = 2.0                  # strip along both long edges kept free of parts, pads and outer-layer copper (board slots, A41)
PANEL_T = 1.6
PCB_TOP_Z = 9.0              # ASSUMED (A41): top face of the board above the lower edge of the panels
PANEL_X0 = 3.0               # the 106 mm panels overhang the 100 mm board by 3 mm on each side


def k(x, y):
    return (round(x + OX, 4), round(y + OY, 4))


# ---- front panel parts (axis positions in board x).  The jack axes are set by the slot strips:
#      NMJ6HCD2 pin rows are 8.115 mm from the axis, pad 2.4 mm -> copper ends 9.315 mm from the axis; body 9.1 mm.
JACK_IN_X = STRIP + 9.35            # 11.35  bass input
JACK_HP_X = W - STRIP - 9.35        # 88.65  headphones
POT_GAIN_X, POT_MIX_X, POT_VOL_X = 29.95, 46.1, 67.05
HDR_X = (POT_MIX_X + POT_VOL_X) / 2  # 56.575: 2x7 header between the Mix and Volume pots (0.68 mm to each pot body)
HDR_FACE_Y = 95.0                   # front face of the header's plastic body; pin tips at 99.0 (1.0 mm before the panel)
# ---- rear panel parts (board x)
XLR_X, SW_X, LINE_L_X, LINE_R_X, USB_X = 15.0, 34.0, 49.0, 66.0, 87.0
USB_OVERHANG = 1.3                  # the receptacle mouth is 1.3 mm outside the board edge (0.3 mm inside the panel's outer face)

NMJ = 8.115                         # NMJ6HCD2: axis to pin row T/R/S (footprint y of the body centre)
# ref: (x, y, rotation)  -- KiCad footprint origin and orientation
FIXED = {
    'J101': (JACK_IN_X + NMJ, 100 - 16.75, 270),
    'J401': (JACK_HP_X + NMJ, 100 - 16.75, 270),
    'RV101': (POT_GAIN_X - 2.5, 95.0, 90),
    'RV301': (POT_MIX_X - 2.5, 95.0, 90),
    'RV302': (POT_VOL_X - 2.5, 95.0, 90),
    'J901': (HDR_X + 3.81, HDR_FACE_Y - 2.77, 270),
    'J503': (XLR_X, 2.7, 90),
    'SW501': (SW_X, 2.25, 0),
    'J501': (LINE_L_X, 0.0, 180),
    'J502': (LINE_R_X, 0.0, 180),
    'J701': (USB_X, 3.65 - USB_OVERHANG, 180),
}
FIDUCIALS = [(3.8, 25.4), (95.6, 4.0), (76.2, 97.0)]     # three, not in one line, 1 mm copper / 2 mm mask opening
TITLE_STRIP = (2.2, 41.6, 38.0, 43.9)                    # kept free of parts: product name, version and date on F.SilkS

# ---- net groups
GND = 'GND'
PLANE_NETS = ['+5V', '+3V3', '+3V3A', '+5VA', '+8V2', '-7V8']     # supply nets that share In2.Cu (kicad-splitplane)
# branch nets: leave their rail at one net tie each (star points) and are routed as tracks; they never get a plane via
BRANCH_NETS = ['+5V_L', '+8V2_B', '-7V8_B', '-7V8_C', '+5VA_M', '+3V3_AD']

# ---- USB pair: straight corridor on F.Cu from the ESD array to the series resistors at the RP2040 (no parts, no other tracks)
USB_PAIR_X = 87.0                     # centre line; D+ at x - 0.2, D- at x + 0.2 (0.25 mm tracks, 0.15 mm gap)
USB_PAIR_Y = (14.2, 22.7)
KEEPOUT_PARTS = [(USB_PAIR_X - 1.0, 13.0, USB_PAIR_X + 1.0, 31.5),          # USB pair corridor
                 (76.5, 30.2, 82.0, 31.7), (76.5, 25.0, 78.0, 31.7),         # flash lines (QSPI) around U605
                 (USB_X - 3.2, 7.2, USB_X + 3.2, 9.9),                       # receptacle fan-out: VBUS vias, D+ / D- joins
                 TITLE_STRIP]
# top-layer copper keep-outs (board coordinates): under the three pot bodies (metal frame on the board) and under the USB shell
KEEPOUT_F = [(px - 5.6, 90.7, px + 5.6, 99.7) for px in (POT_GAIN_X, POT_MIX_X, POT_VOL_X)] + [(USB_X - 4.6, 0.0, USB_X + 4.6, 5.45)]
