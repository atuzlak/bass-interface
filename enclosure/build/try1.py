import sys, time, json
sys.path.insert(0, "enclosure")
import cadquery as cq
import params as P, pcb, parts, hardware
t=time.time()
m, f, comp = pcb.placed()
M = pcb.measure_cached(m, f)
print(json.dumps(M, indent=1, default=str)); print("measure", time.time()-t)
ps = parts.make_all(M)
for k,v in ps.items():
    bb=v.val().BoundingBox(); print(k, round(v.val().Volume()*P.RHO_AL,1),"g", [round(x,2) for x in (bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax)], v.val().isValid(), len(v.val().Solids()))
G = hardware.make(M)
print("hw ok", time.time()-t)
enc = cq.Compound.makeCompound([v.val() for v in ps.values()])
t=time.time(); vol = enc.intersect(comp).Volume(); print("intersection", vol, time.time()-t)
