#!/usr/bin/env python3
"""Create an empty device folder: device.toml, setup.md, manual.csv (one row per manual
target and per comparison fact), raw/.

    .venv/bin/python docs/measurements/tools/new_device.py docs/measurements/unit01 --unit 01
    .venv/bin/python docs/measurements/tools/new_device.py docs/measurements/devices/other-a \
        --name "Other interface" --model "XYZ" --unit 1 --role competitor
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bifmeas import new_device  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("device_dir")
    ap.add_argument("--name", default="bass-(inter)face")
    ap.add_argument("--model", default="prototype v1")
    ap.add_argument("--unit", default="01")
    ap.add_argument("--role", default="dut", choices=["dut", "competitor"])
    ap.add_argument("--source", default="measured", choices=["measured", "external"])
    a = ap.parse_args(argv)
    p = new_device(a.device_dir, a.name, a.model, a.unit, a.role, a.source)
    print(f"created {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
