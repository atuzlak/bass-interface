"""bifmeas - measurement tools of the bass-(inter)face prototype v1 kit.

Importable API (add docs/measurements/tools to sys.path, then ``import bifmeas``):

Readers (numpy arrays with explicit units)
    read_frequency_response(path) -> FrequencyResponse(freq_hz, level_db, phase_deg, unit, meta)
    read_spectrum(path, default_window=None, default_unit="dB")
                                   -> Spectrum(freq_hz, level_db, unit, window, enbw_bins, meta)
    read_distortion(path)          -> Distortion(freq_hz, fundamental_db, thd_pct, noise_pct,
                                                 thdn_pct, harmonics_pct{k: %})
    read_rew_text(path)            -> RewExport (raw columns as a pandas DataFrame)
    read_rmaa_report(path)         -> RmaaReport(values{key: float}, raw, info, fr_band)

Metrics (bifmeas.analysis)
    fr_relative, fr_peak, corner_frequency, level_at, band_level_db, noise_level,
    thd_thdn, max_spur, to_dbu, dbu_to_v, v_to_dbu, a_weighting_db

Device folders and reports
    load_device(dir) -> Device;  evaluate(device) -> pandas DataFrame (one row per target)
    build_unit_report(dir);  build_comparison([dirs], out_dir);  new_device(dir, ...)
"""
from .analysis import (MetricError, NotApplicable, a_weighting_db, band_level_db, corner_frequency,
                       dbu_to_v, fr_peak, fr_relative, level_at, max_spur, noise_level, thd_thdn,
                       to_dbu, v_to_dbu)
from .compare import build_comparison
from .device import Device, RawFile, load_device, make_filename, parse_filename
from .report import build_unit_report
from .rew import (Distortion, FrequencyResponse, RewExport, Spectrum, read_distortion,
                  read_frequency_response, read_rew_text, read_spectrum)
from .rmaa import RmaaReport, read_rmaa_report
from .scaffold import new_device
from .targets import evaluate, load_compare_metrics, load_targets

__version__ = "1.0.0"
