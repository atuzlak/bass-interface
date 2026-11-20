"""Development aid: how long the exact-distance queries of the fit check take."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cadquery as cq
import pcb, params as P, parts, fit
m, f, comp = pcb.placed()
M = pcb.measure_cached(m, f)
fp = parts.make_front().val()
allp = list(m.Solids()) + list(f.Solids())
sb = fp.BoundingBox()
cand = [s for s in allp if fit.bb_gap(sb, s.BoundingBox()) <= 1.5]
print(len(cand), "candidates for the front panel", flush=True)
for s in sorted(cand, key=lambda s: -len(s.Faces()))[:6]:
    t = time.time(); d = fit.dist(fp, s)
    print(len(s.Faces()), "faces", round(d, 3), round(time.time() - t, 1), "s", fit.describe(s), flush=True)
