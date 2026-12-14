#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - JLCPCB assembly-library lookup (stock, Basic/Extended, price).

Why this exists: the kicad-jlcpcb-tools plugin is a wxPython GUI and its parts
database is downloaded from bouni.github.io, which the run's network sandbox
does not allow. This script asks the same public JLCPCB parts-search endpoint
the plugin itself uses (jlcpcb.com, allowed) and needs no login.

Usage:
  .venv/bin/python support/jlc_parts.py search OPA1678 NMJ6HCD2 ...
  .venv/bin/python support/jlc_parts.py csv out.csv C2040:1 C192421:6 ...   (LCSC code : qty per board)
"""
import csv
import json
import sys
import time
import urllib.request

URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"


def search(keyword, n=10):
    body = json.dumps({"keyword": keyword, "currentPage": 1, "pageSize": n}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json",
                                                           "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    return ((d.get("data") or {}).get("componentPageInfo") or {}).get("list") or []


def summary(c):
    prices = c.get("componentPrices") or []
    lib = {"base": "Basic", "expand": "Extended"}.get(c.get("componentLibraryType"), c.get("componentLibraryType"))
    if c.get("preferredComponentFlag") and lib == "Extended":
        lib = "Preferred Extended"
    return {
        "LCSC": c.get("componentCode"), "mpn": c.get("componentModelEn"), "manufacturer": c.get("componentBrandEn"),
        "package": c.get("componentSpecificationEn"), "stock": c.get("stockCount"), "library": lib,
        "unit_price_usd": prices[0].get("productPrice") if prices else None,
    }


def lookup(code):
    for c in search(code, 5):
        if c.get("componentCode") == code:
            return summary(c)
    return None


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("search", "csv"):
        print(__doc__)
        return 2
    if sys.argv[1] == "search":
        for kw in sys.argv[2:]:
            print("==", kw)
            for c in search(kw):
                print("   " + " | ".join(str(v) for v in summary(c).values()))
        return 0
    out, items = sys.argv[2], sys.argv[3:]
    rows = []
    for it in items:
        code, _, qty = it.partition(":")
        s = lookup(code) or {"LCSC": code, "mpn": "NOT FOUND", "stock": 0}
        s["qty_per_board"] = int(qty or 1)
        s["checked"] = time.strftime("%Y-%m-%d")
        rows.append(s)
        time.sleep(0.2)
    fields = ["LCSC", "mpn", "manufacturer", "package", "library", "stock", "unit_price_usd", "qty_per_board", "checked"]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})
    for r in rows:
        print(" | ".join(str(r.get(k)) for k in fields))
    return 0


if __name__ == "__main__":
    sys.exit(main())
