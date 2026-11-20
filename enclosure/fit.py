"""bass-(inter)face - prototype v1 - fit check of the enclosure against the placed boards.

Everything is measured on the solids: intersection volumes with OpenCascade booleans, clearances with
BRepExtrema (exact minimum distance between two shapes) or from bounding boxes / sections of the part models.
"""
import math

import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

import params as P
import labels as LB
from parts import bay_rect, lid_relief_rect


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value()


def bb_gap(a, b):
    """Distance between two bounding boxes (0 if they overlap)."""
    dx = max(a.xmin - b.xmax, b.xmin - a.xmax, 0)
    dy = max(a.ymin - b.ymax, b.ymin - a.ymax, 0)
    dz = max(a.zmin - b.zmax, b.zmin - a.zmax, 0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def describe(s):
    b = s.BoundingBox()
    return f"X {b.xmin:.1f}..{b.xmax:.1f} Y {b.ymin:.1f}..{b.ymax:.1f} Z {b.zmin:.1f}..{b.zmax:.1f}"


def nearest(shape, solids, limit=4.0, skip=None):
    """Smallest distances between a shape and the PCB solids near it: list of (d, solid)."""
    sb = shape.BoundingBox()
    out = []
    for s in solids:
        if skip is not None and skip(s):
            continue
        if bb_gap(sb, s.BoundingBox()) <= limit:
            out.append((dist(shape, s), s))
    return sorted(out, key=lambda t: t[0])


def round_clear(ext, x, z, hole_d):
    """Radial clearance of a round opening at (x, z) around the section extents (x0, x1, z0, z1) of a part model."""
    return hole_d / 2 - max(abs(ext[0] - x), abs(ext[1] - x), abs(ext[2] - z), abs(ext[3] - z))


def rect_circle_gap(x0, x1, y0, y1, cx, cy, r):
    dx = max(x0 - cx, 0, cx - x1)
    dy = max(y0 - cy, 0, cy - y1)
    return math.hypot(dx, dy) - r


def rect_rect_gap(a, b):
    dx = max(a[0] - b[1], b[0] - a[1], 0)
    dy = max(a[2] - b[3], b[2] - a[3], 0)
    return math.hypot(dx, dy) if (dx or dy) else -min(a[1] - b[0], b[1] - a[0], a[3] - b[2], b[3] - a[2])


def run(parts, hw, main, front, pcb_comp, M):
    R = {"volumes": {}, "items": [], "openings": [], "closest": [], "labels": []}
    enc = cq.Compound.makeCompound([p.val() for p in parts.values()])
    all_pcb = list(main.Solids()) + list(front.Solids())

    # ------------------------------------------------------------ volumes ---
    R["volumes"]["enclosure x boards (all 4 parts, all solids of both sections)"] = enc.intersect(pcb_comp).Volume()
    for name, p in parts.items():
        R["volumes"][f"{name} x boards"] = p.val().intersect(pcb_comp).Volume()
    hw_all = cq.Compound.makeCompound([s.val() for k, s in hw.items()])
    hw_bought = cq.Compound.makeCompound([s.val() for k, s in hw.items() if k not in ("part_real", "knob_marks")])
    R["volumes"]["hardware (incl. real pot bushings / shafts, lift lever) x enclosure"] = hw_all.intersect(enc).Volume()
    R["volumes"]["bought hardware x boards"] = hw_bought.intersect(pcb_comp).Volume()

    def item(key, what, value, need, note=""):
        R["items"].append(dict(key=key, what=what, value=value, need=need, ok=(value >= need - 1e-9), note=note))

    fj, tg, pot = M["front_jack"], M["toggle"], M["pot"]
    mb, fb = M["main_board"], M["front_board"]
    # ------------------------------------------------------------ F1 ... F8 -
    for jr, tr in (("J101", "SW301"), ("J401", "SW302")):
        item("F1", f"top of front jack {jr} to underside of toggle body {tr}", tg[tr]["body"][2] - fj[jr]["body_top_z"], 0.5)
    for tr in ("SW301", "SW302"):
        item("F2", f"top of toggle body {tr} to lid underside", P.LID_Z0 - tg[tr]["body"][3], 0.5)
    item("F3", "front board upper edge to lid underside", P.LID_Z0 - fb[5], 0.5)
    item("F3", "front board lower edge to main board top face (FFC gap)", fb[4] - mb[5], 0.5,
         "FFC 0.3 mm thick passes here at X 51.5 ... 76.5")
    item("F3", "front board height (limit 24.0 mm): margin", 24.0 - (fb[5] - fb[4]), 0.0)
    nz = P.FB["notch"]
    item("F4", "ear of the front board (lower edge Z 27.3) above bass jack body", nz["below_z"] - fj["J101"]["body_top_z"], 0.3)
    item("F4", "ear of the front board above headphone jack body", nz["below_z"] - fj["J401"]["body_top_z"], 0.3)
    item("F4", "front board notch edge to bass jack body (X)", nz["x_less_than"] - fj["J101"]["body"][1], 0.3)
    item("F4", "front board notch edge to headphone jack body (X)", fj["J401"]["body"][0] - nz["x_greater_than"], 0.3)
    boss_l = P.WALL_T + P.RAIL_GAP + P.RAIL_BOSS_W
    boss_r = P.W - boss_l
    item("F5", "lid rail boss to pad toggle body (X)", tg["SW301"]["body"][0] - boss_l, 0.5)
    item("F5", "lid rail boss to phones toggle body (X)", boss_r - tg["SW302"]["body"][1], 0.5)
    item("F5", "lid rail boss to front board edge, left / right (X)", min(fb[0] - boss_l, boss_r - fb[1]), 0.5)
    row = [("left wall", None, P.WALL_T)]
    for r in ("J501", "J502", "J503", "J504"):
        b = M["rear_jack"][r]["body"]
        row.append((f"{r} body", b[0], b[1]))
    xb = M["xlr_bbox"]
    row.append(("J505 XLR housing", xb[0], xb[1]))
    row.append(("SW501 body", M["lift_body"][0], M["lift_body"][1]))
    row.append(("J701 USB shell", M["usb_shell"][0], M["usb_shell"][1]))
    row.append(("right wall", P.W - P.WALL_T, None))
    for a, b in zip(row, row[1:]):
        need = 0.4 if "wall" in a[0] or "wall" in b[0] else 0.3
        item("F6", f"rear row: {a[0]} to {b[0]}", b[1] - a[2], need)
    kx = {p["reference"]: (p["x"], P.KNOB_D[p["reference"]] / 2) for p in P.POTS}
    item("F7", "knob Gain to knob Mix, edge to edge", kx["RV302"][0] - kx["RV301"][0] - kx["RV301"][1] - kx["RV302"][1], 8.0)
    item("F7", "knob Mix to knob Volume, edge to edge", kx["RV303"][0] - kx["RV302"][0] - kx["RV302"][1] - kx["RV303"][1], 8.0)
    item("F7", "knob Gain to a 16 mm plug in the bass jack (X)", kx["RV301"][0] - P.J_BASS["x"] - kx["RV301"][1] - P.PLUG_BODY_D / 2, 6.0)
    item("F7", "knob Volume to a 16 mm plug in the headphone jack", P.J_PHONES["x"] - kx["RV303"][0] - kx["RV303"][1] - P.PLUG_BODY_D / 2, 6.0)
    item("F7", "pad toggle lever to knob Gain (X, edge to edge)", kx["RV301"][0] - kx["RV301"][1] - (P.SW_PAD["x"] + 1.5), 8.0)
    item("F7", "knob Volume to phones toggle lever (X, edge to edge)", P.SW_PHONES["x"] - 1.5 - kx["RV303"][0] - kx["RV303"][1], 8.0)
    item("F8", "highest point of the XLR (fixing boss) to the lid, inside the relief pocket",
         P.LID_Z0 + P.XLR_RELIEF_DEPTH - M["xlr_top_z"], 1.0)
    rx0, rx1, ry0 = lid_relief_rect(M)
    hx = M["xlr_high"]
    item("F8", "XLR parts higher than Z 35.9 stay inside the relief pocket (smallest margin in X / Y)",
         min(hx[0] - rx0, rx1 - hx[1], hx[2] - ry0), 2.0, "outside the pocket the XLR is at least 1.1 mm below the lid")
    item("F8", "XLR housing to the nearest lid rail (X)", (P.W - P.WALL_T - P.RAIL_GAP - P.RAIL_W) - xb[1], 1.0)
    high = [s for s in all_pcb if s.BoundingBox().zmax > P.LID_Z0 - P.RAIL_H - 1.5]
    lid_near = nearest(parts["lid"].val(), high, 3.0)
    item("lid", f"exact distance lid (plate, rails, bosses) to the nearest board solid ({len(high)} solids reach above Z 29.5)",
         lid_near[0][0], 0.4, describe(lid_near[0][1]))

    # ------------------------------------------------------------ openings --
    def opening(ref, what, hole, part, clearance, need, note=""):
        R["openings"].append(dict(ref=ref, what=what, hole=hole, part=part, clearance=clearance, need=need,
                                  ok=clearance >= need - 1e-9, note=note))

    for j in (P.J_BASS, P.J_PHONES):
        m = fj[j["reference"]]
        opening(j["reference"], "front jack nose in its hole", f"dia {P.FRONT_JACK_HOLE}", f"nose dia {m['nose_d']:.2f} (model)",
                round_clear(m["ext"], j["x"], round(m["nose_axis"][1], 2), P.FRONT_JACK_HOLE), 0.15,
                f"nose ends {m['nose_front_y']:.2f} mm behind the outer face; shoulder on the inner face; hole size from the Neutrik drawing")
    for t in (P.SW_PAD, P.SW_PHONES):
        m = tg[t["reference"]]
        opening(t["reference"], "toggle bushing 10-48 UNS", f"dia {P.TOGGLE_HOLE}", f"thread dia 4.83 nominal (model section {m['thread_d']:.2f} wide)",
                min((P.TOGGLE_HOLE - 4.83) / 2, round_clear(m["ext"], t["x"], t["z"], P.TOGGLE_HOLE)), 0.1,
                f"bushing ends {-m['bush_end_y']:.1f} mm in front of the panel (nut {P.TOGGLE_NUT_T} mm); body front {m['body_front_y'] - P.Y_FRONT_IN:.2f} mm behind the inner face (1.0 mm washer)")
    for p in P.POTS:
        m = pot[p["reference"]]
        opening(p["reference"], "pot bushing M9 x 0.75", f"dia {P.POT_HOLE}", f"bushing dia 9.0 nominal (model section {m['bush_d']:.2f} wide)",
                min((P.POT_HOLE - P.POT_BUSHING_D) / 2, round_clear(m["ext"], p["x"], p["z"], P.POT_HOLE)), 0.1)
        b = m["in_pocket"]
        px0, px1 = p["x"] - P.POT_POCKET_X, p["x"] + P.POT_POCKET_X
        pz0, pz1 = p["z"] + P.POT_POCKET_Z[0], p["z"] + P.POT_POCKET_Z[1]
        opening(p["reference"], "pot body in its pocket, sides", f"{px1 - px0:.1f} x {pz1 - pz0:.1f}", f"body {b[1] - b[0]:.2f} x {b[3] - b[2]:.2f} (sections at Y 2.0 and 2.95)",
                min(b[0] - px0, px1 - b[1], b[2] - pz0, pz1 - b[3]), 0.3)
        opening(p["reference"], "pot mounting face to pocket floor (Y)", f"floor at Y {P.Y_FRONT_IN - P.POT_POCKET_DEPTH:.2f}",
                f"face at Y {m['face_y']:.2f} (model), 1.00 (Alps drawing)", m["face_y"] - (P.Y_FRONT_IN - P.POT_POCKET_DEPTH), 0.0,
                "the pot faces seat on the pocket floors when the toggle nuts are tightened")
    for d in P.LEDS:
        ly = M["led_top_y"][d["reference"]]
        opening(d["reference"], "light pipe to LED (Y gap)", f"dia {P.LP_HOLE} +0.08/-0.05 press fit", f"pipe dia {P.LP_PIPE_D}, ribs 3.1; LED top at Y {ly:.2f}",
                ly - P.LP_LEN, 0.4, "PLP2-350, 8.9 mm long from the outer face")
    for j in P.REAR_JACKS:
        m = M["rear_jack"][j["reference"]]
        if j["insulated_from_panel"]:
            opening(j["reference"], "Thru jack bushing, insulated", f"dia {P.THRU_HOLE}", f"bushing dia 9.53 (model {m['bush_d']:.2f}); shoulder washer dia {P.THRU_SHOULDER_D}",
                    min((P.THRU_HOLE - 9.53) / 2, round_clear(m["ext"], j["x"], j["z"], P.THRU_HOLE)), 1.0, "air gap bushing to panel; the nylon shoulder centres the bushing")
        else:
            opening(j["reference"], "rear jack bushing 3/8-32", f"dia {P.REAR_JACK_HOLE}", f"bushing dia 9.53 nominal (model {m['bush_d']:.2f})",
                    min((P.REAR_JACK_HOLE - 9.53) / 2, round_clear(m["ext"], j["x"], j["z"], P.REAR_JACK_HOLE)), 0.15, f"bushing ends {m['bush_end_y'] - P.D:.1f} mm behind the panel")
    ax, az = M["xlr_axis"]
    opening("J505", "XLR: panel hole against a 19 mm cable connector", f"dia {P.XLR_HOLE}", f"barrel dia {M['xlr_barrel_d']:.2f}, front at Y {M['xlr_barrel_front_y']:.2f}",
            (P.XLR_HOLE - 19.0) / 2, 1.0,
            f"axis from the model: Z {az:.2f} (panel_positions.json: {P.XLR['z']}); barrel front flush with the inner panel face, flange {P.Y_REAR_IN - M['xlr_flange_front_y']:.1f} mm behind it")
    us = M["usb_shell"]
    opening("J701", "USB-C shell in its slot", f"{us[1] - us[0] + 2 * P.USB_SHELL_CLEAR:.2f} x {us[3] - us[2] + 2 * P.USB_SHELL_CLEAR:.2f}",
            f"shell {us[1] - us[0]:.2f} x {us[3] - us[2]:.2f}, mouth at Y {M['usb_mouth_y']:.2f}", P.USB_SHELL_CLEAR, 0.2,
            f"shell centre Z {(us[2] + us[3]) / 2:.2f} from the model (panel_positions.json: {P.USB['z']})")
    x0, x1, z0, z1 = bay_rect(M)
    ucx, ucz = (us[0] + us[1]) / 2, (us[2] + us[3]) / 2
    opening("J701", "USB-C plug overmould 12.35 x 6.5 (largest allowed) in the bay", f"bay {x1 - x0:.1f} x {z1 - z0:.1f}, {P.BAY_DEPTH} deep",
            "overmould 12.35 x 6.5", min(x1 - (ucx + P.USB_PLUG_W / 2), (ucx - P.USB_PLUG_W / 2) - x0, z1 - (ucz + P.USB_PLUG_H / 2), (ucz - P.USB_PLUG_H / 2) - z0),
            0.3, f"receptacle mouth {P.D - M['usb_mouth_y']:.2f} mm behind the outer face, {M['usb_mouth_y'] - (P.D - P.BAY_DEPTH):.2f} mm proud of the bay floor")
    lx, lz = P.LIFT_LEVER
    opening("SW501", "lift switch lever in its slot (X, both end positions)", f"{P.LIFT['slot_w']} x {P.LIFT['slot_h']}", f"lever {lx} x {lz}, travel {P.LIFT['lever_travel']}",
            (P.LIFT["slot_w"] - lx - P.LIFT["lever_travel"]) / 2, 0.5)
    opening("SW501", "lift switch lever in its slot (Z)", f"{P.LIFT['slot_w']} x {P.LIFT['slot_h']}", f"lever {lx} x {lz}", (P.LIFT["slot_h"] - lz) / 2, 0.4,
            f"lever tip {P.D - P.Y_REAR_IN - P.LIFT['lever_len']:.1f} mm below the outer face, {P.LIFT['lever_len'] - (P.PANEL_T - P.BAY_DEPTH):.1f} mm above the bay floor")

    # ------------------------------------------------- boards in the tray ---
    item("board", "main board edge to side wall, left", mb[0] - P.WALL_T, 0.4)
    item("board", "main board edge to side wall, right", P.W - P.WALL_T - mb[1], 0.4)
    item("board", "main board edge to front panel / rear panel (Y)", min(mb[2] - P.Y_FRONT_IN, P.Y_REAR_IN - mb[3]), 0.2)
    item("board", "lowest solder pin to tray floor", M["main_bbox"][4] - P.FLOOR_T, 0.8)
    item("board", "boss top to board underside (STEP board 1.52 mm thick; real 1.6 mm board sits on the bosses)",
         mb[4] - (P.FLOOR_T + P.BOSS_H), 0.0)
    board_body = max(main.Solids(), key=lambda s: s.Volume())
    is_board = lambda s: s.isSame(board_body)
    from parts import tray_tabs
    tabs = [t.val() for t in tray_tabs()]
    low = [s for s in main.Solids() if s.BoundingBox().zmin < P.PCB_TOP_Z - P.PCB_T and not is_board(s)]
    smd = [s for s in low if s.BoundingBox().zmax <= P.PCB_TOP_Z - P.PCB_T + 0.2]
    tht = [s for s in low if s.BoundingBox().zmax > P.PCB_TOP_Z]
    item("board", f"lowest bottom-side SMD part to the tray floor ({len(smd)} parts)", min(s.BoundingBox().zmin for s in smd) - P.FLOOR_T, 0.8)
    tab_near = []
    for i, t in enumerate(tabs):
        for d, s in nearest(t, low, 3.0):
            tab_near.append((d, s, i))
    tab_near.sort(key=lambda t: t[0])
    ts = [t for t in tab_near if any(t[1].isSame(q) for q in smd)]
    tt = [t for t in tab_near if any(t[1].isSame(q) for q in tht)]
    if ts:
        item("board", f"board boss B{ts[0][2] + 1} to the nearest bottom-side SMD part", ts[0][0], 0.5, describe(ts[0][1]))
    else:
        item("board", "board bosses to the nearest bottom-side SMD part", 3.0, 0.5, "none within 3 mm")
    if tt:
        item("board", f"board boss B{tt[0][2] + 1} to the nearest through-hole part (pins below the board)", tt[0][0], 0.3, describe(tt[0][1]))
    else:
        item("board", "board bosses to the nearest through-hole part", 3.0, 0.3, "none within 3 mm")
    for (x, y) in P.BOARD_HOLES:
        head = cq.Workplane("XY").center(x, y).circle(P.PCB_SCREW_HEAD_D / 2).extrude(P.PCB_SCREW_HEAD_H).translate((0, 0, P.PCB_TOP_Z)).val()
        nn = nearest(head, [s for s in main.Solids() if s.BoundingBox().zmax > P.PCB_TOP_Z + 0.05], 5.0, skip=is_board)
        if nn:
            item("screw", f"head of board screw at ({x}, {y}) to the nearest component", nn[0][0], 0.5, describe(nn[0][1]))
        else:
            item("screw", f"head of board screw at ({x}, {y}) to the nearest component", 5.0, 0.5, "nothing within 5 mm")
    fr_near = [(d, s) for d, s in lid_near if any(s.isSame(q) for q in front.Solids())]
    item("screw", "panel screws end inside the floor (Z 0 ... 6) and inside the lid rail bosses (Z 31 ... 37); rail / boss to the nearest part of the front board",
         fr_near[0][0] if fr_near else 3.0, 0.5, describe(fr_near[0][1]) if fr_near else "")
    # FFC corridor
    corridor = cq.Workplane("XY").box(25.0, 28.0, 14.0, centered=False).translate((P.J["ffc"]["x_centre"] - 12.5, P.Y_FRONT_IN, P.PCB_TOP_Z + 0.05)).val()
    R["volumes"]["FFC corridor (X 51.5 ... 76.5, Y 3 ... 31, Z 11.15 ... 25.15) x enclosure and hardware"] = (
        corridor.intersect(enc).Volume() + corridor.intersect(hw_all).Volume())
    j3 = M["j301"]
    item("FFC", "J301 mouth above the main board (room for the 90 degree turn of the cable)", j3[4] - mb[5], 1.2,
         "cable 0.3 mm thick; inner bend radius about 1.2 mm - a formed bend, see notes")
    item("FFC", "J301 body to inner face of the front panel (Y)", j3[2] - P.Y_FRONT_IN, 2.0)

    # --------------------------------------------- closest pairs overall ----
    for name in ("front_panel", "rear_panel"):
        for d, s in nearest(parts[name].val(), all_pcb, 1.5):
            R["closest"].append(dict(part=name, d=d, solid=describe(s)))
    for d, s in lid_near:
        if d < 1.5:
            R["closest"].append(dict(part="lid", d=d, solid=describe(s)))
    for d, s, i in tab_near:
        if d < 1.5:
            R["closest"].append(dict(part=f"tray boss B{i + 1}", d=d, solid=describe(s)))
    for s in all_pcb:
        b = s.BoundingBox()
        if b.xlen > 100:
            continue
        dw = min(b.xmin - P.WALL_T, P.W - P.WALL_T - b.xmax)
        if dw < 1.5 and b.zmax > P.FLOOR_T:
            R["closest"].append(dict(part="tray side wall (bounding box)", d=dw, solid=describe(s)))
    R["closest"].sort(key=lambda t: t["d"])

    # ------------------------------------------------------------ labels ----
    A = LB.artwork(M)
    keep = {"front": [], "rear": []}
    for j in (P.J_BASS, P.J_PHONES):
        keep["front"].append((j["x"], M["front_jack"][j["reference"]]["nose_axis"][1], P.FRONT_JACK_HOLE / 2, "jack hole"))
    for t in (P.SW_PAD, P.SW_PHONES):
        keep["front"].append((t["x"], t["z"], P.TOGGLE_NUT_AF / 0.866 / 2, "toggle nut"))
    for p in P.POTS:
        keep["front"].append((p["x"], p["z"], max(P.POT_NUT_AF / 0.866 / 2, P.KNOB_D[p["reference"]] / 2), "knob / nut"))
    for d in P.LEDS:
        keep["front"].append((d["x"], d["z"], P.LP_FLANGE_D / 2, "light pipe"))
    for x, z in P.PANEL_SCREWS:
        keep["front"].append((x, z, P.SCREW_HEAD_D / 2, "screw head"))
        keep["rear"].append((P.W - x, z, P.SCREW_HEAD_D / 2, "screw head"))
    for j in P.REAR_JACKS:
        r = P.THRU_WASHER_OD / 2 if j["insulated_from_panel"] else P.REAR_NUT_AF / 0.866 / 2
        keep["rear"].append((P.W - j["x"], j["z"], r, "jack nut"))
    keep["rear"].append((P.W - M["xlr_axis"][0], M["xlr_axis"][1], P.XLR_HOLE / 2, "XLR hole"))
    for x, z in M["xlr_screws"]:
        keep["rear"].append((P.W - x, z, 2.8, "XLR screw head"))
    for face in ("front", "rear"):
        boxes = A[face]["label_boxes"]
        for i, (t, u0, u1, v0, v1) in enumerate(boxes):
            gaps = [(rect_circle_gap(u0, u1, v0, v1, cx, cy, r), w) for cx, cy, r, w in keep[face]]
            if face == "rear":
                bx0, bx1, bz0, bz1 = bay_rect(M)
                gaps.append((rect_rect_gap((u0, u1, v0, v1), (P.W - bx1, P.W - bx0, bz0, bz1)), "recessed bay"))
            for k, (t2, a0, a1, b0, b1) in enumerate(boxes):
                if k != i:
                    gaps.append((rect_rect_gap((u0, u1, v0, v1), (a0, a1, b0, b1)), f"label {t2}"))
            g, w = min(gaps)
            edge = min(u0, P.W - u1, v0, P.H - v1)
            R["labels"].append(dict(face=face, text=t, box=(u0, u1, v0, v1), height=v1 - v0, gap=g, to=w, edge=edge,
                                    ok=g >= 0.4 and edge >= 2.0))
    t, u0, u1, v0, v1 = A["bottom"]["label_boxes"][0]
    R["labels"].append(dict(face="bottom", text=t, box=(u0, u1, v0, v1), height=v1 - v0, gap=min(u0, P.W - u1), to="tray edge", edge=min(u0, P.W - u1, v0, P.D - v1), ok=True))
    return R


def to_markdown(R, M, masses):
    L = [f"# {P.PRODUCT} · {P.VERSION} — enclosure fit report", "",
         f"Generated by `enclosure/build.py` on the delivered board files · {P.DATE}", "",
         "All values in mm (volumes in mm³), measured on the solids of `enclosure/out/enclosure.step`, "
         "`enclosure/out/pcb_placed.step` (every solid of `hardware/step/main.step` and `front.step`, placed with the "
         "transforms of `hardware/panel_positions.json`, nothing removed or resized) and `enclosure/out/hardware.step`.", "",
         "## 1. Intersection volumes", "", "| Pair | Volume (mm³) |", "|---|---|"]
    for k, v in R["volumes"].items():
        L.append(f"| {k} | {v:.4f} |")
    L += ["", "The gate (`scripts/check.py`) computes the first row and requires < 1 mm³.", "",
          "## 2. Fit items F1 – F8 and general clearances", "", "| Item | What | Measured | Required | OK | Note |", "|---|---|---|---|---|---|"]
    for i in R["items"]:
        L.append(f"| {i['key']} | {i['what']} | {i['value']:.2f} | ≥ {i['need']:.1f} | {'yes' if i['ok'] else '**NO**'} | {i['note']} |")
    L += ["", "## 3. Panel openings against their parts", "", "| Ref | What | Opening | Part | Clearance (radial / per side) | Required | OK | Note |", "|---|---|---|---|---|---|---|---|"]
    for o in R["openings"]:
        L.append(f"| {o['ref']} | {o['what']} | {o['hole']} | {o['part']} | {o['clearance']:.2f} | ≥ {o['need']:.2f} | {'yes' if o['ok'] else '**NO**'} | {o['note']} |")
    L += ["", "## 4. Closest approaches enclosure part / board solid (all pairs closer than 1.5 mm, first 45)", "",
          "Distance 0.00 means a designed contact (a part seated on a panel face).", "", "| Enclosure part | Distance | Board solid (bounding box) |", "|---|---|---|"]
    for c in R["closest"][:45]:
        L.append(f"| {c['part']} | {c['d']:.2f} | {c['solid']} |")
    L += ["", "## 5. Labels: size, distance to the nearest feature and to the panel edge", "",
          "| Face | Text | Box u0…u1 / v0…v1 | Ink height | Nearest feature | Gap | To edge | OK |", "|---|---|---|---|---|---|---|---|"]
    for l in R["labels"]:
        b = l["box"]
        L.append(f"| {l['face']} | `{l['text']}` | {b[0]:.1f}…{b[1]:.1f} / {b[2]:.1f}…{b[3]:.1f} | {l['height']:.2f} | {l['to']} | {l['gap']:.2f} | {l['edge']:.2f} | {'yes' if l['ok'] else '**NO**'} |")
    L += ["", "## 6. Values measured on the board STEP models and used by the enclosure", "", "| Quantity | Model | panel_positions.json |", "|---|---|---|"]
    L.append(f"| XLR J505 barrel axis X / Z | {M['xlr_axis'][0]:.2f} / {M['xlr_axis'][1]:.2f} | {P.XLR['x']} / {P.XLR['z']} |")
    L.append(f"| XLR fixing holes (X, Z) | {', '.join(f'({x:.2f}, {z:.2f})' for x, z in M['xlr_screws'])}, pilot dia {M['xlr_screw_pilot_d']:.2f} | – |")
    L.append(f"| XLR highest point Z | {M['xlr_top_z']:.2f} | 32.75 (axis + half flange) |")
    for r, mm in M["front_jack"].items():
        L.append(f"| {r} nose axis X / Z | {mm['nose_axis'][0]:.2f} / {mm['nose_axis'][1]:.2f} | {P.PARTS[r]['x']} / {P.PARTS[r]['z']} |")
    us = M["usb_shell"]
    L.append(f"| USB-C shell centre X / Z | {(us[0] + us[1]) / 2:.2f} / {(us[2] + us[3]) / 2:.2f} | {P.USB['x']} / {P.USB['z']} |")
    for r, m in M["pot"].items():
        L.append(f"| {r} mounting face above the board | {P.FRONT_BOARD_Y - m['face_y']:.2f} | {P.PARTS[r]['height_above_board']} |")
    for r, m in M["toggle"].items():
        L.append(f"| {r} body height above the board / thread start | {P.FRONT_BOARD_Y - m['body_front_y']:.2f} / 8.0 | {P.PARTS[r]['height_above_board']} |")
    L += ["", "## 7. Mass", "", "| Part | Volume (cm³) | Mass (g) |", "|---|---|---|"]
    for k, (v, g) in masses.items():
        L.append(f"| {k} | {v:.1f} | {g:.0f} |")
    bad = [i for i in R["items"] if not i["ok"]] + [o for o in R["openings"] if not o["ok"]] + [l for l in R["labels"] if not l["ok"]]
    L += ["", f"**Result: {len(bad)} item(s) below the required value.**", ""]
    return "\n".join(L), bad
