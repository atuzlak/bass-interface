"""List the larger solids of the two placed board sections (enclosure frame)."""
import json, sys
from pathlib import Path
import cadquery as cq
ROOT = Path(__file__).resolve().parents[2]
m = cq.importers.importStep(str(ROOT/"hardware/step/main.step")).val().translate((0,0,9.58))
f = cq.importers.importStep(str(ROOT/"hardware/step/front.step")).val().rotate((0,0,0),(1,0,0),90).translate((0,12.52,0))
for name, s in (("main", m), ("front", f)):
    bb = s.BoundingBox()
    print(name, len(s.Solids()), f"X {bb.xmin:.2f}..{bb.xmax:.2f} Y {bb.ymin:.2f}..{bb.ymax:.2f} Z {bb.zmin:.2f}..{bb.zmax:.2f}")
    for so in s.Solids():
        b = so.BoundingBox()
        if max(b.xlen, b.ylen, b.zlen) > (float(sys.argv[1]) if len(sys.argv) > 1 else 6.0) and so.Volume() > 5:
            print(f"  X {b.xmin:7.2f}..{b.xmax:7.2f} Y {b.ymin:7.2f}..{b.ymax:7.2f} Z {b.zmin:6.2f}..{b.zmax:6.2f} vol {so.Volume():8.1f}")
