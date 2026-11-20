"""track ends inside a pad are extended to the pad centre (Freerouting accepts a fixed track as connected only there)"""
import math
from shapely.geometry import Point
from shapely.strtree import STRtree


def tails(r, tracks):
    items = [(net, ref, num, layers, poly, pos) for net, lst in r.pads.items() for (ref, num, layers, poly, pos) in lst]
    tree = STRtree([it[4] for it in items])
    seen, add = set(), []
    for (n, l, x0, y0, x1, y1, w) in list(tracks):
        for pt in ((x0, y0), (x1, y1)):
            if (n, l, pt) in seen:
                continue
            seen.add((n, l, pt))
            P_ = Point(pt)
            for i in tree.query(P_):
                net, ref, num, layers, poly, pos = items[i]
                if net == n and l in layers and poly.buffer(0.01).contains(P_) and math.dist(pt, pos) > 1e-3 and poly.contains(Point(pos)):
                    minx, miny, maxx, maxy = poly.bounds
                    add.append((n, l, pt[0], pt[1], round(pos[0], 4), round(pos[1], 4), min(w, max(0.15, min(maxx - minx, maxy - miny)))))
    return add
