#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - snapshot of the JLCPCB library for every part of the design.
Usage: .venv/bin/python hardware/gen/resolve_parts.py   (needs network access to jlcpcb.com)"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / "support"))
import jlc_parts as j
import parts
import design  # noqa: fills parts.WANTED_R

db = parts.DB
db.setdefault("_r", {})
for mpn in sorted(parts.WANTED_R):
    if mpn in db["_r"] and db["_r"][mpn] in db:
        continue
    hit = None
    for c in j.search(mpn, 5):
        if c.get("componentModelEn") == mpn:
            hit = j.summary(c); break
    if not hit:
        print("NOT FOUND", mpn); continue
    db["_r"][mpn] = hit["LCSC"]; db[hit["LCSC"]] = hit
    time.sleep(0.15)
db["_r"] = {k: v for k, v in db["_r"].items() if k in parts.WANTED_R}
codes = {v[0] for v in parts.TABLE.values()} | {v[0] for v in parts.R_SPECIAL.values()} | set(db["_r"].values())
for code in sorted(codes):
    s = j.lookup(code)
    if not s:
        print("NOT FOUND", code); continue
    s["checked"] = time.strftime("%Y-%m-%d")
    db[code] = s
    time.sleep(0.12)
parts.DB_PATH.write_text(json.dumps(db, indent=1, ensure_ascii=False))
for code in sorted(codes):
    s = db.get(code, {})
    if s.get("library") != "Basic" or (s.get("stock") or 0) < 500:
        print(code, s.get("mpn"), s.get("library"), s.get("stock"))
