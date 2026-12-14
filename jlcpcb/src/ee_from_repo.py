#!/usr/bin/env python3
"""EasyEDA footprints that earlier phases already downloaded with easyeda2kicad
(hardware/lib/bassface_ee.pretty, unchanged EasyEDA frame and origin) -> ee_footprints/<LCSC>.json
for rotation_check.py. Only writes a file that does not exist yet."""
import json, sys
from pathlib import Path
import pcbnew
ROOT = Path(__file__).resolve().parents[2]
lib = ROOT / "hardware/lib/bassface_ee.pretty"
out = ROOT / "jlcpcb/src/ee_footprints"
# footprint file -> LCSC parts of this board that use the same EasyEDA footprint
EXTRA = {"SW-TH_2MD1T1B1M2QES-5": ["C908283"]}
for f in sorted(lib.glob("*.kicad_mod")):
    fp = pcbnew.FootprintLoad(str(lib), f.stem)
    lcsc = [str(fp.GetFieldsText().get("LCSC Part", ""))] + EXTRA.get(f.stem, [])
    pads = [dict(num=str(p.GetNumber()), x=pcbnew.ToMM(p.GetPosition().x), y=pcbnew.ToMM(p.GetPosition().y))
            for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and str(p.GetNumber())]
    for c in lcsc:
        t = out / f"{c}.json"
        if c and not t.exists():
            json.dump(dict(lcsc=c, name=f.stem, pads=pads, pins={}, unit="mm",
                           source="hardware/lib/bassface_ee.pretty (easyeda2kicad download of an earlier phase)"), open(t, "w"))
            print("wrote", t.name, f.stem, len(pads))
