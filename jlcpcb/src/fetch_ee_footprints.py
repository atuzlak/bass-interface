#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — JLCPCB / EasyEDA library footprints of the BOM parts.

Uses easyeda2kicad's API client unchanged, one request per part, EE_DELAY seconds apart (default 30).
Writes jlcpcb/src/ee_footprints/<LCSC>.json: pads in mm in the EasyEDA frame (y down, origin =
footprint origin) and the symbol's pin number -> pin name map (needed for diode / LED polarity).
The server limits the request rate: the script stops at the first refused request; run it again later.
Only LCSC part numbers are sent.

Usage: .venv/bin/python jlcpcb/src/fetch_ee_footprints.py [LCSC ...]     (default: every part of jlcpcb/bom.csv)
"""
import csv, sys, json, os, time
from pathlib import Path
OUT = Path(__file__).resolve().parent / "ee_footprints"
OUT.mkdir(exist_ok=True)
ids = sys.argv[1:] or [r["LCSC"] for r in csv.DictReader(open(OUT.parents[1] / "bom.csv", encoding="utf-8"))]
from easyeda2kicad.easyeda.easyeda_api import EasyedaApi
from easyeda2kicad.easyeda.easyeda_importer import EasyedaFootprintImporter, EasyedaSymbolImporter
api=EasyedaApi()
delay=float(os.environ.get("EE_DELAY","30"))
NO_DATA={"C4991596"}  # Amphenol ACJS-MHOM: the library has no footprint drawing for it (2026-11-20)
for lid in ids:
    out=str(OUT / f"{lid}.json")
    if lid in NO_DATA: continue
    if os.path.exists(out) and not os.environ.get("EE_REFRESH"): continue
    cad=api.get_cad_data_of_component(lcsc_id=lid)
    if not cad: print(lid,"refused or no data - stopping", flush=True); break
    fp=EasyedaFootprintImporter(easyeda_cp_cad_data=cad).get_footprint()
    bx,by=fp.bbox.x, fp.bbox.y
    pads=[dict(num=str(p.number), x=(p.center_x-bx), y=(p.center_y-by), w=p.width, h=p.height, rot=p.rotation, shape=p.shape, layer=p.layer_id, hole=p.hole_radius) for p in fp.pads]
    pins={}
    try:
        sym=EasyedaSymbolImporter(easyeda_cp_cad_data=cad).get_symbol()
        for s in [sym]+list(sym.sub_symbols):
            for pin in s.pins:
                pins[str(pin.settings.spice_pin_number)]=str(pin.name.text)
    except Exception as e:
        pins={"_error":repr(e)[:100]}
    json.dump(dict(lcsc=lid,name=fp.info.name,type=fp.info.fp_type,pads=pads,pins=pins,unit="mm"), open(out,"w"))
    print(lid, fp.info.name, len(pads), pins if len(pins)<5 else len(pins), flush=True)
    time.sleep(delay)
