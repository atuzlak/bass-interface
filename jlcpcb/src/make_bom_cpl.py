#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 (cost-first revision) — JLCPCB BOM and CPL from the delivered board.

Only the parts JLCPCB assembles (SMD, Economic PCBA, top side) are written. Left out, each with
its reason in src/excluded_parts.csv: do-not-place parts (DNP attribute: X601, R629, R633),
through-hole parts (hand-soldered by the user, bought loose: jlcpcb/loose_parts.csv), and
footprints without a part (net ties, test pads, fiducials: "exclude from BOM / position files").

Runs the fabrication logic of kicad-jlcpcb-tools (tools/kicad-jlcpcb-tools, class
`Fabrication`: BOM grouping, pad-centre positions, bottom-side angle mirroring,
rotation / offset corrections) without its wxPython window. The plugin's parts
table is replaced by the `LCSC` field every footprint of the board already carries.

Corrections = the database the plugin downloads (JLCKicadTools cpl_rotations_db.csv,
copy in this folder) + per-part rules in rotation_overrides.csv (found by
rotation_check.py; a per-part rule outranks every pattern, as in the plugin).

Usage (system Python, it has KiCad's pcbnew):
    python3 jlcpcb/src/make_bom_cpl.py
The board is read from a temporary copy; hardware/ is not written to.
"""
import csv
import re
import hashlib
import importlib
import importlib.machinery
import shutil
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent
PLUGIN = ROOT / "tools" / "kicad-jlcpcb-tools"
BOARD = ROOT / "hardware" / "bass-interface.kicad_pcb"
OUT = ROOT / "jlcpcb"


def load_plugin():
    """Import the plugin's modules as a package without running its GUI registration."""
    pkg = types.ModuleType("jlcpcb_tools")
    pkg.__path__ = [str(PLUGIN)]
    pkg.__spec__ = importlib.machinery.ModuleSpec("jlcpcb_tools", None, is_package=True)
    pkg.__spec__.submodule_search_locations = [str(PLUGIN)]
    sys.modules["jlcpcb_tools"] = pkg
    fab = importlib.import_module("jlcpcb_tools.fabrication")
    cd = importlib.import_module("jlcpcb_tools.correction_data")
    store = importlib.import_module("jlcpcb_tools.store")
    return fab, cd, store


def main():
    import pcbnew

    fabmod, cd, storemod = load_plugin()
    tmp = Path(tempfile.mkdtemp(prefix="bassface_jlc_"))
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        shutil.copy(BOARD.with_suffix(ext), tmp / (BOARD.stem + ext))
    board = pcbnew.LoadBoard(str(tmp / BOARD.name))

    subs = {}
    with open(SRC / "bom_substitutions.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(r for r in fh if not r.startswith("#")):
            subs[row["Board LCSC"]] = (row["Order LCSC"], row["Order comment"])
    parts = []
    excluded = []
    for fp in board.Footprints():
        att = fp.GetAttributes()
        f = fp.GetFieldsText()
        lcsc = str(f["LCSC"]) if "LCSC" in f else ""
        no_part = bool(att & pcbnew.FP_EXCLUDE_FROM_BOM) or bool(att & pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        hand = bool(att & pcbnew.FP_THROUGH_HOLE)
        reason = ("no part (net tie / test pad / fiducial)" if no_part else
                  "DNP (do not place)" if fp.IsDNP() else
                  "through-hole, hand-soldered (loose part)" if hand else
                  "no LCSC number" if not re.fullmatch(r"C\d+", lcsc) else "")
        if reason:
            excluded.append((str(fp.GetReference()), str(fp.GetValue()), str(fp.GetFPID().GetLibItemName()), lcsc, reason))
        if hand:
            # store-level flag only: the board file is not changed
            parts.append({"reference": str(fp.GetReference()), "value": str(fp.GetValue()),
                          "footprint": str(fp.GetFPID().GetLibItemName()), "lcsc": lcsc,
                          "exclude_from_bom": 1, "exclude_from_pos": 1, "is_dnp": bool(fp.IsDNP())})
            continue
        value = str(fp.GetValue())
        if lcsc in subs:
            lcsc, value = subs[lcsc]
        parts.append({
            "reference": str(fp.GetReference()),
            "value": value,
            "footprint": str(fp.GetFPID().GetLibItemName()),
            "lcsc": lcsc,
            "exclude_from_bom": int(bool(att & pcbnew.FP_EXCLUDE_FROM_BOM)),
            "exclude_from_pos": int(bool(att & pcbnew.FP_EXCLUDE_FROM_POS_FILES)),
            "is_dnp": bool(fp.IsDNP()),
        })

    class Store:
        def read_all(self):
            return [dict(p) for p in parts]

        def get_part(self, ref):
            return next((dict(p) for p in parts if p["reference"] == ref), None)

        read_bom_parts = storemod.Store.read_bom_parts

    parent = types.SimpleNamespace(
        store=Store(),
        # parts without LCSC number are left out of both files (none on this board)
        settings={"gerber": {"lcsc_bom_cpl": False, "bom_manufacturer_columns": False}},
    )

    corrections = list(cd.parse_corrections_csv(
        (SRC / "cpl_rotations_db.csv").read_text(encoding="utf-8"), source="cpl_rotations_db.csv"))
    with open(SRC / "rotation_overrides.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(r for r in fh if not r.startswith("#")):
            corrections.append(cd.LcscCorrection(
                row["LCSC"], row["Rotation"], (row["Offset X"], row["Offset Y"])))
    corrections = tuple(corrections)

    fab = fabmod.Fabrication(parent, board)
    snap = fab.begin_ordinary_generation(corrections)
    fab.write_bom(snap.bom_groups)
    fab.write_cpl(snap.cpl_rows)
    paths = fab.get_artifact_paths()
    fab.end_ordinary_generation()
    shutil.copy(paths["bom_csv"], OUT / "bom.csv")
    shutil.copy(paths["cpl_csv"], OUT / "cpl.csv")

    # which rule fired for which part: input of rotation_check.py and of the rotation table
    with open(SRC / "applied_corrections.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "LCSC", "Footprint", "Layer", "KiCad rotation", "Rule", "Matched on",
                    "Correction", "Offset X", "Offset Y"])
        for fp in sorted(board.Footprints(), key=lambda x: x.GetReference()):
            p = parent.store.get_part(str(fp.GetReference()))
            if p["exclude_from_pos"] or p["is_dnp"] or not p["lcsc"]:
                continue
            m = fab._correction_for_footprint(fp, p["lcsc"])
            w.writerow([p["reference"], p["lcsc"], p["footprint"], "top" if fp.GetLayer() == 0 else "bottom",
                        fp.GetOrientation().AsDegrees(),
                        m.correction.key if m else "", m.source if m else "",
                        m.correction.rotation if m else 0,
                        m.correction.offset[0] if m else 0, m.correction.offset[1] if m else 0])
    with open(SRC / "excluded_parts.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Value", "Footprint", "LCSC", "Reason"])
        w.writerows(sorted(excluded))
    sha = hashlib.sha256(BOARD.read_bytes()).hexdigest()
    print(f"board sha256 {sha}")
    print(f"BOM lines {len(snap.bom_groups)}, CPL rows {len(snap.cpl_rows)}")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
