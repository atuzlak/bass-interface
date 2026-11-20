#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - writes hardware/panel_positions.json for the enclosure phase (from config.py and the board)."""
import json, sys
import pcbnew
import config as cfg, plan

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else cfg.BOARD)
mm = pcbnew.ToMM
pos = {fp.GetReference(): (mm(fp.GetPosition().x), mm(fp.GetPosition().y), fp.GetOrientationDegrees()) for fp in b.GetFootprints()}
Z0 = cfg.PCB_TOP_Z
NMJ_AXIS, ACJS_AXIS, XLR_AXIS, USB_AXIS = 7.53, 6.5, 9.0, 1.62
items = []
def add(ref, name, panel, X, Y, Z, **kw):
    kx, ky, rot = pos[ref]
    d = dict(reference=ref, name=name, panel=panel, x=round(X, 3), y=round(Y, 3), z=round(Z, 3),
             height_above_board=kw.pop('h'), board=kw.pop('board'), kicad_xy=[round(kx, 3), round(ky, 3)], kicad_rotation=rot)
    d.update(kw); items.append(d)

yf, yr = cfg.Y_FRONT_IN, cfg.Y_REAR_IN
fy = cfg.FRONT_FACE_Y
# front panel: x = enclosure X of the axis, y = plane the part seats on, z = height of the axis
add('J101', 'Bass input jack (Neutrik NMJ6HCD2)', 'front', cfg.X_BASS, yf, Z0 + NMJ_AXIS, h=NMJ_AXIS, board='main', hole_d=11.4,
    body_w=18.2, body_h=15.67, body_depth=20.7, nose_d=10.0, nose_len=3.1, note='body shoulder seats on the inner panel face; shoulder position taken from the EasyEDA STEP model (10.4 mm in front of the middle pin row): verify on the part')
add('J401', 'Headphone jack (Neutrik NMJ6HCD2)', 'front', cfg.X_PHONES, yf, Z0 + NMJ_AXIS, h=NMJ_AXIS, board='main', hole_d=11.4,
    body_w=18.2, body_h=15.67, body_depth=20.7, nose_d=10.0, nose_len=3.1)
add('SW301', 'PAD toggle (2MS1T1B1M2QES)', 'front', cfg.X_BASS, fy, cfg.Z_TOGGLE, h=8.0, board='front', hole_d=5.2, body_w=5.08, body_h=8.14,
    bushing='10-48 UNS, 5.0 mm long from the shoulder', lever_tip=22.6, lever_up='-10 dB pad on (pins 2-3 closed)', lever_down='0 dB')
add('SW302', 'PHONES gain toggle (2MD3T1B1M2QES, on-off-on)', 'front', cfg.X_PHONES, fy, cfg.Z_TOGGLE, h=8.0, board='front', hole_d=5.2, body_w=9.14,
    body_h=8.14, bushing='10-48 UNS, 5.0 mm long from the shoulder', lever_tip=22.6, lever_up='High (pins 2-1 / 5-4 closed)', lever_centre='Low', lever_down='Low')
for ref, name, X, body in (('RV301', 'Gain pot (Alps RK09L1140A2U, single)', cfg.X_GAIN, 6.5), ('RV302', 'Mix pot (Alps RK09L1240A12, dual)', cfg.X_MIX, 9.05),
                           ('RV303', 'Volume pot (Alps RK09L12D0A1T, dual)', cfg.X_VOL, 9.05)):
    add(ref, name, 'front', X, fy, cfg.Z_KNOB, h=body, board='front', hole_d=7.5, shaft_d=6.0, shaft_len_from_board=20.0, body_w=9.8, body_h=11.4,
        bushing='M9 x 0.75, 5 mm above the body (Alps drawing; body height of the dual types not verified, see docs/11_risks.md P-R2)',
        clockwise='more gain' if ref == 'RV301' else ('towards USB playback' if ref == 'RV302' else 'louder'), pins='above the shaft')
for i, (ref, col) in enumerate((('D203', 'green'), ('D204', 'green'), ('D205', 'green'), ('D206', 'amber'), ('D207', 'red (clip)'))):
    add(ref, 'Meter LED %d (%s), 0603' % (i + 1, col), 'front', cfg.X_METER, fy, cfg.METER_Z[i], h=0.6, board='front', light_pipe=True)
add('D208', 'Instrument-connected LED (white), 0603', 'front', cfg.X_CONN_LED, fy, cfg.Z_CONN_LED, h=0.6, board='front', light_pipe=True)
# rear panel
for ref, name, X, ins in (('J501', 'Line L', cfg.X_LINE_L, False), ('J502', 'Line R', cfg.X_LINE_R, False), ('J503', 'Sub', cfg.X_SUB, False), ('J504', 'Thru', cfg.X_THRU, True)):
    add(ref, name + ' jack (Amphenol ACJS-MHOM)', 'rear', X, yr, Z0 + ACJS_AXIS, h=ACJS_AXIS, board='main', hole_d=10.0, bushing='3/8-32 UNEF, 8.2 mm long',
        body_w=15.75, body_h=12.7, body_depth=22.0, body_offset='body spans X-9.32 ... X+6.43 (axis is off-centre)', insulated_from_panel=ins)
add('J505', 'DI out XLR (Neutrik NC3MAAH)', 'rear', cfg.X_XLR, yr, Z0 + XLR_AXIS, h=XLR_AXIS, board='main', hole_d=22.0, flange=25.3,
    note='flange front taken as 20.5 mm in front of the pin row (KiCad footprint): verify on the part; moved 1.2 mm towards Thru against the concept (83.35 -> 82.15) to clear the lift switch')
add('SW501', 'Ground-lift slide switch (SK12D07VG4)', 'rear', cfg.X_LIFT, yr, Z0 + 2.2, h=2.2, board='main', slot_w=5.5, slot_h=2.5, lever_travel=2.0,
    lever_len=2.6, body_w=8.7, body_h=4.4, note='lever moves along X; body front on the inner panel face')
add('J701', 'USB-C receptacle (HRO TYPE-C-31-M-12)', 'rear', cfg.X_USB, yr + cfg.USB_INTO_PANEL, Z0 + USB_AXIS, h=USB_AXIS, board='main', shell_w=8.94, shell_h=3.26,
    note='y = plane of the shell mouth, 1.0 mm inside the 3 mm rear panel; the panel needs a pocket or slot for the plug overmould (about 12.5 x 6.6 mm)')

out = {
    'product': 'bass-(inter)face', 'version': 'prototype v1', 'date': plan.DATE, 'units': 'mm',
    'coordinates': 'enclosure frame of docs/03_enclosure_concept.md: x from the left edge seen from the front, y from the outer front face, z from the underside of the tray. '
                   'kicad: main board x = X + %.1f, y = %.1f - Y (top view); front board x = X + %.1f, y = %.1f - Z (seen from the panel side)' % (cfg.OX, cfg.OY, cfg.OX, cfg.FOY),
    'envelope': {'w': 120.0, 'd': cfg.ENC_D, 'h': 40.0, 'panel_t': cfg.PANEL_T, 'floor_t': 6.0, 'standoff': 3.5, 'pcb_t': 1.6, 'pcb_top_z': Z0},
    'main_board': {'x0': cfg.MX0, 'x1': cfg.MX1, 'y0': cfg.MY0, 'y1': cfg.MY1, 'width': round(cfg.MX1 - cfg.MX0, 2), 'depth': round(cfg.MY1 - cfg.MY0, 2),
                   'top_z': Z0, 'max_part_height_top': 10.5, 'max_part_height_bottom': 1.3, 'tht_pin_protrusion_bottom': 2.5,
                   'mounting_holes': [{'x': X, 'y': Y, 'd': cfg.MOUNT_D, 'for': 'M3 standoff 3.5 mm, hole not plated'} for (X, Y) in cfg.MOUNT_HOLES],
                   'keep_clear_top': 'no part higher than 1 mm for 9.0 < y < 16.4 between the front jacks (front board and FFC)'},
    'front_board': {'x0': cfg.FX0, 'x1': cfg.FX1, 'z0': cfg.FZ0, 'z1': cfg.FZ1, 'width': round(cfg.FX1 - cfg.FX0, 2), 'height': round(cfg.FZ1 - cfg.FZ0, 2),
                    'notch': {'below_z': cfg.F_NOTCH_Z, 'x_less_than': cfg.F_NOTCH_X0, 'x_greater_than': cfg.F_NOTCH_X1},
                    'top_face_y': fy, 'rear_face_y': fy + 1.6, 'thickness': 1.6, 'held_by': 'the two toggle bushings (nuts on the front panel)',
                    'max_part_height_rear_face': 1.8, 'tht_pin_protrusion_rear': 2.5,
                    'note': 'top face = panel side. top_face_y = inner panel face + 8.0 mm (toggle shoulder). The FFC lets this distance vary by several mm.'},
    'ffc': {'front_connector': 'J301', 'main_connector': 'J302', 'x_centre': cfg.X_FFC, 'cable': '24-pin, 1.0 mm pitch, 50 mm, type B (contacts on opposite faces), e.g. LCSC C42434354',
            'cable_width': 25.0, 'front_mouth_z': cfg.Z_FFC - 3.4, 'main_mouth_y': cfg.Y_FFC_MOUTH,
            'path': 'down from J301, under the lower edge of the front board, in an arc (about 17 mm high) to J302'},
    'break_off_bridges': {'x': cfg.BRIDGES_X, 'width': cfg.BRIDGE_W, 'note': 'the sections are delivered as one piece; cut the three bridges, file the edges flush'},
    'parts': items,
}
# ---- attempt 4: everything is checked against / completed from the final board file
T_STEP = 1.52          # thickness of the board body in the STEP export (stack-up without solder mask); nominal board 1.6 mm
dev = []
for it in items:
    ref = it['reference']; kx, ky = it['kicad_xy']; fx, fy_ = cfg.FIXED[ref][1], cfg.FIXED[ref][2]
    dev.append(max(abs(kx - fx), abs(ky - fy_)))
    it['footprint_origin_deviation_from_plan'] = round(dev[-1], 4)
    if it['board'] == 'front':
        it['axis_height_above_main_board_top'] = round(it['z'] - Z0, 3)
        it['seating_plane'] = 'panel face (F side) of the front board, enclosure y = %.1f; the part stands %.1f mm (body) towards the panel' % (fy, it['height_above_board']) if not it.get('light_pipe') else \
            'LED on the panel face of the front board, enclosure y = %.1f; light pipe from there to the panel' % fy
        if it.get('light_pipe'): it['hole'] = {'shape': 'round', 'd': None, 'note': 'diameter = press-fit diameter of the chosen light pipe (enclosure phase); LED emitting area 1.6 x 0.8 mm, %.1f mm behind the inner panel face' % (fy - yf)}
        else: it['hole'] = {'shape': 'round', 'd': it['hole_d']}
    else:
        it['axis_height_above_main_board_top'] = it['height_above_board']
        if ref == 'SW501': it['hole'] = {'shape': 'slot (rectangle with rounded ends)', 'w': it['slot_w'], 'h': it['slot_h']}; it['seating_plane'] = 'body front on the inner face of the rear panel, enclosure y = %.1f' % yr
        elif ref == 'J701': it['hole'] = {'shape': 'rounded rectangle', 'w': 9.4, 'h': 3.7, 'corner_r': 1.6, 'note': 'shell 8.94 x 3.26 mm + 0.2 mm all round; plug overmould needs a 12.5 x 6.6 mm pocket from outside'}; it['seating_plane'] = 'shell mouth %.1f mm inside the rear panel (enclosure y = %.1f); soldered to the main board, not fixed to the panel' % (cfg.USB_INTO_PANEL, yr + cfg.USB_INTO_PANEL)
        else: it['hole'] = {'shape': 'round', 'd': it['hole_d']}; it['seating_plane'] = 'inner face of the %s panel, enclosure y = %.1f' % (it['panel'], yf if it['panel'] == 'front' else yr)
r224 = b.FindFootprintByReference('R224'); rp = r224.GetPosition()
[i for i in items if i['reference'] == 'D208'][0]['neighbour_on_panel_face'] = {
    'reference': 'R224', 'what': '0603 resistor, 0.45 mm high (not higher than the LED)', 'x': round(mm(rp.x) - cfg.OX, 2), 'z': round(cfg.FOY - mm(rp.y), 2),
    'side': 'rear face' if r224.IsFlipped() else 'panel face', 'note': 'centre %.1f mm above the LED centre: the light pipe of D208 must end above the board, not sit on it' % (cfg.FOY - mm(rp.y) - cfg.Z_CONN_LED)}
out['front_board']['parts_on_panel_face'] = sorted(fp.GetReference() for fp in b.GetFootprints() if not fp.IsFlipped() and mm(fp.GetPosition().y) > 119.5 and not fp.GetReference().startswith('FID'))
assert max(dev) < 0.01, 'a panel part is not where config.py says: %r' % [(i['reference'], d) for i, d in zip(items, dev) if d >= 0.01]
mm_ = pcbnew.ToMM
circ = sorted((round(mm_(d.GetCenter().x) - cfg.OX, 3), round(cfg.OY - mm_(d.GetCenter().y), 3), round(mm_(d.GetRadius()) * 2, 3)) for d in b.GetDrawings()
              if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_CIRCLE and mm_(d.GetRadius()) > 1.0)
out['main_board']['mounting_holes_measured_on_board'] = [{'x': x, 'y': y, 'd': d_} for x, y, d_ in circ]
assert sorted((x, y) for x, y, _ in circ) == sorted((float(x), float(y)) for x, y in cfg.MOUNT_HOLES), circ
out['main_board']['outline_kicad'] = dict(zip(('x0', 'y0', 'x1', 'y1'), [round(v, 3) for v in cfg.main_rect_k()]))
(ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = cfg.front_rects_k()
out['front_board']['outline_polygon_xz'] = [[round(x - cfg.OX, 3), round(cfg.FOY - y, 3)] for x, y in
                                            [(ax0, ay0), (ax1, ay0), (ax1, ay1), (bx1, ay1), (bx1, by1), (bx0, by1), (bx0, ay1), (ax0, ay1)]]
out['front_board']['outline_note'] = 'full width (ears with the toggles) only above z = %.1f; below that the board is %.1f mm wide so that the bodies of the two front jacks pass under the ears' % (cfg.F_NOTCH_Z, cfg.F_NOTCH_X1 - cfg.F_NOTCH_X0)
out['front_board']['mounting_holes'] = []
out['front_board']['mounting'] = 'no screw holes: held by the bushings of SW301 / SW302 (nuts on the front panel) and guided by the three pot shafts'
def conn(ref):
    fp = b.FindFootprintByReference(ref); bb = fp.GetBoundingBox(False); p = fp.GetPosition()
    return fp, mm_(p.x), mm_(p.y), [mm_(bb.GetLeft()), mm_(bb.GetTop()), mm_(bb.GetRight()), mm_(bb.GetBottom())]
f1, x1, y1, bb1 = conn('J301'); f2, x2, y2, bb2 = conn('J302')
out['ffc'].update({
    'J301': {'board': 'front', 'side': 'panel face (F)' if not f1.IsFlipped() else 'rear face (B)', 'x': round(x1 - cfg.OX, 3), 'z': round(cfg.FOY - y1, 3),
             'footprint_extent_x': [round(bb1[0] - cfg.OX, 2), round(bb1[2] - cfg.OX, 2)], 'footprint_extent_z': [round(cfg.FOY - bb1[3], 2), round(cfg.FOY - bb1[1], 2)],
             'kicad_xy': [round(x1, 3), round(y1, 3)], 'kicad_rotation': f1.GetOrientationDegrees(), 'body_height_above_board': 2.5},
    'J302': {'board': 'main', 'side': 'top (F)' if not f2.IsFlipped() else 'bottom (B)', 'x': round(x2 - cfg.OX, 3), 'y': round(cfg.OY - y2, 3),
             'footprint_extent_x': [round(bb2[0] - cfg.OX, 2), round(bb2[2] - cfg.OX, 2)], 'footprint_extent_y': [round(cfg.OY - bb2[3], 2), round(cfg.OY - bb2[1], 2)],
             'kicad_xy': [round(x2, 3), round(y2, 3)], 'kicad_rotation': f2.GetOrientationDegrees(), 'body_height_above_board': 2.5}})
out['coordinate_system'] = {
    'frame': 'enclosure frame, right-handed, mm: X = width from the outer left edge seen from the front (0 ... 120), Y = depth from the outer front face (0 ... %.0f), Z = height from the underside of the tray (0 ... 40)' % cfg.ENC_D,
    'part_fields': 'for every part x / z locate the axis (centre of the panel opening) on its panel, y is the plane the part seats on (seating_plane); height_above_board is measured from the component face of the board the part is soldered to',
    'main_board_in_kicad': 'top view (F.Cu up): X = kicad_x - %.1f, Y = %.1f - kicad_y; top face at Z = %.1f' % (cfg.OX, cfg.OY, Z0),
    'front_board_in_kicad': 'seen from the panel side (F.Cu towards the front panel): X = kicad_x - %.1f, Z = %.1f - kicad_y; F.Cu face at Y = %.1f' % (cfg.OX, cfg.FOY, fy)}
out['placement_for_enclosure'] = {
    'important': 'The board is manufactured as ONE flat panel (main board + front board, three break-off bridges). In the product the front board is cut off and stands UPRIGHT behind the front panel, parallel to it, F.Cu (pots, toggles, LEDs, J301) facing the panel. hardware/bass-interface.step shows the flat panel as manufactured and must NOT be placed in the enclosure as it is; use the two section files.',
    'board_thickness': {'nominal': 1.6, 'in_step_files': T_STEP, 'note': 'the STEP board body is the stack-up without solder mask (z = 0 ... %.2f); align the component (F) faces as given below' % T_STEP},
    'main_section': {'step': 'hardware/step/main.step', 'step_frame': 'x = enclosure X, y = enclosure Y, z = 0 at the bottom (B.Cu) face, F.Cu face at z = %.2f' % T_STEP,
                     'transform_to_enclosure': 'translate only: (X, Y, Z) = (x, y, z + %.2f)  -> F.Cu face at Z = %.1f' % (Z0 - T_STEP, Z0),
                     'translation': [0.0, 0.0, round(Z0 - T_STEP, 3)], 'rotation': 'none'},
    'front_section': {'step': 'hardware/step/front.step', 'step_frame': 'x = enclosure X, y = enclosure Z (height), z = board normal: 0 at the rear (B.Cu) face, F.Cu face at z = %.2f, parts for the panel point to +z' % T_STEP,
                      'transform_to_enclosure': 'rotate +90 deg about the X axis, then translate: (X, Y, Z) = (x, %.2f - z, y)  -> F.Cu face at Y = %.1f (%.1f mm behind the inner face of the front panel), pointing to -Y (towards the front panel)' % (fy + T_STEP, fy, fy - yf),
                      'rotation': {'axis': [1, 0, 0], 'angle_deg': 90}, 'translation_after_rotation': [0.0, round(fy + T_STEP, 3), 0.0],
                      'matrix_rows': [[1, 0, 0, 0.0], [0, 0, -1, round(fy + T_STEP, 3)], [0, 1, 0, 0.0]],
                      'check': 'after the transform the lower edge of the front board is at Z = %.1f (%.1f mm above the main board top face at Z = %.1f), its upper edge at Z = %.1f, and it spans X = %.1f ... %.1f' % (cfg.FZ0, cfg.FZ0 - Z0, Z0, cfg.FZ1, cfg.FX0, cfg.FX1)},
    'panel_step': {'step': 'hardware/bass-interface.step', 'step_frame': 'flat panel as manufactured; x = enclosure X, y = enclosure Y for the main section (same frame as main.step); the front section lies flat in front of it at y = Z - %.1f' % (cfg.FOY - cfg.OY),
                   'use': 'manufacturing view and PCB renders only'},
    'link': 'the sections are connected only by the 24-pin FFC between J301 (front board, panel face, mouth downwards) and J302 (main board, top, mouth towards the front); see ffc'}
json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else cfg.HW + '/panel_positions.json', 'w'), indent=1, ensure_ascii=False)
print('panel_positions.json:', len(items), 'parts, max deviation from plan %.4f mm' % max(dev))
