#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — writes jlcpcb/rotation_check.md from rotation_check.json
(run rotation_check.py first)."""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent
res = json.load(open(SRC / "rotation_check.json"))
stock = {r["LCSC"]: r for r in csv.DictReader(open(ROOT / "jlcpcb/stock_check.csv", encoding="utf-8"))}
over = {}
for row in csv.DictReader(r for r in open(SRC / "rotation_overrides.csv") if not r.startswith("#")):
    over[row["LCSC"]] = int(row["Rotation"])
dbrule = {}
for r in csv.reader(open(SRC / "cpl_rotations_db.csv")):
    if len(r) >= 2 and r[0] != "Footprint pattern":
        dbrule[r[0]] = int(r[1])

CLASSES = [  # (title, footprint prefixes, what was compared)
    ("ICs: SOIC-8 / SOIC-14", ("SOIC-",), "pin 1 and all pins by number"),
    ("ICs: TSSOP-20 / TSSOP-30", ("TSSOP-",), "pin 1 and all pins by number"),
    ("ICs: VSSOP-8", ("VSSOP-",), "pin 1 and all pins by number"),
    ("ICs: QFN-56 (RP2040)", ("QFN-",), "pin 1 and all 57 pads by number"),
    ("ICs: WSON-10 / VSON-10 with exposed pad", ("Texas_",), "pins 1-10 by number, exposed pad by its centre"),
    ("ICs: SOT-23-5 / SOT-23-6", ("SOT-23-5", "SOT-23-6"), "all pins by number"),
    ("Transistors, references: SOT-23", ("SOT-23",), "pins 1-3 by number (asymmetric pattern)"),
    ("Diodes: SOD-123, SMA", ("D_",), "cathode / anode by function (EasyEDA symbol pin names K / C / - and A / +)"),
    ("LEDs: 0603", ("LED_",), "cathode / anode by function (EasyEDA symbol pin names)"),
    ("Electrolytic capacitors: 10 x 10.5 mm", ("CP_Elec",), "pad 1 = positive in both libraries (see note 3)"),
    ("Crystals: 3225 4-pin", ("Crystal_",), "pads 1-4 by number"),
    ("Inductor 4 x 4 mm, ferrite beads", ("IND-", "L_0603"), "pads by number (not polarised)"),
    ("USB-C receptacle", ("USB_C",), "12 signal pads by name (A1/B12 ...), 4 shell pads"),
    ("FFC connectors 24-pin", ("FPC-",), "pads 1-24 and both mounting pads by number"),
    ("Toggle switches, slide switch (through-hole)", ("SW-",), "all pins by number"),
    ("Potentiometers (through-hole)", ("Potentiometer_",), "terminals by number (1-3, 4-6); mounting lugs are named differently and not compared"),
    ("6.35 mm jacks (through-hole)", ("Jack_6.35",), "all pins by number"),
    ("XLR (through-hole)", ("Jack_XLR",), "pins 1-3 and ground pin"),
    ("Chip resistors 0603 / 0805", ("R_",), "pads by number (not polarised)"),
    ("Chip capacitors 0603 / 0805 / 1206", ("C_",), "pads by number (not polarised)"),
]


def cls_of(fp):
    for i, (_, pre, _) in enumerate(CLASSES):
        if fp.startswith(pre):
            return i
    raise SystemExit(f"no class for {fp}")


groups = defaultdict(list)
for x in res:
    groups[(cls_of(x["fp"]), x["fp"], x["lcsc"])].append(x)

out = []
w = out.append
w("# bass-(inter)face · prototype v1 — rotation and placement check of the CPL file\n")
w("| | |\n|---|---|\n| Product | bass-(inter)face |\n| Version | prototype v1 |\n| Document | JLCPCB order package: rotation table (SPEC 29) |\n| Date | 2026-11-20 |\n| Board | `hardware/bass-interface.kicad_pcb`, sha256 `5daf6fc1…61b58b0` |\n")
n_ok = sum(x["status"] == "OK" for x in res)
n_no = sum(x["status"] == "NO_EE_DATA" for x in res)
n_fail = sum(x["status"] == "FAIL" for x in res)
w("## 1. Result\n")
w(f"- {len(res)} placements in `cpl.csv` ({len({x['lcsc'] for x in res})} part numbers): **{n_ok} verified**, {n_fail} failed, "
  f"{n_no} without JLCPCB library footprint data (section 4, note 1).")
w(f"- {len(over)} part numbers carry a per-part rule (`src/rotation_overrides.csv`); "
  "they are marked in section 3.")
w("- Largest remaining pad-centre error of a verified part: "
  f"{max(x['err'] for x in res if x['status'] == 'OK'):.2f} mm (limit {0.35} mm; a wrong rotation gives 0.9 mm or more on every package used here).\n")
w("## 2. Method\n")
w("1. `src/make_bom_cpl.py` runs the fabrication code of **kicad-jlcpcb-tools** on the delivered board: position = centre of the soldered pads, "
  "angle = KiCad angle (bottom side: 180° − angle) + correction. Corrections come from the database the plugin downloads "
  "(JLCKicadTools `cpl_rotations_db.csv`, copy in `src/`) and from per-part rules, which outrank it.")
w("2. `src/rotation_check.py` takes the **JLCPCB / EasyEDA library footprint of each LCSC part** (downloaded with the API client of easyeda2kicad 1.0.1, "
  "cached in `src/ee_footprints/`; a few came from `hardware/lib/bassface_ee.pretty`, downloaded the same way by earlier phases), places it at the "
  "CPL position and angle exactly as JLCPCB's placement viewer does (bottom side mirrored), and measures the distance of every library pad to the pad "
  "of the same number on the board. This is a pin-1 check for every part, not only a pattern check.")
w("3. Two-pin diodes and LEDs are matched **by function**, not by number: the EasyEDA symbol says which pad is cathode and which is anode "
  "(pad 1 is the anode on the KENTO / BrtLed LEDs and the cathode on the NationStar LED).")
w("4. Where the check failed, the script searched the angle (0 / 90 / 180 / 270°) and shift that fit, and that angle became a per-part rule. "
  "No part needed a position offset above 0.1 mm.\n")
w("JLCPCB's engineers review placements too, but the preview on the order page shows exactly what this check computes: "
  "look at the parts of section 3 there before paying (`order_settings.md` step 9).\n")

w("## 3. Rotation table per part class\n")
w("Correction = degrees added to the KiCad angle. \"Database\" = rule of `cpl_rotations_db.csv` that matched the footprint name; "
  "\"Applied\" = what is in `cpl.csv`.\n")
cur = None
for (ci, fp, lcsc), g in sorted(groups.items()):
    if ci != cur:
        cur = ci
        title, _, what = CLASSES[ci]
        w(f"\n### {title}\n\nCompared: {what}.\n")
        w("| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |")
        w("|---|---|---|---|---|---|---|---|---|---|")
    x = g[0]
    sides = " + ".join(sorted({y["layer"] for y in g}))
    db = f"{x['rule']} → {dbrule.get(x['rule'], '')}°" if x["rule"] and x["rule"] in dbrule else "none"
    if lcsc in over:
        dbm = [k for k in dbrule if __import__("re").search(k, fp)]
        best = max(dbm, key=lambda k: len(__import__("re").search(k, fp).group(0))) if dbm else None
        db = f"`{best}` → {dbrule[best]}°" if best else "none"
        applied = f"**{over[lcsc]}° (per-part rule)**"
    else:
        db = f"`{x['rule']}` → {dbrule[x['rule']]}°" if x["rule"] in dbrule else "none"
        applied = f"{int(x['corr']) % 360}°"
    st = {"OK": "verified", "FAIL": "**FAILED**",
          "NO_EE_DATA": "no library drawing exists (note 1)" if lcsc == "C4991596" else "library drawing not downloaded"}[x["status"]]
    err = "–" if x["status"] == "NO_EE_DATA" else f"{max(y['err'] for y in g):.2f} mm"
    mpn = stock.get(lcsc, {}).get("MPN", "")
    w(f"| {fp} | {lcsc} | {mpn} | {len(g)} | {sides} | {x['ee'] or '–'} | {db} | {applied} | {err} | {st} |")

w("\n## 4. Notes\n")
notes = (SRC / "rotation_notes.md").read_text(encoding="utf-8") if (SRC / "rotation_notes.md").exists() else ""
w(notes)
(ROOT / "jlcpcb/rotation_check.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("wrote jlcpcb/rotation_check.md", n_ok, n_fail, n_no)
