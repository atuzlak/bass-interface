"""Development aid: cylindrical faces (axis along Y) of the XLR model J505, to find the barrel axis and the fixing holes."""
from pathlib import Path
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
ROOT = Path(__file__).resolve().parents[2]
m = cq.importers.importStep(str(ROOT / "hardware/step/main.step")).val().translate((0, 0, 9.58))
for s in m.Solids():
    b = s.BoundingBox()
    if 69 < b.xmin < 70 and b.zmax > 36:
        seen = set()
        for f in s.Faces():
            a = BRepAdaptor_Surface(f.wrapped)
            if a.GetType() == GeomAbs_Cylinder:
                c = a.Cylinder(); ax = c.Axis(); d = ax.Direction(); p = ax.Location()
                if abs(d.Y()) > 0.99:
                    fb = f.BoundingBox()
                    key = (round(p.X(), 2), round(p.Z(), 2), round(c.Radius(), 2), round(fb.ymin, 1), round(fb.ymax, 1))
                    if key not in seen:
                        seen.add(key)
        for k in sorted(seen, key=lambda k: (-k[2], k[0])):
            print("axis X %.2f Z %.2f  R %.2f  Y %.1f..%.1f" % k)
