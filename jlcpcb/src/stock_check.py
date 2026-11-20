#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — live stock / library-type check of jlcpcb/bom.csv.

Asks the public JLCPCB assembly-library endpoints (no login): the parts search used by
support/jlc_parts.py (stock, Basic / Extended, Preferred flag, price breaks, attrition
`lossNumber`, minimum `leastPatchNumber`) and the part-detail endpoint (assembly process
SMT / THT, hand-soldered or machine-placed). Writes jlcpcb/stock_check.csv.

qty_needed for 5 boards: per board side  n_side x 5 + attrition  (JLCPCB counts attrition
per side; none for hand-soldered through-hole parts), at least the part's minimum quantity.

Usage: .venv/bin/python jlcpcb/src/stock_check.py
"""
import csv
import json
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "support"))
import jlc_parts  # noqa: E402

BOARDS = 5
DETAIL = "https://cart.jlcpcb.com/shoppingCart/smtGood/getComponentDetail?componentCode="

# footprint-compatible fallbacks for parts with thin stock (checked in the same library, 2026-11-20)
FALLBACK = {
    "C2685819": "none in the JLCPCB library (TPS7A3901DSCT C2876324: stock 0). Pre-order the 5 pcs at once (Parts Manager) or buy TPS7A3901DSCR through Global Sourcing; same part, same footprint",
    "C4991596": "none in the library with the same footprint. Pre-order the 20 pcs at once, else ACJS-MHOM through Global Sourcing",
    "C2873295": "TLV9354IDR C2861201 (SOIC-14, same pin-out, 40 V rail-to-rail output, in stock) or TL064 as named in docs/04 §meter; else TLV9304IDR through Global Sourcing",
    "C2876559": "OPA1622IDRCT C2832185 (same part, small-reel order code; about 10 in stock) or OPA1622IDRCR through Global Sourcing",
    "C908283": "no on-off-on equivalent in the library (C908282 is on-on). 2MD3T1B1M2QES through Global Sourcing",
    "C470488": "RK09L12D0A1T through Global Sourcing (RK09L12D0A1W C470487 has the same footprint but its shaft / taper code differs: check the Alps table before using it)",
    "C368463": "NC3MAAH-0 C368531: check the ground-contact variant against the Neutrik drawing before use (it may lack the pin on pad G of J505); else NC3MAAH through Global Sourcing",
    "C368502": "NMJ6HCD2 through Global Sourcing",
}


def detail(code):
    req = urllib.request.Request(DETAIL + code, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return (json.load(r) or {}).get("data") or {}


def price_at(prices, qty):
    p = None
    for t in sorted(prices or [], key=lambda t: t["startNumber"]):
        if qty >= t["startNumber"]:
            p = t["productPrice"]
    return p


def main():
    bom = list(csv.DictReader(open(ROOT / "jlcpcb/bom.csv", encoding="utf-8")))
    layer = {r["Designator"]: r["Layer"] for r in csv.DictReader(open(ROOT / "jlcpcb/cpl.csv", encoding="utf-8"))}
    today = time.strftime("%Y-%m-%d")
    rows = []
    for line in bom:
        code = line["LCSC"]
        refs = line["Designator"].split(",")
        sides = Counter(layer[r] for r in refs)
        c = next((x for x in jlc_parts.search(code, 5) if x.get("componentCode") == code), None)
        d = detail(code)
        time.sleep(0.15)
        if c is None:
            rows.append({"LCSC": code, "MPN": "NOT FOUND", "stock": 0, "qty_needed": len(refs) * BOARDS,
                         "status": "NOT IN LIBRARY", "checked_at": today})
            continue
        tht = d.get("assemblyProcess") == "THT"
        loss = 0 if tht else int(c.get("lossNumber") or 0)
        least = int(c.get("leastPatchNumber") or 0)
        need = max(sum(n * BOARDS + loss for n in sides.values()), least)
        lib = {"base": "Basic", "expand": "Extended"}.get(c.get("componentLibraryType"), c.get("componentLibraryType"))
        if c.get("preferredComponentFlag") and lib == "Extended":
            lib = "Preferred Extended"
        stock = int(c.get("stockCount") or 0)
        unit = price_at(c.get("componentPrices"), need)
        if stock < need:
            status = "SHORT"
        elif stock < 10 * need or stock < 300:
            status = "OK - thin stock"
        else:
            status = "OK"
        rows.append({
            "LCSC": code, "MPN": c.get("componentModelEn"), "manufacturer": c.get("componentBrandEn"),
            "description": line["Comment"], "package": c.get("componentSpecificationEn"),
            "library_type": lib,
            "assembly": "THT, hand-soldered" if tht else "SMT",
            "qty_per_board": len(refs), "top": sides.get("top", 0), "bottom": sides.get("bottom", 0),
            "attrition_per_side": loss, "min_qty": least,
            "qty_needed": need, "stock": stock, "unit_price_usd": unit,
            "ext_price_usd": round(need * unit, 4) if unit is not None else "",
            "status": status, "fallback": FALLBACK.get(code, "") if status != "OK" or code in FALLBACK else "",
            "checked_at": today, "designators": " ".join(refs),
        })
    fields = ["LCSC", "MPN", "manufacturer", "description", "package", "library_type", "assembly", "qty_per_board",
              "top", "bottom", "attrition_per_side", "min_qty", "qty_needed", "stock", "unit_price_usd",
              "ext_price_usd", "status", "fallback", "checked_at", "designators"]
    rows.sort(key=lambda r: (r.get("status") == "OK", -(float(r.get("ext_price_usd") or 0))))
    with open(ROOT / "jlcpcb/stock_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    lib = Counter(r.get("library_type") for r in rows)
    asm = Counter((r.get("library_type"), r.get("assembly")) for r in rows)
    total = sum(float(r.get("ext_price_usd") or 0) for r in rows)
    net = sum(float(r.get("unit_price_usd") or 0) * r.get("qty_per_board", 0) * BOARDS for r in rows)
    summary = {"checked_at": today, "bom_lines": len(rows), "library_types": dict(lib),
               "by_assembly": {f"{k[0]} / {k[1]}": v for k, v in asm.items()},
               "smt_part_types": sum(1 for r in rows if r.get("assembly") == "SMT"),
               "tht_part_types": sum(1 for r in rows if r.get("assembly", "").startswith("THT")),
               "parts_cost_usd_incl_attrition": round(total, 2), "parts_cost_usd_fitted_only": round(net, 2),
               "short": [r["LCSC"] for r in rows if r["status"] not in ("OK", "OK - thin stock")],
               "thin": [f'{r["LCSC"]} {r["MPN"]} stock {r["stock"]} need {r["qty_needed"]}' for r in rows if r["status"] == "OK - thin stock"]}
    json.dump(summary, open(ROOT / "jlcpcb/src/stock_summary.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
