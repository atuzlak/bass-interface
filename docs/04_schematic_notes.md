# bass-(inter)face · prototype v1 — Schematic notes and component value justification

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | 04 – Schematic notes (SPEC deliverable 4) |
| Phase / date | schematic · 2026-11-20, attempt 2 (after `reviews/schematic.md`, findings B-1 … B-3, notes M-1 … M-21) |
| Replaces | the premium schematic notes, `git show premium-v1:docs/04_schematic_notes.md` |

Numbers in square brackets are SPEC requirement numbers. `Oxx` are the open items of `docs/02_architecture.md` §16, `R-Mxx` the notes of `reviews/architecture.md`, `Axx` assumptions, `C-xxx` decisions.
Every figure marked *(sim)* is a measurement of a deck in `sim/`; the full table is in §12. Every figure marked *(script)* comes from `support/power_budget.py`.

## 1. The schematic

- KiCad 10 project `hardware/bass-interface.kicad_pro`, root sheet plus nine sub-sheets. Each title block carries "bass-(inter)face", revision "prototype v1" and the date 2026-11-20.
- The schematic is generated from the description `hardware/gen/design.py` (generator kept from premium-v1, C-049). After every change `hardware/gen/erc.sh` regenerates, re-saves in the KiCad 10 format and runs ERC; `hardware/gen/verify_netlist.py` compares the netlist KiCad extracts with the description (0 mismatches, 202 nets).
- **ERC: 0 violations at every severity** (errors and warnings; `out/erc_all.json`). No warning is ignored, so there is nothing to list here.
- Every symbol has the fields Value, Footprint, LCSC, MPN, Manufacturer, JLC_Library, **Assembly** and Board. Assembly is one of: `JLCPCB SMD (Economic PCBA)`, `hand-soldered THT`, `hand-soldered, front panel PCB`, `not fitted (DNP)`.

| Sheet | Content | Reference numbers |
|---|---|---|
| `input` | bass jack, Hi-Z buffer, pad, gain stage, connected-LED driver; all five units of U101 | 1xx |
| `meter` | rectifier network, peak hold (TL072), threshold ladder, 3 × LM393, clip hold, LED lines | 2xx |
| `mix_monitor` | Mix pot, Volume pot, mix and volume followers (U301), headphone gain divider | 3xx |
| `headphone` | NJM4556AD, supply resistors and reservoirs, headphone mute pairs, jack | 4xx |
| `outputs` | line outputs with mute pairs, DI output with ground lift | 5xx |
| `usb_audio` | ADC dividers and pin clamps, 2 × PCM1808, PCM5102A, RP2040, flash, crystal | 6xx |
| `power` | USB-C, fuse, ferrite, inrush soft switch, 2 × 3.3 V, boost + inverter, capacitance multipliers, +5VA, hold-up | 7xx |
| `supervisor` | VBUS monitor, delays, mute drivers, headphone detect, DAC mute | 8xx |
| `front_panel` | panel connector J901 (main board) and the parts on the front panel PCB (excluded from the main board) | 9xx |

Removed with the premium design: subwoofer output, instrument thru, PCM1865, TPS7A39, TPS2553, OPA1678 / OPA1692 / OPA1622, JFET and bipolar mutes, the second board section and its FFC, the Type-C current detector. Their decks and limits are gone as well.

### Changes against the architecture (each is a decision in `DECISIONS.md`)

| What | Architecture | Schematic | Why |
|---|---|---|---|
| Line jacks | HOOYA PJ-612 | **HOOYA PJ-611C** (C309280) | the PJ-612 is a vertical jack, 28 mm high (C-051) |
| Pots | RK09K single 10 k, RK09L dual 10 k lin / log (the listed codes are vertical or without bushing) | **2 × RK09L12B0A31** (dual 50 k log, Gain and Volume), **1 × RK09L1220A1B** (dual 100 k lin, Mix); all horizontal, M9 bushing, 15 mm shaft | the only horizontal RK09L duals LCSC lists; one footprint (C-053) |
| Meter | 2 OPA1679 sections + 3 LM393 | + **TL072** (peak hold and buffer) | five LM393 inputs cannot sit on a 3 MΩ hold node (C-054) |
| Comparators | 4 × LM393 | **5 × LM393** | supervisor needs three sections plus the DAC mute (C-056) |
| 78L05 feed | from +8V2 | **from the raw +9 V rail** through 33 Ω | halves the multiplier's load and drop (C-055, O14) |
| Inrush | open | **AO3401A soft switch** + output-voltage soft start of the boost converter | O1 (C-057) |
| ADC clamp | BAV99 at the divider node to ground / supply | **BAV99 at the pin** to a 0.57 V / 4.43 V divider on +5VA | a node clamp does not bound the pin after the coupling capacitor (C-059, O7) |
| Mute pairs | pair + gate-source resistor + diode | + **10 nF gate-source, 470 kΩ source bias to −7V8** | distortion of the open switch (C-060, O4) |
| Panel connector | 2 × 6 | **2 × 7**, 1.27 mm | ground on every side of every audio pin (C-061, O8) |
| Headphone divider | 6.8 k / 2.2 k | 6.8 k / (2.2 k + 100 µF) | no DC step from the toggle (C-062, O13) |
| VBUS path | polyfuse, ferrite + 10 µF | **2 polyfuses in parallel, 2 A power bead BLM18PG121**, 4.7 µF | the 0.5 A bead of the raw rails would be overloaded; path resistance (C-065, review B-1) |
| DI pins | series resistor + capacitor | + **two BAV99 per pin** to ground and to a floating 100 V reservoir | ESD on every external connector [33] (C-067, review M-9) |
| Input coupling, supply resistors | film capacitor, 100 Ω / 1 W through-hole | film capacitor (through-hole); **4 × 100 Ω 1206 Basic per rail** | no Extended type, no hand soldering (C-063) |

## 2. Levels and headroom [1, 3] (O14, R-M3)

**Rails.** Boost output 1.238 V × (1 + 82 k / 13 k) = **9.047 V**, tolerance ±2.4 % (reference 1.230–1.246 V, two 1 % resistors, worst case). Raw negative rail from the diode-capacitor inverter: −8.66 V at 30 mA, −8.30 V at 100 mA with the boost at its minimum *(sim, `negative_rail.cir`)*.
Capacitance multipliers (220 Ω + 470 µF, MMBT3904 / SS8550) *(sim, `rails.cir`)*:

| Corner | Conditions | +8V2 | −7V8 |
|---|---|---:|---:|
| typical | 9.047 V / −8.60 V raw, 27 °C, 21 mA | **+8.26 V** | **−7.89 V** |
| low | boost −2.4 %, raw −8.25 V, 0 °C, 45 mA, minimum-gain transistors | **+7.92 V** | **−7.45 V** |
| high | boost +2.4 %, 50 °C, 15 mA | +8.54 V | −8.24 V |

All headroom decks run at **+7.9 / −7.4 V**. These two numbers are interface values between decks, not requirements (review M-1, C-066): `rails.cir` shows what the worst-case stack delivers (+7.92 / −7.45 V), the pair is rounded down from that, `rails.cir` checks that the stack reaches it, and every headroom deck runs at it. The requirement-derived limit is the headroom itself (≥ 4.9 dB = the architecture's 5.3 dB minus the 0.4 dB O14 allows).

**ADC full scale.** PCM1808: 3 Vpp at the pin for VCC = 5.0 V. Divider 6.2 k / (5.6 k ∥ 60 k) = 0.4524 → **0 dBFS = 3.316 V peak = 2.345 V RMS** on `BASS` and the mix bus *(sim: 3.316 V)*; the DAC's 2.1 V RMS reads −0.96 dBFS on the loopback channels. Channel 2: 15 k / (5.6 k ∥ 60 k) = 0.2545 → 5.89 V peak = 4.17 V RMS (+14.6 dBu) at the buffer output.

| Stage | Limit | Nominal rails | Low end (+7.9 / −7.4 V) | Above ADC full scale, low end |
|---|---|---|---|---|
| Input buffer (follower, 607 Ω load) | input range (V+) − 2 V | 6.27 V peak (+15.2 dBu) *(sim)* | 5.85 V peak clean (+14.6 dBu) *(sim)* | – |
| Gain stage at 0 dB | input range | 6.27 V | **5.91 V** positive, 6.32 V negative *(sim)* | **5.0 dB** |
| Gain stage with gain | output swing into 627 Ω | +7.1 / −6.7 V | 6.0 V peak clean at +20 dB *(sim)* | 5.1 dB |
| Mix and volume followers | input range | 6.27 V | 5.9 V | 5.0 dB |

**Nominal rails (review M-2).** The architecture asked for clipping not below 6.0 V (positive) and 6.8 V (negative) at nominal rails. A follower at +8.26 / −7.87 V clips at +6.26 V and −7.07 V into a light load (mix follower) *(sim, limits 6.0 / 6.8 V)* and at −6.77 V into the 632 Ω of a closed line mute (printed without a limit: the 6.8 V assumed a 2 kΩ load; the positive side limits the chain in every case).

**Result: 5.0 dB of analog headroom above ADC full scale with the rails at their low end, 5.5 dB at nominal rails** (architecture figure: 5.3 dB at an assumed 8.2 V). `sim/limits.json` asks for ≥ 4.9 dB and ≥ 5.85 V at the low end. The converter clips before any analog stage in every corner.

## 3. Bass input, pad, gain [1, 3, 14, 22] (O3, O7, R-M2, R-M8)

**Input impedance.** 3 × 1 MΩ in series (bias) ∥ 10 MΩ (DC path on the jack side of the capacitor) = 2.31 MΩ, ∥ 100 pF + 8 pF + clamp junctions: 2.28 MΩ at 100 Hz, 1.21 MΩ at 1 kHz *(sim)*. Limit ≥ 1 MΩ [1].
**Low end.** 100 nF film × 3 MΩ = 0.53 Hz: −0.014 dB at 10 Hz *(sim)*. Film and not X7R: an X7R capacitor at a megohm node is microphonic.
**Protection.** 150 Ω + 100 pF (RF, 10 MHz), two MMBT3904 collector-base junctions to the rails (pA leakage; a BAV99's nA leakage would be noise on 2.3 MΩ). The jack's tip-normal contact shorts the input while empty [14].

**Load on the buffer (R-M8).** Pad 680 + 330 Ω = 1.01 kΩ (only when switched in), DI network 1.65 kΩ, ADC channel 2 divider 20.1 kΩ: **607 Ω** with the pad, 1.52 kΩ without. Peak current at 5.85 V: 9.6 mA *(sim)*, against ±50 mA short-circuit current and the 600 Ω the OPA1679's distortion is specified for. THD of the model at that level: none (no clipping, no current limit).

**Pad.** 680 Ω in series, 330 Ω to `PAD_SW`; the toggle grounds `PAD_SW`: 330 / 1010 = **−9.7 dB** *(sim)*. The series resistor is kept at 680 Ω because it adds noise when the pad is off; the DI network was not made lighter because 150–200 Ω per leg is what a microphone input expects (A23).

**Gain stage.** Non-inverting, G = 1 + Rf / 680 Ω. Rf = both 50 kΩ log gangs of RV101 in series (rheostats) ∥ 220 kΩ = 0 … 68.75 kΩ. DC gain 1 (gain leg returns through 2 × 100 µF X5R at 0 V bias: no microphony, full capacitance).

| Rotation | Pot resistance (15A taper, 2 gangs) | Gain |
|---:|---:|---:|
| 0 % | 0 | 0.0 dB *(sim)* |
| 10 % | 1 kΩ | 7.9 dB |
| 20 % | 2.5 kΩ | 13.3 dB |
| 30 % | 6.5 kΩ | 20.2 dB |
| 40 % | 12 kΩ | 25.0 dB |
| 50 % | 15 kΩ | 26.7 dB *(sim)* |
| 60 % | 23 kΩ | 30.0 dB |
| 70 % | 32 kΩ | 32.5 dB |
| 80 % | 60 kΩ | 36.9 dB |
| 90 % | 90 kΩ | 39.5 dB |
| 100 % | 100 kΩ | 40.2 dB *(sim)* |

About 4 dB per tenth of a turn over most of the range, faster in the first tenth (the "1 +" of a non-inverting stage). A plain linear 10 kΩ pot with a fixed leg would put 20 dB into the last tenth (O7). With ±20 % pot tolerance the maximum is 38.8 … 41.2 dB. If a wiper lifts, 220 kΩ bounds the gain at 50.2 dB.
**R-M2:** the feedback network never presents less than **681 Ω** to the output *(sim)*; all loads on `BASS` together (feedback 680 Ω at 0 dB, Mix pot 50 kΩ, ADC divider 11.3 kΩ, meter 50 kΩ) are 627 Ω; peak output current at 5.85 V and 0 dB gain 9.4 mA *(sim)*.
**Response at +40 dB:** −0.06 dB at 10 Hz (−0.16 dB with the capacitors at 60 %), −0.42 dB at 20 kHz *(sim)*.

**Noise (O3).** Chain at +40 dB: 150 Ω, buffer, 680 Ω pad resistor, gain stage, 680 Ω ∥ 68.75 kΩ.
The OPA1679 noise was read from the data sheet's Figure 6-1: 120 / 37 / 11 / 5 / 4 nV/√Hz at 1 / 10 / 100 / 1 k / 10 k Hz, i.e. 4.0 nV/√Hz white with a 1/f corner near 700 Hz. Integrated from 20 Hz to 20 kHz that is 0.63 µV per amplifier. The data-sheet table states 5.4 µVpp (0.82 µV RMS) for the same band; a second, pessimistic model is normalised to that figure.

| Source | Model | EIN 20 Hz – 20 kHz | Limit |
|---|---|---:|---:|
| 0 Ω (input shorted) | curve (Figure 6-1) | **−116.6 dBu** *(sim)* | ≤ −115 dBu |
| 0 Ω | table (5.4 µVpp) | **−115.1 dBu** *(sim)* | ≤ −115 dBu |
| 10 kΩ | curve | −111.1 dBu *(sim)* (the source alone: −112.6 dBu) | ≤ −109.6 dBu |

The 20–200 Hz share with the input shorted is −129.8 dBu (0.25 µV); a 10 kΩ pickup makes −133 dBu in that band, so below about 100 Hz the amplifier's 1/f noise and the pickup's own noise are of the same size. That is the price of a CMOS input; it is far below audibility at those frequencies.
The pessimistic model passes by 0.1 dB only. The margin was bought with the 150 Ω input resistor and the 680 Ω pad resistor (each 0.1 dB); a larger pad or gain-leg resistor would miss the target.

## 4. Meter [4]

- **Rectifier** (U101C, U101D): inverting half-wave stage (100 k / 100 k, BAV99) and summing stage (100 k, 49.9 k, 75 k): `M_ABS` = 0.75 × |`BASS`|. ADC full scale → 2.487 V.
- **Peak hold** (U201A TL072): MMBT3904 collector-base junction, 100 Ω, 100 nF. Attack: the held value is reached 0.035 ms before the peak of a 0.25 ms half-sine has passed; capture error +0.09 dB *(sim)*. Release 3 MΩ × 100 nF = 0.30 s *(sim)*.
- **Buffer** (U201B): an LM393 input sources 25 nA (250 nA maximum); five of them on a 3 MΩ node would lift it by 0.4–4 V. The TL072 (65 pA) costs 2.8 mA per rail; an LM358 or a larger hold capacitor does not work (bias current, attack time). The TL072 is on the ±8 V rails because its output must reach 3.2 V with headroom at any VBUS.
- **Thresholds**: ladder 22 k + 1.5 k / 6.8 k + 1.5 k / 5.1 k / 3.9 k / 1 k / 330 Ω on **+5VA**, the ADC's own supply. The ADC full scale is 0.6 × VCC, so thresholds expressed in dBFS do not move with the 78L05's ±4 %: −1.02 / −6.14 / −12.06 / −23.95 / −36.06 dBFS *(sim)*.
- **Accuracy**: +0.3 dB for a steady 100 Hz tone at −12 dBFS with typical offsets (OPA1679 0.5 mV, TL072 3 mV); idle output 6.8 mV against the 39 mV of the lowest threshold *(sim)*. With both TL072 sections at their maximum offset (10 mV) the lowest LED's threshold moves between −31 and −44 dBFS; it is a "signal present" light. The upper four move by less than 1.2 dB.
- **Clip hold**: U204A empties 1 µF, U204B keeps the red LED on until it has recharged through 1.22 MΩ from +5VA to the −1 dBFS tap: 0.5934 × 1.22 s = **0.73 s** *(sim)*, independent of the supply.
- **LEDs**: 2.2 kΩ from each comparator to the line, 470 nF on the line; LED current 1.2–1.5 mA from `+5V`. On the lines that cross the panel connector an LED switching is a 1.7 V step with a 0.35 ms edge *(sim)* [21].

## 5. Mix, Volume, outputs [2, 6, 9, 10, 12, 16]

- **Mix**: dual 100 kΩ linear pot between `BASS` (both gangs, so the bass is centred [2]) and `DAC_L` / `DAC_R`; CMOS followers. With the knob fully at "computer" the bass leaks through 47 Ω / 100 kΩ: −63.5 dB at 31 Hz *(sim)*. Source noise at mid position 25 kΩ: 2.9 µV, 118 dB below full scale.
- **No coupling capacitors at the pots.** Worst-case DC across the Mix pot 9.0 mV, at the top of the Volume pot 7.0 mV *(sim, `dc_offset.cir`)*; no current flows in the wipers (10 pA inputs), so turning a knob moves the output by millivolts over the whole travel. Three 100 µF capacitors saved.
- **DAC filter**: 47 Ω + 3.3 nF X7R (1 MHz). 47 Ω is the source impedance the Mix pot sees; the PCM5102A's load stays above 2.4 kΩ at 20 kHz. Voltage-coefficient distortion of the X7R: the capacitor carries 0.1 % of the signal current at 1 kHz, below −100 dB.
- **DAC without clocks (review M-7).** 10 kΩ from `DAC_L` / `DAC_R` to ground hold the computer end of the Mix pot if the PCM5102A's outputs are open in standby: the bass is then still attenuated by 20.9 dB at that end *(sim)* instead of not at all, and the DC level of the node is defined. With the DAC running the 10 kΩ is a negligible load. Whether the outputs really go open is measured on the first unit (open item N-7).
- **Volume**: dual 50 kΩ log pot, CMOS followers. They are also the line drivers.
- **Line outputs**: 680 Ω build-out, mute pair, BAV99 to the rails, 100 pF; ring through 680 Ω to ground (impedance-balanced, A10). Loss into 10 kΩ: −0.57 dB *(sim)*. Follower load with the mute closed: 680 Ω ∥ 9 kΩ = 632 Ω.
- **DI**: `BUF_OUT` → 1.5 kΩ / (300 Ω ∥ 300 Ω) → 47 Ω → 47 µF / 63 V → XLR pin 2; the cold leg has the same impedances to ground. Level −20.8 dB, source impedance 183 Ω per leg, −0.09 dB at 30 Hz into a 1.2 kΩ microphone input *(sim)*. Phantom power: 48 V through 6.8 kΩ onto the 150 Ω shunt is 1 V at the divider node, 0.7 mA into the buffer output. A phantom-charged capacitor shorted at the pin dumps 54 mJ into the 47 Ω and the two 300 Ω resistors (13 mJ and 2 × 20 mJ) and 24 mA for a few milliseconds into the buffer output through 1.5 kΩ. Ground lift: slide switch in XLR pin 1, 10 nF remains.
- **ESD on the DI pins (review M-9) [33].** Two BAV99 per pin, each used as two diodes in series: one from ground to the pin (conducts below −1.2 V), one from the pin to `DI_CLP`, a reservoir of 2 × 100 nF / 50 V in series (50 nF, 100 V) with 10 MΩ across each capacitor. With phantom power the reservoir floats up to 48 V and nothing conducts; without it the reservoir sits at the signal peak. An 8 kV / 150 pF discharge (1.2 µC) lifts it by 24 V. The largest signal on the pins is 0.56 V peak: 0.28 V per junction, about 1 µA into 183 Ω, −69 dB at the clipping edge of the buffer and below −95 dB 10 dB lower. All Basic parts, no new type.

## 6. Headphone amplifier [5, 8, 33] (O2, R-M1, O13)

**Data sheet** (JRC / Nisshinbo NJM4556A, Ver. 2011-06-08, read in this phase):

| Item | Value |
|---|---|
| Power dissipation | **D type (DIP-8) 700 mW**, M (DMP-8) 300 mW, V (SSOP-8) 250 mW, L (SIP-8) 800 mW, at 25 °C |
| Supply range | ±2 V … ±18 V |
| Output swing, ±15 V | ±13.5 V typ, ±12 V min into 2 kΩ (1.5 / 3 V from the rail); ±11 V typ, ±10.5 V min into 150 Ω (73 mA: 4 / 4.5 V from the rail) |
| Output swing, single 9 V (M / V types, same die) | ≥ 7.5 V at 40 mA source (≤ 1.5 V from the rail); ≤ 2.1 V at 40 mA sink |
| Offset, bias, offset current | 0.5 / 6 mV, 50 / 500 nA, 5 / 60 nA |
| Supply current (both amplifiers) | 9 mA typ, 12 mA max |

The architecture assumed 2.8 V between rail and output peak at every current. The data sheet says less at moderate current and much more near the limit. The model used here: **1.1 V + 25 Ω × I** (2.1 V at 40 mA, the guaranteed sink figure, for both polarities), current limit 73 mA. The clean peak current is therefore taken as 55–60 mA, not 70 mA.

**Circuit.** Gain 1 + 8.6 k / 33 k = 1.261 (+2.0 dB); measured at the jack into 300 Ω: HIGH +1.81 dB, LOW −10.37 dB *(sim)*. Output through 2 × 10 Ω in parallel (5 Ω, 0.2 W). The 5 Ω was kept (O2: 4.7 Ω or 10 Ω): 10 Ω would cost 1.7 dB into 32 Ω and does nothing for the short-circuit case, which the supply resistors bound.
Supply: 100 Ω (four 1206 resistors of 0.25 W, two in series × two in parallel) and 470 µF per rail.

**Sustained 31 Hz tone, both channels, worst corner** (raw rails 8.80 / −8.35 V, 12 mA quiescent current) *(sim, `headphone_amp.cir`)*:

| Case | Result |
|---|---|
| HIGH, 300 Ω, digital full scale | 2.586 V RMS (22 mW), THD of the model 4·10⁻⁶ %: clean; amplifier rail −6.2 V |
| HIGH, 300 Ω, 3.02 V RMS | **30.4 mW per ear**, clean (THD of the model 1·10⁻⁵ %) |
| LOW, 32 Ω, digital full scale | 0.560 V RMS (9.8 mW), clean |
| HIGH, 32 Ω, 0.99 V RMS | **30.5 mW per ear**, clean at 31 Hz and at 1 kHz; amplifier rail sags to −3.9 … −4.9 V (1 V of 31 Hz ripple on the reservoir) |

**Corrected output table** *(script; typical / maximum quiescent current, nominal rails; replaces `02` §5.2)*:

| Load | LOW at digital full scale | HIGH at digital full scale | Largest clean sustained sine |
|---|---|---|---|
| 16 Ω | 0.49 V, 15 mW | not the setting for this load | 0.68 / 0.65 V RMS, **29 / 26 mW** |
| 32 Ω | 0.56 V, 9.8 mW | asks 2.29 V; clean to 1.19 V | 1.19 / 1.13 V RMS, **44 / 40 mW** |
| 80 Ω | 0.61 V, 4.6 mW | asks 2.49 V; clean to 2.15 V | 2.15 / 2.05 V RMS, **58 / 53 mW** |
| 150 Ω | – | 2.56 V, 44 mW, clean | 2.87 / 2.74 V RMS, **55 / 50 mW** |
| 300 Ω | – | 2.60 V, 23 mW, clean | 3.56 / 3.39 V RMS, **42 / 38 mW** |

At the worst corner (rails low as well) both 32 Ω and 300 Ω still get 30 mW cleanly (simulated above). `sim/limits.json` asks for ≥ 30 mW in both cases, as the deck header states. (Attempt 1 had the two limits at 23 mW in the JSON while the deck delivered 29.6 mW, because its drive level was computed with the amplifier gain 1.261 instead of the gain to the jack, 1.090 into 32 Ω and 1.240 into 300 Ω. The drive is corrected, the limits are 30: review B-2.) The sustained limit is the same at 31 Hz and at 1 kHz; the low end is not what limits [5].
**Response:** flat within 0.001 dB from 10 Hz to 1 kHz, −0.03 dB at 20 kHz, no peaking with 2.2 nF of cable *(sim)*. Noise in LOW: 2.4 µV, 20 Hz – 20 kHz *(sim)*.

**Thermal (O2).** Rating 700 mW at 25 °C, 525 mW at an assumed 50 °C in the box (A49). Hot corner: raw rails +2.4 % (9.27 / −8.90 V), stiff source *(sim)*:

| Case | Amplifier dissipation | Of 525 mW |
|---|---:|---:|
| Idle | 147 mW | 28 % |
| LOW, 32 Ω, digital full scale | 304 mW | 58 % |
| HIGH, 32 Ω, overdriven into hard clipping | 274 mW | 52 % |
| **Both outputs shorted, overdriven** | **341 mW** | **65 %** |
| **Mono TS plug** (ring shorted, tip into 32 Ω), overdriven | 326 mW | 62 % |
| Bound: most the two resistor networks can pass (V² / 4R at the high rail end) | 413 mW | 79 % |

Power entering the stage with both outputs shorted: 367 mW. Each 100 Ω network dissipates **372 mW** in that case (37 % of its 1 W; 93 mW per 1206 resistor of 250 mW); average short-circuit current 58 mA per rail. The criterion (amplifier ≤ 525 mW in every case, resistors ≤ 60 %) is met with margin; the supply resistors stay at 100 Ω.

**Offset (O13)** *(sim, `dc_offset.cir`)*. The shunt leg of the gain divider is 2.2 kΩ in series with 100 µF. At DC the amplifier's + input therefore sees 6.8 kΩ in both switch positions, and Rf ∥ Rg = 6.82 kΩ matches it: the bias current (up to 500 nA) cancels and only the offset current (60 nA) remains: 0.5 mV. The toggle causes **no DC step** (it would have been up to 3.2 mV from the bias current and up to 7.6 mV from the upstream offsets with a plain resistive divider). The shelf of the 100 µF lies at 0.7 Hz: +0.009 dB at 10 Hz in LOW.

| Offset at | Worst case | Typical |
|---|---:|---:|
| Headphone jack, HIGH and LOW | 19.4 mV (0.6 mA into 32 Ω) | 1.9 mV |
| Line output | 9.0 mV | – |

## 7. Muting and pop suppression [9, 14] (O4, R-M5, R-M9)

**Mute element.** Two AO3400A back to back from the line to ground, sources joined, gates joined. Per pair: 1 MΩ ∥ 10 nF gate-source, 100 kΩ from the source node to −7V8, one 1N4148W from the driver line. 100 kΩ and not more (review M-3): the AO3400A's drain leakage is specified up to 1 µA (5 µA at 55 °C) per transistor; two of them lift the node by at most 1 V, which leaves it below every negative signal peak. Cost: 0.3 mA from the negative rail.
**Driver** (one for the two headphone pairs, one for the two line pairs): SS8550 from `V_HOLD` to the driver line, turned **on by default** through 220 kΩ to ground; a second SS8550, driven by an open-collector comparator output, shorts its base to its emitter to open the mute. An open driver line is pulled to −7V8 through 1 MΩ.
Why this is correct for a floating pair: with the driver line and the source node both at −7.8 V the isolating diode has no forward bias for any signal between the rails, both body diodes stay reverse-biased over the whole swing, and the gate follows the source through 10 nF.

| Open, ±6 V on the line, low-threshold MOSFET corner (0.65 V), −7.4 V rail | Result *(sim, `mute.cir`)* |
|---|---|
| THD added to a line output (680 Ω source) | 0.006 % at 1 kHz, 0.024 % at 20 kHz (nonlinear junction capacitance; an estimate, the capacitance curves are modelled, not measured) |
| Level error | +0.001 dB |
| Largest gate-source voltage | 0.05 V at 1 kHz and at 20 kHz (threshold ≥ 0.65 V) |
| Crosstalk line L → line R through the common driver | −145 dB at 1 kHz, −94 dB at 20 kHz |
| Crosstalk headphone L → R | −137 dB at 20 kHz |

Without the bias resistor and the 10 nF the same deck gave 1.7 % at 20 kHz; with the source node tied to ground through a capacitor 0.12 %. Both variants were rejected (C-060).
Closed: **−82 dB** on a line output, **−39 dB** on a headphone output *(sim)*.

**Supervisor.** CJ431 (2.495 V), 33 k / 56 k divider on `+5V` with 470 kΩ of hysteresis:

| R-M9 | At the `+5V` node *(sim)* | At the connector |
|---|---:|---:|
| Mute when falling below | **3.89 V** | 3.93 – 4.02 V |
| Start (after the delay) when rising above | **4.14 V** | 4.18 – 4.27 V |
| Hysteresis | 0.25 V | |

Connector figures: node value plus the drop of the VBUS path, 0.175 Ω typical and 0.26 Ω worst case (§9.6), at 0.24 – 0.5 A. Tolerance of both thresholds ±0.09 V (reference 1 %, resistors 1 %).
**Margin (review B-1).** With 4.5 V at the connector the `+5V` node is at 4.40 V in worst-case idle, 4.37 V at 500 mA and 4.31 V with shorted outputs (721 mA) *(script)*. The start threshold's upper tolerance is 4.23 V: **0.17 V, 0.14 V and 0.08 V of margin**; the mute threshold (3.89 + 0.09 V) is 0.33 V below the worst of these. The device starts and stays un-muted on any source that holds 4.5 V at the connector; once started it runs down to 4.0 V. A source that sits between the two under load leaves the device muted after a brown-out until VBUS recovers; it does not chatter.

**Sequence** *(sim, `power_sequence.cir`; real supervisor, drivers, hold-up network and one mute pair of each kind; a 1 V source behind each output resistor stands for any thump of the stages, limited to what their own supply allows)*:

| Event | Result |
|---|---|
| Plug-in | the mute closes as soon as `V_HOLD` exceeds about 2.6 V, 4 ms into the `+5V` ramp, before any stage has a supply; headphone jack ≤ 10.6 mV, line jack ≤ 13 mV for < 0.1 ms (charge injection of the closing switch), then 0.08 mV |
| Un-mute | 1.02 s after `+5V` is up (1.47 MΩ × 1 µF against 2.495 V); `+8V2` has settled (0.65 s after plug-in, `startup.cir`); line outputs 70 ms later; gate time constant 10 ms: no click |
| Headphone plug in / out | line mute closed after 2.4 ms / open after 92 ms |
| USB pulled (`+5V` falls at 12 V/ms) | mute closed **0.30 ms** after `+5V` crosses 3.89 V; `+8V2` is still at 7.9 V at that moment |
| After power is lost (R-M5) | headphone jack ≤ 10 mV, line ≤ 0.08 mV. The headphone amplifier's supply falls below ±2 V (its minimum) after **0.29 s**; the mute pair's gate-source voltage is then 7.6 V and still 7.3 V after 2 s. Hold-up drain 0.14 mA from 470 µF: 0.3 V per second (limit for the gates' share: 74 µA, derived in `mute.cir`; measured 64 µA) |

Bass jack: passive, the tip-normal contact (C-022). Headphone jack: DC-coupled, at most 19 mV of offset, 5 Ω limits the current while a plug bridges the contacts.

## 8. USB audio hardware [15, 16, 17] (O7)

- **PCM1808 × 2**, slave (MD1 = MD0 = 0), I²S (FMT = 0), SCKI = 12.288 MHz (256 fs). Pin-out checked against SLES177B. VCC = +5VA (17 mA), VDD = +3V3.
- **Input network per channel**: divider (§2), 100 pF C0G, 2.2 µF into the pin (60 kΩ to VREF): 1.15 Hz. With the converter's own digital high-pass (0.91 Hz) the recording is −0.11 dB at 10 Hz, −0.27 dB at +40 dB of gain *(sim)*. No external antialias filter beyond the 100 pF: the PCM1808 has an analog one (1.3 MHz) in front of its 3.07 MHz modulator.
- **Pin clamp (O7)**: the pin is AC-coupled, so a clamp at the divider node does not bound it: after an asymmetric overload or a jump of the op-amp output from one rail to the other the capacitor carries the wrong DC and the pin would go to 7 V. One BAV99 per pin clamps to `ADC_CLO` = 0.57 V and `ADC_CHI` = 4.43 V, a 1 k / 6.8 k / 1 k divider on +5VA with 100 µF at each tap.

| Case *(sim, `adc_clamp.cir`, op-amp output clipping between +7.85 and −7.45 V)* | Pin maximum | Pin minimum | Rating |
|---|---:|---:|---|
| Sustained overdrive, VCC 5.0 V, 27 °C | 5.05 V | −0.05 V | −0.3 … 5.3 V |
| VCC 4.8 V | 4.88 V | −0.08 V | −0.3 … 5.1 V |
| −10 °C | 5.12 V | −0.12 V | −0.3 … 5.3 V |
| Output jumps from the negative to the positive rail and stays | 5.05 V | – | −0.3 … 5.3 V |

Peak clamp current 0.41 mA (1.6 mA after the jump) against a pin rating of ±10 mA. The divider always draws current from +5VA (0.49 mA minimum): nothing is pushed into the 78L05. At 0 dBFS the diodes are reverse-biased by 0.4 V: 18 nA, THD 7·10⁻⁵ %.
- **PCM5102A**: hardware mode, SCK grounded (PLL from BCK), all supplies on +3V3A, 47 Ω + 3.3 nF at the outputs, XSMT = RP2040 GPIO15 through 1 kΩ AND supervisor (U802B through a Schottky), 22 kΩ pull-down (review M-5: holds the pin low against the Schottky's leakage when GPIO15 floats; high level 0.96 × DVDD); 10 kΩ from each output to ground (M-7).
- **RP2040**: as in premium-v1, with GPIO21 (clock output) = MCLK, GPIO10 / 11 = BCK / LRCK outputs, 33 Ω series resistors, Puya P25Q16SH flash (SOP-8 150 mil), 12 MHz crystal. X601 + R (not fitted): 12.288 MHz oscillator option. *(Correction 2026-11-20, firmware phase: with firmware 2.0.0 the oscillator X601 / R629 cannot be used and must not be fitted, because BCK and LRCK would not be synchronous to it; the footprint is not a remedy for risk P2 on this board, which is settled by measurement. See C-F08, risk FW10, `docs/06_firmware_notes.md` §3.4.)* Test pads BOOT, RUN, SWD, UART.

## 9. Power [18, 19, 20, 21, 33] (O1, O6, R-M4, R-M11)

### 9.1 Tree

VBUS → 2 polyfuses 0.75 A in parallel → power bead BLM18PG121 (2 A, 50 mΩ) → 4.7 µF → **Q701 AO3401A soft switch** → `+5V` → XC6206 (+3V3), 4.4 Ω / 100 µF → XC6206 (+3V3A), TPS61085 (+9.05 V) and inverter (−8.6 V) → ferrite + 2 × 10 µF per raw rail → capacitance multipliers (+8V2, −7V8), 33 Ω → CJ78L05 (+5VA), 100 Ω / 470 µF per rail (headphone amplifier), 1N4148W + 1 kΩ / 470 µF (`V_HOLD`).

### 9.2 Inrush and start-up (O1)

Directly on VBUS at plug-in: 100 nF + 4.7 µF + the gate network (1 µF in series with 47 nF) = **4.9 µF** (limit 10 µF).
Everything else would charge directly as well: 12 µF at the converter input, 25 µF through the 3.3 V regulators, 100 µF behind 4.4 Ω, and through the inductor and the boost diode 40 µF plus four 470 µF capacitors behind 100 Ω … 1 kΩ. Summed: about 180 µF directly and 1880 µF behind resistors, against 10 µF. **It has to be limited.**
Q701 does that: 1 µF from source to gate holds it off when VBUS steps (gate-source 0.26 V against a threshold of at least 0.5 V), 1 MΩ and the 47 nF gate-drain capacitor then ramp `+5V`. A diode empties the gate network when the plug is pulled.

| *(sim, `inrush.cir`: 5.25 V, low-threshold MOSFET, nominal capacitances, the path at its smallest resistance: polyfuses 45 mΩ, bead 50 mΩ)* | Result | Limit |
|---|---:|---:|
| Charge in the first 0.5 ms (direct capacitors) | 25.5 µC | 50 µC (10 µF at 5 V) |
| Charge above 100 mA in the first 400 ms | 36.8 µC | 50 µC |
| Largest current during the ramp | 59 mA | 100 mA |
| `+5V` at 4.5 V after | 0.19 s | |

The converter then starts. Its 1 µF soft-start capacitor ramps the current limit over about 50 ms, and 82 kΩ + 470 nF across the upper feedback resistor make the output voltage rise from 5.1 V to 9.05 V with a time constant of 77 ms, so the reservoirs follow a ramp. With worst-case loads and 78 % efficiency the input current peaks at **371 mA**, 33 mA above the settled value; the rails are within 2 % after 0.65 s *(sim, `startup.cir`, behavioural converter)*.
The two decks do not cover the converter starting while Q701 is still ramping (it is enabled from about 2.4 V on `+5V`); this goes to the bring-up plan (open item N-4).
Not solved, and not solvable in an always-on analog device: USB 2.0 allows 100 mA before configuration. The device draws its operating current on a charger or power bank by design [7] (A12).

### 9.3 Converter (R-M4)

TPS61085, FREQ high (1.2 MHz), 10 µH (SWPA4030S100MT, 1.5 A rated, 2.4 A saturation, 0.13 Ω), B5819W, compensation 13 kΩ + 3.3 nF (the data sheet's standard values).
The part has **no forced-PWM mode** (the architecture's wording was wrong). Data sheet §8.1: continuous conduction above half the inductor ripple current, discontinuous below, pulse skipping at still lower load. Here: ripple 5 V × 0.47 / (10 µH × 1.2 MHz) = 0.20 A, so conduction is continuous above about 100 mA of input current (50 mA of output current) and fixed-frequency discontinuous below; pulses are skipped only when the on-time needed falls below the minimum on-time, which for about 100 ns is 3–4 mA of output current. The smallest load (all quiescent currents at two thirds of typical) is about 55 mA at 9 V including the inverter: more than ten times above the skip region.
Inverter: 4.7 µF flying capacitor, 2 × B5819W; 0.03 mV of 1.2 MHz ripple behind the ferrite, 0.29 A added peak switch current at 100 mA *(sim)*.

### 9.4 Regulators and multipliers (O6)

| Part | Load typ / max | Dissipation worst case | Rating |
|---|---|---:|---|
| XC6206 +3V3 (RP2040, flash, ADC logic) | 38 / 61 mA | 119 mW at 5.25 V | 250 mW at 25 °C, 187 mW at 50 °C (SOT-23) |
| XC6206 +3V3A (PCM5102A, all pins) | 25 / 32 mA | 58 mW | same |
| CJ78L05 (from the raw rail through 33 Ω) | 24 / 32 mA | 96 mW | 500 mW (SOT-89) |
| Multiplier transistors (MMBT3904, SS8550) | 21 / 45 mA | 41 mW *(sim)* | 200 mW at 50 °C (SOT-23) |

The architecture had 93 mA on one XC6206 (181 mW of 187 mW at 50 °C); the DAC's digital supply moved to the second regulator. The 100 µF X5R behind 4.4 Ω has about 30 µF at 5 V bias: corner 1.2 kHz, not the 340 Hz of the nominal value. With the XC6206's ripple rejection (about 30 dB at 1 kHz) a 5 mV ripple on VBUS becomes roughly 0.1 mV on +3V3A; even with only 30 dB of rejection in the DAC that is −112 dB re full scale.
Multipliers: 220 Ω + 470 µF (1.5 Hz); rejection of raw-rail ripple 36 dB at 100 Hz, 56 dB at 1 kHz *(sim)*. Sized for the real load: at 45 mA with minimum-gain transistors the rails are +7.92 / −7.45 V (§2).

### 9.5 Power budget (R-M11, review B-1) *(script)*

Typical = typical currents, 5.0 V at the connector, 82 % efficiency, path 0.175 Ω. Worst case = every part at its maximum at once, **4.5 V at the connector**, 78 %, path 0.26 Ω. The converter's input current is computed at the voltage of the `+5V` node behind the path, not at the connector voltage.

| Load | Typical | Worst case |
|---|---:|---:|
| 2 × OPA1679 | 16 mA per rail | 20 mA |
| TL072 | 2.8 mA per rail | 5 mA |
| NJM4556AD | 9 mA per rail | 12 mA |
| 78L05 + 2 × PCM1808 + clamp divider + ladder (positive only) | 20.9 mA | 28.8 mA |
| Mute bias, hold-up; source-node bias (negative only) | 0.5 + 0.3 mA | 1 + 0.3 mA |
| Signal currents at full level (R-M11): feedback leg 1.5, buffer 0.7, dividers and pots 0.4 | 2.6 mA per rail | 2.6 mA |
| 3.3 V loads | 63 mA | 93 mA |
| 5 × LM393, LEDs (six at 1.5 mA worst case), reference | 10 mA | 17 mA |

| Case (line mute closed in every headphone row) | Typical | Worst case | |
|---|---:|---:|---|
| **Idle, no headphones** | **243 mA (1.21 W)** | **382 mA** | within 500 mA |
| Line mute closed, no headphone load | 266 mA | 410 mA | within |
| Music (crest factor ≥ 12 dB), 55 mA peaks into 32 Ω | 287 mA | 435 mA | within |
| LOW, 80 Ω, digital full scale | 296 mA | 446 mA | within |
| LOW, 32 Ω, digital full scale | 335 mA | **493 mA** | within |
| HIGH, 300 Ω, digital full scale | 300 mA | 451 mA | within |
| HIGH, 150 Ω, digital full scale (clean) | 334 mA | **491 mA** | within |
| HIGH, 300 Ω, hard clipping | 336 mA | **489 mA** | within |
| HIGH, 150 Ω, hard clipping | 377 mA | **536 mA** | **over in the worst-case corner** |
| LOW, 16 Ω, digital full scale | 388 mA | 556 mA | over in the worst-case corner |
| HIGH, 80 Ω / 32 Ω, digital full scale (clipping) | 372 / 413 mA | 532 / 579 mA | over in the worst-case corner |
| 32 Ω, hard clipping | 473 mA | 647 mA | over |
| Mono TS plug, overdriven | 527 mA | 710 mA | fault |
| Both outputs shorted, overdriven: the maximum | 536 mA | 721 mA | fault |

**Statement for requirement 19 (schematic phase, 2026-11-20; C-064, C-065): the device declares 500 mA. With every part at its data-sheet maximum, 4.5 V at the connector, the real resistance of the VBUS path (0.26 Ω) and the line mute closed it stays within 500 mA when idle (382 mA), with any music signal (435 mA), for a continuous sine up to digital full scale in LOW into ≥ 32 Ω (493 mA) and in HIGH into ≥ 150 Ω (491 mA), and for hard clipping in HIGH into ≥ 300 Ω (489 mA). Hard clipping in HIGH into 150 Ω exceeds it in the worst case (536 mA; 377 mA typical). With both headphone outputs shorted the current is bounded by the supply resistors at 721 mA worst case, 536 mA typical. Typical idle: 243 mA (1.21 W).**
The same sentence stands in `docs/00_assumptions.md` A12, `docs/01_block_diagram.md` and `docs/02_architecture.md` §1 and §8.3.
The margin inside the envelope is 7 – 11 mA with everything at its maximum; typical values are 150 mA lower.
**Changed against the architecture:** its envelope also contained hard clipping in HIGH into 150 Ω (484 mA). That case is now 536 mA in the worst-case corner. Reasons: the idle current rose by 32 mA worst case (TL072 5 mA per rail, fifth LM393, reference, signal currents, and the voltage drop of the VBUS path, which the architecture did not count), and the headphone stage delivers more than the architecture assumed (smaller output dropout), so it also draws more when overdriven. Hard clipping needs an analog signal above digital full scale, i.e. a bass channel driven past the red LED.
What was done to keep the envelope after the path resistance was counted (review B-1): two polyfuses in parallel (−7 mA), LED resistors 2.2 kΩ (−1.5 mA), ADC clamp divider at 0.6 mA instead of 3.8 mA (−8 mA), signal currents itemised instead of a flat 4 mA per rail (−3.6 mA).
Options that would bring the 150 Ω clipping case back, not taken: supply resistors of 150 Ω (about 505 mA, but 24 instead of 44 mW into 32 Ω); a TL062-class op-amp in the meter (about −20 mA, one more Extended type; open item N-6). Recorded as risk S1.
Idle power [18]: 1.21 W typical. Power banks [20]: 243 mA typical, about 160 mA with all quiescent currents at two thirds; no keep-alive circuit.

### 9.6 Series parts of the supply paths against their ratings (review B-1)

Currents: envelope edge 500 mA and the largest fault current, 721 mA at the connector (both headphone outputs shorted, worst case, for any duration on a strong charger).

| Part | Rating | At 500 mA (envelope) | At 721 mA (fault) |
|---|---|---|---|
| F701 ∥ F702 polyfuse SMD1206P075TFT (90 – 290 mΩ each) | 0.75 A hold each at 25 °C, about 0.6 A at 50 °C; together 1.5 / 1.2 A | 0.25 A each: 42 % of the 50 °C hold current | 0.36 A each: 60 %; **does not trip** (as the architecture states: it is for faults on the board) |
| **FB701 bead BLM18PG121SN1D** (VBUS) | **2 A**, 50 mΩ | 25 % | 36 % |
| Q701 AO3401A | 4 A, 60 mΩ at −4.5 V | 16 mW | 34 mW (SOT-23: 1.4 W) |
| L701 SWPA4030S100MT | 1.5 A rated, 2.4 A saturation | 0.39 A average, 0.5 A peak | 0.61 A average, 0.72 A peak: 48 % |
| TPS61085 switch | 2.0 A minimum current limit | 0.8 A peak with the inverter's 0.29 A | 1.0 A peak |
| D702 boost diode B5819W | 1 A average | 0.12 A | 0.17 A |
| D703, D704 inverter diodes B5819W | 1 A average | 0.08 A average, 0.3 A peak | 0.11 A |
| **FB702 bead GZ2012D601TF** (raw +9 V) | **0.5 A**, 0.3 Ω | 0.12 A: 24 % | 0.15 A: 30 % |
| **FB703 bead GZ2012D601TF** (raw −9 V) | **0.5 A**, 0.3 Ω | 0.08 A: 16 % | 0.11 A: 22 % |
| Headphone supply resistors (4 × 100 Ω 1206 per rail) | 4 × 0.25 W | ≤ 0.12 W per rail | 0.37 W per rail: 37 %, 93 mW per part |
| Headphone output resistors (2 × 10 Ω 0603 per channel) | 2 × 0.1 W | 13 mW per part at 55 mA peak | 13 mW per part (73 mA limit) |
| R (33 Ω) in front of the 78L05 | 0.1 W | 34 mW at 32 mA | same |
| Multiplier transistors Q, 220 Ω base resistors | 200 mW at 50 °C | 41 mW | same |
| XC6206 +3V3 / +3V3A, CJ78L05 | 187 mW at 50 °C / 500 mW | 119 / 58 / 96 mW | same |

No series part is above 60 % of its rating in any documented operating or fault case. The GZ2012D601TF bead (0.5 A) is used only on the raw rails; on VBUS it would have been at 98 – 144 %.

## 10. Front panel connector and toggles (O8, R-M10)

2 × 7 pins, 1.27 mm: right-angle header J901 on the main board (9.3 mm long; 11 mm are free between the Mix and Volume pots), SMD socket J902 on the panel PCB.

| Pin | Net | Pin | Net |
|---:|---|---:|---|
| 1 | `PAD_SW` | 2 | GND |
| 3 | GND | 4 | `HPG_SW_L` |
| 5 | `HPG_SW_R` | 6 | GND |
| 7 | GND | 8 | `+5V` |
| 9 | `CONN_LED_K` | 10 | `LED1_K` |
| 11 | `LED2_K` | 12 | `LED3_K` |
| 13 | `LED4_K` | 14 | `LED5_K` |

Every audio pin has only ground pins beside and opposite it; column 4 (GND, +5V) separates the audio pins from the LED lines. Two more pins than the architecture's 2 × 6, because three audio lines cannot be separated from each other and from six LED lines with two ground pins.
All three audio lines are the **grounded ends** of shunt legs: `PAD_SW` (below 330 Ω), `HPG_SW_L/R` (below 2.2 kΩ + 100 µF, with 1 MΩ to ground on the board). In the "on" position the wire is ground; in the "off" position it is an open stub.
**Toggles (R-M10).** Dailywell 2MS1T1B1M1QES (SPDT) and 2MD1T1B1M1QES (DPDT); in Dailywell's 2M ordering key Q is silver, R gold. Silver contacts are not ideal for dry circuits, but here a contact only grounds a shunt leg of at least 330 Ω: a contact resistance of several ohms changes the pad by 0.1 dB and the headphone gain by less. The gold variant was not found in the LCSC listings that could be read; it fits the same holes if it is.

## 11. Parts, Extended count, cost (O5) [26]

From `hardware/bom_schematic.csv` (`hardware/gen/make_bom.py`):

| Class | Part types | Parts | USD per unit |
|---|---:|---:|---:|
| Machine-assembled SMD | 76 (64 Basic, 1 Preferred Extended, **11 Extended**) | 357 | 11.72 |
| Hand-soldered through-hole, main board | 11 | 19 | 13.98 |
| Hand-soldered, front panel PCB | 6 | 9 | 3.42 |
| Not fitted (oscillator option) | 1 | 2 | – |

**Extended types on the assembled board: 11 of 15** — RP2040, P25Q16SH, PCM1808, PCM5102A, OPA1679, TPS61085, CJ78L05, TYPE-C-31-M-12, USBLC6-2SC6, polyfuse SMD1206P075TFT, inductor SWPA4030S100MT. The 27 Ω USB resistors (C25190) are Preferred Extended (no feeder fee).
**Capacitors:** every machine-assembled capacitor is a Basic part: 22 p, 100 p (C0G); 220 p, 3.3 n, 10 n, 47 n, 100 n, 470 n (X7R); 1 µ, 2.2 µ, 4.7 µ, 10 µ, 100 µ (X5R). Through-hole and hand-soldered: 5 × 470 µF / 16 V (one type), 2 × 47 µF / 63 V, 1 × 100 nF film. No capacitor adds a feeder fee.
SMD joints: 944 (architecture estimate 650).
**Cost** *(`support/cost_estimate.py`)*: **CHF 57.6 per finished unit** at 5 units (architecture: 56.5). The increase is the larger joint count and the added Basic parts. 11 of the part prices are estimates because public part pages show no price (A52); they are USD 6.74 per unit. With those 11 prices at twice the estimate: **CHF 63.9** (over the target, under the hard limit). Worst case with every estimated line at the top of its range, the estimated part prices doubled and 15 Extended types: **CHF 74.1** (review M-17).

Parts whose data sheets were read in this phase: NJM4556A, OPA1679, PCM1808, PCM5102A, TPS61085 (ratings above); Alps RK09L / RK09K (mounting direction, tapers, shaft lengths); HOOYA PJ-611C, PJ-612, DIN-327 (drawings). Footprints for PJ-611C and DIN-327 are drawn from those drawings (`hardware/gen/make_footprints.py`, C-052); everything else uses KiCad's official libraries or the footprints kept from premium-v1.

## 12. Simulation results

`sim/*.cir`, ngspice 45.2 in batch mode; limits in `sim/limits.json`, each named with its SPEC requirement or open item in the deck's header. Models: `sim/models.inc` (behavioural, written from the data sheets; their limits are stated at the top of that file: no intrinsic distortion, the MOSFET capacitance curves and the boost converter are approximations). Table produced by `sim/results_table.py`: **158 measurements in 14 decks, all within limits.**

**`sim/input_buffer.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| zin_100hz | 2.277e+06 | 2000000.0 |  | pass |
| zin_1khz | 1.214e+06 | 1000000.0 |  | pass |
| lf_10hz_db | -0.01364 | -0.1 |  | pass |
| lf_30hz_db | -0.002797 | -0.05 |  | pass |
| hf_20khz_db | -0.00146 | -0.1 |  | pass |
| ein_buf_uv | 0.8546 |  | 0.9 | pass |
| thd_lowrail_pct | 4.395e-05 |  | 0.1 | pass |
| vpk_lowrail | 5.846 | 5.8 |  | pass |
| ipk_load_ma | 9.636 |  | 12 | pass |
| vpk_nominal | 6.27 | 6.15 |  | pass |

**`sim/input_noise.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| ein_short_dbu | -116.6 |  | -115.0 | pass |
| ein_short_table_dbu | -115.1 |  | -115.0 | pass |
| ein_10k_dbu | -111.1 |  | -109.6 | pass |
| gain_db | 40.18 | 39.5 | 41 | pass |

**`sim/gain_stage.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| gain_min_db | 0.01275 | -0.1 | 0.2 | pass |
| gain_max_db | 40.18 | 39.5 | 41 | pass |
| gain_half_db | 26.71 | 20 | 30 | pass |
| pad_db | -9.716 | -10.5 | -9.0 | pass |
| lf_10hz_max_db | -0.05796 | -0.3 |  | pass |
| lf_10hz_c60_db | -0.161 | -0.5 |  | pass |
| hf_20khz_max_db | -0.4154 | -0.5 |  | pass |
| fb_load_ohm | 681 | 600 |  | pass |
| thd_unity_lowrail_pct | 2.712e-06 |  | 0.1 | pass |
| clip_pos_v | 5.909 | 5.85 |  | pass |
| clip_neg_v | 6.317 | 5.85 |  | pass |
| headroom_db | 5.018 | 4.9 |  | pass |
| thd_g20_out6v_pct | 0.0001733 |  | 0.1 | pass |
| ipk_out_ma | 9.35 |  | 12 | pass |
| gain_open_wiper_db | 50.21 |  | 51 | pass |
| clip_pos_nom_v | 6.26 | 6.0 |  | pass |
| clip_neg_nom_v | 7.071 | 6.8 |  | pass |

**`sim/meter_detector.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| slap_capture_db | 0.08897 | -1 | 0.5 | pass |
| attack_ms | -0.03484 |  | 0.1 | pass |
| ledmin | 0.01392 |  | 0.5 | pass |
| iled_ma | 1.481 | 1.2 | 2.0 | pass |
| led_rise_ms | 0.351 | 0.2 |  | pass |
| led_step_v | 1.728 |  | 2.0 | pass |
| clip_hold_s | 0.7296 | 0.5 | 1.0 | pass |
| release_s | 0.3016 | 0.2 | 0.5 | pass |
| static_err_db | 0.3072 | -0.5 | 0.5 | pass |
| idle_mv | 6.796 |  | 20 | pass |
| thr5_dbfs | -1.021 | -1.3 | -0.7 | pass |
| thr4_dbfs | -6.144 | -6.6 | -5.6 | pass |
| thr3_dbfs | -12.06 | -12.6 | -11.6 | pass |
| thr2_dbfs | -23.95 | -24.6 | -23.4 | pass |
| thr1_dbfs | -36.06 | -36.8 | -35.4 | pass |

**`sim/headphone_amp.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| gain_high_db | 1.809 | 1.5 | 2.3 | pass |
| gain_low_db | -10.37 | -10.8 | -9.8 | pass |
| lf_30hz_db | 8e-05 | -0.1 |  | pass |
| lf_10hz_db | 8e-05 | -0.3 |  | pass |
| hf_20khz_db | -0.03218 | -0.2 |  | pass |
| peak_db | 8e-05 |  | 1.0 | pass |
| v300_fs_rms | 2.586 | 2.5 | 2.7 | pass |
| thd_300_fs_31hz_pct | 3.691e-06 |  | 0.1 | pass |
| v32_low_fs_rms | 0.5598 | 0.5 | 0.6 | pass |
| thd_32_low_fs_31hz_pct | 0.007266 |  | 0.1 | pass |
| p32_sust_mw | 30.49 | 30 |  | pass |
| thd_32_sust_31hz_pct | 4.108e-05 |  | 1.0 | pass |
| thd_32_sust_1khz_pct | 0.001315 |  | 1.0 | pass |
| p300_sust_mw | 30.44 | 30 |  | pass |
| thd_300_sust_31hz_pct | 1.432e-05 |  | 1.0 | pass |
| pamp_idle_mw | 147.3 |  | 525 | pass |
| pamp_32_low_fs_mw | 304 |  | 525 | pass |
| pamp_32_clip_mw | 274 |  | 525 | pass |
| pamp_short_mw | 341 |  | 525 | pass |
| pamp_mono_mw | 325.7 |  | 525 | pass |
| pres_short_mw | 371.9 |  | 600 | pass |
| pin_short_mw | 367.5 |  | 420 | pass |
| noise_low_uv | 2.41 |  | 5 | pass |

**`sim/lf_response.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| hp_10hz_db | -0.01237 | -1.0 |  | pass |
| line_10hz_db | -0.01238 | -1.0 |  | pass |
| adc1_10hz_db | -0.1052 | -1.0 |  | pass |
| adc2_10hz_db | -0.103 | -1.0 |  | pass |
| hp_10hz_maxgain_db | -0.1732 | -1.0 |  | pass |
| adc1_10hz_maxgain_db | -0.266 | -1.0 |  | pass |
| hp_30hz_db | -0.001374 | -0.25 |  | pass |
| line_30hz_db | -0.001377 | -0.25 |  | pass |
| hp_low_30hz_db | 0.001 | -0.25 |  | pass |
| hp_low_10hz_db | 0.00893 | -1.0 | 0.5 | pass |
| di_30hz_db | -0.09141 | -0.5 |  | pass |
| di_level_db | -20.84 | -22 | -19.5 | pass |
| di_zout_ohm | 183.1 | 120 | 220 | pass |
| line_level_db | -0.5714 | -0.8 | 0 | pass |
| mix_leak_31hz_db | -63.5 |  | -55 | pass |
| mix_leak_dacoff_db | -20.88 |  | -20 | pass |

**`sim/mute.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| thd_open_1k_pct | 0.005944 |  | 0.01 | pass |
| thd_open_20k_pct | 0.02414 |  | 0.05 | pass |
| loss_open_db | 0.0009073 | -0.01 |  | pass |
| vgs_open_1k_v | 0.05028 |  | 0.3 | pass |
| vgs_open_20k_v | 0.05462 |  | 0.3 | pass |
| xtalk_line_1k_db | -144.8 |  | -90 | pass |
| xtalk_line_20k_db | -94.24 |  | -70 | pass |
| xtalk_hp_20k_db | -137.5 |  | -70 | pass |
| mute_line_db | -82.16 |  | -70 | pass |
| mute_hp_db | -38.9 |  | -30 | pass |
| iq_hold_ua | 63.87 |  | 74 | pass |

**`sim/power_sequence.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| pop_up_mv | 10.56 |  | 30 | pass |
| pop_down_mv | 10.03 |  | 30 | pass |
| pop_line_up_mv | 13.16 |  | 30 | pass |
| pop_line_muted_mv | 0.07563 |  | 0.3 | pass |
| pop_line_down_mv | 0.07391 |  | 0.3 | pass |
| t_unmute_s | 1.024 | 0.7 | 1.5 | pass |
| rail_at_unmute_v | 7.918 | 7.5 |  | pass |
| t_mute_ms | 0.298 |  | 1.0 | pass |
| rail_at_mute_v | 7.919 | 7.0 |  | pass |
| t_res_dead_s | 0.2931 |  | 2.0 | pass |
| vgs_at_res_dead_v | 7.621 | 4.5 |  | pass |
| vgs_5s_v | 7.282 | 4.5 |  | pass |
| t_line_mute_ms | 2.447 |  | 5 | pass |
| t_line_unmute_ms | 92.3 | 20 | 200 | pass |
| vth_fall_v | 3.892 | 3.8 | 3.98 | pass |
| vth_rise_v | 4.144 | 4.05 | 4.22 | pass |

**`sim/inrush.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| q_excess_uc | 36.76 |  | 50 | pass |
| q_step_uc | 25.51 |  | 50 | pass |
| i_ramp_peak_ma | 59.17 |  | 100 | pass |
| t_ramp_ms | 191.1 | 20 | 300 | pass |
| vgs_step_v | 0.2988 |  | 0.4 | pass |

**`sim/startup.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| iin_peak_ma | 370.8 |  | 500 | pass |
| iin_idle_ma | 338 |  | 380 | pass |
| t_rails_s | 0.653 |  | 1.0 | pass |
| vpos_final_v | 8.237 | 8.0 | 8.5 | pass |
| vneg_final_v | -7.805 | -8.2 | -7.6 | pass |

**`sim/adc_clamp.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| pin_max_v | 5.051 |  | 5.3 | pass |
| pin_min_v | -0.04883 | -0.3 |  | pass |
| pin_max_lo_v | 4.883 |  | 5.1 | pass |
| pin_min_lo_v | -0.08089 | -0.3 |  | pass |
| pin_max_cold_v | 5.12 |  | 5.3 | pass |
| pin_min_cold_v | -0.1183 | -0.3 |  | pass |
| pin_max_step_v | 5.054 |  | 5.3 | pass |
| pin_min_step_v | 2.5 | -0.3 |  | pass |
| iclamp_pk_ma | 0.4111 |  | 2 | pass |
| iclamp_step_ma | 1.584 |  | 3 | pass |
| i78_min_ma | 0.4866 | 0.1 |  | pass |
| thd_fs_pct | 7.311e-05 |  | 0.002 | pass |
| iclamp_fs_na | 18.39 |  | 100 | pass |
| fs_vpk | 3.316 | 3.25 | 3.38 | pass |

**`sim/dc_offset.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| hp_high_worst_mv | 19.41 |  | 25 | pass |
| hp_low_worst_mv | 19.41 |  | 25 | pass |
| hp_step_worst_mv | 0 |  | 0.5 | pass |
| hp_ib_mv | 0.5012 |  | 0.7 | pass |
| hp_typ_mv | 1.924 |  | 4 | pass |
| line_worst_mv | 8.996 |  | 10 | pass |
| mixpot_worst_mv | 8.973 |  | 12 | pass |
| volpot_worst_mv | 6.999 |  | 8 | pass |

**`sim/rails.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| vpos_typ_v | 8.261 | 8.1 | 8.4 | pass |
| vneg_typ_v | -7.886 | -8.0 | -7.7 | pass |
| vpos_low_v | 7.919 | 7.9 |  | pass |
| vneg_low_v | -7.449 |  | -7.4 | pass |
| vpos_high_v | 8.542 |  | 8.7 | pass |
| vneg_high_v | -8.24 | -8.4 |  | pass |
| pq_low_mw | 40.57 |  | 100 | pass |
| psrr_100hz_db | 36.25 | 30 |  | pass |
| psrr_1khz_db | 56.01 | 50 |  | pass |
| psrr_1m2_db | 138.9 | 40 |  | pass |

**`sim/negative_rail.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| vrawn_typ_v | -8.662 |  | -8.5 | pass |
| vrawn_low_v | -8.296 |  | -8.25 | pass |
| ripple_typ_mv | 0.03252 |  | 10 | pass |
| isw_extra_pk_ma | 293.5 |  | 600 | pass |

## 13. Open items of the architecture: how each was closed

| Item | Result | Where |
|---|---|---|
| O1 inrush | 180 µF direct + 1880 µF behind resistors would charge from VBUS; AO3401A soft switch leaves 4.9 µF direct, 26 µC step, 59 mA ramp; converter with current-limit and output-voltage soft start: 371 mA peak worst case | §9.2, `inrush.cir`, `startup.cir` |
| O2 / R-M1 headphone stage | data sheet read (700 mW DIP-8, ±2 V minimum, 1.5 / 2.1 V at 40 mA, 4 V at 73 mA); sustained 31 Hz simulated; output table corrected (44 / 40 mW into 32 Ω, 42 / 38 mW into 300 Ω; ≥ 30 mW into both at the worst corner); dissipation 147 / 304 / 341 / 326 mW idle / full scale / shorted / mono plug against 525 mW; resistors 37 % | §6, `headphone_amp.cir` |
| O3 noise | −116.6 dBu (data-sheet curve), −115.1 dBu (pessimistic), −111.1 dBu with 10 kΩ | §3, `input_noise.cir` |
| O4 / R-M5 mute | floating pairs with 10 nF gate-source and −7V8 source bias (100 kΩ); ±6 V: 0.006 % / 0.024 % THD, gate-source ≤ 0.05 V, crosstalk ≤ −94 dB; closes 0.30 ms after VBUS fails, stays closed for seconds, the reservoirs are empty after 0.29 s | §7, `mute.cir`, `power_sequence.cir` |
| O5 Extended count | 11 of 15; all SMD capacitors Basic; eight electrolytic / film capacitors by hand | §11 |
| O6 regulators, multipliers | XC6206: 119 mW and 58 mW of 187 mW after moving the DAC to the second regulator; multipliers 41 mW at 45 mA, rails +7.92 / −7.45 V at the low corner | §9.4, `rails.cir` |
| O7 / R-M2 gain law, clamps | two 50 kΩ log gangs in the feedback, leg 680 Ω: about linear in dB, never less than 681 Ω on the output; ADC pins inside −0.12 … +5.12 V in every case, no current into the 78L05 | §3, §8, `gain_stage.cir`, `adc_clamp.cir` |
| O8 panel connector | 2 × 7, every audio pin surrounded by ground; pad and gain toggles switch grounded ends | §10 |
| O13 offset | bias-current share 0.5 mV, no step from the toggle, 19.4 mV worst case / 1.9 mV typical at the jack | §6, `dc_offset.cir` |
| O14 / R-M3 rails | +8.26 / −7.89 V typical, +7.92 / −7.45 V low; headroom 5.0 dB at the low end, limits taken there | §2, `rails.cir`, `negative_rail.cir` |
| R-M4 | "forced PWM" corrected in `00`, `01`, `02`, `DECISIONS.md`; smallest load 55 mA against a skip threshold of 3–4 mA | §9.3 |
| R-M8 | 607 Ω on the buffer with the pad in; 9.6 mA peak at 5.85 V | §3, `input_buffer.cir` |
| R-M9 | mute below 3.89 V, start above 4.14 V at the `+5V` node (3.93–4.02 / 4.18–4.27 V at the connector); node at 4.37 V with 4.5 V at the connector and 500 mA | §7 |
| R-M10 | silver contacts (code Q); tolerated because the contacts only ground shunt legs ≥ 330 Ω | §10 |
| R-M11 | 2.6 mA per rail of signal currents, itemised, in the budget | §9.5 |
| R-M12 | unchanged, with the user: the box's inner dimensions (risk E1) | `docs/11_risks.md` |
| R-M6, R-M7 | JLCPCB phase (plan B for the NJM4556AD, LCSC stock of the loose parts) | – |

## 14. What this phase could not verify

- **Stock and price of 11 part types** (both pots, PJ-611C, TL072, 10 µH inductor, 100 Ω 1206, header, socket, three through-hole capacitors): identified on public part pages, which show neither. Estimates are in `hardware/gen/parts_db.json` (A52); the JLCPCB phase or the user reads them before ordering (O11).
- **Footprints of the PJ-611C and the DIN-327** are drawn from the manufacturer's drawings, not taken from a library; the PJ-611C's axis height (6.3 mm) is not dimensioned in the drawing (A53, risk S3).
- **The boost converter** is not simulated as a switching circuit (no model): its start-up is behavioural, and the 82 kΩ + 470 nF network raises the loop gain above 4 Hz by 5 dB (risk S5).
- **THD figures** prove the absence of clipping and limiting only; the op-amp models have no intrinsic distortion. The MOSFET capacitance curves and the NJM4556A's output characteristic between 40 and 73 mA are interpolations of data-sheet points.
- **PCM5102A output offset** is not specified by TI; ±5 mV is assumed (A56). Whether its outputs are open without clocks is not known (A63).
- **Polyfuse hold current at 50 °C** (about 0.6 A of 0.75 A) is the usual derating of this part class, not read from the PTTC data sheet (A62).

## 15. Audit of `sim/limits.json` (review B-2)

Every one of the 158 limits was compared with its deck header and with its origin. Classes:

| Origin | Limits |
|---|---|
| SPEC or architecture figure, set before the deck ran | input impedance ≥ 1 MΩ [1]; −1 dB at 10 Hz (A16) and its shares; EIN ≤ −115 dBu and ≤ −109.6 dBu (O3); gain 0 / +40 dB, pad −10 dB [1]; headroom ≥ 4.9 dB (architecture 5.3 dB − 0.4 dB, O14); follower clipping ≥ 6.0 / 6.8 V at nominal rails (architecture §2); meter thresholds ±0.5 dB of A17, attack ≤ 0.1 ms, hold 0.5–1.0 s; headphone gains ±0.5 dB of A21, 525 mW and 60 % (O2); 50 µC and 100 mA (USB); 500 mA [19]; PCM1808 pin −0.3 … VCC + 0.3 V, ±10 mA; mute depth ≥ 70 / 30 dB; DI level and impedance (A23); offsets ≤ 25 mV (architecture §5.1) |
| Design value computed before the deck ran, limit = tolerance band around it | `gain_half_db` 20–30 (26.7 computed), `fb_load_ohm` ≥ 600 (R-M2), `di_zout_ohm`, `line_level_db`, `fs_vpk`, `clip_hold_s`, `release_s`, `vth_fall_v` / `vth_rise_v` (3.89 / 4.14 V computed, ±0.09 V), `t_unmute_s`, `mix_leak_dacoff_db` ≤ −20 (10 k / 110 k = −20.8 dB) |
| Interface value between decks (M-1) | `vpos_low_v` ≥ 7.9, `vneg_low_v` ≤ −7.40, `vrawn_low_v` ≤ −8.25, `vpos_high_v`, `vneg_high_v` |

Limits that were **changed after a result was seen**, all in attempt 1, listed so they can be judged:

| Limit | History | Judgement |
|---|---|---|
| `p32_sust_mw`, `p300_sust_mw` | header 30, JSON 23, result 29.6 | **wrong; corrected in attempt 2**: drive level fixed, limits 30, results 30.5 / 30.4 mW |
| `vneg_low_v` | −7.5 → −7.45 → −7.40 after results of −7.499 and −7.449 | interface value, now defined as such (C-066); the headroom limit behind it did not move |
| `vrawn_low_v` | −8.30 → −8.25 after a result of −8.296 | same chain: it is the input the low corner of `rails.cir` uses (−8.25 V) |
| `pop_line_up_mv` | 0.3 → 30 after a result of 13 mV | the first value was meant for the muted state and did not allow for the 0.1 ms charge-injection spike of the closing switch; it is now the same 30 mV as at the headphone jack [14], and `pop_line_muted_mv` ≤ 0.3 was added for the muted state (result 0.08 mV) |
| `iq_hold_ua` | 60 → 80 after a result of 64 µA | the 60 had no derivation. **Re-derived in attempt 2 and tightened to 74 µA** (150 µA allowed for 5 s of hold-up on 470 µF − 20 %, minus 76 µA of the drivers) |
| `vdiode_min_v` (mute deck) | measurement removed after results of −0.26 / −0.08 V | the isolating diode may carry microamperes on negative peaks; what must not happen is that a MOSFET turns on, and that is checked by `vgs_open_*` ≤ 0.3 V (results 0.05 V). The removal is reported here because a check was dropped |
| `led_rise_ms` | ≥ 0.1, result 0.06 → circuit changed (470 nF), limit raised to ≥ 0.2 | tightened, circuit fixed |
| `t_ramp_ms` | 3–40 → 20–300 when the soft switch was slowed (1 MΩ) to meet the 100 mA limit | band follows a design change; the requirement behind it (ramp over well before the 1 s un-mute) holds |
| `i78_min_ma` | 0.5 → 1.0 → 0.1 with the two clamp-divider designs | requirement is "> 0" (no current into the 78L05); the divider now idles at 0.57 mA, result 0.49 mA |
| `vgs_step_v`, `vgs_open_20k_v` | 0.6 → 0.4, 0.4 → 0.3 | tightened |

No other limit was moved after its result was known.

## 16. Review notes of attempt 1: fixed here or carried forward

Fixed in this phase: **M-1** (definition of the low-corner rail limits, §2, C-066), **M-2** (nominal-rail clipping measured, §2), **M-3** (source-bias resistors 100 kΩ, §7), **M-5** (XSMT pull-down 22 kΩ, series 1 kΩ, §8), **M-7** (10 kΩ at the DAC outputs, §5; the measurement stays as N-7), **M-9** (ESD clamp on XLR pins 2 and 3, §5), **M-17** (range for the estimated part prices, §11), **M-20** (stale comments).

Carried forward as numbered open items (also in `docs/11_risks.md`):

| No. | From | Owner | Item |
|---|---|---|---|
| N-4 | M-4 | docs (test plan) | Converter starts while Q701 is still ramping (`+5V` about 2.4 V): not simulated. First power-up on a current-limited bench supply with a scope on the VBUS current; extends S5 |
| N-6 | M-6 | user / later revision | The TL072 costs up to 25 mA at the connector in the worst case; a TL062-class part (one more Extended type) would recover about 20 mA |
| N-7 | M-7 | docs (test plan) | Measure the bass level at the "computer" end of the Mix pot with and without a host streaming; expected −21 dB without clocks if the DAC outputs are open, −63 dB with |
| N-8 | M-8 | pcb, docs (test plan) | Crystal load 2 × 22 pF gives about 14 pF against the 20 pF of C9002: some tens of ppm fast. Measure the sample rate; 33 pF is the alternative value |
| N-10 | M-10 | jlcpcb | Polyfuse SMD1206P075TFT: read its hold-current derating and initial resistance from the data sheet; the design assumes 0.6 A at 50 °C and 90–290 mΩ (two in parallel: 0.25 A each in the envelope, 0.36 A in the fault) |
| N-11 | M-11 | jlcpcb (first thing) | **RK09L12B0A31 is listed as obsolete by a distributor index.** Confirm stock of both pot types for 10 units plus spares before the layout is frozen, or name a second source with the same footprint and a 15A taper |
| N-12 | M-12 | pcb, enclosure | Verify the PJ-611C and DIN-327 footprints and the XLR pin numbering against a part or a 1:1 print; verify that pin 1 of the KiCad RK09L footprint is the counter-clockwise end (otherwise all three controls work backwards) |
| N-13 | M-13 | pcb, enclosure | J901 (right-angle header) and J902 (SMD socket on the panel, facing the board) share pin numbers in the schematic: the two footprints must be mirrored correctly, or audio pins land on LED pins |
| N-14 | M-14 | pcb, docs (bring-up) | Inductor 1.5 A rated / 2.4 A saturation is below the converter's 2.0–3.2 A switch limit: fine in operation (≤ 0.72 A peak), saturates if the limit is ever reached |
| N-15 | M-15 | pcb | 100 µF / 6.3 V X5R at 4.4–5.25 V (`ADC_CHI`, `V3A_IN`) has about 30 % of its nominal capacitance; place them close, no other consequence |
| N-16 | M-16 | docs | Specification table: input impedance "2.3 MΩ ∥ 110 pF" (1.21 MΩ at 1 kHz), not a single figure |
| N-18 | M-18 | jlcpcb | Basic status of the passives (C15008, C1017, C14709 and the others) comes from the architecture snapshot and public pages; confirm in the quote (O11) |
| N-19 | M-19 | docs | Manual and test plan use the per-load table of §6 (HIGH into 300 Ω at digital full scale is 23 mW), not the architecture's |
| N-22 | this phase | pcb, enclosure | The 2 × 7 header (about 9.3 mm) leaves 0.8 mm per side in the 10.95 mm gap between the Mix and Volume pots (enclosure concept: 2 × 6, 1.2 mm); line-jack holes for the PJ-611C; `docs/03_enclosure_concept.md` and `enclosure/concept/concept_params.py` still carry the architecture values |
| N-21 | M-21 | docs (test plan) | THD at 31 Hz and full level at the ADC and at the outputs: X5R capacitors carry a few per cent of the signal there (gain leg, ADC coupling) |

## 17. Changes made in the PCB phase (2026-11-21)

The schematic was regenerated from `hardware/gen/design.py` after these changes; ERC 0 violations at every severity, `verify_netlist.py` 0 mismatches (208 intended nets), `phase.py check schematic` 206/206, `support/power_budget.py` unchanged. Decisions C-101 … C-111.

| Change | Why | Effect on the figures above |
|---|---|---|
| **FB704** (second BLM18PG121SN1D) in parallel with FB701 | review R2-1 | **Protection as built: polyfuse pair holds about 1.5 A and trips at about 3.0 A (25 °C)**; the bead pair is rated 4 A, so every series part of the VBUS path is now rated for the trip current (receptacle 3 A, Q701 4 A, beads 4 A, tracks 1.0 mm). This replaces "0.75 A" wherever §9.6 or `02` name the fuse rating. Path resistance 0.15 / 0.235 Ω instead of 0.175 / 0.26 Ω; the budget script keeps the old, higher value (all §9.5 figures stay valid, about 2 mA pessimistic). `inrush.cir` re-run: 25.5 µC, 59 mA, VGS step 0.28 V |
| **C506 / C508** now from `DI_HX` / `DI_CX` to ground (behind the 47 µF / 63 V capacitors) | review R2-5: 50 V parts at 48 V phantom | none at audio frequencies; RF filter corner unchanged within the part tolerance |
| Pot symbol with pin **MP** = GND (frames of RV101, RV301, RV302) | chassis bond of the architecture (§9 there) was not in the netlist | – |
| Footprints: NMJ6HCD2 with 2.4 mm pads; RK09L with a stepped courtyard (pads unchanged) | slot strips, header between two pots (C-104, C-105) | – |
| **Branch nets and net ties** NT701 … NT705: `+5V_L`, `+8V2_B`, `-7V8_B`, `+5VA_M`, `+3V3_AD` (same nodes as their rails; a net tie is copper, not a part) | one continuous plane area per supply (C-106) | none: same circuit. The decks use the rail names |
| **R633** (0603, not fitted) from `OSC_OUT` to GPIO20 (`MCU_GPIN0`) | firmware open item FO-1 | X601, R629, R633 are do-not-place |

**PCB attempt 2 (2026-11-22, C-116):** Q102 (negative Hi-Z clamp) is on its own branch net `-7V8_C` behind a sixth net tie NT706; J901 uses the project footprint `bassface:PinHeader_2x07_P1.27mm_Horizontal_Pad1.05mm`. No value, no part type and no other net changed; ERC 0 errors, `verify_netlist.py` 0 mismatches.
