"""Development aid: parts of the main board in the strip the front board passes over during assembly (Y 3.3 ... 16.4 between the front jacks)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pcb, params as P
m = pcb.load_main()
for s in m.Solids():
    b = s.BoundingBox()
    if b.xlen > 100: continue
    if b.ymin < 16.4 and b.xmax > 23.2 and b.xmin < 96.8 and b.zmax > P.PCB_TOP_Z + 0.05:
        print(f"X {b.xmin:6.2f}..{b.xmax:6.2f} Y {b.ymin:5.2f}..{b.ymax:5.2f} height {b.zmax - P.PCB_TOP_Z:4.2f}")
