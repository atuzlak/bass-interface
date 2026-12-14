#!/usr/bin/env python3
"""bass-(inter)face prototype v1, single paper: measured results with uncertainties, recomputed from the recordings.

    .venv/bin/python docs/article_src/20_single_paper/meas/scripts/analyze.py        (from the repository root)

Reads recordings/*.flac (read-only) and writes data/meas_results.json and data/curves/*.csv.
Every value carries: Type A (block statistics), each Type B component, u_c and U = 2 u_c (GUM, JCGM 100:2008).
Devices: "prototype" (channel 1 = instrument input after the gain stage, channel 2 = before it, channel 4 = internal
monitor loop-back) and "reference" (reference interface: channel 1 = front input, channel 3 = digital loop-back of
the played signal), the latter in instrument and in line mode.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measlib as ml                                    # noqa: E402
from measlib import FS, comp, entry, type_a             # noqa: E402

STD_LEVELS = [-60, -40, -20, -10, -6, -3, -1, 0]
DEVS = ("prototype", "prototype_left", "reference_inst", "reference_line")          # prototype = right channel of its stereo output
REC = dict(                                             # the recordings used (start time of the file, device)
    prototype=dict(dev="prototype", tone="175419", steps="175428", silence="175457", sweep="175512",
                   max_steps=("175605", [-70, -60, -50, -40])),
    prototype_left=dict(dev="prototype", tone="175223", steps="175231", silence="175259", sweep="175314"),
    reference_inst=dict(dev="reference", tone="180616", steps="180625", silence="180653", sweep="180707",
                        max_steps=("181033", [-90, -80, -70])),
    reference_line=dict(dev="reference", tone="180733", steps="180742", silence="180810", sweep="180824",
                        max_steps=("181020", [-90, -80, -70])))
# input shorted, maximum gain. "result": the series above. "other_day": the gain control was set to its end stop on another day; these three
# recordings give only two uncertainty components (end stop of the gain control, reproducibility of the noise), no printed value.
SHORTED_GROUPS = dict(result=["175709", "175725", "175741"], other_day=["133559", "133957", "134100"])
SHORTED = [(h, 1.5 if g == "result" else 1.0, 12.9 if g == "result" else None) for g, hh in SHORTED_GROUPS.items() for h in hh]          # (file, window start, end)
SHORTED_PRIMARY = "175741"
CONVERTER = ("175832", 1.5, 12.9)                        # input shorted, minimum gain
BENCH = ml.bench_readings()                              # multimeter readings of 2026-12-14, with the meter's accuracy
FS_DESIGN_V = 2.345                                      # design value of the prototype's recording full scale at minimum gain, only for comparison
FS_ASSUMED = dict(                                       # reference interface: full-scale values NOT calibrated (see meas_method.md)
    reference_inst=dict(dbu=12.0, basis="published maximum input level at minimum gain, instrument input; no tolerance stated"),
    reference_line=dict(dbu=22.0, basis="published maximum input level at minimum gain, line input; no tolerance stated"))
FS_HALF_WIDTH_DB = 1.0                                   # ASSUMPTION: rectangular, half-width 1 dB (no tolerance in the sources)
SET_TONE = dict(sample_rate_hz=FS, bits=24, tone_hz=997, window="Kaiser, beta 20, over the whole analysis window",
                tone_bins="+-12 bins around the largest bin", band_hz=[20, 20000], blocks="8 equal blocks without overlap")
SET_NOISE = dict(sample_rate_hz=FS, bits=24, window="Kaiser, beta 20, over the whole analysis window", band_hz=[20, 20000],
                 blocks="non-overlapping blocks of 1 s")
win = lambda i0, i1: [round(i0 / FS, 4), round(i1 / FS, 4)]


# ----------------------------------------------------------------------------------------------------------------
# evaluation of one tone window and one noise window
# ----------------------------------------------------------------------------------------------------------------
KEYS = ("tone_dbfs", "thdn_db", "thdn_a_db", "residual_dbfs", "residual_a_dbfs")


def tone_eval(c, k=ml.KBLOCK):
    tp = ml.tone_parts(c)
    blocks, bs = ml.split(c, k=k)
    bl = [ml.tone_parts(b) for b in blocks]
    fit = ml.tone_fit_metrics(c, tp["f0"])
    f, p = tp["f"], tp["p"]
    sl = slice(tp["k"] - ml.W, tp["k"] + ml.W + 1)
    pfa = float((p * ml.a_weight(f))[sl].sum())
    df = f[1] - f[0]
    out = dict(tp=tp, block_s=bs, df=df,
               A={q: type_a([b[q] for b in bl], bs, tp[q]) for q in KEYS},
               est={q: abs(tp[q] - fit[q]) for q in KEYS}, fit=fit,
               edge=ml.edge_halfwidth_db(f, p, False, sub=tp["pf"]), edge_a=ml.edge_halfwidth_db(f, p, True, sub=pfa),
               excl=-10 * math.log10(1 - (2 * ml.W + 1) * df / (ml.BAND[1] - ml.BAND[0])))
    return out


def tb_tone(te, q):
    """Type B components of a tone quantity q of one window"""
    tb = [comp("tone estimator", "difference between the +-12-bin sum and a least-squares sine fit (four parameters) of the same window",
               "rectangular", a=te["est"][q])]
    if q != "tone_dbfs":
        aw = "_a_" in q
        tb.append(comp("band edges", "both band edges moved by +-7 bins (half-width of the window's main lobe, %.2f Hz)" % (ml.LOBE * te["df"]),
                       "rectangular", a=te["edge_a" if aw else "edge"]))
        tb.append(comp("bins counted as tone", "noise inside the 25 bins of the tone is not in the residual: at most the share of those bins in the band; not corrected",
                       "rectangular, one-sided", a=te["excl"]))
    return tb


def noise_eval(c):
    f, p = ml.spectrum(c)
    blocks, bs = ml.split(c, block_s=1.0)
    k = len(blocks)
    sp = [ml.spectrum(b) for b in blocks]
    out = dict(k=k, block_s=bs, df=f[1] - f[0], f=f, p=p)
    defs = dict(noise=lambda ff, pp: ml.band_power(ff, pp), noise_a=lambda ff, pp: ml.band_power(ff, pp, True))
    for q, fn in defs.items():
        whole = ml.dbfs(fn(f, p))
        ta = type_a([ml.dbfs(fn(ff, pp)) for ff, pp in sp], bs, whole)
        ta["expected"] = ml.expected_noise_sd(len(blocks[0]), ml.b_stat(c, aw=q.endswith("_a")), ta["sd"], k)
        aw = q.endswith("_a")
        tb = [comp("band edges", "both band edges moved by +-7 bins (half-width of the window's main lobe, %.2f Hz)" % (ml.LOBE * out["df"]),
                   "rectangular", a=ml.edge_halfwidth_db(f, p, aw)),
              comp("window and block definition", "difference between the value of the whole window and the mean of the block values",
                   "rectangular", a=abs(ta["whole_window_minus_block_mean"]))]
        if aw:
            tb.append(comp("weighting filter", "analytic A curve applied per bin; its normalisation constant is rounded to 2.00 dB (exact 1.9997 dB)",
                           "rectangular", a=0.0003))
        out[q] = dict(value=whole, ta=ta, tb=tb)
    out["white_floor_dbfs"] = ml.dbfs(ml.white_floor(f, p))
    return out


def steps_windows(hms, dev, levels, seg):
    x, name = ml.load(hms, dev)
    mono, segs = ml.stimulus("steps", levels=levels, seg=seg)
    on = ml.find_onset(x, "steps", mono)
    return x, name, [(lv,) + ml.seg_window(on, t0, t1, len(x)) for lv, (t0, t1) in zip(levels, segs)]


def silence_window(hms, dev, t0=1.5, t1=10.9):
    x, name = ml.load(hms, dev)
    i0 = int(round(t0 * FS))
    i1 = len(x) if t1 is None else int(round(t1 * FS))
    return x, name, i0, i1


def write_curve(name, cols, fmt="%.4f"):
    ml.CURVES.mkdir(parents=True, exist_ok=True)
    names = list(cols)
    np.savetxt(ml.CURVES / f"{name}.csv", np.column_stack([np.asarray(cols[n], float) for n in names]), delimiter=",",
               header=",".join(names), comments="", fmt=fmt)
    return f"data/curves/{name}.csv"


def q_ua(*tas):
    return math.sqrt(sum(t["u"] ** 2 for t in tas))


# ----------------------------------------------------------------------------------------------------------------
def loop_series(REC, DEVS, write=True):
    """self-loops at minimum gain of all devices in REC: level steps, separate tone, digital silence, sweep"""
    Q = {}                 # quantities: id -> {label, unit, kind, devices: {device: entry}}
    curves = {}
    steps = {}             # device -> {level: (tone_eval, i0, i1)}
    files = {}

    def add(qid, label, unit, kind, dev, e):
        Q.setdefault(qid, dict(label=label, unit=unit, kind=kind, devices={}))["devices"][dev] = e

    # ================= self-loop at minimum gain: level steps, tone, silence =================
    thdn_levels = {}
    spec_cols, dens_cols = {}, {}
    for d in DEVS:
        R = REC[d]
        x, name, wins = steps_windows(R["steps"], R["dev"], STD_LEVELS, 3.0)
        files[d] = dict(steps=name)
        st = {}
        for lv, i0, i1 in wins:
            st[lv] = (tone_eval(x[i0:i1, 0]), i0, i1)
        steps[d] = st
        # generator check on the reference: channel 3 is the digital loop-back of the played signal
        gen_dev = 0.0
        if R["dev"] == "reference":
            gen_dev = max(abs(ml.tone_parts(x[i0:i1, 2])["tone_dbfs"] - lv) for lv, i0, i1 in wins)
        files[d]["generator_check_max_dev_db"] = gen_dev
        tb_gen = [comp("generator level", "digital loop-back channel of the reference interface reads the played level; largest deviation over the steps",
                       "rectangular", a=gen_dev)] if R["dev"] == "reference" else \
                 [comp("generator level", "the played level is the digital level written to the device (24 bit, no dither); no component", "not included")]
        rows = []
        for lv, i0, i1 in wins:
            te = st[lv][0]
            mk = lambda q, unit, val=None, tbx=(): entry(te["tp"][q] if val is None else val, unit, te["A"][q]["u"], tb_tone(te, q) + list(tbx),
                                                         name, 1, win(i0, i1), SET_TONE, type_a_detail=te["A"][q])
            rows.append(dict(played_dbfs=lv, thdn=mk("thdn_db", "dB"), thdn_a=mk("thdn_a_db", "dB"), residual=mk("residual_dbfs", "dBFS"),
                             residual_a=mk("residual_a_dbfs", "dBFS(A)"), recorded=mk("tone_dbfs", "dBFS"),
                             loop_gain=mk("tone_dbfs", "dB", te["tp"]["tone_dbfs"] - lv, tb_gen), thd_db=te["tp"]["thd_db"],
                             harmonics_db=te["tp"]["harmonics_db"], peak_dbfs=te["tp"]["peak_dbfs"]))
        thdn_levels[d] = rows
        by = {r_["played_dbfs"]: r_ for r_ in rows}
        add("thdn_m1", "THD+N at -1 dBFS played, 997 Hz, 20 Hz - 20 kHz", "dB", "ratio", d, by[-1]["thdn"])
        add("thdn_0", "THD+N at 0 dBFS played, 997 Hz, 20 Hz - 20 kHz", "dB", "ratio", d, by[0]["thdn"])
        # ---- dynamic range, -60 dBFS method
        te, i0, i1 = st[-60]
        aconv = comp("weighting convention", "the residual is A-weighted, the tone is not; A(997 Hz) = %.4f dB" % (10 * math.log10(float(ml.a_weight(997.0)))),
                     "rectangular", a=abs(10 * math.log10(float(ml.a_weight(997.0)))))
        wf = comp("weighting filter", "analytic A curve applied per bin; its normalisation constant is rounded to 2.00 dB (exact 1.9997 dB)", "rectangular", a=0.0003)
        add("dr_a", "Dynamic range, -60 dBFS method, A-weighted, re the played full scale (60 dB - THD+N(A))", "dB(A)", "ratio", d,
            entry(60 - te["tp"]["thdn_a_db"], "dB(A)", te["A"]["thdn_a_db"]["u"], tb_tone(te, "thdn_a_db") + [aconv, wf], name, 1, win(i0, i1), SET_TONE,
                  type_a_detail=te["A"]["thdn_a_db"]))
        add("dr", "Dynamic range, -60 dBFS method, unweighted, re the played full scale", "dB", "ratio", d,
            entry(60 - te["tp"]["thdn_db"], "dB", te["A"]["thdn_db"]["u"], tb_tone(te, "thdn_db"), name, 1, win(i0, i1), SET_TONE, type_a_detail=te["A"]["thdn_db"]))
        add("dr_a_rec", "Dynamic range, -60 dBFS method, A-weighted, re the recording full scale (- residual(A))", "dB(A)", "ratio", d,
            entry(-te["tp"]["residual_a_dbfs"], "dB(A)", te["A"]["residual_a_dbfs"]["u"], tb_tone(te, "residual_a_dbfs") + [wf], name, 1, win(i0, i1), SET_TONE,
                  type_a_detail=te["A"]["residual_a_dbfs"]))
        # ---- loop gain at -20 dBFS: last valid recording = the level-step recording; the separate tone recording is the repeat
        te, i0, i1 = st[-20]
        tb = tb_tone(te, "tone_dbfs") + tb_gen
        rep = None
        if R["tone"]:
            xt, nt = ml.load(R["tone"], R["dev"])
            mono, segs = ml.stimulus("tone", level=-20.0, dur=5.0)
            on = ml.find_onset(xt, "tone", mono)
            j0, j1 = ml.seg_window(on, 0.0, 5.0, len(xt))
            t2 = tone_eval(xt[j0:j1, 0])
            dlt = te["tp"]["tone_dbfs"] - t2["tp"]["tone_dbfs"]
            rep = dict(other_file=nt, other_window_s=win(j0, j1), other_value=t2["tp"]["tone_dbfs"] + 20, difference_db=dlt,
                       thdn_difference_db=te["tp"]["thdn_db"] - t2["tp"]["thdn_db"], u=abs(dlt) / math.sqrt(2), degrees_of_freedom=1)
            tb.append(comp("repeatability between two recordings", "second recording of the same condition (separate 5 s tone); |difference| / sqrt 2, one degree of freedom",
                           "normal", u=abs(dlt) / math.sqrt(2)))
            files[d]["tone_repeat"] = nt
        else:
            tb.append(comp("repeatability between two recordings", "one recording of this condition only", "not included"))
        add("loop_gain", "Loop gain at 997 Hz, -20 dBFS played (recorded level - played level)", "dB", "ratio", d,
            entry(te["tp"]["tone_dbfs"] + 20, "dB", te["A"]["tone_dbfs"]["u"], tb, name, 1, win(i0, i1), SET_TONE, type_a_detail=te["A"]["tone_dbfs"],
                  extra=dict(repeat=rep)))
        # ---- spectrum at -1 dBFS played (figure): averaged Kaiser spectra, sine-calibrated
        lv, i0, i1 = wins[STD_LEVELS.index(-1)]
        f, dens, sine, enbw, nind = ml.avg_spectrum(x[i0:i1, 0], 1 << 14, 1 << 12, "kaiser")
        m = (f >= 15) & (f <= 22000)
        spec_cols["f_hz"] = f[m]
        spec_cols[d + "_dbfs"] = 10 * np.log10(np.maximum(sine[m], 1e-30))
        curves.setdefault("tone_spectrum_m1", dict(definition="mean of Kaiser(beta 20) periodograms, 16384 samples, 75 % overlap, over the 2.3 s window of the -1 dBFS step; "
                                                   "scaled so that a sine reads its level; noise reads its power in one ENBW", enbw_hz=enbw, independent_averages={}, k2_band_db={},
                                                   window_s={}, files={}))
        curves["tone_spectrum_m1"]["independent_averages"][d] = nind
        curves["tone_spectrum_m1"]["k2_band_db"][d] = list(ml.k2_band_db(nind))
        curves["tone_spectrum_m1"]["window_s"][d] = win(i0, i1)
        curves["tone_spectrum_m1"]["files"][d] = name

        # ---- noise with digital silence
        xs, ns, i0, i1 = silence_window(R["silence"], R["dev"])
        files[d]["silence"] = ns
        ne = noise_eval(xs[i0:i1, 0])
        norep = comp("repeatability between recordings", "one recording of this condition only", "not included")
        for q, label, unit in (("noise", "Noise with digital silence, 20 Hz - 20 kHz, minimum gain", "dBFS"),
                               ("noise_a", "Noise with digital silence, A-weighted, minimum gain", "dBFS(A)")):
            add("floor" + ("_a" if q.endswith("_a") else ""), label, unit, "dbfs", d,
                entry(ne[q]["value"], unit, ne[q]["ta"]["u"], ne[q]["tb"] + [norep], ns, 1, win(i0, i1), SET_NOISE, type_a_detail=ne[q]["ta"],
                      extra=dict(white_floor_dbfs=ne["white_floor_dbfs"])))
        f, dens, sine, enbw, nind = ml.avg_spectrum(xs[i0:i1, 0], 1 << 14, 1 << 13, "hann")
        m = (f >= 10) & (f <= 22000)
        dens_cols["f_hz"] = f[m]
        dens_cols[d + "_dbfs_per_rthz"] = 10 * np.log10(np.maximum(dens[m], 1e-40))
        curves.setdefault("noise_density_silence", dict(definition="Welch: Hann, 16384 samples (2.93 Hz), 50 % overlap; one-sided density x 2 (re a full-scale sine)",
                                                        independent_averages={}, k2_band_db={}, files={}, window_s={}))
        curves["noise_density_silence"]["independent_averages"][d] = nind
        curves["noise_density_silence"]["k2_band_db"][d] = list(ml.k2_band_db(nind))
        curves["noise_density_silence"]["files"][d] = ns
        curves["noise_density_silence"]["window_s"][d] = win(i0, i1)
        steps[d]["_silence_spec"] = (ne["f"], ne["p"])
    curves["tone_spectrum_m1"]["file"] = write_curve("tone_spectrum_m1", spec_cols, "%.3f") if write else None
    curves["noise_density_silence"]["file"] = write_curve("noise_density_silence", dens_cols, "%.3f") if write else None

    # ================= frequency response =================
    grid = np.append(20.0 * 2 ** (np.arange(0, 479) / 48.0), 20000.0)
    resp_cols = dict(f_hz=grid)
    POINTS = [20, 31.5, 50, 100, 1000, 10000, 15000, 20000]
    for d in DEVS:
        R = REC[d]
        x, name = ml.load(R["sweep"], R["dev"])
        mono, segs = ml.stimulus("sweep", level=-20.0, dur=10.0)
        on = ml.find_onset(x, "sweep", mono)
        i0, i1 = max(on - int(0.2 * FS), 0), min(on + int(10.3 * FS), len(x))
        ref = np.concatenate([np.zeros(on - i0), mono[int(ml.LEAD * FS):int(ml.LEAD * FS) + int(10.0 * FS)]])
        c = x[i0:i1, 0]
        f, H = ml.sweep_transfer(c, ref)
        cs = np.concatenate([[0.0], np.cumsum(H.astype(float) ** 2)])
        C2 = np.abs(np.fft.rfft(c, 2 * (len(f) - 1))) ** 2
        c2cs = np.concatenate([[0.0], np.cumsum(C2)])
        fs_, ps_ = steps[d]["_silence_spec"]
        thd20 = steps[d][-20][0]["tp"]["thd_db"]

        def at(fc):
            """value re 1 kHz at fc with its components"""
            fc = np.atleast_1d(np.asarray(fc, float))
            v = {h: ml.band_db(f, cs, fc, h) - ml.band_db(f, cs, np.array([1000.0]), h)[0] for h in (1 / 24, 1 / 48, 1 / 12)}
            ua = np.zeros(len(fc))
            bias = np.zeros(len(fc))
            for i, fi in enumerate(np.append(fc, 1000.0)):
                e = fi * 2 ** (-1 / 24 + np.arange(9) / 96.0)
                lo, hi = np.searchsorted(f, e[:-1], "left"), np.searchsorted(f, e[1:], "left")
                sub = 10 * np.log10((cs[hi] - cs[lo]) / (hi - lo))
                res = sub - np.polyval(np.polyfit(np.arange(8), sub, 1), np.arange(8))
                u_i = math.sqrt(float((res ** 2).sum()) / 6) / math.sqrt(8)
                lo, hi = np.searchsorted(f, e[0], "left"), np.searchsorted(f, e[-1], "right")
                s_ms = 2 * (c2cs[hi] - c2cs[lo]) / (2 * (len(f) - 1) * len(c))
                n_ms = ml.band_power(fs_, ps_, False, e[0], e[-1])
                b_i = 10 * math.log10(1 + n_ms / max(s_ms - n_ms, 1e-30))
                if i < len(fc):
                    ua[i], bias[i] = u_i, b_i
                else:
                    ua, bias = np.sqrt(ua ** 2 + u_i ** 2), np.maximum(bias, b_i)
            a_grid = np.maximum(np.abs(v[1 / 24] - v[1 / 48]), np.abs(v[1 / 24] - v[1 / 12]))
            return v[1 / 24], ua, a_grid, bias

        val, ua, a_grid, bias = at(grid)
        hd = 10 * math.log10(1 + 10 ** (thd20 / 10))
        uc = np.sqrt(ua ** 2 + a_grid ** 2 / 3 + bias ** 2 / 12 + hd ** 2 / 12)
        resp_cols[d + "_db"] = val
        resp_cols[d + "_U_db"] = 2 * uc
        files[d]["sweep"] = name
        SETR = dict(sample_rate_hz=FS, stimulus="exponential sweep 10 Hz - 23 kHz, 10 s, -20 dBFS", method="|FFT(recording)| / |FFT(stimulus)|, zero-padded to 2**20",
                    smoothing="RMS over 1/12 octave", reference="1 kHz", type_a="8 sub-bands of the 1/12-octave band, linear trend removed, for the point and for 1 kHz")

        def resp_entry(fc_val, i=None):
            if i is None:
                v1, u1, a1, b1 = (z[0] for z in at(fc_val))
            else:
                v1, u1, a1, b1 = val[i], ua[i], a_grid[i], bias[i]
            tb = [comp("smoothing band and frequency grid", "largest difference to the same point smoothed over 1/24 and over 1/6 octave", "rectangular", a=float(a1)),
                  comp("noise in the band", "noise power of the digital-silence recording in the same band against the sweep's power there; adds to the ratio; not corrected",
                       "rectangular, one-sided", a=float(b1)),
                  comp("harmonics of the sweep", "harmonic power at -20 dBFS (THD of the level-step recording) as a bound; not corrected", "rectangular, one-sided", a=hd),
                  comp("alignment of the stimulus", "a time shift changes only the phase of the ratio; the window contains the whole sweep; no component", "not included"),
                  comp("repeatability between recordings", "one sweep per device and mode", "not included")]
            return entry(float(v1), "dB", float(u1), tb, name, 1, win(i0, i1), SETR,
                         type_a_detail=dict(n_blocks=8, domain="dB", u=float(u1), what="8 sub-bands of the smoothing band, trend removed; combined with the same at 1 kHz"),
                         extra=dict(frequency_hz=float(fc_val)))

        for fc in POINTS:
            if fc != 1000:
                add("resp_%g" % fc, "Response at %g Hz re 1 kHz" % fc, "dB", "ratio", d, resp_entry(fc))
        dev_i = int(np.argmax(np.abs(val)))
        add("resp_maxdev", "Largest deviation from the 1 kHz value, 20 Hz - 20 kHz", "dB", "ratio", d, resp_entry(grid[dev_i], dev_i))
    curves["response"] = dict(file=write_curve("response", resp_cols, "%.5f") if write else None, definition="1/12-octave RMS of |FFT(recording)| / |FFT(stimulus)| re 1 kHz on a 1/48-octave grid, "
                              "with U (k = 2) per point")

    return Q, curves, steps, files, thdn_levels


# ----------------------------------------------------------------------------------------------------------------
def main():
    Q, curves, steps, files, thdn_levels = loop_series(REC, DEVS)

    def add(qid, label, unit, kind, dev, e):
        Q.setdefault(qid, dict(label=label, unit=unit, kind=kind, devices={}))["devices"][dev] = e

    # ================= gain range =================
    # --- shorted-input recordings of the prototype (needed for the end-stop check and for the input-referred noise)
    sh = {}
    for hms, t0, t1 in SHORTED:
        x, name, i0, i1 = silence_window(hms, "prototype", t0, t1)
        sh[hms] = dict(ne=noise_eval(x[i0:i1, 0]), name=name, w=win(i0, i1), c=x[i0:i1, 0])
    wfl = {h: sh[h]["ne"]["white_floor_dbfs"] for h in sh}
    endstop = max(abs(wfl[a] - wfl[b]) for g in SHORTED_GROUPS for k in SHORTED_GROUPS if g != k for a in SHORTED_GROUPS[g] for b in SHORTED_GROUPS[k])

    # --- prototype: (channel 1 - channel 2) at both ends of the gain control
    def chdiff(c1, c2):
        a, b = ml.tone_parts(c1), ml.tone_parts(c2)
        bl1, bs = ml.split(c1, k=ml.KBLOCK)
        bl2, _ = ml.split(c2, k=ml.KBLOCK)
        d_ = a["tone_dbfs"] - b["tone_dbfs"]
        ta = type_a([ml.tone_parts(u)["tone_dbfs"] - ml.tone_parts(v)["tone_dbfs"] for u, v in zip(bl1, bl2)], bs, d_)
        fd = ml.tone_fit_metrics(c1, a["f0"])["tone_dbfs"] - ml.tone_fit_metrics(c2, b["f0"])["tone_dbfs"]
        return d_, ta, abs(d_ - fd), a, b

    R = REC["prototype"]
    xs, nsteps, wmin = steps_windows(R["steps"], "prototype", STD_LEVELS, 3.0)
    dmin_steps = {lv: chdiff(xs[i0:i1, 0], xs[i0:i1, 1]) for lv, i0, i1 in wmin}
    lv, i0, i1 = wmin[STD_LEVELS.index(-20)]
    dmin, ta_min, est_min, _, _ = dmin_steps[-20]
    wmin20 = win(i0, i1)
    xt, nt = ml.load(R["tone"], "prototype")
    mono, segs = ml.stimulus("tone", level=-20.0, dur=5.0)
    on = ml.find_onset(xt, "tone", mono)
    j0, j1 = ml.seg_window(on, 0.0, 5.0, len(xt))
    dmin_rep = chdiff(xt[j0:j1, 0], xt[j0:j1, 1])[0]
    xm, nmax, wmax = steps_windows(R["max_steps"][0], "prototype", R["max_steps"][1], 3.0)
    dmax_steps = {lv: chdiff(xm[i0:i1, 0], xm[i0:i1, 1]) for lv, i0, i1 in wmax}
    lv, i0, i1 = wmax[-1]
    dmax, ta_max, est_max, a1, a2 = dmax_steps[-40]
    lin = max(max(abs(dmin_steps[l][0] - dmin) for l in STD_LEVELS), abs(dmax_steps[-50][0] - dmax))
    s40 = wmin[STD_LEVELS.index(-40)]                    # loop closed at maximum gain: rise of the level at the output, read in the monitor mix (channel 4)
    rise = ml.tone_parts(xm[i0:i1, 3])["tone_dbfs"] - ml.tone_parts(xs[s40[1]:s40[2], 3])["tone_dbfs"]
    tb = [comp("tone estimator", "difference between the +-12-bin sums and least-squares sine fits, both ends", "rectangular", a=math.hypot(est_min, est_max)),
          comp("level dependence of the channel difference", "largest change of (channel 1 - channel 2) over the eight level steps at minimum gain and between the "
               "-50 and -40 dBFS steps at maximum gain", "rectangular", a=lin),
          comp("end stop of the gain control, maximum", "the control was set to its maximum end stop on two days; largest difference of the broadband noise level "
               "(median floor, 1 - 20 kHz) at maximum gain with the input shorted between recordings of different days", "rectangular", a=endstop),
          comp("repeatability between two recordings, minimum gain", "second recording of the same condition (separate 5 s tone); |difference| / sqrt 2, one degree of freedom",
               "normal", u=abs(dmin - dmin_rep) / math.sqrt(2)),
          comp("end stop of the gain control, minimum", "set twice in this series, the broadband noise there is that of the converter and does not show it", "not included")]
    gr_p = entry(dmax - dmin, "dB", q_ua(ta_min, ta_max), tb, [nmax, nsteps], [1, 2], dict(maximum_gain=win(i0, i1), minimum_gain=wmin20),
                 dict(SET_TONE, definition="(channel 1 - channel 2) at maximum gain, -40 dBFS played, minus the same at minimum gain, -20 dBFS played"),
                 type_a_detail=dict(maximum_gain=ta_max, minimum_gain=ta_min),
                 extra=dict(feedback_rise_db=rise, ch1_minus_ch2_min_db=dmin, ch1_minus_ch2_max_db=dmax, ch1_minus_ch2_min_repeat_db=dmin_rep, repeat_file=nt,
                            ch1_minus_ch2_min_steps_db={str(l): dmin_steps[l][0] for l in STD_LEVELS},
                            ch1_minus_ch2_max_steps_db={str(l): dmax_steps[l][0] for l in R["max_steps"][1]},
                            ch1_dbfs_at_max=a1["tone_dbfs"], ch2_dbfs_at_max=a2["tone_dbfs"], ch1_peak_dbfs_at_max=a1["peak_dbfs"],
                            white_floor_max_gain_shorted_dbfs=wfl))
    add("gain_range", "Gain range of the input, end stop to end stop", "dB", "ratio", "prototype", gr_p)
    # --- reference: loop gain at maximum gain (-70 dBFS) minus loop gain at minimum gain (-60 dBFS)
    for d in ("reference_inst", "reference_line"):
        R = REC[d]
        xm, nmax, wmax = steps_windows(R["max_steps"][0], "reference", R["max_steps"][1], 3.0)
        tm = {lv: tone_eval(xm[i0:i1, 0]) for lv, i0, i1 in wmax}
        gdev = max(abs(ml.tone_parts(xm[i0:i1, 2])["tone_dbfs"] - lv) for lv, i0, i1 in wmax)
        lv, i0, i1 = wmax[-1]
        t60, k0, k1 = steps[d][-60]
        lg = lambda te, lv_: te["tp"]["tone_dbfs"] - lv_
        lgmax, lgmin = lg(tm[-70], -70), lg(t60, -60)
        lin = max(abs(lg(steps[d][-40][0], -40) - lgmin), abs(lg(tm[-80], -80) - lgmax))
        tb = [comp("tone estimator", "difference between the +-12-bin sums and least-squares sine fits, both ends", "rectangular",
                   a=math.hypot(tm[-70]["est"]["tone_dbfs"], t60["est"]["tone_dbfs"])),
              comp("level dependence of the loop gain", "the two ends are measured 10 dB apart in played level; largest change of the loop gain between neighbouring "
                   "steps (-60 / -40 dBFS at minimum gain, -80 / -70 dBFS at maximum gain)", "rectangular", a=lin),
              comp("generator level", "digital loop-back channel reads the played level; largest deviation, both recordings", "rectangular",
                   a=math.hypot(gdev, files[d]["generator_check_max_dev_db"])),
              comp("end stops of the gain control", "each end set once; cannot be evaluated from the recordings", "not included"),
              comp("repeatability between recordings", "one recording per end", "not included")]
        add("gain_range", "Gain range of the input, end stop to end stop", "dB", "ratio", d,
            entry(lgmax - lgmin, "dB", q_ua(tm[-70]["A"]["tone_dbfs"], t60["A"]["tone_dbfs"]), tb, [nmax, files[d]["steps"]], 1,
                  dict(maximum_gain=win(i0, i1), minimum_gain=win(k0, k1)),
                  dict(SET_TONE, definition="loop gain at maximum gain, -70 dBFS played, minus loop gain at minimum gain, -60 dBFS played"),
                  type_a_detail=dict(maximum_gain=tm[-70]["A"]["tone_dbfs"], minimum_gain=t60["A"]["tone_dbfs"]),
                  extra=dict(loop_gain_max_db={str(l): lg(tm[l], l) for l in tm}, loop_gain_min_m60_db=lgmin, peak_dbfs_at_max=tm[-70]["tp"]["peak_dbfs"])))

    # ================= noise at maximum gain, input shorted (prototype only) =================
    P = sh[SHORTED_PRIMARY]
    ne = P["ne"]
    allrec = {h: dict(file=sh[h]["name"], group=next(g for g, hh in SHORTED_GROUPS.items() if h in hh), window_s=sh[h]["w"], n_blocks=sh[h]["ne"]["k"],
                      **{q: sh[h]["ne"][q]["value"] for q in ("noise", "noise_a")}, block_sd={q: sh[h]["ne"][q]["ta"]["sd"] for q in ("noise", "noise_a")},
                      expected_block_sd={q: sh[h]["ne"][q]["ta"]["expected"]["expected_sd_block_db"] for q in ("noise", "noise_a")}, white_floor_dbfs=wfl[h]) for h in sh}
    grv, gru = gr_p["value"], gr_p["u_c"]
    # ================= prototype: output voltage read with a multimeter -> full scale of its recording channel in volts =================
    ac = BENCH["line_r_ac"]
    assert BENCH["line_l_ac"]["reading"] == ac["reading"]   # both line outputs gave the same reading
    out_dbu = 20 * math.log10(ac["reading"] / ml.DBU_REF_V)
    tb_v = [comp("accuracy of the multimeter", "+-(%.1f %% of reading + %d digits) from the operating manual = +-%.4f V; date of the last calibration not known"
                 % (ac["percent"], ac["digits"], ac["half_width"]), "rectangular", a=20 * math.log10(1 + ac["half_width"] / ac["reading"])),
            comp("frequency", "read at 200 Hz, used at 997 Hz; bound from the response of the loop between 100 Hz and 1 kHz", "rectangular",
                 a=abs(Q["resp_100"]["devices"]["prototype"]["value"])),
            comp("end stop of the output level control", "set to maximum for the reading and again for the recordings; the reproducibility found for the end stop of the "
                 "gain control is taken", "rectangular", a=endstop)]
    u_v = math.sqrt(sum(c["u"] ** 2 for c in tb_v))
    rr = {d: steps[d][0] for d in ("prototype", "prototype_left")}
    rec_lr = {d: t[0]["tp"]["tone_dbfs"] for d, t in rr.items()}
    rec0 = float(np.mean(list(rec_lr.values())))
    fs1 = out_dbu - rec0
    te0, i0, i1 = rr["prototype"]
    ua_lr = math.sqrt(sum(t[0]["A"]["tone_dbfs"]["u"] ** 2 for t in rr.values())) / 2
    tb_fs = [comp("output voltage", "combined standard uncertainty of the output voltage at full-scale playback; common to both channels (same meter and range)", "normal", u=u_v),
             comp("difference between the two playback channels", "both line outputs gave the same reading, the recorded levels differ by %.4f dB; half of it" % abs(
                 rec_lr["prototype"] - rec_lr["prototype_left"]), "rectangular", a=abs(rec_lr["prototype"] - rec_lr["prototype_left"]) / 2)] + tb_tone(te0, "tone_dbfs")
    add("fs_dbu", "Full scale of the recording channel at minimum gain (output voltage at full-scale playback / recorded level, mean of both playback channels)", "dBu", "absolute",
        "prototype", entry(fs1, "dBu", ua_lr, tb_fs, [files["prototype"]["steps"], files["prototype_left"]["steps"]], 1, win(i0, i1), dict(SET_TONE, played="0 dBFS, 997 Hz"),
                           type_a_detail=te0["A"]["tone_dbfs"], extra=dict(recorded_dbfs=rec_lr, design_value_dbu=20 * math.log10(FS_DESIGN_V / ml.DBU_REF_V))))
    u_fs = Q["fs_dbu"]["devices"]["prototype"]["u_c"]
    for q, sfx, wlabel in (("noise", "", "20 Hz - 20 kHz"), ("noise_a", "_a", "A-weighted")):
        vals = np.array([sh[h]["ne"][q]["value"] for h in sh])
        srep = float(vals.std(ddof=1))
        reptb = comp("reproducibility between recordings", "standard deviation of the six recordings with the input shorted at maximum gain (three of this series, three of "
                     "another day), 5 degrees of freedom; applies to one recording", "normal", u=srep)
        tb0 = ne[q]["tb"] + [reptb]
        unit = "dBFS(A)" if sfx == "_a" else "dBFS"
        e_rec = entry(ne[q]["value"], unit, ne[q]["ta"]["u"], tb0, P["name"], 1, P["w"], SET_NOISE, type_a_detail=ne[q]["ta"],
                      extra=dict(all_recordings={h: allrec[h][q] for h in allrec}, sd_between_recordings_db=srep, range_between_recordings_db=float(vals.max() - vals.min())))
        add("short_rec" + sfx, "Noise at maximum gain, input shorted, as recorded, " + wlabel, unit, "dbfs", "prototype", e_rec)
        tb1 = tb0 + [comp("gain range", "combined standard uncertainty of the measured gain range", "normal", u=gru)]
        add("short_in" + sfx, "Noise at maximum gain, input shorted, referred to the input (minus the gain range; re full scale at minimum gain), " + wlabel, unit, "dbfs",
            "prototype", entry(ne[q]["value"] - grv, unit, ne[q]["ta"]["u"], tb1, P["name"], 1, P["w"], SET_NOISE, type_a_detail=ne[q]["ta"]))
        tb2 = tb1 + [comp("full-scale voltage", "combined standard uncertainty of the measured full scale at minimum gain (multimeter at the line output)", "normal", u=u_fs)]
        unit2 = "dBu(A)" if sfx == "_a" else "dBu"
        add("short_dbu" + sfx, "Input-referred noise at maximum gain, input shorted, " + wlabel, unit2, "absolute", "prototype",
            entry(ne[q]["value"] - grv + fs1, unit2, ne[q]["ta"]["u"], tb2, P["name"], 1, P["w"], SET_NOISE, type_a_detail=ne[q]["ta"],
                  extra=dict(full_scale_dbu_measured=fs1, gain_range_db=grv)))
    # share of the converter's own noise (recording at minimum gain, input shorted)
    x, name, i0, i1 = silence_window(CONVERTER[0], "prototype", *CONVERTER[1:])
    n0 = noise_eval(x[i0:i1, 0])
    r_ = 10 ** ((n0["noise"]["value"] - ne["noise"]["value"]) / 10)
    converter = dict(file=name, window_s=win(i0, i1), noise_min_gain_shorted_dbfs=n0["noise"]["value"], noise_a_dbfs=n0["noise_a"]["value"],
                     u_a=n0["noise"]["ta"]["u"], u_c=math.sqrt(n0["noise"]["ta"]["u"] ** 2 + sum(c["u"] ** 2 for c in n0["noise"]["tb"])), share_of_power_at_max_gain=r_, correction_db=10 * math.log10(1 - r_),
                     note="noise of the same channel at minimum gain with the input shorted = the converter's own noise. Subtracting it from the value at maximum gain "
                          "lowers the input-referred figures by |correction_db|; the printed values are NOT corrected (they describe the whole recording channel)")
    # density of the primary recording (figure)
    f, dens, sine, enbw, nind = ml.avg_spectrum(P["c"], 1 << 14, 1 << 13, "hann")
    m = (f >= 10) & (f <= 22000)
    curves["shorted_density"] = dict(file=write_curve("shorted_density", dict(f_hz=f[m], prototype_dbfs_per_rthz=10 * np.log10(np.maximum(dens[m], 1e-40))), "%.3f"),
                                     definition="Welch: Hann, 16384 samples (2.93 Hz), 50 % overlap; density re a full-scale sine, AS RECORDED at maximum gain",
                                     independent_averages=nind, k2_band_db=list(ml.k2_band_db(nind)), file_recording=P["name"], window_s=P["w"])

    # ================= output (monitor) level for full-scale playback =================
    te, i0, i1 = steps["prototype"][0]
    xs, nsteps = ml.load(REC["prototype"]["steps"], "prototype")
    t2 = tone_eval(xs[i0:i1, 1])
    t4 = tone_eval(xs[i0:i1, 3])
    fsc = lambda key: comp("full-scale voltage", FS_ASSUMED[key]["basis"] + "; ASSUMED half-width 1 dB", "rectangular", a=FS_HALF_WIDTH_DB)
    endv = comp("end stop of the output level control", "set to maximum once; cannot be evaluated from the recordings", "not included")
    SETM = dict(SET_TONE, played="0 dBFS, 997 Hz", load="the device's own input through one instrument cable")
    for d, key in (("prototype", "line_r_ac"), ("prototype_left", "line_l_ac")):
        add("out_dbu", "Level at the line (monitor) output for a full-scale sine, output control at maximum", "dBu", "absolute", d,
            entry(out_dbu, "dBu", 0.0, tb_v, "bench_readings.csv", None, None, dict(instrument="Metex M-3650, 20 V AC range", played="0 dBFS, 200 Hz", load="none (meter only)"),
              extra=dict(reading_v=ac["reading"], both_channels_v=[BENCH["line_l_ac"]["reading"], BENCH["line_r_ac"]["reading"]])))
    add("monitor_internal", "Internal monitor loop-back reading for a full-scale sine (right channel)", "dBFS", "dbfs", "prototype",
        entry(t4["tp"]["tone_dbfs"], "dBFS", t4["A"]["tone_dbfs"]["u"], tb_tone(t4, "tone_dbfs"), nsteps, 4, win(i0, i1), SETM, type_a_detail=t4["A"]["tone_dbfs"],
              extra=dict(thdn_db=t4["tp"]["thdn_db"])))
    for d in ("reference_inst", "reference_line"):
        te, i0, i1 = steps[d][0]
        add("out_dbu", "Level at the line (monitor) output for a full-scale sine, output control at maximum", "dBu", "absolute", d,
            entry(te["tp"]["tone_dbfs"] + FS_ASSUMED[d]["dbu"], "dBu", te["A"]["tone_dbfs"]["u"], tb_tone(te, "tone_dbfs") + [fsc(d), endv], files[d]["steps"], 1, win(i0, i1),
                  dict(SETM, output="balanced output used unbalanced through the instrument cable"), type_a_detail=te["A"]["tone_dbfs"],
                  extra=dict(recorded_dbfs=te["tp"]["tone_dbfs"], full_scale_dbu_assumed=FS_ASSUMED[d]["dbu"])))
    for d in DEVS:                                       # the same in volts
        e = Q["out_dbu"]["devices"][d]
        v = ml.DBU_REF_V * 10 ** (e["value"] / 20)
        Uv = v * (10 ** (e["U"] / 20) - 1)
        Ur, nd = ml.sig2(Uv)
        if d.startswith("prototype"):                    # not more digits than the multimeter shows
            nd, Ur = 2, round(Uv, 2)
        Q.setdefault("out_v", dict(label="The same in volts", unit="V RMS", kind="absolute", devices={}))["devices"][d] = dict(
            value=v, unit="V RMS", U=Uv, u_c=Uv / 2, k=2, printed_value=f"{v:.{nd}f}", printed_U=f"{Ur:.{nd}f}", derived_from="out_dbu", file=e["file"], channel=e["channel"],
            window_s=e["window_s"], type_b=e["type_b"], u_a=None, settings=e["settings"], note="U from the upper side of the dB interval (slightly asymmetric in volts)")

    # ================= playback path inside the prototype: both channels, played signal recorded as monitor mix (channels 3 and 4) =================
    PB = dict(steps="163450", silence="163523", left="163434", right="163442")
    x, nst, wins = steps_windows(PB["steps"], "prototype", [-60, -20, -10, -6, -3, -1, 0], 4.0)
    xn, nsl, n_i0, n_i1 = silence_window(PB["silence"], "prototype")
    playback = dict(recordings=PB, level_steps_file=nst, silence_file=nsl, channels={},
                    note="player -> D/A converter -> monitor mix -> A/D converter, no cable; the volume control and the output jacks are not part of this path")
    SETP = dict(SET_TONE, path="internal, monitor mix fully on playback")
    for ch, side in ((2, "left"), (3, "right")):
        ev = {lv: (tone_eval(x[a:b, ch]), a, b) for lv, a, b in wins}
        mk = lambda lv, q, unit: entry(ev[lv][0]["tp"][q], unit, ev[lv][0]["A"][q]["u"], tb_tone(ev[lv][0], q), nst, ch + 1, win(ev[lv][1], ev[lv][2]), SETP,
                                       type_a_detail=ev[lv][0]["A"][q])
        nv = noise_eval(xn[n_i0:n_i1, ch])
        mn = lambda q, unit: entry(nv[q]["value"], unit, nv[q]["ta"]["u"], nv[q]["tb"], nsl, ch + 1, win(n_i0, n_i1), SET_NOISE, type_a_detail=nv[q]["ta"])
        dra = ev[-60][0]
        playback["channels"][side] = dict(
            level_m20=mk(-20, "tone_dbfs", "dBFS"), thdn_m1=mk(-1, "thdn_db", "dB"), thdn_0=mk(0, "thdn_db", "dB"),
            dr_a=entry(60 - dra["tp"]["thdn_a_db"], "dB(A)", dra["A"]["thdn_a_db"]["u"], tb_tone(dra, "thdn_a_db"), nst, ch + 1, win(ev[-60][1], ev[-60][2]), SETP,
                       type_a_detail=dra["A"]["thdn_a_db"]),
            noise=mn("noise", "dBFS"), noise_a=mn("noise_a", "dBFS(A)"))
    playback["left_minus_right_db"] = playback["channels"]["left"]["level_m20"]["value"] - playback["channels"]["right"]["level_m20"]["value"]
    xt = {}
    for side, other in (("left", 3), ("right", 2)):      # only one channel driven at -20 dBFS: level of the tone in the other one
        y, nm = ml.load(PB[side], "prototype")
        mono, segs = ml.stimulus("tone", level=-20.0, dur=5.0)
        j0, j1 = ml.seg_window(ml.find_onset(y, "tone", mono), 0.0, 5.0, len(y))
        xt[side + "_driven"] = dict(file=nm, other_channel_dbfs=ml.tone_parts(y[j0:j1, other])["tone_dbfs"], driven_channel_dbfs=ml.tone_parts(y[j0:j1, 5 - other])["tone_dbfs"],
                                    note="upper bound: the bins of the tone also contain noise")
    playback["crosstalk"] = xt

    # ================= differences prototype - reference =================
    D = {}
    for qid, q in Q.items():
        if "prototype" not in q["devices"] or qid in ("out_v",):
            continue
        for d in ("reference_inst", "reference_line"):
            if d in q["devices"]:
                a, b = q["devices"]["prototype"], q["devices"][d]
                uc = math.hypot(a["u_c"], b["u_c"])
                Ur, nd = ml.sig2(2 * uc)
                nd = min(nd, 3)
                Ur = max(math.ceil(2 * uc * 10 ** nd - 1e-9) / 10 ** nd if nd == 3 and ml.sig2(2 * uc)[1] > 3 else Ur, 10 ** -nd)
                D.setdefault(qid, dict(label=q["label"], unit="dB", pairs={}))["pairs"][d] = dict(
                    value=a["value"] - b["value"], u_c=uc, U=2 * uc, k=2, printed_value=f"{a['value'] - b['value']:z.{nd}f}", printed_U=f"{Ur:.{nd}f}",
                    note="prototype minus reference; the two results are treated as uncorrelated")

    out = dict(
        meta=dict(title="bass-(inter)face prototype v1: measured results with uncertainties (self-loop of each device)",
                  devices=dict(prototype="prototype (bus-powered USB audio interface, one unit), right playback channel", prototype_left="the same, left playback channel", reference_inst="reference interface, instrument mode",
                               reference_line="reference interface, line mode"),
                  uncertainty="GUM (JCGM 100:2008): Type A from non-overlapping blocks of each analysis window (standard uncertainty of the mean), Type B components listed "
                              "per value, combined standard uncertainty u_c (root sum of squares), expanded uncertainty U = 2 u_c (k = 2). Printed: U with at most two "
                              "significant figures and never below 0.001, the value rounded to match.",
                  full_scale_assumption=dict(values=FS_ASSUMED, half_width_db=FS_HALF_WIDTH_DB, distribution="rectangular",
                                             statement="ASSUMPTION for the reference interface: its full-scale voltages were not measured and no source states a tolerance. "
                                                       "The prototype's full scale is measured (quantity fs_dbu)"),
                  bench_readings=BENCH,
                  versions=dict(python=sys.version.split()[0], numpy=np.__version__)),
        recordings=files, quantities=Q, thdn_vs_level=thdn_levels, differences=D, curves=curves,
        shorted_input=dict(primary=SHORTED_PRIMARY, recordings=allrec, converter_noise=converter, end_stop_check_db=endstop,
                           reference="NOT MEASURED: the reference interface was never recorded with a shorted input"),
        playback_path=playback)
    ml.DATA.mkdir(parents=True, exist_ok=True)
    (ml.DATA / "meas_results.json").write_text(json.dumps(out, indent=1, default=float) + "\n")

    for side, e in playback["channels"].items():
        print("playback", side, {k: (w["printed_value"], w["printed_U"]) for k, w in e.items()})
    print("left - right", round(playback["left_minus_right_db"], 4), {k: round(w["other_channel_dbfs"] - w["driven_channel_dbfs"], 1) for k, w in xt.items()})
    # ---- console summary
    for qid, q in Q.items():
        print(f"{qid:16s} " + "  ".join(f"{d[:9]}: {e['printed_value']} +- {e['printed_U']}" for d, e in q["devices"].items()) + f"  [{q['unit']}]")
    return out


if __name__ == "__main__":
    main()
