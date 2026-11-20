#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - writes the 3D models of the panel parts in footprint coordinates.

Reads out/pcb/v2/stepfit.json (stepfit.py) and writes every EasyEDA model, rotated and moved into the frame of its KiCad
footprint (x = footprint x, y = -footprint y, z up from the board surface), to hardware/lib/bassface.3dshapes/<footprint>.step.
build.py then attaches these files with zero offset and rotation, so no viewer or exporter convention is involved.
The Amphenol ACJS-MHOM has no vendor model in the EasyEDA library: an envelope model is built here from the dimensions
of Amphenol drawing 55010411-000-1 that the footprint was drawn from.
"""
import json, os, math
import cadquery as cq
import pcbnew
import config as cfg, fplib

OUT3D = cfg.HW + '/lib/bassface.3dshapes/'
os.makedirs(OUT3D, exist_ok=True)
fit = json.load(open(cfg.OUT + '/v2/stepfit.json'))
rep = {}
for fpid, f in fit.items():
    if 'error' in f:
        rep[fpid] = f; continue
    s = cq.importers.importStep(cfg.HW + '/lib/bassface_ee.3dshapes/' + f['step'])
    sh = s.val() if len(s.vals()) == 1 else cq.Compound.makeCompound(s.vals())
    rx, ry, rz = f['rot']
    sh = sh.rotate((0, 0, 0), (1, 0, 0), rx).rotate((0, 0, 0), (0, 1, 0), ry).rotate((0, 0, 0), (0, 0, 1), rz).translate(tuple(f['offset']))
    note = ''
    if 'Potentiometer' in fpid:
        # the EasyEDA model is the 25 mm shaft, single-gang RK09L1140A5P; the parts used have a 20 mm shaft: cut the shaft at 20 mm
        sh = sh.intersect(cq.Workplane('XY').box(60, 60, 40, centered=(True, True, False)).translate((0, 0, -20.0 + 0)).val().translate((0, 0, 0)))
        note = 'shaft cut to 20.0 mm above the board; body is the single-gang model also for the dual-gang parts'
    name = fpid.split(':')[1] + '.step'
    cq.exporters.export(cq.Workplane('XY').add(sh), OUT3D + name)
    bb = sh.BoundingBox()
    rep[fpid] = dict(file=name, source=f['step'], note=note, pads_matched='%d/%d' % (f['pads_matched'], f['pads']), pin_err=f['pin_err'],
                     bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)])

# ---- ACJS-MHOM envelope
fpid = 'bassface:Jack_6.35mm_Amphenol_ACJS-MHOM_Horizontal'
fp = fplib.load(fpid)
mm = pcbnew.ToMM
pads = [(mm(p.GetPosition().x), -mm(p.GetPosition().y)) for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
cxp = sum(p[0] for p in pads) / len(pads); cyp = sum(p[1] for p in pads) / len(pads)
# the body lies behind the panel face (origin) in the direction of the pads; the axis is the origin line
ax = (1, 0) if abs(cxp) > abs(cyp) else (0, 1)
sgn = 1 if (cxp if ax == (1, 0) else cyp) > 0 else -1
L, Wd, Hh, AX_Z, BUSH_D, BUSH_L = 22.0, 15.75, 12.7, 6.5, 9.5, 8.0
# the axis is off-centre in the body: the body reaches 9.32 mm to the side of the T/R/S pin row and 6.43 mm to the other side
row = min(pads, key=lambda p: -abs(p[1] if ax == (1, 0) else p[0]))
off = -1.445 if ((row[1] if ax == (1, 0) else row[0]) * (1 if ax == (1, 0) else -1) * sgn) < 0 else 1.445
body = cq.Workplane('XY').box(L, Wd, Hh, centered=(False, True, False)).translate((0, off, 0))    # x: 0..L behind the panel face
bush = cq.Workplane('YZ').circle(BUSH_D / 2).extrude(-BUSH_L).translate((0, 0, AX_Z))  # towards -x (through the panel)
m = body.union(bush)
ang = {(1, 1): 0, (0, 1): 90, (1, -1): 180, (0, -1): 270}[(ax[0], sgn)]
m = m.rotate((0, 0, 0), (0, 0, 1), ang)
for (x, y) in pads:
    m = m.union(cq.Workplane('XY').circle(0.5).extrude(-3.2).translate((x, y, 0)))
cq.exporters.export(m, OUT3D + 'Jack_6.35mm_Amphenol_ACJS-MHOM_Horizontal.step')
bb = m.val().BoundingBox()
rep[fpid] = dict(file='Jack_6.35mm_Amphenol_ACJS-MHOM_Horizontal.step', source='envelope from drawing 55010411-000-1: body 22.0 x 15.75 x 12.7 mm, axis 6.5 mm above the board, bush 9.5 x 8 mm',
                 bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)], pads=[(round(a, 2), round(b, 2)) for a, b in pads])
# ---- TPS7A39 (DSC, 3 x 3 x 0.8 mm): plain body, the KiCad library model is not installed
cq.exporters.export(cq.Workplane('XY').box(3.0, 3.0, 0.8, centered=(True, True, False)), OUT3D + 'Texas_DSC0010J.step')
rep['Package_SON:Texas_DSC0010J_ThermalVias'] = dict(file='Texas_DSC0010J.step', source='plain 3.0 x 3.0 x 0.8 mm body', bbox=[-1.5, 1.5, -1.5, 1.5, 0, 0.8])
json.dump(rep, open(cfg.OUT + '/v2/step_models.json', 'w'), indent=1)
for k, v in rep.items():
    print(k.split(':')[1][:40], v)
