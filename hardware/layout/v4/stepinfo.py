import sys
import cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
for f in sys.argv[1:]:
    s = cq.importers.importStep(f); sol = s.solids().vals()
    bb = Bnd_Box(); 
    for v in s.vals(): BRepBndLib.AddOptimal_s(v.wrapped, bb, False, False)
    x0, y0, z0, x1, y1, z1 = bb.Get()
    # board body = largest-footprint solid
    big = max(sol, key=lambda q: q.BoundingBox().xlen * q.BoundingBox().ylen); b = big.BoundingBox()
    print(f, 'solids', len(sol), 'bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  size %.2f x %.2f x %.2f' % (x0, x1, y0, y1, z0, z1, x1 - x0, y1 - y0, z1 - z0))
    print('   board body x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax))
