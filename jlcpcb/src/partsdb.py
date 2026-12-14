#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — lookup in the kicad-jlcpcb-tools parts database.

The database is the file the plugin itself downloads (parts-fts5.db, split zip on
https://bouni.github.io/kicad-jlcpcb-tools/, rebuilt daily by the plugin's GitHub workflow).
It is 5.4 GB and therefore kept outside git in out/jlcpcb_partsdb/ (README.md says how to fetch it).
Columns: LCSC Part, First Category, Second Category, MFR.Part, Package, Solder Joint, Manufacturer,
Library Type, Description, Datasheet, Price, Stock.

Usage: .venv/bin/python jlcpcb/src/partsdb.py C2500 C2040 ...      (exact part numbers)
       .venv/bin/python jlcpcb/src/partsdb.py --search "78L05 SOT-89"   (full-text, all words)
"""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "out" / "jlcpcb_partsdb" / "parts-fts5.db"
COLS = ["LCSC Part", "First Category", "Second Category", "MFR.Part", "Package", "Solder Joint", "Manufacturer",
        "Library Type", "Description", "Datasheet", "Price", "Stock"]


def connect():
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def meta(con=None):
    con = con or connect()
    return dict(zip(["filename", "size", "partcount", "date", "last_update"], con.execute("select * from meta").fetchone()))


def get(codes, con=None):
    """exact lookup; returns {code: row dict}"""
    con = con or connect()
    out = {}
    for code in codes:
        q = 'select * from parts where parts match ?'
        for row in con.execute(q, (f'"LCSC Part" : "{code}"',)):
            if row[0] == code:
                out[code] = dict(zip(COLS, row))
    return out


def search(words, con=None, limit=400):
    con = con or connect()
    q = " AND ".join(f'"{w}"' for w in words.split())
    return [dict(zip(COLS, r)) for r in con.execute("select * from parts where parts match ? limit ?", (q, limit))]


def price_at(price, qty):
    """'1-9:0.01,10-99:0.008,100-:0.005' -> unit price in USD at qty (lowest tier if qty is below it)"""
    best = None
    for tier in (price or "").split(","):
        if ":" not in tier:
            continue
        rng, p = tier.split(":")
        lo = int(rng.split("-")[0] or 0)
        if best is None or qty >= lo:
            best = float(p)
    return best


if __name__ == "__main__":
    con = connect()
    print(meta(con))
    if sys.argv[1] == "--search":
        rows = search(" ".join(sys.argv[2:]), con)
    else:
        rows = list(get(sys.argv[1:], con).values())
    for r in rows:
        print(" | ".join(str(r[c]) for c in ("LCSC Part", "MFR.Part", "Package", "Manufacturer", "Library Type", "Stock", "Price", "Solder Joint")), "|", r["Description"][:90])
