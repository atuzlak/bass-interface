#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — placement / rotation check of jlcpcb/cpl.csv.

For every CPL row the JLCPCB / EasyEDA library footprint of the LCSC part (fetched once
with easyeda2kicad's API client by fetch_ee_footprints.py, cached in ee_footprints/) is
placed the way JLCPCB's placement viewer does it,

    top:     pad = (Mid X, Mid Y) + Rot(+Rotation) * ee_pad
    bottom:  pad = (Mid X, Mid Y) + Rot(-Rotation) * mirror_x(ee_pad)      (y up, CCW positive)

and each pad is compared with the pad of the same number on the delivered board.
A row passes when every pad lands within TOL of its board pad. For every part the script
also searches the rotation (0/90/180/270) and shift that fit best and proposes the per-part
rule for rotation_overrides.csv (in the units the plugin uses).

Usage: python3 jlcpcb/src/rotation_check.py [--propose]
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent
TOL = 0.35  # mm, pad centre to pad centre (a wrong rotation gives 0.9 mm or more on every package of this board)

# pad-name translation where the two libraries name the same pad differently
ALIASES = {  # (LCSC, KiCad pad name) -> common name
    ("C165948", "A1"): "A1B12", ("C165948", "B12"): "A1B12", ("C165948", "B1"): "B1A12", ("C165948", "A12"): "B1A12",
    ("C165948", "A4"): "A4B9", ("C165948", "B9"): "A4B9", ("C165948", "B4"): "B4A9", ("C165948", "A9"): "B4A9",
    ("C368463", "G"): "4",
}
EE_ALIASES = {  # (LCSC, EasyEDA pad name) -> common name
    ("C165948", "1"): "SH", ("C165948", "2"): "SH", ("C165948", "3"): "SH", ("C165948", "4"): "SH",
}


def rot(v, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


POLARITY = {"K": "K", "C": "K", "-": "K", "A": "A", "+": "A"}


def ee_pads(lcsc):
    """EasyEDA pads by name (y up); second value says whether a two-pin part was renamed by function."""
    p = SRC / "ee_footprints" / f"{lcsc}.json"
    if not p.exists():
        return None, None, False
    d = json.loads(p.read_text())
    pins = d.get("pins") or {}
    # diodes and LEDs: match by function (cathode / anode) taken from the EasyEDA symbol pin names,
    # because the EasyEDA pad number 1 is the anode on some parts and the cathode on others
    func = {n: POLARITY.get(str(v).strip().upper()) for n, v in pins.items()}
    by_function = len(d["pads"]) == 2 and sorted(v or "" for v in func.values()) == ["A", "K"]
    pads = defaultdict(list)
    for q in d["pads"]:
        num = func[q["num"]] if by_function else EE_ALIASES.get((lcsc, q["num"]), q["num"])
        pads[num].append((q["x"], -q["y"]))  # to y up
    return d["name"], pads, by_function


def place(e, mid, a, bottom):
    v = rot((-e[0], e[1]), -a) if bottom else rot(e, a)
    return (mid[0] + v[0], mid[1] + v[1])


def residual(bpads, epads, mid, a, bottom, by_number=True):
    """max distance over board pads; pads sharing a number are matched to the nearest of them."""
    worst, n = 0.0, 0
    allp = [place(e, mid, a, bottom) for lst in epads.values() for e in lst]
    for num, blist in bpads.items():
        cand = [place(e, mid, a, bottom) for e in epads.get(num, [])] if by_number else allp
        if not cand:
            continue
        if by_number and len(cand) != len(blist):
            # e.g. an exposed pad drawn as one pad in one library and as several in the other: compare centres
            cb = (sum(p[0] for p in blist) / len(blist), sum(p[1] for p in blist) / len(blist))
            cc = (sum(p[0] for p in cand) / len(cand), sum(p[1] for p in cand) / len(cand))
            worst = max(worst, math.dist(cb, cc))
            n += 1
            continue
        for b in blist:
            worst = max(worst, min(math.dist(b, c) for c in cand))
            n += 1
    return worst, n


def best_fit(bpads, epads, bottom, by_number=True):
    """rotation and mid point that fit best: for each rotation, centre on the common pads."""
    out = []
    for a in (0, 90, 180, 270):
        nums = [n for n in bpads if n in epads] if by_number else None
        if by_number:
            if not nums:
                return None
            bc = [b for n in nums for b in bpads[n]]
            ec = [place(e, (0, 0), a, bottom) for n in nums for e in epads[n]]
        else:
            bc = [b for l in bpads.values() for b in l]
            ec = [place(e, (0, 0), a, bottom) for l in epads.values() for e in l]
        # shift by bounding-box centres (robust when pad counts per number differ)
        bx = (min(p[0] for p in bc) + max(p[0] for p in bc)) / 2
        by = (min(p[1] for p in bc) + max(p[1] for p in bc)) / 2
        ex = (min(p[0] for p in ec) + max(p[0] for p in ec)) / 2
        ey = (min(p[1] for p in ec) + max(p[1] for p in ec)) / 2
        mid = (bx - ex, by - ey)
        r, n = residual(bpads, epads, mid, a, bottom, by_number)
        out.append((r, a, mid, n))
    return min(out)


def main():
    board = pcbnew.LoadBoard(str(ROOT / "hardware" / "bass-interface.kicad_pcb"))
    fps = {str(f.GetReference()): f for f in board.Footprints()}
    global AUX
    AUX = board.GetDesignSettings().GetAuxOrigin()
    applied = {r["Designator"]: r for r in csv.DictReader(open(SRC / "applied_corrections.csv"))}
    rows = list(csv.DictReader(open(ROOT / "jlcpcb" / "cpl.csv")))
    results = []
    for r in rows:
        ref = r["Designator"]
        fp = fps[ref]
        ap = applied[ref]
        lcsc = ap["LCSC"]
        bottom = r["Layer"] == "bottom"
        mid = (float(r["Mid X"]), float(r["Mid Y"]))
        a = float(r["Rotation"])
        bpads = defaultdict(list)
        name, epads, by_function = ee_pads(lcsc)
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not pad.IsOnCopperLayer():
                continue
            num = str(pad.GetNumber())
            if not num:
                continue  # unnamed mechanical pads
            num = ALIASES.get((lcsc, num), num)
            if by_function:  # KiCad diode / LED footprints: pad 1 = cathode, pad 2 = anode
                num = {"1": "K", "2": "A"}[num]
            c = pad.GetPosition()
            # CPL and Gerbers are written relative to the board's drill / place origin (as the plugin does)
            bpads[num].append((pcbnew.ToMM(c.x - AUX.x), -pcbnew.ToMM(c.y - AUX.y)))
        res = dict(ref=ref, lcsc=lcsc, fp=ap["Footprint"], layer=r["Layer"], kicad_rot=float(ap["KiCad rotation"]),
                   cpl_rot=a, rule=ap["Rule"], corr=float(ap["Correction"]), ee=name,
                   off=(float(ap["Offset X"]), float(ap["Offset Y"])))
        if epads is None:
            res.update(status="NO_EE_DATA")
            results.append(res)
            continue
        common = [n for n in bpads if n in epads]
        by_number = len(common) >= max(2, int(0.6 * len(bpads)))
        err, n = residual(bpads, epads, mid, a, bottom, by_number)
        bf = best_fit(bpads, epads, bottom, by_number)
        res.update(err=round(err, 3), pads=n, board_pads=sum(len(v) for v in bpads.values()),
                   ee_pads=sum(len(v) for v in epads.values()), by_number=by_number,
                   by_function=by_function)
        if bf:
            ferr, fa, fmid, _ = bf
            # shift in the plugin's offset frame (KiCad footprint frame, y down)
            sx, sy = fmid[0] - mid[0], -(fmid[1] - mid[1])
            rho = (180 - res["kicad_rot"]) % 360 if bottom else res["kicad_rot"]
            if bottom:
                sx = -sx
            c, s = math.cos(math.radians(rho)), math.sin(math.radians(rho))
            ox, oy = c * sx - s * sy, s * sx + c * sy
            res.update(fit_err=round(ferr, 3), fit_rot=fa, d_rot=(fa - a) % 360,
                       d_off=(round(ox, 3), round(oy, 3)), shift=round(math.hypot(sx, sy), 3))
        res["status"] = "OK" if err <= TOL else "FAIL"
        results.append(res)
    json.dump(results, open(SRC / "rotation_check.json", "w"), indent=1)

    groups = defaultdict(list)
    for x in results:
        groups[(x["fp"], x["lcsc"])].append(x)
    bad = 0
    print(f"{'footprint':42s} {'LCSC':10s} {'n':>3s} {'sides':6s} {'rule':38s} {'corr':>5s} {'max err':>7s}  status / proposal")
    for (fpn, lcsc), g in sorted(groups.items()):
        st = sorted({x["status"] for x in g})
        sides = "".join(sorted({x["layer"][0].upper() for x in g}))
        line = f"{fpn[:42]:42s} {lcsc:10s} {len(g):3d} {sides:6s} {g[0]['rule'][:38]:38s} {g[0]['corr']:5.0f} "
        if st == ["NO_EE_DATA"]:
            print(line + "      -  NO_EE_DATA")
            bad += 1
            continue
        mx = max(x["err"] for x in g)
        line += f"{mx:7.3f}  {'/'.join(st)}"
        if st != ["OK"]:
            bad += 1
            dr = sorted({x.get("d_rot") for x in g})
            offs = sorted({x.get("d_off") for x in g})
            fe = max(x.get("fit_err", 9) for x in g)
            line += f"  -> rot {dr} off {offs} fit_err {fe} by_number {g[0]['by_number']} pads {g[0]['pads']}/{g[0]['board_pads']}/{g[0]['ee_pads']}"
        print(line)
    if "--propose" in sys.argv:
        print("\nproposed rules for rotation_overrides.csv (LCSC,Rotation,Offset X,Offset Y):")
        for (fpn, lcsc), g in sorted(groups.items(), key=lambda kv: kv[0][1]):
            if any(x["status"] == "FAIL" for x in g):
                dr = {x["d_rot"] for x in g}
                ox = [x["off"][0] + x["d_off"][0] for x in g]
                oy = [x["off"][1] + x["d_off"][1] for x in g]
                spread = max(max(ox) - min(ox), max(oy) - min(oy))
                mx, my = sum(ox) / len(ox), sum(oy) / len(oy)
                if math.hypot(mx, my) < 0.1:
                    mx = my = 0.0
                note = "" if len(dr) == 1 and spread < 0.05 else f"   # INCONSISTENT rot {dr} spread {spread:.3f}"
                print(f"{lcsc},{int((g[0]['corr'] + min(dr)) % 360)},{round(mx, 3)},{round(my, 3)}{note}   # {fpn}")
    print(f"\n{len(results)} placements, {sum(x['status']=='OK' for x in results)} OK, {bad} part types not OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
