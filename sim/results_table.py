#!/usr/bin/env python3
"""Run every deck listed in limits.json and print a Markdown table: measurement, result, limits, verdict."""
import json, re, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
limits = json.loads((HERE / "limits.json").read_text())
ok_all = True
for deck, meas in limits.items():
    out = subprocess.run(["ngspice", "-b", deck], cwd=HERE, capture_output=True, text=True).stdout
    vals = {}
    for line in out.splitlines():
        m = re.match(r"^\s*([A-Za-z_][\w.]*)\s*=\s*([-+]?[\d.]+(?:[eE][-+]?\d+)?)", line)
        if m:
            vals[m.group(1).lower()] = float(m.group(2))
    print(f"\n**`sim/{deck}`**\n\n| Measurement | Result | Min | Max | |\n|---|---|---|---|---|")
    for name, lim in meas.items():
        v = vals.get(name.lower())
        lo, hi = lim.get("min"), lim.get("max")
        good = v is not None and (lo is None or v >= lo) and (hi is None or v <= hi)
        ok_all &= good
        print(f"| {name} | {v:.4g} | {'' if lo is None else lo} | {'' if hi is None else hi} | {'pass' if good else 'FAIL'} |")
print("\nall within limits" if ok_all else "\nLIMIT VIOLATIONS")
