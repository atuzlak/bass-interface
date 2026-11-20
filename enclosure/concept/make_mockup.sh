#!/usr/bin/env bash
# bass-(inter)face - prototype v1 - rebuilds the enclosure concept mock-up.
# Usage: bash enclosure/concept/make_mockup.sh [samples]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BLENDER="${BLENDER:-/snap/blender/current/blender}"   # the snap wrapper `blender` does not start inside the sandbox
cd "$ROOT/enclosure/concept"
"$ROOT/.venv/bin/python" -W ignore concept_model.py
"$BLENDER" -b --python render_concept.py -- "$ROOT/enclosure/out" "${1:-128}" | grep -E "RENDERED|Error|Traceback" || true
"$ROOT/.venv/bin/python" - <<'PY'
from pathlib import Path
from PIL import Image, ImageDraw
o = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
o = Path.cwd().parent / "out"
a = Image.open(o / "mockup_concept_front.png").convert("RGB")
b = Image.open(o / "mockup_concept_back.png").convert("RGB")
im = Image.new("RGB", (a.width, a.height + b.height + 56), (24, 24, 26))
im.paste(a, (0, 0)); im.paste(b, (0, a.height))
ImageDraw.Draw(im).text((20, a.height + b.height + 20),
    "bass-(inter)face  -  prototype v1  -  enclosure concept mock-up (front / rear)  -  120 x 40 x 95 mm, "
    "CNC-machined 6061, bead-blasted, black anodised, laser-marked  -  2026-11-12", fill=(215, 215, 210))
im.save(o / "mockup_concept.png")
print("wrote", o / "mockup_concept.png", im.size)
PY
