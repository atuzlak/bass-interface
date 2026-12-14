"""Writers for the simulation CSV files.

Every file starts with ``*`` comment lines (REW's text-export convention, read by bifmeas: ``* Key: value`` metadata,
the last comment line is the column header) followed by comma-separated numbers.  Files named
``<TEST>__<path>__<condition>__fr.csv`` / ``__spectrum.csv`` are therefore readable by
``bifmeas.read_frequency_response`` / ``bifmeas.read_spectrum`` exactly like a REW export (README section 3).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .core import ngspice_version

SIM_TAG = "SIMULATION (ngspice, sim/validation) - not a measurement"
FS = 48000
N_FFT = 16384                 # spectrum files: 2.93 Hz bins (the density is smooth; any FFT length integrates the same)
WINDOW = "Blackman-Harris 7"  # exact name (bifmeas ENBW table, review m6)
ENBW_BH7 = 2.631
DBU = 0.774597


def header(name: str, extra: dict | None = None) -> list[str]:
    lines = [f"* {SIM_TAG}", "* Source: SIMULATION", f"* Simulator: ngspice {ngspice_version()}",
             f"* Measurement: {name}"]
    for k, v in (extra or {}).items():
        lines.append(f"* {k}: {v}")
    return lines


def write_table(path: Path, name: str, columns: list[str], data: list, extra: dict | None = None,
                fmt: str = "{:.7g}"):
    lines = header(name, extra) + ["*", "* " + ", ".join(columns)]
    arr = np.column_stack([np.asarray(c, float) for c in data])
    for row in arr:
        lines.append(", ".join("nan" if not math.isfinite(x) else fmt.format(x) for x in row))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_fr(path: Path, name: str, f, level_db, phase_deg, extra: dict | None = None):
    """REW 'Export measurement as text' layout: Freq(Hz), dB, Phase(degrees)."""
    write_table(path, name, ["Freq(Hz)", "dB", "Phase(degrees)"], [f, level_db, phase_deg],
                {"Smoothing": "None", "Level": "dB re generator EMF (1 V = 0 dB)", **(extra or {})})


def density_to_rta(f, v_rthz):
    """Sine-calibrated RTA levels (dBu per FFT bin) that integrate (power sum / ENBW) to the same noise as the
    density: L = 10 log10(PSD * bin * ENBW / 0.7746^2).  Below the lowest simulated frequency the density is
    held flat."""
    fb = np.arange(1, N_FFT // 2 + 1) * FS / N_FFT
    psd = 10 ** np.interp(np.log10(fb), np.log10(f), np.log10(np.asarray(v_rthz) ** 2))
    lvl = 10 * np.log10(psd * (FS / N_FFT) * ENBW_BH7 / DBU ** 2)
    return fb, lvl


def write_spectrum(path: Path, name: str, f, v_rthz, extra: dict | None = None):
    fb, lvl = density_to_rta(f, v_rthz)
    lines = header(name, {"RTA": f"FFT length {N_FFT}, {FS} Hz sample rate (equivalent spectrum of the "
                                 "simulated noise density, no averaging scatter)",
                          "Window": WINDOW, **(extra or {})}) + ["*", "* Freq(Hz), dBu"]
    lines += [f"{a:.5f}, {b:.4f}" for a, b in zip(fb, lvl)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_table(path: Path):
    """Read one of our own CSV tables -> (columns, 2-D array).  (Measured REW / RMAA files are read with bifmeas.)"""
    cols = None
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("*"):
            c = line.lstrip("*").strip()
            if c:
                cols = [x.strip() for x in c.split(",")]
            continue
        if line.strip():
            rows.append([float(x) for x in line.split(",")])
    return cols, np.asarray(rows, float)
