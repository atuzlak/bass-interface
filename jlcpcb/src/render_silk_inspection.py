#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — silkscreen inspection pictures read back from jlcpcb/gerbers.zip (gerbonara).
Composites copper (under mask, dark), mask openings (gold), silkscreen (white) and drills (black) of one side.
The bottom side is mirrored, i.e. shown as seen from below.
Writes jlcpcb/inspection/silk_bottom.png (whole board), silk_bottom_zoom.png (credits block, Swiss cross)
and u101_easter_egg.png (top side around U101).
Usage: .venv/bin/python jlcpcb/src/render_silk_inspection.py"""
import io
import tempfile
import warnings
import zipfile
from pathlib import Path

import cairosvg
from gerbonara import LayerStack
from gerbonara.utils import MM
from PIL import Image, ImageOps

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "jlcpcb" / "inspection"
BOARD = (0, 90, 40)          # solder mask (green, as ordered)
COLOURS = {"copper": (20, 130, 60), "mask": (215, 170, 60), "silk": (255, 255, 255), "drill": (0, 0, 0)}
# KiCad -> Gerber: x_g = x - 100, y_g = 40 - y (drill / place origin at (100, 40))


def raster(layer, bb, px_per_mm, drill=False):
    """Layer -> RGBA mask image (alpha = drawn)."""
    w = int(round((bb[1][0] - bb[0][0]) * px_per_mm))
    svg = str(layer.to_svg(fg="black", bg="white", force_bounds=bb, svg_unit=MM)) if not drill else \
        str(layer.to_svg(fg="black", bg="white", force_bounds=bb, svg_unit=MM))
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=w, background_color="white")
    g = Image.open(io.BytesIO(png)).convert("L")
    return ImageOps.invert(g)          # 255 where drawn


def composite(st, side, bb, ppm):
    layers = st.graphic_layers
    base = None
    for use in ("copper", "mask", "silk"):
        m = raster(layers[(side, use)], bb, ppm)
        if base is None:
            base = Image.new("RGB", m.size, BOARD)
        base.paste(Image.new("RGB", m.size, COLOURS[use]), (0, 0), m)
    for d in st.drill_layers:
        m = raster(d, bb, ppm, drill=True)
        base.paste(Image.new("RGB", m.size, COLOURS["drill"]), (0, 0), m.resize(base.size))
    return base


def crop_kicad(img, bb, ppm, x0, y0, x1, y1, mirrored):
    """Crop a KiCad-coordinate window (mm) out of a composite."""
    gx0, gx1 = x0 - 100, x1 - 100
    gy_top, gy_bot = 40 - y0, 40 - y1
    px0 = (gx0 - bb[0][0]) * ppm
    px1 = (gx1 - bb[0][0]) * ppm
    if mirrored:
        W = img.size[0]
        px0, px1 = W - px1, W - px0
    py0 = (bb[1][1] - gy_top) * ppm
    py1 = (bb[1][1] - gy_bot) * ppm
    return img.crop((int(px0), int(py0), int(px1), int(py1)))


def main():
    with tempfile.TemporaryDirectory() as d:
        zipfile.ZipFile(ROOT / "jlcpcb" / "gerbers.zip").extractall(d)
        st = LayerStack.open(d)
        bb = st.outline.bounding_box(unit=MM)
        ppm = 30
        bot = ImageOps.mirror(composite(st, "bottom", bb, ppm))
        bot.save(OUT / "silk_bottom.png")
        ppm_z = 60
        botz = ImageOps.mirror(composite(st, "bottom", bb, ppm_z))
        crop_kicad(botz, bb, ppm_z, 130.0, 56.5, 190.5, 73.5, True).save(OUT / "silk_bottom_zoom.png")
        top = composite(st, "top", bb, 120)
        crop_kicad(top, bb, 120, 126.0, 108.5, 136.4, 120.7, False).save(OUT / "u101_easter_egg.png")
    print("written:", *(OUT / n for n in ("silk_bottom.png", "silk_bottom_zoom.png", "u101_easter_egg.png")))


if __name__ == "__main__":
    main()
