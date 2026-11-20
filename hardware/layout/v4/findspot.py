"""search a free 0603 spot for R224 near existing +5V_F copper (front board). findspot.py <board>"""
import sys, pcbnew, math
from shapely.geometry import box, LineString, Point
from shapely.ops import unary_union
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
X0, X1, Y0, Y1 = 56, 116, 122, 150
obst = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}; crt = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}; p5 = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}
for fp in b.GetFootprints():
    if fp.GetReference() == 'R224': continue
    for side, cl in ((pcbnew.F_Cu, pcbnew.F_CrtYd), (pcbnew.B_Cu, pcbnew.B_CrtYd)):
        c = fp.GetCourtyard(cl)
        if c.OutlineCount():
            bb = c.BBox(); crt[side].append(box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
    for p in fp.Pads():
        bb = p.GetBoundingBox(); g = box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if p.IsOnLayer(L):
                (p5 if p.GetNetname() == '+5V_F' else obst)[L].append(g)
                if p.HasHole(): crt[L].append(g.buffer(0.3))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(0.3)
        for L in (pcbnew.F_Cu, pcbnew.B_Cu): (p5 if t.GetNetname() == '+5V_F' else obst)[L].append(g)
    elif t.GetLayer() in obst:
        g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
        (p5 if t.GetNetname() == '+5V_F' else obst)[t.GetLayer()].append(g)
res = []
for L, nm in ((pcbnew.B_Cu, 'B'), (pcbnew.F_Cu, 'F')):
    O = unary_union(obst[L]).buffer(0.2); C = unary_union(crt[L]); S = unary_union([g for g in p5[L] if g.centroid.x > 62])
    x = X0
    while x < X1:
        y = Y0
        while y < Y1:
            for rot, (dx, dy) in ((0, (0.825, 0)), (90, (0, 0.825)), (180, (-0.825, 0)), (270, (0, -0.825))):
                # pad1 at (x-dx, y-dy), pad2 at (x+dx, y+dy)
                hw, hh = (0.42, 0.48) if dy == 0 else (0.48, 0.42)
                p1 = box(x - dx - hw, y - dy - hh, x - dx + hw, y - dy + hh); p2 = box(x + dx - hw, y + dy - hh, x + dx + hw, y + dy + hh)
                cy = box(x - 1.48, y - 0.73, x + 1.48, y + 0.73) if dy == 0 else box(x - 0.73, y - 1.48, x + 0.73, y + 1.48)
                if cy.intersects(C) or p1.intersects(O) or p2.intersects(O) or p2.distance(S) < 0.2: continue
                d = p1.distance(S)
                if d < 3: res.append((round(d, 2), nm, round(x, 2), round(y, 2), rot))
            y += 0.25
        x += 0.25
res = [r for r in res if r[0] < 1.2]; res.sort(key=lambda r: (r[2], r[0]))
for r in res[:40]: print(r)
print(len(res))
