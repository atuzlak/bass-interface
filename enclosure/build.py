"""bass-(inter)face - prototype v1 - builds every enclosure deliverable.

    .venv/bin/python enclosure/build.py            # everything, including the two Blender mock-ups
    .venv/bin/python enclosure/build.py --no-render
    .venv/bin/python enclosure/build.py --skip-fit     # reuse the stored fit report (the fit check takes about 7 minutes)

Outputs
    enclosure/out/enclosure.step        the four machined parts, assembled (one compound)
    enclosure/out/pcb_placed.step       both board sections in the enclosure frame
    enclosure/out/hardware.step         screws, nuts, washers, knobs, feet, light pipes (reference)
    enclosure/out/fit_report.md|json    intersection volumes and clearances
    enclosure/out/*_drilling.dxf|svg, *_drawing.pdf|svg, label_layout_*.svg|pdf|png
    enclosure/out/mockup_front.png, mockup_back.png
    enclosure/order/BIF-P1-0x_*.step|pdf, *_marking.dxf|svg, drawings.pdf
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cadquery as cq  # noqa: E402

import drawings  # noqa: E402
import fit  # noqa: E402
import hardware  # noqa: E402
import labels  # noqa: E402
import params as P  # noqa: E402
import parts  # noqa: E402
import pcb  # noqa: E402

BLENDER = "/snap/blender/current/blender"
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:6.1f} s] {msg}", flush=True)


def export_stl(shape, path):
    cq.exporters.export(shape, str(path), tolerance=0.02, angularTolerance=0.12)


def pcb_groups(main, front):
    """Board solids sorted into material groups for the mock-up (what is visible through the openings)."""
    G = {k: [] for k in ("pcb_black", "pcb_nickel", "pcb_chrome", "pcb_usb", "pcb_board", "pcb_misc")}
    for s in list(main.Solids()) + list(front.Solids()):
        b = s.BoundingBox()
        big = max(b.xlen, b.ylen, b.zlen)
        if b.xlen > 100:
            G["pcb_board"].append(s)
        elif b.ymin < 1.0 and b.ylen > 20 and b.zlen < 9 and b.xlen < 10:
            G["pcb_chrome"].append(s)                         # toggle bushing + lever
        elif b.ymin < 1.0 and b.xlen > 15:
            G["pcb_black"].append(s)                          # front jacks
        elif b.ymin < 1.0 and big > 8:
            G["pcb_nickel"].append(s)                         # pot bushing / shaft
        elif b.ymax > P.D + 1:
            G["pcb_nickel"].append(s)                         # rear jack bushings
        elif b.ymax > P.Y_REAR_IN + 0.5 and b.xlen > 8:
            G["pcb_usb"].append(s)
        elif b.zmax > 30 and b.ymax > 90:
            G["pcb_black"].append(s)                          # XLR housing
        else:
            G["pcb_misc"].append(s)
    return {k: cq.Compound.makeCompound(v) for k, v in G.items() if v}


def main():
    render = "--no-render" not in sys.argv
    P.OUT.mkdir(exist_ok=True)
    P.ORDER.mkdir(exist_ok=True)
    (P.OUT / "stl").mkdir(exist_ok=True)

    log("loading and placing the board sections")
    m, f, comp = pcb.placed()
    M = pcb.measure_cached(m, f)
    log("building the parts")
    ps = parts.make_all(M)
    hw = hardware.make(M)
    for name, p in ps.items():
        assert p.val().isValid() and len(p.val().Solids()) == 1, name

    log("exporting STEP")
    enc = cq.Compound.makeCompound([p.val() for p in ps.values()])
    enc.exportStep(str(P.OUT / "enclosure.step"))
    comp.exportStep(str(P.OUT / "pcb_placed.step"))
    cq.Compound.makeCompound([s.val() for s in hw.values()]).exportStep(str(P.OUT / "hardware.step"))
    for name, p in ps.items():
        p.val().exportStep(str(P.ORDER / f"{parts.PART_NO[name]}.step"))

    masses = {}
    for name, p in ps.items():
        v = p.val().Volume()
        masses[name] = (v / 1000.0, v * P.RHO_AL)
    al = sum(g for _, g in masses.values())
    masses["aluminium parts"] = (sum(v for v, _ in masses.values()), al)
    masses["boards with all parts (estimate)"] = (0.0, P.MASS_ELECTRONICS_G)
    masses["knobs, screws, nuts, feet (estimate)"] = (0.0, P.MASS_HARDWARE_G)
    masses["complete unit"] = (0.0, al + P.MASS_ELECTRONICS_G + P.MASS_HARDWARE_G)

    if "--skip-fit" in sys.argv and (P.OUT / "fit_report.json").is_file():
        log("fit check skipped (--skip-fit): using the stored enclosure/out/fit_report.json")
        R = json.loads((P.OUT / "fit_report.json").read_text())["R"]
        bad = [i for i in R["items"] + R["openings"] + R["labels"] if not i["ok"]]
    else:
        log("fit check")
        R = fit.run(ps, hw, m, f, comp, M)
        md, bad = fit.to_markdown(R, M, masses)
        (P.OUT / "fit_report.md").write_text(md)
        (P.OUT / "fit_report.json").write_text(json.dumps(dict(R=R, measured=M, masses=masses), indent=1, default=str))
    for k, v in R["volumes"].items():
        log(f"  {k}: {v:.4f} mm3")
    for b in bad:
        log(f"  BELOW REQUIREMENT: {b}")

    log("2D: DXF, SVG, PDF")
    art = labels.artwork(M)
    drawings.build_2d(M, art, P.ORDER, P.OUT)
    drawings.build_pdf(ps, M, art, R, masses, P.ORDER, P.OUT)
    try:
        import cairosvg
        for n in ("front", "rear", "bottom"):
            cairosvg.svg2png(url=str(P.OUT / f"label_layout_{n}.svg"), write_to=str(P.OUT / f"label_layout_{n}.png"), scale=12)
    except Exception as e:  # noqa
        log(f"  PNG preview of the label layout skipped: {e!r}")

    log("STL for the mock-up")
    for name, p in ps.items():
        export_stl(p, P.OUT / "stl" / f"enc_{name}.stl")
    for name, s in hw.items():
        if name != "light_pipes":
            export_stl(s, P.OUT / "stl" / f"hw_{name}.stl")
    for name, s in pcb_groups(m, f).items():
        export_stl(cq.Workplane().add(s), P.OUT / "stl" / f"{name}.stl")
    bores = None
    for j in P.REAR_JACKS:                                   # the jack envelope on the board is a solid bushing: show its bore
        e = M["rear_jack"][j["reference"]]["bush_end_y"]
        c = parts.cyl_y(j["x"], j["z"], 6.5, e - 0.5, e + 0.03)
        bores = c if bores is None else bores.union(c)
    export_stl(bores, P.OUT / "stl" / "pcb_bores.stl")
    lit = {"D203": "lp_green_on", "D204": "lp_green_on", "D205": "lp_green", "D206": "lp_amber", "D207": "lp_red", "D208": "lp_white_on"}
    groups = {}
    for d in P.LEDS:
        s = parts.cyl_y(d["x"], d["z"], P.LP_FLANGE_D, -P.LP_FLANGE_T, 0).faces("<Y").edges().fillet(0.3).union(
            parts.cyl_y(d["x"], d["z"], P.LP_PIPE_D, 0, P.LP_LEN))
        k = lit[d["reference"]]
        groups[k] = s if k not in groups else groups[k].union(s)
    for k, s in groups.items():
        export_stl(s, P.OUT / "stl" / f"{k}.stl")
    (P.OUT / "stl" / "scene.json").write_text(json.dumps(dict(
        W=P.W, D=P.D, H=P.H, foot_h=P.FOOT_H,
        art={face: a["polys"] for face, a in art.items()},
        hw_material=hardware.MATERIAL), default=float))

    if render:
        log("Blender mock-ups (Cycles, CPU)")
        r = subprocess.run([BLENDER, "-b", "--python", str(P.HERE / "render_mockup.py"), "--", str(P.OUT)], capture_output=True, text=True)
        tail = [l for l in r.stdout.splitlines() if "RENDERED" in l or "Error" in l]
        log("  " + " | ".join(tail[-4:]) if tail else "  blender: " + r.stderr[-400:])
    vol = R["volumes"]["enclosure x boards (all 4 parts, all solids of both sections)"]
    log(f"done: intersection {vol:.4f} mm3, {len(bad)} item(s) below requirement, aluminium {al:.0f} g")
    return 0 if vol < 1.0 else 1


if __name__ == "__main__":
    sys.exit(main())
