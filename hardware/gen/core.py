#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - design container and small description language (see kisch.py)."""
import copy
import json
from collections import defaultdict
from pathlib import Path

import parts
from kisch import Block, Libs, Part, Q, Sheet, box_symbol, dump, kid, kids, uid

HERE = Path(__file__).resolve().parent
HW = HERE.parent


class Design:
    project = "bass-interface"
    date = "2026-11-12"
    rev = "prototype v1"
    changed = "2026-11-18"

    def __init__(self):
        self.libs = Libs({"bassface_ee": HW / "lib/bassface_ee.kicad_sym"})
        self.root_uuid = uid("root")
        self.sheets = []
        self.custom, self.custom_pins = {}, {}
        self.power_custom = []
        self.netlist = defaultdict(list)     # net -> [(ref, pin)]
        self.nc = []
        self.bom = {}                        # ref -> dict
        self.counters = defaultdict(int)
        self._sheets_of = None

    # ---- custom symbols
    def add_custom(self, lib_id, sym):
        name = lib_id.split(":", 1)[1]
        sym = copy.deepcopy(sym)
        old = str(sym[1]).split(":")[-1]
        sym[1] = Q(lib_id)
        for sub in kids(sym, "symbol"):
            sub[1] = Q(name + str(sub[1])[len(old):])
        for p in kids(sym, "property"):
            if p[1] == "Value":
                p[2] = Q(name.replace("PWR_", ""))
        self.custom[lib_id] = sym
        pins = []
        import re
        for sub in kids(sym, "symbol"):
            m = re.match(r".*_(\d+)_(\d+)$", sub[1])
            for p in kids(sub, "pin"):
                at = kid(p, "at")
                pins.append(dict(unit=int(m.group(1)), type=p[1], x=float(at[1]), y=float(at[2]), a=int(float(at[3])),
                                 name=str(kid(p, "name")[1]), num=str(kid(p, "number")[1]), hide=False))
        self.custom_pins[lib_id] = pins
        return sym

    def clone(self, src, lib_id, pinmap=None):
        flat = copy.deepcopy(self.libs.get(src)[0])
        if pinmap:
            for sub in kids(flat, "symbol"):
                for p in kids(sub, "pin"):
                    nm = str(kid(p, "name")[1])
                    if nm in pinmap:
                        kid(p, "number")[1] = Q(pinmap[nm])
        return self.add_custom(lib_id, flat)

    def dual_pot(self):
        """two-unit potentiometer symbol built from Device:R_Potentiometer (unit A pins 1-3, unit B pins 4-6)"""
        flat = copy.deepcopy(self.libs.get("Device:R_Potentiometer")[0])
        subs = kids(flat, "symbol")
        pins = [x for x in subs if kids(x, "pin")][0]
        unit2 = copy.deepcopy(pins)
        unit2[1] = Q("R_Potentiometer_2_1")
        for p in kids(unit2, "pin"):
            n = kid(p, "number"); n[1] = Q(str(int(n[1]) + 3))
            kid(p, "name")[1] = Q(str(int(kid(p, "name")[1]) + 3))
        idx = flat.index(pins)
        flat.insert(idx + 1, unit2)
        return self.add_custom("bassface:R_Potentiometer_Dual_x2", flat)

    def power_symbol(self, net):
        self.clone("power:+3V3", "bassface:PWR_" + net)
        self.power_custom.append(net)

    # ---- sheets
    def sheet(self, name, title, board):
        s = Sheet(self, name, title, f"{name}.kicad_sch", len(self.sheets) + 1)
        s.board = board
        self.sheets.append(s)
        return s

    def is_global(self, net):
        if self._sheets_of is None:
            so = defaultdict(set)
            for s in self.sheets:
                for b in s.blocks:
                    for p in b.parts:
                        if p != "BREAK":
                            for n in p.nets.values():
                                if n:
                                    so[n].add(s.name)
            self._sheets_of = so
        return len(self._sheets_of[net]) > 1

    def note_pin(self, sheet, part, pin, net):
        if part.ref.startswith("#"):
            return
        if net is None:
            self.nc.append((part.ref, pin["num"]))
        else:
            self.netlist[net].append((part.ref, pin["num"]))

    def ref(self, sheet, prefix):
        self.counters[(sheet.number, prefix)] += 1
        n = self.counters[(sheet.number, prefix)]
        return f"{prefix}{sheet.number}{n:02d}"

    # ---- output
    def write(self):
        files = {}
        for s in self.sheets:
            files[s.filename] = s.render()
        # root sheet
        items = []
        x, y = 30.0, 40.0
        for i, s in enumerate(self.sheets):
            sx, sy = x + (i % 4) * 90, y + (i // 4) * 60
            f = ["font", ["size", "1.27", "1.27"]]
            items.append(["sheet", ["at", f"{sx}", f"{sy}"], ["size", "75", "30"], ["exclude_from_sim", "no"], ["in_bom", "yes"],
                          ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
                          ["stroke", ["width", "0.1524"], ["type", "solid"]], ["fill", ["color", "0", "0", "0", "0.0000"]],
                          ["uuid", Q(s.sym_uuid)],
                          ["property", Q("Sheetname"), Q(s.name), ["at", f"{sx}", f"{sy - 0.7}", "0"], ["effects", f, ["justify", "left", "bottom"]]],
                          ["property", Q("Sheetfile"), Q(s.filename), ["at", f"{sx}", f"{sy + 30.6}", "0"], ["effects", f, ["justify", "left", "top"]]],
                          ["instances", ["project", Q(self.project), ["path", Q("/" + self.root_uuid), ["page", Q(str(i + 2))]]]]])
            import textwrap
            items.append(["text", Q("\n".join(textwrap.wrap(s.title, 36)) + f"\n[{s.board} board]"), ["exclude_from_sim", "no"], ["at", f"{sx + 2}", f"{sy + 4}", "0"],
                          ["effects", f, ["justify", "left", "top"]], ["uuid", Q(uid("roottext", s.name))]])
        note = ("bass-(inter)face - prototype v1 - 2026-11-12\n\n"
                "Hierarchy: one sheet per function.  Nets that cross sheets are global labels; supply rails are power symbols\n"
                "(+5V, +3V3, +3V3A, +10V, -10V, GND).  CHASSIS is a separate net, joined to GND only at R701/R702 (rear edge).\n"
                "Main board and front board are two sections of one PCB; they meet only in the 24-pin FFC between J301 (front) and J302 (main).\n"
                "Nets on the front board carry the prefix F_ ; front-board rails are +10V_F, -10V_F, +5V_F.\n"
                "Component values are justified in docs/04_schematic_notes.md.  Source of this schematic: hardware/gen/design.py.")
        items.append(["text", Q(note), ["exclude_from_sim", "no"], ["at", "30", "170", "0"],
                      ["effects", ["font", ["size", "2", "2"]], ["justify", "left", "top"]], ["uuid", Q(uid("rootnote"))]])
        tb = ["title_block", ["title", Q("bass-(inter)face - top level")], ["date", Q(self.date)], ["rev", Q(self.rev)],
              ["company", Q("bass-(inter)face")], ["comment", "1", Q("prototype v1")],
              ["comment", "4", Q(f"Design date {self.date}; values last changed {self.changed}")]]
        root = ["kicad_sch", ["version", "20250114"], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
                ["uuid", Q(self.root_uuid)], ["paper", Q("A3")], tb, ["lib_symbols"]] + items + \
               [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
        files[f"{self.project}.kicad_sch"] = dump(root) + "\n"
        for fn, txt in files.items():
            (HW / fn).write_text(txt, encoding="utf-8")
        # project library with the custom symbols
        lib = ["kicad_symbol_lib", ["version", "20241209"], ["generator", Q("bassface_gen")], ["generator_version", Q("9.0")]]
        for lib_id, sym in sorted(self.custom.items()):
            s2 = copy.deepcopy(sym)
            s2[1] = Q(lib_id.split(":", 1)[1])
            lib.append(s2)
        (HW / "lib/bassface.kicad_sym").write_text(dump(lib) + "\n", encoding="utf-8")
        (HERE / "netlist_intended.json").write_text(json.dumps(
            {"nets": {k: sorted(v) for k, v in sorted(self.netlist.items())}, "nc": sorted(self.nc), "bom": self.bom}, indent=1))


# ------------------------------------------------------------------------------------------ description helpers
class B:
    """wrapper around a kisch.Block with component helpers"""

    def __init__(self, sheet, title, note=""):
        self.s, self.d = sheet, sheet.d
        self.b = sheet.block(title, note)

    def br(self):
        self.b.parts.append("BREAK")

    def _add(self, lib_id, prefix, info, nets, unit=1, ref=None, extra=None, dnp=False, bom=True):
        ref = ref or self.d.ref(self.s, prefix)
        fields = {"Footprint": info["Footprint"], "LCSC": info["LCSC"], "MPN": info["MPN"],
                  "Manufacturer": info["Manufacturer"], "JLC_Library": info["JLC_Library"], "Board": self.s.board}
        if extra:
            fields.update(extra)
        self.b.add(Part(lib_id, ref, info["Value"], {str(k): v for k, v in nets.items()}, fields, unit, dnp))
        if bom:
            self.d.bom[ref] = dict(value=info["Value"], footprint=info["Footprint"], lcsc=info["LCSC"], mpn=info["MPN"],
                                   mfr=info["Manufacturer"], lib=info["JLC_Library"], board=self.s.board, sheet=self.s.name)
        return ref

    def R(self, val, a, b):
        return self._add("Device:R", "R", parts.R(val), {1: a, 2: b})

    def C(self, key, a, b):
        return self._add("Device:C", "C", parts.P(key), {1: a, 2: b})

    def CP(self, key, plus, minus):
        return self._add("Device:C_Polarized", "C", parts.P(key), {1: plus, 2: minus})

    def L(self, key, a, b):
        return self._add("Device:L" if key.startswith("L") else "Device:FerriteBead", "L" if key.startswith("L") else "FB", parts.P(key), {1: a, 2: b})

    def D(self, key, a, k):
        sym = {"B5819W": "Device:D_Schottky", "SS14": "Device:D_Schottky", "BZT52C5V1": "Device:D_Zener"}.get(key, "Device:D")
        return self._add(sym, "D", parts.P(key), {1: k, 2: a})

    def LED(self, key, a, k):
        return self._add("Device:LED", "D", parts.P(key), {1: k, 2: a})

    def NPN(self, key, b, c, e):
        return self._add("Transistor_BJT:MMBT3904" if key == "MMBT3904" else "Transistor_BJT:BC817", "Q", parts.P(key), {1: b, 2: e, 3: c})

    def CBD(self, a, k):
        """MMBT3904 used as its collector-base diode: base+emitter = anode, collector = cathode"""
        return self.NPN("MMBT3904", a, k, a)

    def NMOS(self, g, d, s):
        return self._add("Transistor_FET:2N7002", "Q", parts.P("2N7002"), {1: g, 2: s, 3: d})

    def PMOS(self, g, d, s):
        return self._add("Transistor_FET:AO3401A", "Q", parts.P("AO3401A"), {1: g, 2: s, 3: d})

    def JFET(self, g, d, s):
        return self._add("Transistor_FET:MMBFJ113", "Q", parts.P("MMBFJ113"), {1: d, 2: s, 3: g})

    def REF431(self, k, r, a):
        return self._add("bassface:CJ431", "U", parts.P("CJ431"), {1: r, 2: k, 3: a})

    def U(self, lib_id, key, nets, unit=1, ref=None, prefix="U", bom=True):
        return self._add(lib_id, prefix, parts.P(key), nets, unit=unit, ref=ref, bom=bom)

    def dual(self, key, a, b, vp, vn, lib=None):
        """dual op-amp / comparator: a, b = (plus, minus, out); returns ref"""
        lib = lib or {"OPA1678": "Amplifier_Operational:OPA1678", "OPA1692": "Amplifier_Operational:OPA1692xD",
                      "LM393": "Comparator:LM393"}[key]
        ref = self.U(lib, key, {3: a[0], 2: a[1], 1: a[2]}, unit=1)
        self.U(lib, key, {5: b[0], 6: b[1], 7: b[2]}, unit=2, ref=ref, bom=False)
        self.U(lib, key, {8: vp, 4: vn}, unit=3, ref=ref, bom=False)
        return ref

    def TP(self, net, name):
        info = dict(Value=name, Footprint="TestPoint:TestPoint_Pad_D1.5mm", LCSC="n/a (bare test pad)", MPN="", Manufacturer="", JLC_Library="")
        return self._add("Connector:TestPoint", "TP", info, {1: net}, bom=False)

    def FLAG(self, net):
        self.d.counters["flag"] += 1
        self.b.add(Part("power:PWR_FLAG", f"#FLG{self.d.counters['flag']:03d}", "PWR_FLAG", {"1": net}, {}, 1))
