#!/usr/bin/env python3
"""Build comparison.md, comparison.csv and plots/ across 2 to 4 device folders
(bass-(inter)face first, then up to three other devices).

    .venv/bin/python docs/measurements/tools/compare_devices.py \
        docs/measurements/unit01 docs/measurements/devices/other-a --out docs/measurements/comparison
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bifmeas import build_comparison  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("device_dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title")
    a = ap.parse_args(argv)
    p = build_comparison(a.device_dirs, a.out, a.title)
    print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
