#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - schematic BOM (grouped by part) from the design description, with the Extended-type count.

Writes hardware/bom_schematic.csv and refreshes docs/02_parts_availability.csv.  Stock and price come from parts_db.json:
entries read from the JLCPCB assembly library by the architecture phase carry both; parts identified in the schematic phase from
public part pages carry neither (est_price_usd is an estimate) and are re-read in the JLCPCB phase (open item O11)."""
import csv, json, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
nl = json.loads((HERE / "netlist_intended.json").read_text())
db = json.loads((HERE / "parts_db.json").read_text())
groups = collections.OrderedDict()
for ref, p in sorted(nl["bom"].items(), key=lambda kv: (kv[1]["lcsc"], kv[0])):
    groups.setdefault((p["lcsc"], p["assembly"]), dict(p, refs=[]))["refs"].append(ref)
rows = []
for (code, assembly), g in groups.items():
    info = db.get(code, {})
    price = info.get("unit_price_usd")
    rows.append(dict(LCSC=code, mpn=info.get("mpn", g["mpn"]), manufacturer=info.get("manufacturer", ""), value=g["value"],
                     footprint=g["footprint"], assembly=assembly, library=info.get("library", ""), stock=info.get("stock", ""),
                     unit_price_usd=price if price is not None else "", est_price_usd=info.get("est_price_usd", ""),
                     qty_per_unit=len(g["refs"]), checked=info.get("checked", ""), source=info.get("source", "JLCPCB assembly library"),
                     designators=" ".join(sorted(g["refs"]))))
order = {"JLCPCB SMD (Economic PCBA)": 0, "hand-soldered THT": 1, "hand-soldered, front panel PCB": 2, "not fitted (DNP)": 3}
rows.sort(key=lambda r: (order.get(r["assembly"], 9), {"Extended": 0, "Preferred Extended": 1, "Basic": 2}.get(r["library"], 3), r["value"]))
with open(ROOT / "hardware/bom_schematic.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(ROOT / "docs/02_parts_availability.csv", "w", newline="") as f:
    keys = ["LCSC", "mpn", "manufacturer", "package", "library", "stock", "unit_price_usd", "qty_per_board", "checked"]
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
    for r in rows:
        if r["LCSC"].startswith("C"):
            w.writerow({"LCSC": r["LCSC"], "mpn": r["mpn"], "manufacturer": r["manufacturer"], "package": db.get(r["LCSC"], {}).get("package", ""),
                        "library": r["library"], "stock": r["stock"], "unit_price_usd": r["unit_price_usd"] or r["est_price_usd"],
                        "qty_per_board": r["qty_per_unit"], "checked": r["checked"]})
for cls in order:
    sel = [r for r in rows if r["assembly"] == cls]
    c = collections.Counter(r["library"] for r in sel)
    n = sum(r["qty_per_unit"] for r in sel)
    cost = sum(float(r["unit_price_usd"] or r["est_price_usd"] or 0) * r["qty_per_unit"] for r in sel)
    print(f"{cls:32s} {len(sel):3d} part types, {n:3d} parts, USD {cost:6.2f} per unit   library: {dict(c)}")
smd = [r for r in rows if r["assembly"] == "JLCPCB SMD (Economic PCBA)"]
ext = [r for r in smd if r["library"] == "Extended"]
print("machine-assembled Extended types:", len(ext), [f"{r['mpn']} ({r['LCSC']})" for r in ext])
print("machine-assembled Preferred Extended (no feeder fee):", [f"{r['mpn']} ({r['LCSC']})" for r in smd if r["library"] == "Preferred Extended"])
print("no price read (estimate used):", [r["LCSC"] for r in rows if r["unit_price_usd"] == "" and r["LCSC"].startswith("C")])
thin = [(r["mpn"], r["stock"], r["qty_per_unit"]) for r in rows if isinstance(r["stock"], int) and r["stock"] < 50 * r["qty_per_unit"]]
print("thin stock (< 50 units):", thin)
