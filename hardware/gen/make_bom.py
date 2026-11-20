#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - schematic BOM (grouped) and parts-availability snapshot from the design description."""
import csv, json, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
nl = json.loads((HERE / "netlist_intended.json").read_text())
db = json.loads((HERE / "parts_db.json").read_text())
groups = collections.OrderedDict()
for ref, p in sorted(nl["bom"].items(), key=lambda kv: (kv[1]["lcsc"], kv[0])):
    groups.setdefault(p["lcsc"], dict(p, refs=[]))["refs"].append(ref)
rows = []
for code, g in groups.items():
    info = db.get(code, {})
    rows.append(dict(LCSC=code, mpn=info.get("mpn", g["mpn"]), manufacturer=info.get("manufacturer", ""), value=g["value"],
                     footprint=g["footprint"], library=info.get("library", ""), stock=info.get("stock", ""),
                     unit_price_usd=info.get("unit_price_usd", ""), qty_per_board=len(g["refs"]),
                     checked=info.get("checked", ""), designators=" ".join(sorted(g["refs"]))))
rows.sort(key=lambda r: ({"Extended": 0, "Preferred Extended": 1, "Basic": 2}.get(r["library"], 3), r["value"]))
with open(ROOT / "hardware/bom_schematic.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(ROOT / "docs/02_parts_availability.csv", "w", newline="") as f:
    keys = ["LCSC", "mpn", "manufacturer", "package", "library", "stock", "unit_price_usd", "qty_per_board", "checked"]
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
    for r in rows:
        w.writerow({**{k: r.get(k, "") for k in keys}, "package": db.get(r["LCSC"], {}).get("package", "")})
c = collections.Counter(r["library"] for r in rows)
n = collections.Counter()
for r in rows: n[r["library"]] += r["qty_per_board"]
cost = sum(float(r["unit_price_usd"] or 0) * r["qty_per_board"] for r in rows)
print("unique part types:", dict(c), " placements:", dict(n), " total", sum(n.values()), f" parts cost per board {cost:.2f} USD")
thin = [(r["mpn"], r["stock"], r["qty_per_board"]) for r in rows if (r["stock"] or 0) < 50 * r["qty_per_board"]]
print("thin stock (< 50 boards):", thin)
