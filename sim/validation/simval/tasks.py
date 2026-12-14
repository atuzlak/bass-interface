"""Simulation tasks: one function per metric group, each simulates ONE unit (run index) and returns
{"scalars": {"<id>|<cond>": value}, "curves": {key: {column: list}}}.

Scalar keys use the test IDs of docs/measurements/tools/targets.csv (A7-30Hz, A16-32, 5.3-plugin-hp ...) and a
condition that matches the measurement file names of docs/measurements/README.md section 6.2 (gain-max, 32r-low ...);
an empty condition means "the one condition the test plan names".
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

from . import core, decks
from .core import ROOT, Unit, bisect_level, cleanup, harmonic_analysis, read_wrdata, run_deck

sys.path.insert(0, str(ROOT / "docs/measurements/tools"))
import bifmeas  # noqa: E402  (the measurement kit's API: same metric definitions for sim and measurement)

DBU = 0.774597
ADC_FS_BASS_RMS = 2.345          # V RMS on BASS that reads 0 dBFS on ch1 (04 section 2)
VOL_FS_PEAK = 2.970              # V peak on the volume followers at digital full scale, Volume fully up


def dbu(v_rms: float) -> float:
    return 20 * math.log10(max(v_rms, 1e-30) / DBU)


def key(tid: str, cond: str = "") -> str:
    return f"{tid}|{cond}"


# ============================================================================================ AC
FR_FILES = [  # file stem (as measured files are named), AC run, node
    ("A7__line-l__gain-0__fr", "r1", "line"),
    ("A7__line-l__gain-max__fr", "r3", "line"),
    ("A8__hp-l__300r-high__fr", "r1", "hp"),
    ("A8__hp-l__32r-low__fr", "r2", "hp"),
    ("A9__rec-ch1__sweep__fr", "r1", "q1"),
    ("A9__rec-ch2__sweep__fr", "r1", "q2"),
    ("A20__xlr__1k2-load__fr", "r1", "dihot"),
]


def _at(f, y, f0):
    return float(np.interp(np.log10(f0), np.log10(f), y))


def task_ac(u: Unit, setup: decks.Setup, work: Path, nominal_detail: bool) -> dict:
    _, d, _ = run_deck(decks.chain(u, setup, "gen", True, decks.ac_control()), work, f"ac{u.run}")
    try:
        runs = {}
        for name, *_ in decks.AC_RUNS:
            arr = read_wrdata(d / f"{name}.txt")
            cols = (d / f"{name}.txt").read_text().splitlines()[0].split()
            runs[name] = {c: arr[:, i] for i, c in enumerate(cols)}
    finally:
        cleanup(d)
    sc, cv = {}, {}
    f = runs["r1"]["frequency"]
    for stem, run, node in FR_FILES:
        m = runs[run][f"m_{node}"]
        lvl = 20 * np.log10(np.maximum(m, 1e-30))
        fr = bifmeas.FrequencyResponse(freq_hz=f, level_db=lvl, phase_deg=runs[run][f"p_{node}"], unit="dB")
        cv["fr:" + stem] = {"freq_hz": f.tolist(), "level_db": lvl.tolist(), "phase_deg": runs[run][f"p_{node}"].tolist()}
        test, path, cond, _ = stem.split("__")
        for f0, tid in ((10.0, "-10Hz"), (30.0, "-30Hz"), (20000.0, "-20kHz")):
            if test in ("A7", "A8") or (test == "A20" and f0 == 30.0):
                sc[key(test + tid, cond)] = bifmeas.fr_relative(fr, f0)
        if test == "A8":
            sc[key("A8-peak", cond)] = bifmeas.fr_peak(fr)
        if test == "A9":
            sc[key("A9-" + path.split("-")[1], "")] = bifmeas.fr_relative(fr, 10.0)
    r1, r3 = runs["r1"], runs["r3"]
    g = lambda r, n: _at(f, 20 * np.log10(runs[r][f"m_{n}"]), 1000.0)   # noqa: E731
    sc[key("A1-100Hz")] = _at(f, r1["zin"], 100.0) / 1e6
    sc[key("A1-1kHz")] = _at(f, r1["zin"], 1000.0) / 1e6
    sc[key("A2-min")] = g("r1", "bass") - g("r1", "buf")
    sc[key("A2-max")] = g("r3", "bass") - g("r3", "buf")
    sc[key("A2-half")] = g("r5", "bass") - g("r5", "buf")
    sc[key("A3")] = g("r6", "bass") - g("r1", "bass")
    sc[key("A15-HIGH")] = g("r1", "hp") - g("r1", "vol")
    sc[key("A15-LOW")] = g("r4", "hp") - g("r4", "vol")
    sc[key("A19")] = g("r1", "line") - g("r1", "vol")
    sc[key("A20-level")] = g("r7", "dihot") - g("r7", "buf")
    sc[key("gain-line", "gain-max")] = g("r3", "line")      # input -> line out at Gain max (EIN reference)
    sc[key("gain-line", "gain-0")] = g("r1", "line")
    return {"scalars": sc, "curves": cv}


# ============================================================================================ noise
def integrate_psd(f, vden, band=(20.0, 20000.0), weighting=None) -> float:
    """RMS voltage of a noise density (V/rtHz on a log grid) over the band; optional A-weighting."""
    ff = np.logspace(math.log10(band[0]), math.log10(band[1]), 6000)
    psd = 10 ** np.interp(np.log10(ff), np.log10(f), np.log10(np.asarray(vden) ** 2))
    if weighting == "A":
        psd = psd * 10 ** (bifmeas.a_weighting_db(ff) / 10)
    return float(math.sqrt(np.trapezoid(psd, ff)))


NOISE_FILES = {"A4": "A4__line-l__short-gain-max__spectrum", "A5": "A5__line-l__10k-gain-max__spectrum",
               "A12": "A12__line-l__short-gain-0__spectrum", "A17": "A17__hp-l__32r-low-short__spectrum"}


def task_noise(u: Unit, setup: decks.Setup, work: Path, nominal_detail: bool) -> dict:
    vals, d, _ = run_deck(decks.chain(u, setup, "plug", True, decks.noise_control()), work, f"noise{u.run}")
    try:
        dens = {}
        for name, *_ in decks.NOISE_RUNS:
            a = read_wrdata(d / f"noise_{name}.txt")
            dens[name] = (a[:, 0], a[:, 1])
    finally:
        cleanup(d)
    sc, cv = {}, {}
    for name, (f, v) in dens.items():
        stem = NOISE_FILES[name]
        cond = stem.split("__")[2]
        cv["noise:" + stem] = {"freq_hz": f.tolist(), "v_rthz": v.tolist()}
        n_u = integrate_psd(f, v)
        n_a = integrate_psd(f, v, weighting="A")
        gain = vals[f"gain_{name.lower()}"]
        if name in ("A4", "A5"):
            sc[key(name, cond)] = dbu(n_u) - 20 * math.log10(gain)              # EIN, test-plan method
            sc[key(name + "(A)", cond)] = dbu(n_a) - 20 * math.log10(gain)
            sc[key("out-noise", cond)] = dbu(n_u)
        elif name == "A12":
            sc[key("A12-noise", cond)] = dbu(n_u)
            sc[key("A12-noise(A)", cond)] = dbu(n_a)
        else:
            sc[key("A17", cond)] = n_u * 1e6
            sc[key("A17(A)", cond)] = n_a * 1e6
    return {"scalars": sc, "curves": cv}


# ============================================================================================ THD vs level, clip
def _thd_point(u, setup, work, amp, f0):
    ctrl = decks.tran_control(f0)
    netlist = decks.chain(u, setup, "gen", False, ctrl).replace(
        ".param a=0 rpad=1g rsw=1g rl=300 rdil=600 amp=0.1 f0=1k rsrc=1m",
        f".param a=0 rpad=1g rsw=1g rl=300 rdil=600 amp={amp:.8g} f0={f0:g} rsrc=1m")
    _, d, _ = run_deck(netlist, work, f"thd{u.run}")
    try:
        w = read_wrdata(d / "wave.txt")
    finally:
        cleanup(d)
    line = harmonic_analysis(w[:4096, 1], 8)
    bass = harmonic_analysis(w[:4096, 2], 8)
    return {"amp": amp, "in_dbu": dbu(amp / math.sqrt(2)), "out_dbu": dbu(line["fund_rms"]),
            "thd_pct": line["thd_pct"], "bass_rms": bass["fund_rms"], "line_rms": line["fund_rms"]}


THD_LEVELS_NOM = np.round(np.logspace(math.log10(0.1), math.log10(9.0), 25), 5)
THD_LEVELS_MC = np.round(np.logspace(math.log10(0.5), math.log10(8.5), 10), 5)


def _task_thd(u, setup, work, nominal_detail, f0, tag):
    sc, cv = {}, {}
    small = _thd_point(u, setup, work, 0.5, f0)
    g = small["line_rms"] / (0.5 / math.sqrt(2))                     # generator EMF -> line out
    levels = THD_LEVELS_NOM if nominal_detail else (THD_LEVELS_MC if f0 >= 500 else [])
    pts = [_thd_point(u, setup, work, float(a), f0) for a in levels]
    if pts:
        cv[f"thd:line-l__{tag}-gain-0"] = {k: [p[k] for p in pts] for k in ("amp", "in_dbu", "out_dbu", "thd_pct")}

    def f01(x):
        p = _thd_point(u, setup, work, x, f0)
        return p["thd_pct"], p
    lo, hi, best, _ = bisect_level(f01, 3.0, 10.0, 0.1, 9 if f0 >= 500 else 8)
    if best is None:
        raise RuntimeError("clip search: THD above 0.1 % already at 3 V peak")
    p = best[1]
    cond = "" if f0 >= 500 else "31hz"
    sc[key("A12-maxout", cond)] = p["out_dbu"]
    sc[key("A6", cond)] = 20 * math.log10(p["bass_rms"] / ADC_FS_BASS_RMS)
    sc[key("A6-swing", cond)] = p["bass_rms"] * math.sqrt(2)        # clean peak swing at the gain stage (= buffer at 0 dB)
    if f0 >= 500:
        lo1, hi1, best1, _ = bisect_level(lambda x: f01(x), lo, 12.0, 1.0, 7)
        if best1:
            sc[key("clip-1pct", tag)] = best1[1]["out_dbu"]
    # +4 dBu at the line output (A10) and, at 31 Hz, 4 V RMS (A11-line)
    a4 = 1.2283 * math.sqrt(2) / g
    sc[key("thd@+4dBu", tag)] = _thd_point(u, setup, work, a4, f0)["thd_pct"]
    if f0 < 500:
        sc[key("A11-line", "31hz-4vrms")] = _thd_point(u, setup, work, 4.0 * math.sqrt(2) / g, f0)["thd_pct"]
    return {"scalars": sc, "curves": cv}


def task_thd1k(u, setup, work, nominal_detail):
    return _task_thd(u, setup, work, nominal_detail, 1000.0, "1khz")


def task_thd31(u, setup, work, nominal_detail):
    return _task_thd(u, setup, work, nominal_detail, 31.25, "31hz")


# ============================================================================================ headphone power
def _hp_point(u, setup, work, amp, f0, rl, low):
    _, d, _ = run_deck(decks.hp_deck(u, setup, amp, f0, rl, low), work, f"hp{u.run}")
    try:
        w = read_wrdata(d / "wave.txt")
    finally:
        cleanup(d)
    h = harmonic_analysis(w[:4096, 1], 8)
    return {"amp": amp, "vrms": h["rms"], "p_mw": h["rms"] ** 2 / rl * 1e3, "thd_pct": h["thd_pct"]}


HP_LOADS = (32, 300, 150)


def task_hp(u: Unit, setup: decks.Setup, work: Path, nominal_detail: bool) -> dict:
    sc, cv = {}, {}
    for rl in HP_LOADS:
        f = lambda x: (lambda p: (p["thd_pct"], p))(_hp_point(u, setup, work, x, 31.25, rl, False))  # noqa: E731
        lo, hi, best, ev = bisect_level(f, 0.5, 7.0, 1.0, 9)
        p31 = best[1]
        p_final = p31["p_mw"]
        chk = _hp_point(u, setup, work, p31["amp"], 1000.0, rl, False)
        if chk["thd_pct"] > 1.0:
            g = lambda x: (lambda p: (p["thd_pct"], p))(_hp_point(u, setup, work, x, 1000.0, rl, False))  # noqa: E731
            _, _, b1, _ = bisect_level(g, 0.5, p31["amp"], 1.0, 7)
            p_final = min(p_final, b1[1]["p_mw"])
        sc[key(f"A16-{rl}")] = p_final
        sc[key(f"A16-{rl}", "31hz")] = p31["p_mw"]
        if nominal_detail:
            pts = [_hp_point(u, setup, work, float(a), 31.25, rl, False)
                   for a in np.round(np.logspace(math.log10(0.3), math.log10(min(7.0, p31["amp"] * 1.5)), 14), 4)]
            cv[f"hp:hp-l__{rl}r-high__31hz"] = {k: [p[k] for p in pts] for k in ("amp", "vrms", "p_mw", "thd_pct")}
    fs300 = _hp_point(u, setup, work, VOL_FS_PEAK, 31.25, 300, False)
    fs32 = _hp_point(u, setup, work, VOL_FS_PEAK, 31.25, 32, True)
    sc[key("A15-300HIGH")] = fs300["vrms"]
    sc[key("A15-32LOW")] = fs32["vrms"]
    sc[key("A15-THD31", "300r-high-fs")] = fs300["thd_pct"]
    sc[key("A15-THD31", "32r-low-fs")] = fs32["thd_pct"]
    return {"scalars": sc, "curves": cv}


# ============================================================================================ pops, offsets, supply
POP_MAP = {"pop_up_mv": "5.3-plugin-hp", "pop_line_up_mv": "5.3-plugin-line", "t_unmute_s": "5.3-unmute",
           "t_mute_ms": "5.3-pull-mute", "pop_down_mv": "5.3-pull-hp", "pop_line_down_mv": "5.3-pull-line",
           "t_line_mute_ms": "5.3-hp-mute", "t_line_unmute_ms": "5.3-hp-unmute",
           "vth_fall_v": "vth-fall-node", "vth_rise_v": "vth-rise-node", "pop_line_muted_mv": "pop-line-muted"}


def task_pop(u: Unit, setup: decks.Setup, work: Path, nominal_detail: bool) -> dict:
    vals, d, _ = run_deck(decks.pop_deck(u, setup, nominal_detail), work, f"pop{u.run}", timeout=900)
    cv = {}
    try:
        if nominal_detail:
            a = read_wrdata(d / "pop.txt")
            t = a[:, 0]
            edges = np.arange(0.0, 5.0 + 1e-9, 1e-3)
            idx = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, len(edges) - 2)
            env = {"time_s": edges[:-1].tolist()}
            for col, name, scale in ((1, "hp", 1e3), (2, "line", 1e3)):
                y = a[:, col] * scale
                mn = np.full(len(edges) - 1, np.nan)
                mx = np.full(len(edges) - 1, np.nan)
                np.fmin.at(mn, idx, y)
                np.fmax.at(mx, idx, y)
                env[f"{name}_min_mv"] = mn.tolist()
                env[f"{name}_max_mv"] = mx.tolist()
            for col, name in ((3, "v5_v"), (4, "vp_v"), (5, "vgs_hp_v"), (6, "vgs_line_v")):
                env[name] = np.interp(edges[:-1], t, a[:, col]).tolist()
            cv["pop:usb-plug-hp-plug-usb-pull"] = env
    finally:
        cleanup(d)
    sc = {key(POP_MAP[k]): v for k, v in vals.items() if k in POP_MAP}
    missing = [k for k in POP_MAP if k not in vals]
    if missing:
        raise RuntimeError(f"pop deck: missing results {missing}")
    sc[key("rpath")] = u.uniform("vbus.rpath", 0.15, 0.26, 0.175)
    return {"scalars": sc, "curves": cv}


def task_dc(u: Unit, setup: decks.Setup, work: Path, nominal_detail: bool) -> dict:
    vals, d, _ = run_deck(decks.dc_deck(u, setup), work, f"dc{u.run}")
    cleanup(d)
    hi, lo, ln = vals["hp_high_mv"], vals["hp_low_mv"], vals["line_mv"]
    return {"scalars": {key("A18-HP"): max(abs(hi), abs(lo)), key("A18-step"): abs(hi - lo),
                        key("A18-line"): abs(ln)}, "curves": {}}


SUPPLY_IDS = {"idle-5v0": ("5.4-idle", "5v0"), "idle-4v5": ("5.4-idle", "4v5"),
              "low32-fs-4v5": ("5.4-low32", ""), "high150-fs-4v5": ("5.4-high150", ""),
              "high300-clip-4v5": ("5.4-high300clip", ""), "high150-clip-4v5": ("5.4-high150clip", "")}


def task_supply(u: Unit, setup: decks.Setup, work: Path, nominal_detail: bool) -> dict:
    sc, cv = {}, {}
    for case in decks.SUPPLY_CASES:
        wave = nominal_detail and case[0] == "idle-5v0"
        vals, d, _ = run_deck(decks.supply_deck(u, case, wave), work, f"sup{u.run}", timeout=900)
        try:
            if wave:
                a = read_wrdata(d / "supply.txt")
                step = max(1, int(round(1e-3 / (a[1, 0] - a[0, 0]))))
                cv["supply:startup-idle-5v0"] = {"time_s": a[::step, 0].tolist(), "iin_ma": a[::step, 1].tolist(),
                                                 "vp_v": a[::step, 2].tolist(), "vn_v": a[::step, 3].tolist()}
        finally:
            cleanup(d)
        tid, cond = SUPPLY_IDS[case[0]]
        sc[key(tid, cond)] = vals["iin_avg_ma"]
        if case[0] == "idle-5v0":
            sc[key("2.2-peak")] = vals["iin_peak_ma"]
            sc[key("2.2-rails")] = vals["t_rails_s"]
            sc[key("2.2-idle")] = vals["iin_avg_ma"]
            sc[key("5.4-idle-power")] = 5.0 * vals["iin_avg_ma"] / 1000.0
            sc[key("3.1-8V2")] = vals["vpos_final_v"]
            sc[key("3.1-7V8N")] = vals["vneg_final_v"]
    return {"scalars": sc, "curves": cv}


TASKS = {"ac": task_ac, "noise": task_noise, "thd1k": task_thd1k, "thd31": task_thd31, "hp": task_hp,
         "pop": task_pop, "dc": task_dc, "supply": task_supply}
# slowest first, so the process pool stays busy
ORDER = ("pop", "hp", "supply", "thd31", "thd1k", "noise", "ac", "dc")


def derived(row: dict) -> dict:
    """Metrics combined from several groups of the same unit (run)."""
    out = {}
    g = lambda k: row.get(k, float("nan"))   # noqa: E731
    n12 = g(key("A12-noise", "short-gain-0"))
    out[key("A12-DR")] = g(key("A12-maxout")) - n12
    sig = 1.2283
    nrel = (10 ** (n12 / 20) * DBU) / sig
    for tag, tid in (("1khz", "A10-1kHz"), ("31hz", "A10-31Hz")):
        thd = g(key("thd@+4dBu", tag)) / 100
        out[key(tid, f"{tag}-p4dbu")] = 100 * math.sqrt(thd ** 2 + nrel ** 2)   # THD + noise of the model
    i_tone = g(key("5.4-low32"))
    rp = g(key("rpath"))
    out[key("3.5-fall")] = g(key("vth-fall-node")) + rp * i_tone / 1000
    out[key("3.5-rise")] = g(key("vth-rise-node")) + rp * g(key("5.4-idle", "4v5")) / 1000
    return out
