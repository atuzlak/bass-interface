"""PNG plots (matplotlib, Agg backend).

Style: light chart surface, recessive grid, 2 px lines, fixed categorical
colour order (slot 1..4 = device / trace 1..4, never cycled) plus a line
style per slot so traces stay distinguishable without colour.  Synthetic
data carries a large "SYNTHETIC DATA" watermark.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
STYLES = ["-", "--", ":", "-."]
LIMIT = "#e34948"


def _style(ax, title: str, xlabel: str, ylabel: str):
    ax.set_facecolor(SURFACE)
    ax.figure.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.set_xlabel(xlabel, color=INK2, fontsize=9)
    ax.set_ylabel(ylabel, color=INK2, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.grid(True, which="major", color=GRID, linewidth=0.6)
    ax.grid(True, which="minor", color=GRID, linewidth=0.3, alpha=0.6)


def _finish(fig, ax, out: Path, synthetic: bool, n_series: int):
    if n_series >= 2:
        leg = ax.legend(fontsize=7.5, frameon=False, loc="best")
        for t in leg.get_texts():
            t.set_color(INK2)
    if synthetic:
        fig.text(0.5, 0.5, "SYNTHETIC DATA", fontsize=34, color=MUTED, alpha=0.25,
                 ha="center", va="center", rotation=20, weight="bold")
        fig.text(0.99, 0.01, "synthetic example, not a measurement", fontsize=7,
                 color=INK2, ha="right", va="bottom")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=110, metadata={"Software": None})
    plt.close(fig)
    return out


def plot_frequency_responses(traces, out: Path, title: str, synthetic=False,
                             relative=True, limits=None, ylim=None):
    """traces: list of (label, FrequencyResponse).  limits: list of (freq_hz, min_db, label)."""
    from .analysis import level_at
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for i, (label, fr) in enumerate(traces):
        y = fr.level_db - (level_at(fr.freq_hz, fr.level_db, 1000.0) if relative else 0.0)
        m = fr.freq_hz > 0
        ax.semilogx(fr.freq_hz[m], y[m], color=SERIES[i % len(SERIES)],
                    linestyle=STYLES[i % len(STYLES)], linewidth=1.5, label=label)
    for f0, lim, lab in limits or []:
        ax.plot([f0], [lim], marker="^", markersize=8, color=LIMIT, linestyle="none")
        ax.annotate(lab, (f0, lim), textcoords="offset points", xytext=(6, -12),
                    fontsize=7, color=INK2)
    ax.set_xlim(5, 24000)
    if ylim:
        ax.set_ylim(*ylim)
    _style(ax, title, "Frequency [Hz]", "Level re 1 kHz [dB]" if relative else "Level [dB]")
    return _finish(fig, ax, out, synthetic, len(traces))


def plot_spectra(traces, out: Path, title: str, unit: str, synthetic=False, limit=None,
                 ylabel: str | None = None):
    """traces: list of (label, freq_hz, level_db).  limit: (level, label) horizontal line."""
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for i, (label, f, y) in enumerate(traces):
        m = f > 0
        ax.semilogx(f[m], y[m], color=SERIES[i % len(SERIES)], linestyle=STYLES[i % len(STYLES)],
                    linewidth=1.0, label=label)
    if limit is not None:
        ax.axhline(limit[0], color=LIMIT, linewidth=1.0, linestyle="--")
        ax.annotate(limit[1], (25, limit[0]), textcoords="offset points", xytext=(0, 4),
                    fontsize=7, color=INK2)
    ax.set_xlim(10, 24000)
    _style(ax, title, "Frequency [Hz]", ylabel or f"Level per FFT bin [{unit}]")
    return _finish(fig, ax, out, synthetic, len(traces))


def plot_distortion(traces, out: Path, title: str, synthetic=False):
    """traces: list of (label, Distortion)."""
    fig, ax = plt.subplots(figsize=(8, 4.2))
    k = 0
    for label, d in traces:
        for name, series in (("THD", d.thd_pct), ("THD+N", d.thdn_pct)):
            if series is None:
                continue
            ax.loglog(d.freq_hz, series, color=SERIES[k % len(SERIES)],
                      linestyle=STYLES[k % len(STYLES)], linewidth=1.5, label=f"{label} {name}")
            k += 1
    ax.set_xlim(10, 24000)
    _style(ax, title, "Frequency [Hz]", "Distortion [%]")
    return _finish(fig, ax, out, synthetic, k)
