"""bass-(inter)face prototype v1, single paper, measurement part: definitions shared by analyze.py and make_figures.py.

Self-contained: the metric definitions (spectrum, A-weighting, tone / residual, stimulus, alignment, sweep ratio, Welch
density) are COPIES of the reviewed definitions of the earlier measurement report (the session's capture script and
that report's common code), so this folder is complete in itself. Added here: block statistics
(Type A), the expected statistical uncertainty of a noise power, a least-squares sine fit as second tone estimator,
band-edge sensitivity, and the uncertainty bookkeeping (GUM, JCGM 100:2008).

dBFS is relative to a full-scale sine everywhere: level = 10 log10(2 x mean square).
"""
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

HERE = Path(__file__).resolve().parent
MEAS = HERE.parent                                    # .../measurements
CAPDIR = MEAS / "recordings"
DATA = MEAS / "data"
CURVES = DATA / "curves"
FIG = MEAS / "figures"

FS = 48000
W = 12                     # bins on each side counted as the tone / a harmonic
LEAD = 0.5                 # silence before and after every stimulus (s)
PRE = 0.7                  # the recorder starts 0.7 s before the player
BAND = (20.0, 20000.0)
LOBE = 7                   # half-width of the Kaiser(beta 20) main lobe in bins: resolution of a band edge
KBLOCK = 8                 # blocks per tone window
DBU_REF_V = math.sqrt(0.6)                            # 0 dBu = 0.7746 V RMS


def db10(p):
    return 10.0 * math.log10(max(float(p), 1e-30))


def dbfs(ms):
    return db10(2.0 * ms)


# ----------------------------------------------------------------------------------------------------------------
# recordings
# ----------------------------------------------------------------------------------------------------------------
_CACHE = {}


def rec_path(hms, device):
    """the one recording that starts at hms on the given device ('prototype' | 'reference')"""
    out = sorted(CAPDIR.glob(f"{device}__{hms}__*.flac"))
    assert len(out) == 1, (hms, device, out)
    return out[0]


def load(hms, device):
    """float array (frames, 4), full scale = 1.0 (int32 / 2**31, as the capture script reads its recordings)"""
    key = (hms, device)
    if key not in _CACHE:
        p = rec_path(hms, device)
        x, fs = sf.read(str(p), dtype="int32", always_2d=True)
        assert fs == FS and x.shape[1] == 4
        _CACHE[key] = (x / 2.0 ** 31, p.name)
    return _CACHE[key]


# ----------------------------------------------------------------------------------------------------------------
# stimulus and alignment (copies of the capture script)
# ----------------------------------------------------------------------------------------------------------------
def faded(x, k=int(0.02 * FS)):
    x = x.copy()
    x[:k] *= np.linspace(0, 1, k)
    x[-k:] *= np.linspace(1, 0, k)
    return x


def stimulus(sig, freq=997.0, level=-20.0, levels=None, seg=3.0, dur=5.0):
    """returns (mono stimulus with 0.5 s silence before and after, list of (t0, t1) segments re the stimulus start)"""
    segs = []
    if sig == "tone":
        n = int(dur * FS)
        t = np.arange(n) / FS
        mono = faded(10 ** (level / 20) * np.sin(2 * np.pi * freq * t))
        segs.append((0.0, dur))
    elif sig == "steps":
        parts = []
        n = int(seg * FS)
        t = np.arange(n) / FS
        for i, lv in enumerate(levels):
            parts.append(faded(10 ** (lv / 20) * np.sin(2 * np.pi * freq * t)))
            segs.append((i * seg, (i + 1) * seg))
        mono = np.concatenate(parts)
    elif sig == "sweep":
        n = int(dur * FS)
        t = np.arange(n) / FS
        f1, f2 = 10.0, 23000.0
        L = dur / math.log(f2 / f1)
        mono = faded(10 ** (level / 20) * np.sin(2 * np.pi * f1 * L * (np.exp(t / L) - 1)))
        segs.append((0.0, dur))
    else:
        raise ValueError(sig)
    lead = np.zeros(int(LEAD * FS))
    return np.concatenate([lead, mono, lead]), segs


def find_onset(xf, sig, mono):
    """start of the stimulus in a recording (sample index), the capture script's own statements"""
    ch = int(np.argmax(np.abs(xf).max(axis=0)))
    env = np.abs(xf[:, ch])
    thr = 0.25 * np.sort(env)[int(0.99 * len(env))]
    idx = np.flatnonzero(env > thr)
    on = int(idx[0]) - int(0.004 * FS) if len(idx) and env.max() > 10 ** (-70 / 20) else int((PRE + LEAD + 0.05) * FS)
    if sig in ("steps", "sweep"):
        e1 = np.abs(xf[:, ch])[::48]
        e2 = np.abs(mono[int(LEAD * FS):])[::48]
        if len(e1) > len(e2):
            on = int(np.argmax(np.correlate(e1, e2, "valid"))) * 48
    return on


def seg_window(on, t0, t1, nframes):
    """analysis window of a tone segment: its start + 0.4 s ... its end - 0.3 s"""
    return on + int((t0 + 0.4) * FS), min(on + int((t1 - 0.3) * FS), nframes)


# ----------------------------------------------------------------------------------------------------------------
# spectra
# ----------------------------------------------------------------------------------------------------------------
def spectrum(c):
    """Kaiser window (beta 20) over the whole window, mean removed; power per bin, sum = mean square"""
    c = c - c.mean()
    n = len(c)
    w = np.kaiser(n, 20.0)
    X = np.fft.rfft(c * w)
    f = np.fft.rfftfreq(n, 1 / FS)
    return f, 2 * np.abs(X) ** 2 / (n ** 2 * np.mean(w * w))


def a_weight(f):
    """A-weighting as a power weight (analytic curve, +2.00 dB normalisation: 0 dB at 1 kHz)"""
    f = np.maximum(np.asarray(f, float), 1e-3)
    f2 = f * f
    ra = (12194 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    return (ra * 10 ** (2.0 / 20)) ** 2


def band_mask(f, lo=BAND[0], hi=BAND[1]):
    return (f >= lo) & (f <= hi)


def band_power(f, p, aw=False, lo=BAND[0], hi=BAND[1]):
    q = p * a_weight(f) if aw else p
    return float(q[band_mask(f, lo, hi)].sum())


def edge_halfwidth_db(f, p, aw=False, sub=0.0):
    """sensitivity of a band power to the definition of its edges: both edges moved by +-LOBE bins (the half-width of
    the window's main lobe); returns the largest |change| in dB. sub: power subtracted first (the tone)."""
    df = f[1] - f[0]
    base = band_power(f, p, aw) - sub
    out = 0.0
    for dlo in (-LOBE * df, LOBE * df):
        for dhi in (-LOBE * df, LOBE * df):
            v = band_power(f, p, aw, BAND[0] + dlo, BAND[1] + dhi) - sub
            out = max(out, abs(db10(v / base)))
    return out


def peak_bin(p, n, freq):
    k = int(round(freq * n / FS))
    return int(np.argmax(p[max(k - 40, 1):k + 41])) + max(k - 40, 1)


def tone_parts(c, freq=997.0):
    """tone and residual powers of one window: tone = +-W bins around the largest bin near freq"""
    f, p = spectrum(c)
    n = len(c)
    k = peak_bin(p, n, freq)
    sl = slice(k - W, k + W + 1)
    pf = float(p[sl].sum())
    pa = p * a_weight(f)
    pn = max(band_power(f, p) - pf, 1e-30)
    pna = max(float(pa[band_mask(f)].sum() - pa[sl].sum()), 1e-30)
    f0 = float((f[sl] * p[sl]).sum() / pf)                       # centroid of the tone bins
    harm = {}
    hsum = 0.0
    for m in range(2, 10):
        if m * f0 < 20000:
            km = int(round(m * f0 * n / FS))
            ph = float(p[km - W:km + W + 1].sum())
            harm[m] = db10(ph / pf)
            hsum += ph
    return dict(f=f, p=p, k=k, pf=pf, pn=pn, pna=pna, f0=f0, tone_dbfs=dbfs(pf), residual_dbfs=dbfs(pn),
                residual_a_dbfs=dbfs(pna), thdn_db=db10(pn / pf), thdn_a_db=db10(pna / pf), thd_db=db10(max(hsum, 1e-30) / pf),
                harmonics_db=harm, peak_dbfs=20 * math.log10(max(float(np.abs(c).max()), 1e-12)))


def sine_fit(c, f0, iters=4):
    """least-squares sine fit with frequency refinement (four parameters, as IEEE Std 1057): returns
    (amplitude, frequency, residual waveform). Second, independent estimator of the tone."""
    n = len(c)
    t = np.arange(n) / FS
    a = b = 0.0
    for it in range(iters):
        cs, sn = np.cos(2 * np.pi * f0 * t), np.sin(2 * np.pi * f0 * t)
        cols = [cs, sn, np.ones(n)]
        if it:
            cols.append(2 * np.pi * t * (-a * sn + b * cs))
        sol = np.linalg.lstsq(np.column_stack(cols), c, rcond=None)[0]
        a, b, dc = sol[0], sol[1], sol[2]
        if it:
            f0 += sol[3]
    cs, sn = np.cos(2 * np.pi * f0 * t), np.sin(2 * np.pi * f0 * t)
    sol = np.linalg.lstsq(np.column_stack([cs, sn, np.ones(n)]), c, rcond=None)[0]
    fit = sol[0] * cs + sol[1] * sn + sol[2]
    return float(math.hypot(sol[0], sol[1])), float(f0), c - fit


def tone_fit_metrics(c, f0):
    """tone level and THD+N with the tone taken from the sine fit and the residual = recording - fit"""
    amp, ff, res = sine_fit(c, f0)
    f, p = spectrum(res)
    pf = amp * amp / 2
    return dict(tone_dbfs=dbfs(pf), thdn_db=db10(band_power(f, p) / pf), thdn_a_db=db10(band_power(f, p, True) / pf),
                residual_dbfs=dbfs(band_power(f, p)), residual_a_dbfs=dbfs(band_power(f, p, True)), f_hz=ff)


def white_floor(f, p):
    """band noise the channel would have if its spectrum were flat at its 1 - 20 kHz level (median bin / ln 2)"""
    hf = (f >= 1000.0) & (f <= 20000.0)
    return float(np.median(p[hf]) / math.log(2.0) * band_mask(f).sum())


# ----------------------------------------------------------------------------------------------------------------
# averaged spectra and densities, with the number of independent averages
# ----------------------------------------------------------------------------------------------------------------
def n_independent(w, hop, nseg):
    """equivalent number of independent averages of nseg overlapped segments with window w"""
    n = len(w)
    s = 0.0
    j = 1
    while j * hop < n and j < nseg:
        c = float(np.sum(w[:n - j * hop] * w[j * hop:]) / np.sum(w * w))
        s += c * c * (1 - j / nseg)
        j += 1
    return nseg / (1 + 2 * s)


def avg_spectrum(c, nper, hop, window="hann"):
    """averaged periodogram. Returns (f, density re a full-scale sine [1/Hz as power], sine-calibrated power per bin,
    ENBW in Hz, independent averages)."""
    w = np.hanning(nper + 1)[:-1] if window == "hann" else np.kaiser(nper, 20.0)
    starts = np.arange(0, len(c) - nper + 1, hop)
    acc = np.zeros(nper // 2 + 1)
    for i in starts:
        s = c[i:i + nper]
        acc += np.abs(np.fft.rfft((s - s.mean()) * w)) ** 2
    acc /= len(starts)
    f = np.fft.rfftfreq(nper, 1 / FS)
    dens = 2 * acc / (FS * np.sum(w * w)) * 2.0                   # one-sided density, x 2: re a full-scale sine
    sine = 2 * acc / np.sum(w) ** 2 * 2.0                         # a sine reads its level
    enbw = FS * np.sum(w * w) / np.sum(w) ** 2
    return f, dens, sine, float(enbw), float(n_independent(w, hop, len(starts)))


def k2_band_db(n_ind):
    """interval of a power estimate averaged n_ind times, coverage factor 2 on the relative standard uncertainty
    1/sqrt(n_ind): returns (lower, upper) offsets in dB"""
    u = 1 / math.sqrt(n_ind)
    return 10 * math.log10(max(1 - 2 * u, 1e-3)), 10 * math.log10(1 + 2 * u)


# ----------------------------------------------------------------------------------------------------------------
# sweep
# ----------------------------------------------------------------------------------------------------------------
def sweep_transfer(c, ref):
    n = 1 << int(math.ceil(math.log2(len(c) + len(ref))))
    C = np.fft.rfft(c, n)
    R = np.fft.rfft(ref, n)
    f = np.fft.rfftfreq(n, 1 / FS)
    return f, np.abs(C) / np.maximum(np.abs(R), 1e-9)


def band_db(f, H2cs, fc, half_oct):
    """10 log10 of the mean of |H|^2 over fc * 2**(+-half_oct); H2cs = cumulative sum of |H|^2 with a leading 0"""
    lo = np.searchsorted(f, fc * 2 ** (-half_oct), "left")
    hi = np.searchsorted(f, fc * 2 ** half_oct, "right")
    return 10 * np.log10((H2cs[hi] - H2cs[lo]) / (hi - lo))


# ----------------------------------------------------------------------------------------------------------------
# statistics (Type A) and bookkeeping
# ----------------------------------------------------------------------------------------------------------------
def split(c, k=None, block_s=None):
    """non-overlapping blocks: k equal blocks, or blocks of block_s seconds"""
    if block_s is not None:
        n = int(round(block_s * FS))
        k = len(c) // n
    else:
        n = len(c) // k
    return [c[i * n:(i + 1) * n] for i in range(k)], n / FS


def type_a(vals_db, block_s, whole_db=None):
    """Type A evaluation from block values given in dB. Spread below 1 dB: statistics in the dB domain; otherwise in
    the power domain, converted to dB."""
    v = np.asarray(vals_db, float)
    k = len(v)
    sd_db = float(v.std(ddof=1))
    if sd_db < 1.0:
        mean, sd, dom = float(v.mean()), sd_db, "dB"
        u = sd / math.sqrt(k)
    else:
        pw = 10 ** (v / 10)
        m, s = float(pw.mean()), float(pw.std(ddof=1))
        mean, sd, dom = 10 * math.log10(m), 10 * math.log10(1 + s / m), "power, converted to dB"
        u = 10 * math.log10(1 + s / (m * math.sqrt(k)))
    out = dict(n_blocks=k, block_s=round(block_s, 4), domain=dom, mean=mean, sd=sd, u=u,
               min=float(v.min()), max=float(v.max()))
    if whole_db is not None:
        out["whole_window_minus_block_mean"] = float(whole_db - mean)
    return out


def t_eff(n):
    """effective averaging time of a power estimate through the Kaiser(beta 20) window over n samples (s)"""
    w2 = np.kaiser(n, 20.0) ** 2
    return float(w2.sum() ** 2 / (FS * (w2 * w2).sum()))


def b_stat(c, aw=False):
    """statistical bandwidth (integral G)^2 / integral G^2 of the band noise, from a Welch estimate (Hann, 4096)"""
    f, g = signal.welch(c, fs=FS, window="hann", nperseg=4096, noverlap=2048, detrend="constant")
    m = band_mask(f)
    g = g * a_weight(f) if aw else g
    g = g[m]
    nseg = (len(c) - 2048) // 2048
    g2 = g * g / (1 + 1 / max(nseg * 0.95, 1))                    # E[g^2] = g^2 (1 + 1/N) for N averages
    return float(g.sum() ** 2 / g2.sum() * (f[1] - f[0]))


def expected_noise_sd(c_block_len, bstat, sd_obs_db, k):
    """expected standard deviation of the band power of one block: 1 / sqrt(B_stat x T_eff), and the check of the
    observed block spread against it (chi-square interval of the variance ratio, 95 %)"""
    from scipy.stats import chi2
    te = t_eff(c_block_len)
    rel = 1 / math.sqrt(bstat * te)
    exp_db = 10 * math.log10(1 + rel)
    ratio = sd_obs_db / exp_db
    lo, hi = math.sqrt(chi2.ppf(0.025, k - 1) / (k - 1)), math.sqrt(chi2.ppf(0.975, k - 1) / (k - 1))
    return dict(t_eff_s=te, b_stat_hz=bstat, expected_sd_block_db=exp_db, expected_u_mean_db=exp_db / math.sqrt(k),
                observed_over_expected=ratio, interval_95=[lo, hi], agrees=bool(lo <= ratio <= hi))


def comp(name, basis, dist, a=None, u=None):
    """one Type B component. dist: 'rectangular' (half-width a, u = a/sqrt 3), 'rectangular, one-sided' (width a,
    u = a/sqrt 12), 'normal' (u given), 'not included' (u = 0, named only)"""
    if dist == "rectangular":
        u = a / math.sqrt(3)
    elif dist == "rectangular, one-sided":
        u = a / math.sqrt(12)
    elif dist == "not included":
        u = 0.0
    return dict(name=name, basis=basis, distribution=dist, half_width=a, u=float(u), included=dist != "not included")


def bench_readings():
    """data/bench_readings.csv: multimeter readings; half_width = accuracy of the meter, U = 2 half_width / sqrt 3 (rectangular, k = 2)"""
    import csv
    out = {}
    with open(DATA / "bench_readings.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(x for x in fh if not x.startswith("#")):
            v, dg = float(r["reading"]), float(r["digit"])
            a = abs(v) * float(r["percent"]) / 100 + int(r["digits"]) * dg
            U = 2 * a / math.sqrt(3)
            out[r["id"]] = dict(quantity=r["quantity"], condition=r["condition"], unit=r["unit"], reading=v, printed_reading=r["reading"], range=r["range"],
                                percent=float(r["percent"]), digits=int(r["digits"]), half_width=a, U=U, k=2, design_low=r["design_low"], design_high=r["design_high"])
    return out


def sig2(x):
    """round to two significant figures; returns (rounded value, decimals)"""
    if not x or not math.isfinite(x):
        return 0.0, 2
    nd = max(0, 1 - int(math.floor(math.log10(abs(x)))))
    y = round(x, nd)
    nd = max(0, 1 - int(math.floor(math.log10(abs(y)))))           # 0.0996 -> 0.10
    return round(x, nd), nd


def entry(value, unit, ua, tb, file, channel, window_s, settings, type_a_detail=None, note=None, extra=None, max_dec=3):
    """one result: value, Type A standard uncertainty ua, list of Type B components, combined and expanded (k = 2).
    Printed values: U rounded to at most two significant figures and to no more than max_dec decimals (never below
    the last printed decimal), the value rounded to match."""
    uc = math.sqrt(ua ** 2 + sum(c["u"] ** 2 for c in tb))
    U = 2 * uc
    Ur, nd = sig2(U)
    if nd > max_dec:
        nd = max_dec
        Ur = math.ceil(U * 10 ** nd - 1e-9) / 10 ** nd
    Ur = max(Ur, 10 ** -nd)
    d = dict(value=float(value), unit=unit, u_a=float(ua), type_a=type_a_detail, type_b=tb, u_c=float(uc), U=float(U), k=2,
             printed_value=f"{value:z.{nd}f}", printed_U=f"{Ur:.{nd}f}", file=file, channel=channel, window_s=window_s,
             settings=settings)
    if note:
        d["note"] = note
    if extra:
        d.update(extra)
    return d
