"""Import of REW (Room EQ Wizard) text exports.

REW writes three kinds of text export that this kit uses:

* ``File > Export > Export measurement as text``  -> frequency response
  (columns ``Freq(Hz) SPL(dB) Phase(degrees)``; the level column may also be
  called ``dBFS``, ``dBu``, ``dBV`` or ``dB`` depending on the calibration),
* ``File > Export > Export RTA as text`` (from the RTA window) -> spectrum
  (``Freq(Hz)`` and one level column per bin),
* ``File > Export > Export distortion as text`` -> distortion versus frequency
  (``Freq(Hz) Fundamental(dB) THD(%) Noise(%) H2(%) H3(%) ...``; REW can also
  give THD and harmonics in dB).

All three share the same layout: comment lines starting with ``*`` (some of
them ``* Key: value`` metadata, the last one the column header), then numeric
rows separated by blanks, tabs or commas.  The numeric part is read with
``pandas.read_csv``; only the header line is split here.

Every reader returns plain numpy arrays with explicit units, so other phases
(e.g. ``sim/validation``) can use them without knowing the file format.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

# Equivalent noise bandwidth in FFT bins for the windows REW offers.  Used to
# turn a sine-calibrated spectrum into band power (noise integration).
WINDOW_ENBW_BINS = {
    "rectangular": 1.000,
    "hann": 1.500,
    "hanning": 1.500,
    "hamming": 1.363,
    "blackman": 1.727,
    "blackman-harris 4": 2.004,
    "blackman-harris-4": 2.004,
    "bh4": 2.004,
    "blackman-harris 7": 2.631,
    "blackman-harris-7": 2.631,
    "bh7": 2.631,
    "flat top": 3.770,
    "flattop": 3.770,
}

LEVEL_UNITS = ("dBFS", "dBu", "dBV", "dBr", "dBSPL", "dB")


class RewFormatError(ValueError):
    """Raised when a file does not look like a REW text export."""


@dataclass
class RewExport:
    """Raw content of a REW text export."""

    path: Path
    kind: str                      # "fr", "spectrum", "dist" or "unknown"
    meta: dict[str, str]           # "* Key: value" comment lines
    comments: list[str]            # all comment lines without the "*"
    columns: list[str]             # column names as written by REW
    units: list[str]               # unit of each column ("Hz", "dB", "%", ...)
    data: pd.DataFrame             # numeric data, one column per name

    @property
    def freq_hz(self) -> np.ndarray:
        return self.data.iloc[:, 0].to_numpy(float)

    def find(self, *keywords: str) -> str | None:
        """Name of the first column whose name contains one of the keywords."""
        for kw in keywords:
            for c in self.columns:
                if kw.lower() in c.lower():
                    return c
        return None


@dataclass
class FrequencyResponse:
    freq_hz: np.ndarray
    level_db: np.ndarray
    phase_deg: np.ndarray | None
    unit: str                      # unit of level_db, e.g. "dB", "dBu", "dBFS"
    meta: dict[str, str] = field(default_factory=dict)
    path: Path | None = None


@dataclass
class Spectrum:
    freq_hz: np.ndarray
    level_db: np.ndarray           # sine-calibrated level per bin
    unit: str                      # "dBFS", "dBu", "dBV" or "dB" (unknown reference)
    window: str | None
    enbw_bins: float | None        # None if the window is unknown
    meta: dict[str, str] = field(default_factory=dict)
    path: Path | None = None

    @property
    def bin_hz(self) -> float:
        return float(np.median(np.diff(self.freq_hz)))

    def is_linear(self, tol: float = 0.01) -> bool:
        d = np.diff(self.freq_hz)
        return bool(np.all(np.abs(d - np.median(d)) <= tol * np.median(d)))


@dataclass
class Distortion:
    freq_hz: np.ndarray
    fundamental_db: np.ndarray | None
    fundamental_unit: str | None
    thd_pct: np.ndarray | None
    noise_pct: np.ndarray | None
    thdn_pct: np.ndarray | None
    harmonics_pct: dict[int, np.ndarray] = field(default_factory=dict)
    meta: dict[str, str] = field(default_factory=dict)
    path: Path | None = None


_UNIT_RE = re.compile(r"\(([^)]*)\)")


def _split_header(line: str, ncols: int) -> list[str]:
    """Split REW's column header into names, e.g.
    ``Freq(Hz) SPL(dB) Phase(degrees)`` or ``Freq(Hz), Fundamental (dB), THD (%)``."""
    line = line.strip()
    if "," in line or "\t" in line:
        parts = [p.strip() for p in re.split(r"[,\t]", line) if p.strip()]
    else:
        # a new name starts where whitespace is followed by a letter
        parts = [p.strip() for p in re.split(r"\s+(?=[A-Za-z])", line) if p.strip()]
    if len(parts) != ncols:
        parts = [f"col{i}" for i in range(ncols)]
        if ncols >= 1:
            parts[0] = "Freq(Hz)"
    return parts


def _unit_of(name: str) -> str:
    m = _UNIT_RE.search(name)
    if m:
        return m.group(1).strip()
    for u in LEVEL_UNITS:
        if name.strip().lower() == u.lower():
            return u
    return ""


def _guess_kind(path: Path, columns: list[str], meta: dict[str, str]) -> str:
    stem = path.stem.lower()
    for k in ("spectrum", "dist", "fr"):
        if stem.endswith("__" + k) or stem.endswith("_" + k):
            return k
    joined = " ".join(columns).lower()
    if "thd" in joined or re.search(r"\bh2\b", joined):
        return "dist"
    if "phase" in joined:
        return "fr"
    mk = " ".join(meta).lower()
    if "fft" in mk or "window" in mk or "rta" in mk or "averag" in mk:
        return "spectrum"
    return "unknown"


def read_rew_text(path: str | Path) -> RewExport:
    """Read any REW text export into a :class:`RewExport`."""
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    comments, meta = [], {}
    for raw in text.splitlines():
        s = raw.strip()
        if not s.startswith("*"):
            continue
        c = s.lstrip("*").strip()
        comments.append(c)
        m = re.match(r"^([A-Za-z][^:]{0,60}):\s*(.*)$", c)
        if m and not c.lower().startswith("freq"):
            meta[m.group(1).strip()] = m.group(2).strip()
    try:
        df = pd.read_csv(path, comment="*", sep=r"[\s,;]+", engine="python",
                         header=None, skip_blank_lines=True)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as e:
        raise RewFormatError(f"{path.name}: no numeric data ({e})") from e
    df = df.dropna(axis=1, how="all")
    try:
        df = df.astype(float)
    except ValueError as e:
        raise RewFormatError(
            f"{path.name}: non-numeric data; export with '.' as decimal separator ({e})") from e
    if df.shape[1] < 2 or df.shape[0] < 3:
        raise RewFormatError(f"{path.name}: expected at least 2 columns and 3 rows")
    header = next((c for c in reversed(comments) if c.lower().startswith("freq")), "")
    columns = _split_header(header, df.shape[1]) if header else (
        ["Freq(Hz)"] + [f"col{i}" for i in range(1, df.shape[1])])
    df.columns = columns
    units = [_unit_of(c) for c in columns]
    kind = _guess_kind(path, columns, meta)
    return RewExport(path, kind, meta, comments, columns, units, df)


def _level_unit(name: str, unit: str, meta: dict[str, str], default: str = "dB") -> str:
    for u in ("dBFS", "dBu", "dBV", "dBr"):
        if u.lower() in name.lower() or u.lower() == unit.lower():
            return u
    for k, v in meta.items():
        if k.lower() in ("units", "unit", "level units", "y units"):
            for u in ("dBFS", "dBu", "dBV", "dBr"):
                if u.lower() in v.lower():
                    return u
    return default


def read_frequency_response(path: str | Path) -> FrequencyResponse:
    """REW 'Export measurement as text' -> frequency (Hz), level (dB), phase (deg)."""
    r = read_rew_text(path)
    lvl = r.columns[1]
    ph = r.find("phase")
    return FrequencyResponse(
        freq_hz=r.freq_hz,
        level_db=r.data[lvl].to_numpy(float),
        phase_deg=r.data[ph].to_numpy(float) if ph else None,
        unit=_level_unit(lvl, r.units[1], r.meta),
        meta=r.meta, path=r.path)


def window_enbw(name: str | None) -> float | None:
    if not name:
        return None
    key = name.strip().lower()
    if key in WINDOW_ENBW_BINS:
        return WINDOW_ENBW_BINS[key]
    for k, v in WINDOW_ENBW_BINS.items():
        if key.startswith(k):
            return v
    return None


def read_spectrum(path: str | Path, default_window: str | None = None,
                  default_unit: str = "dB") -> Spectrum:
    """REW 'Export RTA as text' -> frequency (Hz), sine-calibrated level per bin.

    The FFT window is taken from a ``* Window: ...`` header line if present,
    else from ``default_window``.  The level unit comes from the header if it
    names dBFS / dBu / dBV, else ``default_unit``.
    """
    r = read_rew_text(path)
    window = None
    for k, v in r.meta.items():
        if "window" in k.lower():
            window = v
    if window is None:
        for c in r.comments:
            m = re.search(r"window\W+([A-Za-z][A-Za-z0-9 \-]*)", c, re.I)
            if m:
                window = m.group(1).strip()
    window = window or default_window
    lvl = r.columns[1]
    return Spectrum(
        freq_hz=r.freq_hz,
        level_db=r.data[lvl].to_numpy(float),
        unit=_level_unit(lvl, r.units[1], r.meta, default=default_unit),
        window=window, enbw_bins=window_enbw(window),
        meta=r.meta, path=r.path)


def _to_pct(values: np.ndarray, unit: str) -> np.ndarray:
    if unit.strip() == "%":
        return values
    # dB relative to the fundamental
    return 100.0 * 10.0 ** (values / 20.0)


def read_distortion(path: str | Path) -> Distortion:
    """REW 'Export distortion as text' -> THD, noise, THD+N and H2..Hn in % vs frequency."""
    r = read_rew_text(path)
    out = Distortion(freq_hz=r.freq_hz, fundamental_db=None, fundamental_unit=None,
                     thd_pct=None, noise_pct=None, thdn_pct=None, meta=r.meta, path=r.path)
    for name, unit in zip(r.columns[1:], r.units[1:]):
        key = re.sub(r"\(.*?\)", "", name).strip().lower().replace(" ", "")
        vals = r.data[name].to_numpy(float)
        if key.startswith("fund"):
            out.fundamental_db, out.fundamental_unit = vals, unit or "dB"
        elif key in ("thd+n", "thdn", "thd+noise"):
            out.thdn_pct = _to_pct(vals, unit)
        elif key == "thd":
            out.thd_pct = _to_pct(vals, unit)
        elif key.startswith("noise") or key == "n":
            out.noise_pct = _to_pct(vals, unit)
        else:
            m = re.fullmatch(r"h(\d+)", key)
            if m:
                out.harmonics_pct[int(m.group(1))] = _to_pct(vals, unit)
    if out.thd_pct is None and out.harmonics_pct:
        out.thd_pct = np.sqrt(sum(h ** 2 for h in out.harmonics_pct.values()))
    if out.thdn_pct is None and out.thd_pct is not None and out.noise_pct is not None:
        out.thdn_pct = np.sqrt(out.thd_pct ** 2 + out.noise_pct ** 2)
    return out
