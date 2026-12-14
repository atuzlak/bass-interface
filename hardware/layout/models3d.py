#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - simple STEP models of the panel parts for which neither KiCad nor the project library has one,
built from the data-sheet dimensions (CadQuery; run with .venv/bin/python).  They exist for the fit check of the enclosure phase:
envelope, axis position, nose / bushing / shaft.  Coordinates: KiCad footprint x, minus footprint y, height above the board.

  RK09L double horizontal  Alps drawing "1-shaft 2-unit horizontal type" (rk09l.pdf): body 10.7 x 9.15 x 11.35, axis 6.5 mm above the
                           board, bushing M9 x 5, shaft dia 6 to 15 mm from the mounting surface, mounting surface 5.0 mm before pin row 1
  PJ-611C                  HOOYA drawing 2017-12-22: body 15.8 x 21.1 x 12.6, axis 6.5 mm from the narrow side and 6.3 mm above the board,
                           nose M11 x 8.7, rear boss dia 8.3 x 3
  DIN-327                  HOOYA drawing 2016-12-12: 25.3 x 25.3 x 20 behind a 2.7 mm flange, axis 12.5 mm above the board
"""
import cadquery as cq
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / 'lib' / 'bassface.3dshapes'


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_x(x0, x1, y, z, d):
    return cq.Workplane('YZ').circle(d / 2).extrude(x1 - x0).translate((x0, y, z))


def cyl_y(y0, y1, x, z, d):
    return cq.Workplane('XZ').circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def pot():
    yc = -2.5                                                 # axis: footprint y = 2.5
    s = box(-5.0, 4.15, yc - 5.35, yc + 5.35, 0, 11.35)
    s = s.union(cyl_x(-10.0, -5.0, yc, 6.5, 9.0)).union(cyl_x(-20.0, -10.0, yc, 6.5, 6.0))
    for (px, py) in ((0, 0), (0, 2.5), (0, 5.0), (2.5, 0), (2.5, 2.5), (2.5, 5.0)):
        s = s.union(box(px - 0.4, px + 0.4, -py - 0.15, -py + 0.15, -3.5, 0))
    for py in (-2.25, 7.25):
        s = s.union(box(5.8 - 0.2, 5.8 + 0.2, -py - 0.9, -py + 0.9, -3.5, 3.0))
    return s


def pj611c():
    s = box(-6.5, 9.3, 0, 21.1, 0, 12.6)                      # footprint y -21.1 ... 0  ->  model y 0 ... 21.1
    s = s.union(cyl_y(-8.7, 0, 0, 6.3, 11.0))                 # threaded nose towards footprint +y (model -y)
    s = s.union(cyl_y(21.1, 24.1, 0, 6.3, 8.3))
    for x in (-4.15, 6.95):
        for y in (4.15, 10.55, 16.95):
            s = s.union(box(x - 0.25, x + 0.25, y - 0.7, y + 0.7, -3.1, 0))
    return s


def din327():
    s = box(-20.0, 0, -12.8, 12.5, 0, 25.3)                   # footprint y -12.5 ... 12.8 -> model y -12.8 ... 12.5
    s = s.union(box(0, 2.7, -12.8, 12.5, 0, 25.3))
    s = s.cut(cyl_x(-8.0, 2.8, 0, 12.5, 19.0))                # the opening of the male connector
    for (x, y) in ((-17.8, 4.0), (-17.8, -4.0), (-17.8, 0.0), (-12.8, 0.0), (-4.0, 3.7), (-9.0, -3.7)):
        s = s.union(box(x - 0.4, x + 0.4, y - 0.4, y + 0.4, -5.0, 0))
    return s


if __name__ == '__main__':
    for name, solid in (('Potentiometer_Alps_RK09L_Double_Horizontal', pot()), ('Jack_6.35mm_HOOYA_PJ-611C_Horizontal', pj611c()),
                        ('Jack_XLR_HOOYA_DIN-327_Horizontal', din327())):
        cq.exporters.export(solid, str(OUT / (name + '.step')))
        bb = solid.val().BoundingBox()
        print(name, 'x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f' % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
