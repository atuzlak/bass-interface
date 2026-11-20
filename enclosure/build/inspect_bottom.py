"""Development aid: bottom-side solids near the four mounting holes, lever of the lift switch, parts above the mounting holes."""
from pathlib import Path
import cadquery as cq
ROOT = Path(__file__).resolve().parents[2]
m = cq.importers.importStep(str(ROOT / "hardware/step/main.step")).val().translate((0, 0, 9.58))
holes = [(8.0, 31.0), (112.0, 31.0), (8.0, 65.5), (113.3, 68.8)]
for s in m.Solids():
    b = s.BoundingBox()
    if b.xlen > 100: continue
    for hx, hy in holes:
        dx = max(b.xmin - hx, 0, hx - b.xmax); dy = max(b.ymin - hy, 0, hy - b.ymax)
        if (dx*dx+dy*dy) ** 0.5 < 9:
            side = "BOT" if b.zmin < 9.5 else "top"
            print(f"hole ({hx},{hy}) {side} d={(dx*dx+dy*dy)**0.5:4.1f}  X {b.xmin:6.2f}..{b.xmax:6.2f} Y {b.ymin:6.2f}..{b.ymax:6.2f} Z {b.zmin:5.2f}..{b.zmax:5.2f}")
    if b.ymax > 97.05 or (95 < b.xmin < 106 and b.ymax > 96.9):
        print(f"beyond rear face / lift: X {b.xmin:6.2f}..{b.xmax:6.2f} Y {b.ymin:6.2f}..{b.ymax:6.2f} Z {b.zmin:5.2f}..{b.zmax:5.2f} vol {s.Volume():.1f}")
