"""Share of the record converter in the self-loop noise, and the strongest discrete lines in the silence spectra."""
import json
from pathlib import Path
import numpy as np, soundfile as sf
P = Path(__file__).resolve().parents[1]; CAP = P / "recordings"
R = json.loads((P / "data/meas_results.json").read_text())
def spec(x, fs):
    w = np.kaiser(len(x), 20); X = np.abs(np.fft.rfft((x - x.mean()) * w)) ** 2 * 2 / (len(x) * np.sum(w ** 2)) * 2
    return np.fft.rfftfreq(len(x), 1 / fs), X
C = R["shorted_input"]["converter_noise"]; tot, U1 = C["noise_min_gain_shorted_dbfs"], 2 * C["u_c"]
q = R["quantities"]["floor"]["devices"]["prototype"]; L, UL = q["value"], q["U"]
share = 100 * 10 ** ((tot - L) / 10); Us = share * np.log(10) / 10 * np.hypot(U1, UL)
print("converter", tot, "U", U1, "share", share, Us)
(P / "data/extra_numbers.tex").write_text(
    f"\\newcommand{{\\MxConvVal}}{{{tot:.2f}}}\n\\newcommand{{\\MxConvU}}{{{U1:.2f}}}\n"
    f"\\newcommand{{\\MxShareVal}}{{{share:.0f}}}\n\\newcommand{{\\MxShareU}}{{{max(1, np.ceil(Us)):.0f}}}\n")
for d, r in R["recordings"].items():
    fn = r["silence"] if isinstance(r["silence"], str) else r["silence"].get("file")
    y, fs = sf.read(CAP / fn); ch = 0
    y = y[int(1.5 * fs):int(10.9 * fs), ch]; f, p = spec(y, fs)
    out = []
    for c in [50, 150, 250] + list(range(1000, 10000, 1000)):
        s = p[abs(f - c) < 1.5].sum(); n = np.median(p[(abs(f - c) > 5) & (abs(f - c) < 40)]) / np.log(2) * (abs(f - c) < 1.5).sum()
        out.append(f"{c}:{10*np.log10(s):.1f}({10*np.log10(s/n):.0f})")
    print(d, " ".join(out))
