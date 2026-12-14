#!/usr/bin/env python3
"""bass-(inter)face prototype v1 - simulations that produce the bench quantities of docs/10_test_plan.md, with
Monte Carlo tolerance bands.  ngspice runs in batch mode (ngspice -b) for every deck.

    .venv/bin/python sim/validation/run_all.py            full run: nominal + 100 Monte Carlo units -> out/
    .venv/bin/python sim/validation/run_all.py --quick    nominal + 10 units -> out/quick/ (the full run's bands stay)

Groups (each simulates every unit): ac (frequency responses, gains, impedances), noise (density, EIN, A-weighted),
thd1k / thd31 (THD vs level, clip point, headroom), hp (headphone power 32 / 150 / 300 ohm), pop (power-up / plug /
pull transients, supervisor thresholds), dc (offsets), supply (start-up and supply currents).
Set-up modelled (--rgen, --cable-pf, --out-cable-pf, --rin-ref, --cin-ref-pf): see README.md.
Exit code 0 = every metric has the requested number of Monte Carlo runs and no deck failed.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from simval import core, decks, metrics, rewcsv, tasks  # noqa: E402

TARGETS_CSV = core.ROOT / "docs/measurements/tools/targets.csv"


def _one(group: str, run: int, seed: int, setup: dict, work: str):
    u = core.Unit(run=run, seed=seed)
    core.RETRIES.clear()
    t0 = time.time()
    try:
        res = tasks.TASKS[group](u, decks.Setup(**setup), Path(work), run == 0)
        res["error"] = None
    except Exception as e:                                   # noqa: BLE001 - reported per run
        res = {"scalars": {}, "curves": {}, "error": f"{type(e).__name__}: {e}"}
    res.update(group=group, run=run, seconds=time.time() - t0, drawn=u.drawn, retries=list(core.RETRIES))
    return res


def band(values):
    v = np.asarray([x for x in values if x is not None and math.isfinite(x)], float)
    if v.size == 0:
        return math.nan, math.nan, math.nan, 0
    return float(v.min()), float(np.median(v)), float(v.max()), int(v.size)


def curve_band(runs: dict, xkey: str, ykey: str, transform=None):
    """runs: {run: curve dict}.  All curves share the x grid of run 0 (same decks) -> nominal, min, median, max."""
    x = np.asarray(runs[0][xkey], float)
    ys = {}
    for r, c in runs.items():
        y = np.asarray(c[ykey], float)
        if len(y) != len(x):
            y = np.interp(x, np.asarray(c[xkey], float), y)
        ys[r] = transform(x, y) if transform else y
    mc = np.array([ys[r] for r in ys if r > 0]) if any(r > 0 for r in ys) else np.array([ys[0]])
    lo = np.minimum(mc.min(axis=0), ys[0])            # the band always contains the nominal unit (C-V04)
    hi = np.maximum(mc.max(axis=0), ys[0])
    return x, ys[0], lo, np.median(mc, axis=0), hi, len(mc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="10 Monte Carlo units, output to out/quick/")
    ap.add_argument("--runs", type=int, help="Monte Carlo units (default 100, --quick 10)")
    ap.add_argument("--out", type=Path, help="output folder (default out/ or out/quick/)")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--seed", type=int, default=20261124)
    ap.add_argument("--groups", default=",".join(tasks.ORDER), help="comma list, default all")
    d = decks.Setup()
    ap.add_argument("--rgen", type=float, default=d.rgen, help="generator source impedance, ohm")
    ap.add_argument("--cable-pf", type=float, default=d.cable_pf, help="instrument cable to the bass input, pF")
    ap.add_argument("--out-cable-pf", type=float, default=d.out_cable_pf, help="output measurement cables, pF")
    ap.add_argument("--rin-ref", type=float, default=d.rin_ref, help="reference interface input impedance, ohm")
    ap.add_argument("--cin-ref-pf", type=float, default=d.cin_ref_pf, help="reference interface input capacitance, pF")
    a = ap.parse_args(argv)
    nmc = a.runs if a.runs is not None else (10 if a.quick else 100)
    out = a.out or (HERE / "out/quick" if a.quick else HERE / "out")
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = out / ".work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    setup = decks.Setup(rgen=a.rgen, cable_pf=a.cable_pf, out_cable_pf=a.out_cable_pf, rin_ref=a.rin_ref,
                        cin_ref_pf=a.cin_ref_pf).as_dict()
    groups = [g for g in tasks.ORDER if g in a.groups.split(",")]
    jobs = [(g, r) for g in groups for r in range(nmc + 1)]
    print(f"sim/validation: {len(groups)} groups x {nmc + 1} units (nominal + {nmc} Monte Carlo) = {len(jobs)} "
          f"jobs on {a.jobs} processes, ngspice {core.ngspice_version()}, output {out}", flush=True)
    t0 = time.time()
    results = []
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(_one, g, r, a.seed, setup, str(work)) for g, r in jobs]
        for i, fu in enumerate(as_completed(futs), 1):
            res = fu.result()
            results.append(res)
            if res["error"]:
                print(f"  FAILED {res['group']} run {res['run']}: {res['error'][:300]}", flush=True)
            if i % max(1, len(jobs) // 20) == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)} jobs, {time.time() - t0:.0f} s", flush=True)
    runtime = time.time() - t0
    shutil.rmtree(work, ignore_errors=True)

    # ------------------------------------------------------------------ scalars per run
    rows: dict[int, dict] = {}
    drawn: dict[int, dict] = {}
    failures = []
    retries = [f"{res['group']} run {res['run']}: {x}" for res in results for x in res.get("retries", [])]
    gsec: dict[str, float] = {}
    for res in results:
        rows.setdefault(res["run"], {}).update(res["scalars"])
        drawn.setdefault(res["run"], {}).update(res["drawn"])
        gsec[res["group"]] = gsec.get(res["group"], 0.0) + res["seconds"]
        if res["error"]:
            failures.append((res["group"], res["run"], res["error"]))
    for r in rows:
        if all(g in groups for g in ("noise", "thd1k", "thd31", "pop", "supply")):
            rows[r].update(tasks.derived(rows[r]))
    runs_df = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    runs_df.index.name = "run"
    runs_df.to_csv(out / "mc_runs.csv", float_format="%.7g")
    pd.DataFrame.from_dict(drawn, orient="index").sort_index().rename_axis("run").to_csv(
        out / "mc_components.csv", float_format="%.7g")

    tgt = pd.read_csv(TARGETS_CSV, dtype=str, keep_default_na=False).set_index("id")
    recs = []
    for col in runs_df.columns:
        tid, cond = col.split("|", 1)
        m = metrics.meta(tid)
        nom = runs_df.loc[0, col] if 0 in runs_df.index else math.nan
        mn, med, mx, n = band(runs_df.loc[runs_df.index > 0, col].tolist())
        mn, mx = min(mn, nom), max(mx, nom)            # the band always contains the nominal unit (C-V04)
        lo = hi = math.nan
        target = ""
        if tid in tgt.index:
            t = tgt.loc[tid]
            lo = float(t["lo"]) if t["lo"] not in ("", None) else math.nan
            hi = float(t["hi"]) if t["hi"] not in ("", None) else math.nan
            target = t["target"]
        recs.append({"id": tid, "condition": cond, "quantity": m["quantity"], "unit": m["unit"],
                     "nominal": nom, "min": mn, "median": med, "max": mx, "n_mc": n, "kind": m["kind"],
                     "allowance": m["allow"], "allowance_type": m["allow_type"], "target": target,
                     "target_lo": lo, "target_hi": hi, "source": m["source"]})
    sm = pd.DataFrame(recs).sort_values(["kind", "id", "condition"], key=lambda s: s.map(
        {"band": 0, "target": 1, "floor": 2, "ceiling": 3, "info": 4}).fillna(s) if s.name == "kind" else s)
    sm.to_csv(out / "sim_metrics.csv", index=False, float_format="%.7g")

    def verdict(v, lo, hi):
        if not math.isfinite(v):
            return "n/a"
        if (math.isfinite(lo) and v < lo) or (math.isfinite(hi) and v > hi):
            return "FAIL"
        return "PASS"
    tv = []
    for _, r in sm.iterrows():
        if not (math.isfinite(r["target_lo"]) or math.isfinite(r["target_hi"])):
            continue
        vn = verdict(r["nominal"], r["target_lo"], r["target_hi"])
        vmin, vmax = verdict(r["min"], r["target_lo"], r["target_hi"]), verdict(r["max"], r["target_lo"], r["target_hi"])
        vb = "PASS" if vmin == vmax == "PASS" else ("FAIL" if vmin == vmax == "FAIL" else "MARGINAL")
        tv.append({"id": r["id"], "condition": r["condition"], "unit": r["unit"], "target": r["target"],
                   "nominal": r["nominal"], "min": r["min"], "max": r["max"], "nominal_vs_target": vn,
                   "band_vs_target": vb, "kind": r["kind"]})
    pd.DataFrame(tv).to_csv(out / "sim_vs_targets.csv", index=False, float_format="%.6g")

    # ------------------------------------------------------------------ curves
    curves: dict[str, dict[int, dict]] = {}
    for res in results:
        for k, c in res["curves"].items():
            curves.setdefault(k, {})[res["run"]] = c
    files = []
    note = {"Monte Carlo": f"{nmc} units, seed {a.seed}", "Set-up": json.dumps(setup)}
    for k, runs in sorted(curves.items()):
        kind, stem = k.split(":", 1)
        if 0 not in runs:
            continue
        nom = runs[0]
        if kind == "fr":
            rewcsv.write_fr(out / f"{stem}.csv", stem.replace("__", " ") + " (nominal)", nom["freq_hz"],
                            nom["level_db"], nom["phase_deg"], note)
            rel = lambda x, y: y - np.interp(3.0, x, y)   # noqa: E731  (x = log10 f; re 1 kHz)
            x, y0, lo, md, hi, n = curve_band({r: {"f": np.log10(c["freq_hz"]), "y": c["level_db"]}
                                               for r, c in runs.items()}, "f", "y", rel)
            rewcsv.write_table(out / f"band__{stem}.csv", f"{stem} Monte Carlo band re 1 kHz",
                               ["Freq(Hz)", "nominal_rel_db", "min_rel_db", "median_rel_db", "max_rel_db",
                                "nominal_abs_db"], [10 ** x, y0, lo, md, hi, nom["level_db"]],
                               {**note, "Runs in band": n})
            files += [f"{stem}.csv", f"band__{stem}.csv"]
        elif kind == "noise":
            rewcsv.write_spectrum(out / f"{stem}.csv", stem.replace("__", " ") + " (nominal)", nom["freq_hz"],
                                  nom["v_rthz"], note)
            to_dbu = lambda x, y: 20 * np.log10(np.maximum(y, 1e-30) / rewcsv.DBU)   # noqa: E731
            x, y0, lo, md, hi, n = curve_band(runs, "freq_hz", "v_rthz", to_dbu)
            rewcsv.write_table(out / f"band__{stem}__density.csv", f"{stem} noise density, Monte Carlo band",
                               ["Freq(Hz)", "nominal_dbu_rthz", "min_dbu_rthz", "median_dbu_rthz",
                                "max_dbu_rthz"], [x, y0, lo, md, hi], {**note, "Runs in band": n})
            files += [f"{stem}.csv", f"band__{stem}__density.csv"]
        elif kind == "thd":
            rewcsv.write_table(out / f"thd_vs_level__{stem}.csv", f"THD vs level {stem} (nominal)",
                               ["Generator amplitude (V peak)", "Input (dBu)", "Line out (dBu)", "THD (%)"],
                               [nom["amp"], nom["in_dbu"], nom["out_dbu"], nom["thd_pct"]], note)
            files.append(f"thd_vs_level__{stem}.csv")
            mc = {r: c for r, c in runs.items() if r > 0}
            if mc:
                amps = np.asarray(next(iter(mc.values()))["amp"])
                th = np.array([c["thd_pct"] for c in mc.values()])
                lv = np.array([c["out_dbu"] for c in mc.values()])
                th = np.vstack([th, np.interp(amps, nom["amp"], nom["thd_pct"])])
                lv = np.vstack([lv, np.interp(amps, nom["amp"], nom["out_dbu"])])
                rewcsv.write_table(out / f"band__thd_vs_level__{stem}.csv", f"THD vs level {stem}, Monte Carlo band",
                                   ["Generator amplitude (V peak)", "Input (dBu)", "out_min_dbu", "out_median_dbu",
                                    "out_max_dbu", "thd_min_pct", "thd_median_pct", "thd_max_pct"],
                                   [amps, [tasks.dbu(x / math.sqrt(2)) for x in amps], lv.min(0), np.median(lv, 0),
                                    lv.max(0), th.min(0), np.median(th, 0), th.max(0)],
                                   {**note, "Runs in band": len(mc)})
                files.append(f"band__thd_vs_level__{stem}.csv")
        elif kind == "hp":
            rewcsv.write_table(out / f"hp_power__{stem}.csv", f"Headphone power sweep {stem} (nominal, both channels)",
                               ["VOL amplitude (V peak)", "Jack (V RMS)", "Power (mW)", "THD (%)"],
                               [nom["amp"], nom["vrms"], nom["p_mw"], nom["thd_pct"]], note)
            files.append(f"hp_power__{stem}.csv")
        elif kind == "pop":
            cols = ["time_s", "hp_min_mv", "hp_max_mv", "line_min_mv", "line_max_mv", "v5_v", "vp_v",
                    "vgs_hp_v", "vgs_line_v"]
            rewcsv.write_table(out / f"pop__{stem}__envelope.csv",
                               "Power-up / headphone plug / USB pull, 1 ms min-max envelope (nominal)",
                               ["Time(s)", "hp_min(mV)", "hp_max(mV)", "line_min(mV)", "line_max(mV)", "+5V(V)",
                                "+8V2(V)", "VGS_hp_mute(V)", "VGS_line_mute(V)"], [nom[c] for c in cols],
                               {**note, "Events": "USB plug-in 10 ms, headphone in 1.5 s, out 2.0 s, USB pulled 3.0 s",
                                "Pop sources": "1 V thump stand-in behind 5 ohm / 680 ohm (sim/power_sequence.cir)"})
            files.append(f"pop__{stem}__envelope.csv")
        elif kind == "supply":
            rewcsv.write_table(out / f"supply__{stem}.csv", "Start-up input current, 5.0 V, idle (nominal)",
                               ["Time(s)", "Iin(mA)", "+8V2(V)", "-7V8(V)"],
                               [nom["time_s"], nom["iin_ma"], nom["vp_v"], nom["vn_v"]], note)
            files.append(f"supply__{stem}.csv")

    # ------------------------------------------------------------------ run info and checks
    short = sm[(sm["kind"] != "info") & (sm["n_mc"] < nmc)]
    info = {"mode": "quick" if a.quick else "full", "monte_carlo_units": nmc, "seed": a.seed,
            "runtime_s": round(runtime, 1), "cpu_s_per_group": {g: round(s, 1) for g, s in gsec.items()},
            "processes": a.jobs, "ngspice": core.ngspice_version(), "setup": setup, "groups": groups,
            "failures": [{"group": g, "run": r, "error": e[:500]} for g, r, e in failures],
            "convergence_retries": retries,
            "metrics": int((sm["kind"] != "info").sum()), "files": sorted(files),
            "date": time.strftime("%Y-%m-%d %H:%M")}
    (out / "run_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    pd.DataFrame([{"key": k, "value": json.dumps(v) if isinstance(v, (dict, list)) else v}
                  for k, v in info.items() if k != "files"]).to_csv(out / "run_info.csv", index=False)
    print(f"done in {runtime:.0f} s: {info['metrics']} compared metrics, {len(files)} curve files, "
          f"{len(failures)} failed jobs, {len(retries)} deck runs repeated with Gear integration -> {out}")
    if failures or not short.empty:
        if not short.empty:
            print("metrics with fewer Monte Carlo runs than requested:\n" +
                  short[["id", "condition", "n_mc"]].to_string(index=False))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
