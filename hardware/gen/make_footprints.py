#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - footprints drawn from the manufacturer's drawings (2026-11-20).

Why own footprints (DECISIONS.md C-052): the HOOYA PJ-611C jack and the HOOYA DIN-327 XLR socket are not in KiCad's
official libraries.  The pad positions below are copied from the "P.C.B LAYOUT" views of the HOOYA drawings that
JLCPCB links on the public part pages (C309280, C309324; drawing dates 2017-12-22 and 2016-12-12).
Both must be checked against a 1:1 print and a real part before the board is ordered (risk S3 in docs/11_risks.md).

Run:  .venv/bin/python hardware/gen/make_footprints.py     (writes hardware/lib/bassface.pretty/*.kicad_mod)
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "lib" / "bassface.pretty"


def pad(name, x, y, drill, size, shape="circle", kind="thru_hole"):
    layers = '"*.Cu" "*.Mask"' if kind == "thru_hole" else '"*.Mask"'
    nm = f'"{name}"'
    return (f'\t(pad {nm} {kind} {shape} (at {x:.3f} {y:.3f}) (size {size:.2f} {size:.2f}) (drill {drill:.2f}) '
            f'(layers {layers}))\n')


def line(x1, y1, x2, y2, layer, w=0.12):
    return (f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) '
            f'(layer "{layer}"))\n')


def rect(x1, y1, x2, y2, layer, w=0.12):
    return (line(x1, y1, x2, y1, layer, w) + line(x2, y1, x2, y2, layer, w) + line(x2, y2, x1, y2, layer, w) +
            line(x1, y2, x1, y1, layer, w))


def text(kind, txt, x, y, layer, hide=False):
    h = " (hide yes)" if hide else ""
    return (f'\t(property "{kind}" "{txt}" (at {x:.2f} {y:.2f} 0) (layer "{layer}"){h} '
            f'(effects (font (size 1 1) (thickness 0.15))))\n')


def footprint(name, descr, tags, body):
    return (f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "bassface_gen")\n\t(layer "F.Cu")\n'
            f'\t(descr "{descr}")\n\t(tags "{tags}")\n' + body + '\t(attr through_hole)\n)\n')


def pj611c():
    """Origin: jack axis at the front shoulder of the body (where the M11 thread starts).  The nose points to +Y
    (towards the board edge / rear panel), the body lies in -Y.  Seen from the component side, as in the drawing:
    row with pins 3-5-7 at x = -4.15 (axis is off-centre), row with pins 2-4-6 at x = +6.95.
    Pin functions (drawing "SCHEMATIC PJ-611C"): 2 sleeve, 3 sleeve switch, 4 ring, 5 ring switch, 6 tip, 7 tip switch.
    Pad names follow KiCad's NMJ6HCD2 symbol: S, SN, R, RN, T, TN.  Axis about 6.3 mm above the board (not dimensioned:
    half of the 12.6 mm body height)."""
    xl, xr = -4.15, 6.95
    b = text("Reference", "REF**", 1.4, -23.5, "F.SilkS") + text("Value", "Jack_6.35mm_HOOYA_PJ-611C_Horizontal", 1.4, 10.5, "F.Fab")
    b += text("Datasheet", "https://jlcpcb.com/partdetail/C309280", 0, 0, "F.Fab", True)
    for nm, x, y in (("SN", xl, -4.15), ("S", xr, -4.15), ("RN", xl, -10.55), ("R", xr, -10.55),
                     ("TN", xl, -16.95), ("T", xr, -16.95)):
        b += pad(nm, x, y, 1.8, 3.0)
    # two plastic locating pegs between the first and second pin row
    b += pad("", -4.25, -7.35, 2.2, 2.2, kind="np_thru_hole") + pad("", 7.05, -7.35, 2.2, 2.2, kind="np_thru_hole")
    # body 15.8 wide (axis 6.5 mm from the left side), 21.1 deep; rear boss to -24.1; threaded nose M11 x 8.7
    for layer, g in (("F.Fab", 0.0), ("F.SilkS", 0.12)):
        b += rect(-6.5 - g, -21.1 - g, 9.3 + g, 0 + g, layer, 0.1 if layer == "F.Fab" else 0.12)
    b += rect(-4.15, -24.1, 4.15, -21.1, "F.Fab", 0.1) + rect(-5.5, 0, 5.5, 8.7, "F.Fab", 0.1)
    b += line(-5.5, 0.12, -5.5, 8.7, "F.SilkS") + line(5.5, 0.12, 5.5, 8.7, "F.SilkS") + line(-5.5, 8.7, 5.5, 8.7, "F.SilkS")
    b += rect(-7.0, -24.6, 9.8, 9.2, "F.CrtYd", 0.05)
    return footprint("Jack_6.35mm_HOOYA_PJ-611C_Horizontal",
                     "HOOYA PJ-611C, 6.35 mm stereo jack, horizontal, PCB mount, M11 threaded nose, T/R/S each with switch contact (LCSC C309280); drawn from the HOOYA drawing of 2017-12-22",
                     "audio jack 6.35mm TRS horizontal switched HOOYA", b)


def din327():
    """Origin: connector axis at the rear face of the front flange (reference edge of the drawing's PCB layout).
    The flange / panel side is at +X, the pins are at -X; seen from the component side as in the drawing
    ("PCB-Layout (component side)"): pin 2 at y = -4, pin 3 on the axis, pin 1 at y = +4, all 17.8 mm behind the flange;
    ground contact G on the axis at 12.8 mm; two board locks at (-4, -3.7) and (-9, +3.7).  Axis 12.5 mm above the board."""
    b = text("Reference", "REF**", -9, -14, "F.SilkS") + text("Value", "Jack_XLR_HOOYA_DIN-327_Horizontal", -9, 14.2, "F.Fab")
    b += text("Datasheet", "https://jlcpcb.com/partdetail/C309324", 0, 0, "F.Fab", True)
    b += pad("2", -17.8, -4.0, 1.6, 2.8) + pad("1", -17.8, 4.0, 1.6, 2.8, shape="rect") + pad("3", -17.8, 0.0, 1.2, 2.2)
    b += pad("G", -12.8, 0.0, 1.2, 2.2)
    b += pad("MP", -4.0, -3.7, 1.6, 2.8) + pad("MP", -9.0, 3.7, 1.6, 2.8)
    for layer, g in (("F.Fab", 0.0), ("F.SilkS", 0.12)):
        b += rect(-20.0 - g, -12.5 - g, 0 + g, 12.8 + g, layer, 0.1 if layer == "F.Fab" else 0.12)
    b += rect(0, -12.5, 2.7, 12.8, "F.Fab", 0.1)
    b += rect(-20.5, -13.0, 3.2, 13.3, "F.CrtYd", 0.05)
    return footprint("Jack_XLR_HOOYA_DIN-327_Horizontal",
                     "HOOYA DIN-327, XLR 3-pin male, horizontal, PCB mount (LCSC C309324); drawn from the HOOYA drawing of 2016-12-12",
                     "XLR male horizontal HOOYA", b)


def nmj6hcd2_pad24():
    """KiCad's own Neutrik NMJ6HCD2 footprint (Connector_Audio), unchanged except: pads 2.4 mm instead of 3.0 mm (annular ring 0.5 mm),
    so that the copper of the outer pin row ends 2.0 mm from the board edge with the jack axis 11.35 mm from that edge (pcb phase, C-104);
    3D model from the project library."""
    src = Path("/usr/share/kicad/footprints/Connector_Audio.pretty/Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal.kicad_mod").read_text()
    assert src.count("(size 3 3)") == 6
    out = src.replace("(size 3 3)", "(size 2.4 2.4)")
    out = out.replace('(footprint "Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal"', '(footprint "Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal_Pad2.4mm"')
    out = out.replace("${KICAD10_3DMODEL_DIR}/Connector_Audio.3dshapes/", "${KIPRJMOD}/lib/bassface.3dshapes/")
    return out


def rk09l_tight():
    """KiCad's own Alps RK09L double horizontal footprint (Potentiometer_THT): pads and drills unchanged (any RK09L horizontal dual fits,
    N-11).  Changed: (1) the rectangular courtyard is replaced by a stepped outline that follows the part as the Alps drawing shows it
    (body 10.7 mm wide over 9.15 mm depth; 12.1 mm only across the two mounting legs 10.8 mm behind the mounting surface), so that the
    2 x 7 panel header can stand between two pots (pcb phase, C-105); (2) 3D model from the project library (KiCad ships none)."""
    import re
    src = Path("/usr/share/kicad/footprints/Potentiometer_THT.pretty/Potentiometer_Alps_RK09L_Double_Horizontal.kicad_mod").read_text()
    out, n = re.subn(r'\t\(fp_line\s*\(start [^)]*\)\s*\(end [^)]*\)\s*\(stroke[^)]*\([^)]*\)[^)]*\([^)]*\)\s*\)\s*\(layer "F.CrtYd"\)[^\n]*\n(\t\t[^\n]*\n)*?\t\)\n', '', src)
    assert n == 4 and 'F.CrtYd' not in out, n
    pts = [(-20.25, -0.75), (-10.25, -0.75), (-10.25, -2.25), (-5.25, -2.25), (-5.25, -2.95), (4.4, -2.95), (4.4, -4.0), (7.05, -4.0),
           (7.05, 9.0), (4.4, 9.0), (4.4, 7.95), (-5.25, 7.95), (-5.25, 7.25), (-10.25, 7.25), (-10.25, 5.75), (-20.25, 5.75)]
    poly = '\t(fp_poly (pts ' + ' '.join(f'(xy {x} {y})' for x, y in pts) + ') (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    i = out.index('\t(pad "1"')
    out = out[:i] + poly + out[i:]
    out = out.replace('(footprint "Potentiometer_Alps_RK09L_Double_Horizontal"', '(footprint "Potentiometer_Alps_RK09L_Double_Horizontal"', 1)
    out = out.replace("${KICAD10_3DMODEL_DIR}/Potentiometer_THT.3dshapes/", "${KIPRJMOD}/lib/bassface.3dshapes/")
    return out


def header_2x07():
    """KiCad's PinHeader_2x07_P1.27mm_Horizontal with 1.05 mm pads instead of 1.0 mm: annular ring 0.20 mm (JLCPCB's recommended value)
    instead of 0.175 mm, 0.22 mm between pads (review note N9, C-116).  Nothing else changed."""
    import re
    src = Path("/usr/share/kicad/footprints/Connector_PinHeader_1.27mm.pretty/PinHeader_2x07_P1.27mm_Horizontal.kicad_mod").read_text()
    out, n = re.subn(r'(\(pad "\d+" thru_hole \w+\s*\(at [^)]*\)\s*)\(size 1 1\)', r'\1(size 1.05 1.05)', src)
    assert n == 14, n
    return out.replace('(footprint "PinHeader_2x07_P1.27mm_Horizontal"', '(footprint "PinHeader_2x07_P1.27mm_Horizontal_Pad1.05mm"')


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in OUT.glob("*.kicad_mod"):
        stale.unlink()                      # the Amphenol ACJS footprint of the premium design is not used any more
    for name, txt in (("Jack_6.35mm_HOOYA_PJ-611C_Horizontal", pj611c()), ("Jack_XLR_HOOYA_DIN-327_Horizontal", din327()),
                      ("Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal_Pad2.4mm", nmj6hcd2_pad24()),
                      ("Potentiometer_Alps_RK09L_Double_Horizontal", rk09l_tight()),
                      ("PinHeader_2x07_P1.27mm_Horizontal_Pad1.05mm", header_2x07())):
        (OUT / f"{name}.kicad_mod").write_text(txt)
        print("wrote", name)
