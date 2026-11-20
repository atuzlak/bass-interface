"""bass-(inter)face - prototype v1 - placement and plane plan of PCB attempt 2 (2026-11-19).

Everything here is a deliberate decision (enclosure coordinates, mm): where every IC sits and how it is turned, which
small parts are pinned to which pin (hand-over lists of the schematic and firmware reviews), which side a part may use,
the region of each schematic block, and the territory of every supply rail on In2.Cu.
config.py keeps the mechanical frame (outlines, panel parts); this module overrides its attempt-1 floor plan.
"""
import config as cfg

DATE = '2026-11-20'
DY = cfg.ENC_D - 95.0            # rear-anchored items move with the rear panel
FIXED = {k: v for k, v in cfg.FIXED.items() if k[0] in 'JS' or k[:2] == 'RV' or k in ('D203', 'D204', 'D205', 'D206', 'D207', 'D208')}


def M(ref, X, Y, rot=0, side='F'):
    FIXED[ref] = ('main', X + cfg.OX, cfg.OY - Y, rot, side)


def F(ref, X, Z, rot=0, side='B'):
    FIXED[ref] = ('front', X + cfg.OX, cfg.FOY - Z, rot, side)


# ---------------------------------------------------------------- main board ICs and tall parts
# op-amps turned so that V+ (pin 8) looks to the rear/west and V- (pin 4) to the front/east: the +10V and -10V areas of
# In2.Cu are two nested shapes and every op-amp straddles their border.
M('U101', 32.4, 22.8, 90)
M('C108', 17.4, 36.2, 90)
M('C109', 29.2, 36.2, 90)
M('C809', 41.6, 34.2, 90)        # hold-up 470 uF of the mute supply, between the gain capacitors and the FFC (DC only)
M('U802', 58.0, 21.6, 90)        # supervisor comparators, front centre strip
M('U803', 68.0, 21.6, 90)
M('U401', 87.5, 26.0, 0)         # OPA1622: inputs west (FFC), outputs east (phones jack)
M('U501', 21.0, 62.6, 90)        # line driver L/R
M('U502', 42.5, 62.6, 90)        # sub driver / inverter
M('U503', 59.5, 62.6, 90)        # thru + DI driver
M('C530', 76.0, 63.7 + DY, 0)         # DI blocking capacitors in front of the XLR
M('C531', 89.9, 63.7 + DY, 0)
M('U603', 58.0, 46.4, 90)        # PCM1865, analog inputs to the west
M('Y601', 58.8, 39.9, 0)
M('U604', 71.5, 47.4, 90)        # PCM5102A
M('U605', 89.5, 47.6, 0)         # RP2040: USB pins to the rear (towards J701), QSPI rear-west, crystal front
M('U606', 79.85, 51.6, 0)        # flash at the QSPI corner
M('Y602', 90.6, 39.6, 0)
M('U702', 95.6, 36.6, 90)        # +3V3 LDO: input on the +5V stripe, output north into the RP2040 area
M('U703', 81.7, 37.3, 90)        # +3V3A LDO: output west into the converter area
M('U704', 101.5, 31.5, 0)        # TPS2553 at the front end of the right column
M('U705', 100.0, 42.0, 90)        # TPS61085: SW pin 5 rear-east, next to L701 pad 2 and the diode anode
M('L701', 99.3, 48.5, 270)
M('C717', 110.9, 43.0, 90)       # raw +11.7 V 470 uF
M('C721', 110.9, 56.6, 90)       # raw -11.x V 470 uF
M('U706', 103.0, 67.0, 0)         # TPS7A39: inputs west, +10V rear-east, -10V front-east
M('U804', 102.4, 80.4 + DY, 90)       # Type-C advertisement detector next to the CC pins, clear of the USB pair
M('U701', 111.0, 81.2 + DY, 90)       # USB ESD directly at the receptacle
M('D701', 103.5, 48.8, 270)
M('R631', 89.9, 53.7, 90)        # USB series resistors 1.9 mm behind pins 47 / 46, pair spacing
M('R632', 91.5, 53.7, 90)
M('R102', 25.2, 19.75, 0)        # Hi-Z input node, drawn by hand: tip -> R102 -> C102 -> pin 3; 10M / 100p / 3M to ground beside them
M('R101', 25.2, 21.5, 0)
M('C101', 27.7, 21.6, 90)
M('C102', 29.1, 18.2, 0)
M('R103', 33.0, 18.2, 0)
M('C107', 32.4, 26.9, 0)         # 47 pF / 47 k feedback directly behind pins 6 / 7
M('R105', 32.4, 28.5, 0)
M('Q101', 36.75, 18.4, 0)         # clamp transistors on the input side of U101, 3 mm from pin 3, away from the gain-stage output pins
M('Q102', 36.75, 21.95, 180)
# test pads reachable with the lid off (firmware hand-over): BOOT next to GND, TX next to them, on the open strip west of the flash
M('TP601', 75.6, 56.7)
M('TP602', 78.2, 56.7)
M('TP606', 71.6, 56.7)
TP_LABELS = {'TP601': 'BOOT', 'TP602': 'GND', 'TP606': 'TX', 'TP607': 'RX', 'TP603': 'RUN', 'TP604': 'CLK', 'TP605': 'DIO'}

# ---------------------------------------------------------------- pinned small parts: ref -> (anchor ref, anchor pad or None, weight)
STICK = {
    'R106': ('U101', '6', 9), 'R104': ('U101', '5', 8),
    # Hi-Z input node (P5): every part of IN_TIP / IN_A / IN_HIZ within a few mm, feedback parts at pin 6
    
    
    
    # OPA1622 (P4): enable network at pin 8, filtered rails at pins 2 / 4
    'R413': ('U401', '8', 12), 'R414': ('U401', '8', 12), 'C409': ('U401', '8', 12), 'Q401': ('U401', '8', 10),
    'C405': ('U401', '2', 12), 'C406': ('U401', '2', 8), 'C407': ('U401', '4', 12), 'C408': ('U401', '4', 8),
    # TPS2553 (P4): ILIM network at pin 5
    'R705': ('U704', '5', 12), 'R707': ('U704', '5', 12), 'R706': ('R705', '2', 10), 'R708': ('R707', '2', 10), 'Q701': ('R708', '2', 10),
    'C709': ('U704', '1', 10), 'C710': ('U704', '6', 10), 'C711': ('U704', '6', 6),
    # USB receptacle: chassis bond, CC resistors, VBUS filter at the connector
    'R701': ('J701', 'SH', 10), 'R702': ('J701', 'SH', 10), 'C701': ('J701', 'SH', 10), 'R703': ('J701', 'A5', 8), 'R704': ('J701', 'B5', 8),
    'C702': ('U701', '5', 8), 'FB701': ('C702', '1', 8),
    # digital audio (firmware hand-over)
    'R619': ('U603', '17', 12), 'R620': ('U603', '16', 12), 'R621': ('U603', None, 12), 'R622': ('U603', None, 12), 'R633': ('U605', None, 12),
    
    'C620': ('Y601', '1', 10), 'C621': ('Y601', '3', 10), 'C631': ('Y602', '1', 10), 'C632': ('Y602', '3', 10), 'R630': ('Y602', '3', 10),
    # boost converter hot loop and pump on the top side at the switch pin
    'C714': ('D701', '1', 10), 'C715': ('D701', '1', 8), 'C718': ('L701', '2', 8), 'D702': ('C718', '2', 8), 'D703': ('C718', '2', 8),
    'C719': ('D703', '2', 8), 'FB702': ('C717', '1', 6), 'C716': ('C717', '1', 6), 'FB703': ('C721', '2', 6), 'C720': ('C721', '2', 6),
    # megohm nodes of the supervisor (P6)
    'C811': ('Q801', '1', 9), 'D803': ('Q801', '1', 9), 'D804': ('Q801', '1', 9), 'R819': ('Q801', '1', 9),
    'C812': ('Q803', '1', 9), 'R821': ('Q803', '1', 9), 'R823': ('Q803', '1', 9), 'R827': ('Q803', '1', 9),
    # FFC supply feed parts at J302 pins 1 / 4 / 6
    'R303': ('J302', '1', 8), 'R302': ('J302', '4', 8), 'R301': ('J302', '6', 8), 'C301': ('J302', '1', 6),
}
ANY_SIDE = {'C811', 'D803', 'D804', 'R819', 'C812', 'R821', 'R823', 'R827', 'C716', 'C720', 'FB702', 'FB703', 'C719', 'D702', 'D703', 'C715', 'C711', 'C406', 'C408', 'C301', 'R706', 'R708', 'Q701'}   # pinned, but may sit under the pin
TOP_ONLY_EXTRA = set(STICK)       # pinned parts stay on the component side of their IC

# ---------------------------------------------------------------- regions per schematic block (enclosure X0, Y0, X1, Y1)
REG = {   # title prefix: (top rects, bottom rects)
    'Bass input jack': ([(23.9, 16.8, 48, 27.4)], [(23.9, 16.8, 36.5, 27.4)]),
    'Gain stage': ([(23.9, 16.8, 48, 27.4), (11.4, 27.8, 36, 41.5)], [(23.9, 16.8, 36.5, 41.5)]),
    'Instrument-connected': ([(23.9, 16.8, 48, 27.4)], [(4, 3.8, 48, 27.4)]),
    'Board-to-board': ([(64, 35.6, 80, 38.5)], [(62, 26, 80, 38.5)]),
    'Headphone amplifier': ([(78.5, 16.8, 97, 35.2)], [(78.5, 9, 116.4, 36)]),
    'Line output L': ([(3.8, 56, 20, 69.3 + DY)], [(3.8, 56, 20, 90 + DY)]),
    'Line output R': ([(20, 56, 36, 69.3 + DY)], [(20, 56, 36, 90 + DY)]),
    'Line drivers': ([(14, 56, 52, 69.3 + DY)], [(14, 56, 52, 90 + DY)]),
    'Thru output': ([(52, 56, 69, 69.3 + DY)], [(52, 56, 69, 90 + DY)]),
    'DI output': ([(69, 55.5, 97, 58.2 + DY)], [(69, 56, 97, 91 + DY)]),
    'ADC input protection': ([(35.5, 36.5, 53, 56), (4, 42, 36, 56)], [(35.5, 36.5, 53, 56), (4, 42, 36, 56)]),
    'PCM1865': ([(52, 36.5, 66, 56)], [(52, 36.5, 66, 56)]),
    'PCM5102A': ([(64, 36.5, 79, 56)], [(64, 36.5, 79, 56)]),
    'RP2040': ([(78, 38, 97, 58.2 + DY)], [(78, 38, 97, 58)]),
    'USB-C receptacle': ([(99, 70, 116.4, 86 + DY)], [(97, 70, 116.4, 91 + DY)]),
    '3.3 V regulators': ([(76, 35.2, 99, 41)], [(76, 35.2, 99, 41)]),
    'USB budget guard': ([(97.2, 27.6, 116.4, 37.5)], [(97.2, 27.6, 116.4, 37.5)]),
    'Boost converter': ([(97.2, 36, 116.4, 59)], [(97.2, 30, 116.4, 62)]),
    '+/-10 V dual': ([(99.4, 59, 105.4, 75.0), (99.4, 63.6, 116.4, 75.0)], [(97.2, 55, 116.4, 71 + DY)]),
    'References, VBUS': ([(48.5, 16.8, 80, 26.4)], [(48.5, 9.5, 80, 36)]),
    'Mute lines': ([(48.5, 16.8, 80, 26.4)], [(48.5, 9.5, 80, 36)]),
    'Type-C current': ([(99, 69, 116.4, 84 + DY)], [(96, 69, 116.4, 90 + DY)]),
}
# front board (X0, Z0, X1, Z1): all SMD parts on the rear face (B), the panel side carries pots, toggles, LEDs and the FFC connector
REG_FRONT = {
    'Full-wave': [(23.6, 12.6, 50.0, 35.6)],
    'Threshold ladder': [(30.0, 12.6, 62.0, 35.6)],
    'Board-to-board': [(60.0, 12.6, 90.0, 24.0)],
    'Pad switch': [(9.0, 27.8, 40.0, 35.6)],
    'Mix cross-fader': [(48.0, 12.6, 78.0, 35.6)],
    'Volume and phones': [(72.0, 12.6, 111.0, 35.6)],
}
KEEPOUT_TOP_MAIN = [(22.8, 9.0, 97.2, 16.4), (48.0, 26.6, 80.0, 30.0)]

# ---------------------------------------------------------------- In2.Cu territories (enclosure rects; a rail's via is only ever placed inside its own territory)
TERR_MAIN = {
    '+5V': [(106.5, 58.5, 116.2, 84.5 + DY), (111.8, 30, 116.2, 58.5), (48.5, 30.2, 116.2, 35.0), (97.5, 75.4, 116.2, 84.5 + DY)],
    '+3V3A': [(50.5, 35.8, 77.5, 42.4), (77.5, 35.8, 81.6, 39.6)],
    '+3V3': [(62.8, 43.2, 97.5, 56.5), (82.2, 35.8, 97.5, 43.2), (77.5, 40.2, 82.2, 43.2)],
    '-10V': [(30.2, 16.6, 81.0, 29.4), (30.2, 29.4, 49.8, 62.4), (14.0, 57.0, 99.0, 62.4), (99.0, 57.0, 106.0, 65.6)],
    '+10V': [(3.8, 62.9, 99.0, 91.2 + DY), (3.8, 28.0, 13.5, 62.9), (3.8, 28.0, 29.6, 56.5), (6.8, 3.8, 29.6, 28.0), (6.8, 3.8, 97.0, 14.0), (99.0, 68.4, 106.0, 74.6)],
}
TERR_FRONT = {      # X0, Z0, X1, Z1: three stripes; +5V_F passes under the body of J301 to its pin 1
    '+5V_F': [(23.8, 12.6, 80.0, 17.4), (23.8, 12.6, 50.0, 20.4)],
    '-10V_F': [(23.8, 21.0, 96.6, 27.2)],
    '+10V_F': [(9.0, 27.8, 111.0, 35.6)],
}
# plane-only vias that make the front strip of the main board part of the +10V area (otherwise the split hands it to a front-board net across the bridges)
STITCH = {'+10V': [(34.0, 4.5), (46.0, 4.5), (58.0, 4.5), (80.0, 4.5), (88.0, 4.5)]}
SILK_MAIN = (60.0, 7.8)       # product name / version, date line 1.9 mm in front of it: free strip in front of the front board
SILK_FRONT = (60.0, 35.0)     # rear face of the front board, top edge

# ---------------------------------------------------------------- routing plan
# nets laid by script before anything else, in this order: (net, width mm, top layer only)
CRIT_NETS = [
    ('/input/IN_TIP', 0.25, True), ('/input/IN_A', 0.25, True), ('/input/IN_HIZ', 0.2, True),
    ('/power/BOOST_SW', 0.5, True), ('/power/VBOOST', 0.5, True), ('/power/PUMP_X', 0.5, False), ('/power/VPUMP_N', 0.5, False),
    ('/power/+5V_SW', 0.5, False), ('/power/VBUS', 0.5, False), ('VRAW_P', 0.5, False), ('VRAW_N', 0.5, False),
    ('/headphone/VHP_P', 0.4, False), ('/headphone/VHP_N', 0.4, False),
    ('/headphone/HPA_OL', 0.4, True), ('/headphone/HPA_OR', 0.4, True), ('/headphone/HP_L', 0.4, False), ('/headphone/HP_R', 0.4, False),
    ('/usb_audio/XIN', 0.2, True), ('/usb_audio/XTAL_O', 0.2, True), ('/usb_audio/XOUT', 0.2, True), ('/usb_audio/ADC_XI', 0.2, True), ('/usb_audio/ADC_XO', 0.2, True),
    ('/usb_audio/ADC_BCK', 0.2, True), ('/usb_audio/ADC_LRCK', 0.2, True), ('/usb_audio/I2S_BCK', 0.2, False), ('/usb_audio/I2S_LRCK', 0.2, False),
    ('/usb_audio/+1V1', 0.2, False), ('/power/ILIM', 0.2, True), ('/power/ILIM_A', 0.2, False), ('/power/ILIM_B', 0.2, False),
    ('/supervisor/D_PWR', 0.2, False), ('/supervisor/D_MON', 0.2, False),
    ('GAIN_INV', 0.2, False), ('BUF_OUT', 0.2, False), ('PAD_OUT', 0.2, False), ('BASS', 0.2, False), ('GAIN_B', 0.2, False),
    ('/usb_audio/VCLP', 0.3, False), ('/usb_audio/VCLN', 0.3, False), ('/supervisor/+5V_HOLD', 0.3, False), ('CHASSIS', 0.5, False),
]
# analog audio nets = every other net with a pin in these schematic blocks: laid by the scripted router under the same rules
ANALOG_BLOCKS = ('Bass input', 'Gain stage', 'Full-wave', 'Board-to-board', 'Pad switch', 'Mix cross-fader', 'Volume and phones', 'Headphone amplifier',
                 'Line output', 'Line drivers', 'Thru output', 'DI output', 'ADC input protection')
ANALOG_WIDTH = {'/outputs/THRU_SLV': 0.3, '/outputs/THRU_HOT': 0.3, '/outputs/DI_HOT': 0.3, '/outputs/DI_COLD': 0.3, '/outputs/DI_PIN1': 0.3,
                '/outputs/LINE_L_HOT': 0.3, '/outputs/LINE_L_COLD': 0.3, '/outputs/LINE_R_HOT': 0.3, '/outputs/LINE_R_COLD': 0.3,
                '/outputs/SUB_HOT': 0.3, '/outputs/SUB_COLD': 0.3, '/mix_monitor/HDR_P10': 0.3, '/mix_monitor/HDR_N10': 0.3, '/mix_monitor/HDR_P5': 0.3}
USB_NETS = ['USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM']

# USB pair centre line (enclosure X, Y): J701 -> U701 -> between XLR/C531 and the +/-10 V regulator -> R631/R632 -> RP2040 pins 46/47
USB_PATH = [(111.0, 84.6 + DY), (111.0, 78.6 + DY), (107.2, 74.8 + DY), (101.6, 74.8 + DY), (98.2, 71.4 + DY), (98.2, 60.9), (93.2, 55.9), (90.7, 55.9)]

SPLIT_NETS = ['+5V', '+3V3', '+3V3A', '+10V', '-10V', '+5V_F', '+10V_F', '-10V_F']
SPLIT_OPTIONS = ['--res', '0.3', '--gap', '0.3', '--min-neck', '0.4', '--edge', '1.2']   # 1.2 mm pull-back from the edge (no slivers behind edge connectors, nothing crosses the bridges); 0.4 mm: web between 2.0 mm pitch THT pads

EARLY_NETS = ['/usb_audio/+1V1', '/power/+5V_SW', 'VRAW_P', 'VRAW_N']      # laid before the supply fan-out: they end on 0.2 / 0.25 mm pads between other pins

ESCAPE_PARTS = ('U605', 'U706', 'U603', 'U604', 'U401', 'U705')
