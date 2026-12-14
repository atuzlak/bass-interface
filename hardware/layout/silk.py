#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - reference designators on the top silkscreen.

Designators are 1.0 mm high (0.15 mm line) where that fits, else 0.8 mm (0.15 mm line).  A designator is shown only where it can
stand next to its part without touching a pad, another part's body, another text, a fiducial or the board edge; through-hole parts
(soldered by hand) may also carry it inside their own outline.  Designators that find no place stay on F.Fab (assembly drawing).
Test points show their function (the symbol's value) instead of the designator.

Usage: silk.py in.kicad_pcb out.kicad_pcb
"""
import sys, math
import numpy as np
import pcbnew
import config as cfg

RES = 0.1
N = int(cfg.W / RES) + 1
SIZES = [(1.0, 0.15), (0.8, 0.15)]      # JLCPCB: 1.0 mm high, 0.15 mm line; 0.8 mm (still legible) where 1.0 mm has no room
mm = pcbnew.ToMM; MM = pcbnew.FromMM


def box(occ, x0, y0, x1, y1, val=True):
    i0, i1 = max(0, int(math.floor(x0 / RES))), min(N, int(math.ceil(x1 / RES)) + 1)
    j0, j1 = max(0, int(math.floor(y0 / RES))), min(N, int(math.ceil(y1 / RES)) + 1)
    if i1 > i0 and j1 > j0:
        occ[j0:j1, i0:i1] = val


def free(occ, x0, y0, x1, y1):
    if x0 < 0.6 or y0 < 0.6 or x1 > cfg.W - 0.6 or y1 > cfg.H - 0.6:
        return False
    return not occ[int(math.floor(y0 / RES)):int(math.ceil(y1 / RES)) + 1, int(math.floor(x0 / RES)):int(math.ceil(x1 / RES)) + 1].any()


def main(src, dst):
    b = pcbnew.LoadBoard(src)
    pads = np.zeros((N, N), bool)        # pads, fiducials, existing texts: never under a designator
    body = np.zeros((N, N), bool)        # part outlines: a designator there is hidden after assembly
    fps = list(b.GetFootprints())
    rect = {}
    for fp in fps:
        ref = fp.GetReference()
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        x0, y0, x1, y1 = mm(bb.GetLeft()) - cfg.OX, mm(bb.GetTop()) - cfg.OY, mm(bb.GetRight()) - cfg.OX, mm(bb.GetBottom()) - cfg.OY
        rect[ref] = (x0, y0, x1, y1)
        for p in fp.Pads():
            pb = p.GetBoundingBox()
            m = 0.6 if ref.startswith('FID') else 0.15
            box(pads, mm(pb.GetLeft()) - cfg.OX - m, mm(pb.GetTop()) - cfg.OY - m, mm(pb.GetRight()) - cfg.OX + m, mm(pb.GetBottom()) - cfg.OY + m)
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
        if not tht:
            box(body, x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1)
        for g in fp.GraphicalItems():       # the footprint's own silkscreen lines: no designator across them
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == 'PCB_SHAPE':
                gb = g.GetBoundingBox()
                gx0, gy0, gx1, gy1 = mm(gb.GetLeft()) - cfg.OX, mm(gb.GetTop()) - cfg.OY, mm(gb.GetRight()) - cfg.OX, mm(gb.GetBottom()) - cfg.OY
                if (gx1 - gx0) < 0.6 or (gy1 - gy0) < 0.6:          # straight lines only; arcs and rectangles would close whole parts
                    box(pads, gx0 - 0.1, gy0 - 0.1, gx1 + 0.1, gy1 + 0.1)
    for (x0, y0, x1, y1) in [cfg.TITLE_STRIP]:
        box(pads, x0, y0, x1, y1)
    for t in b.GetTracks():              # no text across the untented... vias are tented; keep clear of nothing else
        pass
    thtbody = np.zeros((N, N), bool)
    for fp in fps:
        if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()):
            x0, y0, x1, y1 = rect[fp.GetReference()]
            box(thtbody, x0, y0, x1, y1)
    shown = hidden = big = 0
    order = sorted(fps, key=lambda f: -(rect[f.GetReference()][2] - rect[f.GetReference()][0]) * (rect[f.GetReference()][3] - rect[f.GetReference()][1]))
    order.sort(key=lambda f: not any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads()))     # hand-soldered parts first: each must get its designator
    for fp in order:
        ref = fp.GetReference()
        if ref.startswith('FID'):
            continue
        istp = ref.startswith('TP')
        label = fp.GetValue() if istp and len(fp.GetValue()) <= 9 else ref
        item = fp.Value() if (istp and label != ref) else fp.Reference()
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        x0, y0, x1, y1 = rect[ref]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
        own = np.zeros((N, N), bool)
        if tht:                           # inside the own outline: visible until the part is soldered in
            box(own, x0, y0, x1, y1)
        occ = pads | body | (thtbody & ~own)
        placed = False
        for (H_TXT, T_TXT) in SIZES:
            if placed: break
            w, h = len(label) * H_TXT * 0.975 + 0.1, H_TXT + 0.1
            cands = []
            g = 0.12
            for dx in (0, -0.6, 0.6, -1.2, 1.2):
                cands += [(cx + dx, y0 - g - h / 2, 0), (cx + dx, y1 + g + h / 2, 0)]
            for dy in (0, -0.6, 0.6, -1.2, 1.2):
                cands += [(x1 + g + w / 2, cy + dy, 0), (x0 - g - w / 2, cy + dy, 0), (x0 - g - h / 2, cy + dy, 90), (x1 + g + h / 2, cy + dy, 90)]
            if tht:
                for fy in (0.5, 0.3, 0.7, 0.15, 0.85, 0.4, 0.6, 0.2, 0.8):
                    for fx in (0.5, 0.3, 0.7, 0.4, 0.6, 0.2, 0.8):
                        cands += [(x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy, 0), (x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy, 90)]
            for (tx, ty, ang) in cands:
                ww, hh = (w, h) if ang == 0 else (h, w)
                r = (tx - ww / 2, ty - hh / 2, tx + ww / 2, ty + hh / 2)
                if free(occ, *r):
                    item.SetLayer(pcbnew.F_SilkS); item.SetVisible(True)
                    item.SetTextSize(pcbnew.VECTOR2I(MM(H_TXT), MM(H_TXT))); item.SetTextThickness(MM(T_TXT))
                    item.SetPosition(pcbnew.VECTOR2I(MM(tx + cfg.OX), MM(ty + cfg.OY)))
                    item.SetTextAngleDegrees(ang); item.SetKeepUpright(False)
                    item.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); item.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
                    box(pads, r[0] - 0.05, r[1] - 0.05, r[2] + 0.05, r[3] + 0.05)
                    placed = True; shown += 1; big += H_TXT > 0.9
                    break
        if not placed:
            hidden += 1
    pcbnew.SaveBoard(dst, b)
    print('designators on the silkscreen: %d (%d of them 1.0 mm high, the others 0.8 mm), on F.Fab only: %d' % (shown, big, hidden))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
