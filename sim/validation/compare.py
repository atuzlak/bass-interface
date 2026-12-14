#!/usr/bin/env python3
"""bass-(inter)face prototype v1 - simulation vs measurement.

    .venv/bin/python sim/validation/compare.py docs/measurements/unit01 [--sim sim/validation/out] [--out DIR]

Reads the simulation results of run_all.py (sim_metrics.csv, nominal curves, Monte Carlo band files) and a measured
device folder of the measurement kit (device.toml, manual.csv, raw/ REW and RMAA exports) through the kit's own API
(docs/measurements/tools/bifmeas: readers, metrics, path gain, EIN gain, calibration), and writes into --out
(default <device>/sim_compare/):

    report.md     metric | simulation | band | measured | deviation | verdict (+ notes), per-frequency summaries,
                  the measured values of what is NOT simulated (converters, USB, hum: data sheets / measurement only)
    compare.csv   the same rows, machine-readable
    deviation__<file>.csv   per-frequency deviations (frequency responses, noise density per 1/3 octave)
    plots/*.png   overlays: simulation nominal, Monte Carlo band, measurement; points outside the band in red

Verdicts:  INSIDE (within the Monte Carlo band) | WITHIN ALLOWANCE (within band +/- measurement allowance) |
           OUTSIDE (flagged) | CONSISTENT (floor / ceiling / target metrics: on the expected side of the model bound,
           or within the test-plan window) | NOT SIMULATED (measured under a condition that is not simulated) |
           NOT COMPARED / NOT EVALUATED (curve file without a comparison, with the reason) | NOT MEASURED
manual.csv may carry an optional 'condition' column (e.g. 5v0, gain-max); '... mA at 5.0 V' is read as 5v0.
Exit code: 0; with --strict 1 if any row is OUTSIDE.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from simval import metrics, rewcsv  # noqa: E402
from simval.core import ROOT  # noqa: E402

sys.path.insert(0, str(ROOT / "docs/measurements/tools"))
import bifmeas  # noqa: E402
from bifmeas import analysis as an  # noqa: E402
from bifmeas import targets as tg  # noqa: E402

FR_BAND = (10.0, 20000.0)          # frequency range compared point by point
FR_ALLOW = 0.1                     # dB, per-point allowance of frequency responses (C-V05)
DENSITY_ALLOW = 1.5                # dB, per-1/3-octave allowance of noise density
SIM_PATH = {"line-l": "line-l", "line-r": "line-l", "hp-l": "hp-l", "hp-r": "hp-l", "xlr": "xlr",
            "rec-ch1": "rec-ch1", "rec-ch2": "rec-ch2"}
CURVE_TESTS = ("A7", "A8", "A9", "A20")
NOISE_TESTS = ("A4", "A5", "A12", "A17")
# Condition of a manual reading for metrics simulated under several conditions (targets.csv "condition" column).
MANUAL_COND = {"A7-20kHz": "gain-max"}
NOT_SIM_REASONS = [  # (ID prefix, reason) - first match wins
    ("A11-ch1", "recording-path THD: PCM1808 not simulated (data sheet −93 dB)"),
    ("A13", "recording path: PCM1808 not simulated (data sheet 99 dB(A), −93 dB); RMAA"),
    ("A14", "playback path: PCM5102A not simulated (data sheet 112 dB)"),
    ("A20-Zout", "sim/lf_response.cir di_zout_ohm (183 Ω), not swept here"),
    ("A21", "DI with phantom power: estimate in docs/04 §5, not simulated"),
    ("A22", "mono routing: L = R by construction (one channel simulated)"),
    ("A23", "sim/lf_response.cir mix_leak_31hz_db / mix_leak_dacoff_db, not swept here"),
    ("A24", "sim/mute.cir mute_line_db (−82 dB), not swept here"),
    ("A25", "meter: sim/meter_detector.cir, not swept here (thresholds in dBFS of the ADC)"),
    ("A26", "loopback channels: ADC, not simulated"),
    ("N1", "converter idle tones / crosstalk: layout and converters, not simulated"),
    ("N2", "meter-into-monitor crosstalk: layout, not simulated"),
    ("N3", "ADC clock jitter: not simulated"),
    ("N4", "DAC-side spurs: DAC / firmware, not simulated"),
    ("N5", "USB whine / switching tones: not simulated"),
    ("N6", "ground-loop hum: set-up, not simulated"), ("N7", "DI ground lift: set-up, not simulated"),
    ("2.3", "inrush: sim/inrush.cir (i_ramp_peak_ma, q_excess_uc), not swept here"),
    ("2.", "bring-up procedure (current limit, converter stability): not simulated"),
    ("3.1-8V2-4V5", "rails at 4.5 V under load: sim/rails.cir low corner, not swept here"),
    ("3.1-7V8N-4V5", "rails at 4.5 V under load: sim/rails.cir low corner, not swept here"),
    ("3.1", "rail from a regulator / the converter: data sheets (converter behavioural only)"),
    ("3.2", "ripple at the pins: layout and switching, not simulated"),
    ("3.5-chatter", "hysteresis = 3.5-rise − 3.5-fall of the pop deck (0.25 V); chattering itself not simulated"),
    ("3.", "USB, clocks: not simulated"), ("4.", "USB / firmware: not simulated"),
    ("5.3", "plug contacts / firmware events: not simulated"),
    ("5.4-pad", "pad current at the buffer limit: estimate (+13 mA), not simulated"),
    ("5.4-short", "thermal: not simulated"), ("5.4-box", "thermal: not simulated"),
    ("5.4-suspend", "USB suspend: firmware / host, not simulated"),
    ("5.4", "power-bank / standalone behaviour: not simulated"),
    ("1.", "visual and unpowered checks"), ("6.", "mechanics, bonding"), ("8-", "EMC: not simulated"),
    ("FW", "firmware: not simulated"), ("FO", "firmware: not simulated"),
]


def not_simulated_reason(tid: str) -> str:
    return next((r for p, r in NOT_SIM_REASONS if tid.startswith(p)), "not simulated")


# ----------------------------------------------------------------------------------------------- helpers
def fnum(v, unit=""):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "–"
    a = abs(v)
    s = (f"{v:.3g}" if a < 1e-3 and a != 0 else f"{v:.4f}" if a < 0.1 else f"{v:.3f}" if a < 10
         else f"{v:.2f}" if a < 1000 else f"{v:.0f}")
    return f"{s} {unit}".strip()


def third_octave_bands(lo=20.0, hi=20000.0):
    centres = 1000.0 * 2.0 ** (np.arange(-17, 14) / 3.0)
    c = centres[(centres >= lo * 0.99) & (centres <= hi * 1.01)]
    return [(x, x * 2 ** (-1 / 6), x * 2 ** (1 / 6)) for x in c]


def sim_density_band(f, dbu_rthz, f1, f2):
    """mean power density of a log-gridded density curve between f1 and f2, as dBu/rtHz"""
    ff = np.logspace(math.log10(f1), math.log10(f2), 200)
    p = 10 ** (np.interp(np.log10(ff), np.log10(f), dbu_rthz) / 10)
    return 10 * math.log10(np.trapezoid(p, ff) / (f2 - f1))


class Sim:
    def __init__(self, d: Path):
        self.dir = d
        self.m = pd.read_csv(d / "sim_metrics.csv", keep_default_na=False,
                             dtype={"condition": str, "id": str})
        for c in ("nominal", "min", "median", "max", "allowance", "target_lo", "target_hi"):
            self.m[c] = pd.to_numeric(self.m[c], errors="coerce")
        self.info = json.loads((d / "run_info.json").read_text()) if (d / "run_info.json").is_file() else {}

    def rows(self, tid):
        return self.m[self.m["id"] == tid]

    def pick(self, tid, cond):
        """Sim row for a measured condition (review m1 / m2: never a union of conditions).

        1. the row with exactly this condition;
        2. the unconditioned row ('' = the condition the test plan names), or the only row if the measurement
           carries no condition (manual reading of a single-condition metric);
        3. for a manual reading of a multi-condition metric: the condition targets.csv names (MANUAL_COND);
        otherwise (None, reason): the measurement is reported as 'not simulated: condition X'."""
        r = self.rows(tid)
        if r.empty:
            return None, "no simulated metric"
        conds = list(r["condition"])
        ex = r[r["condition"] == cond]
        if not ex.empty:
            return ex.iloc[0].to_dict(), ""
        if "" in conds and (cond == "" or len(conds) == 1):
            return r[r["condition"] == ""].iloc[0].to_dict(), ""
        if cond == "" and len(conds) == 1:
            return r.iloc[0].to_dict(), ""
        if cond == "" and MANUAL_COND.get(tid) in conds:
            row = r[r["condition"] == MANUAL_COND[tid]].iloc[0].to_dict()
            return row, f"manual reading judged at '{MANUAL_COND[tid]}' (targets.csv condition)"
        if cond == "":
            return None, ("not simulated: the manual reading names no condition; add a 'condition' column to "
                          "manual.csv with one of " + ", ".join(c or "''" for c in conds))
        return None, f"not simulated: condition {cond} (simulated: {', '.join(c or chr(39) * 2 for c in conds)})"


def judge(kind, v, s, tid):
    """-> verdict, deviation, note"""
    allow = metrics.allowance(tid, s["nominal"])
    lo, hi = s["min"], s["max"]
    dev = v - s["nominal"]
    tlo, thi = s.get("target_lo", math.nan), s.get("target_hi", math.nan)
    if kind == "target":
        if (math.isfinite(tlo) and v < tlo) or (math.isfinite(thi) and v > thi):
            return "OUTSIDE", dev, f"outside the test-plan window {fnum(tlo)} … {fnum(thi)}"
        return "CONSISTENT", dev, ("within the test-plan window; the simulated value is one taper point, the knob "
                                   "setting and the taper are not toleranced")
    if kind == "band":
        if lo <= v <= hi:
            return "INSIDE", dev, ""
        if lo - allow <= v <= hi + allow:
            return "WITHIN ALLOWANCE", dev, f"allowance ±{fnum(allow)}"
        out = v - hi if v > hi else v - lo
        return "OUTSIDE", dev, f"{fnum(out)} beyond the band edge (allowance ±{fnum(allow)})"
    if kind == "floor":
        if math.isfinite(thi) and v > thi:
            return "OUTSIDE", dev, f"above the test-plan limit {fnum(thi)}; the model has no intrinsic distortion / interference, the excess is real"
        if math.isfinite(tlo) and v < tlo:
            return "OUTSIDE", dev, f"below the test-plan limit {fnum(tlo)}"
        if v < lo:
            return "CONSISTENT", dev, ("below the model value (its MOSFET junction-capacitance distortion is an "
                                       "estimate), within the test-plan limit")
        return "CONSISTENT", dev, f"{v / max(s['nominal'], 1e-12):.1f} × the model value, within the test-plan limit"
    if kind == "ceiling":
        if v <= hi + allow:
            return "CONSISTENT", dev, "at or below the pessimistic model bound"
        return "OUTSIDE", dev, f"{fnum(v - hi)} above the pessimistic model bound"
    return "n/a", dev, ""


# ----------------------------------------------------------------------------------------------- measured values
def manual_condition(row: dict) -> str:
    """Condition of a manual.csv reading: an optional 'condition' column (kit file-name style, e.g. 5v0, gain-max),
    else a supply voltage written with the value ('251 mA at 5.0 V', the kit README's own example)."""
    c = str(row.get("condition", "") or "").strip().lower()
    if c:
        return c
    m = re.search(r"\b([45])[.,]([05])\s*V\b", f"{row.get('measured', '')} {row.get('notes', '')}")
    return f"{m.group(1)}v{m.group(2)}" if m else ""


def measured_values(dev, tid, targets_df):
    """[(value, condition, source, note)] for one id.  Manual values override automatic ones (kit convention)."""
    out = []
    man = dev.manual_entry(tid)
    if man is not None:
        v = tg.parse_number(str(man.get("measured", "")))
        if v is not None:
            return [(abs(v) if tid.startswith("A18") else v, manual_condition(man), "manual.csv",
                     str(man.get("notes", "")))]
    base = tid.replace("(A)", "")
    weighted = tid.endswith("(A)")
    if base not in targets_df.index:
        return out
    t = targets_df.loc[base]
    metric, spec = str(t["auto"]), str(t["files"])
    if not metric or not spec:
        return out
    for rf in dev.files_for(spec):
        try:
            if weighted:
                if rf.kind != "spectrum" or tg.stimulus_hz(rf) is not None:
                    continue
                sp = tg.spectrum_of(dev, rf)
                lvl = float(an.to_dbu(an.noise_level(sp, weighting="A"), sp.unit,
                                      dev.setup("reference_dbu_at_0dbfs"))) - tg.path_gain_db(dev, rf)
                if metric == "ein":
                    gain = dev.param(f"ein_gain_db_{rf.test}", dev.param("ein_gain_db"))
                    if gain is None:
                        raise an.MetricError("params.ein_gain_db missing")
                    val = lvl - float(gain)
                elif metric == "noise_uv":
                    val = float(an.dbu_to_v(lvl) * 1e6)
                else:
                    val = lvl
                note = "A-weighted from the RTA export"
            else:
                val, note = tg.compute_metric(metric, dev, rf)
            out.append((val, rf.condition, f"raw/{rf.path.name}", note))
        except an.NotApplicable:
            continue
        except (an.MetricError, ValueError, OSError) as e:
            out.append((math.nan, rf.condition, f"raw/{rf.path.name}", f"not evaluated: {e}"))
    return out


# ----------------------------------------------------------------------------------------------- plots
def _style(ax, dev, title):
    ax.set_title(title, fontsize=10)
    ax.grid(True, which="both", alpha=0.3)
    if dev.synthetic:
        ax.text(0.5, 0.5, "SYNTHETIC", transform=ax.transAxes, fontsize=40, color="red", alpha=0.12,
                ha="center", va="center", rotation=20)


def not_compared(rf, reason, verdict="NOT SIMULATED"):
    what = "curve" if rf.kind == "fr" else "noise density"
    return {"id": f"{rf.test} {what}", "condition": rf.condition, "file": f"raw/{rf.path.name}", "kind": "curve",
            "simulation": "–", "band": "–", "measured": "–", "deviation": "–", "verdict": verdict,
            "notes": reason, "plot": ""}


def fr_compare(sim: Sim, dev, rf, out_dir: Path, plots: Path):
    test, cond = rf.test, rf.condition
    stem = f"{test}__{SIM_PATH.get(rf.signal_path, rf.signal_path)}__{cond}__fr"
    bf = sim.dir / f"band__{stem}.csv"
    if not bf.is_file():
        have = sorted(p.name.split("__")[3] for p in sim.dir.glob(
            f"band__{test}__{SIM_PATH.get(rf.signal_path, rf.signal_path)}__*__fr.csv"))
        return not_compared(rf, f"not simulated: condition {cond} (simulated: {', '.join(have) or 'none'})")
    cols, a = rewcsv.read_table(bf)
    fs, nom, lo, hi = a[:, 0], a[:, 1], a[:, 2], a[:, 4]
    fr = bifmeas.read_frequency_response(rf.path)
    f = fr.freq_hz
    m = (f >= max(FR_BAND[0], fs.min())) & (f <= min(FR_BAND[1], fs.max()))
    f = f[m]
    rel = fr.level_db[m] - bifmeas.level_at(fr.freq_hz, fr.level_db, 1000.0)
    lf = np.log10(f)
    s_nom, s_lo, s_hi = (np.interp(lf, np.log10(fs), y) for y in (nom, lo, hi))
    dev_db = rel - s_nom
    outside = (rel < s_lo - FR_ALLOW) | (rel > s_hi + FR_ALLOW)
    inside = (rel >= s_lo) & (rel <= s_hi)
    name = rf.path.stem
    pd.DataFrame({"freq_hz": f, "measured_rel_db": rel, "sim_nominal_rel_db": s_nom, "band_min_rel_db": s_lo,
                  "band_max_rel_db": s_hi, "deviation_db": dev_db, "outside": outside}).to_csv(
        out_dir / f"deviation__{name}.csv", index=False, float_format="%.5g")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.fill_between(fs, lo, hi, color="tab:blue", alpha=0.25, label="simulation, Monte Carlo band")
    ax.semilogx(fs, nom, color="tab:blue", lw=1.2, label="simulation, nominal")
    ax.semilogx(f, rel, color="k", lw=1.0, label="measured" + (" (SYNTHETIC)" if dev.synthetic else ""))
    if outside.any():
        ax.plot(f[outside], rel[outside], "o", color="red", ms=3, label="outside band ± allowance")
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("dB re 1 kHz")
    lo_y = min(np.min(rel), np.min(lo[(fs >= 10) & (fs <= 20000)])) - 0.3
    hi_y = max(np.max(rel), np.max(hi[(fs >= 10) & (fs <= 20000)])) + 0.3
    ax.set_ylim(max(lo_y, -6), min(hi_y, 6))
    ax.set_xlim(5, 24000)
    _style(ax, dev, f"{name}: frequency response, simulation vs measurement")
    ax.legend(fontsize=8, loc="lower center")
    fig.tight_layout()
    fig.savefig(plots / f"fr__{name}.png", dpi=110)
    plt.close(fig)
    k = int(np.argmax(np.abs(dev_db)))
    verdict = "OUTSIDE" if outside.any() else ("INSIDE" if inside.all() else "WITHIN ALLOWANCE")
    return {"id": f"{test} curve", "condition": cond, "file": f"raw/{rf.path.name}", "kind": "curve",
            "simulation": "nominal curve re 1 kHz", "band": f"width ≤ {fnum(float(np.max(s_hi - s_lo)), 'dB')}",
            "measured": f"{int(m.sum())} points {FR_BAND[0]:g} Hz – {FR_BAND[1] / 1000:g} kHz",
            "deviation": f"max |Δ| {fnum(abs(dev_db[k]), 'dB')} at {f[k]:.0f} Hz",
            "verdict": verdict, "notes": f"{int(outside.sum())} points outside band ± {FR_ALLOW} dB",
            "plot": f"plots/fr__{name}.png"}


def noise_compare(sim: Sim, dev, rf, out_dir: Path, plots: Path):
    stem = f"{rf.test}__{SIM_PATH.get(rf.signal_path, rf.signal_path)}__{rf.condition}__spectrum"
    bf = sim.dir / f"band__{stem}__density.csv"
    if not bf.is_file():
        have = sorted(p.name.split("__")[3] for p in sim.dir.glob(
            f"band__{rf.test}__{SIM_PATH.get(rf.signal_path, rf.signal_path)}__*__spectrum__density.csv"))
        return not_compared(rf, f"not simulated: condition {rf.condition} (simulated: {', '.join(have) or 'none'})")
    _, a = rewcsv.read_table(bf)
    fs, nom, lo, hi = a[:, 0], a[:, 1], a[:, 2], a[:, 4]
    sp = tg.spectrum_of(dev, rf)
    cal = dev.setup("reference_dbu_at_0dbfs")
    pg = tg.path_gain_db(dev, rf)
    rows = []
    for fc, f1, f2 in third_octave_bands():
        p = an.band_power(sp, (f1, f2))
        if p <= 0:
            continue
        mdb = float(an.to_dbu(10 * math.log10(p / (f2 - f1)), sp.unit, cal)) - pg   # dBu/rtHz (path gain removed)
        rows.append((fc, mdb, sim_density_band(fs, nom, f1, f2), sim_density_band(fs, lo, f1, f2),
                     sim_density_band(fs, hi, f1, f2)))
    r = pd.DataFrame(rows, columns=["centre_hz", "measured_dbu_rthz", "sim_nominal", "band_min", "band_max"])
    r["deviation_db"] = r["measured_dbu_rthz"] - r["sim_nominal"]
    r["outside"] = (r["measured_dbu_rthz"] < r["band_min"] - DENSITY_ALLOW) | (
        r["measured_dbu_rthz"] > r["band_max"] + DENSITY_ALLOW)
    name = rf.path.stem
    r.to_csv(out_dir / f"deviation__{name}.csv", index=False, float_format="%.5g")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.fill_between(fs, lo, hi, color="tab:green", alpha=0.25, label="simulation, Monte Carlo band")
    ax.semilogx(fs, nom, color="tab:green", lw=1.2, label="simulation, nominal")
    ax.semilogx(r["centre_hz"], r["measured_dbu_rthz"], "k.-", lw=1.0,
                label="measured, 1/3-octave mean" + (" (SYNTHETIC)" if dev.synthetic else ""))
    o = r[r["outside"]]
    if not o.empty:
        ax.plot(o["centre_hz"], o["measured_dbu_rthz"], "o", color="red", ms=5, label="outside band ± allowance")
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Noise density (dBu/√Hz)")
    ax.set_xlim(10, 24000)
    _style(ax, dev, f"{name}: output noise density (path gain removed)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(plots / f"noise__{name}.png", dpi=110)
    plt.close(fig)
    k = int(np.argmax(np.abs(r["deviation_db"].to_numpy())))
    return {"id": f"{rf.test} noise density", "condition": rf.condition, "file": f"raw/{rf.path.name}",
            "kind": "curve", "simulation": "nominal density", "band": "per 1/3 octave",
            "measured": f"{len(r)} bands 20 Hz – 20 kHz",
            "deviation": f"max |Δ| {fnum(abs(r['deviation_db'].iloc[k]), 'dB')} at {r['centre_hz'].iloc[k]:.0f} Hz",
            "verdict": "OUTSIDE" if r["outside"].any() else "INSIDE",
            "notes": f"{int(r['outside'].sum())} of {len(r)} bands outside band ± {DENSITY_ALLOW} dB"
                     + ("; hum / whine lines are not simulated (N5, N6)" if r["outside"].any() else ""),
            "plot": f"plots/noise__{name}.png"}


def scalar_plots(df: pd.DataFrame, sim: Sim, dev, plots: Path):
    made = []
    d = df[(df["kind"].isin(["band", "floor", "ceiling", "target"])) & df["measured_value"].notna()].copy()
    if not d.empty:
        d = d.drop_duplicates(subset=["id", "condition", "file"])
        span = (d["band_max"] - d["band_min"]).abs()
        allow = d.apply(lambda r: metrics.allowance(r["id"], r["sim_nominal"]), axis=1)
        half = np.maximum(span / 2 + allow, 1e-12)
        mid = (d["band_max"] + d["band_min"]) / 2
        z = (d["measured_value"] - mid) / half
        fig, ax = plt.subplots(figsize=(8, max(3, 0.24 * len(d) + 1)))
        colors = ["red" if v == "OUTSIDE" else "tab:green" for v in d["verdict"]]
        y = np.arange(len(d))
        ax.axvspan(-1, 1, color="tab:blue", alpha=0.12, label="band ± allowance")
        ax.scatter(np.clip(z, -5, 5), y, c=colors, s=18, zorder=3)
        ax.set_yticks(y)
        def _lab(r):
            base = f"{r['id']} {r['condition']}".strip()
            f = str(r["file"])
            if f.startswith("raw/"):
                parts = Path(f).name.split("__")
                if len(parts) > 1:
                    base += f" ({parts[1]})"
            return base
        ax.set_yticklabels([_lab(r) for _, r in d.iterrows()], fontsize=7)
        ax.set_xlim(-5.5, 5.5)
        ax.set_xlabel("(measured − band centre) / (half band + allowance); clipped at ±5")
        _style(ax, dev, "Scalar metrics: position of the measurement relative to the simulated band")
        ax.legend(fontsize=8, loc="lower right")
        fig.tight_layout()
        fig.savefig(plots / "scalars_overview.png", dpi=110)
        plt.close(fig)
        made.append("plots/scalars_overview.png")
    # THD vs level (1 kHz) with the measured clip point and THD+N
    nf = sim.dir / "thd_vs_level__line-l__1khz-gain-0.csv"
    if nf.is_file():
        _, a = rewcsv.read_table(nf)
        fig, ax = plt.subplots(figsize=(8, 4.2))
        ax.semilogy(a[:, 2], np.maximum(a[:, 3], 1e-6), color="tab:purple", label="simulation, nominal (model THD)")
        bfile = sim.dir / "band__thd_vs_level__line-l__1khz-gain-0.csv"
        if bfile.is_file():
            _, b = rewcsv.read_table(bfile)
            ax.fill_between(b[:, 3], np.maximum(b[:, 5], 1e-6), np.maximum(b[:, 7], 1e-6), color="tab:purple",
                            alpha=0.2, label="simulation, Monte Carlo band")
        for tid, mk, lab in (("A12-maxout", "s", "measured max clean output"), ("A10-1kHz", "o", "measured THD+N")):
            r = df[(df["id"] == tid) & df["measured_value"].notna()]
            for _, row in r.iterrows():
                if tid == "A12-maxout":
                    ax.axvline(row["measured_value"], color="k", ls="--", lw=1, label=lab)
                else:
                    ax.plot([4.0], [row["measured_value"]], mk, color="k", label=lab)
        ax.axhline(0.1, color="grey", lw=0.8, ls=":")
        ax.set_xlabel("Line output (dBu)")
        ax.set_ylabel("THD (%)")
        ax.set_ylim(1e-6, 100)
        _style(ax, dev, "THD vs level, line out, 1 kHz, Gain 0 (the model shows clipping, not intrinsic THD)")
        ax.legend(fontsize=8, loc="upper left")
        fig.tight_layout()
        fig.savefig(plots / "thd_vs_level__line-l__1khz.png", dpi=110)
        plt.close(fig)
        made.append("plots/thd_vs_level__line-l__1khz.png")
    # headphone power
    rows = []
    for rl in (32, 150, 300):
        s, _ = sim.pick(f"A16-{rl}", "")
        r = df[(df["id"] == f"A16-{rl}") & df["measured_value"].notna()]
        rows.append((rl, s, r["measured_value"].iloc[0] if not r.empty else math.nan))
    if any(s for _, s, _ in rows):
        fig, ax = plt.subplots(figsize=(6, 3.8))
        for i, (rl, s, mv) in enumerate(rows):
            if s:
                ax.bar(i, s["max"] - s["min"], bottom=s["min"], color="tab:orange", alpha=0.35, width=0.5)
                ax.plot([i - 0.25, i + 0.25], [s["nominal"]] * 2, color="tab:orange")
            if math.isfinite(mv):
                ax.plot(i, mv, "kD")
        ax.axhline(30, color="grey", ls=":", lw=1)
        ax.set_xticks(range(len(rows)))
        ax.set_xticklabels([f"{rl} Ω HIGH" for rl, _, _ in rows])
        ax.set_ylabel("mW per ear at THD 1 %")
        _style(ax, dev, "Headphone power: band (bar), nominal (line), measured (◆); 30 mW target dotted")
        fig.tight_layout()
        fig.savefig(plots / "hp_power.png", dpi=110)
        plt.close(fig)
        made.append("plots/hp_power.png")
    # pop transient
    pf = sim.dir / "pop__usb-plug-hp-plug-usb-pull__envelope.csv"
    if pf.is_file():
        _, a = rewcsv.read_table(pf)
        fig, ax = plt.subplots(figsize=(8, 4.2))
        hp = np.maximum(np.maximum(np.abs(a[:, 1]), np.abs(a[:, 2])), 1e-3)
        ln = np.maximum(np.maximum(np.abs(a[:, 3]), np.abs(a[:, 4])), 1e-3)
        ax.semilogy(a[:, 0], hp, color="tab:red", lw=1, label="headphone 32 Ω, |v| 1 ms peak (sim)")
        ax.semilogy(a[:, 0], ln, color="tab:blue", lw=1, label="line out 10 kΩ, |v| 1 ms peak (sim)")
        for t0, t1, txt in ((1.03, 3.0, "outputs un-muted: the 1 V stand-in passes (not a pop)"),):
            ax.axvspan(t0, t1, color="grey", alpha=0.08)
            ax.text(0.5 * (t0 + t1), 1500, txt, ha="center", fontsize=7, color="grey")
        ax.axhline(30, color="grey", ls=":", lw=1)
        ax.set_ylim(1e-3, 5000)
        for tid, col in (("5.3-plugin-hp", "tab:red"), ("5.3-plugin-line", "tab:blue"), ("5.3-pull-hp", "darkred")):
            r = df[(df["id"] == tid) & df["measured_value"].notna()]
            if not r.empty:
                ax.axhline(r["measured_value"].iloc[0], color=col, ls="--", lw=1, label=f"measured {tid}")
        ax.set_xlabel("Time (s): USB in 0.01, headphone in 1.5 / out 2.0, USB pulled 3.0")
        ax.set_ylabel("mV")
        _style(ax, dev, "Power-up / plug / pull transients (sim envelope with 1 V thump stand-in)")
        ax.legend(fontsize=7, loc="upper right")
        fig.tight_layout()
        fig.savefig(plots / "pop_transients.png", dpi=110)
        plt.close(fig)
        made.append("plots/pop_transients.png")
    return made


# ----------------------------------------------------------------------------------------------- main
def compare(device_dir: Path, sim_dir: Path, out_dir: Path) -> pd.DataFrame:
    sim = Sim(sim_dir)
    dev = bifmeas.load_device(device_dir)
    targets_df = bifmeas.load_targets().set_index("id")
    out_dir.mkdir(parents=True, exist_ok=True)
    plots = out_dir / "plots"
    plots.mkdir(exist_ok=True)
    for old in list(plots.glob("*.png")) + list(out_dir.glob("deviation__*.csv")):
        old.unlink()
    rows = []
    sm = sim.m[sim.m["kind"] != "info"]
    for tid in dict.fromkeys(sm["id"]):
        kind = sm[sm["id"] == tid]["kind"].iloc[0]
        meas = measured_values(dev, tid, targets_df)
        if not meas:
            for _, s in sm[sm["id"] == tid].iterrows():
                rows.append(dict(id=tid, condition=s["condition"], file="", kind=kind, sim_nominal=s["nominal"],
                                 band_min=s["min"], band_max=s["max"], band_median=s["median"], n_mc=s["n_mc"],
                                 unit=s["unit"], measured_value=math.nan, deviation=math.nan,
                                 verdict="NOT MEASURED", notes="", quantity=s["quantity"]))
            continue
        for val, cond, src, note in meas:
            s, pnote = sim.pick(tid, cond)
            if s is None:                   # condition not simulated: reported, never judged against another one
                r0 = sm[sm["id"] == tid].iloc[0]
                rows.append(dict(id=tid, condition=cond, file=src, kind=kind, sim_nominal=math.nan,
                                 band_min=math.nan, band_max=math.nan, band_median=math.nan, n_mc=r0["n_mc"],
                                 unit=r0["unit"], measured_value=val, deviation=math.nan, verdict="NOT SIMULATED",
                                 notes="; ".join(x for x in (pnote, note) if x), quantity=r0["quantity"]))
                continue
            if not math.isfinite(val):
                verdict, dv, vnote = "NOT EVALUATED", math.nan, ""
            else:
                verdict, dv, vnote = judge(kind, val, s, tid)
            rows.append(dict(id=tid, condition=cond or s["condition"], file=src, kind=kind, sim_nominal=s["nominal"],
                             band_min=s["min"], band_max=s["max"], band_median=s["median"], n_mc=s["n_mc"],
                             unit=s["unit"], measured_value=val, deviation=dv, verdict=verdict,
                             notes="; ".join(x for x in (vnote, pnote, note) if x), quantity=s["quantity"]))
    df = pd.DataFrame(rows)
    curve_rows = []
    for rf in dev.files:                    # every curve file yields a row (review m1)
        try:
            if rf.kind == "fr" and rf.test in CURVE_TESTS:
                curve_rows.append(fr_compare(sim, dev, rf, out_dir, plots))
            elif rf.kind == "spectrum" and rf.test in NOISE_TESTS:
                if tg.stimulus_hz(rf) is None:
                    curve_rows.append(noise_compare(sim, dev, rf, out_dir, plots))
                else:
                    curve_rows.append(not_compared(rf, "stimulus file (tone in the condition): used for THD / "
                                                       "THD+N rows, not for the noise density", "NOT COMPARED"))
        except (an.MetricError, ValueError, OSError) as e:
            curve_rows.append(not_compared(rf, f"not evaluated: {e}", "NOT EVALUATED"))
    made = scalar_plots(df, sim, dev, plots)
    cdf = pd.DataFrame(curve_rows)
    full = pd.concat([df, cdf.rename(columns={"simulation": "sim_text", "band": "band_text",
                                              "measured": "measured_text", "deviation": "deviation_text"})],
                     ignore_index=True)
    full.to_csv(out_dir / "compare.csv", index=False, float_format="%.6g")
    write_report(out_dir, dev, sim, df, cdf, made)
    return full


def write_report(out_dir, dev, sim, df, cdf, made):
    syn = dev.synthetic
    info = sim.info
    L = ["# bass-(inter)face · prototype v1 — simulation vs measurement", ""]
    if syn:
        L += ["> **SYNTHETIC MEASUREMENT.** The device folder is marked `synthetic = true`: nothing here was measured "
              "on hardware. The rows only show how the comparison behaves.", ""]
    L += ["| | |", "|---|---|",
          f"| Device | {dev.label} (`{dev.root}`) |",
          f"| Simulation | `{sim.dir}`: {info.get('mode', '?')} run, nominal + {info.get('monte_carlo_units', '?')} "
          f"Monte Carlo units, ngspice {info.get('ngspice', '?')}, {info.get('date', '')} |",
          f"| Set-up modelled | {json.dumps(info.get('setup', {}))} |",
          "| Tolerances | resistors ±1 %, capacitors ±10 %, 100 µF X5R and electrolytics ±20 %, pots ±20 %, "
          "op-amp / comparator offsets Gaussian (σ = typical, clipped at max) (`DECISIONS.md` C-V03) |", ""]
    counts = pd.concat([df["verdict"], cdf["verdict"] if not cdf.empty else pd.Series(dtype=str)]).value_counts()
    L += ["## Summary", "", "| Verdict | Rows |", "|---|---|"] + [f"| {k} | {v} |" for k, v in counts.items()] + [""]
    out = df[df["verdict"] == "OUTSIDE"]
    oc = cdf[cdf["verdict"] == "OUTSIDE"] if not cdf.empty else cdf
    if len(out) or len(oc):
        L += ["**Flagged (OUTSIDE):** " + ", ".join(
            [f"{r.id} {r.condition}".strip() for r in out.itertuples()] +
            [f"{r.id} ({r.file})" for r in oc.itertuples()]), ""]
    L += ["## Scalar metrics", "",
          "Band = min … max over the nominal unit and the Monte Carlo units (N = Monte Carlo units); verdict per `compare.py` docstring; kind *floor*: the model is a lower bound "
          "(no intrinsic distortion, no hum); kind *ceiling*: the model is pessimistic on purpose (1 V thump "
          "stand-in); kind *target*: judged against the test-plan window only (one untoleranced setting). NOT "
          "SIMULATED: measured under a condition that has no simulated band (never judged against another "
          "condition).", "",
          "| Metric | Simulation | Band | Measured | Deviation | Verdict | Notes |", "|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        name = f"**{r.id}** {r.condition}".strip() + f" — {r.quantity}"
        band = f"{fnum(r.band_min)} … {fnum(r.band_max)} ({r.kind}, N = {r.n_mc})"
        meas = fnum(r.measured_value, r.unit) + (f" <br>`{r.file}`" if r.file else "")
        L.append(f"| {name} | {fnum(r.sim_nominal, r.unit)} | {band} | {meas} | {fnum(r.deviation)} | "
                 f"{r.verdict} | {r.notes} |")
    L += ["", "## Curves (point by point)", ""]
    if cdf.empty:
        L += ["No frequency-response or noise spectrum files of A4 / A5 / A7 / A8 / A9 / A12 / A17 / A20 in `raw/`.", ""]
    else:
        L += ["| Metric | Simulation | Band | Measured | Deviation | Verdict | Notes |", "|---|---|---|---|---|---|---|"]
        for r in cdf.itertuples():
            L.append(f"| **{r.id}** {r.condition} <br>`{r.file}` | {r.simulation} | {r.band} | {r.measured} | "
                     f"{r.deviation} | {r.verdict} | {r.notes}; ![]({r.plot}) |".replace("; ![]", " <br>![]"))
        L += ["", "Per-frequency values: `deviation__<file>.csv` next to this report.", ""]
    L += ["## Targets not compared with the simulation", "",
          "Every target of `docs/measurements/tools/targets.csv` that has no simulated counterpart above (review m4). "
          "Converters (PCM1808 / PCM5102A), USB, firmware, layout, hum and mechanics are not simulated; some targets "
          "are covered by the schematic-phase decks in `sim/` without a tolerance band. Measured values and status "
          "as the measurement kit evaluates them (`results.md`):", "",
          "| Target | Quantity | Measured (kit) | Status (kit) | Why not compared / where covered |", "|---|---|---|---|---|"]
    simulated = set(sim.m[sim.m["kind"] != "info"]["id"])
    try:
        ev = bifmeas.evaluate(dev).set_index("id")
    except Exception as e:                                  # noqa: BLE001
        ev = None
        L.append(f"| – | evaluation by the kit failed: {e} | | | |")
    for tid, t in bifmeas.load_targets().set_index("id").iterrows():
        if tid in simulated:
            continue
        meas, status = "–", "–"
        if ev is not None and tid in ev.index:
            e = ev.loc[tid]
            meas = f"{e['measured']} {e['unit']}".strip() if str(e["measured"]).strip() else "–"
            status = e["status"]
        L.append(f"| {tid} | {t['quantity']} | {meas} | {status} | {not_simulated_reason(tid)} |")
    L += ["", "## Plots", ""] + [f"- ![]({p}) `{p}`" for p in made] + [""]
    if syn:
        L += ["*SYNTHETIC — generated by `sim/validation/selftest.py`; not a measurement.*", ""]
    (out_dir / "report.md").write_text("\n".join(L), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("device", type=Path, help="measured device folder (device.toml, manual.csv, raw/)")
    ap.add_argument("--sim", type=Path, default=HERE / "out", help="run_all.py output folder (default out/)")
    ap.add_argument("--out", type=Path, help="output folder (default <device>/sim_compare)")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any row is OUTSIDE")
    a = ap.parse_args(argv)
    if not (a.sim / "sim_metrics.csv").is_file():
        print(f"{a.sim}/sim_metrics.csv missing: run run_all.py first", file=sys.stderr)
        return 2
    out = a.out or (a.device / "sim_compare")
    full = compare(a.device, a.sim, out)
    n_out = int((full["verdict"] == "OUTSIDE").sum())
    print(f"{out}/report.md: {len(full)} rows, {n_out} OUTSIDE, "
          f"{int((full['verdict'] == 'NOT MEASURED').sum())} not measured")
    return 1 if (a.strict and n_out) else 0


if __name__ == "__main__":
    sys.exit(main())
