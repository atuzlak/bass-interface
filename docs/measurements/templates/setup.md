# bass-(inter)face · prototype v1 — measurement set-up sheet

Fill in one copy per device and measuring session (`new_device.py` puts a copy into every device folder). Every device that goes into a comparison must be measured with the **same** set-up; copy the machine-readable part into `device.toml` → `[setup]`, which `compare_devices.py` checks field by field.

| | |
|---|---|
| Device / model | |
| Unit / serial | |
| Firmware / driver of the device | |
| Date, place | |
| Operator | |
| Room temperature | °C |
| Session notes | |

## 1. Equipment

| Role | Make / model | Serial / ID | Firmware, driver or software version | Calibration / last check |
|---|---|---|---|---|
| Reference interface (measures and generates; better than the device under test) | | | | |
| Computer + OS running REW / RMAA | | | | – |
| REW (Room EQ Wizard) | – | – | V | – |
| RMAA (RightMark Audio Analyzer) | – | – | | – |
| True-RMS multimeter | | | | |
| USB power meter (inline USB-C) | | | | |
| Bench supply (with USB-A breakout) | | | | |
| Oscilloscope + probes | | | | |
| TinySA (spectrum analyser) + near-field probe set | | | | |
| Load box: 32 Ω, 150 Ω, 300 Ω (≥ 1 W, two each), 10 kΩ, 1.2 kΩ | – | | – | values measured: 32 Ω = ……, 300 Ω = …… |
| Plugs: TS shorted, TS with 10 kΩ, 1 MΩ series box | – | | – | |
| USB cable(s) | | | – | – |
| Power source of the device (computer port / charger / power bank) | | | – | – |

## 2. Levels and calibration

| Item | Value | How |
|---|---|---|
| Reference input: dBu at 0 dBFS (`reference_dbu_at_0dbfs`) | dBu | README step 3: 1 kHz sine, multimeter (true RMS) vs. REW level reading |
| Reference output: dBu at 0 dBFS of the generator | dBu | same, at the reference output |
| Reference loopback (own output → own input): THD+N at the test level | % | must be ≥ 10 dB better than the target being measured |
| Reference loopback: noise, input shorted, 20 Hz – 20 kHz | dBu | must be ≥ 10 dB below the expected device noise |
| Standard test level at the line output (`test_level_dbu`) | +4 dBu | |
| Instrument-input test level for gain / FR sweeps | dBu | |
| Device gain setting(s) used (Gain knob, pad, HP gain switch) | | |
| Device Volume / Mix settings | | e.g. Volume max, Mix at BASS |
| Headphone test level (into 32 Ω / 300 Ω) | V RMS | |
| Divider used before the reference input (high-level headphone tests only; not for A17 / N5) | ratio | measured; enter as `[params.path_gain_db]` in `device.toml` |

## 3. Signal settings

| Item | Value |
|---|---|
| Sample rate (`sample_rate_hz`) / bit depth (`bit_depth`) | 48 000 Hz / 24 bit |
| REW sweep: range, length, level, timing reference | 2 Hz – 24 kHz, 256k, …… dBFS |
| REW RTA: FFT length (`fft_length`), window, averages (`averages`), "FFT-friendly" generator frequencies | 65 536, Blackman-Harris 7, 16, on |
| REW distortion: harmonics up to, THD+N band | H9, 20 Hz – 20 kHz |
| RMAA: test mode, sample rate, level calibration (−1 dBFS playback / record) | |
| Weighting | unweighted unless stated (A-weighted values marked "(A)") |

## 4. Wiring and cables

| Connection | Cable type | Length | Notes (shielding, adapters, ground lift) |
|---|---|---|---|
| Reference output → device instrument input | | m | |
| Device line out L / R → reference input | | m | |
| Device headphone out → load box → (divider) → reference input | | m | |
| Device XLR DI → reference input / 1.2 kΩ load | | m | |
| USB: device → computer / supply (through the USB power meter) | | m | |
| Grounding: which items share mains earth | | – | |

## 5. Photo

Take one photo of the whole set-up (cables visible) and one of the device's control settings. Save them next to this sheet as `setup_1.jpg`, `setup_2.jpg`.

![Set-up](setup_1.jpg)

![Control settings](setup_2.jpg)

## 6. Deviations from the standard set-up

List anything that differs from the README workflow (other loads, other levels, missing equipment) and which results it affects.

| Deviation | Affected tests |
|---|---|
| | |
