"""bass-(inter)face - prototype v1 - PCB attempt 4: find free silkscreen positions for board-level texts the DRC reports on pads,
on other silkscreen or over the board edge.  silkplace.py <in> <out>
Obstacles on the text's side: pads (+0.15 mm), holes, footprint silkscreen graphics, visible footprint texts, other board texts,
and everything outside the board outline pulled back by 0.4 mm.  Test-pad labels move by the smallest possible distance (<= 4 mm);
the product line of the front board is searched over the whole front board (same side first, one line, then two lines)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
from shapely.geometry import box, Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
B = s3.Board(sys.argv[1]); b = B.b; mm = pcbnew.ToMM
def bbx(o, m=0.0):
    r = o.GetBoundingBox(); return box(mm(r.GetLeft()) - m, mm(r.GetTop()) - m, mm(r.GetRight()) + m, mm(r.GetBottom()) + m)
ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, False)
polys = []
for i in range(ps.OutlineCount()):
    o = ps.Outline(i); sh = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
    holes = [[(mm(ps.Hole(i, h).CPoint(k).x), mm(ps.Hole(i, h).CPoint(k).y)) for k in range(ps.Hole(i, h).PointCount())] for h in range(ps.HoleCount(i))]
    polys.append(Polygon(sh, holes))
inside = unary_union(polys).buffer(-0.4)
SIDES = {pcbnew.F_SilkS: pcbnew.F_Cu, pcbnew.B_SilkS: pcbnew.B_Cu}
def obstacles(silk, skip):
    cu = SIDES[silk]; o = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(cu) or p.HasHole(): o.append(bbx(p, 0.15))
        for g in fp.GraphicalItems():
            if g.GetLayer() == silk: o.append(bbx(g, 0.12))
        for f in fp.GetFields():
            if f.IsVisible() and f.GetLayer() == silk: o.append(bbx(f, 0.1))
    for d in b.GetDrawings():
        if d.GetLayer() == silk and d is not skip and d.Type() == pcbnew.PCB_TEXT_T and d.GetText() != skip.GetText(): o.append(bbx(d, 0.15))
    return unary_union(o)
def place(t, cands):
    r = t.GetBoundingBox(); w, h = mm(r.GetWidth()), mm(r.GetHeight())
    cx0, cy0 = mm(r.GetCenter().x), mm(r.GetCenter().y); px, py = mm(t.GetPosition().x), mm(t.GetPosition().y)
    O = obstacles(t.GetLayer(), t); OP = prep(O); IP = prep(inside)
    for (x, y) in cands(cx0, cy0):
        g = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if IP.contains(g) and not OP.intersects(g):
            t.SetPosition(s3.P(px + x - cx0, py + y - cy0)); return (round(x - cx0, 2), round(y - cy0, 2))
    return None
def near(cx, cy, rmax=4.0, st=0.1):
    c = [(i * st, j * st) for i in range(-int(rmax / st), int(rmax / st) + 1) for j in range(-int(rmax / st), int(rmax / st) + 1)]
    c.sort(key=lambda d: d[0] ** 2 + d[1] ** 2)
    return [(cx + dx, cy + dy) for dx, dy in c]
def front(cx, cy):
    c = [(45 + i * 0.25, 123.5 + j * 0.1) for j in range(0, 245) for i in range(0, 420)]
    c.sort(key=lambda p: (abs(p[1] - cy) > 3, (p[0] - 96.7) ** 2 * 0.02 + (p[1] - cy) ** 2))      # stay near the old height, then near the board centre
    return c
texts = {d.GetText(): d for d in b.GetDrawings() if d.Type() == pcbnew.PCB_TEXT_T}
TP = {'TX': 'TP606', 'BOOT': 'TP601', 'GND': 'TP602', 'RX': 'TP607', 'RUN': 'TP603', 'DIO': 'TP605', 'CLK': 'TP604'}
tpp = {fp.GetReference(): (mm(fp.GetPosition().x), mm(fp.GetPosition().y)) for fp in b.GetFootprints() if fp.GetReference().startswith('TP')}
import math
def by_pad(name):
    """positions around the label's own test pad, nearest first, always at least 0.6 mm nearer to it than to any other test pad"""
    ox, oy = tpp[TP[name]]
    def c(cx, cy):
        out = []
        for (x, y) in near(ox, oy, 3.2, 0.05):
            d = math.dist((x, y), (ox, oy))
            if all(math.dist((x, y), q) > d + 0.6 for r, q in tpp.items() if r != TP[name]): out.append((d, abs(x - ox), x, y))
        out.sort(); return [(cx, cy)] + [(x, y) for _, _, x, y in out]          # stays where it is if that is free
    return c
for name in TP:
    print('NOTE', name, 'moved by', place(texts[name], by_pad(name)), 'pad at', tpp[TP[name]], 'label centre now', (round(mm(texts[name].GetBoundingBox().GetCenter().x), 2), round(mm(texts[name].GetBoundingBox().GetCenter().y), 2)))
fl = [d for k, d in texts.items() if d.GetLayer() == pcbnew.B_SilkS and 'prototype' in k][0]
full = fl.GetText()
def try_side(silk, mirrored):
    fl.SetLayer(silk); fl.SetMirrored(mirrored)
    return place(fl, front)
res = try_side(pcbnew.B_SilkS, True); where = 'rear face (B.Silkscreen)'
if res is None: res = try_side(pcbnew.F_SilkS, False); where = 'panel face (F.Silkscreen)'
print('NOTE front line, one line,', where, 'moved by', res)
assert res, 'no free strip for the product line of the front board'
print('OK'); B.save(sys.argv[2])
