#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - writes hardware/panel_positions.json: the mechanical position of every part of the main board
that passes through or mates with the front or rear panel PCB, read back from the board file and checked against config.py.

Usage: panel.py [board.kicad_pcb] [out.json]
"""
import json, sys
import pcbnew
import config as cfg

board_path = sys.argv[1] if len(sys.argv) > 1 else cfg.BOARD
out = sys.argv[2] if len(sys.argv) > 2 else cfg.HW + '/panel_positions.json'
b = pcbnew.LoadBoard(board_path)
mm = pcbnew.ToMM
fps = {f.GetReference(): f for f in b.GetFootprints()}
for ref, (x, y, a) in cfg.FIXED.items():
    f = fps[ref]
    px, py = mm(f.GetPosition().x) - cfg.OX, mm(f.GetPosition().y) - cfg.OY
    assert abs(px - x) < 1e-3 and abs(py - y) < 1e-3 and abs((f.GetOrientationDegrees() - a + 180) % 360 - 180) < 1e-3, ref


def pad(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            return round(mm(p.GetPosition().x) - cfg.OX, 3), round(mm(p.GetPosition().y) - cfg.OY, 3)


def front(x): return round(x + cfg.PANEL_X0, 3)
def rear(x): return round(cfg.PANEL_X0 + cfg.W - x, 3)
def z(h): return round(h + cfg.PCB_TOP_Z, 3)


parts = []
def add(ref, what, panel, x, y, h, **kw):
    d = dict(reference=ref, part=what, panel=panel, x=round(x, 3), y=round(y, 3), height_above_board=h,
             panel_x=front(x) if panel == 'front' else rear(x), panel_z=z(h))
    d.update(kw); parts.append(d)

NOTE_Z = 'panel_z = height_above_board + 9.0 mm (top of the board above the lower panel edge: ASSUMED, A41)'
add('J101', 'bass input jack, Neutrik NMJ6HCD2', 'front', cfg.JACK_IN_X, 100.0, 7.5, hole_diameter=11.4, plug_body_diameter=16.0,
    seating='body shoulder on the inner panel face (board edge); chrome ferrule dia 11.2 through the panel, nut outside',
    source='Neutrik NMJ6HCD2 drawing / KiCad footprint: axis 7.5 mm above the board')
add('RV101', 'Gain pot, Alps RK09L12B0A31', 'front', cfg.POT_GAIN_X, 100.0, 6.5, hole_diameter=9.3, shaft='dia 6 flatted, end 15.0 mm before the mounting surface',
    bushing='M9 x 0.75, 5.0 mm long', seating='mounting surface on the inner panel face', knob_diameter_max=11.0)
add('RV301', 'Mix pot, Alps RK09L1220A1B', 'front', cfg.POT_MIX_X, 100.0, 6.5, hole_diameter=9.3, shaft='dia 6 flatted, 15.0 mm', bushing='M9 x 0.75, 5.0 mm long',
    seating='mounting surface on the inner panel face', knob_diameter_max=11.0)
add('RV302', 'Volume pot, Alps RK09L12B0A31', 'front', cfg.POT_VOL_X, 100.0, 6.5, hole_diameter=9.3, shaft='dia 6 flatted, 15.0 mm', bushing='M9 x 0.75, 5.0 mm long',
    seating='mounting surface on the inner panel face', knob_diameter_max=17.0)
add('J401', 'headphone jack, Neutrik NMJ6HCD2', 'front', cfg.JACK_HP_X, 100.0, 7.5, hole_diameter=11.4, plug_body_diameter=16.0,
    seating='body shoulder on the inner panel face (board edge)')
p1, p2, p13, p14 = pad('J901', '1'), pad('J901', '2'), pad('J901', '13'), pad('J901', '14')
add('J901', 'panel connector, 2 x 7 pin header 1.27 mm, right angle (mates with socket J902 on the inside of the front panel PCB)', 'front',
    cfg.HDR_X, cfg.HDR_FACE_Y, 1.9, mates_with='J902',
    pin_tips_y=cfg.HDR_FACE_Y + 4.0, distance_pin_tips_to_inner_panel_face=round(100.0 - cfg.HDR_FACE_Y - 4.0, 3),
    body_front_face_y=cfg.HDR_FACE_Y, body_length_along_x=8.89,
    pin1_board_xy=p1, pin2_board_xy=p2, pin13_board_xy=p13, pin14_board_xy=p14,
    pin_rows={'odd pins 1,3,...,13 (solder row farther from the panel, y = %.2f)' % p1[1]: 'UPPER pin row at the mating face, about 2.5 mm above the board (KiCad model; check the part)',
              'even pins 2,4,...,14 (solder row nearer to the panel, y = %.2f)' % p2[1]: 'LOWER pin row at the mating face, about 1.25 mm above the board'},
    pin_x_on_front_panel={str(n): front(pad('J901', str(n))[0]) for n in range(1, 15)},
    pin1_position='seen from the FRONT (through the panel): pin 1 / 2 column at the RIGHT end (panel x = %.3f), pin 13 / 14 column at the LEFT end (panel x = %.3f); '
                  'J902 on the inside of the panel must have the same pin at the same panel x and the odd row on top' % (front(p1[0]), front(p13[0])),
    nets={'1': 'PAD_SW', '2': 'GND', '3': 'GND', '4': 'HPG_SW_L', '5': 'HPG_SW_R', '6': 'GND', '7': 'GND', '8': '+5V', '9': 'CONN_LED_K',
          '10': 'LED1_K', '11': 'LED2_K', '12': 'LED3_K', '13': 'LED4_K', '14': 'LED5_K'},
    clearance_to_pot_bodies=round((cfg.POT_VOL_X - cfg.POT_MIX_X - 10.7 - 8.89) / 2, 3))
add('J503', 'DI output, XLR male, HOOYA DIN-327', 'rear', cfg.XLR_X, 0.0, 12.5, hole_diameter=22.0,
    fixing_holes='2 x dia 3.2 at +-9.9 mm from the axis on one diagonal; seen from the REAR of the unit with the board at the bottom: UPPER LEFT and LOWER RIGHT '
                 '(read from the front view of the HOOYA drawing; confirm on the part).  Flange 25.3 x 25.3 mm, 2.7 mm thick',
    fixing_holes_board_x_height=[[round(cfg.XLR_X + 9.9, 2), 22.4], [round(cfg.XLR_X - 9.9, 2), 2.6]],
    seating='flange front face on the inner panel face (board edge)', source='HOOYA drawing DIN-327, 2016-12-12')
add('SW501', 'ground-lift slide switch, SHOU HAN SK12D07VG4 (side actuator)', 'rear', cfg.SW_X, 0.0, 1.9, slot_width=5.0, slot_height=2.8,
    lever='2.0 mm wide, 2.0 mm high, travel 2.0 mm (centre at board x = %.1f - 1.0 or + 1.0), protrudes 2.6 mm from the body = 1.0 mm beyond a 1.6 mm panel' % cfg.SW_X,
    seating='body front face on the inner panel face (board edge)', source='3D model of the part (LCSC C393937); not a dimensioned drawing')
add('J501', 'LINE L, HOOYA PJ-611C', 'rear', cfg.LINE_L_X, 0.0, 6.3, hole_diameter=11.4, thread='M11, nose 8.7 mm long',
    seating='front shoulder of the body on the inner panel face (board edge); nut outside', source='HOOYA drawing PJ-611C, 2017-12-22')
add('J502', 'LINE R, HOOYA PJ-611C', 'rear', cfg.LINE_R_X, 0.0, 6.3, hole_diameter=11.4, thread='M11, nose 8.7 mm long',
    seating='front shoulder of the body on the inner panel face (board edge); nut outside')
add('J701', 'USB-C receptacle, HRO TYPE-C-31-M-12', 'rear', cfg.USB_X, -cfg.USB_OVERHANG, 1.63, slot_width=9.4, slot_height=3.6,
    mouth='shell 8.94 x 3.26 mm; the mouth is %.1f mm outside the board edge = %.1f mm behind the outer face of a 1.6 mm panel' % (cfg.USB_OVERHANG, cfg.PANEL_T - cfg.USB_OVERHANG),
    source='KiCad footprint / HRO drawing')
doc = {
    'product': 'bass-(inter)face', 'version': 'prototype v1', 'date': cfg.DATE, 'board_file': 'hardware/bass-interface.kicad_pcb',
    'units': 'mm',
    'coordinate_system': {
        'board': 'x from the LEFT board edge seen from the front, y from the REAR board edge (0) to the FRONT board edge (100); '
                 'KiCad coordinates = board + (%.1f, %.1f)' % (cfg.OX, cfg.OY),
        'front_panel': 'panel_x from the left edge of the 106 mm panel seen from the FRONT = board x + 3.0',
        'rear_panel': 'panel_x from the left edge of the 106 mm panel seen from the REAR = 103.0 - board x',
        'height': NOTE_Z,
        'panel_faces': 'inner face of the front panel at board y = 100.0, inner face of the rear panel at board y = 0.0 (board flush with the profile ends)'},
    'board': {'width_x': cfg.W, 'depth_y': cfg.H, 'thickness': 1.6, 'corner_radius': 0.5,
              'slot_strips': 'x < 2.0 and x > 98.0: no parts, no pads, no outer-layer copper; inner planes end 1.0 mm from these edges',
              'highest_part': 'XLR socket J503, 25.3 mm above the board; electrolytic capacitors 11.5 mm; pots 11.4 mm; jacks 15.6 mm (NMJ6HCD2)'},
    'assumptions_from_the_unverified_box (A41, risk E1)': {
        'board_width_100.0': 'slot-to-slot width of the profile', 'slot_strip_2.0': 'depth of the board slots', 'pcb_top_z_9.0': 'height of the slot',
        'board_depth_100.0': 'profile length; panels sit on the profile ends',
        'what_moves_if_they_change': 'pcb_top_z: every panel_z by the same amount, nothing on the board.  Slot depth below 2.0 mm: the two front jacks may move '
                                     'outwards (config.py JACK_IN_X / JACK_HP_X) and the knob gaps grow; above 2.0 mm or a narrower slot: the board gets narrower and the front row is re-spaced.'},
    'front_panel_knob_spacing': {
        'plug_body_diameter': 16.0,
        'free_gaps_with_knobs_11_11_17': {'bass plug - Gain': round(cfg.POT_GAIN_X - 5.5 - cfg.JACK_IN_X - 8, 2), 'Gain - Mix': round(cfg.POT_MIX_X - cfg.POT_GAIN_X - 11, 2),
                                          'Mix - Volume': round(cfg.POT_VOL_X - cfg.POT_MIX_X - 14, 2), 'Volume - phones plug': round(cfg.JACK_HP_X - 8 - cfg.POT_VOL_X - 8.5, 2)},
        'free_gaps_with_knobs_12_12_18': {'bass plug - Gain': round(cfg.POT_GAIN_X - 6 - cfg.JACK_IN_X - 8, 2), 'Gain - Mix': round(cfg.POT_MIX_X - cfg.POT_GAIN_X - 12, 2),
                                          'Mix - Volume': round(cfg.POT_VOL_X - cfg.POT_MIX_X - 15, 2), 'Volume - phones plug': round(cfg.JACK_HP_X - 8 - cfg.POT_VOL_X - 9, 2)}},
    'panel_only_parts (not on this board; positions are the enclosure phase\'s, these are the columns the board suggests)': {
        'SW901 pad toggle and D906 connected LED': 'above J101: panel_x = %.2f' % front(cfg.JACK_IN_X),
        'SW902 headphone gain toggle': 'above J401: panel_x = %.2f' % front(cfg.JACK_HP_X),
        'D901 ... D905 meter': 'between the Gain and Mix knobs: panel_x about %.2f' % front((cfg.POT_GAIN_X + cfg.POT_MIX_X) / 2)},
    'parts': parts,
}
json.dump(doc, open(out, 'w'), indent=1)
print('written', out, len(parts), 'parts')
for p in parts:
    print('  %-6s %-5s x %7.3f  y %7.3f  h %5.2f  panel_x %7.3f  panel_z %6.2f' % (p['reference'], p['panel'], p['x'], p['y'], p['height_above_board'], p['panel_x'], p['panel_z']))
