"""Rebuild the measurement part: recordings -> results -> tables, macros, notes -> figures."""
import subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
for s in ("analyze.py", "make_outputs.py", "extra_numbers.py", "make_figures.py"):
    subprocess.run([sys.executable, "-B", str(H / s)], check=True)
