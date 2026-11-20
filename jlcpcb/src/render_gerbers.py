#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 — reads jlcpcb/gerbers.zip back with gerbonara and renders
inspection pictures into jlcpcb/inspection/ (inner layers, outer copper, silkscreen).
Usage: .venv/bin/python jlcpcb/src/render_gerbers.py"""
import tempfile
import warnings
import zipfile
from pathlib import Path

import cairosvg
from gerbonara import LayerStack
from gerbonara.utils import MM

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
out = ROOT / "jlcpcb" / "inspection"
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    zipfile.ZipFile(ROOT / "jlcpcb" / "gerbers.zip").extractall(d)
    st = LayerStack.open(d)
    bb = st.outline.bounding_box(unit=MM)
    print("outline", [[round(v, 3) for v in p] for p in bb], "objects", len(st.outline.objects))
    print("drill files", [(x.original_path.name, len(x.objects)) for x in st.drill_layers])
    for (side, use), layer in st.graphic_layers.items():
        print(f"{side:8s} {use:7s} {len(layer.objects):6d} objects  {layer.original_path.name}")
        if use in ("copper", "silk"):
            svg = str(layer.to_svg(fg="black", bg="white", force_bounds=bb, svg_unit=MM))
            cairosvg.svg2png(bytestring=svg.encode(), write_to=str(out / f"{side}_{use}.png"),
                             output_width=1800, background_color="white")
