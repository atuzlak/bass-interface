"""Signal metrics on imported data (frequency responses and spectra).

Conventions
-----------
* Spectra are *sine-calibrated*: a pure sine of RMS level L reads L in its
  peak bin (REW's RTA convention).  Band power is the power sum of the bins
  divided by the window's equivalent noise bandwidth in bins (ENBW).
* Levels in dBu refer to 0.7746 V RMS, dBV to 1 V RMS.
* "Relative" frequency-response values are referred to the level at 1 kHz.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .rew import FrequencyResponse, Spectrum

DBU_REF_V = 0.774597
DBV_TO_DBU = 20 * np.log10(1.0 / DBU_REF_V)   # +2.2185 dB


class MetricError(ValueError):
    pass


class NotApplicable(MetricError):
    """The file is valid but does not carry this metric (e.g. a 1 kHz tone
    file asked for THD at 31 Hz, or a silent file asked for THD+N)."""


# ---------------------------------------------------------------- units
def dbu_to_v(dbu):
    return DBU_REF_V * 10.0 ** (np.asarray(dbu, float) / 20.0)


def v_to_dbu(v):
    return 20.0 * np.log10(np.asarray(v, float) / DBU_REF_V)


def pct_to_db(pct):
    return 20.0 * np.log10(np.asarray(pct, float) / 100.0)


def db_to_pct(db):
    return 100.0 * 10.0 ** (np.asarray(db, float) / 20.0)


def to_dbu(level_db, unit: str, dbu_at_0dbfs: float | None = None):
    """Convert a level array from ``unit`` to dBu.

    ``dbu_at_0dbfs`` is the calibration of the interface that recorded the
    data (dBu at its input for 0 dBFS); needed only for dBFS data.
    """
    u = unit.lower()
    if u == "dbu":
        return np.asarray(level_db, float)
    if u == "dbv":
        return np.asarray(level_db, float) + DBV_TO_DBU
    if u == "dbfs":
        if dbu_at_0dbfs is None:
            raise MetricError("spectrum is in dBFS but no calibration "
                              "(setup.reference_dbu_at_0dbfs) is given")
        return np.asarray(level_db, float) + dbu_at_0dbfs
    raise MetricError(f"cannot convert unit '{unit}' to dBu")


def a_weighting_db(f_hz):
    """IEC 61672 A-weighting in dB (0 dB at 1 kHz)."""
    f = np.asarray(f_hz, float)
    f2 = f ** 2
    ra = (12194.0 ** 2 * f2 ** 2) / (
        (f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2))
    with np.errstate(divide="ignore"):
        return 20 * np.log10(ra) + 2.00


# ----------------------------------------------------- frequency response
def level_at(freq_hz, level_db, f0: float) -> float:
    """Level at f0, interpolated linearly on a log-frequency axis."""
    f = np.asarray(freq_hz, float)
    y = np.asarray(level_db, float)
    m = f > 0
    f, y = f[m], y[m]
    if f0 < f.min() or f0 > f.max():
        raise MetricError(f"{f0:g} Hz is outside the data ({f.min():g} … {f.max():g} Hz)")
    return float(np.interp(np.log10(f0), np.log10(f), y))


def fr_relative(fr: FrequencyResponse, f0: float, ref_hz: float = 1000.0) -> float:
    """Response at f0 relative to ref_hz, dB."""
    return level_at(fr.freq_hz, fr.level_db, f0) - level_at(fr.freq_hz, fr.level_db, ref_hz)


def fr_peak(fr: FrequencyResponse, band=(20.0, 24000.0), ref_hz: float = 1000.0) -> float:
    """Largest rise above the 1 kHz level within the band, dB."""
    f = fr.freq_hz
    m = (f >= band[0]) & (f <= min(band[1], f.max()))
    return float(np.max(fr.level_db[m]) - level_at(f, fr.level_db, ref_hz))


def corner_frequency(fr: FrequencyResponse, drop_db: float = 3.0, side: str = "low",
                     ref_hz: float = 1000.0) -> float | None:
    """Frequency where the response has fallen drop_db below ref_hz (None if not reached)."""
    f, y = fr.freq_hz, fr.level_db - level_at(fr.freq_hz, fr.level_db, ref_hz)
    idx = np.where((f < ref_hz) & (f > 0))[0][::-1] if side == "low" else np.where(f > ref_hz)[0]
    for k, i in enumerate(idx):
        if y[i] <= -drop_db:
            if k == 0:
                return float(f[i])
            j = idx[k - 1]                      # last point still above -drop_db
            t = (-drop_db - y[j]) / (y[i] - y[j])
            return float(10 ** (np.log10(f[j]) + t * (np.log10(f[i]) - np.log10(f[j]))))
    return None


# ---------------------------------------------------------------- spectra
def _enbw(sp: Spectrum) -> float:
    if sp.enbw_bins is None:
        raise MetricError(f"FFT window of {sp.path.name if sp.path else 'spectrum'} unknown; "
                          "add '* Window: <name>' or set analysis.fft_window")
    if not sp.is_linear():
        raise MetricError("spectrum is not on linear FFT bins; export the RTA without "
                          "fractional-octave smoothing")
    return sp.enbw_bins


def band_power(sp: Spectrum, band=(20.0, 20000.0), weighting: str | None = None,
               mask=None) -> float:
    """Power sum in the band (linear, in units of the spectrum's reference squared)."""
    f = sp.freq_hz
    m = (f >= band[0]) & (f <= band[1])
    if mask is not None:
        m &= mask
    lv = sp.level_db[m]
    if weighting == "A":
        lv = lv + a_weighting_db(f[m])
    return float(np.sum(10.0 ** (lv / 10.0)) / _enbw(sp))


def band_level_db(sp: Spectrum, band=(20.0, 20000.0), weighting=None) -> float:
    """Integrated level of the band in the spectrum's unit (dBFS, dBu, dBV)."""
    return 10.0 * np.log10(band_power(sp, band, weighting))


@dataclass
class Tone:
    freq_hz: float
    level_db: float
    index: int
    offset_bins: float = 0.0


def find_tone(sp: Spectrum, band=(10.0, 24000.0), min_snr_db: float = 30.0,
              near_hz: float | None = None, tol: float = 0.15) -> Tone | None:
    """Largest tone in the band (or within ± tol of near_hz), or None if nothing stands
    min_snr_db above the median bin.  Tone.offset_bins = distance of the interpolated
    frequency from the nearest bin centre (0 = coherent / "FFT-friendly")."""
    f = sp.freq_hz
    if near_hz is not None:
        band = (near_hz * (1 - tol), near_hz * (1 + tol))
    m = np.where((f >= band[0]) & (f <= band[1]))[0]
    if m.size == 0:
        return None
    i = int(m[np.argmax(sp.level_db[m])])
    ref = np.median(sp.level_db[(f >= 20) & (f <= 20000)]) if near_hz is not None else np.median(sp.level_db[m])
    if sp.level_db[i] - ref < min_snr_db:
        return None
    # parabolic interpolation of the peak frequency (on dB)
    p = 0.0
    if 0 < i < len(f) - 1:
        a, b, c = sp.level_db[i - 1:i + 2]
        den = a - 2 * b + c
        p = 0.5 * (a - c) / den if den != 0 else 0.0
    return Tone(float(f[i] + p * sp.bin_hz), float(sp.level_db[i]), i, float(p))


def _exclusion(sp: Spectrum, centre_hz: float, half_bins: int) -> np.ndarray:
    return np.abs(sp.freq_hz - centre_hz) <= half_bins * sp.bin_hz


def _half_bins(sp: Spectrum) -> int:
    return int(max(4, np.ceil(3 * _enbw(sp))))


@dataclass
class ThdResult:
    fundamental_hz: float
    fundamental_db: float          # band power of the fundamental, spectrum unit
    thd_pct: float
    thdn_pct: float

    @property
    def thd_db(self) -> float:
        return float(pct_to_db(self.thd_pct))

    @property
    def thdn_db(self) -> float:
        return float(pct_to_db(self.thdn_pct))


# Windows whose side lobes stay below about -170 dB outside the exclusion zone; with any
# other window an off-bin (non-coherent) tone leaks into the THD+N band (review M1).
HIGH_DYNAMIC_RANGE_WINDOWS = {2.631}
COHERENT_TOL_BINS = 0.005


def _high_dynamic_range(sp: Spectrum) -> bool:
    return sp.enbw_bins is not None and round(sp.enbw_bins, 3) in HIGH_DYNAMIC_RANGE_WINDOWS


def thd_thdn(sp: Spectrum, band=(20.0, 20000.0), n_harmonics: int = 9,
             expected_hz: float | None = None, tol: float = 0.15) -> ThdResult:
    """THD (harmonics 2..n) and THD+N (everything in the band except the fundamental).

    With Blackman-Harris 7 any tone frequency works.  With a lower-dynamic-range window
    (Hann, Hamming, Blackman-Harris 4, flat top, rectangular) the tone must sit on a bin
    centre (REW 'FFT-friendly' generator, same clock); otherwise MetricError (CHECK)."""
    tone = find_tone(sp, near_hz=expected_hz, tol=tol) if expected_hz else find_tone(sp)
    if tone is None:
        raise NotApplicable("no test tone found" + (f" near {expected_hz:g} Hz" if expected_hz else ""))
    if expected_hz is not None:
        main = find_tone(sp, min_snr_db=0.0)
        if main is not None and main.level_db > tone.level_db + 6 and abs(main.freq_hz / expected_hz - 1) > tol:
            raise NotApplicable(f"main tone at {main.freq_hz:.1f} Hz, expected {expected_hz:g} Hz")
    if not _high_dynamic_range(sp) and abs(tone.offset_bins) > COHERENT_TOL_BINS:
        raise MetricError(
            f"tone {abs(tone.offset_bins):.3f} bins off the bin centre with window "
            f"'{sp.window}': window leakage would dominate THD+N; use Blackman-Harris 7 "
            "(or a coherent, FFT-friendly tone on the same clock)")
    hb = _half_bins(sp)
    fund = _exclusion(sp, tone.freq_hz, hb)
    p_fund = band_power(sp, (0, np.inf), mask=fund)
    p_rest = band_power(sp, band, mask=~fund)
    p_h = 0.0
    for k in range(2, n_harmonics + 1):
        fk = k * tone.freq_hz
        if fk > min(band[1], sp.freq_hz.max()):
            break
        p_h += band_power(sp, (0, np.inf), mask=_exclusion(sp, fk, hb))
    return ThdResult(tone.freq_hz, float(10 * np.log10(p_fund)),
                     float(100 * np.sqrt(p_h / p_fund)), float(100 * np.sqrt(p_rest / p_fund)))


def noise_level(sp: Spectrum, band=(20.0, 20000.0), weighting=None) -> float:
    """Total integrated level in the band (spectrum unit), hum and whine lines INCLUDED:
    the noise targets are total unweighted noise (review B2).  The caller must not feed a
    file that carries a test stimulus."""
    return band_level_db(sp, band, weighting)


def max_spur(sp: Spectrum, band=(20.0, 20000.0), exclude_hz: float | None = None,
             harmonics: bool = True) -> tuple[float, float]:
    """Highest bin in the band (frequency, level in the spectrum unit).

    Nothing is excluded unless exclude_hz names a known stimulus (review B1): then that
    tone (located within ± 2 % of exclude_hz) and, if harmonics, its multiples are removed.
    Idle-channel files (silence, short, streaming) must be called without exclude_hz so
    hum and whine lines are reported."""
    f = sp.freq_hz
    m = (f >= band[0]) & (f <= band[1])
    if exclude_hz is not None:
        tone = find_tone(sp, near_hz=exclude_hz, tol=0.02, min_snr_db=0.0)
        f0 = tone.freq_hz if tone is not None else exclude_hz
        hb = _half_bins(sp)
        k = 1
        while k * f0 <= f.max() and (k == 1 or harmonics):
            m &= ~_exclusion(sp, k * f0, hb)
            k += 1
    i = np.where(m)[0]
    j = int(i[np.argmax(sp.level_db[i])])
    return float(f[j]), float(sp.level_db[j])
