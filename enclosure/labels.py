"""bass-(inter)face - prototype v1 - laser-marking layout (labels, contact rings, foot locators).

Faces and their 2D view coordinates (u to the right, v up, mm, origin at the lower left corner of the view):
    front   seen from the front:   u = X,       v = Z
    rear    seen from behind:      u = W - X,   v = Z
    bottom  seen from below, front edge at the top:   u = X,   v = D - Y

Text is converted to outlines (closed polylines) from Noto Sans Medium, so the manufacturer needs no font.
Cap height of all control labels 2.0 mm, product name 2.4 mm, version line 2.0 mm.
"""
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
import math

import params as P

FONT_FILE = "/usr/share/fonts/truetype/noto/NotoSans-Medium.ttf"
FONT_NAME = "Noto Sans Medium"
CAP_RATIO = 0.714              # cap height / em of Noto Sans
CAP = 2.0
CAP_NAME = 2.4
CAP_VERSION = 2.0
ROW_Z = 9.0                    # common baseline of the lower label row on the front panel
BOND_RING_OD = 12.4            # bare ring under the 12.7 mm nut of the three bonded rear jacks
SCREW_RING_OD = 5.2            # bare ring under the 5.7 mm head of every panel screw
FOOT_RING = (13.3, 12.9)       # locator ring for the 12.7 mm feet

_prop = FontProperties(fname=FONT_FILE)


def text_polys(text, cap):
    """Outline polygons of a text, baseline at v = 0, starting at u = 0 (ink box may start slightly later)."""
    big = 1000.0
    tp = TextPath((0, 0), text, size=big, prop=_prop)
    k = cap / (CAP_RATIO * big)
    return [[(x * k, y * k) for x, y in poly] for poly in tp.to_polygons(closed_only=True)]


def bounds(polys):
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    return min(xs), max(xs), min(ys), max(ys)


def place(text, u, v, cap=CAP, align="c"):
    polys = text_polys(text, cap)
    x0, x1, _, _ = bounds(polys)
    du = {"l": u - x0, "c": u - (x0 + x1) / 2, "r": u - x1}[align]
    return [[(x + du, y + v) for x, y in poly] for poly in polys]


def circle(u, v, d, n=96):
    return [(u + d / 2 * math.cos(2 * math.pi * i / n), v + d / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]


def ring(u, v, od, idia):
    """Annulus as two closed contours; the inner one runs the other way round (correct with any fill rule)."""
    return [circle(u, v, od), circle(u, v, idia)[::-1]]


def front_labels():
    """(text, u, baseline v, cap, align, what)"""
    tz = P.SW_PAD["z"]
    L = [
        (P.PRODUCT, 27.0, 34.75, CAP_NAME, "l", "product name"),
        ("–10 dB", P.SW_PAD["x"] + 5.8, tz - 0.2, CAP, "l", "pad toggle, lever up = pad on"),
        ("0 dB", P.SW_PAD["x"] + 5.8, tz - 3.5, CAP, "l", "pad toggle, lever down"),
        ("HI", P.SW_PHONES["x"] - 5.9, tz - 0.2, CAP, "r", "phones gain, lever up = high"),
        ("LO", P.SW_PHONES["x"] - 5.9, tz - 3.5, CAP, "r", "phones gain, lever centre and down = low"),
        ("CLIP", P.METER[-1]["x"] + 2.9, P.METER[-1]["z"] - 1.0, CAP, "l", "red meter LED"),
        ("INPUT", P.J_BASS["x"], ROW_Z, CAP, "c", "bass input jack"),
        ("GAIN", P.POTS[0]["x"], ROW_Z, CAP, "c", "Gain knob"),
        ("BASS ‹ MIX › USB", P.POTS[1]["x"], ROW_Z, CAP, "c", "Mix knob: left = direct bass, right = USB playback"),
        ("VOLUME", P.POTS[2]["x"], ROW_Z, CAP, "c", "Volume knob"),
        ("PHONES", P.J_PHONES["x"], ROW_Z, CAP, "c", "headphone jack"),
    ]
    return L


def rear_labels(M):
    L = []
    for j, t in zip(P.REAR_JACKS, ("LINE L", "LINE R", "SUB", "THRU")):
        L.append((t, P.W - j["x"], j["z"] + 9.7, CAP, "c", j["name"]))
    ax, az = M["xlr_axis"]
    L.append(("DI OUT", P.W - ax, az + P.XLR_HOLE / 2 + 0.85, CAP, "c", "XLR DI output"))
    from parts import bay_rect
    x0, x1, z0, z1 = bay_rect(M)
    ux0, ux1, _, _ = M["usb_shell"]
    L.append(("LIFT", P.W - P.LIFT["x"], z1 + 1.6, CAP, "c", "ground-lift switch"))
    L.append(("USB-C", P.W - (ux0 + ux1) / 2, z1 + 1.6, CAP, "c", "USB-C"))
    return L


def bottom_labels():
    return [(f"{P.PRODUCT} · {P.VERSION} · {P.DATE}", P.W / 2, P.D / 2 - CAP_VERSION / 2, CAP_VERSION, "c",
             "version mark, underside of the tray")]


def artwork(M):
    """face -> dict(size=(w, h), labels=[...], polys=[closed polygons to be marked, even-odd fill],
                    rings=[(u, v, od, id, what)])"""
    A = {}
    fr = dict(size=(P.W, P.H), labels=front_labels(), rings=[], polys=[])
    for x, z in P.PANEL_SCREWS:
        fr["rings"].append((x, z, SCREW_RING_OD, P.SCREW_CLEAR_D, "bare contact ring under the screw head"))
    A["front"] = fr
    re = dict(size=(P.W, P.H), labels=rear_labels(M), rings=[], polys=[])
    for x, z in P.PANEL_SCREWS:
        re["rings"].append((P.W - x, z, SCREW_RING_OD, P.SCREW_CLEAR_D, "bare contact ring under the screw head"))
    for j in P.REAR_JACKS:
        if not j["insulated_from_panel"]:
            re["rings"].append((P.W - j["x"], j["z"], BOND_RING_OD, P.REAR_JACK_HOLE, f"bare contact ring under the nut of {j['reference']}"))
    A["rear"] = re
    bo = dict(size=(P.W, P.D), labels=bottom_labels(), rings=[], polys=[])
    for x, y in P.FEET:
        bo["rings"].append((x, P.D - y, FOOT_RING[0], FOOT_RING[1], "locator ring for a rubber foot"))
    A["bottom"] = bo
    for a in A.values():
        for text, u, v, cap, al, _ in a["labels"]:
            a["polys"] += place(text, u, v, cap, al)
        for u, v, od, idia, _ in a["rings"]:
            a["polys"] += ring(u, v, od, idia)
        a["label_boxes"] = [(t, *bounds(place(t, u, v, cap, al))) for t, u, v, cap, al, _ in a["labels"]]
    return A
