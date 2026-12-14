"""Plot style of the simulation figures of the paper: the look of docs/bringup_report_src/scripts/plotstyle.py
(serif text, TrueType fonts embedded, Okabe-Ito colour-blind-safe palette, fixed line widths, light grid, vector PDF).
Sizes are for A4 with 20 mm margins (text width 17 cm): single = 0.49 text width, double = full text width.
Include every figure at its design width (figures/figure_specs.csv): then no text is smaller than 7 pt.
No titles are drawn inside the figures; the caption drafts are in figure_specs.csv.
"""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from pathlib import Path
FIG = Path(__file__).resolve().parents[1] / "figures"

TEXTWIDTH_IN = 17.0 / 2.54
W1 = 0.49 * TEXTWIDTH_IN
W2 = 1.00 * TEXTWIDTH_IN
OI = dict(black="#000000", orange="#E69F00", skyblue="#56B4E9", green="#009E73", yellow="#F0E442", blue="#0072B2",
          vermillion="#D55E00", purple="#CC79A7", grey="#999999")          # Okabe & Ito palette
CYCLE = [OI[k] for k in ("blue", "vermillion", "green", "orange", "purple", "skyblue", "yellow", "black")]
C_NOM, C_BAND, C_LIM, C_REF = OI["blue"], OI["skyblue"], OI["vermillion"], OI["grey"]
C_NOM2, C_BAND2 = OI["vermillion"], OI["orange"]      # second curve family (always also dashed)
LW, LW_THIN, MIN_PT = 1.0, 0.6, 7.0
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif"], "mathtext.fontset": "cm",
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "figure.titlesize": 8, "legend.title_fontsize": 7,
    "axes.linewidth": 0.6, "lines.linewidth": LW, "lines.markersize": 3,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
    "axes.grid": True, "grid.linewidth": 0.35, "grid.alpha": 0.5, "grid.color": "#b0b0b0",
    "axes.spines.top": False, "axes.spines.right": False, "axes.prop_cycle": matplotlib.cycler(color=CYCLE),
    "legend.frameon": False, "legend.handlelength": 1.8, "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "figure.dpi": 150})
SPECS = []


def subplots(nrows=1, ncols=1, kind="single", h=None, **kw):
    w = W1 if kind == "single" else W2
    kw.setdefault("constrained_layout", True)
    return plt.subplots(nrows, ncols, figsize=(w, h if h is not None else (0.75 * w if kind == "single" else 0.36 * w)), **kw)


def savefig(fig, name, caption):
    small = sorted({round(t.get_fontsize(), 1) for t in fig.findobj(matplotlib.text.Text)
                    if t.get_text().strip() and t.get_visible() and t.get_fontsize() < MIN_PT})
    if small:
        raise ValueError(f"{name}: text smaller than {MIN_PT} pt: {small}")
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf")
    w, h = fig.get_size_inches()
    SPECS.append(dict(figure=f"{name}.pdf", design_width_cm=round(w * 2.54, 2), design_height_cm=round(h * 2.54, 2),
                      include_as=("\\linewidth (full text width)" if w > 0.75 * TEXTWIDTH_IN else
                                  "0.49\\linewidth (half width)"), caption_draft=caption))
    plt.close(fig)


def write_specs():
    with open(FIG / "figure_specs.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(SPECS[0]))
        wr.writeheader()
        wr.writerows(SPECS)


hz_formatter = FuncFormatter(lambda v, _: (f"{v / 1000:g}k" if v >= 1000 else f"{v:g}"))


def freq_axis(ax, lo, hi):
    ax.set_xscale("log")
    ax.set_xlim(lo, hi)
    ax.xaxis.set_major_formatter(hz_formatter)
    ax.grid(True, which="minor", alpha=0.15)
    ax.set_xlabel("Frequency (Hz)")
