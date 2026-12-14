"""Metadata of every simulated scalar metric: quantity, unit (the unit of the target in targets.csv),
comparison kind and the measurement allowance used by compare.py (DECISIONS.md C-V05).

kind
    band     two-sided: a healthy unit lies inside the Monte Carlo band (widened by the allowance)
    floor    the model gives a lower bound only (no intrinsic op-amp / MOSFET distortion beyond what the
             models contain, no hum, no interference): measured must be >= floor and within the test-plan limit
    target   the simulated value is a single setting that is not toleranced (A2-half: knob at 50 %): judged against
             the test-plan window only
    ceiling  the model is pessimistic on purpose (1 V "thump" stand-in of power_sequence.cir): measured must be
             <= the band maximum (+ allowance)
    info     intermediate value, not compared (no measured counterpart)
allowance  (value, "abs" | "rel"): measurement uncertainty added on both sides of the band
"""
from __future__ import annotations

M = {}


def _m(tid, quantity, unit, kind="band", allow=(0.0, "abs"), source=""):
    M[tid] = {"quantity": quantity, "unit": unit, "kind": kind, "allow": allow[0], "allow_type": allow[1],
              "source": source}


FR = (0.1, "abs")
_m("A1-100Hz", "Input impedance at 100 Hz", "MΩ", allow=(0.05, "rel"), source="ac r1 (device only, after the cable)")
_m("A1-1kHz", "Input impedance at 1 kHz", "MΩ", allow=(0.05, "rel"), source="ac r1")
_m("A2-min", "Gain at the 0 dB end (BASS / BUF)", "dB", allow=(0.2, "abs"), source="ac r1")
_m("A2-max", "Maximum gain (BASS / BUF)", "dB", allow=(0.2, "abs"), source="ac r3; pot track ±20 %")
_m("A2-half", "Gain at 50 % rotation (15A taper)", "dB", kind="target",
   source="ac r5: one taper point; judged against the test-plan window 20 … 30 dB (review m5)")
_m("A3", "Pad attenuation", "dB", allow=(0.2, "abs"), source="ac r6")
_m("A4", "EIN, input shorted, Gain max, 20 Hz – 20 kHz", "dBu", allow=(1.0, "abs"), source="noise: line-out noise − gain (test-plan method)")
_m("A4(A)", "EIN, input shorted, Gain max, A-weighted", "dBu(A)", allow=(1.0, "abs"), source="noise")
_m("A5", "EIN, 10 kΩ source, Gain max", "dBu", allow=(1.0, "abs"), source="noise")
_m("A5(A)", "EIN, 10 kΩ source, A-weighted", "dBu(A)", allow=(1.0, "abs"), source="noise")
_m("A6", "Headroom above ADC full scale (THD 0.1 % at the line out, Gain 0)", "dB", allow=(0.3, "abs"), source="thd bisection")
_m("A6-swing", "Clean peak swing at BASS (THD 0.1 %)", "V peak", allow=(0.03, "rel"), source="thd bisection")
for f in ("10Hz", "30Hz", "20kHz"):
    _m(f"A7-{f}", f"Line out response at {f} re 1 kHz", "dB", allow=FR, source="ac, set-up modelled")
    _m(f"A8-{f}", f"Headphone response at {f} re 1 kHz", "dB", allow=FR, source="ac, set-up modelled")
_m("A8-peak", "Headphone response peaking above 1 kHz", "dB", allow=FR, source="ac")
_m("A9-ch1", "Recording ch1 response at 10 Hz", "dB", allow=FR, source="ac (PCM1808 HPF as ideal RC)")
_m("A9-ch2", "Recording ch2 response at 10 Hz", "dB", allow=FR, source="ac")
_m("A10-1kHz", "THD+N line out, 1 kHz, +4 dBu (model: THD + simulated noise)", "%", kind="floor", source="thd + noise")
_m("A10-31Hz", "THD+N line out, 31 Hz, +4 dBu (model)", "%", kind="floor", source="thd + noise")
_m("A11-line", "THD line out, 31 Hz, 4 V RMS (model)", "%", kind="floor", source="thd 31 Hz")
_m("A12-noise", "Line-out noise, Gain 0, input shorted, 20 Hz – 20 kHz", "dBu", allow=(1.0, "abs"), source="noise")
_m("A12-noise(A)", "Line-out noise, Gain 0, A-weighted", "dBu(A)", allow=(1.0, "abs"), source="noise")
_m("A12-maxout", "Maximum clean line output (THD 0.1 %)", "dBu", allow=(0.3, "abs"), source="thd bisection")
_m("A12-DR", "Dynamic range, analog path (max out − noise)", "dB", allow=(1.0, "abs"), source="derived")
_m("A15-HIGH", "Headphone gain HIGH (jack / volume follower, 300 Ω)", "dB", allow=(0.2, "abs"), source="ac r1")
_m("A15-LOW", "Headphone gain LOW (300 Ω)", "dB", allow=(0.2, "abs"), source="ac r4")
_m("A15-300HIGH", "Headphone level 300 Ω HIGH, digital full scale", "V RMS", allow=(0.03, "rel"), source="hp 31 Hz")
_m("A15-32LOW", "Headphone level 32 Ω LOW, digital full scale", "V RMS", allow=(0.03, "rel"), source="hp 31 Hz")
_m("A15-THD31", "Headphone THD 31 Hz at digital full scale (model)", "%", kind="floor", source="hp 31 Hz")
for rl in (32, 300, 150):
    _m(f"A16-{rl}", f"Headphone output power {rl} Ω HIGH, THD 1 % (31 Hz and 1 kHz), both channels", "mW",
       allow=(0.05, "rel"), source="hp bisection")
_m("A17", "Headphone noise LOW, 32 Ω, 20 Hz – 20 kHz", "µV", allow=(0.12, "rel"), source="noise")
_m("A17(A)", "Headphone noise LOW, 32 Ω, A-weighted", "µV", allow=(0.12, "rel"), source="noise")
_m("A18-HP", "DC offset at the headphone jack (magnitude)", "mV", allow=(0.5, "abs"), source="dc, offsets drawn")
_m("A18-step", "Offset step HIGH / LOW", "mV", allow=(0.3, "abs"), source="dc")
_m("A18-line", "DC offset at the line output (magnitude)", "mV", allow=(0.5, "abs"), source="dc")
_m("A19", "Line output level into the reference input re volume follower", "dB", allow=FR, source="ac r1")
_m("A20-level", "DI level re buffer (unloaded)", "dB", allow=(0.2, "abs"), source="ac r7")
_m("A20-30Hz", "DI response at 30 Hz into 1.2 kΩ", "dB", allow=FR, source="ac r1")
_m("5.3-plugin-hp", "Pop at USB plug-in, headphones (1 V thump stand-in)", "mV", kind="ceiling", allow=(0.2, "rel"), source="pop")
_m("5.3-plugin-line", "Pop at USB plug-in, line out (1 V thump stand-in)", "mV", kind="ceiling", allow=(0.2, "rel"), source="pop")
_m("5.3-pull-hp", "Pop at USB pull, headphones", "mV", kind="ceiling", allow=(0.2, "rel"), source="pop")
_m("5.3-pull-line", "Pop at USB pull, line out", "mV", kind="ceiling", allow=(0.2, "rel"), source="pop")
_m("5.3-unmute", "Un-mute delay after +5V is up", "s", allow=(0.10, "rel"), source="pop")
_m("5.3-pull-mute", "Mute after +5V falls below 3.89 V", "ms", allow=(0.25, "rel"), source="pop")
_m("5.3-hp-mute", "Line mute closes after headphone insertion", "ms", allow=(0.25, "rel"), source="pop")
_m("5.3-hp-unmute", "Line mute opens after headphone removal", "ms", allow=(0.15, "rel"), source="pop")
_m("3.5-fall", "Supervisor mute threshold at the connector (falling, 32 Ω tone)", "V", allow=(0.03, "abs"), source="pop + supply")
_m("3.5-rise", "Supervisor un-mute threshold at the connector (rising)", "V", allow=(0.03, "abs"), source="pop + supply")
_m("2.2-peak", "Start-up input current peak, 5.0 V", "mA", allow=(0.10, "rel"), source="supply (behavioural converter)")
_m("2.2-rails", "Rails within 2 % after plug-in", "s", allow=(0.15, "rel"), source="supply")
_m("2.2-idle", "Idle input current after start-up, 5.0 V", "mA", allow=(0.05, "rel"), source="supply")
_m("3.1-8V2", "+8V2 rail at idle", "V", allow=(0.05, "abs"), source="supply")
_m("3.1-7V8N", "−7V8 rail at idle", "V", allow=(0.05, "abs"), source="supply")
_m("5.4-idle", "Idle current, no headphones", "mA", allow=(0.05, "rel"), source="supply")
_m("5.4-idle-power", "Idle power at 5.0 V", "W", allow=(0.05, "rel"), source="supply")
_m("5.4-low32", "Current, LOW, 32 Ω, digital full scale, 4.5 V", "mA", allow=(0.05, "rel"), source="supply")
_m("5.4-high150", "Current, HIGH, 150 Ω, digital full scale, 4.5 V", "mA", allow=(0.05, "rel"), source="supply")
_m("5.4-high300clip", "Current, HIGH, 300 Ω, hard clipping, 4.5 V", "mA", allow=(0.05, "rel"), source="supply")
_m("5.4-high150clip", "Current, HIGH, 150 Ω, hard clipping, 4.5 V", "mA", allow=(0.05, "rel"), source="supply")
for tid, q, unit in (("gain-line", "Gain bass input -> line out at 1 kHz", "dB"),
                     ("out-noise", "Line-out noise behind the EIN figure", "dBu"),
                     ("clip-1pct", "Line out level at THD 1 %", "dBu"),
                     ("thd@+4dBu", "Model THD at +4 dBu line out", "%"),
                     ("pop-line-muted", "Line out while muted", "mV"),
                     ("vth-fall-node", "Supervisor threshold falling at the +5V node", "V"),
                     ("vth-rise-node", "Supervisor threshold rising at the +5V node", "V"),
                     ("rpath", "VBUS path resistance drawn for this unit", "Ω")):
    _m(tid, q, unit, kind="info", source="intermediate")


def meta(tid: str) -> dict:
    return M.get(tid, {"quantity": tid, "unit": "", "kind": "info", "allow": 0.0, "allow_type": "abs", "source": ""})


def allowance(tid: str, value: float) -> float:
    m = meta(tid)
    return m["allow"] * abs(value) if m["allow_type"] == "rel" else m["allow"]
