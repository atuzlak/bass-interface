#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - fits the EasyEDA STEP models to the KiCad footprints of the panel parts.

For every pair (footprint, STEP file) it finds the pins of the model (cross-sections just above its lowest point for each
candidate "down" axis), matches them to the through-hole pads of the footprint (four rotations about the board normal) and
prints the transform (KiCad model offset / rotation) with the residual pin error and the resulting bounding box in
footprint coordinates.  The result is written to out/pcb/v2/stepfit.json and applied by build.py.
"""
import json, itertools, math, sys
import numpy as np
import cadquery as cq
import pcbnew
import config as cfg, fplib

L3D = cfg.HW + '/lib/bassface_ee.3dshapes/'
PAIRS = {
    'Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal': 'AUDIO-TH_NMJ6HCD2.step',
    'Connector_Audio:Jack_XLR_Neutrik_NC3MAAH_Horizontal': 'CONN-TH_NC3MAAH.step',
    'Potentiometer_THT:Potentiometer_Alps_RK09L_Double_Vertical': 'RES-ADJ-TH_RK09L1140A5P.step',
    'Potentiometer_THT:Potentiometer_Alps_RK09L_Single_Vertical': 'RES-ADJ-TH_RK09L1140A5P.step',
    'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12': 'USB-C_SMD-TYPE-C-31-M-12_1.step',
    'bassface_ee:SW-TH_2MS1T1B1M2QES-5': 'SW-TH_2MS1T1B1M2QES-5.step',
    'bassface_ee:SW-TH_2MD1T1B1M2QES-5': 'SW-TH_2MD1T1B1M2QES-5.step',
    'bassface_ee:SW-TH_SK12D07VG4': 'SW-TH_L8.7-W4.4-H4.0-P2.0.step',
}
# rotations that bring a candidate axis to -Z (pins down): (rx, ry) in degrees applied as Rx then Ry
ORIENT = [(0, 0), (180, 0), (90, 0), (-90, 0), (0, 90), (0, -90)]


def load(path):
    s = cq.importers.importStep(path)
    return s.val() if len(s.vals()) == 1 else cq.Compound.makeCompound(s.vals())


def pins_of(shape, dz):
    bb = shape.BoundingBox()
    slab = cq.Workplane('XY').box(400, 400, 0.05).translate((0, 0, bb.zmin + dz)).val()
    sec = shape.intersect(slab)
    out = []
    for sol in sec.Solids():
        b = sol.BoundingBox()
        out.append(((b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, max(b.xlen, b.ylen)))
    return out


def fit(fpid, stepfile):
    fp = fplib.load(fpid)
    mm = pcbnew.ToMM
    pads = [(mm(p.GetPosition().x), -mm(p.GetPosition().y)) for p in fp.Pads() if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
    pads = np.array(sorted(set(pads)))            # footprint frame with y up
    base = load(L3D + stepfile)
    best = None
    for (rx, ry) in ORIENT:
        sh = base.rotate((0, 0, 0), (1, 0, 0), rx).rotate((0, 0, 0), (0, 1, 0), ry)
        try:
            pins = pins_of(sh, 0.3)
        except Exception:
            continue
        pins = [p for p in pins if p[2] < 4.5]
        if len(pins) < 2:
            continue
        P = np.array([(p[0], p[1]) for p in pins])
        for rz in (0, 90, 180, 270):
            c, s_ = math.cos(math.radians(rz)), math.sin(math.radians(rz))
            Q = P @ np.array([[c, s_], [-s_, c]])
            # translation: try aligning every pin with every pad, keep the one with the most matches
            for q in Q[:6]:
                for pd in pads:
                    t = pd - q
                    d = np.linalg.norm((Q + t)[:, None, :] - pads[None, :, :], axis=2)
                    hit = (d.min(axis=1) < 0.35).sum(); padhit = (d.min(axis=0) < 0.35).sum()
                    err = float(np.sort(d.min(axis=0))[:max(1, padhit)].max())
                    key = (padhit, hit, -err)
                    if best is None or key > best[0]:
                        best = (key, rx, ry, rz, float(t[0]), float(t[1]), len(pins), len(pads))
    key, rx, ry, rz, tx, ty, npins, npads = best
    sh = base.rotate((0, 0, 0), (1, 0, 0), rx).rotate((0, 0, 0), (0, 1, 0), ry).rotate((0, 0, 0), (0, 0, 1), rz)
    # seating plane: lowest z at which the cross-section is much larger than the pins
    bb = sh.BoundingBox()
    zs = np.arange(bb.zmin + 0.1, bb.zmax, 0.1)
    seat = None
    pin_area = None
    for z in zs:
        sec = sh.intersect(cq.Workplane('XY').box(400, 400, 0.02).translate((0, 0, float(z))).val())
        try:
            b2 = sec.BoundingBox(); a = sum(s.Volume() for s in sec.Solids()) / 0.02
        except Exception:
            continue
        if pin_area is None:
            pin_area = a
        if a > max(8.0, 6 * pin_area):
            seat = float(z) - 0.1; break
    tz = -(seat if seat is not None else bb.zmin)
    fin = sh.translate((tx, ty, tz)).BoundingBox()
    return dict(step=stepfile, rot=[rx, ry, rz], offset=[round(tx, 3), round(ty, 3), round(tz, 3)], pads_matched=int(key[0]), pads=npads, model_pins=npins,
                pin_err=round(-key[2], 3), bbox_fp_yup=[round(v, 2) for v in (fin.xmin, fin.xmax, fin.ymin, fin.ymax, fin.zmin, fin.zmax)])


if __name__ == '__main__':
    res = {}
    for fpid, f in PAIRS.items():
        if len(sys.argv) > 1 and sys.argv[1] not in fpid:
            continue
        try:
            res[fpid] = fit(fpid, f)
        except Exception as e:
            res[fpid] = dict(error=repr(e))
        print(fpid.split(':')[1][:44], json.dumps(res[fpid]), flush=True)
    if len(sys.argv) == 1:
        json.dump(res, open(cfg.OUT + '/v2/stepfit.json', 'w'), indent=1)
