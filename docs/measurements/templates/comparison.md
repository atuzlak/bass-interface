# bass-(inter)face · prototype v1 — device comparison

Template. `tools/compare_devices.py` fills it from the device folders; it can also be filled in by hand. Generated from `tools/compare_metrics.csv` by `tools/make_templates.py` — do not edit by hand.

Rules: every measured device goes through the same set-up (`setup.md`: same reference interface, same levels, same loads, same cables, same REW / RMAA settings). Values from external sources such as audiosciencereview.com go into a device marked `source = "external"`: they are orientation only and are never marked best.

## Devices

| Column | Device / model / firmware | Role | Source (measured / external) | Price CHF | Date |
|---|---|---|---|---|---|
| bass-(inter)face · prototype v1 · unit 01 | | | | | |
| Device B | | | | | |
| Device C | | | | | |
| Device D | | | | | |

## Set-up check

| Field | bass-(inter)face · prototype v1 · unit 01 | Device B | Device C | Device D |
|---|---|---|---|---|
| reference_interface | | | | |
| reference_dbu_at_0dbfs | | | | |
| rew_version | | | | |
| rmaa_version | | | | |
| sample_rate_hz | | | | |
| bit_depth | | | | |
| test_level_dbu | | | | |
| line_load_ohm | | | | |
| hp_loads_ohm | | | | |
| fft_length | | | | |
| averages | | | | |

## Metrics

| Metric | Unit | Better | bass-(inter)face · prototype v1 · unit 01 | Device B | Device C | Device D |
|---|---|---|---|---|---|---|
| Street price | CHF | lower | | | | |
| Instrument input impedance, 1 kHz | MΩ | higher | | | | |
| Maximum gain (instrument input) | dB | higher | | | | |
| Maximum input level before clipping (gain minimum) | dBu | higher | | | | |
| EIN, input shorted, gain max, 20 Hz – 20 kHz unweighted | dBu | lower | | | | |
| Monitor / line out, 10 Hz re 1 kHz | dB | higher | | | | |
| Monitor / line out, 30 Hz re 1 kHz | dB | higher | | | | |
| THD+N instrument in → monitor out, 1 kHz, +4 dBu | % | lower | | | | |
| Monitor / line-out noise, gain minimum, input shorted | dBu | lower | | | | |
| Recording dynamic range, instrument input | dB(A) | higher | | | | |
| Recording THD+N, −1 dBFS | dB | lower | | | | |
| Headphone power, 32 Ω, THD ≤ 1 % | mW | higher | | | | |
| Headphone power, 300 Ω, THD ≤ 1 % | mW | higher | | | | |
| Headphone noise, 20 Hz – 20 kHz | µV | lower | | | | |
| Idle power from USB | W | lower | | | | |
| Round-trip latency, 48 kHz, smallest stable buffer | ms | lower | | | | |
| Zero-latency analog monitoring without a computer |  |  | | | | |
| Runs from a power bank for 1 h without switch-off |  |  | | | | |
| RMAA loopback: frequency response deviation | dB | lower | | | | |
| RMAA loopback: noise level | dB(A) | lower | | | | |
| RMAA loopback: dynamic range | dB(A) | higher | | | | |
| RMAA loopback: THD | % | lower | | | | |
| RMAA loopback: THD + noise | dB(A) | lower | | | | |
| RMAA loopback: IMD + noise | % | lower | | | | |
| RMAA loopback: stereo crosstalk | dB | lower | | | | |

Source of each metric (`tools/compare_metrics.csv`): a target ID of `results.md`, `F.<name>` = a fact typed into the device's `manual.csv`, `RMAA.<key>` = the device's RMAA loopback report.

| Metric | Source |
|---|---|
| Street price | `F.price_chf` |
| Instrument input impedance, 1 kHz | `A1-1kHz` |
| Maximum gain (instrument input) | `A2-max` |
| Maximum input level before clipping (gain minimum) | `F.max_input_dbu` |
| EIN, input shorted, gain max, 20 Hz – 20 kHz unweighted | `A4` |
| Monitor / line out, 10 Hz re 1 kHz | `A7-10Hz` |
| Monitor / line out, 30 Hz re 1 kHz | `A7-30Hz` |
| THD+N instrument in → monitor out, 1 kHz, +4 dBu | `A10-1kHz` |
| Monitor / line-out noise, gain minimum, input shorted | `A12-noise` |
| Recording dynamic range, instrument input | `A13-DR` |
| Recording THD+N, −1 dBFS | `A13-THDN` |
| Headphone power, 32 Ω, THD ≤ 1 % | `A16-32` |
| Headphone power, 300 Ω, THD ≤ 1 % | `A16-300` |
| Headphone noise, 20 Hz – 20 kHz | `A17` |
| Idle power from USB | `5.4-idle-power` |
| Round-trip latency, 48 kHz, smallest stable buffer | `F.roundtrip_ms` |
| Zero-latency analog monitoring without a computer | `F.direct_monitor` |
| Runs from a power bank for 1 h without switch-off | `5.4-powerbank` |
| RMAA loopback: frequency response deviation | `RMAA.fr_dev_db` |
| RMAA loopback: noise level | `RMAA.noise_dba` |
| RMAA loopback: dynamic range | `RMAA.dynamic_range_dba` |
| RMAA loopback: THD | `RMAA.thd_pct` |
| RMAA loopback: THD + noise | `RMAA.thdn_dba` |
| RMAA loopback: IMD + noise | `RMAA.imdn_pct` |
| RMAA loopback: stereo crosstalk | `RMAA.crosstalk_db` |
