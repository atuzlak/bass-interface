"""Figures of the measurement part, from data/meas_results.json and data/curves/*.csv. Vector PDF, no titles."""
import csv, json, re
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotstyle as ps

PART = Path(__file__).resolve().parents[1]
DATA, FIG, SIM = PART / "data", PART / "figures", PART.parent / "simulation"
FIG.mkdir(exist_ok=True)
R = json.loads((DATA / "meas_results.json").read_text())
M = dict(re.findall(r"\\newcommand\{\\(Mx\w+)\}\{([^}]*)\}", (DATA / "meas_numbers.tex").read_text()))
OI = ps.OI
DEV = [("Proto", "prototype", "prototype", OI["blue"], "o", "-"),
       ("RefInst", "reference_inst", "reference, instrument mode", OI["vermillion"], "s", "--"),
       ("RefLine", "reference_line", "reference, line mode", OI["green"], "^", "-.")]
W = 17.0 / 2.54


def v(name): return float(M["Mx" + name + "Val"]), float(M["Mx" + name + "U"])


def curve(p):
    rows = [l for l in open(p) if not l.startswith("# SIM")]
    head = rows[0].lstrip("# ").strip().split(",")
    a = np.array([[float(x or "nan") for x in l.split(",")] for l in rows[1:]])
    return {h: a[:, i] for i, h in enumerate(head)}


def fig(h, n=1, w=W, **k): return plt.subplots(1, n, figsize=(w, h), constrained_layout=True, **k)


def faxis(ax, lo=20, hi=20e3):
    ax.set_xscale("log"); ax.set_xlim(lo, hi); ax.xaxis.set_major_formatter(ps.hz_formatter)
    ax.grid(True, which="minor", alpha=0.15); ax.set_xlabel("Frequency [Hz]")


def save(f, name): f.savefig(FIG / name); plt.close(f)


# 1 noise density with digital silence: shaded = statistical U (k = 2) of one Welch bin
c = curve(DATA / "curves/noise_density_silence.csv")
NAVG = 51
us = 2 * 10 / np.log(10) / np.sqrt(NAVG)
f, ax = fig(2.6)
for _, key, lab, col, _, _ in DEV:
    y = c[key + "_dbfs_per_rthz"]
    ax.fill_between(c["f_hz"], y - us, y + us, color=col, alpha=0.25, lw=0)
    ax.plot(c["f_hz"], y, color=col, lw=0.6, label=lab)
faxis(ax); ax.set_ylabel(r"Noise density [dBFS/$\sqrt{\mathrm{Hz}}$]")
ax.set_ylim(-160, -115); ax.legend(loc="upper right", ncol=3)
save(f, "fig_meas_silence.pdf")

# 2 tone at -1 dBFS played
c = curve(DATA / "curves/tone_spectrum_m1.csv")
f, axs = fig(2.5, 3, sharey=True)
for ax, (_, key, lab, col, _, _), p in zip(axs, DEV, "abc"):
    ax.plot(c["f_hz"], c[key + "_dbfs"], color=col, lw=0.6)
    faxis(ax); ax.set_ylim(-160, 5); ax.text(0.03, 0.97, f"({p}) {lab}", transform=ax.transAxes, va="top", fontsize=7,
                                            bbox=dict(fc="white", ec="none", pad=1))
axs[0].set_ylabel("Level [dBFS]")
save(f, "fig_meas_tone.pdf")

# 3 THD+N versus level
f, ax = fig(2.7, w=W * 0.62)
LV = [("Msixty", -60), ("Mforty", -40), ("Mtwenty", -20), ("Mten", -10), ("Msix", -6), ("Mthree", -3), ("Mone", -1), ("Zero", 0)]
for d, _, lab, col, mk, ls in [("Proto", 0, "prototype, right channel", OI["blue"], "o", "-"), ("ProtoLeft", 0, "prototype, left channel", OI["skyblue"], "D", ":")] + DEV[1:]:
    y, u = zip(*[v("ThdnLevel" + d + n) for n, _ in LV])
    ax.errorbar([x for _, x in LV], y, yerr=u, color=col, marker=mk, ls=ls, lw=0.9, ms=3, capsize=2, elinewidth=0.7, label=lab)
ax.set_xlabel("Played level [dBFS]"); ax.set_ylabel("THD+N [dB]"); ax.legend(loc="lower left")
save(f, "fig_meas_thdn.pdf")

# 4 response
c = curve(DATA / "curves/response.csv"); s = curve(SIM / "mc_fr_recording.csv")
f, axs = fig(2.5, 2, sharey=True)
ax = axs[0]
for _, key, lab, col, _, ls in DEV:
    y, u = c[key + "_db"], c[key + "_U_db"]
    ax.fill_between(c["f_hz"], y - u, y + u, color=col, alpha=0.3, lw=0); ax.plot(c["f_hz"], y, color=col, ls=ls, lw=0.9, label=lab)
ax = axs[1]
y, u = c["prototype_db"], c["prototype_U_db"]
ax.fill_between(c["f_hz"], y - u, y + u, color=OI["blue"], alpha=0.3, lw=0)
ax.plot(c["f_hz"], y, color=OI["blue"], lw=0.9, label="prototype, measured loop")
ax.fill_between(s["freq_hz"], s["gain_min_min_db"], s["gain_min_max_db"], color=OI["orange"], alpha=0.5, lw=0)
ax.plot(s["freq_hz"], s["gain_min_nominal_db"], color=OI["orange"], ls="--", lw=0.9, label="simulated analog recording path")
for ax, p in zip(axs, "ab"):
    faxis(ax); ax.set_ylim(-0.25, 0.1); ax.legend(loc="lower center"); ax.text(0.02, 0.97, f"({p})", transform=ax.transAxes, va="top")
axs[0].set_ylabel("Level re 1 kHz [dB]")
save(f, "fig_meas_response.pdf")

# 5 input-referred noise density at maximum gain, input shorted
c = curve(DATA / "curves/shorted_density.csv"); s = curve(SIM / "mc_noise_density.csv")
gr, _ = v("GainRangeProto"); FS = v("FsV")[0]
y = FS * 10 ** ((c["prototype_dbfs_per_rthz"] - gr) / 20) * 1e9
NS = 64   # independent averages of the 11.4 s window, scaled from 51 for 9.4 s
U = float(np.hypot(v("ShortDbuProto")[1], 2 * 10 / np.log(10) / np.sqrt(NS)))
f, ax = fig(2.7, w=W * 0.62)
ax.fill_between(s["freq_hz"], s["rec_short_min_nv_rthz"], s["rec_short_max_nv_rthz"], color=OI["orange"], alpha=0.45, lw=0, label="simulated, tolerance band")
ax.plot(s["freq_hz"], s["rec_short_nominal_nv_rthz"], color=OI["vermillion"], ls="--", lw=0.9, label="simulated, nominal")
ax.fill_between(c["f_hz"], y * 10 ** (-U / 20), y * 10 ** (U / 20), color=OI["blue"], alpha=0.25, lw=0)
ax.plot(c["f_hz"], y, color=OI["blue"], lw=0.6, label=r"measured, band $\pm U$")
faxis(ax); ax.set_yscale("log"); ax.set_ylim(4, 200)
ax.yaxis.set_major_formatter(ps.FuncFormatter(lambda q, _: f"{q:g}"))
ax.set_ylabel(r"Input-referred noise [nV/$\sqrt{\mathrm{Hz}}$]"); ax.legend(loc="upper right")
save(f, "fig_meas_shorted.pdf")

# 6 summary of differences, positive = prototype better
rows = [("Noise floor, unweighted", "DiffFloor", -1), ("Noise floor, A-weighted", "DiffFloorA", -1),
        ("Dynamic range, re played full scale", "DiffDynA", 1), ("Dynamic range, re recording full scale", "DiffDynARec", 1),
        ("THD+N at $-1$ dBFS", "DiffThdnMone", -1), ("THD+N at 0 dBFS", "DiffThdnZero", -1), ("Gain range", "DiffGainRange", 1)]
f, ax = fig(2.6, w=W * 0.85)
for k, (_, nm, sg) in enumerate(rows):
    for m, col, mk, dy in (("Inst", OI["vermillion"], "s", -0.13), ("Line", OI["green"], "^", 0.13)):
        a, u = v(nm + m)
        ax.errorbar(sg * a, k + dy, xerr=u, color=col, marker=mk, ms=4, capsize=2, lw=0.9, ls="none",
                    label=("against instrument mode" if m == "Inst" else "against line mode") if k == 0 else None)
ax.axvline(0, color="black", lw=0.7); ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(-20, 14)
ax.set_xlabel("Advantage of the prototype over the reference [dB]"); ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
save(f, "fig_meas_summary.pdf")
print("figures written")
