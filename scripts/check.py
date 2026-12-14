#!/usr/bin/env python3
"""Automatic gate checks per phase for the bass-(inter)face workflow.

Usage: python3 scripts/check.py <phase>
Exit code 0 = all checks passed, 1 = at least one check failed.
Agents must not weaken these checks (see CLAUDE.md).
"""
import csv
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HW = ROOT / "hardware"
SCH = HW / "bass-interface.kicad_sch"
PCB = HW / "bass-interface.kicad_pcb"
OUT = ROOT / "out"

results = []  # (ok, name, detail)


def ok(name, detail=""):
    results.append((True, name, detail))


def fail(name, detail=""):
    results.append((False, name, detail))


def check(cond, name, detail=""):
    (ok if cond else fail)(name, detail)
    return cond


def nonempty(path, min_bytes=200):
    p = ROOT / path
    return check(p.is_file() and p.stat().st_size >= min_bytes, f"file {path}",
                 "missing or nearly empty" if not p.is_file() or p.stat().st_size < min_bytes else "")


def run(cmd, cwd=ROOT, timeout=1800):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr
    except FileNotFoundError:
        return 127, f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "timeout"


# ---------- minimal s-expression parser for KiCad files ----------
TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


def parse_sexpr(text):
    stack = [[]]
    for m in TOKEN.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            if t.startswith('"'):
                t = t[1:-1].replace('\\"', '"')
            stack[-1].append(t)
    return stack[0][0] if stack[0] else []


def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def first(node, name):
    c = children(node, name)
    return c[0] if c else None


def node_layers(node):
    out = []
    for key in ("layer", "layers"):
        for c in children(node, key):
            out += [x for x in c[1:] if isinstance(x, str)]
    return out


def zone_net(zone):
    """Net name of a zone, tolerant to KiCad 7-10 syntax differences."""
    nn = first(zone, "net_name")
    if nn and len(nn) > 1:
        return nn[1]
    n = first(zone, "net")
    if n:
        strs = [x for x in n[1:] if isinstance(x, str) and not x.isdigit()]
        if strs:
            return strs[-1]
    return ""


def outline_bbox(tree):
    xs, ys = [], []
    for kind in ("gr_line", "gr_rect", "gr_arc", "gr_poly", "gr_circle"):
        for g in children(tree, kind):
            if "Edge.Cuts" not in node_layers(g):
                continue
            def walk(n):
                for c in n:
                    if isinstance(c, list) and c and c[0] in ("start", "end", "mid", "xy", "center"):
                        try:
                            xs.append(float(c[1])); ys.append(float(c[2]))
                        except (ValueError, IndexError):
                            pass
                    elif isinstance(c, list):
                        walk(c)
            walk(g)
    if not xs:
        return None
    return max(xs) - min(xs), max(ys) - min(ys)


def board_info(path):
    tree = parse_sexpr(path.read_text(encoding="utf-8", errors="replace"))
    copper = []
    lay = first(tree, "layers")
    if lay:
        for l in lay[1:]:
            if isinstance(l, list):
                names = [x for x in l if isinstance(x, str) and x.endswith(".Cu")]
                copper += names[:1]
    zones = []
    for z in children(tree, "zone"):
        zones.append((zone_net(z), node_layers(z)))
    tracks_by_layer = {}
    for kind in ("segment", "arc"):
        for s in children(tree, kind):
            for l in node_layers(s):
                tracks_by_layer[l] = tracks_by_layer.get(l, 0) + 1
    fps = []
    for f in children(tree, "footprint"):
        ls = node_layers(f)
        ref = ""
        for p in children(f, "property"):
            if len(p) > 2 and p[1] == "Reference":
                ref = p[2]
        for t in children(f, "fp_text"):
            if len(t) > 2 and t[1] == "reference":
                ref = t[2]
        fps.append((ref, ls[0] if ls else ""))
    return copper, zones, tracks_by_layer, fps, outline_bbox(tree)


# ---------- phase checks ----------

def check_architecture():
    for f in ["docs/00_assumptions.md", "docs/toolchain.md", "docs/01_block_diagram.md",
              "docs/02_architecture.md", "docs/03_enclosure_concept.md", "DECISIONS.md"]:
        nonempty(f)
    code, out = run(["kicad-cli", "version"])
    m = re.search(r"(\d+)\.(\d+)", out)
    check(code == 0 and m and int(m.group(1)) >= 10, "KiCad >= 10 installed", out.strip()[:200])
    check(shutil.which("ngspice") is not None, "ngspice installed")
    check(any(ROOT.glob("enclosure/out/mockup_concept*.png")), "enclosure concept mockup png")


def check_schematic():
    check(SCH.is_file(), "schematic file exists", str(SCH.relative_to(ROOT)))
    check((HW / "bass-interface.kicad_pro").is_file(), "KiCad project file exists")
    nonempty("docs/04_schematic_notes.md")
    if SCH.is_file():
        OUT.mkdir(exist_ok=True)
        code, out = run(["kicad-cli", "sch", "erc", "--format", "json", "--severity-error",
                         "--exit-code-violations", "-o", str(OUT / "erc.json"), str(SCH)])
        check(code == 0, "ERC: no errors", out.strip()[-1500:])
    # simulations
    limits_p = ROOT / "sim/limits.json"
    decks = sorted((ROOT / "sim").glob("*.cir"))
    check(len(decks) >= 4, "at least 4 ngspice decks in sim/", f"found {len(decks)}")
    if not check(limits_p.is_file(), "sim/limits.json exists"):
        return
    try:
        limits = json.loads(limits_p.read_text())
    except json.JSONDecodeError as e:
        fail("sim/limits.json is valid JSON", str(e))
        return
    for deck in decks:
        check(deck.name in limits, f"limits defined for {deck.name}")
    for deck_name, meas in limits.items():
        deck = ROOT / "sim" / deck_name
        if not check(deck.is_file(), f"deck {deck_name} exists"):
            continue
        code, out = run(["ngspice", "-b", deck.name], cwd=ROOT / "sim", timeout=600)
        values = {}
        for line in out.splitlines():
            m = re.match(r"^\s*([A-Za-z_][\w.]*)\s*=\s*([-+]?[\d.]+(?:[eE][-+]?\d+)?)", line)
            if m:
                values[m.group(1).lower()] = float(m.group(2))
        check(code == 0, f"ngspice runs {deck_name}", out.strip()[-600:] if code else "")
        if not meas:
            fail(f"{deck_name} has at least one limit")
        for name, lim in meas.items():
            v = values.get(name.lower())
            if v is None:
                fail(f"{deck_name}: {name} measured", "no .meas output with this name")
                continue
            lo, hi = lim.get("min"), lim.get("max")
            good = (lo is None or v >= lo) and (hi is None or v <= hi)
            check(good, f"{deck_name}: {name} = {v:g}", f"limits min={lo} max={hi}")


def check_pcb():
    if not check(PCB.is_file(), "PCB file exists"):
        return
    nonempty("docs/05_layout_notes.md")
    nonempty("hardware/panel_positions.json", 50)
    OUT.mkdir(exist_ok=True)
    code, out = run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-error",
                     "--exit-code-violations", "--schematic-parity", "--refill-zones",
                     "-o", str(OUT / "drc.json"), str(PCB)])
    check(code == 0, "DRC: no errors (incl. schematic parity)", out.strip()[-1500:])

    copper, zones, tracks, fps, bbox = board_info(PCB)
    check(bbox is not None and bbox[0] <= 100.01 and bbox[1] <= 100.01, "single board outline <= 100 x 100 mm",
          f"outline {bbox[0]:.1f} x {bbox[1]:.1f} mm" if bbox else "no Edge.Cuts outline found")
    check(len(copper) == 4, "4 copper layers", f"found {copper}")
    in1 = [n for n, ls in zones if "In1.Cu" in ls or "*.Cu" in ls]
    check(len(in1) >= 1 and all(n.upper() in ("GND", "/GND", "AGND") or n.upper().endswith("GND") for n in in1),
          "In1.Cu: only GND zone(s)", f"zones on In1.Cu: {in1}")
    check(len(set(in1)) <= 1, "In1.Cu: one single ground net (uninterrupted plane)", f"{set(in1)}")
    check(tracks.get("In1.Cu", 0) == 0, "In1.Cu: no tracks", f"{tracks.get('In1.Cu', 0)} track segments")
    in2 = [n for n, ls in zones if "In2.Cu" in ls]
    check(len(set(in2)) >= 2, "In2.Cu: split power plane with >= 2 supply nets", f"{sorted(set(in2))}")
    bottom = [r for r, l in fps if l == "B.Cu"]
    check(not bottom, "all components on the top side (Economic PCBA)", ", ".join(bottom[:20]))
    rep = ROOT / "hardware/splitplane_report.md"
    if check(rep.is_file(), "hardware/splitplane_report.md exists"):
        m = re.match(r"\s*EXIT_CODE:\s*(\d+)", rep.read_text())
        check(m is not None and m.group(1) == "0", "kicad-splitplane finished without warnings",
              rep.read_text()[:300])


def expand_designators(s):
    return [d.strip() for d in re.split(r"[,\s]+", s) if d.strip()]


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def col(row, *names):
    for k, v in row.items():
        if k and k.strip().lower() in [n.lower() for n in names]:
            return (v or "").strip()
    return ""


def check_jlcpcb():
    for f in ["jlcpcb/order_settings.md", "jlcpcb/cost_estimate.md"]:
        nonempty(f)
    gz = ROOT / "jlcpcb/gerbers.zip"
    if check(gz.is_file(), "jlcpcb/gerbers.zip exists"):
        try:
            names = zipfile.ZipFile(gz).namelist()
            low = " ".join(names).lower()
            check("in1" in low and "in2" in low, "gerbers contain inner layers In1/In2")
            check(any(n.lower().endswith((".drl", ".xln")) for n in names), "gerbers contain drill file")
            check(any("edge" in n.lower() or n.lower().endswith(".gm1") for n in names), "gerbers contain board outline")
        except zipfile.BadZipFile:
            fail("gerbers.zip is a valid zip")
    bom_p, cpl_p = ROOT / "jlcpcb/bom.csv", ROOT / "jlcpcb/cpl.csv"
    if not (check(bom_p.is_file(), "jlcpcb/bom.csv exists") & check(cpl_p.is_file(), "jlcpcb/cpl.csv exists")):
        return
    bom, cpl = read_csv(bom_p), read_csv(cpl_p)
    gs = set()
    gs_p = ROOT / "jlcpcb/global_sourcing.csv"
    if gs_p.is_file():
        for r in read_csv(gs_p):
            gs.update(expand_designators(col(r, "Designator", "Designators")))
    bom_refs, missing_lcsc, lcsc_parts = set(), [], set()
    for r in bom:
        refs = expand_designators(col(r, "Designator"))
        bom_refs.update(refs)
        lcsc = col(r, "LCSC", "LCSC Part #", "JLCPCB Part #", "LCSC Part Number")
        if re.fullmatch(r"C\d+", lcsc):
            lcsc_parts.add(lcsc)
        elif not set(refs) <= gs:
            missing_lcsc.append(",".join(refs))
    check(len(bom) > 0, "BOM has lines", f"{len(bom)} lines")
    check(not missing_lcsc, "every BOM line has an LCSC number or is in global_sourcing.csv",
          "; ".join(missing_lcsc[:15]))
    cpl_refs = {col(r, "Designator") for r in cpl}
    check(bom_refs == cpl_refs, "BOM and CPL designators match",
          f"only BOM: {sorted(bom_refs - cpl_refs)[:15]} only CPL: {sorted(cpl_refs - bom_refs)[:15]}")
    sc_p = ROOT / "jlcpcb/stock_check.csv"
    if check(sc_p.is_file(), "jlcpcb/stock_check.csv exists"):
        rows = {col(r, "LCSC"): r for r in read_csv(sc_p)}
        check(lcsc_parts <= set(rows), "stock check covers every LCSC part",
              f"missing: {sorted(lcsc_parts - set(rows))[:15]}")
        short = []
        for p, r in rows.items():
            try:
                if float(col(r, "stock") or 0) < float(col(r, "qty_needed") or 1):
                    short.append(p)
            except ValueError:
                short.append(p)
        check(not short, "all parts in stock in the needed quantity", f"short: {short[:15]}")
        ext = [p for p, r in rows.items()
               if "extended" in col(r, "library_type", "library type", "type").lower()
               and "preferred" not in col(r, "library_type", "library type", "type").lower()]
        check(len(ext) <= 15, "at most 15 Extended part types", f"{len(ext)} Extended: {ext[:20]}")


def check_firmware():
    if (ROOT / "firmware/NOT_NEEDED.md").is_file():
        nonempty("firmware/NOT_NEEDED.md")
        return
    nonempty("firmware/README.md")
    b = ROOT / "firmware/build.sh"
    if check(b.is_file(), "firmware/build.sh or firmware/NOT_NEEDED.md exists"):
        code, out = run(["bash", "build.sh"], cwd=ROOT / "firmware", timeout=3600)
        check(code == 0, "firmware builds", out.strip()[-1500:])


def check_enclosure():
    enc, pcb = ROOT / "enclosure/out/enclosure.step", ROOT / "enclosure/out/pcb_placed.step"
    check(enc.is_file(), "enclosure/out/enclosure.step exists")
    check(pcb.is_file(), "enclosure/out/pcb_placed.step exists")
    for f in ["mockup_front.png", "mockup_back.png"]:
        check((ROOT / "enclosure/out" / f).is_file(), f"enclosure/out/{f} exists")
    nonempty("docs/08_enclosure_notes.md")
    for f in ["box.md", "order_settings.md", "cost_estimate.md", "hardware_parts.csv"]:
        nonempty(f"enclosure/order/{f}", 50)
    for side in ("front", "rear"):
        check(any(ROOT.glob(f"enclosure/panels/{side}/*.kicad_pcb")), f"{side} panel KiCad PCB exists")
    zips = list(ROOT.glob("enclosure/order/*.zip"))
    check(len(zips) >= 2, "panel Gerber zips in enclosure/order (front + rear)", f"found {len(zips)}")
    if enc.is_file() and pcb.is_file():
        try:
            import cadquery as cq  # noqa
            a = cq.importers.importStep(str(enc)).val()
            b = cq.importers.importStep(str(pcb)).val()
            vol = a.intersect(b).Volume()
            check(vol < 1.0, "PCB fits enclosure (intersection < 1 mm³)", f"intersection {vol:.2f} mm³")
            bb = a.BoundingBox()
            ok("enclosure bounding box", f"{bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} mm")
        except ImportError:
            fail("cadquery available for fit check", "pip install cadquery")
        except Exception as e:  # noqa
            fail("fit check ran", repr(e)[:300])


def check_docs():
    for f in ["docs/09_assembly_guide.md", "docs/10_test_plan.md", "docs/11_risks.md", "docs/12_compliance.md", "docs/13_user_manual.md", "README.md"]:
        nonempty(f)
    cs = ROOT / "docs/cost_summary.json"
    if check(cs.is_file(), "docs/cost_summary.json exists"):
        try:
            d = json.loads(cs.read_text())
            per = float(d["per_unit_chf"])
            check(int(d.get("units", 0)) == 5, "cost summary is for 5 units", f"units = {d.get('units')}")
            check(per <= 80.0, "cost per finished unit <= CHF 80 (hard limit)", f"CHF {per:.2f} per unit")
            if per > 60.0:
                results.append((True, f"WARNING: CHF {per:.2f} per unit is above the CHF 60 target", ""))
        except (ValueError, KeyError, TypeError) as e:
            fail("docs/cost_summary.json is valid", repr(e))
    nonempty("docs/cost_summary.md")
    pngs = [p for p in ROOT.glob("renders/*.png") if p.stat().st_size > 50_000]
    check(len(pngs) >= 4, "at least 4 renders in renders/ (>50 kB each)", f"found {len(pngs)}")


def check_final():
    for fn in (check_architecture, check_schematic, check_pcb, check_firmware,
               check_jlcpcb, check_enclosure, check_docs):
        fn()


# ---------- round-1 preparation phases ----------

def _footprints_with_pads(tree):
    """[(ref, value, (x, y, rot), {pad_name: (abs_x, abs_y)})]"""
    import math
    out = []
    for f in children(tree, "footprint"):
        at = first(f, "at")
        if not at:
            continue
        fx, fy = float(at[1]), float(at[2])
        rot = float(at[3]) if len(at) > 3 and at[3] not in ("unlocked",) else 0.0
        ref = val = ""
        for p in children(f, "property"):
            if len(p) > 2 and p[1] == "Reference":
                ref = p[2]
            if len(p) > 2 and p[1] == "Value":
                val = p[2]
        for t in children(f, "fp_text"):
            if len(t) > 2 and t[1] == "reference":
                ref = t[2]
            if len(t) > 2 and t[1] == "value":
                val = t[2]
        pads = {}
        a = math.radians(rot)
        for pad in children(f, "pad"):
            pat = first(pad, "at")
            if not pat or len(pad) < 2:
                continue
            px, py = float(pat[1]), float(pat[2])
            # KiCad: board = footprint origin + R(-rot) * pad offset (y axis down)
            bx = fx + px * math.cos(a) + py * math.sin(a)
            by = fy - px * math.sin(a) + py * math.cos(a)
            pads[str(pad[1])] = (bx, by)
        out.append((ref, val, (fx, fy, rot), pads))
    return out


def check_pcb_fix():
    import math
    check_pcb()
    check_jlcpcb()
    nonempty("hardware/pcb_fix_report.md")
    if not PCB.is_file():
        return
    fps = _footprints_with_pads(parse_sexpr(PCB.read_text(encoding="utf-8", errors="replace")))
    mcu = [f for f in fps if "RP2040" in f[1].upper()]
    if not check(len(mcu) == 1, "RP2040 found on the board", f"{len(mcu)} found"):
        return
    pads = mcu[0][3]
    for ref, pin in (("C641", "45"), ("C643", "23")):
        cap = [f for f in fps if f[0] == ref]
        if not check(len(cap) == 1 and pin in pads, f"{ref} and RP2040 pin {pin} found"):
            continue
        cx, cy, _ = cap[0][2]
        d = math.dist((cx, cy), pads[pin])
        check(d <= 3.0, f"{ref} centre within 3 mm of RP2040 pin {pin}", f"{d:.2f} mm")


def check_measurement_kit():
    base = "docs/measurements"
    for f in ["README.md", "templates/setup.md", "templates/results.md", "templates/comparison.md"]:
        nonempty(f"{base}/{f}")
    st = ROOT / base / "tools/selftest.py"
    if check(st.is_file(), f"{base}/tools/selftest.py exists"):
        code, out = run([sys.executable, str(st)], timeout=900)
        check(code == 0, "measurement tools self-test passes", out.strip()[-1500:])


def check_sim_validation():
    base = ROOT / "sim/validation"
    for f in ["README.md", "run_all.py", "compare.py", "selftest.py"]:
        check((base / f).is_file(), f"sim/validation/{f} exists")
    st = base / "selftest.py"
    if st.is_file():
        code, out = run([sys.executable, str(st)], cwd=base, timeout=3600)
        check(code == 0, "simulation-vs-measurement self-test passes", out.strip()[-1500:])
    csvs = list((base / "out").glob("*.csv")) if (base / "out").is_dir() else []
    check(len(csvs) >= 6, "at least 6 simulated metrics written to sim/validation/out", f"found {len(csvs)}")


CHECKS = {
    "architecture": check_architecture, "schematic": check_schematic, "pcb": check_pcb,
    "firmware": check_firmware, "jlcpcb": check_jlcpcb, "enclosure": check_enclosure,
    "docs": check_docs, "final": check_final,
    "pcb_fix": check_pcb_fix, "measurement_kit": check_measurement_kit, "sim_validation": check_sim_validation,
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print(f"usage: check.py <{'|'.join(CHECKS)}>")
        return 2
    CHECKS[sys.argv[1]]()
    failed = [r for r in results if not r[0]]
    for good, name, detail in results:
        print(f"{'PASS' if good else 'FAIL'}  {name}" + (f"\n      {detail}" if detail and not good else
                                                         (f"  ({detail})" if detail else "")))
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed for phase '{sys.argv[1]}'.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
