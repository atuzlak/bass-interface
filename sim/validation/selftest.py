#!/usr/bin/env python3
"""bass-(inter)face prototype v1 - self-test of sim/validation.  Exit code 0 = every check passed.

1. runs run_all.py --quick (nominal + 10 Monte Carlo units -> out/quick/; the full run's out/ stays untouched)
2. checks the outputs: files, 10 Monte Carlo runs per metric, and that the measurement kit (bifmeas) reads the
   simulation CSVs back to the simulated numbers (FR re 1 kHz, integrated noise, EIN)
3. writes two SYNTHETIC "measured" device folders from the simulation (out/selftest/inside, out/selftest/outside):
   'inside' = REW-format files and manual.csv values on the Monte Carlo median, with measurement-like scatter;
   'outside' = the same with known faults (30 Hz high-pass on the line out, 15 kHz peak on the headphones, +6 dB
   EIN, 50 Hz hum, 0.1 % THD, 20 mW headphone power, +50 % idle current, 80 mV plug-in pop, +2 dB gain)
   2b: every designator in the decks / tokens / mc_components.csv exists in the schematic with its value (C-V11)
4. runs compare.py on both and checks the verdicts: 'inside' has no OUTSIDE row; every fault of 'outside' is
   flagged OUTSIDE and the untouched metrics of 'outside' are not; every target is listed in report.md and every
   FR / noise file yields a row
5. 'adversarial' = the attempt-1 reviewer's cases (C107 47 p, 41 kHz pole, 81 % power, +6 % level, +30 % un-mute,
   idle at 5.0 V between the 5.0 V and 4.5 V bands, manual A7-20kHz, A2-half 31 dB, unsimulated conditions,
   C102 47 n not flagged)
Usage: .venv/bin/python sim/validation/selftest.py [--skip-run]   (--skip-run reuses out/quick/)
"""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from simval import rewcsv  # noqa: E402
from simval.core import ROOT  # noqa: E402

sys.path.insert(0, str(ROOT / "docs/measurements/tools"))
import bifmeas  # noqa: E402
from bifmeas import synth  # noqa: E402

SIM = HERE / "out/quick"
ST = HERE / "out/selftest"
TAG = synth.SYNTH_TAG.replace("docs/measurements/tools/bifmeas/synth.py", "sim/validation/selftest.py")
CAL = 18.0                     # invented reference interface calibration (dBu at 0 dBFS), as the kit's example
HP_PATH_GAIN = -20.0           # A17 file written as if through a 10:1 divider (exercises params.path_gain_db)
RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, what: str, detail: str = ""):
    RESULTS.append((bool(ok), what))
    print(f"  [{'PASS' if ok else 'FAIL'}] {what}" + (f"  ({detail})" if detail else ""), flush=True)
    return ok


# ------------------------------------------------------------------------------------------------ sim values
class SimData:
    def __init__(self, d: Path):
        self.d = d
        self.m = pd.read_csv(d / "sim_metrics.csv", keep_default_na=False, dtype={"condition": str})
        for c in ("nominal", "min", "median", "max", "n_mc"):
            self.m[c] = pd.to_numeric(self.m[c], errors="coerce")

    def v(self, tid, cond="", col="median"):
        r = self.m[(self.m["id"] == tid) & (self.m["condition"] == cond)]
        if r.empty:
            raise KeyError(f"{tid}|{cond}")
        return float(r[col].iloc[0])

    def band_curve(self, name):
        cols, a = rewcsv.read_table(self.d / name)
        return cols, a


# ------------------------------------------------------------------------------------------------ synthetic device
def toml(name, note, ein_gain):
    return f"""# SYNTHETIC device ({TAG}).
[device]
name = "bass-(inter)face"
model = "prototype v1 - {name} (SYNTHETIC, sim/validation self-test)"
unit = "st-{name}"
role = "dut"
source = "measured"
synthetic = true
firmware = "synthetic"
date = "2026-11-24"
operator = "sim/validation/selftest.py"
note = "{note}"

[setup]
reference_interface = "SYNTHETIC reference interface (invented)"
reference_dbu_at_0dbfs = {CAL}
rew_version = "synthetic"
rmaa_version = "synthetic"
sample_rate_hz = 48000
bit_depth = 24
test_level_dbu = 4.0
line_load_ohm = 10000
hp_loads_ohm = "32, 300"
fft_length = {synth.N_FFT}
averages = 16

[params]
ein_gain_db = {ein_gain:.4f}

[params.path_gain_db]
"hp-l" = {HP_PATH_GAIN}

[analysis]
fft_window = "Blackman-Harris 7"
"""


FR_STEMS = ["A7__line-l__gain-0__fr", "A7__line-l__gain-max__fr", "A8__hp-l__300r-high__fr",
            "A8__hp-l__32r-low__fr", "A9__rec-ch1__sweep__fr", "A9__rec-ch2__sweep__fr", "A20__xlr__1k2-load__fr"]
NOISE_STEMS = ["A4__line-l__short-gain-max__spectrum", "A5__line-l__10k-gain-max__spectrum",
               "A12__line-l__short-gain-0__spectrum", "A17__hp-l__32r-low-short__spectrum"]
MANUAL_IDS = [("A1-100Hz", ""), ("A1-1kHz", ""), ("A2-min", ""), ("A2-max", ""), ("A2-half", ""), ("A3", ""),
              ("A6", ""), ("A6-swing", ""), ("A12-maxout", ""), ("A12-DR", ""), ("A15-HIGH", ""), ("A15-LOW", ""),
              ("A15-300HIGH", ""), ("A15-32LOW", ""), ("A16-32", ""), ("A16-300", ""), ("A16-150", ""),
              ("A18-HP", ""), ("A18-line", ""), ("A19", ""), ("A20-level", ""), ("5.3-plugin-hp", ""),
              ("5.3-plugin-line", ""), ("5.3-pull-hp", ""), ("5.3-pull-line", ""), ("5.3-unmute", ""),
              ("5.3-pull-mute", ""), ("5.3-hp-mute", ""), ("5.3-hp-unmute", ""), ("3.5-fall", ""), ("3.5-rise", ""),
              ("2.2-peak", ""), ("2.2-rails", ""), ("2.2-idle", ""), ("3.1-8V2", ""), ("3.1-7V8N", ""),
              ("5.4-idle", "5v0"), ("5.4-idle-power", ""), ("5.4-low32", ""), ("5.4-high150", ""),
              ("5.4-high300clip", "")]


def make_device(sim: SimData, root: Path, faults: bool, seed: int):
    rng = np.random.default_rng(seed)
    if root.exists():
        shutil.rmtree(root)
    raw = root / "raw"
    raw.mkdir(parents=True)
    name = "outside" if faults else "inside"
    note = ("known faults on purpose: see selftest.py docstring" if faults
            else "all values on the simulated Monte Carlo median with measurement-like scatter")
    (root / "device.toml").write_text(toml(name, note, sim.v("gain-line", "gain-max", "nominal")), encoding="utf-8")
    (root / "setup.md").write_text(f"# Set-up — SYNTHETIC ({name})\n\n> **SYNTHETIC.** No set-up exists: the files in "
                                   "`raw/` were generated by `sim/validation/selftest.py` from the simulation.\n",
                                   encoding="utf-8")
    # frequency responses: band median re 1 kHz on REW's 1/48-octave axis, +-0.01 dB ripple, -10 dBu generator level
    f = synth.fr_axis()
    for stem in FR_STEMS:
        cols, a = sim.band_curve(f"band__{stem}.csv")
        rel = np.interp(np.log10(f), np.log10(a[:, 0]), a[:, 3])
        abs1k = np.interp(3.0, np.log10(a[:, 0]), a[:, 5])
        lvl = rel + abs1k - 10.0 + 0.01 * np.sin(np.log(f) * 7.0)
        if faults and stem == "A7__line-l__gain-max__fr":
            lvl = lvl + 20 * np.log10(np.abs(1j * f / (1j * f + 30.0)))             # 1st-order high-pass at 30 Hz
        if faults and stem == "A8__hp-l__300r-high__fr":
            lvl = lvl + 1.5 * np.exp(-((np.log2(f / 15000.0)) / 0.35) ** 2)          # +1.5 dB peak at 15 kHz
        _, _, ph = None, None, np.zeros_like(f)
        paths = [stem] + ([stem.replace("line-l", "line-r")] if "line-l" in stem else [])
        for p in paths:
            synth.write_rew_fr(raw / f"{p}.txt", f, lvl, ph, p.replace("__", " ") + " (SYNTHETIC from simulation)",
                               unit_col="dBu")
    # noise spectra: band-median density -> sine-calibrated RTA bins (BH7), chi-square scatter of 16 averages
    fb = np.arange(1, synth.N_FFT // 2 + 1) * synth.FS / synth.N_FFT
    for stem in NOISE_STEMS:
        _, a = sim.band_curve(f"band__{stem}__density.csv")
        dens = np.interp(np.log10(fb), np.log10(a[:, 0]), a[:, 3])               # dBu/rtHz (median)
        if faults and stem.startswith("A4__"):
            dens = dens + 6.0
        p = 10 ** (dens / 10) * (synth.FS / synth.N_FFT) * rewcsv.ENBW_BH7 * rng.gamma(16, 1 / 16, len(fb))
        if faults and stem.startswith("A12__"):
            k = int(round(50.0 / (synth.FS / synth.N_FFT)))
            p[k - 1] += 10 ** (-95.0 / 10)                                         # 50 Hz hum, -95 dBu
        lvl_dbu = 10 * np.log10(p)
        pg = HP_PATH_GAIN if "__hp-l__" in stem else 0.0
        synth.write_rew_spectrum(raw / f"{stem}.txt", fb, lvl_dbu + pg - CAL,
                                 stem.replace("__", " ") + " (SYNTHETIC from simulation)", unit="dBFS",
                                 window="Blackman-Harris 7")
    # THD+N at +4 dBu, 1 kHz (BH7, non-coherent tone), noise at the simulated A12 level
    n12 = sim.v("A12-noise", "short-gain-0")
    harm = {2: -60.0, 3: -62.0} if faults else {2: -104.0, 3: -100.0}
    fq, lv, _ = synth.spectrum_from_signal(tone_dbfs=4.0 - CAL, tone_hz=1000.0, harmonics_db=harm,
                                           noise_dbfs=synth.noise_dbfs_for_band(n12 - CAL), seed=seed + 7)
    synth.write_rew_spectrum(raw / "A10__line-l__1khz-p4dbu__spectrum.txt", fq, lv,
                             "A10 line-l 1khz-p4dbu (SYNTHETIC)", unit="dBFS", window="Blackman-Harris 7")
    # RMAA report of the recording path (not simulated: listed in the report's "not simulated" section)
    synth.write_rmaa_html(raw / "A13__rec-ch1__ref-to-inst__rmaa.htm", f"bass-(inter)face st-{name} (SYNTHETIC)",
                          dict(fr_pos=0.02, fr_neg=-0.05, noise=-98.6, dr=98.4, thd=0.0021, thdn=-88.1,
                               imd=0.0064, xtalk=-91.5, imd10=0.0071))
    # manual readings: Monte Carlo median of each metric, rounded like a meter
    rows = []
    for tid, cond in MANUAL_IDS:
        v = sim.v(tid, cond)
        if faults:
            v = {"A16-32": 0.5 * v, "5.4-idle": 1.5 * v, "5.3-plugin-hp": 80.0, "A2-max": v + 2.0}.get(tid, v)
        txt = f"{v:.5g}" + (" mA at 5.0 V" if tid == "5.4-idle" else "")
        rows.append({"id": tid, "measured": txt, "status": "", "notes": "SYNTHETIC (simulation median)"
                     if not (faults and tid in ("A16-32", "5.4-idle", "5.3-plugin-hp", "A2-max"))
                     else "SYNTHETIC fault"})
    pd.DataFrame(rows).to_csv(root / "manual.csv", index=False)
    (root / "README.md").write_text(f"# SYNTHETIC device `{name}`\n\n{TAG}.\n\n{note}.\n", encoding="utf-8")
    return root


# ------------------------------------------------------------------------------------------------ adversarial
def _write_fr(sim: SimData, raw: Path, stem: str, mod=None, newstem: str | None = None):
    f = synth.fr_axis()
    _, a = sim.band_curve(f"band__{stem}.csv")
    lvl = np.interp(np.log10(f), np.log10(a[:, 0]), a[:, 3]) + np.interp(3.0, np.log10(a[:, 0]), a[:, 5]) - 10.0
    if mod is not None:
        lvl = lvl + mod(f)
    p = newstem or stem
    synth.write_rew_fr(raw / f"{p}.txt", f, lvl, np.zeros_like(f), p.replace("__", " ") + " (SYNTHETIC adversarial)",
                       unit_col="dBu")


def make_adversarial(sim: SimData, root: Path) -> tuple[Path, float]:
    """The reviewer's adversarial cases (reviews/sim_validation.md, attempt 1) on top of the 'inside' device."""
    root = make_device(sim, root, False, 21)
    raw = root / "raw"
    # C107 47 pF instead of 22 pF: extra HF droop at Gain max (about -0.5 dB at 20 kHz)
    _write_fr(sim, raw, "A7__line-l__gain-max__fr",
              lambda f: -10 * np.log10(1 + (f / 49e3) ** 2) + 10 * np.log10(1 + (f / 105e3) ** 2))
    (raw / "A7__line-r__gain-max__fr.txt").unlink()
    # extra 41 kHz pole on the headphone output (-0.97 dB at 20 kHz)
    _write_fr(sim, raw, "A8__hp-l__300r-high__fr", lambda f: -10 * np.log10(1 + (f / 41e3) ** 2))
    # C102 47 nF instead of 100 nF: 0.04 dB at 10 Hz, below bench resolution: must NOT be flagged
    f1, f2 = 1 / (2 * math.pi * 100e-9 * 3e6), 1 / (2 * math.pi * 47e-9 * 3e6)
    _write_fr(sim, raw, "A7__line-l__gain-0__fr",
              lambda f: -10 * np.log10(1 + (f2 / f) ** 2) + 10 * np.log10(1 + (f1 / f) ** 2))
    (raw / "A7__line-r__gain-0__fr.txt").unlink()
    # a sweep under a condition that is not simulated (32 ohm on HIGH), with a -6 dB notch at 3 kHz
    _write_fr(sim, raw, "A8__hp-l__300r-high__fr", lambda f: -6 * np.exp(-((np.log2(f / 3000)) / 0.3) ** 2),
              newstem="A8__hp-l__32r-high__fr")
    # a THD+N file at a gain that is not simulated
    shutil.copy(raw / "A10__line-l__1khz-p4dbu__spectrum.txt", raw / "A10__line-l__1khz-p4dbu-gain-20__spectrum.txt")
    man = pd.read_csv(root / "manual.csv", dtype=str, keep_default_na=False)
    hi5 = sim.v("5.4-idle", "5v0", "max") + 0.05 * sim.v("5.4-idle", "5v0", "nominal")
    idle = 0.5 * (hi5 + sim.v("5.4-idle", "4v5", "max"))
    vals = {"A16-32": f"{0.81 * sim.v('A16-32', '', 'nominal'):.4g}",
            "A15-300HIGH": f"{1.06 * sim.v('A15-300HIGH', ''):.4g}",
            "5.3-unmute": f"{1.3 * sim.v('5.3-unmute', ''):.4g}",
            "5.4-idle": f"{idle:.4g} mA at 5.0 V",
            "A2-half": "31.0"}
    for tid, v in vals.items():
        man.loc[man["id"] == tid, "measured"] = v
        man.loc[man["id"] == tid, "notes"] = "SYNTHETIC adversarial"
    man = pd.concat([man, pd.DataFrame([{"id": "A7-20kHz", "measured": "-0.1", "status": "",
                                         "notes": "SYNTHETIC adversarial (meter reading, no condition)"}])])
    man.to_csv(root / "manual.csv", index=False)
    return root, idle


def designator_checks():
    """Review M1: names in the decks and in mc_components.csv are the schematic's designators."""
    from simval import core, designators
    parts = designators.schematic_parts(SIM / "schematic_netlist.xml")
    check(len(parts) > 300, f"schematic netlist exported with kicad-cli: {len(parts)} parts")
    u0 = core.Unit(0)
    errs = []
    decks0 = designators.all_decks(u0)
    for k, t in decks0.items():
        errs += designators.check_netlist(t, parts, k)
    n_el = sum(1 for t in decks0.values() for l in t.split("\n.control")[0].splitlines()
               if l.strip() and l.strip()[0] not in "*.+" and designators.DESIG.match(l.split()[0]))
    check(not errs, f"all {n_el} designator-named elements of the {len(decks0)} nominal decks exist in the "
                    "schematic with the same value / part", "; ".join(errs[:8]))
    errs = designators.check_names(u0.nominals, parts, "tokens")
    check(not errs, f"all {len(u0.nominals)} token / parameter names are schematic parts, lumps or models",
          "; ".join(errs[:8]))
    try:
        designators.all_decks(core.Unit(1))
        check(True, "no name is used for two different nominal values across the decks (Monte Carlo unit 1)")
    except core.NameClash as e:
        check(False, "no name is used for two different nominal values across the decks", str(e))
    for where in (SIM, HERE / "out"):
        f = where / "mc_components.csv"
        if f.is_file():
            c = pd.read_csv(f, index_col=0)
            errs = designators.check_names({k: float(c.loc[0, k]) for k in c.columns}, parts, f.name)
            check(not errs, f"{f.relative_to(HERE)}: all {len(c.columns)} columns are schematic parts with their "
                            "nominal value (row 0), lumps or models", "; ".join(errs[:8]))
    bad = designators.check_names({"C103": 22e-12, "R720": 220.0, "U804.vos": 0.0}, parts, "guard")
    check(len(bad) == 3, "the guard itself flags stale names (C103 22 p, R720, U804)", "; ".join(bad))


# ------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-run", action="store_true", help="reuse out/quick/ instead of running run_all.py --quick")
    a = ap.parse_args(argv)
    py = sys.executable
    print("1. run_all.py --quick")
    if not a.skip_run:
        r = subprocess.run([py, str(HERE / "run_all.py"), "--quick"], cwd=HERE, capture_output=True, text=True,
                           timeout=3000)
        print("\n".join("     " + l for l in (r.stdout + r.stderr).strip().splitlines()[-4:]))
        check(r.returncode == 0, "run_all.py --quick exits 0", f"rc {r.returncode}")
    sim = SimData(SIM)
    m = sim.m[sim.m["kind"] != "info"]
    check(len(m) >= 60, f"{len(m)} compared metrics in sim_metrics.csv")
    check(int(m["n_mc"].min()) >= 10, "every compared metric has >= 10 Monte Carlo runs", f"min {m['n_mc'].min()}")
    csvs = sorted(SIM.glob("*.csv"))
    check(len(csvs) >= 6, f"{len(csvs)} CSV files in out/quick")
    for need in ("sim_metrics.csv", "sim_vs_targets.csv", "mc_runs.csv", "A7__line-l__gain-max__fr.csv",
                 "A4__line-l__short-gain-max__spectrum.csv", "band__thd_vs_level__line-l__1khz-gain-0.csv",
                 "pop__usb-plug-hp-plug-usb-pull__envelope.csv", "supply__startup-idle-5v0.csv",
                 "hp_power__hp-l__32r-high__31hz.csv"):
        check((SIM / need).is_file(), f"out/quick/{need} written")
    print("2. the measurement kit reads the simulation files")
    fr = bifmeas.read_frequency_response(SIM / "A7__line-l__gain-max__fr.csv")
    d = bifmeas.fr_relative(fr, 30.0) - sim.v("A7-30Hz", "gain-max", "nominal")
    check(abs(d) < 0.005, "bifmeas.fr_relative(sim FR csv, 30 Hz) = simulated A7-30Hz", f"Δ {d:.4f} dB")
    sp = bifmeas.read_spectrum(SIM / "A12__line-l__short-gain-0__spectrum.csv")
    check(sp.unit == "dBu" and abs(sp.enbw_bins - 2.631) < 1e-3, "sim spectrum: unit dBu, window Blackman-Harris 7",
          f"{sp.unit}, ENBW {sp.enbw_bins}")
    d = bifmeas.noise_level(sp) - sim.v("A12-noise", "short-gain-0", "nominal")
    check(abs(d) < 0.1, "bifmeas.noise_level(sim spectrum) = simulated A12 noise", f"Δ {d:.3f} dB")
    sp4 = bifmeas.read_spectrum(SIM / "A4__line-l__short-gain-max__spectrum.csv")
    ein = bifmeas.noise_level(sp4) - sim.v("gain-line", "gain-max", "nominal")
    d = ein - sim.v("A4", "short-gain-max", "nominal")
    check(abs(d) < 0.1, "EIN from the sim spectrum (kit method) = simulated A4", f"Δ {d:.3f} dB")
    print("2b. designators (review M1)")
    designator_checks()
    print("3. SYNTHETIC measurements")
    inside = make_device(sim, ST / "inside", False, 11)
    outside = make_device(sim, ST / "outside", True, 12)
    adversarial, idle = make_adversarial(sim, ST / "adversarial")
    dev = bifmeas.load_device(inside)
    check(dev.synthetic and not dev.warnings, "synthetic device folder loads in bifmeas, no naming warnings",
          "; ".join(dev.warnings))
    print("4. compare.py")
    res = {}
    targets = list(bifmeas.load_targets()["id"])
    for name, root in (("inside", inside), ("outside", outside), ("adversarial", adversarial)):
        out = root / "sim_compare"
        r = subprocess.run([py, str(HERE / "compare.py"), str(root), "--sim", str(SIM), "--out", str(out)],
                           cwd=HERE, capture_output=True, text=True, timeout=900)
        check(r.returncode == 0, f"compare.py on '{name}' exits 0", (r.stdout + r.stderr).strip()[-300:])
        res[name] = pd.read_csv(out / "compare.csv", keep_default_na=False, dtype=str)
        rep = (out / "report.md").read_text(encoding="utf-8")
        check("SYNTHETIC" in rep and "| Metric | Simulation | Band | Measured | Deviation | Verdict |" in rep,
              f"{name}/sim_compare/report.md has the table and the SYNTHETIC banner")
        check("| A13-DR | Dynamic range, recording ch1 (PCM1808) | 98.4" in rep,
              f"{name}: RMAA value (not simulated) imported through bifmeas and listed")
        missing = [t for t in targets if f"| {t} " not in rep and f"**{t}**" not in rep]
        check(not missing, f"{name}: all {len(targets)} targets.csv IDs appear in report.md (review m4)",
              ", ".join(missing[:10]))
        devx = bifmeas.load_device(root)
        want = {f"raw/{rf.path.name}" for rf in devx.files
                if (rf.kind == "fr" and rf.test in ("A7", "A8", "A9", "A20"))
                or (rf.kind == "spectrum" and rf.test in ("A4", "A5", "A12", "A17"))}
        got = set(res[name][res[name]["kind"] == "curve"]["file"])
        check(want <= got, f"{name}: every one of the {len(want)} FR / noise files yields a curve row (review m1)",
              ", ".join(sorted(want - got)))
        pngs = list((out / "plots").glob("*.png"))
        check(len(pngs) >= 12, f"{name}: {len(pngs)} PNG plots")
    ins = res["inside"]
    bad = ins[ins["verdict"].isin(["OUTSIDE", "NOT SIMULATED", "NOT EVALUATED", "NOT COMPARED"])]
    check(bad.empty, "inside: no row OUTSIDE / NOT SIMULATED / NOT EVALUATED",
          "; ".join(f"{r.id} {r.condition}: {r.notes}" for r in bad.itertuples())[:600])
    compared = ins[~ins["verdict"].isin(["NOT MEASURED", ""])]
    check(len(compared) >= 60, f"inside: {len(compared)} rows compared")
    curves = ins[ins["kind"] == "curve"]
    check(len(curves) >= 13 and set(curves["verdict"]) <= {"INSIDE", "WITHIN ALLOWANCE"},
          f"inside: {len(curves)} curve comparisons, all inside", ", ".join(sorted(set(curves["verdict"]))))
    o = res["outside"]

    def verdicts(tid, cond=None, kind=None):
        s = o[o["id"] == tid]
        if cond is not None:
            s = s[s["condition"] == cond]
        if kind:
            s = s[s["kind"] == kind]
        return set(s["verdict"])
    expected = [("A7 curve", "gain-max"), ("A7-30Hz", "gain-max"), ("A8 curve", "300r-high"),
                ("A8-20kHz", "300r-high"), ("A4", "short-gain-max"), ("A4 noise density", "short-gain-max"),
                ("A12-noise", "short-gain-0"), ("A12 noise density", "short-gain-0"), ("A10-1kHz", "1khz-p4dbu"),
                ("A16-32", ""), ("5.4-idle", None), ("5.3-plugin-hp", ""), ("A2-max", "")]
    for tid, cond in expected:
        v = verdicts(tid, cond)
        check("OUTSIDE" in v, f"outside: fault {tid} {cond or ''} flagged OUTSIDE", ", ".join(sorted(v)) or "no row")
    for tid, cond in (("A5", "10k-gain-max"), ("A17", "32r-low-short"), ("A7 curve", "gain-0"), ("A16-300", ""),
                      ("A9 curve", "sweep"), ("A3", ""), ("5.3-unmute", ""), ("A8 curve", "32r-low")):
        v = verdicts(tid, cond)
        check(bool(v) and "OUTSIDE" not in v, f"outside: untouched {tid} {cond} not flagged",
              ", ".join(sorted(v)) or "no row")
    print("5. adversarial cases of the attempt-1 review")
    adv = res["adversarial"]

    def av(tid, cond=None):
        s = adv[adv["id"] == tid]
        if cond is not None:
            s = s[s["condition"] == cond]
        return s
    for tid, cond, what in (("A7 curve", "gain-max", "C107 47 pF (HF droop at Gain max)"),
                            ("A8 curve", "300r-high", "extra 41 kHz pole on the headphones"),
                            ("A8-20kHz", "300r-high", "extra 41 kHz pole, scalar"),
                            ("A16-32", "", "headphone power 81 % of nominal (m3)"),
                            ("A15-300HIGH", "", "headphone level +6 %"),
                            ("5.3-unmute", "", "un-mute delay +30 %"),
                            ("5.4-idle", "5v0", f"idle {idle:.0f} mA at 5.0 V: inside the 4.5 V band, outside the "
                                                "5.0 V band (m2)"),
                            ("A7-20kHz", "gain-max", "manual -0.1 dB judged at Gain max (m2)"),
                            ("A2-half", "", "31 dB at half rotation: outside the 20 … 30 dB window (m5)")):
        v = set(av(tid, cond)["verdict"])
        check(v == {"OUTSIDE"}, f"adversarial: {what} -> OUTSIDE", ", ".join(sorted(v)) or "no row")
    check(idle <= sim.v("5.4-idle", "4v5", "max"),
          "adversarial: that idle value lies inside the attempt-1 union band (the m2 case is real)")
    r = av("A8 curve", "32r-high")
    check(set(r["verdict"]) == {"NOT SIMULATED"} and r["notes"].str.contains("not simulated: condition 32r-high").all(),
          "adversarial: FR file with an unsimulated condition reported 'not simulated: condition 32r-high' (m1)",
          ", ".join(r["verdict"]) or "no row")
    r = av("A8-20kHz", "32r-high")
    check(set(r["verdict"]) == {"NOT SIMULATED"}, "adversarial: its scalar rows are NOT SIMULATED, not a union band",
          ", ".join(r["verdict"]) or "no row")
    r = av("A10-1kHz", "1khz-p4dbu-gain-20")
    check(set(r["verdict"]) == {"NOT SIMULATED"}, "adversarial: THD+N file at Gain +20 dB reported NOT SIMULATED",
          ", ".join(r["verdict"]) or "no row")
    v = set(av("A7 curve", "gain-0")["verdict"])
    check(bool(v) and "OUTSIDE" not in v, "adversarial: C102 47 nF (0.04 dB at 10 Hz) is not flagged",
          ", ".join(sorted(v)))
    v = set(o[o["id"] == "A2-half"]["verdict"])
    check(v == {"CONSISTENT"}, "outside: A2-half at the simulated taper point is CONSISTENT (kind target, m5)",
          ", ".join(sorted(v)))
    n_ok = sum(ok for ok, _ in RESULTS)
    print(f"\nselftest: {n_ok}/{len(RESULTS)} checks passed")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
