"""Traceability guard (review M1): every designator-like name in the validation decks and in mc_components.csv must
exist in the schematic hardware/bass-interface.kicad_sch with a matching value or part.

Designator-like = an element name that is a schematic reference, optionally with the SPICE type prefix M (MOSFET)
or X (sub-circuit) and a section letter (XU101A = U101 section A, MQ401 = Q401).  Everything else (Rgen, Rload_hp,
Rlump_R404_R405, Cdec_8v2, Bconv ...) is a set-up, lump or model element and is not checked against the board.
Token names: R/C/RV designators (value checked), 'U101A.vos'-style parameters (part checked), 'lump.R415_R418'
(both ends checked), 'model.*', 'load.*', 'vbus.*' (not board parts).
"""
from __future__ import annotations

import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from .core import ROOT, Unit, spice_num

SCHEMATIC = ROOT / "hardware/bass-interface.kicad_sch"
DESIG = re.compile(r"^(?:M|X)?((?:RV|R|C|Q|D|U)\d{3})([A-D])?$")
TOKEN_DESIG = re.compile(r"^((?:RV|R|C)\d{3})([AB])?$")
PARAM_DESIG = re.compile(r"^((?:U|Q|D|R|C)\d{3})([A-D])?\.\w+$")
LUMP = re.compile(r"^lump\.((?:R|C)\d{3})_((?:R|C)\d{3})$")
MODEL_PART = {"MMBT3904": "MMBT3904", "SS8550": "SS8550", "AO3400A": "AO3400A", "D1N4148": "1N4148",
              "DBAV99": "BAV99", "OPAMP": "OPA1679", "NJM4556": "NJM4556", "TL072": "TL072", "COMPS": "LM393",
              "COMP": "LM393", "REF431": "CJ431", "DSCH": "B5819"}
_MULT = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "R": 1.0}


def part_value(text: str) -> float | None:
    """Schematic value -> number: '680R', '2.2k', '1M' (mega), '100n 63V film', '2u2 16V X5R', '4k7'."""
    w = text.strip().split()[0] if text.strip() else ""
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?([pnuµmkKMGR])?(\d+)?(?:[A-Za-z]*)", w)
    if not m:
        return None
    whole, frac, mult, rkm = m.groups()
    digits = f"{whole}.{frac or rkm or '0'}"
    return float(digits) * _MULT.get(mult or "", 1.0)


def schematic_parts(cache: Path | None = None) -> dict[str, str]:
    """{reference: value} from a kicad-cli netlist export of the schematic (cached as XML in `cache`)."""
    if cache is not None and cache.is_file() and cache.stat().st_mtime >= SCHEMATIC.stat().st_mtime:
        xml = cache
    else:
        tmpdir = Path(tempfile.mkdtemp(prefix="nl_", dir=cache.parent if cache else None))
        xml = tmpdir / "bass-interface.xml"
        r = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml),
                            str(SCHEMATIC)], capture_output=True, text=True, timeout=300)
        if r.returncode != 0 or not xml.is_file():
            raise RuntimeError(f"kicad-cli netlist export failed: {r.stderr.strip()[-300:]}")
        if cache is not None:
            cache.write_bytes(xml.read_bytes())
    root = ET.parse(xml).getroot()
    return {c.get("ref"): (c.findtext("value") or "") for c in root.iter("comp")}


def _value_ok(ref: str, nominal: float, parts: dict, section: str | None) -> str | None:
    val = parts[ref]
    if ref.startswith("RV"):
        m = re.match(r"(?:(\d)x)?(\S+)", val)
        n = int(m.group(1) or 1)
        gang = part_value(m.group(2))
        ok = gang is not None and any(abs(nominal - k * gang) <= 0.02 * k * gang for k in range(1, n + 1))
        return None if ok else f"{ref}{section or ''}: deck {nominal:g}, schematic '{val}'"
    pv = part_value(val)
    if pv is None or abs(nominal - pv) > 0.02 * pv:
        return f"{ref}: deck {nominal:g}, schematic '{val}'"
    return None


def check_netlist(text: str, parts: dict, deck: str) -> list[str]:
    """Problems with the designator-like element names of one rendered deck."""
    errs = []
    body = text.split("\n.control", 1)[0]
    for line in body.splitlines():
        s = line.strip()
        if not s or s[0] in "*.+":
            continue
        f = s.split()
        m = DESIG.match(f[0])
        if not m:
            continue
        ref, section = m.group(1), m.group(2)
        if ref not in parts:
            errs.append(f"{deck}: element {f[0]}: {ref} is not in the schematic")
            continue
        kind = f[0][0]
        if kind in "RC" and not ref.startswith("RV"):
            try:
                e = _value_ok(ref, spice_num(f[3]), parts, section)
            except ValueError:
                e = f"{ref}: value '{f[3]}' not numeric"
            if e:
                errs.append(f"{deck}: element {f[0]}: {e}")
        else:
            model = {"Q": f[4] if len(f) > 4 else "", "M": f[4] if len(f) > 4 else "", "D": f[3] if len(f) > 3 else "",
                     "X": next((x for x in reversed(f[1:]) if "=" not in x), "")}.get(kind, "")
            key = model.upper()
            key = key[:-2] if key.endswith("LO") else key          # low-threshold / minimum-gain corner models
            want = MODEL_PART.get(key)
            if want is None or want.upper() not in parts[ref].upper():
                errs.append(f"{deck}: element {f[0]} uses model '{model}', schematic {ref} is '{parts[ref]}'")
    return errs


def check_names(names_nominals: dict[str, float | None], parts: dict, where: str) -> list[str]:
    """Problems with token / parameter names (Unit.nominals or mc_components.csv columns)."""
    errs = []
    for name, nominal in names_nominals.items():
        m = TOKEN_DESIG.match(name)
        if m:
            ref, sec = m.group(1), m.group(2)
            if ref not in parts:
                errs.append(f"{where}: {name}: {ref} is not in the schematic")
            elif nominal is not None:
                e = _value_ok(ref, nominal, parts, sec)
                if e:
                    errs.append(f"{where}: {name}: {e}")
            continue
        m = PARAM_DESIG.match(name)
        if m:
            if m.group(1) not in parts:
                errs.append(f"{where}: {name}: {m.group(1)} is not in the schematic")
            continue
        m = LUMP.match(name)
        if m:
            for ref in m.groups():
                if ref not in parts:
                    errs.append(f"{where}: {name}: {ref} is not in the schematic")
            continue
        if not re.match(r"^(model|load|vbus)\.", name) and re.search(r"(?:^|[^A-Za-z])(?:R|C|U|Q|D)\d{3}", name):
            errs.append(f"{where}: {name}: designator-like name that is neither a part nor a lump")
    return errs


def all_decks(unit: Unit) -> dict[str, str]:
    """Every deck run_all.py generates, rendered for one unit (one Unit instance: a name reused with another
    nominal value raises core.NameClash)."""
    from . import decks
    s = decks.Setup()
    out = {"ac": decks.chain(unit, s, "gen", True, decks.ac_control()),
           "noise": decks.chain(unit, s, "plug", True, decks.noise_control()),
           "thd": decks.chain(unit, s, "gen", False, decks.tran_control(1000.0)),
           "hp": decks.hp_deck(unit, s, 1.0, 31.25, 32, False),
           "dc": decks.dc_deck(unit, s),
           "pop": decks.pop_deck(unit, s, True)}
    for case in decks.SUPPLY_CASES:
        out[f"supply-{case[0]}"] = decks.supply_deck(unit, case, case[0] == "idle-5v0")
    return out
