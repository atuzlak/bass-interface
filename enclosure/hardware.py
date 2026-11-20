"""bass-(inter)face - prototype v1 - bought hardware as simple solids.

Used for the fit report (hardware against enclosure and against the boards), for the mock-up render and for
enclosure/out/hardware.step.  Screw shanks are drawn with the thread root diameter (2.4 mm for M3).
The group "part_real" is not hardware: it shows the real length of pot bushings / shafts (Alps drawing, L1 = 20 mm,
LB = 7 mm; the STEP model on the board is the 15 mm version cut to 20 mm above the board) and the lever of the lift
switch, which the STEP model does not contain.
"""
import cadquery as cq

import params as P
from parts import box, cyl_y, cyl_z, hex_y


def _u(acc, s):
    return s if acc is None else acc.union(s)


def knob_bottom_y():
    """Outer end of the real shaft is 19 mm in front of the panel; the knob bore is 13 mm deep."""
    tip = P.FRONT_BOARD_Y - P.POT_FACE_ABOVE_BOARD - P.POT_SHAFT_L1          # -19.0
    return tip + P.KNOB_BORE_DEPTH - 0.5                                       # -6.5


def make(M):
    G = {}
    # ---- panel screws (ISO 7380-1 M3 x 8, black) and board screws (M3 x 6 pan head)
    s = None
    for x, z in P.PANEL_SCREWS:
        s = _u(s, cyl_y(x, z, P.SCREW_HEAD_D, -P.SCREW_HEAD_H, 0).union(cyl_y(x, z, 2.4, 0, 8.0)))
        s = _u(s, cyl_y(x, z, P.SCREW_HEAD_D, P.D, P.D + P.SCREW_HEAD_H).union(cyl_y(x, z, 2.4, P.D - 8.0, P.D)))
    G["screws_panel"] = s
    s = None
    for x, y in P.BOARD_HOLES:
        s = _u(s, cyl_z(x, y, P.PCB_SCREW_HEAD_D, P.PCB_TOP_Z, P.PCB_TOP_Z + P.PCB_SCREW_HEAD_H)
               .union(cyl_z(x, y, 2.4, P.PCB_TOP_Z - 6.0, P.PCB_TOP_Z)))
    G["screws_board"] = s
    # ---- feet
    s = None
    for x, y in P.FEET:
        s = _u(s, cyl_z(x, y, P.FOOT_D, -P.FOOT_H, 0).faces("<Z").edges().fillet(2.5))
    G["feet"] = s
    # ---- pots: real bushing / shaft, nuts, knobs
    real, nuts, knobs, marks = None, None, None, None
    face_y = P.FRONT_BOARD_Y - P.POT_FACE_ABOVE_BOARD                           # 1.0
    kb = knob_bottom_y()
    for p in P.POTS:
        x, z = p["x"], p["z"]
        real = _u(real, cyl_y(x, z, P.POT_BUSHING_D, face_y - P.POT_BUSHING_LEN, face_y)
                  .union(cyl_y(x, z, P.POT_SHAFT_D, face_y - P.POT_SHAFT_L1, face_y - P.POT_BUSHING_LEN)))
        nuts = _u(nuts, hex_y(x, z, P.POT_NUT_AF, -P.POT_NUT_T, 0, hole=P.POT_BUSHING_D + 0.1))
        d = P.KNOB_D[p["reference"]]
        k = cyl_y(x, z, d, kb - P.KNOB_H, kb).faces("<Y").edges().chamfer(0.8)
        k = k.cut(cyl_y(x, z, P.POT_SHAFT_D + 0.1, kb - P.KNOB_BORE_DEPTH, kb + 1))
        knobs = _u(knobs, k)
        marks = _u(marks, box(x - 0.5, kb - P.KNOB_H - 0.15, z + d * 0.14, 1.0, 0.3, d * 0.33))
    G["knobs"], G["knob_marks"], G["nuts_pot"] = knobs, marks, nuts
    # ---- toggles: nut outside, spacer washer on the neck behind the panel
    nuts, sp = None, None
    for t in (P.SW_PAD, P.SW_PHONES):
        nuts = _u(nuts, hex_y(t["x"], t["z"], P.TOGGLE_NUT_AF, -P.TOGGLE_NUT_T, 0, hole=4.95))
        i, o, th = P.TOGGLE_SPACER
        sp = _u(sp, cyl_y(t["x"], t["z"], o, P.Y_FRONT_IN, P.Y_FRONT_IN + th).cut(cyl_y(t["x"], t["z"], i, 0, 10)))
    G["nuts_toggle"], G["spacers_toggle"] = nuts, sp
    # ---- rear jacks: nuts; Thru: nylon shoulder washer under the nut
    nuts, ins = None, None
    for j in P.REAR_JACKS:
        y = P.D
        if j["insulated_from_panel"]:
            w = cyl_y(j["x"], j["z"], P.THRU_WASHER_OD, y, y + P.THRU_WASHER_T).union(
                cyl_y(j["x"], j["z"], P.THRU_SHOULDER_D, y - P.THRU_SHOULDER_L, y))
            ins = _u(ins, w.cut(cyl_y(j["x"], j["z"], 9.7, y - 5, y + 5)))
            y += P.THRU_WASHER_T
        nuts = _u(nuts, hex_y(j["x"], j["z"], P.REAR_NUT_AF, y, y + P.REAR_NUT_T, hole=9.6))
    G["nuts_rear"], G["washer_thru"] = nuts, ins
    # ---- light pipes (Bivar PLP2-350)
    s = None
    for d in P.LEDS:
        s = _u(s, cyl_y(d["x"], d["z"], P.LP_FLANGE_D, -P.LP_FLANGE_T, 0).union(cyl_y(d["x"], d["z"], P.LP_PIPE_D, 0, P.LP_LEN)))
    G["light_pipes"] = s
    # ---- XLR fixing: 2 x ST2.9 x 9.5 pan head + nylon spacer between flange and panel
    scr, spc = None, None
    for x, z in M["xlr_screws"]:
        scr = _u(scr, cyl_y(x, z, 5.6, P.D, P.D + 2.2).union(cyl_y(x, z, 2.2, P.D - 9.5, P.D)))
        spc = _u(spc, cyl_y(x, z, 6.0, M["xlr_flange_front_y"], P.Y_REAR_IN).cut(cyl_y(x, z, 3.2, 80, 110)))
    G["screws_xlr"], G["spacers_xlr"] = scr, spc
    # ---- real part geometry that the board STEP does not show
    lx, lz = P.LIFT_LEVER
    lever = box(P.LIFT["x"] - P.LIFT["lever_travel"] / 2 - lx / 2, P.Y_REAR_IN, P.LIFT["z"] - lz / 2, lx, P.LIFT["lever_len"], lz)
    G["part_real"] = real.union(lever)
    return G


# material group of every hardware group in the render
MATERIAL = {"screws_panel": "screw_black", "screws_board": "nickel", "feet": "rubber", "knobs": "knob_alu",
            "knob_marks": "mark", "nuts_pot": "nickel", "nuts_toggle": "nickel", "spacers_toggle": "nickel",
            "nuts_rear": "nickel", "washer_thru": "nylon_black", "light_pipes": "light_pipe", "screws_xlr": "screw_black",
            "spacers_xlr": "nylon_black", "part_real": "nickel"}
