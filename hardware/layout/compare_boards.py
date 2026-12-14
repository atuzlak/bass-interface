#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — semantic before/after comparison of two boards (system python, pcbnew).
Lists footprints (position, rotation, side, fields, pads with nets / geometry / drills / layers), tracks,
arcs, vias, zones (outline, net, layers, priority, settings, stored fill), nets, net classes, board
outline and all non-silkscreen drawings; prints a SHA-256 per category and the differences.
Silkscreen items (F/B.SilkS board drawings) are listed separately as added / removed.
Usage: python3 hardware/layout/compare_boards.py <before.kicad_pcb> <after.kicad_pcb>
Exit 0 when every non-silkscreen category is identical."""
import hashlib
import sys

import pcbnew

SILK = {pcbnew.F_SilkS, pcbnew.B_SilkS}


def r(v):
    return round(v / 1e6, 6)


def pt(p):
    return (r(p.x), r(p.y))


def poly_pts(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append(tuple(pt(o.CPoint(j)) for j in range(o.PointCount())))
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            out.append(("hole",) + tuple(pt(hh.CPoint(j)) for j in range(hh.PointCount())))
    return tuple(out)


def collect(path):
    b = pcbnew.LoadBoard(path)
    c = {k: [] for k in ("footprints", "pads", "tracks", "vias", "zones", "nets", "netclasses",
                         "outline", "drawings_other", "silk_drawings", "fp_graphics")}
    for f in b.GetFootprints():
        c["footprints"].append((f.GetReference(), str(f.GetFPID().GetUniStringLibId()), pt(f.GetPosition()),
                                round(f.GetOrientation().AsDegrees(), 4), f.GetLayerName(), f.GetValue(),
                                f.GetAttributes(), tuple(sorted((fl.GetName(), fl.GetText()) for fl in f.GetFields()))))
        for it in f.GraphicalItems():
            c["fp_graphics"].append((f.GetReference(), it.GetClass(), it.GetLayerName(), pt(it.GetPosition()),
                                     it.GetText() if hasattr(it, "GetText") else ""))
        for p in f.Pads():
            c["pads"].append((f.GetReference(), p.GetNumber(), pt(p.GetPosition()), pt(p.GetSize(pcbnew.F_Cu)),
                              round(p.GetOrientation().AsDegrees(), 4), int(p.GetShape(pcbnew.F_Cu)), p.GetNetname(),
                              pt(p.GetDrillSize()), int(p.GetAttribute()), p.GetLayerSet().FmtHex(),
                              p.GetLocalSolderMaskMargin() if hasattr(p, "GetLocalSolderMaskMargin") else None))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c["vias"].append((pt(t.GetPosition()), r(t.GetWidth(pcbnew.F_Cu)), r(t.GetDrillValue()), t.GetNetname(),
                              int(t.GetViaType()), t.GetLayerSet().FmtHex()))
        else:
            c["tracks"].append((t.GetClass(), pt(t.GetStart()), pt(t.GetEnd()), r(t.GetWidth()), t.GetLayerName(),
                                t.GetNetname()))
    for z in b.Zones():
        c["zones"].append((z.GetNetname(), z.GetLayerSet().FmtHex(), z.GetAssignedPriority(), z.GetIsRuleArea(),
                           r(z.GetLocalClearance() or 0), r(z.GetMinThickness()), int(z.GetPadConnection()),
                           r(z.GetThermalReliefGap()), r(z.GetThermalReliefSpokeWidth()), int(z.GetIslandRemovalMode()),
                           poly_pts(z.Outline()),
                           tuple((lname, poly_pts(z.GetFilledPolysList(lid))) for lid, lname in
                                 ((l, b.GetLayerName(l)) for l in z.GetLayerSet().Seq()))))
    for n, net in b.GetNetsByName().items():
        c["nets"].append((str(n), net.GetNetCode(), net.GetNetClassName()))
    ds = b.GetDesignSettings()
    c["netclasses"].append((r(ds.m_MinClearance), r(ds.m_TrackMinWidth), r(ds.m_ViasMinSize), r(ds.m_MinThroughDrill),
                            r(ds.m_CopperEdgeClearance), r(ds.m_HoleClearance), r(ds.m_HoleToHoleMin)))
    for d in b.GetDrawings():
        key = (d.GetClass(), d.GetLayerName(), pt(d.GetPosition()),
               d.GetText() if hasattr(d, "GetText") else "",
               pt(d.GetStart()) if hasattr(d, "GetStart") else None,
               pt(d.GetEnd()) if hasattr(d, "GetEnd") else None,
               d.GetShapeStr() if hasattr(d, "GetShapeStr") else "")
        if d.GetLayer() == pcbnew.Edge_Cuts:
            c["outline"].append(key)
        elif d.GetLayer() in SILK:
            c["silk_drawings"].append(key)
        else:
            c["drawings_other"].append(key)
    for k in c:
        c[k] = sorted(c[k], key=repr)
    return c


def h(v):
    return hashlib.sha256(repr(v).encode()).hexdigest()[:16]


def main():
    a, b = collect(sys.argv[1]), collect(sys.argv[2])
    bad = 0
    print(f"{'category':16s} {'count before':>12s} {'count after':>12s}  {'sha256 before':16s}  {'sha256 after':16s}  result")
    for k in a:
        same = a[k] == b[k]
        if k != "silk_drawings" and not same:
            bad += 1
        print(f"{k:16s} {len(a[k]):12d} {len(b[k]):12d}  {h(a[k])}  {h(b[k])}  "
              f"{'identical' if same else ('CHANGED' if k != 'silk_drawings' else 'changed (silkscreen)')}")
        if not same:
            sa, sb = set(map(repr, a[k])), set(map(repr, b[k]))
            for x in sorted(sa - sb):
                print("   - removed:", x[:160])
            for x in sorted(sb - sa):
                print("   + added:  ", x[:160])
    print("RESULT:", "only silkscreen differs" if bad == 0 else f"{bad} non-silkscreen categories differ")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
