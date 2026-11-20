"""bass-(inter)face - prototype v1 - enclosure parameters.

Every position of a panel opening is read from hardware/panel_positions.json
(written by the PCB phase from the delivered board), so the holes cannot drift
from the board.  Values that are *not* in that file (wall thicknesses, pockets,
hardware) are defined here, each with its reason.

Coordinate system (same as panel_positions.json), mm:
    X  width,  0 ... 120, from the left edge seen from the front
    Y  depth,  0 ... 100, from the outer face of the front panel
    Z  height, 0 ... 40,  from the underside of the tray
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
ORDER = HERE / "order"
PANEL_JSON = ROOT / "hardware/panel_positions.json"

PRODUCT = "bass-(inter)face"
VERSION = "prototype v1"
DATE = "2026-11-20"

J = json.loads(PANEL_JSON.read_text())
ENV = J["envelope"]
PARTS = {p["reference"]: p for p in J["parts"]}

# ---------------------------------------------------------------- envelope --
W = ENV["w"]                 # 120  set by the main board: 113.4 + 2 x 0.6 clearance + 2 x 2.7 wall
D = ENV["d"]                 # 100  set by the main board: 93.4 + 2 x 0.3 + 2 x 3.0 panel
H = ENV["h"]                 # 40   floor 6 + boss 3.5 + board 1.6 + XLR 25.5 + relief + lid
PANEL_T = ENV["panel_t"]     # 3.0  toggle bushing is 5.0 mm long: 3.0 panel + 2.0 nut
FLOOR_T = ENV["floor_t"]     # 6.0  mass, and M3 threads in the two end faces
BOSS_H = ENV["standoff"]     # 3.5  board carried by bosses machined into the tray floor
PCB_T = ENV["pcb_t"]         # 1.6
PCB_TOP_Z = ENV["pcb_top_z"]  # 11.1
WALL_T = 2.7                 # was 3.0 in the concept: the body of the Line L jack is 0.23 mm from a 3.0 mm wall
LID_T = 3.0
LID_Z0 = H - LID_T           # 37.0 underside of the lid = top of the side walls
CHAMFER = 0.8                # the four long outer edges of the box
FACE_CHAMFER = 0.4           # outer perimeter of the two panels

Y_FRONT_IN = PANEL_T         # inner face of the front panel
Y_REAR_IN = D - PANEL_T      # inner face of the rear panel
LID_END_GAP = 0.05           # lid is 0.1 mm shorter than the tray: the panels clamp on the tray

# ------------------------------------------------------------- lid rails ----
RAIL_GAP = 0.1               # between rail and side wall
RAIL_H = 6.0                 # Z 31 ... 37
RAIL_W = 3.5                 # slim part of the rail
RAIL_BOSS_W = 5.0            # thread boss at each end (M3: 1.0 mm of wall beside the thread)
RAIL_BOSS_L = 8.0             # 1.0 mm of metal behind the 7.0 mm deep tap drill
RAIL_FILLET = 1.5            # inside corner boss / slim rail = step of the boss (depth 6 -> min R 1.1, rule R = H/10 + 0.5)

# ----------------------------------------------------------- panel screws ---
SCREW_X = WALL_T + RAIL_GAP + RAIL_BOSS_W / 2          # 5.3 (and W - 5.3)
SCREW_Z_LOW = FLOOR_T / 2                              # 3.0, into the end faces of the floor
SCREW_Z_HIGH = LID_Z0 - RAIL_H / 2                     # 34.0, into the ends of the lid rails
SCREW_CLEAR_D = 3.4                                    # ISO 273 medium for M3
M3_PILOT_D = 2.5                                       # tap drill, as JLCCNC asks for in the 3D model
TRAY_THREAD_DEPTH, TRAY_PILOT_DEPTH = 6.5, 8.0         # <= 3 x D = 9, unthreaded bottom >= 0.5 x D
LID_THREAD_DEPTH, LID_PILOT_DEPTH = 5.5, 7.0
PANEL_SCREWS = [(x, z) for x in (SCREW_X, W - SCREW_X) for z in (SCREW_Z_LOW, SCREW_Z_HIGH)]
SCREW_HEAD_D, SCREW_HEAD_H = 5.7, 1.65                 # ISO 7380-1 M3 button head

# ------------------------------------------------------------ board bosses --
MB = J["main_board"]
BOARD_HOLES = [(h["x"], h["y"]) for h in MB["mounting_holes_measured_on_board"]]
BOSS_D = 7.0
BOSS_THREAD_DEPTH, BOSS_PILOT_DEPTH = 6.0, 7.5         # boss 3.5 + floor 6.0 = 9.5 available
BOSS_WALL_FILLET = 5.5       # tab-to-wall corner is 31 mm deep: R >= 31/10 + 0.5 = 3.6; R5.5 lets a dia 10 tool (reach 50) do it at 3.1 x D
PCB_SCREW_HEAD_D, PCB_SCREW_HEAD_H = 5.6, 2.4          # ISO 14583 / 7045 M3 pan head

# ------------------------------------------------------------------ feet ----
FOOT_D, FOOT_H = 12.7, 3.5   # 3M Bumpon SJ5012
FEET = [(x, y) for x in (10.0, W - 10.0) for y in (10.0, D - 10.0)]

# ------------------------------------------------------------ front panel ---
FB = J["front_board"]
FRONT_BOARD_Y = FB["top_face_y"]            # 11.0: panel face of the front board
J_BASS, J_PHONES = PARTS["J101"], PARTS["J401"]
SW_PAD, SW_PHONES = PARTS["SW301"], PARTS["SW302"]
POTS = [PARTS[r] for r in ("RV301", "RV302", "RV303")]
METER = [PARTS[r] for r in ("D203", "D204", "D205", "D206", "D207")]
LED_CONN = PARTS["D208"]
LEDS = METER + [LED_CONN]

FRONT_JACK_HOLE = J_BASS["hole"]["d"]       # 11.4; the hole centre in Z is taken from the placed Neutrik model
#                                            (nose axis 8.22 mm above the board; panel_positions.json: 7.53), see pcb.measure()
TOGGLE_HOLE = SW_PAD["hole"]["d"]           # 5.2 for the 10-48 UNS bushing (4.83 mm)

# Alps RK09L, vertical types (single and dual), Alps drawing "RK09L1140 / RK09L1240 / RK09L12D0":
# mounting surface (bushing base) 10.0 mm above the board, bushing M9 x 0.75, LB = 7 mm for L1 = 20 mm,
# shaft tip L1 = 20 mm above the bushing base.  panel_positions.json gives 6.5 / 9.05 mm and a 7.5 mm hole
# (shaft only); both do not fit the part, see docs/08_enclosure_notes.md section 4.
POT_FACE_ABOVE_BOARD = 10.0
POT_BUSHING_D, POT_BUSHING_LEN = 9.0, 7.0
POT_SHAFT_D, POT_SHAFT_L1 = 6.0, 20.0
POT_HOLE = 9.4                               # M9 bushing + 0.4
POT_POCKET_DEPTH = 2.1                       # pot face at Y = 1.0, pocket floor at Y = 0.9 -> web 0.9 mm
POT_POCKET_X = 6.6                           # half width: frame 12.1 wide + 0.55 each side
POT_POCKET_Z = (-5.3, 7.0)                   # below / above the axis: body 9.7 high, terminals up to +6.5
POT_POCKET_R = 1.5
POT_NUT_AF, POT_NUT_T = 12.0, 2.0

# Bivar PLP2-350 press-fit light pipe (data sheet PLP2-XXX rev. Y): pipe dia 2.8, press ribs dia 3.1,
# flange dia 3.3 x 0.8, recommended hole dia 0.115 in +0.003/-0.002 (2.92 +0.08/-0.05), panel 1.2 ... 2.36 mm.
LP_HOLE = 2.92
LP_PIPE_D, LP_LEN = 2.8, 8.9               # PLP2-350: the LED tops are at Y = 9.82 (1.1 mm high LEDs)
LP_FLANGE_D, LP_FLANGE_T = 3.3, 0.8
LP_PANEL_T = 2.0                             # panel thinned to 2.0 mm at the light pipes
LP_RELIEF_D = 4.5                            # leaves a 1.15 mm rib to the Gain pot pocket
LED_TOP_ABOVE_BOARD = 0.6

KNOB_SMALL_D, KNOB_LARGE_D, KNOB_H = 13.0, 19.0, 17.0
KNOB_BORE_DEPTH = 13.0
KNOB_D = {"RV301": KNOB_SMALL_D, "RV302": KNOB_SMALL_D, "RV303": KNOB_LARGE_D}
TOGGLE_NUT_AF, TOGGLE_NUT_T = 7.94, 1.8      # 5/16 in hex
TOGGLE_SPACER = (5.3, 9.0, 1.0)              # DIN 433 M5 washer on the neck behind the panel (ID, OD, t)
PLUG_BODY_D = 16.0

# ------------------------------------------------------------- rear panel ---
REAR_JACKS = [PARTS[r] for r in ("J501", "J502", "J503", "J504")]
REAR_JACK_HOLE = PARTS["J501"]["hole"]["d"]  # 10.0 for the 3/8-32 bushing (9.53 mm)
THRU_HOLE = 12.9                             # shoulder washer for a 3/8 in bushing: shoulder dia 12.7 (1/2 in)
THRU_WASHER_OD, THRU_WASHER_T, THRU_SHOULDER_D, THRU_SHOULDER_L = 15.9, 0.8, 12.7, 1.6
REAR_NUT_AF, REAR_NUT_T = 12.7, 2.4          # 1/2 in hex, supplied with the jack
XLR = PARTS["J505"]
XLR_HOLE = XLR["hole"]["d"]                  # 22.0
# The XLR position in Z and its two fixing holes are measured on the STEP model of the delivered board
# (enclosure/pcb.py: measure()), because panel_positions.json carries the planned axis height (9.0 mm above
# the board) while the placed Neutrik model stands on the board with its axis 12.68 mm above it.
XLR_SCREW_HOLE = 3.2                         # for ST2.9 self-tapping screws into the plastic housing
LIFT = PARTS["SW501"]
USB = PARTS["J701"]
BAY_DEPTH = 2.1                              # recess for USB plug overmould and switch lever, web 0.9 mm
BAY_R = 2.0
USB_PLUG_W, USB_PLUG_H = 12.35, 6.5          # largest overmould the USB Type-C specification allows
BAY_MARGIN = 0.35
USB_SHELL_CLEAR = 0.35
LIFT_LEVER = (2.0, 1.5)                      # lever cross-section (X, Z), SK12D07VG4 drawing

# ---------------------------------------------------------------- lid -------
XLR_RELIEF_DEPTH = 1.0                       # pocket in the underside of the lid above the XLR fixing boss
XLR_RELIEF_MARGIN = 2.5

# --------------------------------------------------------------- materials --
RHO_AL = 2.70e-3                             # g/mm3, 6061
MASS_ELECTRONICS_G = 150.0                   # both boards with all parts (estimate, see notes)
MASS_HARDWARE_G = 40.0                       # knobs, screws, nuts, feet (estimate)
