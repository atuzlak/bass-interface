# bass-(inter)face · prototype v1 — Bring-up and test plan

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) |
| Document | `docs/10_test_plan.md` [SPEC deliverable 10] |
| Phase / date | docs · 2026-11-23 |
| Limits from | `SPEC.md` (requirement numbers in brackets), `sim/limits.json` (deck and key in `code`), `docs/04_schematic_notes.md` (design values), the converter data sheets (marked **DS**), and targets set here where nothing else exists (marked **TP**) |
| Order | §1 before power → §2 first power-up → §3 rails → §4 USB and firmware → §5 analog performance → §6 box and mechanics → §7 firmware first-unit checks → §8 EMC pre-compliance (`docs/12_compliance.md`) → §9 record |

**Nothing has been measured yet: there is no hardware.** Every figure below is a design or simulation value that the first unit has to confirm. Run §1–§4 on the open board with the front panel plugged on (assembly guide §3), the rest on the finished unit. Run the whole plan on unit 1; units 2–5 get the short plan of §9.2.

## 0. Instruments (affordable)

| Code | Instrument | Typical choice |
|---|---|---|
| **M** | Multimeter, true RMS, continuity, 200 Ω range, mA range | any CHF 30–80 handheld |
| **PS** | Bench supply 0–6 V with adjustable current limit and a USB-A breakout (supply → USB-A socket → USB-A-to-C cable → unit; the unit's CC resistors need no negotiation for 5 V) | CHF 50–100 |
| **UM** | USB-C inline power meter (V, A, mAh), ≥ 3 digits on the current | CHF 15–30 |
| **SC** | Oscilloscope ≥ 50 MHz, 2 channels, 10:1 probes with a ground spring, single-shot trigger; a 0.1 Ω shunt in the VBUS lead for current | entry-level DSO |
| **AI** | Second audio interface with line inputs and outputs (≥ 105 dB dynamic range, 24 bit, 48 kHz or more) and **REW** (Room EQ Wizard, free: RTA, THD+N, sweeps, generator) on a computer; calibrate its input in dBu with M and a 1 kHz sine first | any decent 2-in / 2-out USB interface |
| **L** | Loads: 32 Ω, 150 Ω, 300 Ω (≥ 1 W, two of each for L / R), 10 kΩ, 1.2 kΩ; a stereo 6.35 mm plug wired to the loads; a TS plug shorted tip-to-sleeve (input short); a TS plug with 10 kΩ tip-to-sleeve; a 1 MΩ series resistor in a box | CHF 10 of parts |
| **C** | Computers: Linux, macOS and Windows 10 / 11 if available (each is a test case), with a DAW or Audacity | – |
| **U** | USB-UART adapter, 3.3 V, 115 200 Bd, on TP606 (TX) / TP602 (GND) | CHF 5 |
| **H** | USB hub with per-port power switching (`uhubctl`) for repeated cold starts; or plug by hand | optional |
| **T** | Contact or IR thermometer | CHF 15 |
| **CH** | USB-C charger (≥ 2 A) and one or two ordinary power banks | – |
| **NF** | Near-field probe set and a low-cost spectrum analyser (EMC, §8 / `docs/12_compliance.md` §5) | CHF 150–500 |

Test points (main board): TP701 VRAW+, TP702 VRAW−, TP703 +8V2, TP704 −7V8, TP705 +5VA, TP706 +3V3, TP707 +3V3A, TP708 +5V, TP602 / TP709 GND, TP801 PWR_BAD, TP802 RUN_N, TP803 RUN_LINE, TP804 MUTE_HP, TP805 MUTE_LINE, TP601 BOOT, TP603 RUN, TP604 / TP605 SWD, TP606 / TP607 UART TX / RX. Positions: interactive BOM `docs/assembly/bass-interface-prototype-v1-ibom.html` (search "TP").

---

## 1. Before power is applied

### 1.1 Visual check of the 35 rule-set placements (every board) — M, loupe

The rotations of these 35 placements were set by rule, not checked against a JLCPCB drawing (risk J1, `jlcpcb/order_settings.md` §8). They should have been checked in JLCPCB's placement preview before paying; check them again on the delivered boards.

| Group | Designators | Pass |
|---|---|---|
| SOIC / TSSOP | U101, U301 (OPA1679, SOIC-14), U201 (TL072, SOIC-8), U605 (flash, SOIC-8), U601, U602 (PCM1808, TSSOP-14) | pin-1 dot / bevel at the silkscreen pin-1 mark (a wrong rule shows as 180°) |
| SOT-89 | U705 (78L05, UTC 78L05G-AB3-R) | tab on the wide pad, three leads on three pads |
| SOT-23 | Q401–Q404, Q501–Q504 (AO3400A), Q703, Q802–Q805 (SS8550), U702, U703 (XC6206), D201, D402, D404, D502, D504–D508, D601–D604 (BAV99) | three leads on three pads (a wrong rule shows as 90°: leads beside the pads) |
| Count | 2 + 1 + 1 + 2 + 1 + 8 + 5 + 2 + 13 = 35 | all pass on all five boards |

Also: no bridges on U604 (RP2040, QFN-56, 0.4 mm), U603, U601, U602, U704; X601, R629, R633 empty (their pads carry solder bumps: normal, jlcpcb review m3); the hand-soldered polarised parts (seven electrolytics, U401, the six front-panel LEDs).

### 1.2 Resistance checks, unpowered — M

Measure each rail test point to GND (TP709) in both probe polarities; capacitors make the reading drift upwards, note the value after about 3 s. **Pass: no reading below 10 Ω; the five boards agree within about 20 %** (there is no design value to compare with, so the boards are compared with each other).

| Node | Where |
|---|---|
| VBUS | USB-C receptacle VBUS pin (or the polyfuse F701 / F702 input side) |
| +5V, +3V3, +3V3A, +5VA | TP708, TP706, TP707, TP705 |
| VRAW+, VRAW−, +8V2, −7V8 | TP701, TP702, TP703, TP704 |
| +1V1 | C641 (RP2040 core) |
| `HP_L`, `HP_R` (J401 tip, ring) | headphone outputs: about 5 Ω output resistors to the amplifier; not 0 Ω |
| `IN_SN` (J101 switch contact) | open jack: input shorted by the tip-normal contact |

Write the readings of `HP_L`, `HP_R` and `IN_SN` down: they are the reference for §6.1.

### 1.3 Front panel — M

With the panel plugged on: J901 pin 1 (`PAD_SW`) to pin 2 (GND) below 1 Ω with the pad toggle up, open down; pins 4 / 5 (`HPG_SW_L/R`) to GND open with the headphone toggle up (HIGH), below 1 Ω down (LOW). LEDs: diode test from pin 8 (`+5V_L`) to pins 9–14: each LED glows faintly in the right window.

---

## 2. First power-up, current limited — PS, M, SC, UM

Unit open, nothing plugged into the audio jacks, USB from PS through the USB-A breakout and a USB-A-to-C cable (no computer yet).

| Step | Setting | Expected (design) | Pass / stop |
|---|---|---|---|
| 2.1 | PS 5.0 V, **limit 100 mA** | `+5V` ramps in about 0.2 s (soft switch Q701, `inrush.cir`); then the boost converter starts and the supply goes into current limit (the converter's start needs about 370 mA) | **Stop** if the current sits at the limit with VBUS below 1 V (short), or a part gets warm within 10 s (feel U704, L701, Q701, the regulators). Otherwise go on |
| 2.2 | limit **450 mA** | start-up peak ≤ 500 mA (`startup.cir` `iin_peak_ma` ≤ 500; sim 371 mA); rails within 2 % after ≤ 1.0 s (`t_rails_s`); then **idle 243 mA typical** at 5.0 V (1.21 W), ≤ 382 mA worst case | idle ≤ 380 mA (`startup.cir` `iin_idle_ma`); nothing warm except U401 and the 78L05 (lukewarm) |
| 2.3 | 5.0 V, limit 1 A, scope on a 0.1 Ω shunt in VBUS, single shot, plug in | inrush: peak ≤ 100 mA during the soft-switch ramp, charge above 100 mA in the first 400 ms ≤ 50 µC (`inrush.cir` `i_ramp_peak_ma`, `q_excess_uc`); then the converter start while Q701 is still ramping (open item N-4: not simulated) | no oscillation, no repeated restarts; record the waveform |
| 2.4 | 5.0 V | boost converter stable: `VRAW+` 9.05 V ± 2.4 %, ripple without low-frequency bursts (S5: slow feedback network). If it oscillates or overshoots: remove the 470 nF of the feed-forward network (start-up peak then about 0.6 A for 50 ms) | stable; L701 not hot (N-14: saturation 2.4 A against the converter's 3.2 A maximum switch limit) |

---

## 3. Rails, ripple, clocks — M, SC, UM

### 3.1 DC voltages at 5.0 V, idle (**+5VA first**)

| Rail | Test point | Pass | Source |
|---|---|---|---|
| **+5VA** (U705, UTC 78L05G-AB3-R) | TP705 | **4.90 … 5.10 V** | UTC data sheet ± 2 % (jlcpcb review §3.4) |
| +5V (behind the VBUS path) | TP708 | 4.85 … 5.0 V at idle (path 0.175 Ω) | `04` §9.5 |
| VRAW+ | TP701 | 8.83 … 9.27 V | boost 9.047 V ± 2.4 % |
| VRAW− | TP702 | −8.25 … −8.9 V | `negative_rail.cir` (−8.5 V typ., ≤ −8.25 V low) |
| +8V2 | TP703 | 8.1 … 8.4 V (typ.), never below 7.9 V | `rails.cir` `vpos_typ_v`, `vpos_low_v` |
| −7V8 | TP704 | −7.7 … −8.0 V (typ.), never above −7.4 V | `rails.cir` `vneg_typ_v`, `vneg_low_v` |
| +3V3 | TP706 | 3.23 … 3.37 V | XC6206 ± 2 % **DS** |
| +3V3A | TP707 | 3.23 … 3.37 V | XC6206 ± 2 % **DS** |
| +1V1 (RP2040 core) | C641 | 1.05 … 1.15 V | RP2040 regulator default 1.10 V **DS** |

Repeat +8V2 / −7V8 at 4.5 V input with the headphones loaded (LOW, 32 Ω, digital full scale): still ≥ 7.9 / ≤ −7.4 V (`04` §2).

### 3.2 Supply ripple at the pins (`reviews/pcb.md` N1) — SC, 20 MHz bandwidth limit, ground spring

At idle and with LOW / 32 Ω at digital full scale. Look at the 1.2 MHz switching residue and at anything in the audio band.

| Point | What | Target (TP) |
|---|---|---|
| U101 pin 4 (+8V2 at the input op-amp) | multiplier output at the furthest analog load (capacitor 6–7 mm away) | ≤ 2 mV pp, no audio-band component visible |
| U601 pin 3 (+5VA at the PCM1808 analog supply) | | ≤ 2 mV pp |
| U702 pin 3 (input of the +3V3 regulator, 17.6 mm from its nearest capacitor) | | ≤ 30 mV pp |
| U703 pin 3 (input of the +3V3A regulator behind the RC filter) | | ≤ 10 mV pp |
| VRAW+ / VRAW− (TP701 / TP702) | raw rails behind the ferrites | ≤ 10 mV pp (`negative_rail.cir` `ripple_typ_mv` ≤ 10) |

If a point fails, the remedy is a 100 nF / 1 µF 0603 soldered from the pin to the nearest ground via (hand fix) and an entry in `docs/11_risks.md`.

### 3.3 +1V1 and repeated cold starts (`reviews/pcb.md` A2-1) — SC, H

- Ripple at C641, C642, C643 while USB audio streams (4 channels in, 2 out): target ≤ 30 mV pp (TP). The routed distance from VREG_VOUT (pin 45) to C641 is 11.4 mm and from pin 23 to its capacitor 22.3 mm (the recommended hand fix before ordering moves them).
- **100 cold starts** (power off ≥ 5 s, on, wait 3 s, `lsusb -d 1209:0001`): pass = 100 of 100 enumerate as the audio device, none ends in the boot loader or with no device. With H and `uhubctl` this is a script; by hand, do 20 and note it.

### 3.4 Clocks and sample rate (FW2, N-8) — SC

| Signal | Where | Pass |
|---|---|---|
| MCLK 12.288 MHz | R623 / U601 pin 6 | 12.288 MHz, duty 45 … 55 %, clean edges |
| BCK 3.072 MHz | R624 | |
| LRCK 48.000 kHz | R625 | **48 000 Hz ± 100 ppm (± 4.8 Hz)** (TP): crystal ± 20 ppm plus the pull of about 14 pF load against the specified 20 pF (N-8) |
| `DAC_XSMT` | R616 / R617 | 0 V without a playback stream, about 3.2 V while the computer plays |

### 3.5 Supervisor thresholds — PS, M

Sweep the PS voltage slowly (0.05 V steps) with the headphone output loaded with 32 Ω and a tone playing:

- **falling: mute at 3.93 … 4.02 V at the connector** (3.89 V ± 0.09 V at the `+5V` node; `power_sequence.cir` `vth_fall_v` 3.80 … 3.98 V at the node);
- **rising: un-mute at 4.18 … 4.27 V** after the 1 s delay (`vth_rise_v` 4.05 … 4.22 V at the node);
- no chattering at any voltage between (0.25 V hysteresis).

---

## 4. USB enumeration and firmware — C, U

USB enumeration is the test of the 0.4 mm QFN joints on lead-free HASL (risk J7) and of the flash wiring.

1. Blank board, data cable to C: drive **`RPI-RP2`** appears. (Needs the RP2040, crystal, USB series resistors R621 / R622 and the QSPI flash; no audio part.) If not: reflow U604 (assembly guide §8).
2. Copy `firmware/release/bass-interface-prototype-v1-fw2.0.0.uf2` (assembly guide §6). The unit enumerates as **"bass-(inter)face prototype v1"**, `lsusb`: `1209:0001`, UAC2, 2 channels out, 4 channels in, 24 bit, 48 kHz.
3. UART (U) at power-up shows `firmware 2.0.0, clk_sys 61440000 Hz`, `i2s: clocks started (MCLK 12288000 Hz, BCK 3072000 Hz, LRCK 48000 Hz)`, `usb: configured`; no `i2s:` error line.
4. Behind a high-speed hub, directly on a USB 3 port, and with a bus reset during playback (FO-7).
5. **USB serial number differs between two units** (FW7: flash unique ID).
6. **DFU**: `dfu-util -d 1209:0001 -e` → `RPI-RP2` drive → copy the UF2 → the audio device returns (firmware/README §5), on each operating system available (FW14).

Then the first-unit checks of §7.

---

## 5. Analog and audio performance (target specifications)

Unless stated: 1 kHz sine, pad off (0 dB), headphone gain as stated, Volume fully clockwise, Mix fully at BASS, line outputs into 10 kΩ (AI input), bandwidth 20 Hz – 20 kHz, unweighted. "Digital full scale" = 0 dBFS from the computer with Mix at USB. Capture channels: **1 = bass after Gain, 2 = bass before pad and Gain (safety track), 3 / 4 = loopback L / R of the monitor mix**. ADC full scale on channel 1 = 2.345 V RMS (+9.6 dBu) at the gain-stage output; on channel 2 = 4.17 V RMS (+14.6 dBu) at the buffer.

Useful identity: gain of the Gain stage = (level ch1 − level ch2 in dBFS) − 5.0 dB (divider ratio 0.4524 / 0.2545), so the gain can be read from the unit's own recording without AI.

### 5.1 Specification table

| # | Quantity | Target / pass | Source of the limit | Method | Instr. |
|---|---|---|---|---|---|
| A1 | Input impedance (bass input) | ≥ 2 MΩ at 100 Hz, ≥ 1 MΩ at 1 kHz (design 2.3 MΩ ∥ 110 pF) | [1]; `input_buffer.cir` `zin_100hz`, `zin_1khz` | generator → 1 MΩ series resistor → input; ratio of channel-2 levels with and without the resistor: Z = 1 MΩ × V₂ / (V₁ − V₂) | AI, L, C |
| A2 | Gain range | 0 dB: −0.1 … +0.2 dB; maximum: **39.5 … 41 dB** (pot tolerance 38.8 … 41.2) | [1]; `gain_stage.cir` `gain_min_db`, `gain_max_db` | ch1 − ch2 − 5.0 dB at both ends; also the gain law at 50 % (20 … 30 dB, `gain_half_db`) | C (AI) |
| A3 | Pad | −9.0 … −10.5 dB (design −9.7) | `gain_stage.cir` `pad_db` | ch1 with pad on / off | C |
| A4 | **EIN**, input shorted, Gain max | **≤ −115 dBu** (design −116.6 dBu, pessimistic −115.1) | [1, 21]; `input_noise.cir` `ein_short_dbu` | shorting plug in J101; noise at a line output in dBu (AI, REW RTA, 20–20 kHz, unweighted, average ≥ 10 s) minus the measured gain to that output (A2 + line loss). Check that AI's own floor is ≥ 10 dB lower (output noise expected ≈ −75 dBu) | AI, L |
| A5 | EIN with 10 kΩ source | ≤ −109.6 dBu (design −111.1) | `input_noise.cir` `ein_10k_dbu` | as A4 with the 10 kΩ plug | AI, L |
| A6 | Headroom above ADC full scale | **≥ 4.9 dB** (design 5.0 dB at the low rail end, 5.5 dB at nominal rails) | [3]; `gain_stage.cir` `headroom_db` | Gain at 0 dB: raise the input until ch1 reads 0 dBFS (red LED); raise further until the line output's THD+N passes 0.1 %: the difference in dB. Repeat at 31 Hz and at 4.5 V supply. Clean swing at the buffer ≥ 5.85 V peak (+14.6 dBu, `vpk_lowrail`) | AI, C |
| A7 | Frequency response, line out | 10 Hz ≥ −1 dB, **30 Hz ≥ −0.25 dB**, 20 kHz ≥ −0.5 dB (Gain max) | [1, 5]; `lf_response.cir` `line_10hz_db`, `line_30hz_db`; `gain_stage.cir` `hf_20khz_max_db` | REW sweep 5 Hz – 24 kHz into the bass input, measured at LINE L / R; at Gain 0 dB and max | AI |
| A8 | Frequency response, headphones | 10 Hz ≥ −1 dB, 30 Hz ≥ −0.25 dB (HIGH and LOW), 20 kHz ≥ −0.2 dB, peaking ≤ 1 dB with 2.2 nF of cable | `lf_response.cir` `hp_*`; `headphone_amp.cir` `hf_20khz_db`, `peak_db` | as A7 at the headphone jack into 32 Ω (LOW) and 300 Ω (HIGH), through a 10:1 divider if AI's input is too sensitive | AI, L |
| A9 | Frequency response, recording | ch1 and ch2 at 10 Hz ≥ −1 dB | `lf_response.cir` `adc1_10hz_db`, `adc2_10hz_db` | sweep into the bass input, record ch1 / ch2 | AI, C |
| A10 | **THD+N, analog monitor path** | ≤ 0.01 % at 1 kHz, ≤ 0.03 % at 31 Hz, at +4 dBu at the line output (Gain 0 and +20 dB) (TP; simulated: below 0.001 % plus 0.006 % of the line mute at 1 kHz) | [3, 5]; `mute.cir` `thd_open_1k_pct` ≤ 0.01 % | REW THD+N with AI; check AI's own loopback THD+N first (it limits the measurement) | AI |
| A11 | THD at 31 Hz, full level (X5R capacitors in the gain leg and at the ADC pins, N-21) | line out ≤ 0.03 % at 4 V RMS; ch1 ≤ −85 dB at −1 dBFS | TP | as A10 at 31 Hz | AI, C |
| A12 | **Noise floor and dynamic range, analog path** | line-out noise ≤ −100 dBu (Gain 0, input shorted); dynamic range = max clean output (≥ +14.6 dBu) − noise **≥ 110 dB** | TP | REW RTA, input shorted | AI |
| A13 | **Noise floor and dynamic range, recording** (PCM1808, ch1) | dynamic range **≥ 95 dB(A)** (−60 dBFS method), THD+N ≤ −85 dB at −1 dBFS (data sheet 99 dB(A) / −93 dB typical) | DS + allowance | Gain 0, input shorted: noise in dBFS; −60 dBFS 1 kHz tone: THD+N + 60 dB; −1 dBFS: THD+N | AI, C |
| A14 | Playback path (PCM5102A → Mix → line out) | THD+N ≤ 0.01 % at −1 dBFS; noise with digital silence ≤ −95 dBu at the line output (DAC data sheet 112 dB) | DS + allowance | digital tones from C, measured at LINE L / R | AI, C |
| A15 | **Headphone output** | HIGH gain +1.5 … +2.3 dB, LOW −9.8 … −10.8 dB (into 300 Ω); at digital full scale: 300 Ω HIGH 2.5 … 2.7 V RMS, 32 Ω LOW 0.5 … 0.6 V RMS, THD ≤ 0.1 % at 31 Hz | [8]; `headphone_amp.cir` `gain_high_db`, `gain_low_db`, `v300_fs_rms`, `v32_low_fs_rms`, `thd_*_fs_31hz_pct` | digital full scale from C, Mix at USB, Volume max, loads L; voltage with M (true RMS), THD with AI through a divider | M, AI, L, C |
| A16 | **Headphone output power** (largest clean sustained sine, both channels driven) | **≥ 30 mW per ear into 32 Ω and into 300 Ω**, THD ≤ 1 % at 31 Hz and 1 kHz (design: 44 mW into 32 Ω, 55 mW into 150 Ω, 42 mW into 300 Ω; HIGH / 32 Ω clips softly at full volume on held notes) | [5, 8]; `headphone_amp.cir` `p32_sust_mw`, `p300_sust_mw` | analog sine into the bass input with Gain set so the amplifier is the limit; raise until THD reaches 1 %; P = V² / R. Also 150 Ω in HIGH. 32 Ω in LOW at full scale (0.56 V, 9.8 mW) | AI, M, L |
| A17 | Headphone noise, LOW | ≤ 5 µV (20–20 kHz) | `headphone_amp.cir` `noise_low_uv` | input shorted, Volume max, 32 Ω | AI |
| A18 | DC offset | headphone jack ≤ 25 mV worst (typ. ≤ 4 mV), no step > 0.5 mV when the HIGH / LOW toggle is switched; line outputs ≤ 10 mV | `dc_offset.cir` | M on the 200 mV range | M |
| A19 | Line output level and impedance | −0.8 … 0 dB into 10 kΩ (design −0.57 dB; 680 Ω per leg) | [10]; `lf_response.cir` `line_level_db` | open-circuit vs 10 kΩ | AI, L |
| A20 | DI output (XLR) | level −19.5 … −22 dB relative to the buffer (design −20.8 dB), source impedance 120 … 220 Ω per leg, 30 Hz ≥ −0.5 dB into 1.2 kΩ | [12]; `lf_response.cir` `di_*` | XLR into AI's mic input, or a 1.2 kΩ load and M | AI, L |
| A21 | DI with phantom power (R2-7, S12) | THD at the XLR with and without 48 V phantom at the highest input level (model: −69 dB at the buffer's clipping edge, below −95 dB 10 dB lower); the two halves of the clamp reservoir share 48 V within ± 5 V | `04` §5 | mixer or phantom supply on the XLR; M across each 100 nF | AI, M |
| A22 | Mono, centred [2] | bass level in headphone L / R and line L / R equal within 0.5 dB | [2] | 1 kHz, M or AI | M |
| A23 | Mix leakage | Mix fully at USB: bass ≤ −55 dB at 31 Hz (design −63.5 dB); with the DAC stopped (no stream) ≤ −20 dB at the computer end (N-7, design −20.9 dB) | `lf_response.cir` `mix_leak_31hz_db`, `mix_leak_dacoff_db` | 31 Hz into the bass input, line output level at both Mix ends, with and without a playback stream | AI, C |
| A24 | Line mute by the headphone jack [9] | ≥ 70 dB attenuation at the line outputs with headphones plugged | `mute.cir` `mute_line_db` | 1 kHz, plug in a headphone plug | AI |
| A25 | Meter [4] | LEDs light at −36, −24, −12, −6, −1 dBFS (limits −35.4 … −36.8, −23.4 … −24.6, −11.6 … −12.6, −5.6 … −6.6, −0.7 … −1.3 dBFS); clip hold 0.5 … 1.0 s; release 0.2 … 0.5 s; a single 0.25 ms half-sine slap peak is shown (capture −1 … +0.5 dB) | `meter_detector.cir` `thr*_dbfs`, `clip_hold_s`, `release_s`, `slap_capture_db` | steady 100 Hz tone, level read on ch1; tone bursts from AI (REW generator or a prepared WAV) | AI, C, SC |
| A26 | Loopback channels 3 / 4 [16] | record what is heard: bass + computer playback at the Mix ratio; DAC full scale reads −0.96 dBFS on ch3 / 4 | `04` §2 | play a tone, Mix at centre, bass playing; compare ch3 / 4 with the line output | C, AI |

### 5.2 Noise, idle tones and crosstalk [21]

| # | Test | Pass (TP) | Instr. |
|---|---|---|---|
| N1 | **Idle tones and inter-converter crosstalk** (`reviews/pcb.md` A2-3: `I2S_BCK` 0.2 mm from `ADC1_VREF`, `ADC1_DO` beside `ADC1_R`): record all four channels with the bass input shorted, 64 k FFT; then play a −1 dBFS 1 kHz tone from the computer with Mix at USB (it reaches ADC2 through the loopback) and repeat | no spur above −110 dBFS on ch1 / ch2 in either case; ch1 / ch2 noise floor changes by < 1 dB when the other converter carries the tone | C |
| N2 | **Meter-into-monitor crosstalk** (L6): Mix fully at USB (bass −63 dB), Volume max, a 31 Hz tone at the bass input that cycles all five LEDs and the clip hold; spectrum at the line output | no LED-switching artefacts (clicks, harmonic comb) above −100 dBu beyond the expected leakage of the tone | AI |
| N3 | **ADC clock jitter** (FW1, P2): ch1 noise floor 20 Hz – 5 kHz with the input shorted, then with a −1 dBFS 10 kHz tone | floor rises by < 3 dB | AI, C |
| N4 | **DAC-side noise** (FO-6): line output spectrum with digital silence and with a −1 dBFS 10 kHz tone | no 1 kHz (USB frame) or 48 kHz-related tone above −100 dBu; no raised skirt | AI, C |
| N5 | USB whine and switching tones: line output and headphones (32 Ω, LOW) with Volume max, input shorted, while USB streams; listen with sensitive in-ears | nothing audible; no spur above −105 dBu in 20 Hz – 20 kHz | AI |
| N6 | Ground loop (P7): earthed PC on USB, earthed active monitors on LINE L / R with TS cables | hum below −90 dBu, or document the set-up that hums (fix: TRS into balanced inputs) | AI |
| N7 | DI ground lift: DI into a mixer that also sees the PC's ground | `GND` / `LIFT` both quiet, or `LIFT` removes the hum | AI |

### 5.3 Muting and pops [9, 14] — SC (single shot), L

Scope on a line output into 10 kΩ and on the headphone output into 32 Ω, Volume max, Mix at BASS, no input signal.

| Event | Pass | Source |
|---|---|---|
| USB plug-in | headphone ≤ 30 mV, line ≤ 30 mV (model: 13 mV for < 0.1 ms, then < 0.1 mV; R2-6); un-mute 0.7 … 1.5 s after `+5V` is up, no click | `power_sequence.cir` `pop_up_mv`, `pop_line_up_mv`, `t_unmute_s` |
| USB pulled | mute ≤ 1 ms after `+5V` falls below 3.9 V; headphone and line ≤ 30 mV / 0.3 mV afterwards | `t_mute_ms`, `pop_down_mv`, `pop_line_down_mv` |
| Headphone plug in / out | line mute closes ≤ 5 ms after insertion, opens 20 … 200 ms after removal; no click on the monitors | `t_line_mute_ms`, `t_line_unmute_ms` |
| Bass plug in / out | no thump (tip-normal contact shorts the input while empty) | [14] |
| Playback stream open / close (FO-5, N-7), Mix at centre, bass playing | no click, no level step of the bass > 0.5 dB at stream start / stop | firmware review M-8 |
| DFU detach, watchdog reset (TP603 to GND), USB suspend / resume during playback (FW6) | no click from the DAC path; `DAC_XSMT` low before the clocks stop | FW6 |
| Supervisor mute during playback (PS ramp below 3.9 V) | no click | FW6 |

### 5.4 USB current and power [18, 19, 20] — PS, UM, L, T

PS at **4.5 V** at the connector (worst case of the budget) and at 5.0 V; UM in line. R2-3 asks for the envelope edges to be measured before the "0.5 A" rating is printed as final.

| Case | Design typ. / worst at 4.5 V | Pass |
|---|---|---|
| **Idle**, no headphones (SPEC 18: idle power) | **243 mA (1.21 W)** / 382 mA | ≤ 382 mA; record W |
| LOW, 32 Ω, digital full scale | 335 / 493 mA | ≤ 500 mA |
| HIGH, 150 Ω, digital full scale (clean) | 334 / 491 mA | ≤ 500 mA |
| HIGH, 300 Ω, hard clipping | 336 / 489 mA | ≤ 500 mA |
| **HIGH, 150 Ω, hard clipping** (bass driven past the red LED) | 377 / **536 mA** | **known to exceed 500 mA in the worst-case corner** (S1, C-064). Record the value; if it is above 500 mA on a real unit, keep the statement of `docs/04_schematic_notes.md` §9.5 in the manual and consider the 150 Ω supply resistors (S1) |
| Pad engaged, input at the buffer's limit (R2-2) | about +13 mA on any row | record |
| Both headphone outputs shorted, overdriven, 10 minutes on a 2 A charger (P1) | 536 / 721 mA | no damage; NJM4556AD and the 100 Ω supply resistors below about 85 °C (T); box surface ≤ 43 °C at about 25 °C room temperature (TP; check against the touch-temperature table of EN IEC 62368-1 before a unit is handed over) |
| **USB suspend** (computer asleep, unit on its port) (FO-4b, AF3) | about 0.24 A | record; **known deviation** from the 2.5 mA USB 2.0 suspend limit, stated in `docs/12_compliance.md` |
| Power banks (SPEC 20): two common banks, 1 hour, idle | about 160–243 mA | the bank does not switch off |
| Standalone (SPEC 7): charger only | bass audible in headphones and line outputs; `DAC_XSMT` 0 V | pass / fail |

---

## 6. Box, mechanics, safety — M, eyes, hands

### 6.1 The six joints over the slot ledge (`docs/08_enclosure_notes.md` §3.2, enclosure review n5)

Ground is bonded to the box, so "shorted to chassis" means "shorted to GND". Multimeter on 200 Ω and 20 kΩ, unpowered, both polarities.

1. **Before boxing**, front panel mounted: `HP_L`, `HP_R` (J401 tip, ring), `IN_SN` (J101 switch contact) to GND. Write the six readings down (§1.2).
2. **In the closed box**, GND taken at a panel screw head: the same six readings; then with a plug in J101 and in J401, **pressing each plug down and sideways** with moderate force.
3. **Again after the upper shell and all eight panel screws are finally tightened**, plugs inserted and loaded.
4. Pass: every reading within 10 % of step 1, none below 1 Ω.

### 6.2 Bonding and shield [33]

- Front panel screw – profile – rear panel screw: < 1 Ω.
- J101 sleeve, J401 sleeve, LINE L / R sleeves, USB-C shell to the box: < 1 Ω.
- XLR pin 1 to the box: < 1 Ω with the slide switch at `GND`, open with `LIFT` (10 nF remains: the reading drifts). Legend `LIFT` left, `GND` right seen from the rear.

### 6.3 Mechanics and handling

| Check | Pass |
|---|---|
| **J902 socket fit** (enclosure review n8): done in assembly guide §2.2 before soldering | socket entered the 0.70 mm holes, or holes reamed |
| Board seat (assembly guide §7.3) | panel flush; paper slides above and below the board |
| USB-C plug latching through the 9.8 × 4.0 mm slot (0.3 mm of the 6.6 mm insertion is lost) | five different cables latch with a click and hold a light pull |
| Front jacks | a bass cable plugged into J101 holds firmly; the unit does not tip when the cable is pulled down |
| Knobs | turn freely, no rubbing on each other or on the plugs (gaps 4.65–6.7 mm); Mix has no centre click (by design of the fitted pot) |
| **LED visibility** (R2-4) | all six LEDs clearly visible in daylight at a desk; if too dim, the remedy (1.5 kΩ instead of 2.2 kΩ) costs about 3 mA |
| Toggles | lever up = `-10 dB` / `HIGH`, as printed |
| Edges | no sharp panel edge (sanded), no burr on the profile ends |
| Feet | the box does not slide when a cable is pulled sideways with moderate force |

---

## 7. Firmware first-unit checks (FW1–FW16) — C, U, SC

Detailed procedure: `firmware/README.md` §8; risks: `docs/11_risks.md` FW1–FW16, FO-5 … FO-8.

| ID | Check | Pass |
|---|---|---|
| FW1 | ADC noise with a 10 kHz tone (= N3) | floor rise < 3 dB |
| FW2 | MCLK / BCK / LRCK (§3.4) | frequencies, duty 45–55 % |
| FW3 | Playback feedback format per host: endpoint `0x81` `wMaxPacketSize` 3 on macOS, 4 on Linux / Windows; 10 min playback without clicks | as stated; otherwise the fallback images `…-fb1014.uf2` / `…-fb1616.uf2` |
| FW4 | 4-channel capture accepted by Windows and macOS class drivers | device without warning sign; else `…-2in2out.uf2` and note it |
| FW5 | PCM1808 start-up: 20 power cycles from a charger and from a computer, all four channels recorded | no re-lock line on UART, all channels aligned |
| FW6 | clicks at stream start / stop, suspend / resume, unplug, DFU detach, watchdog, supervisor mute (§5.3) | none audible; `DAC_XSMT` edge at U603 pin 17 recorded |
| FW7 | boot from the Puya flash; serial numbers of two units differ | both pass |
| FW8 | 10 min record + playback per system; loop-back latency (line out → bass input in a DAW) | no drop-outs; latency about 4 ms in, 6.5 ms out |
| FW9 | USB IDs | still the test IDs 1209:0001 / 0002: **must be replaced before any unit leaves the bench** (`docs/12_compliance.md` §9) |
| FW10 | X601 / R629 not fitted | empty |
| FW11 | `i2s.c`, `main.c`, TinyUSB callbacks run on hardware for the first time | UART log clean; SWD (TP604 / TP605) available for debugging |
| FW13 | +3V3 branch / idle current with and without firmware (blank flash vs running) | record (budget 38 mA typical on +3V3) |
| FW14 | DFU on each OS (§4 step 6) | update works with the case closed |
| FW15 | UART statistics during 10 min of playback and recording (firmware review R2-4: the README wording) | `restart`, `resync`, `short`, `stall` stay 0; `under` does not rise while audio runs (one count at each playback stop is normal); `loop max` below 1500 µs, never above 3000 µs |
| FW16 | sleep / wake the computer with a DAW project open and playing; **listen at the monitor output during sleep and wake-up** (firmware review R2-5) and note from the UART whether `usb: resumed` is followed by a stream restart | streams resume (or resume when the application reopens the device): note which, per system; no click beyond the three soft XSMT edges on silence |
| FO-8 | channel naming in the DAW | ch1 "Bass", ch2 "Bass pre-gain", ch3 / 4 loopback; manual tells the user to pick 3 / 4 for the mix |

(FW12 is a build-machine item and needs no hardware.)

---

## 8. EMC pre-compliance

Only needed before a unit is given to anybody; the plan with affordable equipment (near-field probes, low-cost spectrum analyser, ESD gun if available) is in `docs/12_compliance.md` §5. Record the results with this test log.

---

## 9. Record and short plan

### 9.1 Test log per unit

For each unit keep one sheet (or a file `tests/<serial>.md`, not part of this run): serial number, date, firmware version, the §1.2 readings, §2–§3 values, §4 pass / fail per operating system, the A-table values, §5.4 currents, §6 readings, and any rework done. These records are part of the technical file (`docs/12_compliance.md` §7).

### 9.2 Units 2–5

§1 (all), §2, §3.1, §3.4 (LRCK), §4 steps 1–3, A2, A4, A15 (300 Ω HIGH, 32 Ω LOW at full scale), A24, §5.3 USB plug-in / headphone plug-in, §5.4 idle, §6 (all), FW7. Everything else once on unit 1, and again on any unit that fails one of these.
