# bass-(inter)face · prototype v1 — measurement results, unit __

Template. `tools/unit_report.py` writes a filled-in copy into the unit's folder; you can also print this page and fill it in by hand at the bench. Generated from `tools/targets.csv` by `tools/make_templates.py` — do not edit by hand.

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 |
| Unit / serial | |
| Firmware | |
| Date | |
| Operator | |
| Set-up sheet | setup.md |
| Targets | `docs/10_test_plan.md` |

## Summary

| PASS | FAIL | OPEN | RECORDED | CHECK | Total |
|---:|---:|---:|---:|---:|---:|
| | | | | | 163 |

## §1.1 Visual check before power

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 1.1 ¹ | Visual check of the 35 rule-set placements | loupe, unpowered | all 35 orientations correct; no bridges on U604, U603, U601, U602, U704 |  |  |  |  |

## §1.2 Resistance checks, unpowered

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 1.2 ¹ | Rail and output resistances to GND | unpowered, both polarities, value after ~3 s | no reading below 10 Ω; boards agree within ~20 %; HP_L / HP_R / IN_SN written down |  | Ω |  |  |

## §1.3 Front panel

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 1.3 ¹ | Front panel toggles and LEDs | panel plugged on, M diode test | PAD_SW and HPG_SW as in the table; every LED glows in its window |  |  |  |  |

## §2 First power-up, current limited

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 2.1 ¹ | First power-up at 100 mA limit | PS 5.0 V, limit 100 mA | no short (VBUS not below 1 V at the limit); nothing warm within 10 s |  |  |  |  |
| 2.2-peak ¹ | Start-up input current peak | PS 5.0 V, limit 450 mA | ≤ 500 mA (sim 371 mA) |  | mA |  |  |
| 2.2-rails ¹ | Rails settled within 2 % | PS 5.0 V | ≤ 1.0 s |  | s |  |  |
| 2.2-idle ¹ | Idle input current after start-up | PS 5.0 V, nothing plugged | ≤ 380 mA (typ. 243 mA) |  | mA |  |  |
| 2.3-peak ¹ | Inrush peak during the soft-switch ramp | 0.1 Ω shunt in VBUS, single shot | ≤ 100 mA |  | mA |  |  |
| 2.3-charge ¹ | Charge above 100 mA in the first 400 ms | same capture | ≤ 50 µC |  | µC |  |  |
| 2.4 ¹ | Boost converter stability | PS 5.0 V, scope on VRAW+ | stable, no low-frequency bursts, no restarts; L701 not hot |  |  |  |  |

## §3.1 DC rail voltages

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 3.1-5VA ¹ | +5VA (TP705) | 5.0 V in, idle | 4.90 … 5.10 V |  | V |  |  |
| 3.1-5V ¹ | +5V (TP708) | 5.0 V in, idle | 4.85 … 5.00 V |  | V |  |  |
| 3.1-VRAWP ¹ | VRAW+ (TP701) | 5.0 V in, idle | 8.83 … 9.27 V |  | V |  |  |
| 3.1-VRAWN ¹ | VRAW− (TP702) | 5.0 V in, idle | −8.90 … −8.25 V |  | V |  |  |
| 3.1-8V2 ¹ | +8V2 (TP703) | 5.0 V in, idle | 8.1 … 8.4 V |  | V |  |  |
| 3.1-7V8N ¹ | −7V8 (TP704) | 5.0 V in, idle | −8.0 … −7.7 V |  | V |  |  |
| 3.1-3V3 ¹ | +3V3 (TP706) | 5.0 V in, idle | 3.23 … 3.37 V |  | V |  |  |
| 3.1-3V3A ¹ | +3V3A (TP707) | 5.0 V in, idle | 3.23 … 3.37 V |  | V |  |  |
| 3.1-1V1 ¹ | +1V1 RP2040 core (C641) | 5.0 V in, idle | 1.05 … 1.15 V |  | V |  |  |
| 3.1-8V2-4V5 ¹ | +8V2 at low input | 4.5 V in, LOW, 32 Ω, digital full scale | ≥ 7.9 V |  | V |  |  |
| 3.1-7V8N-4V5 ¹ | −7V8 at low input | 4.5 V in, LOW, 32 Ω, digital full scale | ≤ −7.4 V |  | V |  |  |

## §3.2 Supply ripple at the pins

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 3.2-U101 | Ripple at U101 pin 4 (+8V2) | idle and LOW 32 Ω full scale, 20 MHz BW | ≤ 2 mV pp; no audio-band component |  | mV pp |  |  |
| 3.2-U601 | Ripple at U601 pin 3 (+5VA) | idle and LOW 32 Ω full scale, 20 MHz BW | ≤ 2 mV pp |  | mV pp |  |  |
| 3.2-U702 | Ripple at U702 pin 3 (+3V3 regulator input) | idle and LOW 32 Ω full scale, 20 MHz BW | ≤ 30 mV pp |  | mV pp |  |  |
| 3.2-U703 | Ripple at U703 pin 3 (+3V3A regulator input) | idle and LOW 32 Ω full scale, 20 MHz BW | ≤ 10 mV pp |  | mV pp |  |  |
| 3.2-VRAW | Ripple at VRAW+ / VRAW− (TP701 / TP702) | idle and LOW 32 Ω full scale, 20 MHz BW | ≤ 10 mV pp |  | mV pp |  |  |

## §3.3 +1V1 and repeated cold starts

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 3.3-1V1 | +1V1 ripple at C641 / C642 / C643 | USB audio streaming 4 in / 2 out | ≤ 30 mV pp |  | mV pp |  |  |
| 3.3-cold | Cold starts that enumerate as the audio device | off ≥ 5 s, on, wait 3 s, lsusb | 100 of 100 (20 of 20 by hand) |  | % |  |  |

## §3.4 Clocks and sample rate

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 3.4-MCLK | MCLK duty cycle (12.288 MHz) | R623 / U601 pin 6 | 12.288 MHz, duty 45 … 55 % |  | % |  |  |
| 3.4-BCK | BCK frequency | R624 | 3.072 MHz |  | MHz |  |  |
| 3.4-LRCK ¹ | LRCK frequency | R625 | 48 000 Hz ± 100 ppm |  | Hz |  |  |
| 3.4-XSMT | DAC_XSMT level | R616 / R617 | 0 V without playback stream, ≈ 3.2 V while playing |  |  |  |  |

## §3.5 Supervisor thresholds

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 3.5-fall | Supervisor mute threshold (falling) | connector voltage, 32 Ω load, tone playing | 3.93 … 4.02 V |  | V |  |  |
| 3.5-rise | Supervisor un-mute threshold (rising) | connector voltage, after the 1 s delay | 4.18 … 4.27 V |  | V |  |  |
| 3.5-chatter | No chattering between the thresholds | 0.05 V steps | no chattering (0.25 V hysteresis) |  |  |  |  |

## §4 USB enumeration and firmware

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 4.1 ¹ | Blank board shows the RPI-RP2 drive | data cable to the computer | RPI-RP2 appears |  |  |  |  |
| 4.2 ¹ | Enumeration after flashing | lsusb | "bass-(inter)face prototype v1", 1209:0001, UAC2, 2 out / 4 in, 24 bit, 48 kHz |  |  |  |  |
| 4.3 ¹ | UART start-up log | 115 200 Bd, TP606 | firmware 2.0.0, clocks 12.288 / 3.072 MHz / 48 kHz, usb: configured; no i2s: error |  |  |  |  |
| 4.4 | Hub, USB 3 port, bus reset during playback | each operating system | works in all three cases |  |  |  |  |
| 4.5 | USB serial number differs between two units | lsusb -v | different |  |  |  |  |
| 4.6 | DFU update with the case closed | dfu-util -e then UF2 | audio device returns; on each OS |  |  |  |  |

## §5.1 Analog and audio performance

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| A1-100Hz | Input impedance at 100 Hz | 1 MΩ series resistor method | ≥ 2 MΩ (design 2.3 MΩ ∥ 110 pF) |  | MΩ |  |  |
| A1-1kHz | Input impedance at 1 kHz | 1 MΩ series resistor method | ≥ 1 MΩ |  | MΩ |  |  |
| A2-min ¹ | Gain at the 0 dB end | ch1 − ch2 − 5.0 dB | −0.1 … +0.2 dB |  | dB |  |  |
| A2-max ¹ | Maximum gain | ch1 − ch2 − 5.0 dB | 39.5 … 41 dB |  | dB |  |  |
| A2-half | Gain at 50 % rotation | ch1 − ch2 − 5.0 dB | 20 … 30 dB |  | dB |  |  |
| A3 | Pad attenuation | ch1 pad on − pad off | −10.5 … −9.0 dB (design −9.7) |  | dB |  |  |
| A4 ¹ | EIN, input shorted, Gain max | 20 Hz – 20 kHz unweighted, line out noise − gain | ≤ −115 dBu (design −116.6) |  | dBu |  |  |
| A5 | EIN, 10 kΩ source, Gain max | 20 Hz – 20 kHz unweighted, line out noise − gain | ≤ −109.6 dBu |  | dBu |  |  |
| A6 | Headroom above ADC full scale | Gain 0 dB, 1 kHz (repeat 31 Hz, 4.5 V) | ≥ 4.9 dB |  | dB |  |  |
| A6-swing | Clean swing at the buffer | Gain 0 dB, 4.5 V supply | ≥ 5.85 V peak (+14.6 dBu) |  | V peak |  |  |
| A7-10Hz | Frequency response, line out, 10 Hz re 1 kHz | sweep into bass input, Gain 0 and max | ≥ −1 dB |  | dB |  |  |
| A7-30Hz | Frequency response, line out, 30 Hz re 1 kHz | sweep into bass input, Gain 0 and max | ≥ −0.25 dB |  | dB |  |  |
| A7-20kHz | Frequency response, line out, 20 kHz re 1 kHz | sweep into bass input, Gain max | ≥ −0.5 dB |  | dB |  |  |
| A8-10Hz | Frequency response, headphones, 10 Hz re 1 kHz | 32 Ω LOW and 300 Ω HIGH | ≥ −1 dB |  | dB |  |  |
| A8-30Hz | Frequency response, headphones, 30 Hz re 1 kHz | 32 Ω LOW and 300 Ω HIGH | ≥ −0.25 dB |  | dB |  |  |
| A8-20kHz | Frequency response, headphones, 20 kHz re 1 kHz | 32 Ω LOW and 300 Ω HIGH | ≥ −0.2 dB |  | dB |  |  |
| A8-peak | Headphone response peaking above the 1 kHz level | with 2.2 nF of cable, 20 Hz – 24 kHz | ≤ 1 dB |  | dB |  |  |
| A9-ch1 | Frequency response, recording ch1, 10 Hz re 1 kHz | sweep into bass input | ≥ −1 dB |  | dB |  |  |
| A9-ch2 | Frequency response, recording ch2, 10 Hz re 1 kHz | sweep into bass input | ≥ −1 dB |  | dB |  |  |
| A10-1kHz | THD+N, analog monitor path, 1 kHz | +4 dBu at line out, Gain 0 and +20 dB | ≤ 0.01 % |  | % |  |  |
| A10-31Hz | THD+N, analog monitor path, 31 Hz | +4 dBu at line out, Gain 0 and +20 dB | ≤ 0.03 % |  | % |  |  |
| A11-line | THD at 31 Hz, line out, full level | 4 V RMS at line out | ≤ 0.03 % |  | % |  |  |
| A11-ch1 | THD at 31 Hz, recording ch1 | −1 dBFS | ≤ −85 dB |  | dB |  |  |
| A12-noise | Line-out noise, analog path | Gain 0, input shorted, 20 Hz – 20 kHz unweighted | ≤ −100 dBu |  | dBu |  |  |
| A12-maxout | Maximum clean line output (for A12-DR) | THD+N 0.1 %, 1 kHz | ≥ +14.6 dBu |  | dBu |  |  |
| A12-DR | Dynamic range, analog path | max clean output (≥ +14.6 dBu) − noise | ≥ 110 dB |  | dB |  |  |
| A13-DR | Dynamic range, recording ch1 (PCM1808) | −60 dBFS method (or RMAA) | ≥ 95 dB(A) |  | dB(A) |  |  |
| A13-THDN | THD+N, recording ch1 | −1 dBFS 1 kHz, REW spectrum (RMAA value is A-weighted: fallback only) | ≤ −85 dB |  | dB |  |  |
| A14-THDN | THD+N, playback path to line out | −1 dBFS digital 1 kHz | ≤ 0.01 % |  | % |  |  |
| A14-noise | Line-out noise, digital silence | 20 Hz – 20 kHz unweighted | ≤ −95 dBu |  | dBu |  |  |
| A15-HIGH | Headphone gain, HIGH | into 300 Ω | +1.5 … +2.3 dB |  | dB |  |  |
| A15-LOW | Headphone gain, LOW | into 300 Ω | −10.8 … −9.8 dB |  | dB |  |  |
| A15-300HIGH ¹ | Headphone level, 300 Ω, HIGH | digital full scale, Mix at USB, Volume max | 2.5 … 2.7 V RMS |  | V RMS |  |  |
| A15-32LOW ¹ | Headphone level, 32 Ω, LOW | digital full scale, Mix at USB, Volume max | 0.5 … 0.6 V RMS |  | V RMS |  |  |
| A15-THD31 | Headphone THD at 31 Hz, digital full scale | 32 Ω LOW and 300 Ω HIGH | ≤ 0.1 % |  | % |  |  |
| A16-32 | Headphone output power, 32 Ω | both channels driven, THD ≤ 1 % at 31 Hz and 1 kHz | ≥ 30 mW per ear (design 44) |  | mW |  |  |
| A16-300 | Headphone output power, 300 Ω | both channels driven, THD ≤ 1 % at 31 Hz and 1 kHz | ≥ 30 mW per ear (design 42) |  | mW |  |  |
| A16-150 | Headphone output power, 150 Ω, HIGH | both channels driven, THD ≤ 1 % | record (design 55 mW) |  | mW |  |  |
| A17 | Headphone noise, LOW | input shorted, Volume max, 32 Ω, 20 Hz – 20 kHz | ≤ 5 µV |  | µV |  |  |
| A18-HP | DC offset at the headphone jack (magnitude) | M on 200 mV | ≤ 25 mV (typ. ≤ 4 mV) |  | mV |  |  |
| A18-step | Offset step when HIGH / LOW is switched | M on 200 mV | ≤ 0.5 mV |  | mV |  |  |
| A18-line | DC offset at the line outputs (magnitude) | M on 200 mV | ≤ 10 mV |  | mV |  |  |
| A19 | Line output level into 10 kΩ | open circuit vs 10 kΩ | −0.8 … 0 dB (design −0.57) |  | dB |  |  |
| A20-level | DI output level re buffer | XLR into 1.2 kΩ | −22 … −19.5 dB (design −20.8) |  | dB |  |  |
| A20-Zout | DI source impedance per leg | 1.2 kΩ load vs open | 120 … 220 Ω |  | Ω |  |  |
| A20-30Hz | DI frequency response, 30 Hz re 1 kHz | into 1.2 kΩ | ≥ −0.5 dB |  | dB |  |  |
| A21 | DI with 48 V phantom power | highest input level, with and without phantom | THD recorded both ways; clamp reservoir halves share 48 V within ± 5 V |  |  |  |  |
| A22 | Mono centring, L vs R | 1 kHz at headphones and line outputs | \|L − R\| ≤ 0.5 dB |  | dB |  |  |
| A23-USB | Mix leakage, Mix fully at USB | 31 Hz into the bass input | ≤ −55 dB (design −63.5) |  | dB |  |  |
| A23-DACoff | Mix leakage, DAC stopped | computer end of Mix | ≤ −20 dB (design −20.9) |  | dB |  |  |
| A24 ¹ | Line mute by the headphone jack | 1 kHz, headphone plug inserted | ≥ 70 dB attenuation |  | dB |  |  |
| A25-36 | Meter LED 1 threshold | steady 100 Hz, level on ch1 | −36.8 … −35.4 dBFS |  | dBFS |  |  |
| A25-24 | Meter LED 2 threshold | steady 100 Hz, level on ch1 | −24.6 … −23.4 dBFS |  | dBFS |  |  |
| A25-12 | Meter LED 3 threshold | steady 100 Hz, level on ch1 | −12.6 … −11.6 dBFS |  | dBFS |  |  |
| A25-6 | Meter LED 4 (amber) threshold | steady 100 Hz, level on ch1 | −6.6 … −5.6 dBFS |  | dBFS |  |  |
| A25-1 | Meter LED 5 (clip) threshold | steady 100 Hz, level on ch1 | −1.3 … −0.7 dBFS |  | dBFS |  |  |
| A25-hold | Clip LED hold time | tone burst | 0.5 … 1.0 s |  | s |  |  |
| A25-release | Meter release time | tone burst | 0.2 … 0.5 s |  | s |  |  |
| A25-slap | Single 0.25 ms half-sine slap peak shown | capture error | −1 … +0.5 dB |  | dB |  |  |
| A26 | Loopback channels 3 / 4 | tone + bass, Mix at centre | what is heard is recorded; DAC full scale reads −0.96 dBFS on ch3 / 4 |  | dBFS |  |  |

## §5.2 Noise, idle tones and crosstalk

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| N1-spur | Idle tones on ch1 / ch2 | input shorted, 64 k FFT, with and without a −1 dBFS playback tone | no spur above −110 dBFS |  | dBFS |  |  |
| N1-floor | Noise floor change ch1 / ch2 when the other converter carries a tone | 64 k FFT | < 1 dB |  | dB |  |  |
| N2 | Meter-into-monitor crosstalk | Mix at USB, Volume max, 31 Hz cycling all LEDs | no LED-switching artefacts above −100 dBu beyond the tone leakage |  | dBu |  |  |
| N3 | ADC clock jitter: floor rise with a −1 dBFS 10 kHz tone | ch1, 20 Hz – 5 kHz | < 3 dB |  | dB |  |  |
| N4 | DAC-side spurs at the line output | digital silence and −1 dBFS 10 kHz | no 1 kHz or 48 kHz-related tone above −100 dBu (stimulus and its harmonics excluded) |  | dBu |  |  |
| N5 | USB whine and switching tones | line out and 32 Ω LOW, Volume max, input shorted, streaming | no spur above −105 dBu; nothing audible |  | dBu |  |  |
| N6 | Ground loop hum | earthed PC and earthed monitors on TS cables | hum below −90 dBu (or set-up documented) |  | dBu |  |  |
| N7 | DI ground lift | DI into a mixer that also sees the PC ground | GND / LIFT quiet or LIFT removes the hum |  |  |  |  |

## §5.3 Muting and pops

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 5.3-plugin-hp ¹ | Pop at USB plug-in, headphones | 32 Ω | ≤ 30 mV |  | mV |  |  |
| 5.3-plugin-line ¹ | Pop at USB plug-in, line out | 10 kΩ | ≤ 30 mV |  | mV |  |  |
| 5.3-unmute ¹ | Un-mute delay after +5V is up | scope single shot | 0.7 … 1.5 s |  | s |  |  |
| 5.3-pull-mute | Mute after +5V falls below 3.9 V | USB pulled | ≤ 1 ms |  | ms |  |  |
| 5.3-pull-hp | Pop at USB pull, headphones | 32 Ω | ≤ 30 mV |  | mV |  |  |
| 5.3-pull-line | Pop at USB pull, line out | 10 kΩ | ≤ 0.3 mV |  | mV |  |  |
| 5.3-hp-mute ¹ | Line mute closes after headphone insertion | scope single shot | ≤ 5 ms |  | ms |  |  |
| 5.3-hp-unmute ¹ | Line mute opens after headphone removal | scope single shot | 20 … 200 ms |  | ms |  |  |
| 5.3-bass | Bass plug in / out | listen and scope | no thump |  |  |  |  |
| 5.3-stream | Playback stream open / close | Mix at centre, bass playing | no click; bass level step ≤ 0.5 dB |  | dB |  |  |
| 5.3-dfu | DFU detach, watchdog reset, suspend / resume | during playback | no click; DAC_XSMT low before the clocks stop |  |  |  |  |
| 5.3-supervisor | Supervisor mute during playback | PS ramp below 3.9 V | no click |  |  |  |  |

## §5.4 USB current and power

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 5.4-idle ¹ | Idle current, no headphones | 4.5 V and 5.0 V at the connector | ≤ 382 mA (typ. 243 mA) |  | mA |  |  |
| 5.4-idle-power ¹ | Idle power | 5.0 V at the connector | record (design 1.21 W) |  | W |  |  |
| 5.4-low32 | Current, LOW, 32 Ω, digital full scale | 4.5 V | ≤ 500 mA |  | mA |  |  |
| 5.4-high150 | Current, HIGH, 150 Ω, digital full scale | 4.5 V | ≤ 500 mA |  | mA |  |  |
| 5.4-high300clip | Current, HIGH, 300 Ω, hard clipping | 4.5 V | ≤ 500 mA |  | mA |  |  |
| 5.4-high150clip | Current, HIGH, 150 Ω, hard clipping | 4.5 V | record (known up to 536 mA worst case; S1) |  | mA |  |  |
| 5.4-pad | Extra current, pad on, input at the buffer limit | 4.5 V | record (≈ +13 mA) |  | mA |  |  |
| 5.4-short-temp | Temperature, both HP outputs shorted, 10 min | 2 A charger, NJM4556AD and 100 Ω resistors | ≤ 85 °C; no damage |  | °C |  |  |
| 5.4-box-temp | Box surface temperature | same test at ~25 °C room | ≤ 43 °C |  | °C |  |  |
| 5.4-suspend | USB suspend current | computer asleep | record (≈ 0.24 A; known deviation) |  | mA |  |  |
| 5.4-powerbank | Power banks, 1 hour idle | two common banks | bank does not switch off |  |  |  |  |
| 5.4-standalone | Standalone, charger only | bass into headphones and line | bass audible; DAC_XSMT 0 V |  |  |  |  |

## §6.1 Joints over the slot ledge

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 6.1 ¹ | Six joints over the slot ledge | before boxing, closed box, plugs pressed, after final screws | every reading within 10 % of the first; none below 1 Ω |  |  |  |  |

## §6.2 Bonding and shield

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 6.2-panels ¹ | Bonding front screw – profile – rear screw | M 200 Ω | < 1 Ω |  | Ω |  |  |
| 6.2-sleeves ¹ | Jack sleeves and USB-C shell to the box | M 200 Ω | < 1 Ω each |  | Ω |  |  |
| 6.2-xlr ¹ | XLR pin 1 to box | GND / LIFT switch | < 1 Ω at GND; open at LIFT |  |  |  |  |

## §6.3 Mechanics and handling

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 6.3-J902 ¹ | J902 socket fit | before soldering | socket entered the 0.70 mm holes (or reamed) |  |  |  |  |
| 6.3-seat ¹ | Board seat | assembly guide §7.3 | panel flush; paper slides above and below the board |  |  |  |  |
| 6.3-usbc ¹ | USB-C plug latching through the slot | five different cables | all latch and hold a light pull |  |  |  |  |
| 6.3-jacks ¹ | Bass cable retention and tipping | cable pulled down | holds firmly; unit does not tip |  |  |  |  |
| 6.3-knobs ¹ | Knobs | turning | turn freely; no rubbing |  |  |  |  |
| 6.3-leds ¹ | LED visibility | daylight at a desk | all six clearly visible |  |  |  |  |
| 6.3-toggles ¹ | Toggle orientation | lever up | up = −10 dB / HIGH as printed |  |  |  |  |
| 6.3-edges ¹ | Edges | hand check | no sharp panel edge or profile burr |  |  |  |  |
| 6.3-feet ¹ | Feet | cable pulled sideways | box does not slide |  |  |  |  |

## §7 Firmware first-unit checks

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| FW1 | ADC noise with a 10 kHz tone (= N3) | ch1 | floor rise < 3 dB |  | dB |  |  |
| FW2 | MCLK / BCK / LRCK (§3.4) | scope | frequencies correct, duty 45 – 55 % |  |  |  |  |
| FW3 | Playback feedback format per host | 10 min playback | wMaxPacketSize 3 on macOS, 4 on Linux / Windows; no clicks |  |  |  |  |
| FW4 | 4-channel capture accepted by class drivers | Windows and macOS | device without warning sign |  |  |  |  |
| FW5 | PCM1808 start-up | 20 power cycles, charger and computer | no re-lock line on UART; channels aligned |  |  |  |  |
| FW6 | Clicks at stream / power events (§5.3) | scope on DAC_XSMT | none audible |  |  |  |  |
| FW7 ¹ | Boot from the Puya flash; serial numbers differ | two units | both pass |  |  |  |  |
| FW8 | 10 min record + playback per system, loop-back latency | DAW | no drop-outs; latency ≈ 4 ms in / 6.5 ms out |  | ms |  |  |
| FW9 | USB IDs | lsusb | test IDs 1209:0001 / 0002 noted; to be replaced before a unit leaves the bench |  |  |  |  |
| FW10 | X601 / R629 not fitted | visual | empty |  |  |  |  |
| FW11 | i2s.c, main.c, TinyUSB callbacks on hardware | UART log | clean log; SWD available |  |  |  |  |
| FW13 | +3V3 branch idle current with / without firmware | blank vs running flash | record (budget 38 mA typ.) |  | mA |  |  |
| FW14 | DFU on each OS (§4 step 6) | case closed | update works |  |  |  |  |
| FW15 | UART statistics during 10 min playback + recording | UART | restart / resync / short / stall = 0; loop max < 1500 µs, never > 3000 µs |  |  |  |  |
| FW16 | Sleep / wake the computer during playback | listen at the monitor output | streams resume; no click beyond the soft XSMT edges |  |  |  |  |
| FO-8 | Channel naming in the DAW | DAW input list | ch1 Bass, ch2 Bass pre-gain, ch3 / 4 loopback |  |  |  |  |

## §8 EMC pre-compliance

| ID | Quantity | Condition | Target | Measured | Unit | PASS / FAIL | Notes |
|---|---|---|---|---|---|---|---|
| 8-EMC | EMC pre-compliance | docs/12_compliance.md §5 | done and passed with margin before any hand-over |  |  |  |  |

¹ also on units 2–5 (short plan, test plan §9.2); all other rows on unit 1 and on any unit that fails a ¹ row.
