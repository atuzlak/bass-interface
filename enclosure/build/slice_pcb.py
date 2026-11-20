"""bass-(inter)face - prototype v1 - development aid of the enclosure phase.

Slices selected placed PCB part models (picked by bounding box) with thin slabs
and prints the bounding box of every section: this shows the real profile of a
part model along the panel normal (nose, bushing, shoulder, body).

Run:  .venv/bin/python enclosure/build/slice_pcb.py
"""
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
m = cq.importers.importStep(str(ROOT / "hardware/step/main.step")).val().translate((0, 0, 9.58))
f = (cq.importers.importStep(str(ROOT / "hardware/step/front.step")).val()
     .rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 12.52, 0)))


def pick(shape, xr, yr=(-50, 150), minlen=4.0):
    out = []
    for s in shape.Solids():
        b = s.BoundingBox()
        if (b.xmin >= xr[0] and b.xmax <= xr[1] and b.ymin >= yr[0] and b.ymax <= yr[1]
                and max(b.xlen, b.ylen, b.zlen) > minlen and s.Volume() > 3):
            out.append(s)
    return out


def sl(solids, axis, vals):
    for v in vals:
        bbs, area = [], 0.0
        for s in solids:
            if axis == "Y":
                box = cq.Workplane("XY").box(200, 0.02, 200, centered=False).translate((-20, v, -50)).val()
            else:
                box = cq.Workplane("XY").box(200, 200, 0.02, centered=False).translate((-20, -20, v)).val()
            c = s.intersect(box)
            if c.Volume() > 1e-6:
                bbs.append(c.BoundingBox())
                area += c.Volume() / 0.02
        if not bbs:
            print(f"   {axis}={v:6.2f}: empty", flush=True)
            continue
        print(f"   {axis}={v:6.2f}: X {min(b.xmin for b in bbs):7.2f}..{max(b.xmax for b in bbs):7.2f}"
              f" Y {min(b.ymin for b in bbs):6.2f}..{max(b.ymax for b in bbs):6.2f}"
              f" Z {min(b.zmin for b in bbs):6.2f}..{max(b.zmax for b in bbs):6.2f} area {area:7.1f}", flush=True)


print("front jack J101", flush=True)
sl(pick(m, (3, 23), (-1, 28)), "Y", [0.1, 1, 2, 2.9, 3.1, 3.5, 4, 5, 6, 6.5, 7, 8, 10])
print("gain pot", flush=True)
sl(pick(f, (28, 42)), "Y", [-8, -3, -2.1, -1, 0, 1, 2, 2.8, 2.95, 3.5, 4.4, 4.6, 6, 10])
print("pad toggle", flush=True)
sl(pick(f, (9, 18)), "Y", [-11, -6, -3, -2.1, -1.9, -1, 0, 2, 2.9, 3.1, 4, 4.3, 6])
print("phones toggle", flush=True)
sl(pick(f, (100, 112)), "Y", [-3, -1, 2, 2.9, 3.1, 4, 4.3, 6])
x = pick(m, (68, 96), (74, 98), 15)
print("XLR by Y", len(x), flush=True)
sl(x, "Y", [76, 80, 90, 95, 96.5, 96.9])
print("XLR by Z", flush=True)
sl(x, "Z", [20, 30, 32, 32.7, 33, 34, 35, 36, 36.5])
print("rear jack J501", flush=True)
sl(pick(m, (2, 19.2), (70, 106), 15), "Y", [90, 96.5, 96.9, 97.1, 98, 100, 104.9])
print("usb", flush=True)
sl(pick(m, (105, 117), (89, 99), 6), "Y", [91, 95, 97, 97.9])
print("FFC J301 by Z", flush=True)
sl(pick(f, (47, 81), (5, 11), 20), "Z", [12.3, 12.8, 13.5, 16, 17.5])
