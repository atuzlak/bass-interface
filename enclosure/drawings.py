"""bass-(inter)face - prototype v1 - 2D drawings, drilling DXF / SVG and marking artwork.

* PDF drawings (matplotlib): views are hidden-line projections of the CadQuery solids (OpenCascade HLR), so
  the drawing cannot differ from the STEP files; dimensions and hole tables come from the same feature lists
  that build the solids.
* DXF (ezdxf) and SVG: panel drilling drawings and the laser-marking artwork, 1:1 in mm.
"""
import math

import cadquery as cq
import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
import numpy as np
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

import params as P
import labels as LB
import parts as PT

VIEWS = {  # name: (view direction towards the viewer, x direction, shift u, shift v)
    "front": ((0, -1, 0), (1, 0, 0), 0, 0),          # u = X, v = Z
    "rear": ((0, 1, 0), (-1, 0, 0), P.W, 0),         # u = W - X, v = Z
    "top": ((0, 0, 1), (1, 0, 0), 0, 0),             # u = X, v = Y
    "bottom": ((0, 0, -1), (1, 0, 0), 0, P.D),       # u = X, v = D - Y
    "right": ((1, 0, 0), (0, 1, 0), 0, 0),           # u = Y, v = Z
}
TITLE = f"{P.PRODUCT} · {P.VERSION}"
GENERAL = ("Material: aluminium 6061-T6.  Finish: bead blast (fine, about #120), then black anodising, matte, all over.\n"
           "General tolerance ISO 2768-m; edges deburred, outer edges C0.2 unless a chamfer is drawn.\n"
           "Threads M3-6H, cut or re-tapped after anodising (threads free of anodising); 3D model shows the 2.5 mm tap drill.\n"
           "Laser marking after anodising, artwork in the *_marking.dxf file of the part (light mark on black).")


def project(shape, view):
    """Visible and hidden edges of a shape in a view, as polylines [(u, v), ...]."""
    n, xd, su, sv = VIEWS[view]
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*xd))))
    algo.Update()
    algo.Hide()
    hs = HLRBRep_HLRToShape(algo)

    def lines(comps):
        out = []
        for c in comps:
            if c is None or c.IsNull():
                continue
            for e in cq.Shape.cast(c).Edges():
                k = 2 if e.geomType() == "LINE" else 40
                pts = e.positions(np.linspace(0, 1, k))
                out.append([(p.x + su, p.y + sv) for p in pts])
        return out
    return lines([hs.VCompound(), hs.OutLineVCompound(), hs.Rg1LineVCompound()]), lines([hs.HCompound(), hs.OutLineHCompound()])


class Sheet:
    def __init__(self, pdf, title, part_no, scale_text, n, total, material=True):
        self.pdf = pdf
        self.fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        ax = self.ax
        ax.set_xlim(0, 420)
        ax.set_ylim(0, 297)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.plot([8, 412, 412, 8, 8], [8, 8, 289, 289, 8], "k", lw=0.7)
        x0, y0, w, h = 232, 8, 180, 34
        ax.plot([x0, x0 + w, x0 + w, x0, x0], [y0, y0, y0 + h, y0 + h, y0], "k", lw=0.7)
        ax.plot([x0, x0 + w], [y0 + 20, y0 + 20], "k", lw=0.35)
        ax.plot([x0 + 110, x0 + 110], [y0, y0 + 20], "k", lw=0.35)
        ax.text(x0 + 3, y0 + 26, TITLE, fontsize=12, weight="bold", va="center")
        ax.text(x0 + 100, y0 + 26, title, fontsize=10, va="center")
        ax.text(x0 + 3, y0 + 14, f"Part no. {part_no}", fontsize=7.5, va="center")
        ax.text(x0 + 3, y0 + 8.5, "Material 6061-T6 · bead blast + black anodise, matte" if material else "Assembly / reference", fontsize=6.5, va="center")
        ax.text(x0 + 3, y0 + 3.5, "General tolerance ISO 2768-m · dimensions in mm · first-angle views as labelled", fontsize=6.0, va="center")
        ax.text(x0 + 113, y0 + 14, f"Date {P.DATE}", fontsize=7.5, va="center")
        ax.text(x0 + 113, y0 + 8.5, f"Scale {scale_text} (A3)", fontsize=7.5, va="center")
        ax.text(x0 + 113, y0 + 3.5, f"Sheet {n} of {total}", fontsize=7.5, va="center")

    def view(self, shape, view, ox, oy, s, label=None, hidden=True, label_gap=5.0):
        vis, hid = project(shape, view)
        if hidden:
            for l in hid:
                self.ax.plot([ox + s * p[0] for p in l], [oy + s * p[1] for p in l], color="0.55", lw=0.22, ls=(0, (3, 2)))
        for l in vis:
            self.ax.plot([ox + s * p[0] for p in l], [oy + s * p[1] for p in l], "k", lw=0.45, solid_capstyle="round")
        if label:
            lo = min(oy + s * p[1] for l in vis for p in l)
            le = min(ox + s * p[0] for l in vis for p in l)
            self.ax.text(le, lo - label_gap, label, fontsize=7, style="italic", va="top")
        return lambda u, v: (ox + s * u, oy + s * v)

    def dim_h(self, T, u0, u1, v, off, text, v2=None):
        (xa, ya), (xb, yb) = T(u0, v), T(u1, v if v2 is None else v2)
        yl = (max(ya, yb) + off) if off > 0 else (min(ya, yb) + off)
        for x, y in ((xa, ya), (xb, yb)):
            self.ax.plot([x, x], [y + (1 if off > 0 else -1), yl + (1.2 if off > 0 else -1.2)], "k", lw=0.2)
        self.ax.annotate("", (xa, yl), (xb, yl), arrowprops=dict(arrowstyle="<|-|>", lw=0.3, color="k", shrinkA=0, shrinkB=0, mutation_scale=5))
        self.ax.text((xa + xb) / 2, yl + 0.8, text, fontsize=6.5, ha="center", va="bottom")

    def dim_v(self, T, v0, v1, u, off, text, u2=None):
        (xa, ya), (xb, yb) = T(u, v0), T(u if u2 is None else u2, v1)
        xl = (max(xa, xb) + off) if off > 0 else (min(xa, xb) + off)
        for x, y in ((xa, ya), (xb, yb)):
            self.ax.plot([x + (1 if off > 0 else -1), xl + (1.2 if off > 0 else -1.2)], [y, y], "k", lw=0.2)
        self.ax.annotate("", (xl, ya), (xl, yb), arrowprops=dict(arrowstyle="<|-|>", lw=0.3, color="k", shrinkA=0, shrinkB=0, mutation_scale=5))
        self.ax.text(xl - 0.8, (ya + yb) / 2, text, fontsize=6.5, ha="right", va="center", rotation=90)

    def leader(self, T, u, v, dx, dy, text, ha=None):
        x, y = T(u, v)
        self.ax.annotate(text, (x, y), (x + dx, y + dy), fontsize=6.3, va="center", ha=ha or ("left" if dx >= 0 else "right"),
                         arrowprops=dict(arrowstyle="-|>", lw=0.3, color="k", shrinkA=1, shrinkB=0, mutation_scale=5))

    def tag(self, T, u, v, text, dy=0.0, dx=0.0):
        x, y = T(u, v)
        self.ax.text(x + dx, y + dy, text, fontsize=5.5, ha="center", va="center", color="#0b3d91", weight="bold")

    def text(self, x, y, s, size=6.5, **kw):
        self.ax.text(x, y, s, fontsize=size, va=kw.pop("va", "top"), linespacing=1.35, **kw)

    def table(self, x, y, header, rows, widths, size=6.0, rowh=4.3):
        cx = [x]
        for w in widths:
            cx.append(cx[-1] + w)
        self.ax.plot([x, cx[-1]], [y, y], "k", lw=0.5)
        self.ax.plot([x, cx[-1]], [y - rowh, y - rowh], "k", lw=0.5)
        for i, h in enumerate(header):
            self.ax.text(cx[i] + 1, y - rowh / 2, h, fontsize=size, weight="bold", va="center")
        for r, row in enumerate(rows):
            yy = y - rowh * (r + 1.5)
            for i, c in enumerate(row):
                self.ax.text(cx[i] + 1, yy, str(c), fontsize=size, va="center")
            self.ax.plot([x, cx[-1]], [yy - rowh / 2, yy - rowh / 2], color="0.6", lw=0.15)
        return y - rowh * (len(rows) + 1)

    def fill_polys(self, T, polys, color="#b8b8b8"):
        verts, codes = [], []
        for poly in polys:
            pts = [T(u, v) for u, v in poly]
            verts += pts + [pts[0]]
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1) + [MPath.CLOSEPOLY]
        self.ax.add_patch(PathPatch(MPath(verts, codes), facecolor=color, edgecolor="none"))

    def save(self, extra=None):
        self.pdf.savefig(self.fig)
        if extra:
            for e in extra:
                self.fig.savefig(e)
        plt.close(self.fig)


# ----------------------------------------------------------- panel 2D data --
def panel_outline():
    c = P.CHAMFER
    return [(c, 0), (P.W - c, 0), (P.W, c), (P.W, P.H - c), (P.W - c, P.H), (c, P.H), (0, P.H - c), (0, c)]


def rrect_poly(cx, cz, w, h, r, n=10):
    r = min(r, w / 2, h / 2)
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = cx + sx * (w / 2 - r), cz + sy * (h / 2 - r)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def feature_shapes(F, mirror):
    """Feature list -> [(layer, kind, data, feature)] in view coordinates; mirror=True gives u = W - X."""
    U = (lambda x: P.W - x) if mirror else (lambda x: x)
    out = []
    for f in F:
        u = U(f["x"])
        if f["kind"] == "hole":
            out.append(("HOLES", "circle", (u, f["z"], f["d"]), f))
        elif f["kind"] in ("pocket", "bay"):
            out.append(("POCKETS", "poly", rrect_poly(u, f["z"], f["w"], f["h"], f["r"]), f))
        elif f["kind"] == "rslot":
            out.append(("HOLES", "poly", rrect_poly(u, f["z"], f["w"], f["h"], f["r"]), f))
        elif f["kind"] == "slot":
            out.append(("HOLES", "poly", rrect_poly(u, f["z"], f["w"], f["h"], f["h"] / 2), f))
        elif f["kind"] == "relief":
            if f["slot_len"] > 0:
                out.append(("POCKETS", "poly", rrect_poly(u, f["z"], f["d"], f["slot_len"], f["d"] / 2), f))
            else:
                out.append(("POCKETS", "circle", (u, f["z"], f["d"]), f))
    return out


def hole_rows(F, mirror):
    rows = []
    for f in F:
        u = P.W - f["x"] if mirror else f["x"]
        if f["kind"] == "hole":
            size, tol = f"Ø {f['d']:.2f}".rstrip("0").rstrip("."), f["tol"]
        elif f["kind"] in ("pocket", "bay"):
            size, tol = f"{f['w']:.1f} × {f['h']:.1f}, R{f['r']}, depth {f['depth']}", "±0.1, depth ±0.05"
        elif f["kind"] == "rslot":
            size, tol = f"{f['w']:.2f} × {f['h']:.2f}, R{f['r']}, through", "±0.1"
        elif f["kind"] == "slot":
            size, tol = f"{f['w']} × {f['h']}, full radius, through", "±0.1"
        else:
            size = (f"slot {f['d']} × {f['slot_len']:.1f}" if f["slot_len"] else f"Ø {f['d']}") + f", depth {f['depth']}"
            tol = "±0.1, depth ±0.05"
        rows.append((f["ref"], f"{u:.2f}", f"{f['z']:.2f}", size, tol, f["name"]))
    return rows


# -------------------------------------------------------------------- DXF ---
def _dxf_doc():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for name, col in (("OUTLINE", 7), ("HOLES", 1), ("POCKETS", 3), ("CENTER", 8), ("TEXT", 5), ("DIM", 4), ("MARKING", 6)):
        doc.layers.add(name, color=col)
    return doc


def _dxf_base(msp, shapes, cross=True):
    msp.add_lwpolyline(panel_outline(), close=True, dxfattribs={"layer": "OUTLINE"})
    for layer, kind, data, f in shapes:
        if kind == "circle":
            u, v, d = data
            msp.add_circle((u, v), d / 2, dxfattribs={"layer": layer})
            if cross:
                r = d / 2 + 1
                msp.add_line((u - r, v), (u + r, v), dxfattribs={"layer": "CENTER"})
                msp.add_line((u, v - r), (u, v + r), dxfattribs={"layer": "CENTER"})
        else:
            msp.add_lwpolyline(data, close=True, dxfattribs={"layer": layer})


def drilling_dxf(path, F, mirror, title, notes):
    doc = _dxf_doc()
    msp = doc.modelspace()
    shapes = feature_shapes(F, mirror)
    _dxf_base(msp, shapes)
    for layer, kind, data, f in shapes:
        u = data[0] if kind == "circle" else sum(p[0] for p in data) / len(data)
        v = data[1] if kind == "circle" else max(p[1] for p in data)
        r = data[2] / 2 if kind == "circle" else 0
        msp.add_text(f["ref"], height=1.0, dxfattribs={"layer": "TEXT"}).set_placement((u, v + r + 0.5), align=ezdxf.enums.TextEntityAlignment.BOTTOM_CENTER)
    msp.add_linear_dim(base=(0, -8), p1=(0, 0), p2=(P.W, 0), dimstyle="EZDXF", override={"dimtxt": 2.0, "dimasz": 1.5}, dxfattribs={"layer": "DIM"}).render()
    msp.add_linear_dim(base=(-8, 0), p1=(0, 0), p2=(0, P.H), angle=90, dimstyle="EZDXF", override={"dimtxt": 2.0, "dimasz": 1.5}, dxfattribs={"layer": "DIM"}).render()
    y = -16
    msp.add_text(f"{TITLE} - {title} - {P.DATE} - 1:1, mm - datum: lower left corner of this view", height=2.0, dxfattribs={"layer": "TEXT"}).set_placement((0, y))
    for n in notes:
        y -= 3.2
        msp.add_text(n, height=1.6, dxfattribs={"layer": "TEXT"}).set_placement((0, y))
    y -= 5
    msp.add_text("REF        U        V      SIZE / TOLERANCE / WHAT", height=1.6, dxfattribs={"layer": "TEXT"}).set_placement((0, y))
    for ref, u, v, size, tol, name in hole_rows(F, mirror):
        y -= 2.8
        line = f"{ref:<10} {u:>7} {v:>7}   {size}  ({tol})  {name}".replace("Ø", "%%c").replace("×", "x").replace("±", "%%p")
        msp.add_text(line, height=1.5, dxfattribs={"layer": "TEXT"}).set_placement((0, y))
    doc.saveas(path)


def marking_dxf(path, art, outline_shapes, title, size):
    doc = _dxf_doc()
    msp = doc.modelspace()
    if outline_shapes is not None:
        _dxf_base(msp, outline_shapes, cross=False)
    else:
        w, h = size
        msp.add_lwpolyline([(0, 0), (w, 0), (w, h), (0, h)], close=True, dxfattribs={"layer": "OUTLINE"})
    for poly in art["polys"]:
        msp.add_lwpolyline(poly, close=True, dxfattribs={"layer": "MARKING"})
    msp.add_text(f"{TITLE} - {title} - {P.DATE} - 1:1, mm", height=2.0, dxfattribs={"layer": "TEXT"}).set_placement((0, -6))
    msp.add_text("Layer MARKING: closed contours, mark the enclosed areas (solid fill, even-odd). Layers OUTLINE / HOLES: part contour for positioning, do not mark.",
                 height=1.5, dxfattribs={"layer": "TEXT"}).set_placement((0, -9.5))
    doc.saveas(path)


# -------------------------------------------------------------------- SVG ---
def svg_write(path, size, outline_shapes, polys=None, texts=None, scale_note="", body_fill="#16171a", mark="#c9c9c4", dims=None):
    w, h = size
    m = 12 if dims else 4
    H = h + 2 * m + (10 if dims else 0)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + 2 * m}mm" height="{H}mm" viewBox="{-m} {-m} {w + 2 * m} {H}">',
         f'<title>{TITLE} - {scale_note}</title>',
         f'<g transform="translate(0,{h}) scale(1,-1)">']
    if outline_shapes is not None:
        d = "M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in panel_outline()) + " Z"
        holes = ""
        for layer, kind, data, f in outline_shapes:
            if layer != "HOLES":
                continue
            pts = LB.circle(data[0], data[1], data[2]) if kind == "circle" else data
            holes += " M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in pts) + " Z"
        o.append(f'<path d="{d}{holes}" fill="{body_fill}" fill-rule="evenodd" stroke="#000" stroke-width="0.1"/>')
        for layer, kind, data, f in outline_shapes:
            if layer == "POCKETS":
                pts = LB.circle(data[0], data[1], data[2]) if kind == "circle" else data
                o.append('<path d="M' + " L".join(f"{x:.3f},{y:.3f}" for x, y in pts) + ' Z" fill="none" stroke="#7a7a7a" stroke-width="0.12" stroke-dasharray="0.8,0.5"/>')
    else:
        o.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{body_fill}" stroke="#000" stroke-width="0.1"/>')
    if polys:
        d = "".join(" M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in p) + " Z" for p in polys)
        o.append(f'<path id="marking" d="{d.strip()}" fill="{mark}" fill-rule="evenodd" stroke="none"/>')
    o.append("</g>")
    for (x, y, s, sz, anchor) in (texts or []):
        o.append(f'<text x="{x:.2f}" y="{h - y:.2f}" font-family="DejaVu Sans, Arial, sans-serif" font-size="{sz}" text-anchor="{anchor}" fill="#0b3d91">{s}</text>')
    if dims:
        o.append(f'<text x="{w / 2}" y="{h + 5}" font-family="DejaVu Sans, Arial, sans-serif" font-size="2.2" text-anchor="middle">{dims}</text>')
    o.append("</svg>")
    open(path, "w").write("\n".join(o))


# -------------------------------------------------------------------- PDF ---
def build_pdf(parts, M, art, R, masses, order_dir, out_dir):
    tray, lid, front, rear = (parts[k].val() for k in ("tray", "lid", "front_panel", "rear_panel"))
    FF, RF = PT.front_features(M), PT.rear_features(M)
    total = 8
    pages = {}

    def new(pdf, title, pn, scale, n, material=True):
        return Sheet(pdf, title, pn, scale, n, total, material)

    def sheet_assembly(pdf):
        s = new(pdf, "Enclosure assembly", "BIF-P1-00", "1:1", 1, material=False)
        asm = cq.Compound.makeCompound([tray, lid, front, rear])
        T = s.view(asm, "front", 20, 215, 1.0, "Front view", hidden=False)
        s.dim_h(T, 0, P.W, P.H, 8, f"{P.W:.0f}")
        s.dim_v(T, 0, P.H, 0, -8, f"{P.H:.0f}")
        T = s.view(asm, "top", 20, 95, 1.0, "Top view (front panel at the bottom)", hidden=False)
        s.dim_v(T, 0, P.D, 0, -8, f"{P.D:.0f}")
        s.dim_v(T, P.Y_FRONT_IN, P.Y_REAR_IN, P.W, 10, "94 (tray)")
        T = s.view(asm, "rear", 160, 215, 1.0, "Rear view", hidden=False)
        T = s.view(asm, "right", 160, 135, 1.0, "Right side view (front panel on the left)", hidden=True)
        s.dim_h(T, 0, P.PANEL_T, P.H, 6, "3")
        s.dim_h(T, P.Y_REAR_IN, P.D, P.H, 6, "3")
        rows = [("1", PT.PART_NO["tray"], "Tray: floor 6 mm, walls 2.7 mm, 4 board bosses", "1", f"{masses['tray'][1]:.0f} g"),
                ("2", PT.PART_NO["lid"], "Lid: 3 mm plate with two rails", "1", f"{masses['lid'][1]:.0f} g"),
                ("3", PT.PART_NO["front_panel"], "Front panel 3 mm", "1", f"{masses['front_panel'][1]:.0f} g"),
                ("4", PT.PART_NO["rear_panel"], "Rear panel 3 mm", "1", f"{masses['rear_panel'][1]:.0f} g"),
                ("5", "ISO 7380-1 M3 × 8, black", "Panel screws, button head, Torx / hex socket", "8", ""),
                ("6", "ISO 14583 M3 × 6", "Board screws, pan head, into the tray bosses", "4", ""),
                ("7", "3M Bumpon SJ5012", "Rubber feet Ø 12.7 × 3.5, on the laser-marked rings", "4", "")]
        y = s.table(285, 280, ("Pos", "Part no. / standard", "Description", "Qty", "Mass"), rows, (9, 40, 60, 8, 12), size=5.6)
        s.text(285, y - 4, "Fit relationships (for the manufacturer):\n"
               "• Panels 3 and 4 are screwed to the end faces of tray 1 (2 × M3 each) and of the\n  rails of lid 2 (2 × M3 each); the hole patterns of the four parts must match.\n"
               "• Lid 2 sits on the side walls of tray 1; its rails sit inside the walls with\n  0.1 mm clearance per side. Lid length 93.9, tray length 94.0.\n"
               "• All four parts: same material, same blasting and anodising batch (colour match).\n"
               "• Laser marking: front face of 3, rear face of 4, underside of 1.\n"
               "• The filled rings in the marking files are electrical contact areas: the laser must\n  remove the anodic layer down to bare metal there.", size=6.0)
        s.text(20, 62, GENERAL, size=6.5)
        s.text(20, 38, f"Outer dimensions {P.W:.0f} × {P.H:.0f} × {P.D:.0f} mm (W × H × D) without feet, knobs and connector bushings.\n"
               f"Aluminium parts {sum(m[1] for k, m in masses.items() if k in parts):.0f} g.", size=6.5)
        return s

    def sheet_tray(pdf):
        s = new(pdf, "Tray", PT.PART_NO["tray"], "1.5:1", 2)
        k = 1.5
        T = s.view(tray, "top", 22, 128, k, "Top view (front end at the bottom)")
        s.dim_h(T, 0, P.W, P.Y_REAR_IN, 8, f"{P.W:.0f} ±0.1")
        s.dim_v(T, P.Y_FRONT_IN, P.Y_REAR_IN, 0, -8, "94 ±0.1")
        for i, (hx, hy) in enumerate(P.BOARD_HOLES):
            s.tag(T, hx, hy, f"B{i + 1}", dy=8)
        hx, hy = P.BOARD_HOLES[0]
        s.leader(T, hx, hy, 25, -14, f"4 × boss Ø {P.BOSS_D:.0f}, {P.BOSS_H} high, joined to the wall, R{P.BOSS_WALL_FILLET} to the wall\nM3-6H, thread depth {P.BOSS_THREAD_DEPTH:.0f}, tap drill Ø 2.5 × {P.BOSS_PILOT_DEPTH}")
        T2 = s.view(tray, "front", 22, 54, k, "Front end view (rear end identical)", label_gap=17)
        s.dim_v(T2, 0, P.LID_Z0, 0, -8, f"{P.LID_Z0:.0f} ±0.1")
        s.dim_v(T2, 0, P.FLOOR_T, P.W, 8, f"{P.FLOOR_T:.0f}")
        s.dim_v(T2, P.FLOOR_T, P.FLOOR_T + P.BOSS_H, P.W, 20, f"{P.BOSS_H} ±0.05")
        s.dim_h(T2, 0, P.WALL_T, P.LID_Z0, 5, f"{P.WALL_T}")
        s.dim_h(T2, P.WALL_T, P.W - P.WALL_T, P.LID_Z0, 5, f"{P.W - 2 * P.WALL_T:.1f} +0.2/0")
        s.dim_h(T2, 0, P.SCREW_X, 0, -6, f"{P.SCREW_X:.1f}")
        s.dim_h(T2, P.SCREW_X, P.W - P.SCREW_X, 0, -6, f"{P.W - 2 * P.SCREW_X:.1f} ±0.1")
        s.leader(T2, P.W - P.SCREW_X, P.SCREW_Z_LOW, 26, 30, f"2 × M3-6H per end face (4 in total), Z = {P.SCREW_Z_LOW:.1f} ±0.1\nthread depth {P.TRAY_THREAD_DEPTH}, tap drill Ø 2.5 × {P.TRAY_PILOT_DEPTH:.0f}")
        s.leader(T2, P.W - 0.4, 0.4, 22, -8, f"C{P.CHAMFER} on the two lower outer edges")
        rows = [(f"B{i + 1}", f"{x:.2f}", f"{y - P.Y_FRONT_IN:.2f}", "M3-6H", "±0.1") for i, (x, y) in enumerate(P.BOARD_HOLES)]
        y = s.table(232, 282, ("Boss", "X from left edge", "Y from front end face", "Thread", "Position tol."), rows, (14, 32, 40, 20, 26))
        s.text(232, y - 5, "Machining: open channel from the top (no closed pocket), bosses in the same set-up;\nfour M3 in the two end faces. Channel depth 31 mm: inside corners boss / wall R5.5\n(JLCCNC rule R \u2265 H/10 + 0.5 = 3.6; tool \u00d8 10, reach 50). Floor / wall corner as cut (≤ R0.5).\n"
               "Board seats on the four boss tops: they must lie in one plane within 0.05.\n"
               "Underside: laser marking (version line and four locator rings for the feet), see sheet 8.\n"
               "Rack / contact marks of anodising: inside the channel only.", size=6.3)
        s.text(232, 200, GENERAL, size=6.0)
        return s

    def sheet_lid(pdf):
        s = new(pdf, "Lid", PT.PART_NO["lid"], "1.5:1", 3)
        k = 1.5
        T = s.view(lid, "bottom", 22, 124, k, "View from below (underside; front end at the top)", label_gap=14)
        y0, y1 = P.Y_FRONT_IN + P.LID_END_GAP, P.Y_REAR_IN - P.LID_END_GAP
        s.dim_h(T, 0, P.W, P.D - y0, 8, f"{P.W:.0f} ±0.1")
        s.dim_v(T, P.D - y1, P.D - y0, 0, -8, f"{y1 - y0:.1f} 0/-0.1")
        rx0, rx1, ry0 = PT.lid_relief_rect(M)
        s.dim_h(T, rx0, rx1, P.D - y1, -7, f"{rx1 - rx0:.1f}")
        s.dim_v(T, P.D - y1, P.D - ry0, P.W, 9, f"{y1 - ry0:.1f}")
        s.dim_h(T, 0, rx0, P.D - ry0, 4, f"{rx0:.1f}")
        s.leader(T, (rx0 + rx1) / 2, P.D - (ry0 + y1) / 2, -40, 22, f"relief pocket, depth {P.XLR_RELIEF_DEPTH} ±0.05,\ncorners R2, open to the rear end")
        bx = P.WALL_T + P.RAIL_GAP
        s.leader(T, bx + P.RAIL_BOSS_W, P.D - (y0 + P.RAIL_BOSS_L), 28, -12, f"4 × thread boss {P.RAIL_BOSS_W:.0f} × {P.RAIL_BOSS_L:.0f}, R{P.RAIL_FILLET} to the rail")
        s.leader(T, bx + P.RAIL_W, P.D - 50, 28, 0, f"2 × rail {P.RAIL_W} wide, {P.RAIL_H:.0f} high")
        T2 = s.view(lid, "front", 22, 62 - k * (P.LID_Z0 - P.RAIL_H), k, "Front end view (rear end identical)", label_gap=19)
        s.dim_v(T2, P.LID_Z0, P.H, 0, -8, f"{P.LID_T:.0f}")
        s.dim_v(T2, P.LID_Z0 - P.RAIL_H, P.LID_Z0, P.W, 8, f"{P.RAIL_H:.0f}")
        s.dim_h(T2, 0, bx, P.LID_Z0 - P.RAIL_H, -5, f"{bx:.1f}")
        s.dim_h(T2, bx, P.W - bx, P.LID_Z0 - P.RAIL_H, -11, f"{P.W - 2 * bx:.1f} 0/-0.15 (over the rails)")
        s.dim_h(T2, P.SCREW_X, P.W - P.SCREW_X, P.H, 5, f"{P.W - 2 * P.SCREW_X:.1f} ±0.1")
        s.leader(T2, P.W - P.SCREW_X, P.SCREW_Z_HIGH, 26, -14, f"2 × M3-6H per end (4 in total), {P.H - P.SCREW_Z_HIGH:.1f} ±0.1 below the top face\nthread depth {P.LID_THREAD_DEPTH}, tap drill Ø 2.5 × {P.LID_PILOT_DEPTH:.0f}")
        s.leader(T2, P.W - 0.4, P.H - 0.4, 24, 10, f"C{P.CHAMFER} on the two upper outer edges")
        s.text(232, 282, "Machining: plate with two rails, everything from the underside in one set-up, plus the four\nM3 in the two end faces. Rails 6 mm high: inside corners R1.5 (rule R ≥ 6/10 + 0.5 = 1.1).\n"
               "Top face: visible surface, no tool marks, no marking.\n"
               "The rails sit between the side walls of the tray (114.6 +0.2/0): 0.1 mm clearance per side.\n"
               "Rack / contact marks of anodising: on the rails only.", size=6.3)
        s.text(232, 240, GENERAL, size=6.0)
        return s

    def panel_sheet(pdf, n, title, pn, solid, F, mirror_out, notes, extra_rows=()):
        s = new(pdf, title, pn, "2:1", n)
        k = 2.0
        vo = "rear" if mirror_out else "front"
        vi = "front" if mirror_out else "rear"
        T = s.view(solid, vo, 20, 196, k, "Outside view" + (" (seen from behind the unit)" if mirror_out else " (seen from the front)"), hidden=True)
        s.dim_h(T, 0, P.W, P.H, 7, f"{P.W:.0f} ±0.1")
        s.dim_v(T, 0, P.H, 0, -8, f"{P.H:.0f} ±0.1")
        U = (lambda x: P.W - x) if mirror_out else (lambda x: x)
        for f in F:
            if f["kind"] == "hole" and f["d"] < 3.1:
                s.tag(T, U(f["x"]), f["z"], f["ref"], dx=-(f["d"] * k / 2 + 5.5))
            elif f["kind"] == "hole":
                s.tag(T, U(f["x"]), f["z"], f["ref"], dy=-(f["d"] * k / 2 + 2.2) if f["d"] > 6 else (f["d"] * k / 2 + 2.2))
            elif f["kind"] in ("bay", "rslot", "slot"):
                s.tag(T, U(f["x"]), f["z"] + f["h"] / 2, f["ref"], dy=2.4 if f["kind"] != "bay" else -(f["h"] * k + 2.4))
        T2 = s.view(solid, vi, 20, 96, k, "Inside view (mirror image of the outside view)", hidden=True)
        s.ax.plot([T(0, 0)[0] - 3, T(0, 0)[0] + 3], [T(0, 0)[1]] * 2, color="#0b3d91", lw=0.6)
        s.ax.plot([T(0, 0)[0]] * 2, [T(0, 0)[1] - 3, T(0, 0)[1] + 3], color="#0b3d91", lw=0.6)
        s.text(T(0, 0)[0] - 4, T(0, 0)[1] - 4, "datum 0 / 0", size=5.5, color="#0b3d91", ha="right")
        T3 = s.view(solid, "right", 300 - k * (P.Y_REAR_IN if mirror_out else 0.0), 196, k, None)
        s.text(300, 191, "Side view", size=7, style="italic")
        rows = hole_rows(F, mirror_out) + list(extra_rows)
        y = s.table(272, 180, ("Ref", "U", "V", "Size", "Tolerance", "What"), rows, (15, 12, 11, 44, 24, 30), size=5.0, rowh=3.5)
        s.text(20, 76, "U / V: from the lower left corner of the OUTSIDE view (datum). Position tolerance of all openings ±0.1 to the datum and to each other.\n" + notes + "\n" + GENERAL, size=6.0)
        return s

    front_notes = ("Machining: all openings and all pockets from the INSIDE face in one set-up; the outside face is the visible surface (no tool marks).\n"
                   f"Pot pockets: floor {P.PANEL_T - P.POT_POCKET_DEPTH:.1f} +0.05/-0.05 thick (pocket depth {P.POT_POCKET_DEPTH}), corners R{P.POT_POCKET_R}; light pipe reliefs: panel {P.LP_PANEL_T:.1f} ±0.05 thick there.\n"
                   f"Outer edges C{P.CHAMFER} at the four corners (profile), C{P.FACE_CHAMFER} around the outside face. Light pipe holes Ø 2.92 +0.08/-0.05: measured AFTER anodising.\n"
                   "Outside face: laser marking, see sheet 6 and file BIF-P1-03_front_panel_marking.dxf.")
    rear_notes = ("Machining: all openings and the recessed bay from the OUTSIDE face in one set-up; inside face plain.\n"
                  f"Recessed bay: depth {P.BAY_DEPTH} (floor {P.PANEL_T - P.BAY_DEPTH:.1f} ±0.05 thick), corners R{P.BAY_R}; USB slot and lever slot through the floor of the bay.\n"
                  f"Outer edges C{P.CHAMFER} at the four corners (profile), C{P.FACE_CHAMFER} around the outside face.\n"
                  "Outside face: laser marking incl. bare contact rings around J501, J502, J503 and S1-S4, see sheet 7 and file BIF-P1-04_rear_panel_marking.dxf.\n"
                  "J504 (Thru) is insulated from the panel: NO bare ring there; the anodic layer inside Ø 12.9 stays.")

    def marking_sheet(pdf, n, title, pn, face, shapes, scale, size, extra=""):
        s = new(pdf, title, pn, f"{scale:g}:1", n)
        a = art[face]
        ox, oy = 20, 150 if face != "bottom" else 70
        T = lambda u, v: (ox + scale * u, oy + scale * v)
        w, h = size
        if shapes is not None:
            pts = [T(*p) for p in panel_outline()]
            s.ax.plot([p[0] for p in pts + pts[:1]], [p[1] for p in pts + pts[:1]], "k", lw=0.5)
            for layer, kind, data, f in shapes:
                pts = LB.circle(data[0], data[1], data[2]) if kind == "circle" else data
                pts = [T(*p) for p in pts]
                s.ax.plot([p[0] for p in pts + pts[:1]], [p[1] for p in pts + pts[:1]], color="k" if layer == "HOLES" else "0.6", lw=0.35 if layer == "HOLES" else 0.2,
                          ls="-" if layer == "HOLES" else (0, (3, 2)))
        else:
            pts = [T(0, 0), T(w, 0), T(w, h), T(0, h), T(0, 0)]
            s.ax.plot([p[0] for p in pts], [p[1] for p in pts], "k", lw=0.5)
            s.text(ox, oy + scale * h + 4, "FRONT end of the tray (front panel side)", size=6, va="bottom")
        s.fill_polys(T, a["polys"], "#303030")
        s.dim_h(T, 0, w, h, 8 if shapes is not None else 12, f"{w:.0f}")
        s.dim_v(T, 0, h, 0, -8, f"{h:.0f}")
        rows = []
        for (t, u, v, cap, al, what), (_, u0, u1, v0, v1) in zip(a["labels"], a["label_boxes"]):
            rows.append((t, f"{u0:.2f}", f"{u1:.2f}", f"{v0:.2f}", f"{v1:.2f}", f"{cap}", what))
        tx = 20 if face != "bottom" else 160
        ty = oy - 14 if face != "bottom" else 280
        y = s.table(tx, ty, ("Text", "U left", "U right", "V bottom", "V top", "Cap height", "What"), rows, (48, 14, 14, 15, 14, 17, 90), size=5.6, rowh=3.9)
        rr = [(what, f"{u:.2f}", f"{v:.2f}", f"Ø {od} / Ø {idia}") for u, v, od, idia, what in a["rings"]]
        y = s.table(tx, y - 4, ("Filled ring", "U", "V", "Outer / inner diameter"), rr, (95, 14, 14, 40), size=5.6, rowh=3.9)
        s.text(tx, y - 4, f"Laser marking on the black anodised surface, light (aluminium-coloured) mark, depth 0.03 ... 0.1 mm. All dark areas above are marked (solid fill).\n"
               f"Text is supplied as outlines (closed contours, font {LB.FONT_NAME}); positions U / V are measured from the lower left corner of this view (ink box of each text).\n" + extra, size=6.0)
        return s

    fshapes, rshapes = feature_shapes(FF, False), feature_shapes(RF, True)
    builders = [
        ("assembly", sheet_assembly),
        ("tray", sheet_tray),
        ("lid", sheet_lid),
        ("front_panel", lambda pdf: panel_sheet(pdf, 4, "Front panel", PT.PART_NO["front_panel"], front, FF, False, front_notes)),
        ("rear_panel", lambda pdf: panel_sheet(pdf, 5, "Rear panel", PT.PART_NO["rear_panel"], rear, RF, True, rear_notes)),
        ("front_marking", lambda pdf: marking_sheet(pdf, 6, "Front panel: laser marking", PT.PART_NO["front_panel"], "front", fshapes, 2.0, (P.W, P.H),
                                                     "The four filled rings around the screw holes S1-S4 are contact areas: remove the anodic layer down to bare metal (hidden under the screw heads).")),
        ("rear_marking", lambda pdf: marking_sheet(pdf, 7, "Rear panel: laser marking", PT.PART_NO["rear_panel"], "rear", rshapes, 2.0, (P.W, P.H),
                                                    "Filled rings around J501, J502, J503 (hidden under the jack nuts) and around S1-S4 are contact areas: remove the anodic layer down to bare metal.\nNo ring at J504 (Thru): that jack is insulated.")),
        ("bottom_marking", lambda pdf: marking_sheet(pdf, 8, "Tray underside: laser marking", PT.PART_NO["tray"], "bottom", None, 1.0, (P.W, P.D),
                                                      "View from below. The four thin rings locate the rubber feet (Ø 12.7) and are covered by them. The version line is the discreet 'prototype v1' mark of the product.\nThe underside is 120 × 94 mm (tray); U / V refer to the 120 × 100 footprint of the unit, so add nothing in U and subtract 3.0 from V for tray coordinates.")),
    ]
    with PdfPages(order_dir / "drawings.pdf") as pdf:
        d = pdf.infodict()
        d["Title"] = f"{TITLE} - enclosure drawings"
        d["Subject"] = "CNC parts for JLCCNC, 6061, bead blast + black anodise, laser marking"
        for name, b in builders:
            extra = None
            if name == "front_panel":
                extra = [out_dir / "front_panel_drawing.pdf", out_dir / "front_panel_drawing.svg"]
            if name == "rear_panel":
                extra = [out_dir / "rear_panel_drawing.pdf", out_dir / "rear_panel_drawing.svg"]
            if name == "front_marking":
                extra = [out_dir / "label_layout_front.pdf"]
            if name == "rear_marking":
                extra = [out_dir / "label_layout_rear.pdf"]
            if name == "bottom_marking":
                extra = [out_dir / "label_layout_bottom.pdf"]
            b(pdf).save(extra)
    # one PDF per part with the same name as its STEP file (JLCCNC: "name the 3D and 2D files identically")
    per_part = {"tray": ("tray", "bottom_marking"), "lid": ("lid",), "front_panel": ("front_panel", "front_marking"),
                "rear_panel": ("rear_panel", "rear_marking")}
    bd = dict(builders)
    for part, names in per_part.items():
        with PdfPages(order_dir / f"{PT.PART_NO[part]}.pdf") as pdf:
            pdf.infodict()["Title"] = f"{TITLE} - {PT.PART_NO[part]}"
            for nme in names:
                bd[nme](pdf).save()


def build_2d(M, art, order_dir, out_dir):
    FF, RF = PT.front_features(M), PT.rear_features(M)
    fs, rs = feature_shapes(FF, False), feature_shapes(RF, True)
    drilling_dxf(out_dir / "front_panel_drilling.dxf", FF, False, "front panel, outside view (seen from the front)",
                 ["3.0 mm 6061. HOLES = through. POCKETS = on the INSIDE face (pot pockets 2.1 deep, light pipe reliefs 1.0 deep).",
                  "Position tolerance of all openings +-0.1 mm; general tolerance ISO 2768-m."])
    drilling_dxf(out_dir / "rear_panel_drilling.dxf", RF, True, "rear panel, outside view (seen from behind), U = 120 - X",
                 ["3.0 mm 6061. HOLES = through. POCKETS = recessed bay on the OUTSIDE face, 2.1 deep.",
                  "Position tolerance of all openings +-0.1 mm; general tolerance ISO 2768-m."])
    marking_dxf(order_dir / f"{PT.PART_NO['front_panel']}_marking.dxf", art["front"], fs, "front panel, laser marking, outside face", (P.W, P.H))
    marking_dxf(order_dir / f"{PT.PART_NO['rear_panel']}_marking.dxf", art["rear"], rs, "rear panel, laser marking, outside face", (P.W, P.H))
    marking_dxf(order_dir / f"{PT.PART_NO['tray']}_marking.dxf", art["bottom"], None, "tray underside, laser marking, view from below (120 x 100 footprint, tray = V 3 ... 97)", (P.W, P.D))
    svg_write(order_dir / f"{PT.PART_NO['front_panel']}_marking.svg", (P.W, P.H), fs, art["front"]["polys"], scale_note="front panel marking, 1:1 mm")
    svg_write(order_dir / f"{PT.PART_NO['rear_panel']}_marking.svg", (P.W, P.H), rs, art["rear"]["polys"], scale_note="rear panel marking, 1:1 mm, seen from behind")
    svg_write(order_dir / f"{PT.PART_NO['tray']}_marking.svg", (P.W, P.D), None, art["bottom"]["polys"], scale_note="tray underside marking, 1:1 mm, seen from below")
    for name, shapes, a in (("front", fs, art["front"]), ("rear", rs, art["rear"])):
        svg_write(out_dir / f"label_layout_{name}.svg", (P.W, P.H), shapes, a["polys"], scale_note=f"label layout {name}")
    svg_write(out_dir / "label_layout_bottom.svg", (P.W, P.D), None, art["bottom"]["polys"], scale_note="label layout bottom")
    for name, F, mirror, shapes in (("front", FF, False, fs), ("rear", RF, True, rs)):
        texts = []
        for layer, kind, data, f in shapes:
            u = data[0] if kind == "circle" else sum(p[0] for p in data) / len(data)
            v = (data[1] + data[2] / 2) if kind == "circle" else max(p[1] for p in data)
            size = f"Ø{f['d']:g}" if f["kind"] == "hole" else ""
            texts.append((u, v + 0.5, f"{f['ref']} {size}".strip(), 1.3, "middle"))
        svg_write(out_dir / f"{name}_panel_drilling.svg", (P.W, P.H), shapes, None, texts, scale_note=f"{name} panel drilling, 1:1 mm", body_fill="#e9e9e9",
                  dims=f"{P.W:.0f} × {P.H:.0f} × {P.PANEL_T:.0f} mm · {name} panel, outside view · positions: see {name}_panel_drawing.pdf / .dxf")
