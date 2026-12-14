"""Create an empty device folder (device.toml, setup.md, manual.csv, raw/)."""
from __future__ import annotations

import csv
import shutil
from pathlib import Path

from .targets import TOOLS_DIR, load_compare_metrics, load_targets

TEMPLATES_DIR = TOOLS_DIR.parent / "templates"

DEVICE_TOML = """\
# device.toml - what was measured and with which set-up.
# Read by docs/measurements/tools (unit_report.py, compare_devices.py).
# Keep [setup] identical for every device you want to compare.

[device]
name = "{name}"
model = "{model}"
unit = "{unit}"
role = "{role}"            # dut | competitor
source = "{source}"        # measured | external (third-party data, orientation only)
synthetic = false
firmware = ""
date = ""                  # YYYY-MM-DD
operator = ""

[setup]
reference_interface = ""   # make, model, driver / firmware of the measuring interface
# reference_dbu_at_0dbfs = 0.0   # dBu at the reference input that reads 0 dBFS (README step 3). Required for dBu results.
rew_version = ""
rmaa_version = ""
sample_rate_hz = 48000
bit_depth = 24
test_level_dbu = 4.0       # standard level at the line output for THD+N
line_load_ohm = 10000
hp_loads_ohm = "32, 300"
fft_length = 65536
averages = 16

[params]
# ein_gain_db = 0.0        # gain from the instrument input to the output used for A4 / A5 (A2-max + line loss)

[params.path_gain_db]      # gain between a device output and the reference input, per signal path (dB)
# "hp-l" = -20.0           # e.g. a measured 10:1 divider; noise / spur / dBu results are corrected by it
# "hp-r" = -20.0           # (A17 and N5 on headphones are measured WITHOUT the divider: README section 3)

[analysis]
# fft_window = "Blackman-Harris 7"  # only if the REW spectrum export has no "* Window:" line
# spectrum_unit = "dBFS"   # only if the REW spectrum export header does not name dBFS / dBu / dBV
"""


def new_device(root: str | Path, name="bass-(inter)face", model="prototype v1", unit="01",
               role="dut", source="measured", overwrite=False) -> Path:
    root = Path(root)
    if (root / "device.toml").exists() and not overwrite:
        raise FileExistsError(f"{root}/device.toml exists")
    (root / "raw").mkdir(parents=True, exist_ok=True)
    for sub in ("plots", "scope", "emc", "logs"):
        (root / sub).mkdir(exist_ok=True)
    (root / "device.toml").write_text(DEVICE_TOML.format(
        name=name, model=model, unit=unit, role=role, source=source), encoding="utf-8")
    if (TEMPLATES_DIR / "setup.md").is_file():
        shutil.copy(TEMPLATES_DIR / "setup.md", root / "setup.md")
    targets = load_targets()
    with (root / "manual.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "measured", "status", "notes"])
        for _, t in targets.iterrows():
            if not t["auto"]:
                w.writerow([t["id"], "", "", ""])
        for _, m in load_compare_metrics().iterrows():
            if m["source"].startswith("F."):
                w.writerow([m["source"], "", "", m["note"]])
    (root / "raw" / "README.txt").write_text(
        "Put REW text exports and RMAA HTML reports here, named\n"
        "<TEST>__<path>__<condition>__<kind>.<ext>   e.g. A7__line-l__gain-max__fr.txt\n"
        "See docs/measurements/README.md, 'Naming files'.\n", encoding="utf-8")
    return root
