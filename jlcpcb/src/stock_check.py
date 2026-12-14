#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 (cost-first revision) — stock, library type and price of every
line of jlcpcb/bom.csv (parts JLCPCB assembles) and of the loose, hand-soldered parts.

Source: the parts database of kicad-jlcpcb-tools (partsdb.py; the file the plugin downloads from
its public location, build date in the output). No vendor endpoint is queried.

Writes
  jlcpcb/stock_check.csv    one row per BOM line: what the phase check reads
  jlcpcb/loose_parts.csv    the LCSC order list: through-hole parts of the main board and the parts
                            of the front panel PCB, all soldered by hand (no feeder fee, no assembly fee)
  jlcpcb/src/stock_summary.json   totals for cost_estimate.py

What the database does not hold, and how it is filled in (all marked as estimates in the files):
  * JLCPCB's "Preferred Extended" flag: taken from docs/02_parts_availability.csv (library snapshot
    of 2026-11-18 / 20); only C25190 is concerned.
  * attrition and minimum quantities: JLCPCB's figures recorded on 2026-11-20 for the same package
    class (git show premium-v1:jlcpcb/stock_check.csv), table ATTRITION below.
  * LCSC's own warehouse stock and minimum order quantities of the loose parts: the JLCPCB assembly
    library stock is used as the indicator; the LCSC cart shows the binding figures.

Loose parts are ordered under the LCSC number of src/bom_substitutions.csv where the schematic BOM
(hardware/bom_schematic.csv, not written here) still names an older part (J902: DECISIONS.md C-J14).

Usage: .venv/bin/python jlcpcb/src/stock_check.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
import partsdb  # noqa: E402

BOARDS = 5

# (attrition pieces, minimum pieces) per order, by JLCPCB package label and library type
ATTRITION = {
    ("0603", "Basic"): (10, 20), ("0603", "Extended"): (10, 20),
    ("0805", "Basic"): (10, 20),
    ("1206", "Basic"): (4, 5), ("1206", "Extended"): (2, 5),
    ("SOD-123", "Basic"): (10, 20),
    ("SOT-23", "Basic"): (5, 10), ("SOT-23-3L", "Basic"): (5, 10),
    ("SOT-23-6L", "Extended"): (2, 5), ("SOT-89-3", "Basic"): (2, 5),
    ("SMD,4x4mm", "Extended"): (4, 5), ("SMD3225-4P", "Basic"): (2, 5),
    ("SOIC-8", "Basic"): (1, 0), ("SO-8", "Basic"): (1, 0),
    ("VSSOP-8-0.65mm", "Extended"): (0, 2), ("SMD", "Extended"): (0, 2),
}  # every other package (SOIC, TSSOP, QFN, SOP-8 Extended): (0, 0)

# spare pieces ordered with the loose parts (cheap parts only), and why
SPARES = {
    "C43823": (5, "electrolytic, cheap"), "C359195": (3, "electrolytic, cheap"), "C600429": (2, "film capacitor, cheap"),
    "C125106": (10, "reverse-mount LED, hand-soldered: spares"), "C284942": (5, "reverse-mount LED: spares"),
    "C125107": (5, "reverse-mount LED: spares"), "C393937": (5, "slide switch, cheap"),
    "C2838125": (1, "DIP-8, thin stock: one spare"), "C2881827": (1, "fine-pitch header: one spare"),
    "C2684726": (1, "fine-pitch socket, hand-soldered: one spare"),
}
LOOSE_NOTE = {
    "C470474": "Alps lists the part as discontinued (distributor index: last-time buy 2025-10-31); stock on hand is enough for this build. No electrical drop-in exists, see order_settings.md section 9",
    "C470470": "no centre detent (distributor description 'without detent'); not in Alps' current list (RS: discontinued); stock on hand is enough for this build",
    "C2838125": "thin stock; plan B: NJM4556AD from a franchised distributor, see cost_estimate.md section 7",
    "C368502": "Neutrik NMJ6HCD2; second source: any franchised Neutrik distributor",
}


def substitutions():
    """{schematic LCSC: (order LCSC, order comment, decision)} from src/bom_substitutions.csv"""
    with open(SRC / "bom_substitutions.csv", newline="", encoding="utf-8") as fh:
        return {r["Board LCSC"]: (r["Order LCSC"], r["Order comment"], r["Decision"])
                for r in csv.DictReader(x for x in fh if not x.startswith("#"))}


def preferred_flags():
    out = set()
    p = ROOT / "docs" / "02_parts_availability.csv"
    if p.is_file():
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if "preferred" in (r.get("library") or "").lower():
                out.add(r["LCSC"])
    return out


def main():
    con = partsdb.connect()
    meta = partsdb.meta(con)
    dbdate = meta["date"]
    src = f"kicad-jlcpcb-tools parts database, build {meta['last_update'][:16]} UTC"
    pref = preferred_flags()

    # ---- assembled parts -------------------------------------------------------------------
    bom = list(csv.DictReader(open(ROOT / "jlcpcb/bom.csv", encoding="utf-8")))
    db = partsdb.get([b["LCSC"] for b in bom], con)
    rows, tot = [], 0.0
    for b in bom:
        code, refs = b["LCSC"], b["Designator"].split(",")
        d = db.get(code)
        if d is None:
            rows.append({"LCSC": code, "MPN": "NOT IN DATABASE", "qty_needed": len(refs) * BOARDS, "stock": 0,
                         "library_type": "not found", "status": "NOT FOUND", "checked_at": dbdate,
                         "designators": " ".join(refs)})
            continue
        lib = d["Library Type"]
        att, least = ATTRITION.get((d["Package"], lib), (0, 0))
        need = max(len(refs) * BOARDS + att, least)
        if lib == "Extended" and code in pref:
            lib = "Preferred Extended"
        stock = int(d["Stock"])
        unit = partsdb.price_at(d["Price"], need)
        tot += unit * need
        rows.append({
            "LCSC": code, "MPN": d["MFR.Part"], "manufacturer": d["Manufacturer"], "comment": b["Comment"],
            "package": d["Package"], "library_type": lib, "assembly": "SMT, JLCPCB Economic PCBA, top side",
            "qty_per_board": len(refs), "attrition_est": att, "min_qty_est": least, "qty_needed": need,
            "stock": stock, "unit_price_usd": unit, "ext_price_usd": round(unit * need, 4),
            "status": "OK" if stock >= 20 * need else ("OK - thin stock" if stock >= need else "SHORT"),
            "checked_at": dbdate, "source": src + ("; Preferred flag from the library snapshot of 2026-11-18 (docs/02_parts_availability.csv), not in the database" if lib.startswith("Preferred") else ""),
            "designators": " ".join(refs),
        })
    order = {"Extended": 0, "Preferred Extended": 1, "Basic": 2}
    rows.sort(key=lambda r: (order.get(r["library_type"], 9), -float(r.get("ext_price_usd") or 0)))
    cols = ["LCSC", "MPN", "manufacturer", "comment", "package", "library_type", "assembly", "qty_per_board",
            "attrition_est", "min_qty_est", "qty_needed", "stock", "unit_price_usd", "ext_price_usd", "status",
            "checked_at", "source", "designators"]
    with open(ROOT / "jlcpcb/stock_check.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # ---- loose parts ------------------------------------------------------------------------
    loose_in = [r for r in csv.DictReader(open(ROOT / "hardware/bom_schematic.csv", encoding="utf-8"))
                if "hand-soldered" in r["assembly"]]
    subs = substitutions()
    for r in loose_in:
        if r["LCSC"] in subs:
            new, comment, dec = subs[r["LCSC"]]
            r["sub_note"] = f"ordered as {new} instead of schematic {r['LCSC']} ({dec})"
            r["LCSC"], r["value"] = new, comment
    ldb = partsdb.get([r["LCSC"] for r in loose_in], con)
    lrows, ltot = [], 0.0
    for r in loose_in:
        code = r["LCSC"]
        d = ldb[code]
        n = int(r["qty_per_unit"])
        spare, why = SPARES.get(code, (0, ""))
        qty = n * BOARDS + spare
        unit = partsdb.price_at(d["Price"], qty)
        stock = int(d["Stock"])
        ltot += unit * qty
        lrows.append({
            "LCSC": code, "MPN": d["MFR.Part"], "manufacturer": d["Manufacturer"], "value": r["value"],
            "where": "front panel PCB" if "front panel" in r["assembly"] else "main board",
            "assembly": "hand-soldered by the user (bought loose from LCSC)",
            "qty_per_unit": n, "spares": spare, "qty_to_order": qty,
            "stock_jlcpcb_library": stock, "unit_price_usd_est": unit, "ext_price_usd_est": round(unit * qty, 3),
            "status": "OK" if stock >= 20 * qty else ("OK - thin stock" if stock >= qty else "SHORT"),
            "note": "; ".join(x for x in (LOOSE_NOTE.get(code, ""), r.get("sub_note", ""), why) if x),
            "checked_at": dbdate,
            "source": src + " (JLCPCB library stock and price as indicator: LCSC's cart is binding)",
            "designators": r["designators"],
        })
    lrows.sort(key=lambda x: -x["ext_price_usd_est"])
    with open(ROOT / "jlcpcb/loose_parts.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(lrows[0].keys()))
        w.writeheader()
        w.writerows(lrows)

    def group(kind):
        g = [r for r in rows if r["library_type"] == kind]
        return {"types": len(g), "pieces": sum(r["qty_needed"] for r in g),
                "usd": round(sum(r["ext_price_usd"] for r in g), 2)}

    fitted = sum(float(r["unit_price_usd"]) * int(r["qty_per_board"]) for r in rows)
    summary = {
        "database": meta, "boards": BOARDS, "bom_lines": len(rows),
        "extended": group("Extended"), "preferred_extended": group("Preferred Extended"), "basic": group("Basic"),
        "extended_list": [(r["LCSC"], r["MPN"]) for r in rows if r["library_type"] == "Extended"],
        "smd_parts_usd_5_boards_incl_attrition": round(tot, 2),
        "smd_parts_usd_per_board_fitted": round(fitted, 3),
        "smd_placements_per_board": sum(int(r["qty_per_board"]) for r in rows),
        "loose_lines": len(lrows), "loose_usd_5_units_incl_spares": round(ltot, 2),
        "loose_usd_per_unit_fitted": round(sum(x["unit_price_usd_est"] * x["qty_per_unit"] for x in lrows), 3),
        "loose_main_usd_5": round(sum(x["ext_price_usd_est"] for x in lrows if x["where"] == "main board"), 2),
        "loose_panel_usd_5": round(sum(x["ext_price_usd_est"] for x in lrows if x["where"] != "main board"), 2),
        "not_ok": [r["LCSC"] for r in rows + lrows if not r["status"].startswith("OK")],
        "thin": [r["LCSC"] for r in rows + lrows if r["status"] == "OK - thin stock"],
    }
    json.dump(summary, open(SRC / "stock_summary.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "database"}, indent=1))


if __name__ == "__main__":
    main()
