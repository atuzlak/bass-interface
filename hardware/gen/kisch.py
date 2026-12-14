#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - netlist-driven KiCad schematic writer.

Why this exists (see DECISIONS.md C-049; kept from premium-v1 D-055): no existing tool creates complete KiCad 10
hierarchical schematics headless from a design description.  kicad-skip and kiutils edit
existing files, SKiDL produces netlists only.  This module only *writes files*: every symbol
is copied verbatim from the official KiCad 10 libraries (or the project library made with
easyeda2kicad), every pin gets a short wire and a net label / power symbol, and the result is
checked by KiCad itself (kicad-cli ERC + netlist export compared with the design description).
"""
import math
import re
import uuid as _uuid
from pathlib import Path

KICAD_SYM = Path("/usr/share/kicad/symbols")
NS = _uuid.UUID("6f1d7a52-0b1e-4c7e-9a57-b455fa0ce001")


def uid(*key):
    return str(_uuid.uuid5(NS, "/".join(str(k) for k in key)))


# ----------------------------------------------------------------------------- s-expressions
class Q(str):
    """a quoted string token"""


TOKEN = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


def parse(text):
    stack = [[]]
    for m in TOKEN.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            n = stack.pop()
            stack[-1].append(n)
        elif t[0] == '"':
            stack[-1].append(Q(t[1:-1].replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")))
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(node, ind=0):
    if isinstance(node, Q):
        return '"' + node.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if not isinstance(node, list):
        return str(node)
    simple = all(not isinstance(c, list) for c in node)
    if simple:
        return "(" + " ".join(dump(c) for c in node) + ")"
    out = "(" + dump(node[0])
    i = 1
    while i < len(node) and not isinstance(node[i], list):
        out += " " + dump(node[i])
        i += 1
    pad = "\t" * (ind + 1)
    for c in node[i:]:
        out += "\n" + pad + dump(c, ind + 1)
    out += "\n" + "\t" * ind + ")"
    return out


def kids(n, name):
    return [c for c in n if isinstance(c, list) and c and c[0] == name]


def kid(n, name):
    k = kids(n, name)
    return k[0] if k else None


# ----------------------------------------------------------------------------- libraries
class Libs:
    def __init__(self, project_libs):
        self.project = {k: Path(v) for k, v in project_libs.items()}
        self.trees = {}
        self.cache = {}

    def tree(self, lib):
        if lib not in self.trees:
            p = self.project.get(lib) or (KICAD_SYM / f"{lib}.kicad_sym")
            self.trees[lib] = {s[1]: s for s in kids(parse(p.read_text(encoding="utf-8")), "symbol")}
        return self.trees[lib]

    def get(self, lib_id):
        """returns (flattened symbol s-expr named lib_id, pins) ; pins: list of dict"""
        if lib_id in self.cache:
            return self.cache[lib_id]
        lib, name = lib_id.split(":", 1)
        t = self.tree(lib)
        sym = t[name]
        ext = kid(sym, "extends")
        if ext:
            base = t[ext[1]]
            if kid(base, "extends"):
                raise RuntimeError("two-level symbol inheritance is not handled: " + lib_id)
            over = {p[1]: p for p in kids(sym, "property")}
            flat, last = [], 0
            for i, c in enumerate(base):
                if i == 1:
                    flat.append(Q(lib_id))
                elif isinstance(c, list) and c[0] == "property":
                    flat.append(over.pop(c[1], c))
                    last = len(flat)
                elif isinstance(c, list) and c[0] == "symbol":
                    cc = list(c)
                    cc[1] = Q(name + cc[1][len(ext[1]):])
                    flat.append(cc)
                else:
                    flat.append(c)
            flat[last:last] = list(over.values())       # properties only the derived symbol has
        else:
            flat = [Q(lib_id) if i == 1 else c for i, c in enumerate(sym)]
        pins = []
        for sub in kids(flat, "symbol"):
            m = re.match(r".*_(\d+)_(\d+)$", sub[1])
            unit = int(m.group(1))
            if int(m.group(2)) > 1:
                continue  # De Morgan alternates are not used
            for p in kids(sub, "pin"):
                at = kid(p, "at")
                pins.append(dict(unit=unit, type=p[1], x=float(at[1]), y=float(at[2]),
                                 a=int(float(at[3])) if len(at) > 3 else 0,
                                 name=str(kid(p, "name")[1]), num=str(kid(p, "number")[1]),
                                 hide=kid(p, "hide") is not None and kid(p, "hide")[1] == "yes"))
        nunits = max([p["unit"] for p in pins] + [1])
        props = {p[1]: str(p[2]) for p in kids(flat, "property")}
        self.cache[lib_id] = (flat, pins, nunits, props)
        return self.cache[lib_id]


# ----------------------------------------------------------------------------- box symbols
def box_symbol(name, left, right, ref="U", w=None, desc=""):
    """Generic rectangular symbol.  left/right: list of (number, name, type) or None for a gap."""
    rows = max(len(left), len(right))
    longest = max([len(p[1]) for p in left + right if p] + [4])
    w = w or max(15.24, 2.54 * math.ceil((longest * 2 * 1.1 + 6) / 2.54))
    h = 2.54 * (rows + 1)
    x0, y0 = -w / 2, h / 2
    x0 = round(x0 / 2.54) * 2.54
    pins = []
    for side, plist in (("L", left), ("R", right)):
        for i, p in enumerate(plist):
            if not p:
                continue
            y = y0 - 2.54 * (i + 1)
            x = x0 - 2.54 if side == "L" else -x0 + 2.54
            pins.append(["pin", p[2] if len(p) > 2 else "passive", "line", ["at", f"{x:.2f}", f"{y:.2f}", "0" if side == "L" else "180"],
                         ["length", "2.54"],
                         ["name", Q(p[1]), ["effects", ["font", ["size", "1.27", "1.27"]]]],
                         ["number", Q(str(p[0])), ["effects", ["font", ["size", "1.27", "1.27"]]]]])

    def prop(k, v, y, hide=False):
        e = ["effects", ["font", ["size", "1.27", "1.27"]]]
        if hide:
            e.append(["hide", "yes"])
        return ["property", Q(k), Q(v), ["at", f"{x0:.2f}", f"{y:.2f}", "0"], e]
    return ["symbol", Q(name), ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", ref, y0 + 2.54), prop("Value", name, y0 + 5.08), prop("Footprint", "", 0, True),
            prop("Datasheet", "", 0, True), prop("Description", desc, 0, True),
            ["symbol", Q(name + "_0_1"),
             ["rectangle", ["start", f"{x0:.2f}", f"{y0:.2f}"], ["end", f"{-x0:.2f}", f"{y0 - h:.2f}"],
              ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]],
            ["symbol", Q(name + "_1_1")] + pins,
            ["embedded_fonts", "no"]]


# ----------------------------------------------------------------------------- sheet writer
POWER_UP = {"+5V", "+3V3", "+5VA"}   # symbols exist in the KiCad power library
POWER_DN = {"GND"}
FONT = ["font", ["size", "1.27", "1.27"]]
LFONT = ["font", ["size", "1.0", "1.0"]]   # net labels: small enough for 2.54 mm pin pitch
CHAR = 1.25  # mm per character at 1.27 mm text (generous)


def snap(v, g=1.27):
    return round(round(v / g) * g, 4)


class Sheet:
    def __init__(self, design, name, title, filename, number):
        self.d, self.name, self.title, self.filename, self.number = design, name, title, filename, number
        self.uuid = uid("sheet", name)
        self.sym_uuid = uid("sheetsym", name)
        self.items = []
        self.used = {}
        self.blocks = []       # (title, note, [parts])
        self.pwr_n = 0
        self.points = {}

    # -- description API
    def block(self, title, note=""):
        b = Block(self, title, note)
        self.blocks.append(b)
        return b

    # -- emit
    def path(self):
        return f"/{self.d.root_uuid}/{self.sym_uuid}"

    def render(self):
        d = self.d
        # layout: blocks flow in columns
        x, y, colw = 15.0, 18.0, 0.0
        placed = []
        sizes = [b.measure() for b in self.blocks]
        need_h = max(s[1] for s in sizes) + 40
        area = sum((s[0] + 8) * (s[1] + 8) for s in sizes)
        paper = None
        for pname, pw, ph in (("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)):
            if ph < need_h or pw < max(s[0] for s in sizes) + 30:
                continue
            x, y, colw, ok = 15.0, 18.0, 0.0, True
            placed = []
            for b, (w, h) in zip(self.blocks, sizes):
                if y + h > ph - 45 and y > 18.0:
                    x += colw + 8
                    y, colw = 18.0, 0.0
                placed.append((b, x, y, w, h))
                y += h + 8
                colw = max(colw, w)
            if x + colw < pw - 12 and all(py + h < ph - 12 for _, _, py, _, h in placed):
                # keep the title block corner (bottom right 190 x 40) free
                clash = any(px + w > pw - 200 and py + h > ph - 48 for _, px, py, w, h in placed)
                if not clash:
                    paper = pname
                    break
        if paper is None:
            raise RuntimeError(f"sheet {self.name} does not fit any paper size")
        self.paper = paper
        for b, bx, by, w, h in placed:
            b.emit(snap(bx, 2.54), snap(by, 2.54), w, h)
        libsyms = ["lib_symbols"] + [d.libs.get(k)[0] if k in d.libs.cache else d.custom[k] for k in sorted(self.used)]
        tb = ["title_block", ["title", Q(f"bass-(inter)face - {self.title}")], ["date", Q(d.date)], ["rev", Q(d.rev)],
              ["company", Q("bass-(inter)face")],
              ["comment", "1", Q("prototype v1")],
              ["comment", "2", Q(f"Sheet: {self.name}")],
              ["comment", "3", Q("Generated from hardware/gen/design.py - edit there, see docs/04_schematic_notes.md")],
              ["comment", "4", Q(f"prototype v1 - cost-first revision - {d.date}")]]
        doc = ["kicad_sch", ["version", "20250114"], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
               ["uuid", Q(self.uuid)], ["paper", Q(paper)], tb, libsyms] + self.items + [["embedded_fonts", "no"]]
        return dump(doc) + "\n"

    # -- primitives
    def wire(self, x1, y1, x2, y2):
        self.items.append(["wire", ["pts", ["xy", f"{x1:.4f}", f"{y1:.4f}"], ["xy", f"{x2:.4f}", f"{y2:.4f}"]],
                           ["stroke", ["width", "0"], ["type", "default"]], ["uuid", Q(uid(self.name, "w", len(self.items)))]])

    def text(self, s, x, y, size=1.27, bold=False):
        f = ["font", ["size", f"{size}", f"{size}"]]
        if bold:
            f.append(["bold", "yes"])
        self.items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", f"{x:.3f}", f"{y:.3f}", "0"],
                           ["effects", f, ["justify", "left", "top"]], ["uuid", Q(uid(self.name, "t", len(self.items)))]])

    def rect(self, x1, y1, x2, y2):
        self.items.append(["rectangle", ["start", f"{x1:.3f}", f"{y1:.3f}"], ["end", f"{x2:.3f}", f"{y2:.3f}"],
                           ["stroke", ["width", "0.15"], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", Q(uid(self.name, "r", len(self.items)))]])

    def label(self, net, x, y, ang):
        glob = self.d.is_global(net)
        just = {0: ["justify", "left"], 180: ["justify", "right"], 90: ["justify", "left"], 270: ["justify", "right"]}[ang]
        if glob:
            self.items.append(["global_label", Q(net), ["shape", "passive"], ["at", f"{x:.4f}", f"{y:.4f}", str(ang)],
                               ["effects", LFONT, just], ["uuid", Q(uid(self.name, "gl", len(self.items)))],
                               ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", f"{x:.4f}", f"{y:.4f}", "0"],
                                ["effects", FONT, ["hide", "yes"]]]])
        else:
            j = list(just) + ["bottom"]
            self.items.append(["label", Q(net), ["at", f"{x:.4f}", f"{y:.4f}", str(ang)],
                               ["effects", LFONT, j], ["uuid", Q(uid(self.name, "l", len(self.items)))]])

    def nc(self, x, y):
        self.items.append(["no_connect", ["at", f"{x:.4f}", f"{y:.4f}"], ["uuid", Q(uid(self.name, "nc", len(self.items)))]])

    def power(self, net, x, y, direction):
        """direction: outward unit vector (dx, dy) in sheet coordinates"""
        d = self.d
        lib_id = "power:" + net if net in POWER_UP | POWER_DN else "bassface:PWR_" + net
        up_style = net not in POWER_DN
        key = (round(direction[0]), round(direction[1]))
        rot = ({(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270} if up_style else
               {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270})[key]
        self.pwr_n += 1
        ref = f"#PWR{self.number}{self.pwr_n:03d}"
        self.symbol(lib_id, ref, net, x, y, rot=rot, fields={}, power=True, valpos=(x + 5.5 * key[0], y + 5.5 * key[1]))

    def symbol(self, lib_id, ref, value, x, y, unit=1, rot=0, fields=None, power=False, valpos=None,
               refpos=None, textang=0, dnp=False, on_board=True):
        d = self.d
        if lib_id.startswith("bassface:") and lib_id in d.custom:
            flat = d.custom[lib_id]
            props = {p[1]: str(p[2]) for p in kids(flat, "property")}
            pins = d.custom_pins[lib_id]
        else:
            flat, pins, _, props = d.libs.get(lib_id)
        self.used[lib_id] = True
        fields = dict(fields or {})
        flag = ref.startswith("#FLG")
        nobom = power or flag or ref.startswith(("TP", "NT"))
        u = uid(self.name, "sym", ref, unit)

        def prop(k, v, px, py, hide, ang=0, just=None):
            e = ["effects", FONT]
            if just:
                e.append(["justify"] + just)
            if hide:
                e.append(["hide", "yes"])
            return ["property", Q(k), Q(v), ["at", f"{px:.3f}", f"{py:.3f}", str(ang)], e]
        rp = refpos or (x + 2.54, y - 1.27)
        vp = valpos or (x + 2.54, y + 1.27)
        s = ["symbol", ["lib_id", Q(lib_id)], ["at", f"{x:.4f}", f"{y:.4f}", str(rot)], ["unit", str(unit)],
             ["exclude_from_sim", "no"], ["in_bom", "no" if nobom else "yes"], ["on_board", "no" if (power or flag or not on_board) else "yes"],
             ["dnp", "yes" if dnp else "no"], ["uuid", Q(u)],
             prop("Reference", ref, rp[0], rp[1], power or flag, textang, None if power else ["left"]),
             prop("Value", value, vp[0], vp[1], power and value == "GND", textang, None if power else ["left"]),
             prop("Footprint", fields.pop("Footprint", ""), x, y, True),
             prop("Datasheet", fields.pop("Datasheet", props.get("Datasheet", "")), x, y, True),
             prop("Description", fields.pop("Description", props.get("Description", "")), x, y, True)]
        for k, v in fields.items():
            s.append(prop(k, v, x, y, True))
        for p in pins:
            if p["unit"] in (unit, 0):
                s.append(["pin", Q(p["num"]), ["uuid", Q(uid(u, "pin", p["num"]))]])
        s.append(["instances", ["project", Q(d.project), ["path", Q(self.path()), ["reference", Q(ref)], ["unit", str(unit)]]]])
        self.items.append(s)
        return pins


class Part:
    def __init__(self, lib_id, ref, value, nets, fields, unit=1, dnp=False, on_board=True):
        self.lib_id, self.ref, self.value, self.nets, self.fields, self.unit, self.dnp = lib_id, ref, value, nets, fields, unit, dnp
        self.on_board = on_board


class Block:
    GAP = 3.81

    def __init__(self, sheet, title, note):
        self.s, self.title, self.note, self.parts, self.width = sheet, title, note, [], 250.0

    def add(self, part):
        self.parts.append(part)
        return part

    # geometry of one part: pin stubs + labels
    def geom(self, part):
        d = self.s.d
        if part.lib_id in d.custom:
            pins = d.custom_pins[part.lib_id]
        else:
            pins = d.libs.get(part.lib_id)[1]
        pins = [p for p in pins if p["unit"] in (part.unit, 0)]
        ext = dict(l=0.0, r=0.0, t=0.0, b=0.0)
        xs = [p["x"] for p in pins] or [0]
        ys = [-p["y"] for p in pins] or [0]
        minx, maxx, miny, maxy = min(xs + [-2.54]), max(xs + [2.54]), min(ys + [-2.54]), max(ys + [2.54])
        for p in pins:
            net = part.nets.get(p["num"], part.nets.get(p["name"]))
            ln = 2.54 + (4.5 if net is None else (7.5 if net in POWER_UP | POWER_DN | set(d.power_custom) else len(net) * CHAR + 4.5))
            a = p["a"] % 360
            if a == 0:
                ext["l"] = max(ext["l"], minx - p["x"] + ln)
            elif a == 180:
                ext["r"] = max(ext["r"], p["x"] - maxx + ln)
            elif a == 90:
                ext["b"] = max(ext["b"], -p["y"] - maxy + ln)
            else:
                ext["t"] = max(ext["t"], miny + p["y"] + ln)
        twopin = len(pins) == 2 and all(p["a"] % 180 == 90 for p in pins) and all(abs(p["x"]) < 0.01 for p in pins)
        textw = max(len(part.ref), len(part.value)) * CHAR
        has_top = any(p["a"] % 360 == 270 for p in pins)
        has_right = any(p["a"] % 360 == 180 for p in pins)
        mode = "two" if twopin else ("above" if not has_top else ("right" if not has_right else "high"))
        if twopin:
            w = 7.62
            left = right = 3.81
        else:
            left = -minx + max(ext["l"], 2.54)
            right = maxx + max(ext["r"], 2.54)
            if mode == "right":
                right = maxx + 2.0 + textw + 1.0
            else:
                right = max(right, minx + textw + 2)
            w = left + right
        top = -miny + max(ext["t"], 6.5 if mode == "above" else 2.54) + (6.0 if mode == "high" else 0)
        bot = maxy + max(ext["b"], 2.54)
        return dict(pins=pins, left=left, right=right, top=top, bot=bot, w=w, twopin=twopin, minx=minx, miny=miny,
                    maxx=maxx, mode=mode, ext_t=ext["t"])

    def flow(self):
        """rows of (part, geom, x_origin); returns rows and total size"""
        rows, cur, x = [], [], 0.0
        for p in self.parts:
            if p == "BREAK":
                if cur:
                    rows.append(cur)
                cur, x = [], 0.0
                continue
            g = self.geom(p)
            if x + g["w"] > self.width and cur:
                rows.append(cur)
                cur, x = [], 0.0
            cur.append((p, g, x + g["left"]))
            x += g["w"] + (0 if g["twopin"] else self.GAP)
        if cur:
            rows.append(cur)
        return rows

    def header_h(self):
        return 9.0 + (self.note.count("\n") + 1) * 2.2 * (1 if self.note else 0)

    def measure(self):
        rows = self.flow()
        w = max([r[-1][2] + r[-1][1]["right"] for r in rows] + [max(len(l) for l in (self.note + "\n" + self.title * 2).split("\n")) * 1.05]) + 8
        h = self.header_h() + sum(max(g["top"] for _, g, _ in r) + max(g["bot"] for _, g, _ in r) + 3 for r in rows) + 4
        return w, h

    def emit(self, bx, by, w, h):
        s = self.s
        s.rect(bx, by, bx + w, by + h)
        s.text(self.title, bx + 2, by + 2, size=2.2, bold=True)
        if self.note:
            s.text(self.note, bx + 2, by + 7.0, size=1.27)
        y = by + self.header_h()
        for row in self.flow():
            top = max(g["top"] for _, g, _ in row)
            bot = max(g["bot"] for _, g, _ in row)
            oy = snap(y + top + 1.27, 2.54)
            for part, g, ox in row:
                self.place(part, g, snap(bx + 4 + ox, 2.54), oy)
            y += top + bot + 3

    def place(self, part, g, x, y):
        s, d = self.s, self.s.d
        if g["twopin"]:
            s.symbol(part.lib_id, part.ref, part.value, x, y, unit=part.unit, fields=part.fields, dnp=part.dnp,
                     refpos=(x - 2.0, y + 3.0), valpos=(x + 3.2, y + 6.0), textang=90, on_board=part.on_board)
        else:
            if g["mode"] == "right":      # pins at the top: texts beside the body
                rp, vp = (x + g["maxx"] + 2.0, y - 1.4), (x + g["maxx"] + 2.0, y + 1.4)
            elif g["mode"] == "high":     # pins at the top and on the right: texts above the top labels
                yy = y + g["miny"] - g["ext_t"]
                rp, vp = (x + g["minx"], yy - 4.0), (x + g["minx"], yy - 1.8)
            else:
                rp, vp = (x + g["minx"], y + g["miny"] - 5.0), (x + g["minx"], y + g["miny"] - 2.8)
            s.symbol(part.lib_id, part.ref, part.value, x, y, unit=part.unit, fields=part.fields, dnp=part.dnp,
                     refpos=rp, valpos=vp, on_board=part.on_board)
        for p in g["pins"]:
            net = part.nets.get(p["num"], part.nets.get(p["name"]))
            px, py = x + p["x"], y - p["y"]
            a = p["a"] % 360
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]
            if net is None:
                s.nc(px, py)
                d.note_pin(s, part, p, None)
                continue
            ex, ey = px + 2.54 * dx, py + 2.54 * dy
            dup = False
            for pt in ((px, py), (ex, ey), ((px + ex) / 2, (py + ey) / 2)):
                k = (round(pt[0], 2), round(pt[1], 2))
                if k in s.points and s.points[k][0] != net:
                    raise RuntimeError(f"{s.name}: {part.ref} pin {p['num']} net {net} collides with {s.points[k]}")
                if k in s.points and s.points[k] == (net, part.ref, (px, py)):
                    dup = True
                s.points[k] = (net, part.ref, (px, py))
            d.note_pin(s, part, p, net)
            if dup:
                continue
            s.wire(px, py, ex, ey)
            if net in POWER_UP | POWER_DN | set(d.power_custom):
                s.power(net, ex, ey, (dx, dy))
            else:
                s.label(net, ex, ey, {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)])
