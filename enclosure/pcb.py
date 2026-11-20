"""bass-(inter)face - prototype v1 - the two board sections placed in the enclosure frame.

Reads hardware/step/main.step and hardware/step/front.step (exported by kicad-cli in the PCB phase) and
applies the transforms documented in hardware/panel_positions.json -> placement_for_enclosure.
Nothing is scaled, trimmed or left out: enclosure/out/pcb_placed.step holds every solid of both files.
"""
import math

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder

import params as P

PL = P.J["placement_for_enclosure"]


def load_main():
    t = PL["main_section"]["translation"]
    assert PL["main_section"]["rotation"] == "none"
    return cq.importers.importStep(str(P.ROOT / PL["main_section"]["step"])).val().translate(tuple(t))


def load_front():
    fs = PL["front_section"]
    rot, t = fs["rotation"], fs["translation_after_rotation"]
    s = cq.importers.importStep(str(P.ROOT / fs["step"])).val()
    return s.rotate((0, 0, 0), tuple(rot["axis"]), rot["angle_deg"]).translate(tuple(t))


def placed():
    m, f = load_main(), load_front()
    return m, f, cq.Compound.makeCompound(list(m.Solids()) + list(f.Solids()))


def solid_at(shape, x, y, z, min_vol=3.0):
    """Largest solid whose bounding box contains the point."""
    best = None
    for s in shape.Solids():
        b = s.BoundingBox()
        if b.xmin - 1e-6 <= x <= b.xmax + 1e-6 and b.ymin - 1e-6 <= y <= b.ymax + 1e-6 \
                and b.zmin - 1e-6 <= z <= b.zmax + 1e-6 and s.Volume() >= min_vol and b.xlen < 60:
            if best is None or s.Volume() > best.Volume():
                best = s
    return best


def solids_in(shape, xr, yr=(-50, 150), zr=(-50, 100), min_vol=0.0):
    out = []
    for s in shape.Solids():
        b = s.BoundingBox()
        if b.xmin >= xr[0] and b.xmax <= xr[1] and b.ymin >= yr[0] and b.ymax <= yr[1] \
                and b.zmin >= zr[0] and b.zmax <= zr[1] and s.Volume() >= min_vol:
            out.append(s)
    return out


def section_bbox(solids, axis, v, t=0.02):
    """Bounding box (xmin, xmax, ymin, ymax, zmin, zmax) of a thin slab cut through the solids, or None."""
    if not isinstance(solids, (list, tuple)):
        solids = [solids]
    if axis == "Y":
        slab = cq.Workplane("XY").box(400, t, 400, centered=False).translate((-100, v, -100)).val()
    elif axis == "Z":
        slab = cq.Workplane("XY").box(400, 400, t, centered=False).translate((-100, -100, v)).val()
    else:
        slab = cq.Workplane("XY").box(t, 400, 400, centered=False).translate((v, -100, -100)).val()
    bbs = []
    for s in solids:
        c = s.intersect(slab)
        if c.Volume() > 1e-7:
            bbs.append(c.BoundingBox())
    if not bbs:
        return None
    return (min(b.xmin for b in bbs), max(b.xmax for b in bbs), min(b.ymin for b in bbs),
            max(b.ymax for b in bbs), min(b.zmin for b in bbs), max(b.zmax for b in bbs))


def y_cylinders(solid):
    """Cylindrical faces with their axis along Y: list of (x, z, radius, ymin, ymax)."""
    out = set()
    for f in solid.Faces():
        a = BRepAdaptor_Surface(f.wrapped)
        if a.GetType() == GeomAbs_Cylinder:
            c = a.Cylinder()
            d, p = c.Axis().Direction(), c.Axis().Location()
            if abs(d.Y()) > 0.999:
                b = f.BoundingBox()
                out.add((round(p.X(), 3), round(p.Z(), 3), round(c.Radius(), 3), round(b.ymin, 2), round(b.ymax, 2)))
    return sorted(out)


def measure_cached(main, front):
    """measure() takes minutes (sections through detailed vendor models); the result is cached in
    enclosure/out/pcb_measured.json together with the hash of the two STEP files and of panel_positions.json."""
    import hashlib
    import json
    h = hashlib.sha256()
    for f in (PL["main_section"]["step"], PL["front_section"]["step"], "hardware/panel_positions.json", "enclosure/pcb.py"):
        h.update((P.ROOT / f).read_bytes())
    cache = P.OUT / "pcb_measured.json"
    if cache.is_file():
        c = json.loads(cache.read_text())
        if c.get("sha256") == h.hexdigest():
            return _tuples(c["M"])
    M = measure(main, front)
    P.OUT.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"sha256": h.hexdigest(), "M": M}, indent=1))
    return _tuples(json.loads(json.dumps(M)))


def _tuples(o):
    if isinstance(o, list):
        return tuple(_tuples(v) for v in o)
    if isinstance(o, dict):
        return {k: _tuples(v) for k, v in o.items()}
    return o


def measure(main, front):
    """Dimensions taken from the placed STEP models that the enclosure needs and panel_positions.json
    does not carry (or carries differently)."""
    M = {}
    # --- XLR: barrel axis, barrel radius, fixing holes, flange front
    xs = solid_at(main, P.XLR["x"], P.Y_REAR_IN - 6.0, P.PCB_TOP_Z + 12.0, 500)
    cyl = y_cylinders(xs)
    barrel = max((c for c in cyl if c[4] > P.Y_REAR_IN - 0.5 and 9.0 < c[2] < 12.0), key=lambda c: c[2])
    M["xlr_axis"] = (barrel[0], barrel[1])
    M["xlr_barrel_d"] = 2 * barrel[2]
    M["xlr_barrel_front_y"] = xs.BoundingBox().ymax
    holes = [c for c in cyl if 1.0 <= c[2] <= 1.3 and c[4] > P.Y_REAR_IN - 5.0 and c[4] - c[3] > 3.0
             and math.hypot(c[0] - barrel[0], c[1] - barrel[1]) > 12.0]
    pos = sorted({(h[0], h[1]) for h in holes})
    M["xlr_screws"] = pos
    M["xlr_screw_pilot_d"] = 2 * min(h[2] for h in holes)
    M["xlr_flange_front_y"] = max(c[4] for c in cyl if any(abs(c[0] - p[0]) < 0.01 and abs(c[1] - p[1]) < 0.01
                                                             for p in pos))
    b = xs.BoundingBox()
    M["xlr_top_z"] = b.zmax
    M["xlr_bbox"] = (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
    hb = section_bbox(xs, "Z", P.LID_Z0 - P.XLR_RELIEF_DEPTH - 0.1)      # everything higher than 1.1 mm below the lid
    M["xlr_high"] = (hb[0], hb[1], hb[2], hb[3])
    # --- USB-C shell at its mouth
    us = solid_at(main, P.USB["x"], P.Y_REAR_IN, P.USB["z"], 50)
    sb = section_bbox(us, "Y", P.Y_REAR_IN + 0.5)
    M["usb_shell"] = (sb[0], sb[1], sb[4], sb[5])
    M["usb_mouth_y"] = us.BoundingBox().ymax
    # --- lift switch body
    lb = [s.BoundingBox() for s in solids_in(main, (P.LIFT["x"] - 5, P.LIFT["x"] + 5), (90, 97.2), (7, 16))]
    M["lift_body"] = (min(b.xmin for b in lb), max(b.xmax for b in lb), min(b.zmin for b in lb if b.zmin > 11),
                      max(b.zmax for b in lb))
    # --- rear jacks
    M["rear_jack"] = {}
    for j in P.REAR_JACKS:
        s = solid_at(main, j["x"], P.Y_REAR_IN - 5, j["z"], 1000)
        b = s.BoundingBox()
        sb = section_bbox(s, "Y", P.Y_REAR_IN + 1.5)
        M["rear_jack"][j["reference"]] = dict(body=(b.xmin, b.xmax, b.zmin, b.zmax), bush_d=sb[1] - sb[0],
                                              bush_axis=((sb[0] + sb[1]) / 2, (sb[4] + sb[5]) / 2), bush_end_y=b.ymax,
                                              ext=(sb[0], sb[1], sb[4], sb[5]))
    # --- front jacks
    M["front_jack"] = {}
    for j in (P.J_BASS, P.J_PHONES):
        s = solid_at(main, j["x"], 10.0, j["z"], 1000)
        b = s.BoundingBox()
        sb = section_bbox(s, "Y", 1.5)
        sh = section_bbox(s, "Y", P.Y_FRONT_IN + 0.1)
        M["front_jack"][j["reference"]] = dict(body=(sh[0], sh[1], b.zmin, b.zmax, b.ymax), nose_d=sb[1] - sb[0],
                                               nose_axis=((sb[0] + sb[1]) / 2, (sb[4] + sb[5]) / 2), nose_front_y=b.ymin,
                                               body_top_z=sh[5], ext=(sb[0], sb[1], sb[4], sb[5]))
    # --- toggles
    M["toggle"] = {}
    for t in (P.SW_PAD, P.SW_PHONES):
        ss = [s for s in front.Solids() if s.BoundingBox().xmin > t["x"] - 6 and s.BoundingBox().xmax < t["x"] + 6
              and s.BoundingBox().zmin > t["z"] - 6 and s.BoundingBox().ylen > 8]
        body = max(ss, key=lambda s: s.Volume())
        lever = min(ss, key=lambda s: s.BoundingBox().ymin)
        bb = body.BoundingBox()
        th = section_bbox(lever, "Y", 1.5)
        M["toggle"][t["reference"]] = dict(body=(bb.xmin, bb.xmax, bb.zmin, bb.zmax), body_front_y=bb.ymin,
                                           thread_d=th[1] - th[0], thread_axis=((th[0] + th[1]) / 2, (th[4] + th[5]) / 2),
                                           bush_end_y=section_end(lever, th[1] - th[0]), lever_tip_y=lever.BoundingBox().ymin,
                                           ext=(th[0], th[1], th[4], th[5]))
    # --- pots
    M["pot"] = {}
    for p in P.POTS:
        ss = [s for s in front.Solids() if s.BoundingBox().xmin > p["x"] - 7 and s.BoundingBox().xmax < p["x"] + 7
              and s.BoundingBox().ylen > 8 and s.Volume() > 20]
        fr = min(s.BoundingBox().ymin for s in ss if s.BoundingBox().ymin > 0)       # frame front = mounting surface
        nose = min(ss, key=lambda s: s.BoundingBox().ymin)
        bu = section_bbox(nose, "Y", 0.3)
        body = section_bbox(ss, "Y", 2.0)
        bin_ = section_bbox(ss, "Y", P.Y_FRONT_IN - 0.05)
        M["pot"][p["reference"]] = dict(face_y=fr, bush_d=bu[1] - bu[0], bush_axis=((bu[0] + bu[1]) / 2, (bu[4] + bu[5]) / 2),
                                        shaft_tip_y=nose.BoundingBox().ymin, body=(body[0], body[1], body[4], body[5]),
                                        ext=(bu[0], bu[1], bu[4], bu[5]),
                                        in_pocket=(min(body[0], bin_[0]), max(body[1], bin_[1]), min(body[4], bin_[4]), max(body[5], bin_[5])),
                                        body_all=(min(s.BoundingBox().xmin for s in ss), max(s.BoundingBox().xmax for s in ss),
                                                  min(s.BoundingBox().zmin for s in ss), max(s.BoundingBox().zmax for s in ss)))
    # --- LEDs: top face
    M["led_top_y"] = {}
    for d in P.LEDS:
        s = solid_at(front, d["x"], P.FRONT_BOARD_Y - 0.2, d["z"], 0.2)
        M["led_top_y"][d["reference"]] = s.BoundingBox().ymin if s else None
    # --- boards
    mb = max(main.Solids(), key=lambda s: s.Volume()).BoundingBox()
    fb = max(front.Solids(), key=lambda s: s.Volume()).BoundingBox()
    M["main_board"] = (mb.xmin, mb.xmax, mb.ymin, mb.ymax, mb.zmin, mb.zmax)
    M["front_board"] = (fb.xmin, fb.xmax, fb.ymin, fb.ymax, fb.zmin, fb.zmax)
    M["main_bbox"] = tuple(getattr(main.BoundingBox(), k) for k in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"))
    M["front_bbox"] = tuple(getattr(front.BoundingBox(), k) for k in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"))
    # --- FFC connector J301 (front board, panel face)
    j = P.J["ffc"]["J301"]
    s = solid_at(front, j["x"], P.FRONT_BOARD_Y - 1.0, j["z"] - 2.0, 100)
    b = s.BoundingBox()
    M["j301"] = (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
    return M


def section_end(solid, d, tol=0.25):
    """Y where the threaded section of a toggle bushing ends towards the lever (first slab narrower than d - tol)."""
    y = -1.0
    while y > -6:
        sb = section_bbox(solid, "Y", y)
        if sb is None or (sb[1] - sb[0]) < d - tol:
            return y + 0.25
        y -= 0.25
    return y
