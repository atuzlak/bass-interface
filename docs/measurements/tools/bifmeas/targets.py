"""Targets of docs/10_test_plan.md and their evaluation for one device.

``targets.csv`` (next to this package) is the single source of the targets:
the templates, the unit report and the comparison all read it.

Columns: id, section, quantity, condition, target (text), lo, hi (numeric
limits, blank = open), unit, auto (metric computed from raw files, blank =
manual entry), files (which raw files feed the metric), scope (all = every
unit, unit1 = first unit only, test plan §9.2), compare (y = also a column of
the comparison), source (where the limit comes from).

Auto metrics
------------
``fr_rel@F``      REW frequency response, level at F Hz minus level at 1 kHz [dB]
``fr_peak``       largest rise above the 1 kHz level, 20 Hz – 24 kHz [dB]
``noise_dbu``     REW spectrum, integrated 20 Hz – 20 kHz, unweighted [dBu]
``noise_uv``      same in µV RMS
``ein``           noise_dbu minus the gain to that output (params.ein_gain_db) [dBu]
``thdn_pct@F``    THD+N of the tone near F Hz, 20 Hz – 20 kHz [%] (spectrum or REW distortion)
``thd_pct@F``     THD (H2–H9) at F Hz [%];  ``thd_db@F`` the same in dB
``spur_dbfs`` / ``spur_dbu``  highest bin 20 Hz – 20 kHz, nothing excluded (idle channel:
                  hum and whine count)
``spur_dbu+stim`` same, but the stimulus named in the file's condition (``10khz-...-tone``)
                  and its harmonics are excluded
``a|b``           try metric a, fall back to b (e.g. REW spectrum first, RMAA second)

Noise metrics integrate everything in the band (hum included) and skip only files whose
condition names a stimulus; skipped and unreadable files are always listed in the notes.
Absolute levels are corrected by ``params.path_gain_db[<path>]`` (e.g. a 10:1 divider).
``rmaa:<key>``    value from an RMAA report (keys in bifmeas.rmaa.RMAA_UNITS)

When several files match, every file is evaluated and the worst one (least
margin to the limits) is reported; all values are listed in the notes.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import analysis as an
from .device import Device, RawFile
from .rew import read_distortion, read_frequency_response, read_spectrum
from .rmaa import read_rmaa_report

TOOLS_DIR = Path(__file__).resolve().parent.parent
TARGETS_CSV = TOOLS_DIR / "targets.csv"
COMPARE_CSV = TOOLS_DIR / "compare_metrics.csv"

STATUSES = ("PASS", "FAIL", "OPEN", "RECORDED", "CHECK")


def load_targets(path: str | Path = TARGETS_CSV) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in ("lo", "hi"):
        df[c] = pd.to_numeric(df[c].replace("", np.nan), errors="raise")
    if df["id"].duplicated().any():
        raise ValueError(f"duplicate target ids: {df['id'][df['id'].duplicated()].tolist()}")
    return df


def load_compare_metrics(path: str | Path = COMPARE_CSV) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def fmt(v: float | None) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if abs(v) >= 1000:
        return f"{v:.1f}"
    if v != 0 and abs(v) < 1e-3:
        return np.format_float_positional(v, precision=2, fractional=False, trim="-")
    return f"{v:.4g}"


_NUM_START = re.compile(r"^\s*([-+−]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)")


def parse_number(text: str) -> float | None:
    m = _NUM_START.match(str(text))
    if not m:
        return None
    return float(m.group(1).replace("−", "-").replace(",", "."))


def judge(value: float, lo: float, hi: float) -> str | None:
    """PASS / FAIL against the limits, None if there are no limits."""
    has_lo, has_hi = not math.isnan(lo), not math.isnan(hi)
    if not (has_lo or has_hi):
        return None
    ok = (not has_lo or value >= lo) and (not has_hi or value <= hi)
    return "PASS" if ok else "FAIL"


def margin(value: float, lo: float, hi: float) -> float:
    m = math.inf
    if not math.isnan(lo):
        m = min(m, value - lo)
    if not math.isnan(hi):
        m = min(m, hi - value)
    return m


# ----------------------------------------------------------------- metrics
@lru_cache(maxsize=256)
def _fr(path: Path):
    return read_frequency_response(path)


@lru_cache(maxsize=256)
def _sp(path: Path, window, unit):
    return read_spectrum(path, default_window=window, default_unit=unit)


@lru_cache(maxsize=256)
def _dist(path: Path):
    return read_distortion(path)


@lru_cache(maxsize=64)
def _rmaa(path: Path):
    return read_rmaa_report(path)


def spectrum_of(dev: Device, rf: RawFile):
    return _sp(rf.path, dev.analysis("fft_window"), dev.analysis("spectrum_unit", "dB"))


_FREQ_TOKEN = re.compile(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)(k?)hz")


def stimulus_hz(rf: RawFile) -> float | None:
    """Stimulus frequency declared in the file name's condition ('10khz-m1dbfs-tone' -> 10000).
    A file is a stimulus file only if its condition contains 'tone' or a frequency token."""
    m = _FREQ_TOKEN.search(rf.condition)
    if m:
        return float(m.group(1)) * (1000.0 if m.group(2) else 1.0)
    if "tone" in rf.condition.split("-"):
        raise an.MetricError(f"{rf.path.name}: condition says 'tone' but names no frequency "
                             "(e.g. 10khz-m1dbfs-tone)")
    return None


def path_gain_db(dev: Device, rf: RawFile) -> float:
    """Gain between the device output and the reference input for this signal path
    (params.path_gain_db, e.g. "hp-l" = -20.0 for a 10:1 divider); 0 if not set."""
    table = dev.param("path_gain_db", {}) or {}
    return float(table.get(rf.signal_path, 0.0))


def _spectrum_dbu(dev: Device, rf: RawFile, level_db: float, unit: str) -> float:
    """Absolute level at the device output in dBu (calibration and path gain applied)."""
    if unit.lower() == "dbfs" and rf.signal_path.startswith("rec"):
        raise an.MetricError(f"{rf.path.name}: dBFS of the device's own recording "
                             "cannot be converted to dBu")
    return float(an.to_dbu(level_db, unit, dev.setup("reference_dbu_at_0dbfs"))) - path_gain_db(dev, rf)


def compute_metric(metric: str, dev: Device, rf: RawFile) -> tuple[float, str]:
    """(value, note) of one auto metric for one raw file (raises MetricError / NotApplicable)."""
    name, _, arg = metric.partition("@")
    if name.startswith("rmaa:"):
        if rf.kind != "rmaa":
            raise an.NotApplicable("not an RMAA report")
        key = name.split(":", 1)[1]
        rep = _rmaa(rf.path)
        if key not in rep.values:
            raise an.MetricError(f"{rf.path.name}: RMAA value '{key}' missing")
        note = "A-weighted RMAA value" if key.endswith("_dba") else ""
        return rep.values[key], note
    if name in ("fr_rel", "fr_peak"):
        if rf.kind != "fr":
            raise an.NotApplicable("not a frequency response")
        fr = _fr(rf.path)
        return (an.fr_relative(fr, float(arg)) if name == "fr_rel" else an.fr_peak(fr)), ""
    if name in ("thdn_pct", "thd_pct", "thd_db", "thdn_db"):
        f0 = float(arg)
        if rf.kind == "dist":
            d = _dist(rf.path)
            series = d.thdn_pct if name.startswith("thdn") else d.thd_pct
            if series is None:
                raise an.NotApplicable("distortion export lacks this column")
            v = an.level_at(d.freq_hz, series, f0)
        elif rf.kind == "spectrum":
            r = an.thd_thdn(spectrum_of(dev, rf), expected_hz=f0)
            v = r.thdn_pct if name.startswith("thdn") else r.thd_pct
        else:
            raise an.NotApplicable("needs a spectrum or distortion export")
        return (float(an.pct_to_db(v)) if name.endswith("_db") else float(v)), ""
    if name in ("noise_dbu", "noise_uv", "ein"):
        if rf.kind != "spectrum":
            raise an.NotApplicable("needs a spectrum")
        if stimulus_hz(rf) is not None:
            raise an.NotApplicable("stimulus file (tone named in the condition), not a noise measurement")
        sp = spectrum_of(dev, rf)
        dbu = _spectrum_dbu(dev, rf, an.noise_level(sp), sp.unit)
        lf, ll = an.max_spur(sp)
        note = f"largest line {fmt(_spectrum_dbu(dev, rf, ll, sp.unit))} dBu at {lf:.0f} Hz"
        g = path_gain_db(dev, rf)
        if g:
            note += f"; path gain {fmt(g)} dB removed"
        if name == "noise_dbu":
            return dbu, note
        if name == "noise_uv":
            return float(an.dbu_to_v(dbu) * 1e6), note
        gain = dev.param(f"ein_gain_db_{rf.test}", dev.param("ein_gain_db"))
        if gain is None:
            raise an.MetricError("EIN needs params.ein_gain_db (gain from the input to "
                                 "this output, measured as A2-max plus line loss)")
        return dbu - float(gain), note
    if name in ("spur_dbfs", "spur_dbu", "spur_dbfs+stim", "spur_dbu+stim"):
        if rf.kind != "spectrum":
            raise an.NotApplicable("needs a spectrum")
        sp = spectrum_of(dev, rf)
        excl = stimulus_hz(rf) if name.endswith("+stim") else None
        f, lvl = an.max_spur(sp, exclude_hz=excl)
        note = f"at {f:.0f} Hz" + (f"; stimulus {excl:g} Hz and harmonics excluded" if excl else "")
        if name.startswith("spur_dbfs"):
            if sp.unit.lower() != "dbfs":
                raise an.MetricError(f"{rf.path.name}: spectrum is in {sp.unit}, dBFS needed")
            return lvl, note
        return _spectrum_dbu(dev, rf, lvl, sp.unit), note
    raise ValueError(f"unknown metric '{metric}'")


@dataclass
class Evaluation:
    measured: str
    value: float
    status: str
    source: str
    notes: str


def evaluate_target(t: pd.Series, dev: Device) -> Evaluation:
    lo, hi = float(t["lo"]), float(t["hi"])
    man = dev.manual_entry(t["id"])
    if man is not None:
        text = str(man.get("measured", "")).strip()
        st_in = str(man.get("status", "")).strip().upper()
        notes = str(man.get("notes", "")).strip()
        v = parse_number(text)
        status = judge(v, lo, hi) if v is not None else None
        if status and st_in in ("PASS", "FAIL") and st_in != status:
            notes = (notes + "; " if notes else "") + f"status entered as {st_in}, limits give {status}"
        if status is None:
            status = st_in if st_in in STATUSES else ("RECORDED" if text else "CHECK")
        return Evaluation(text, v if v is not None else math.nan, status, "manual", notes)
    if t["auto"] and t["files"]:
        files = dev.files_for(t["files"])
        unused = []
        # several metrics separated by '|': the first one that yields a value is used
        for metric in t["auto"].split("|"):
            vals, errs, skipped = [], [], []
            for rf in files:
                try:
                    v, note = compute_metric(metric, dev, rf)
                    vals.append((v, rf, note))
                except an.NotApplicable as e:
                    skipped.append(f"{rf.path.name} ({e})")
                except (an.MetricError, OSError, ValueError) as e:
                    errs.append(f"{rf.path.name}: {e}")
            unused += skipped
            if not vals and not errs:
                continue
            has_lim = not (math.isnan(lo) and math.isnan(hi))
            if errs:
                status = "CHECK"            # a file that cannot be evaluated is never dropped
            elif vals:
                status = "RECORDED"
            if vals:
                worst_v, worst_f, _ = min(vals, key=lambda x: margin(x[0], lo, hi)) if has_lim else vals[0]
                if not errs:
                    status = judge(worst_v, lo, hi) or "RECORDED"
                elif judge(worst_v, lo, hi) == "FAIL":
                    status = "FAIL"
                parts = [f"{rf.path.name}: {fmt(v)}" + (f" ({n})" if n else "") for v, rf, n in vals]
                notes = (f"worst of {len(vals)}: " if len(vals) > 1 else "") + "; ".join(parts)
                measured = fmt(worst_v)
            else:
                worst_v, measured, notes = math.nan, "", ""
            if errs:
                notes += (" | " if notes else "") + "not evaluated: " + "; ".join(errs)
            if skipped:
                notes += (" | " if notes else "") + "not used: " + "; ".join(skipped)
            return Evaluation(measured, worst_v, status, f"auto ({metric})", notes)
        if unused:
            return Evaluation("", math.nan, "CHECK", f"auto ({t['auto']})",
                              "no applicable file; not used: " + "; ".join(unused))
    return Evaluation("", math.nan, "OPEN", "", "")


def evaluate(dev: Device, targets: pd.DataFrame | None = None) -> pd.DataFrame:
    """Evaluate every target for one device; one row per target."""
    targets = load_targets() if targets is None else targets
    rows = []
    for _, t in targets.iterrows():
        e = evaluate_target(t, dev)
        rows.append({**t.to_dict(), "measured": e.measured, "value": e.value,
                     "status": e.status, "via": e.source, "notes": e.notes})
    return pd.DataFrame(rows)


def extra_values(dev: Device, target_ids) -> dict[str, tuple[float | None, str, str]]:
    """manual.csv rows that are not targets (facts such as F.price_chf):
    id -> (number or None, text, notes)."""
    out = {}
    known = set(target_ids)
    for _, r in dev.manual.iterrows():
        tid = str(r["id"]).strip()
        if not tid or tid in known or not str(r["measured"]).strip():
            continue
        out[tid] = (parse_number(r["measured"]), str(r["measured"]).strip(), str(r.get("notes", "")))
    return out


def rmaa_values(dev: Device, group: str = "RMAA") -> tuple[dict[str, float], list[str]]:
    """Values of the device's RMAA loopback report(s) (first file of the group)."""
    files = dev.files_for(group, kinds=("rmaa",))
    if not files:
        return {}, []
    rep = _rmaa(files[0].path)
    return dict(rep.values), [f.path.name for f in files]
