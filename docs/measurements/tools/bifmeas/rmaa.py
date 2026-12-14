"""Import of RMAA (RightMark Audio Analyzer 6.x) HTML reports.

RMAA saves a test as an HTML report ("Save report" / "Make report" ->
HTML).  Its summary table has one row per test::

    Frequency response (from 40 Hz to 15 kHz), dB:  +0.01, -0.03   Excellent
    Noise level, dB (A):                            -104.3         Excellent
    Dynamic range, dB (A):                           104.2         Excellent
    THD, %:                                          0.0012        Excellent
    THD + Noise, dB (A):                            -96.4          Excellent
    IMD + Noise, %:                                  0.0031        Excellent
    Stereo crosstalk, dB:                           -98.2          Excellent
    IMD at 10 kHz, %:                                0.0040        Excellent

The tables are read with ``pandas.read_html`` (lxml); this module only maps
the row labels to stable keys.  A comparison report (several devices in one
HTML file) gives one value column per device: the first is used and a
warning is recorded.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

# (regular expression on the row label, key, unit)
RMAA_ROWS = [
    (r"^frequency response", "fr", "dB"),
    (r"^noise level", "noise_dba", "dB(A)"),
    (r"^dynamic range", "dynamic_range_dba", "dB(A)"),
    (r"^thd\s*\+\s*noise", "thdn_dba", "dB(A)"),
    (r"^thd\b", "thd_pct", "%"),
    (r"^imd\s*\+\s*noise", "imdn_pct", "%"),
    (r"^stereo crosstalk", "crosstalk_db", "dB"),
    (r"^imd at 10\s*khz", "imd10k_pct", "%"),
]

RMAA_UNITS = {"fr_pos_db": "dB", "fr_neg_db": "dB", "fr_dev_db": "dB"}
RMAA_UNITS.update({k: u for _, k, u in RMAA_ROWS if k != "fr"})

RMAA_LABELS = {
    "fr_dev_db": "RMAA frequency response deviation (largest of + / -)",
    "fr_pos_db": "RMAA frequency response, upper deviation",
    "fr_neg_db": "RMAA frequency response, lower deviation",
    "noise_dba": "RMAA noise level, A-weighted",
    "dynamic_range_dba": "RMAA dynamic range, A-weighted",
    "thd_pct": "RMAA THD",
    "thdn_dba": "RMAA THD + noise, A-weighted",
    "imdn_pct": "RMAA IMD + noise",
    "crosstalk_db": "RMAA stereo crosstalk",
    "imd10k_pct": "RMAA IMD at 10 kHz (swept)",
}


class RmaaFormatError(ValueError):
    pass


@dataclass
class RmaaReport:
    path: Path
    values: dict[str, float]                 # key -> value (units: RMAA_UNITS)
    raw: dict[str, str]                      # original label -> original text
    info: dict[str, str] = field(default_factory=dict)   # e.g. "Sampling mode"
    fr_band: str | None = None               # e.g. "from 40 Hz to 15 kHz"
    warnings: list[str] = field(default_factory=list)

    def unit(self, key: str) -> str:
        return RMAA_UNITS.get(key, "")


_NUM = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def _num(text) -> float | None:
    if isinstance(text, (int, float)) and not pd.isna(text):
        return float(text)
    m = _NUM.search(str(text).replace("−", "-"))
    return float(m.group(0)) if m else None


def read_rmaa_report(path: str | Path) -> RmaaReport:
    """Read the summary values of an RMAA HTML report."""
    path = Path(path)
    try:
        tables = pd.read_html(path, flavor="lxml")
    except ValueError as e:
        raise RmaaFormatError(f"{path.name}: no HTML table found ({e})") from e
    values, raw, info, warnings = {}, {}, {}, []
    fr_band = None
    for t in tables:
        t = t.astype(str)
        if t.shape[1] < 2:
            continue
        for _, row in t.iterrows():
            label = str(row.iloc[0]).strip()
            low = label.lower().rstrip(":").strip()
            if low in ("", "nan", "test"):
                continue
            cells = [c for c in row.iloc[1:].tolist() if c not in ("nan", "")]
            if not cells:
                continue
            matched = False
            for pat, key, _unit in RMAA_ROWS:
                if not re.search(pat, low):
                    continue
                matched = True
                if key in values or ("fr_dev_db" in values and key == "fr"):
                    break
                if len(cells) > 2 and _num(cells[1]) is not None:
                    warnings.append(f"'{label}': several value columns (comparison report); first one used")
                text = cells[0]
                raw[label] = text
                if key == "fr":
                    nums = [float(x) for x in _NUM.findall(text.replace("−", "-"))]
                    if not nums:
                        break
                    pos = max(nums)
                    neg = min(nums)
                    values["fr_pos_db"] = pos
                    values["fr_neg_db"] = neg
                    values["fr_dev_db"] = max(abs(pos), abs(neg))
                    m = re.search(r"\((.*?)\)", label)
                    fr_band = m.group(1) if m else None
                else:
                    v = _num(text)
                    if v is not None:
                        values[key] = v
                break
            if not matched and len(cells) == 1:
                info[label.rstrip(":").strip()] = cells[0]
    if not values:
        raise RmaaFormatError(f"{path.name}: no RMAA summary rows recognised")
    return RmaaReport(path, values, raw, info, fr_band, warnings)
