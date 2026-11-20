"""bass-(inter)face - prototype v1 - enclosure concept model (CadQuery).

Builds a simplified solid model of the chosen enclosure concept (4 CNC-machined
6061 parts: tray, lid, front panel, rear panel) with dummy knobs, jacks,
toggles and LEDs, and exports one STL per material group for the Blender
mock-up render (render_concept.py).

Run:  .venv/bin/python enclosure/concept/concept_model.py
"""
from pathlib import Path

import cadquery as cq

from concept_params import *  # noqa: F401,F403

OUT = Path(__file__).resolve().parent / "stl"
OUT.mkdir(exist_ok=True)


def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


def cyl_y(x, y0, z, d, length):
    """Cylinder along +Y starting at y0."""
    return (cq.Workplane("XZ").workplane(offset=-y0).center(x, z).circle(d / 2).extrude(-length))


def hex_y(x, y0, z, af, length):
    return (cq.Workplane("XZ").workplane(offset=-y0).center(x, z).polygon(6, af / 0.866).extrude(-length))


# ---------------------------------------------------------------- body -----
tray = box(0, PANEL_T, 0, W, D - 2 * PANEL_T, FLOOR_T)
tray = tray.union(box(0, PANEL_T, FLOOR_T, WALL_T, D - 2 * PANEL_T, H - LID_T - FLOOR_T))
tray = tray.union(box(W - WALL_T, PANEL_T, FLOOR_T, WALL_T, D - 2 * PANEL_T, H - LID_T - FLOOR_T))
tray = tray.edges("|Y").edges("<Z").chamfer(0.8)

lid = box(0, PANEL_T, H - LID_T, W, D - 2 * PANEL_T, LID_T)
lid = lid.union(box(WALL_T, PANEL_T, H - LID_T - RAIL, RAIL_W, D - 2 * PANEL_T, RAIL))
lid = lid.union(box(W - WALL_T - RAIL_W, PANEL_T, H - LID_T - RAIL, RAIL_W, D - 2 * PANEL_T, RAIL))
lid = lid.edges("|Y").edges(">Z").chamfer(0.8)

front = box(0, 0, 0, W, PANEL_T, H).edges("|Y").chamfer(0.8)
for x in (X_BASS, X_PHONES):
    front = front.cut(cyl_y(x, -1, Z_FRONT_JACK, NMJ_HOLE, PANEL_T + 2))
    front = front.cut(cyl_y(x, -1, Z_TOGGLE, TOGGLE_HOLE, PANEL_T + 2))
for x in (X_GAIN, X_MIX, X_VOL):
    front = front.cut(cyl_y(x, -1, Z_KNOB, 7.5, PANEL_T + 2))
for z in METER_Z:
    front = front.cut(cyl_y(X_METER, -1, z, 2.6, PANEL_T + 2))
front = front.cut(cyl_y(X_BASS_LED, -1, Z_FRONT_JACK, 2.6, PANEL_T + 2))

rear = box(0, D - PANEL_T, 0, W, PANEL_T, H).edges("|Y").chamfer(0.8)
for x in (X_LINE_L, X_LINE_R, X_SUB, X_THRU):
    rear = rear.cut(cyl_y(x, D - PANEL_T - 1, Z_REAR_JACK, ACJS_HOLE, PANEL_T + 2))
rear = rear.cut(cyl_y(X_XLR, D - PANEL_T - 1, Z_XLR, XLR_HOLE, PANEL_T + 2))
rear = rear.cut(box(X_USB - 4.7, D - PANEL_T - 1, Z_USB - 1.8, 9.4, PANEL_T + 2, 3.6))
rear = rear.cut(box(X_LIFT - 2.5, D - PANEL_T - 1, Z_USB - 0.2, 5.0, PANEL_T + 2, 2.4))

body = tray.union(lid).union(front).union(rear)

# ------------------------------------------------------- front hardware ----
knobs = None
knob_marks = None
for x, d in ((X_GAIN, KNOB_SMALL_D), (X_MIX, KNOB_SMALL_D), (X_VOL, KNOB_LARGE_D)):
    k = cyl_y(x, -KNOB_LEN - 1.0, Z_KNOB, d, KNOB_LEN).faces("<Y").chamfer(0.8)
    knobs = k if knobs is None else knobs.union(k)
    m = box(x - 0.5, -KNOB_LEN - 1.15, Z_KNOB + d * 0.12, 1.0, 0.3, d * 0.36)
    knob_marks = m if knob_marks is None else knob_marks.union(m)

nuts = None
dark = None


def add(acc, s):
    return s if acc is None else acc.union(s)


for x in (X_BASS, X_PHONES):                       # Neutrik NMJ6HCD2 nose + nut
    nuts = add(nuts, hex_y(x, -2.2, Z_FRONT_JACK, 11.0, 2.2))
    nuts = add(nuts, cyl_y(x, -3.7, Z_FRONT_JACK, 9.4, 1.5))
    dark = add(dark, cyl_y(x, -3.75, Z_FRONT_JACK, 6.5, 2.0))
toggles = None
for x, up in ((X_BASS, True), (X_PHONES, False)):  # sub-miniature toggles
    nuts = add(nuts, hex_y(x, -1.6, Z_TOGGLE, TOGGLE_NUT_AF, 1.6))
    toggles = add(toggles, cyl_y(x, -5.0, Z_TOGGLE, TOGGLE_BUSHING, 5.0))
    lever = (cq.Workplane("XZ").workplane(offset=4.0).center(x, Z_TOGGLE).circle(1.25).extrude(9.5))
    lever = lever.rotate((x, -4.0, Z_TOGGLE), (x + 1, -4.0, Z_TOGGLE), 14 if up else -14)
    toggles = add(toggles, lever)

led_green = None
for z in METER_Z[:3]:
    led_green = add(led_green, cyl_y(X_METER, -0.25, z, 2.4, 0.6))
led_green_on = cyl_y(X_BASS_LED, -0.25, Z_FRONT_JACK, 2.4, 0.6)
led_amber = cyl_y(X_METER, -0.25, METER_Z[3], 2.4, 0.6)
led_red = cyl_y(X_METER, -0.25, METER_Z[4], 2.4, 0.6)

# -------------------------------------------------------- rear hardware ----
for x in (X_LINE_L, X_LINE_R, X_SUB, X_THRU):      # Amphenol ACJS-MHOM bushing + nut
    nuts = add(nuts, hex_y(x, D + 2.4, Z_REAR_JACK, 12.7, 2.4))
    nuts = add(nuts, cyl_y(x, D + 4.4, Z_REAR_JACK, 9.0, 2.0))
    dark = add(dark, cyl_y(x, D + 4.45, Z_REAR_JACK, 6.5, 2.5))
xlr = cyl_y(X_XLR, D + 0.6, Z_XLR, 21.6, 0.6)
dark = add(dark, cyl_y(X_XLR, D + 0.65, Z_XLR, 18.6, 3.0))
for dx, dz in ((-3.81, 0), (3.81, 0), (0, -3.81)):
    xlr = xlr.union(cyl_y(X_XLR + dx, D + 0.4, Z_XLR + dz, 2.4, 8.0))
usb = box(X_USB - 4.47, D - 2.0, Z_USB - 1.6, 8.94, 2.6, 3.2).cut(
    box(X_USB - 4.17, D - 0.2, Z_USB - 1.3, 8.34, 1.0, 2.6))
dark = add(dark, box(X_USB - 3.4, D - 1.0, Z_USB - 0.35, 6.8, 1.0, 0.7))
dark = add(dark, box(X_LIFT - 1.0, D - 0.8, Z_USB + 0.3, 2.0, 1.6, 1.4))

screws = None
for y0, sgn in ((0.0, -1), (D, 1)):                # 4 x M3 button head per panel
    for x in (6.0, W - 6.0):
        for z in (3.0, H - LID_T - RAIL / 2):
            y = y0 + (0.0 if sgn > 0 else 0.0)
            head = cyl_y(x, y + (1.2 if sgn > 0 else -0.0), z, 5.2, 1.2) if sgn > 0 else cyl_y(x, -1.2, z, 5.2, 1.2)
            screws = add(screws, head)

feet = None
for x in (10.0, W - 10.0):
    for y in (9.0, D - 9.0):
        f = cq.Workplane("XY").center(x, y).circle(FOOT_D / 2).extrude(-FOOT_H)
        feet = add(feet, f)

groups = {
    "body": body, "knobs": knobs, "knob_marks": knob_marks, "nuts": nuts, "dark": dark,
    "toggles": toggles, "led_green": led_green, "led_green_on": led_green_on,
    "led_amber": led_amber, "led_red": led_red, "xlr": xlr, "usb": usb,
    "screws": screws, "feet": feet,
}
for name, shape in groups.items():
    cq.exporters.export(shape, str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)

# mass estimate of the aluminium parts (6061: 2.70 g/cm3)
vol = body.val().Volume() / 1000.0
print(f"aluminium volume {vol:.1f} cm3 -> {vol * 2.70:.0f} g (tray+lid+panels)")
bb = body.val().BoundingBox()
print(f"envelope {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
print("exported:", ", ".join(sorted(p.name for p in OUT.glob('*.stl'))))
