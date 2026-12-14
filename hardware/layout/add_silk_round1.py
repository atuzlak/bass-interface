#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — pcb_fix follow-up (2026-11-26): adds silkscreen only.
B.SilkS: credits block + Swiss cross + "Designed in Zürich"; F.SilkS: "hi :)" between the pad rows of U101.
Usage (system python, KiCad pcbnew):
  python3 hardware/layout/add_silk_round1.py <in.kicad_pcb> <out.kicad_pcb> X0 Y0 [REF DX DY]
  python3 hardware/layout/add_silk_round1.py --dump <out.json> [X0 Y0]   (polygons of the B-side group, for placement search)
X0, Y0: KiCad coordinates of the top-left corner of the B-side group as seen from the bottom
(view u to the right = KiCad -x, view v down = KiCad +y). No footprint, track, via, zone or pad is touched."""
import sys, json
import pcbnew

MM = pcbnew.FromMM
LINES = ["bass-(inter)face · prototype v1",
         "designed by Aleksandar Tuzlak",
         "power plane made with kicad-splitplane",
         "made using Claude",
         "If you can read this, the solder mask is working",
         "2026-11"]
TH, TW, TS = 1.2, 1.0, 0.18      # text height, width, stroke (mm)
PITCH = 2.0                      # line pitch (mm)
BLOCK_W = 38.0                   # width reserved for the longest line (37.77 mm)
CROSS = 4.0                      # Swiss-cross square (mm)
GAP = 2.5                        # block -> cross column
ZURICH = "Designed in Zürich"
ZW = 14.7                        # width of the Zürich line
MARK = "bass-interface round-1 silk"   # not printed: kept in item uuids list only


def b_text(board, s, u, v, X0, Y0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(TW), MM(TH)))
    t.SetTextThickness(MM(TS))
    t.SetMirrored(True)
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
    t.SetPosition(pcbnew.VECTOR2I(MM(X0 - u), MM(Y0 + v)))
    return t


def cross_polys(u0, v0):
    """Square CROSS x CROSS at view (u0, v0) minus a Swiss cross (32-unit grid: cross 20 overall,
    arms 6 wide, 7 long beyond the 6 x 6 centre). Four pinwheel polygons cover the square exactly."""
    k = CROSS / 32.0
    P = [[(0, 0), (19, 0), (19, 6), (13, 6), (13, 13), (0, 13)],
         [(19, 0), (32, 0), (32, 19), (26, 19), (26, 13), (19, 13)],
         [(32, 19), (32, 32), (13, 32), (13, 26), (19, 26), (19, 19)],
         [(0, 13), (6, 13), (6, 19), (13, 19), (13, 32), (0, 32)]]
    return [[(u0 + a * k, v0 + c * k) for a, c in p] for p in P]


def b_group(board, X0, Y0):
    items = []
    for i, s in enumerate(LINES):
        items.append(b_text(board, s, 0.0, i * PITCH, X0, Y0))
    cu = BLOCK_W + GAP + (ZW - CROSS) / 2      # cross centred over the Zürich line
    for poly in cross_polys(cu, 0.0):
        sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
        sh.SetLayer(pcbnew.B_SilkS)
        sh.SetFilled(True)
        sh.SetWidth(0)
        sh.SetPolyPoints([pcbnew.VECTOR2I(MM(X0 - u), MM(Y0 + v)) for u, v in poly])
        items.append(sh)
    items.append(b_text(board, ZURICH, BLOCK_W + GAP, CROSS + 1.0, X0, Y0))
    return items


def polys(item, layer):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, 1000, pcbnew.ERROR_INSIDE)
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append([(o.CPoint(j).x / 1e6, o.CPoint(j).y / 1e6) for j in range(o.PointCount())])
    return out


def egg(board, ref="U101", dx=0.0, dy=0.0):
    """'hi :)' on F.SilkS at the footprint centre, along the pad rows."""
    fp = board.FindFootprintByReference(ref)
    t = pcbnew.PCB_TEXT(board)
    t.SetText("hi :)")
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
    t.SetTextThickness(MM(0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    # pad rows of a SOIC run along the footprint's local y axis: text at 90 deg to the rows' normal
    rot = fp.GetOrientation().AsDegrees()
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot + 90.0, pcbnew.DEGREES_T))
    t.SetPosition(fp.GetPosition() + pcbnew.VECTOR2I(MM(dx), MM(dy)))
    return t


if __name__ == "__main__":
    if sys.argv[1] == "--dump":
        X0, Y0 = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (0.0, 0.0)
        b = pcbnew.BOARD()
        json.dump([polys(it, pcbnew.B_SilkS) for it in b_group(b, X0, Y0)], open(sys.argv[2], "w"))
        sys.exit(0)
    src, dst, X0, Y0 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    ref = sys.argv[5] if len(sys.argv) > 5 else "U101"
    edx, edy = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (0.0, 0.0)
    b = pcbnew.LoadBoard(src)
    for it in b_group(b, X0, Y0) + [egg(b, ref, edx, edy)]:
        b.Add(it)
    b.Save(dst)
    print("saved", dst)
