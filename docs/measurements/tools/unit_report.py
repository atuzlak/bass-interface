#!/usr/bin/env python3
"""Build results.md, metrics.csv and plots/ for one device folder.

    .venv/bin/python docs/measurements/tools/unit_report.py docs/measurements/unit01
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bifmeas import build_unit_report  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("device_dir")
    ap.add_argument("--out", help="output folder (default: the device folder)")
    a = ap.parse_args(argv)
    p = build_unit_report(a.device_dir, a.out)
    print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
