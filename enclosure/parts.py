"""bass-(inter)face - prototype v1 - the four machined enclosure parts (CadQuery).

tray        floor 6 mm + two side walls 2.7 mm + four board bosses, open channel (no closed pocket)
lid         3 mm plate with two rails underneath that carry the upper panel screws
front panel 3 mm plate, all openings and the pockets on the inside face
rear panel  3 mm plate, all openings and one recessed bay on the outside face

All parts are 2.5-D.  Threads are modelled as tap-drill holes (JLCCNC ordering guideline); the thread
itself is called out in the 2D drawing.
"""
import cadquery as cq

import params as P


# ------------------------------------------------------------------ helpers --
def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


def cyl_y(x, z, d, y0, y1):
    """Cylinder with its axis along Y between y0 and y1."""
    return (cq.Workplane("XY").center(x, z).circle(d / 2).extrude(y1 - y0)
            .rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y1, 0)))


def cyl_z(x, y, d, z0, z1):
    return cq.Workplane("XY").center(x, y).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0))


def to_y(solid_xy, y1):
    """A solid drawn in the XY plane as (x, z) and extruded by h along +Z becomes a prism from y1 - h to y1."""
    return solid_xy.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y1, 0))


def rrect_y(cx, cz, w, h, r, y0, y1):
    s = cq.Workplane("XY").center(cx, cz).rect(w, h).extrude(y1 - y0)
    if r > 0:
        s = s.edges("|Z").fillet(min(r, w / 2 - 0.01, h / 2 - 0.01))
    return to_y(s, y1)


def slot_y(cx, cz, length, dia, angle, y0, y1):
    return to_y(cq.Workplane("XY").center(cx, cz).slot2D(length, dia, angle).extrude(y1 - y0), y1)


def hex_y(x, z, af, y0, y1, hole=0.0):
    s = cq.Workplane("XY").center(x, z).polygon(6, af / 0.8660254)
    if hole:
        s = s.circle(hole / 2)
    return to_y(s.extrude(y1 - y0), y1)


def corner_fillet(xc, yc, sx, sy, r, z0, z1):
    """Material that fills an inside corner at (xc, yc) with radius r; sx, sy = +-1 give the open quadrant."""
    sq = box(min(xc, xc + sx * r), min(yc, yc + sy * r), z0, r, r, z1 - z0)
    return sq.cut(cyl_z(xc + sx * r, yc + sy * r, 2 * r, z0 - 1, z1 + 1))


# --------------------------------------------------------------------- tray --
def tray_tabs():
    """The four board bosses: a dia 7 boss joined to the side wall by a tab with R4.5 fillets (solid, no hole)."""
    z0, z1 = P.FLOOR_T, P.FLOOR_T + P.BOSS_H
    r = P.BOSS_D / 2
    tabs = []
    for hx, hy in P.BOARD_HOLES:
        left = hx < P.W / 2
        wall = P.WALL_T if left else P.W - P.WALL_T
        sx = 1 if left else -1
        tab = box(min(wall, hx), hy - r, z0, abs(hx - wall), 2 * r, z1 - z0).union(cyl_z(hx, hy, 2 * r, z0, z1))
        for sy in (1, -1):
            tab = tab.union(corner_fillet(wall, hy + sy * r, sx, sy, P.BOSS_WALL_FILLET, z0, z1))
        tabs.append(tab)
    return tabs


def make_tray():
    y0, ly = P.Y_FRONT_IN, P.Y_REAR_IN - P.Y_FRONT_IN
    t = box(0, y0, 0, P.W, ly, P.LID_Z0)
    t = t.edges("|Y").edges("<Z").chamfer(P.CHAMFER)
    t = t.cut(box(P.WALL_T, y0 - 1, P.FLOOR_T, P.W - 2 * P.WALL_T, ly + 2, P.H))
    z1 = P.FLOOR_T + P.BOSS_H
    for tab, (hx, hy) in zip(tray_tabs(), P.BOARD_HOLES):
        t = t.union(tab)
        t = t.cut(cyl_z(hx, hy, P.M3_PILOT_D, z1 - P.BOSS_PILOT_DEPTH, z1 + 1))
    for x in (P.SCREW_X, P.W - P.SCREW_X):
        t = t.cut(cyl_y(x, P.SCREW_Z_LOW, P.M3_PILOT_D, y0 - 1, y0 + P.TRAY_PILOT_DEPTH))
        t = t.cut(cyl_y(x, P.SCREW_Z_LOW, P.M3_PILOT_D, P.Y_REAR_IN - P.TRAY_PILOT_DEPTH, P.Y_REAR_IN + 1))
    return t.clean()


# ---------------------------------------------------------------------- lid --
def lid_relief_rect(M):
    """Pocket above the XLR fixing boss: (x0, x1, y0) - open towards the rear end of the lid."""
    x0, x1, y0, _ = M["xlr_high"]
    m = P.XLR_RELIEF_MARGIN
    return x0 - m, x1 + m, y0 - m


def make_lid(M):
    y0, y1 = P.Y_FRONT_IN + P.LID_END_GAP, P.Y_REAR_IN - P.LID_END_GAP
    l = box(0, y0, P.LID_Z0, P.W, y1 - y0, P.LID_T)
    l = l.edges("|Y").edges(">Z").chamfer(P.CHAMFER)
    zr0, zr1 = P.LID_Z0 - P.RAIL_H, P.LID_Z0
    for left in (True, False):
        xo = P.WALL_T + P.RAIL_GAP if left else P.W - P.WALL_T - P.RAIL_GAP     # outer face of the rail
        sx = 1 if left else -1
        slim_x = xo + sx * P.RAIL_W
        l = l.union(box(min(xo, slim_x), y0, zr0, P.RAIL_W, y1 - y0, P.RAIL_H))
        for front in (True, False):
            by0 = y0 if front else y1 - P.RAIL_BOSS_L
            l = l.union(box(min(xo, xo + sx * P.RAIL_BOSS_W), by0, zr0, P.RAIL_BOSS_W, P.RAIL_BOSS_L, P.RAIL_H))
            yc = by0 + P.RAIL_BOSS_L if front else by0
            l = l.union(corner_fillet(slim_x, yc, sx, 1 if front else -1, P.RAIL_FILLET, zr0, zr1))
        x = P.SCREW_X if left else P.W - P.SCREW_X
        l = l.cut(cyl_y(x, P.SCREW_Z_HIGH, P.M3_PILOT_D, y0 - 1, y0 + P.LID_PILOT_DEPTH))
        l = l.cut(cyl_y(x, P.SCREW_Z_HIGH, P.M3_PILOT_D, y1 - P.LID_PILOT_DEPTH, y1 + 1))
    rx0, rx1, ry0 = lid_relief_rect(M)
    pocket = (cq.Workplane("XY").center((rx0 + rx1) / 2, (ry0 + y1 + 5) / 2).rect(rx1 - rx0, y1 + 5 - ry0)
              .extrude(P.XLR_RELIEF_DEPTH + 1).edges("|Z").fillet(2.0).translate((0, 0, P.LID_Z0 - 1)))  # R2 in a 1 mm deep pocket
    l = l.cut(pocket)
    return l.clean()


# -------------------------------------------------------------- front panel --
def panel_blank(y0):
    p = box(0, y0, 0, P.W, P.PANEL_T, P.H).edges("|Y").chamfer(P.CHAMFER)
    return p.faces("<Y" if y0 == 0 else ">Y").edges().chamfer(P.FACE_CHAMFER)


def front_features(M):
    """Feature list of the front panel - used for the solid, the drawings and the DXF.
    kind: hole (through), pocket (inside face), relief (inside face)."""
    F = []
    for j, name in ((P.J_BASS, "bass input jack"), (P.J_PHONES, "headphone jack")):
        F.append(dict(kind="hole", ref=j["reference"], name=name, x=j["x"], z=round(M["front_jack"][j["reference"]]["nose_axis"][1], 2),
                      d=P.FRONT_JACK_HOLE, tol="+0.1/0"))
    for s, name in ((P.SW_PAD, "pad toggle"), (P.SW_PHONES, "phones gain toggle")):
        F.append(dict(kind="hole", ref=s["reference"], name=name, x=s["x"], z=s["z"], d=P.TOGGLE_HOLE, tol="+0.1/0"))
    for p, name in zip(P.POTS, ("Gain pot", "Mix pot", "Volume pot")):
        F.append(dict(kind="hole", ref=p["reference"], name=name + " bushing M9", x=p["x"], z=p["z"], d=P.POT_HOLE, tol="+0.1/0"))
        z0, z1 = p["z"] + P.POT_POCKET_Z[0], p["z"] + P.POT_POCKET_Z[1]
        F.append(dict(kind="pocket", ref=p["reference"], name=name + " body pocket", x=p["x"], z=(z0 + z1) / 2,
                      w=2 * P.POT_POCKET_X, h=z1 - z0, r=P.POT_POCKET_R, depth=P.POT_POCKET_DEPTH))
    for d in P.LEDS:
        F.append(dict(kind="hole", ref=d["reference"], name="light pipe", x=d["x"], z=d["z"], d=P.LP_HOLE, tol="+0.08/-0.05"))
    zs = [d["z"] for d in P.METER]
    F.append(dict(kind="relief", ref="D203-D207", name="light pipe relief (meter)", x=P.METER[0]["x"], z=(min(zs) + max(zs)) / 2,
                  slot_len=max(zs) - min(zs) + P.LP_RELIEF_D, d=P.LP_RELIEF_D, depth=P.PANEL_T - P.LP_PANEL_T))
    F.append(dict(kind="relief", ref="D208", name="light pipe relief", x=P.LED_CONN["x"], z=P.LED_CONN["z"],
                  slot_len=0.0, d=P.LP_RELIEF_D, depth=P.PANEL_T - P.LP_PANEL_T))
    for i, (x, z) in enumerate(P.PANEL_SCREWS):
        F.append(dict(kind="hole", ref=f"S{i + 1}", name="panel screw M3", x=x, z=z, d=P.SCREW_CLEAR_D, tol="+0.1/0"))
    return F


def make_front(M):
    p = panel_blank(0.0)
    yi = P.Y_FRONT_IN
    for f in front_features(M):
        if f["kind"] == "hole":
            p = p.cut(cyl_y(f["x"], f["z"], f["d"], -1, yi + 1))
        elif f["kind"] == "pocket":
            p = p.cut(rrect_y(f["x"], f["z"], f["w"], f["h"], f["r"], yi - f["depth"], yi + 1))
        elif f["slot_len"] > 0:
            p = p.cut(slot_y(f["x"], f["z"], f["slot_len"], f["d"], 90, yi - f["depth"], yi + 1))
        else:
            p = p.cut(cyl_y(f["x"], f["z"], f["d"], yi - f["depth"], yi + 1))
    return p.clean()


# --------------------------------------------------------------- rear panel --
def bay_rect(M):
    """Recessed bay on the outside of the rear panel for the lift-switch lever and the USB plug: x0, x1, z0, z1."""
    ux0, ux1, uz0, uz1 = M["usb_shell"]
    ucx, ucz = (ux0 + ux1) / 2, (uz0 + uz1) / 2
    x0 = P.LIFT["x"] - P.LIFT["slot_w"] / 2 - 1.5
    x1 = ucx + P.USB_PLUG_W / 2 + P.BAY_MARGIN
    hz = P.USB_PLUG_H / 2 + P.BAY_MARGIN
    return x0, x1, ucz - hz, ucz + hz


def rear_features(M):
    F = []
    for j, name in zip(P.REAR_JACKS, ("Line L jack", "Line R jack", "Sub jack", "Thru jack (insulated)")):
        d = P.THRU_HOLE if j["insulated_from_panel"] else P.REAR_JACK_HOLE
        F.append(dict(kind="hole", ref=j["reference"], name=name, x=j["x"], z=j["z"], d=d, tol="+0.1/0",
                      bond=not j["insulated_from_panel"]))
    ax, az = M["xlr_axis"]
    F.append(dict(kind="hole", ref="J505", name="XLR", x=ax, z=az, d=P.XLR_HOLE, tol="+0.2/0"))
    for i, (sx, sz) in enumerate(M["xlr_screws"]):
        F.append(dict(kind="hole", ref=f"J505-{i + 1}", name="XLR fixing screw ST2.9", x=sx, z=sz, d=P.XLR_SCREW_HOLE, tol="+0.1/0"))
    x0, x1, z0, z1 = bay_rect(M)
    F.append(dict(kind="bay", ref="BAY", name="recessed bay (outside)", x=(x0 + x1) / 2, z=(z0 + z1) / 2, w=x1 - x0, h=z1 - z0,
                  r=P.BAY_R, depth=P.BAY_DEPTH))
    ux0, ux1, uz0, uz1 = M["usb_shell"]
    c = P.USB_SHELL_CLEAR
    F.append(dict(kind="rslot", ref="J701", name="USB-C shell", x=(ux0 + ux1) / 2, z=(uz0 + uz1) / 2, w=ux1 - ux0 + 2 * c,
                  h=uz1 - uz0 + 2 * c, r=1.6))
    F.append(dict(kind="slot", ref="SW501", name="lift switch lever", x=P.LIFT["x"], z=P.LIFT["z"], w=P.LIFT["slot_w"],
                  h=P.LIFT["slot_h"]))
    for i, (x, z) in enumerate(P.PANEL_SCREWS):
        F.append(dict(kind="hole", ref=f"S{i + 1}", name="panel screw M3", x=x, z=z, d=P.SCREW_CLEAR_D, tol="+0.1/0"))
    return F


def make_rear(M):
    p = panel_blank(P.Y_REAR_IN)
    ya, yb = P.Y_REAR_IN - 1, P.D + 1
    for f in rear_features(M):
        if f["kind"] == "hole":
            p = p.cut(cyl_y(f["x"], f["z"], f["d"], ya, yb))
        elif f["kind"] == "bay":
            p = p.cut(rrect_y(f["x"], f["z"], f["w"], f["h"], f["r"], P.D - f["depth"], yb))
        elif f["kind"] == "rslot":
            p = p.cut(rrect_y(f["x"], f["z"], f["w"], f["h"], f["r"], ya, yb))
        elif f["kind"] == "slot":
            p = p.cut(slot_y(f["x"], f["z"], f["w"], f["h"], 0, ya, yb))
    return p.clean()


def make_all(M):
    return {"tray": make_tray(), "lid": make_lid(M), "front_panel": make_front(M), "rear_panel": make_rear(M)}


PART_NO = {"tray": "BIF-P1-01_tray", "lid": "BIF-P1-02_lid", "front_panel": "BIF-P1-03_front_panel",
           "rear_panel": "BIF-P1-04_rear_panel"}
