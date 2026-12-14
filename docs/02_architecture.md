# bass-(inter)face · prototype v1 — Architecture

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | 02 – Architecture decisions (SPEC deliverable 3) |
| Status | figures and parts brought into line with the schematic on 2026-11-20: the tables of §1, the statement for requirement 19 and the notes marked "Corrected by the schematic phase" replace the architecture-phase values; `docs/04_schematic_notes.md` is the reference |
| Phase / date | architecture · 2026-11-20, revision 3 after review attempts 1 and 2 (findings B1–B4, M1–M14; N-B1, N-M1–N-M8) |
| Replaces | the premium architecture, `git show premium-v1:docs/02_architecture.md` (about CHF 280 per unit) |

Numbers in square brackets are SPEC requirement numbers. Assumptions `Axx` are in `docs/00_assumptions.md`, decisions `C-xxx` in `DECISIONS.md`.
Stock, library type and price were read from the JLCPCB assembly library on 2026-11-20 with `support/jlc_parts.py`; anything else is marked as an estimate.

## 1. Result in one page

| Function | Choice | LCSC | JLCPCB library | Stock | USD |
|---|---|---|---|---:|---:|
| USB audio bridge | Raspberry Pi **RP2040**, TinyUSB UAC2 | C2040 | Extended | 70 138 | 1.08 |
| Program flash | Puya **P25Q16SH** 16 Mbit, SOP-8 | C7466814 | Extended | 14 853 | 0.29 |
| Crystal | 12 MHz 3225 | C9002 | Basic | 448 058 | 0.09 |
| ADC (2 ×, 4 channels) | TI **PCM1808** | C55513 | Extended | 45 686 | 0.63 |
| DAC | TI **PCM5102A** | C107671 | Extended | 7 636 | 1.49 |
| All small-signal op-amps (2 ×) | TI **OPA1679** quad, SOIC-14 | C2878631 | Extended | 2 518 | 0.96 |
| Headphone amplifier | Nisshinbo / JRC **NJM4556AD**, DIP-8, hand-soldered, 100 Ω (4 × 100 Ω 1206, Basic) in each supply rail | C2838125 | through-hole, not machine-assembled | 182 | 0.48 |
| Meter peak hold and buffer | ST **TL072CDT** (added by the schematic phase, C-054) | C6961 | Basic | not read | ≈ 0.10 |
| Meter comparators (3 ×), supervisor (2 ×) | **LM393** (five packages, C-056) | C7955 | Basic | 306 083 | 0.06 |
| Mute switches (8 ×) | **AO3400A** N-MOSFET | C20917 | Basic | 1 553 506 | 0.08 |
| Boost converter | TI **TPS61085** | C113659 | Extended | 22 417 | 0.55 |
| +5 V analog regulator | **CJ78L05**, SOT-89 | C2079 | Extended | 136 467 | 0.07 |
| 3.3 V regulators (2 ×) | Torex **XC6206P332MR** | C5446 | Basic | 426 795 | 0.14 |
| USB-C receptacle | HRO **TYPE-C-31-M-12** | C165948 | Extended | 488 538 | 0.19 |
| USB ESD protection | ST **USBLC6-2SC6** | C7519 | Extended | 26 183 | 0.16 |
| VBUS fuse (2 × in parallel) | PTTC **SMD1206P075TFT**, 0.75 A hold each, 90–290 mΩ | C545214 | Extended | 13 349 | 0.05 |
| VBUS bead | Murata **BLM18PG121SN1D**, 120 Ω, 2 A, 50 mΩ (C-065) | C14709 | Basic | 1 439 088 | 0.01 |
| Inrush switch | **AO3401A** P-MOSFET (C-057) | C15127 | Basic | 1 378 843 | 0.08 |
| Power inductor 10 µH | Sunlord **SWPA4030S100MT**, 1.5 A rated, 2.4 A saturation, 0.13 Ω | C38117 | Extended | not read | ≈ 0.07 |
| Schottky / signal diodes, transistors, reference | B5819W, BAV99, MMBT3904, SS8550, CJ431 | C8598, C2500, C20526, C8542, C3113 | Basic | > 100 000 each | 0.01–0.04 |

**11 Extended part types** on the assembled board (limit 15 [26]; counted from `hardware/bom_schematic.csv`: 76 machine-assembled types, 64 Basic, 1 Preferred Extended, 11 Extended, 357 parts). Through-hole and panel parts are in §11.

| Key figure | Value |
|---|---|
| Format | USB Audio Class 2.0, 24-bit, 48 kHz, 2 playback / 4 capture channels (A01, A03) |
| Analog rails | +8.26 V / −7.89 V typical, +7.9 / −7.4 V at the low end (boost 9.05 V); headphone amplifier on the raw +9.0 V / −8.6 V through 100 Ω per rail (+8.1 / −7.7 V idle) |
| Level reference | DAC full scale 2.1 V RMS on the mix bus; ADC full scale = 2.345 V RMS (3.316 V peak) at the analog node (1.0 dB above DAC full scale) |
| Headroom above ADC full scale | **5.0 dB with the rails at their low end, 5.5 dB nominal** (`04` §2; architecture figure: 5.3 dB), set by the positive input range of the follower stages; input accepts +15.2 dBu nominal (+14.6 dBu at the low end) |
| Equivalent input noise | ≤ −115 dBu, 20 Hz–20 kHz, input shorted; simulated −116.6 dBu with the data-sheet noise curve, −115.1 dBu with a pessimistic model |
| Current at the USB connector | Statement for requirement 19 (schematic phase, 2026-11-20; C-064, C-065): the device declares 500 mA. With every part at its data-sheet maximum, 4.5 V at the connector, the real resistance of the VBUS path (0.26 Ω) and the line mute closed it stays within 500 mA when idle (382 mA), with any music signal (435 mA), for a continuous sine up to digital full scale in LOW into ≥ 32 Ω (493 mA) and in HIGH into ≥ 150 Ω (491 mA), and for hard clipping in HIGH into ≥ 300 Ω (489 mA). Hard clipping in HIGH into 150 Ω exceeds it in the worst case (536 mA; 377 mA typical). With both headphone outputs shorted the current is bounded by the supply resistors at 721 mA worst case, 536 mA typical. Typical idle: 243 mA (1.21 W). |
| Board | one 4-layer board, 100 × 100 mm, all parts on top, lead-free HASL |
| Box | JLCMC extruded aluminium, 106 × 55 × 100 mm, part number K102-10655-H7-L100, PCB panels (`docs/03_enclosure_concept.md`) |
| **Cost per finished unit (5 units)** | **CHF 57.6** after the schematic phase (target ≤ 60, hard limit 80; architecture estimate CHF 56.5); CHF 63.9 if the 11 estimated part prices are twice the estimate; worst case CHF 74.1, §13 |

## 2. Levels and headroom [1, 3]

> **Corrected by the schematic phase (2026-11-20).** Rails are +8.26 / −7.89 V typical and +7.9 / −7.4 V at the low end; ADC full scale is 3.316 V peak (2.345 V RMS). **Headroom: 5.0 dB above ADC full scale at the low end, 5.5 dB nominal**, wherever this section says 5.3 dB. The negative clipping level of a follower at nominal rails is 7.07 V into a light load and 6.77 V into the 632 Ω of a closed line mute (the 6.8 V below assumed 2 kΩ); the positive side (6.27 V) limits in every case. Headphone amplifier figures: `04` §6. Reference: `docs/04_schematic_notes.md` §2, C-055, C-066.

One level plan for the whole device, so that the meter, the converters and the outputs agree. All limits below are computed from datasheet figures, not from "rail-to-rail":

- **OPA1679** (TI SBOS855): input common-mode range (V−) + 0.5 V … (V+) − 2 V; output swing (V−) + 0.8 V … (V+) − 0.8 V (2 kΩ load). On +8.2 V / −7.8 V: input **−7.3 … +6.2 V**, output **−7.0 … +7.4 V**.
- **NJM4556A** behind its 100 Ω supply resistors (§5): rails +8.1 / −7.7 V at idle, less under sustained load. A clean output is assumed to need 2.8 V between rail and output peak (the datasheet guarantees ±12 V on ±15 V into 2 kΩ, typical ±13.5 V; 2.8 V is a conservative assumption for 15–70 mA, to be confirmed: O2).

| Stage | Input limit (− / +) | Output limit (− / +) | Largest undistorted signal at its output | Above ADC full scale (3.35 V peak) |
|---|---|---|---|---|
| Input buffer, follower | −7.3 / **+6.2 V** | −7.0 / +7.4 V | 6.2 V peak = 4.38 V RMS = **+15.0 dBu** at the jack (positive input range) | – (before the gain control) |
| Pad, −10 dB, after the buffer | – | – | the stages behind it take the equivalent of +25 dBu at the jack | – |
| Gain stage, non-inverting ×1 … ×100 | −7.3 / +6.2 V (only relevant at ×1) | **−7.0** / +7.4 V | 7.0 V peak (6.2 V at ×1) | 6.4 dB (5.3 dB at ×1) |
| Mix followers | −7.3 / **+6.2 V** | −7.0 / +7.4 V | **6.2 V peak** | **5.3 dB** |
| Volume followers (also line drivers; load ≥ 630 Ω, §7) | −7.3 / **+6.2 V** | −7.0 / +7.4 V at 2 kΩ; into 630 Ω to be simulated | 6.2 V peak | 5.3 dB |
| Headphone amplifier | – | about ±4.9 V on signal peaks, less for sustained tones (§5) | 3.5 V RMS on peaks; 2.8 V RMS sustained into 300 Ω | own gain structure, §5 |

**Design value for [3]: 5.3 dB of analog headroom above ADC full scale in every stage of the monitor and recording chain, 6.4 dB above DAC full scale.** The limit is the positive input range of the OPA1679 followers (+6.2 V); negative peaks have 6.4 dB. The first attempt of this document claimed 7.5 dB from "±7.3 V rail-to-rail"; that ignored the input range and was wrong. The schematic phase derives `sim/limits.json` from this table: analog clipping not below 6.0 V peak (positive) and 6.8 V peak (negative) at the mix and volume follower outputs with the rails at their nominal values.

What the 5.3 dB means in use: the red LED lights at −1 dBFS; between "red on" and analog clipping there are 6.3 dB, so the converter always clips before any analog stage, and the analog monitor stays clean while the recording is already clipped.

Options for more headroom, considered and not taken:

| Option | Gain | Price | Verdict |
|---|---|---|---|
| Boost at 10 V (rails +9.2 / −8.8 V) | +1.3 dB (6.6 dB) | +27 mA worst-case idle; the 500 mA statement of §8.3 is left with under 10 mA of margin | rejected: [19] |
| ADC full scale only 0.4 dB above DAC full scale | +0.6 dB | the loopback of a full-scale playback could clip with resistor and converter gain tolerances (±0.3 dB) | rejected |
| Inverting stages instead of followers (no common-mode limit) | +1.1 dB | loopback channels would be polarity-inverted against the bass channel, or two more amplifier sections | rejected |
| OPA1642 / OPA2134 (input range to the positive rail) | about +1 dB | 2.5–4 times the price, 2 mA more per amplifier for the OPA2134 | rejected |

| Node | Level | Remark |
|---|---|---|
| Bass jack | +15 dBu maximum, with or without pad (corrected 2026-12-12: the pad sits behind the input buffer, which clips at +15.2 dBu; "+25 dBu" holds only for the stages behind the pad) | a passive bass delivers 0.1–1 V peak, an active one up to about 4 V peak |
| `BASS_PRE` → ADC ch 2 | 4.2 V RMS (+14.7 dBu) at the **buffer output, before the pad** = 0 dBFS | fixed, independent of Gain and pad; the converter clips 0.3 dB before the buffer does |
| DI tap | buffer output, before the pad (same node as `BASS_PRE`) | −20 dB to the XLR; independent of Gain and pad |
| `BASS` (gain stage output) → ADC ch 1, meter, Mix pot | **2.37 V RMS (3.35 V peak) = 0 dBFS** | red LED at −1 dBFS |
| DAC output | 2.1 V RMS at 0 dBFS, ground-centred | reads −1 dBFS on the loopback channels with Mix at "computer" |
| `MIX_L/R` → ADC ch 3/4 | 2.37 V RMS = 0 dBFS | tapped at the mix follower outputs, before Volume |
| Line outputs | 2.1 V RMS (+8.7 dBu) open-circuit at digital full scale, Volume fully up; **+15.0 dBu maximum** (6.2 V peak), +14.5 dBu into 10 kΩ | 680 Ω source impedance per leg (§7); 0.57 dB loss into 10 kΩ |
| Headphone amplifier | LOW −10 dB, HIGH +2 dB re mix bus | A21, §5 |

Why not the ±10 V rails of premium-v1: see §8.1. Why not 5 V only: a rail-to-rail stage on 5 V clips at 1.6 V RMS, below the 2.1 V RMS of the DAC; every stage would need attenuation and make-up gain, and the buffer would clip with an active bass unless the pad sat at the high-impedance input.

## 3. USB audio bridge and converters [15, 16, 17]

### 3.1 Bridge

| Option | UAC2, 4 in / 2 out | Speed | Firmware and tools | Power | Parts, USD | Verdict |
|---|---|---|---|---|---|---|
| **RP2040 + flash + crystal, TinyUSB** | yes; the premium firmware already does 4-in / 2-out at 48 kHz with a feedback endpoint and DFU detach | full speed | open, already built and tested on this machine | ≈ 25 mA | 1.46 | **chosen** |
| XMOS XU208 / XU316 | yes, also 96–192 kHz | high speed | vendor toolchain behind a login | 100–150 mA | 6–12 | too expensive, tools not reproducible |
| STM32F4/H7 + USB3300 ULPI PHY | yes, 96 kHz | high speed | open | 120–200 mA | 6–9 | cost and power |
| CH32V305 / AT32F405 (built-in high-speed PHY) | possible, little field experience with multichannel UAC2 | high speed | vendor SDK | 40–80 mA | 1.5–3 | firmware would have to be written and proven from zero |
| PCM2900-class or CM108-class USB codecs | no: UAC1, 16-bit, 2 in | – | none | – | 2–4 | fails [15, 16] |

The RP2040 stays. Its price is 96 kHz (A01). What it buys: the existing firmware (`firmware/`, premium-v1) is reused with three changes, all simplifications:

1. The codec I²C set-up is deleted (the new converters are strapped by pins).
2. The RP2040 becomes the I²S clock master instead of slave (below).
3. The flash chip changes from Winbond to Puya (a second-stage boot loader for generic `03h` read works with both).

Firmware update without opening the case [17]: DFU-runtime detach → mask-ROM bootloader (A02). Two test pads (`BOOT`, `RUN`) on the board are the recovery path for a blank chip.

### 3.2 Converters

> **Corrected by the schematic phase (2026-11-20).** ADC input circuit as built: divider 6.2 k / 5.6 k (15 k / 5.6 k for channel 2), 100 pF, **2.2 µF ceramic** coupling, and the clamp is **one BAV99 at each ADC pin** to a 0.57 V / 4.43 V divider on +5VA, not at the divider node (a node clamp does not bound an AC-coupled pin). ADC full scale 3.316 V peak. Reference: `04` §8, C-059.

Requirement: two playback channels and two stereo ADC inputs (bass, and the analog loopback [16]).

| Option | Channels | Dynamic range ADC / DAC | Control | Supplies | USD per unit | Verdict |
|---|---|---|---|---|---|---|
| **2 × PCM1808 + PCM5102A** | 4 in / 2 out | 99 dB / 112 dB | pin straps only | 5 V + 3.3 V | 2.75 | **chosen** |
| PCM1865 + PCM5102A (premium-v1) | 4 in / 2 out | 110 dB / 112 dB | I²C | 3.3 V | 8.05 | CHF 4.50 more per unit for 11 dB that a bass signal with 70–80 dB of its own dynamic range does not use |
| ES7210 + ES8156 (Everest) | 4 in / 2 out | 102 dB / 110 dB | I²C, sparse documentation | 3.3 V + 1.8 V | ≈ 1.6 | cheapest, but microphone-array ADC (PGA front end, 1 V RMS inputs), register set-up from fragmentary data sheets; firmware risk in a one-shot design |
| ES8388 + PCM1808 | 4 in / 2 out | 95 dB / 96 dB | I²C | 3.3 V | 1.75 | DAC 16 dB worse, two different ADC types on one clock |
| AK4619VN | 4 in / 4 out | 107 dB / 108 dB | I²C | 3.3 V + 1.8 V | 4.55 | one chip, but 285 in stock and CHF 1.50 more |
| CS4272 + second ADC | – | 114 dB | I²C | 5 V + 3.3 V | > 5 | cost |

Reasons for the choice:

- **PCM1808**: the standard low-cost 24-bit audio ADC, 45 000 in stock, slave mode with 256 fs master clock, I²S, no registers. 99 dB(A) dynamic range and −93 dB THD+N put the converter noise floor at −90 dBu on the analog node; the bass channel reaches that only with the Gain turned down.
- **PCM5102A**: 2.1 V RMS **ground-centred** output from 3.3 V (internal charge pump). No output coupling capacitors, no turn-on thump, a soft-mute pin (`XSMT`) for the supervisor, and it locks to the bit clock without a master clock. A cheaper DAC with a mid-supply output (CS4344, UDA1334) would need two large coupling capacitors and a mute for their charging thump, which costs what it saves.
- Both are Extended; that is two feeder fees for the whole conversion.

ADC input circuit (per channel): resistive divider to the ADC's 1.06 V RMS full scale (÷ 2.24 for `BASS` and `MIX_L/R`, ÷ 4 for `BASS_PRE`), 1 µF film or 10 µF electrolytic coupling into the ADC's own bias, 1 nF to ground as the anti-alias pole, a BAV99 pair behind the divider resistor as overload clamp (to ground and, through a current-limiting resistor, to the ADC supply; the 78L05 cannot sink current, open item O7). No op-amp. With the divider the largest analog signal (6.2 V peak) puts 2.77 V peak on a ÷ 2.24 input around the 2.5 V bias: −0.27 V … +5.27 V at the pin, right at the edge of the ADC's absolute maximum rating (−0.3 V … VCC + 0.3 V). The clamp and its series resistance therefore matter at full analog overdrive and have to be dimensioned and simulated, not just drawn (O7; `sim/adc_clamp.cir` from premium-v1 can be adapted).

### 3.3 Clocking

| Option | Parts | Jitter | Verdict |
|---|---|---|---|
| **RP2040 is clock master**: system PLL at 1536 MHz ÷ 25 = 61.44 MHz; MCLK = ÷ 5 = 12.288 MHz on a clock output pin, BCK = ÷ 20, LRCK = ÷ 1280 from one PIO program | none | PLL jitter of the MCU, roughly 100–200 ps RMS | **chosen** |
| 12.288 MHz oscillator + one ADC as master (premium-v1 principle) | oscillator, Extended | crystal grade | CHF 1.10 per unit; the benefit is not measurable here (see below) |
| RP2040 fractional divider from 48 MHz | none | large, periodic | rejected |

All three clocks are integer divisions of the same 12 MHz crystal, so the sample rate is exactly 48 000 Hz × (crystal error). USB audio runs asynchronously with a feedback endpoint, as before.
Effect of 200 ps of jitter: the signal-to-noise limit is −20·log(2π·f·t) = 118 dB at 1 kHz and 98 dB at 10 kHz for a full-scale tone at that frequency. For a bass (fundamentals 31–400 Hz, harmonics to a few kHz) and a 99 dB ADC this is below the converter noise. This is the one place where the cost-first revision knowingly gives up a premium-v1 principle ("the audio clock never passes through the MCU"); the board keeps an unpopulated footprint for a 12.288 MHz oscillator so the question can be settled by measurement.

## 4. Op-amps [1, 3, 21]

Eight small-signal amplifier sections are needed: input buffer, gain stage, two mix followers, two volume followers (which are also the line drivers), two for the meter rectifier.

What the positions need:

- Input buffer and gain stage: FET input (bias current through 2.2 MΩ and through a pickup), noise below the pickup's own (a 10 kΩ pickup makes 13 nV/√Hz).
- Mix and volume followers: FET input as well, because their inputs sit on pot wipers; a bipolar input's bias current through a moving wiper makes the pot crackle. They also see the full swing of the bass channel as followers, so their inputs must stand a common-mode voltage close to the rails without phase reversal.
- Everything: as little quiescent current as possible, it is paid for 2.3 times at the USB connector.

| Op-amp | Noise | Input | Supply current per amp | Output swing on +8.2/−7.8 V | Phase reversal | Library, USD per amp | Verdict |
|---|---|---|---|---|---|---|---|
| **OPA1679** (quad of OPA1678) | 4.5 nV/√Hz | CMOS, 10 pA | 2.0 mA | −7.0 / +7.4 V; input range −7.3 / +6.2 V | no | Extended, 0.24 | **chosen for all eight** |
| OPA1678 dual | 4.5 nV/√Hz | same | 2.0 mA | same | no | Extended, 0.79 (VSSOP; SOIC has 1 in stock) | same die, three times the price per amplifier |
| NE5532 (suggested in the SPEC) | 5 nV/√Hz, 0.7 pA/√Hz | bipolar, 200 nA | 4 mA (8 max) | ±6.0 V | no | Basic, 0.05 | not for the input (current noise × pickup impedance, 0.4 V offset on 2.2 MΩ) and not on pot wipers; twice the supply current, which costs more than the part saves: 16 mA more per rail is 80 mA at the USB connector in the worst case |
| TL072 (ST) | 18 nV/√Hz | JFET | 1.4 mA | ±6.3 V | **yes**, when an input goes within 3–4 V of the negative rail | Basic, 0.08 | 12 dB more noise at the input; as a follower it would invert when the bass channel swings below −4 V |
| TL072H (new TI die) | 37 nV/√Hz | JFET | 1.0 mA | rail-to-rail | no | Extended, 0.10 | too noisy for the input |
| OPA1642 | 5.1 nV/√Hz | JFET | 1.8 mA | ±6.6 V | no | Extended, 0.60 | no advantage over OPA1679 at 2.5 times the price |
| OPA2134 | 8 nV/√Hz | JFET | 4 mA | ±6.2 V | no | Extended, 0.97 | worse and dearer |

**One op-amp type for the whole signal path, two SOIC-14 packages, USD 1.92 per unit, one feeder fee.** The NE5532 the SPEC mentions was checked for every position; the noise budget would allow it in the followers, but the pot-wiper bias current and the supply current do not (the "where the noise budget allows" condition of the SPEC is met, the other two are what decide).

Proposed allocation (the schematic phase may swap sections for layout reasons): U1 = input buffer, gain stage, meter rectifier (two sections): everything that carries only the bass signal. U2 = mix followers L/R, volume followers L/R.

Noise estimate of the bass channel at +40 dB, input shorted: buffer 4.5 nV/√Hz, gain stage 4.5 nV/√Hz, pad series resistor 1 kΩ 4.1 nV/√Hz, gain-leg resistor 100 Ω 1.3 nV/√Hz → 7.7 nV/√Hz → 1.09 µV in 20 kHz = **−117 dBu**. This uses the 1 kHz noise density only; a CMOS op-amp has more noise below its 1/f corner, which matters for a bass. The schematic phase integrates the datasheet noise curve from 20 Hz with 0 Ω and 10 kΩ sources (open item O3 in §16); the target of −115 dBu leaves 2 dB for it. With a 10 kΩ source the source dominates (15 nV/√Hz in total).
Monitor path at unity: about 1.5 µV at the line output against 2.1 V RMS full scale, 123 dB; the DAC (112 dB) sets the floor.

## 5. Headphone amplifier [5, 8]

> **Corrected by the schematic phase (2026-11-20).** The chosen option is unchanged (NJM4556AD in DIP-8, 100 Ω per rail), but its figures in the table below are the architecture's: per the data sheet the stage delivers 55 mA clean peaks (not 70 mA) and 26–58 mW per channel sustained into 16–300 Ω. Reference: `04` §6.

| Option | Output | Supply current idle | Package rating | Mute / pop | USD | Verdict |
|---|---|---|---|---|---|---|
| **NJM4556AD (DIP-8)**, one section per channel, non-inverting, +2 dB, **100 Ω in each supply rail** | 70 mA per channel on peaks; 27–44 mW per channel sustained into 16–300 Ω | 9 mA | 700 mW at 25 °C, 525 mW at 50 °C | external mute switch | 0.48 | **chosen** |
| NJM4556AM (DMP-8, SMD), as in attempts 1 and 2 | same die | 9 mA | **300 mW at 25 °C**, 225 mW at 50 °C | – | 0.25 | **rejected (review N-B1)**: idle alone is 142–182 mW and a full-scale sine into 32 Ω in LOW is about 300 mW |
| OPA1622 (premium-v1) | 145 mA, −119 dB THD+N | 5 mA | thermal pad | enable pin | 3.3 | 13 times the price; its extra current cannot be fed from 500 mA anyway |
| 2 × NE5532 (DIP or SOIC), sections in parallel | ≈ 60 mA | 16 mA | 2 packages | external | 0.10 | 7 mA more per rail = 35 mA at the connector in the worst case, eight more resistors |
| TPA6132A2 / MAX97220 class (5 V, built-in charge pump, built-in protection) | 25–125 mW into 32 Ω, 1–3 V RMS maximum | 3–5 mA | protected | built in | 0.5–1.5 | cannot drive 300 Ω loudly; adds a second switching frequency |
| Op-amp + discrete emitter followers (SS8050/SS8550) | > 100 mA | 5–10 mA | SOT-23, 300 mW each | external | 0.15 | 12 more parts per channel; the same thermal question in smaller packages |
| Lower supply for this stage (±5 V from two regulators) | 2.3 V RMS, limited | 9 mA | – | external | 0.3 | two more regulators, and the dissipation moves into them; does not bound a short |
| Larger output resistors alone (47–100 Ω) | – | – | – | – | 0 | would bound a short, but ruins damping and level into 16–32 Ω |

The NJM4556A is the output stage of the classic CMoy and Objective2 headphone amplifiers. The through-hole version is soldered by hand with the other through-hole parts (an 8-pin socket is optional and makes the part exchangeable), which also removes one Extended feeder fee.

### 5.1 Circuit

> **Corrected by the schematic phase (2026-11-20).** Gain 1.261 (8.6 kΩ / 33 kΩ, matched to the 6.8 kΩ source resistance); output through 2 × 10 Ω in parallel (5 Ω); the divider's shunt leg is 2.2 kΩ in series with 100 µF, so the toggle makes no DC step; supply resistors are four 100 Ω 1206 parts per rail. Offset at the jack 1.9 mV typical, 19.4 mV worst case; the bias-current share is 0.5 mV (O13 closed). Reference: `04` §6, C-062, C-063.

- Non-inverting, gain 1.26 (**+2 dB**), fed from the volume followers, DC-coupled, 4.7 Ω at each output.
- **Gain switch = −12.2 dB divider in front of the amplifier** (6.8 kΩ series, 2.2 kΩ to ground through one pole of the toggle per channel): LOW −10 dB, HIGH +2 dB re mix bus. The feedback loop never leaves the board and the switch wires carry a 1.7 kΩ node (kept from premium-v1). The divider is 9 kΩ so that a volume follower never sees less than 630 Ω together with a closed line mute (§7).
- **Supply through 100 Ω / 1 W in each rail, 470 µF behind each resistor.** This is the protection of the stage (§5.3). The capacitors supply signal peaks; the resistors set what the stage can draw on average.
- Output offset about 2 mV typical and **about 25 mV maximum** (NJM4556A offset 0.5 mV typical / 6 mV maximum, times 1.26; its bias current, up to 0.5 µA, across the 6.8 kΩ of the divider adds up to 4 mV in HIGH and changes with the toggle unless the feedback network has the same impedance: open item O13; four OPA1679 stages at 0.5 / 2 mV each). 25 mV drives 0.8 mA through a 32 Ω headphone: harmless. The test plan measures it.

### 5.2 Output per load

> **Corrected by the schematic phase (2026-11-20, open item O2 / R-M1).** The table below used an assumed 2.8 V between rail and output peak. The NJM4556A data sheet (Ver. 2011-06-08) gives at most 1.5 V (source) and 2.1 V (sink) at 40 mA and about 4 V at 73 mA; with that and a simulated sustained 31 Hz tone the figures are: largest clean sustained sine 29 / 26 mW into 16 Ω, 44 / 40 mW into 32 Ω, 58 / 53 mW into 80 Ω, 55 / 50 mW into 150 Ω, 42 / 38 mW into 300 Ω (typical / maximum quiescent current); clean peak current about 55 mA, not 70 mA. The valid table, the power figures that follow from it and the changed statement for requirement 19 are in `docs/04_schematic_notes.md` §6 and §9.

Computed by `support/power_budget.py`. "Sustained" is a continuous sine on both channels, which is also what a held low bass note is [5]; the supply resistors limit it. "Peaks" is what the reservoir capacitors deliver for transients (time constant 47 ms). Values for typical / maximum quiescent current.

| Load | LOW, digital full scale | HIGH, digital full scale | Largest clean sustained sine | On peaks |
|---|---|---|---|---|
| 16 Ω in-ears | 0.50 V RMS, 16 mW | (not the setting for this load) | 0.66 / 0.62 V RMS, **27 / 24 mW** | 70 mA: 1.1 V peak |
| 32 Ω | 0.56 V RMS, 10 mW | asks 2.3 V RMS; clean to 1.10 V RMS | 1.10 / 1.04 V RMS, **38 / 34 mW** | 70 mA: 2.2 V peak, 78 mW |
| 80 Ω | 0.61 V RMS, 5 mW | asks 2.5 V RMS; clean to 1.87 V RMS | 1.87 / 1.75 V RMS, **44 / 38 mW** | 4.6 V peak |
| 150 Ω | – | asks 2.57 V RMS; clean to 2.38 V RMS | 2.38 / 2.23 V RMS, **38 / 33 mW** | 4.8 V peak |
| 250 Ω | – | 2.60 V RMS, 27 mW, clean | 2.72 / 2.55 V RMS, **30 / 26 mW** | 4.8 V peak |
| 300 Ω | – | 2.61 V RMS, 23 mW, clean | 2.82 / 2.65 V RMS, **27 / 23 mW** | 4.9 V peak, 3.5 V RMS equivalent |

What this means for [8] and [5]: every load between 16 and 300 Ω gets 23–44 mW per ear as a sustained tone and more on transients; that is 108–116 dB SPL with headphones of 95–100 dB/mW. In HIGH into 300 Ω a full-scale sine is just clean. In HIGH into loads below about 250 Ω a **sustained** full-scale tone at full volume clips softly, because the supply resistors let the rails sag; this is the intended limit, and turning Volume down by 1–7 dB removes it. Compared with attempt 2 (58 mW into 300 Ω, 78 mW into 32 Ω, unprotected) the sustained output is roughly halved. That is the price of an amplifier that cannot be overheated; the alternatives in the table above either cost a multiple or protect nothing.

### 5.3 Dissipation and protection (review N-B1)

> **Corrected by the schematic phase (2026-11-20).** Simulated with the data-sheet output model at the high end of the rails (9.27 / −8.90 V): idle 147 mW, LOW 32 Ω full scale 304 mW, hard clipping into 32 Ω 274 mW, **both outputs shorted 341 mW, mono plug 326 mW**, against 525 mW; bound V²/4R = 389 mW at nominal rails, 413 mW at the high end (not 387 mW). Each 100 Ω network (4 × 1206, 1 W) dissipates 372 mW in a sustained short (not 0.52 W). Current at the connector in that fault: 721 mA worst case, 536 mA typical (not 660 / 500 mA). Reference: `04` §6, §9.5.

Rating: NJM4556AD, DIP-8, 700 mW absolute maximum at 25 °C. Inside the closed box 50 °C is assumed (35 °C room, 15 K rise for 1.6 W in a 400 cm² box is generous); linear derating to a 125 °C junction gives **525 mW**. All figures from `support/power_budget.py`, both channels driven, typical / maximum quiescent current.

| Case | Amplifier dissipation | Of 525 mW |
|---|---:|---:|
| Idle (rails +8.1 / −7.7 V) | 142 / 182 mW | 35 % |
| Music, peaks of 70 mA into 32 Ω | 262 / 289 mW | 55 % |
| LOW, 16 Ω, digital full scale | 337 / 344 mW | 66 % |
| LOW, 32 Ω, digital full scale | 292 / 313 mW | 60 % |
| LOW, 80 Ω, digital full scale | 219 / 251 mW | 48 % |
| HIGH, 300 Ω, digital full scale | 193 / 224 mW | 43 % |
| HIGH, 150 Ω / 80 Ω / 32 Ω at the onset of clipping | 223–297 / 249–309 mW | 59 % |
| Hard clipping into 16 / 32 / 80 / 150 / 300 Ω | 161–206 / 191–213 mW | 41 % |
| **Both outputs shorted to ground**, overdriven | 216 / 217 mW | 41 % |
| **Mono TS plug** (ring shorted through 4.7 Ω, tip into 32 Ω), overdriven | 213 / 216 mW | 41 % |
| **Absolute bound**: the most power the two 100 Ω resistors can pass, whatever the load and the signal (V² / 4R per rail: 203 + 185 mW) | **387 mW** | **74 %** |

What limits current and dissipation, in order:

1. **The 100 Ω supply resistors.** A resistor from a 9 V source cannot deliver more than 9² / (4 × 100) = 203 mW to whatever is behind it, and not more than 90 mA. Both rails together: 387 mW, all of which would have to end up in the amplifier and none in the load to reach the bound. This holds for any load, any signal, a dead short, a mono plug and a source that never sags (a 3 A charger). It does not rely on the amplifier's own protection, on the polyfuse or on the VBUS supervisor.
2. The 4.7 Ω output resistors take part of the power in a short and keep the amplifier stable into cables.
3. The NJM4556A's internal short-circuit protection exists but is not relied on.

The supply resistors themselves see up to 72 mA in a sustained short: 0.52 W each. They are 1 W parts (through-hole metal film or 2512), spaced off the board; at 0.52 W a 1 W resistor runs warm, not hot. This is the only place in the device where a fault produces noticeable heat; total device power in that fault is under 3.3 W.

The polyfuse (0.75 A hold) does **not** act in any of these cases; it is there for a fault on the board itself (shorted boost converter, reversed part), not for the outputs.

## 6. LED meter [4]

> **Corrected by the schematic phase (2026-11-20).** As built: rectifier on two OPA1679 sections, peak hold and buffer on a **TL072** (five LM393 inputs cannot load a 3 MΩ hold node), 5 comparators + clip hold on 3 × LM393; the thresholds come from a ladder on **+5VA** (ratiometric with the ADC full scale), not from the 2.495 V reference; the supervisor uses two more LM393 (five in total). LEDs run from `+5V` with 2.2 kΩ and 470 nF. Reference: `04` §4, C-054, C-056.

| Option | Parts | Cost | Works without firmware | Verdict |
|---|---|---|---|---|
| **Analog: precision full-wave peak detector (2 OPA1679 sections) + 5 comparators + clip-hold comparator (3 × LM393) + CJ431 reference** | 4 ICs (3 Basic, 2 sections of U1), ≈ 30 passives | ≈ USD 0.55 | yes | **chosen** |
| LM3915 / LM3916 bar-graph driver | 1 IC + detector | – | yes | only DIP clones in the library, log steps not ours, no peak hold |
| RP2040 computes peaks from the I²S samples, 5 GPIOs drive the LEDs | 5 resistors | ≈ USD 0.05 | **no** | exact and nearly free, but the meter would be a firmware feature; the SPEC asks for an analog feel and for a simulated meter detector (A18) |

Design points handed to the schematic phase (the detector and its simulation deck `sim/meter_detector.cir` from premium-v1 can be reused with the new rail voltages):

- Input: `BASS`, the node the recording ADC sees. Full-wave, because slap transients are asymmetric.
- Attack below 0.1 ms (a 1 ms slap peak must light its LED), release about 300 ms.
- Thresholds −36 / −24 / −12 / −6 / −1 dBFS from one divider on the 2.495 V reference; the red LED has its own 0.7 s hold (RC on the sixth comparator).
- The LEDs and comparators run from `+5V_SYS`, not from the analog rails, about 1.5 mA per LED, and each comparator output has a small RC so the LED current has no sharp edges (no LED clicks in the audio, [21]).
- The seventh and eighth comparator sections are the supervisor (§7).

## 7. Muting and pop suppression [9, 14]

> **Corrected by the schematic phase (2026-11-20).** As built: mute depth −82 dB (line) and −39 dB (headphones); each pair has 1 MΩ ∥ 10 nF gate-source and 100 kΩ from its source node to −7V8; two default-on SS8550 drivers with two inhibit transistors (four SS8550, not one); supervisor thresholds 3.89 V (mute) and 4.14 V (start) at the `+5V` node, i.e. about 3.95–4.0 V and 4.2–4.25 V at the connector (not 4.1 / 4.3 V); the mute closes 0.30 ms after VBUS fails; line un-mute 92 ms after unplugging. Headphone offset 19 mV maximum, output resistor 5 Ω. Reference: `04` §7, C-056, C-060.

| Event | Mechanism |
|---|---|
| Bass cable plugged or unplugged | The jack's tip-normal contact shorts the input to ground while the jack is empty. (The "instrument connected" LED uses the jack's **sleeve-normal contact**: it is grounded while the jack is empty and opens when a plug is in; one MMBT3904 with its base pulled up to `+5V_SYS` and shorted to ground by that contact switches the LED. The contact carries no audio.) The input is AC-coupled and carries no DC, so nothing charges when the plug arrives. No active part in the instrument path |
| Headphones plugged or unplugged | DC-coupled output with 2 mV typical, 25 mV maximum offset (§5.1): there is no charge to dump. The 4.7 Ω resistors limit the current while the plug shorts tip and ring to the sleeve |
| Headphones plugged → monitors off [9] | Sleeve-normal contact opens → `HP_PLUGGED` → line mute switches close. Unplugging re-opens them after 50 ms |
| Power-up | Supervisor holds `MUTE` for about 1 s after VBUS is above 4.3 V, until the rails and the DAC have settled; DAC `XSMT` follows the same signal |
| Power-down, brown-out | A comparator on VBUS (threshold 4.1 V) closes all mute switches within 1 ms. Their gate supply comes from a diode-isolated hold-up capacitor on the +9 V rail, so they stay closed while the rails collapse |

**Mute element: two AO3400A N-MOSFETs back to back (sources joined, gates joined) from the signal line to ground**, behind the series resistor of the output: four pairs (line L/R, headphone L/R), eight Basic transistors at USD 0.08.

**Line outputs: 680 Ω build-out per leg** (tip: volume follower → 680 Ω → mute shunt → jack; ring: 680 Ω to ground, for the impedance balance). The line mute is closed for as long as headphones are plugged in, and the same followers drive the headphone amplifier, so the resistor in front of the shunt is the load each follower sees in normal headphone use. With 680 Ω in parallel with the 9 kΩ headphone divider that is 632 Ω: 4.7 mA peak at digital full scale and 9.8 mA at the largest signal (6.2 V), against the OPA1679's 600 Ω distortion specification and ±50 mA short-circuit current. The first attempt had 100 Ω there (30–62 mA peak: the follower would have distorted and current-limited; review finding B2). Cost of 680 Ω: 0.57 dB less level into a 10 kΩ monitor input, and a 300 pF cable makes a 780 kHz low-pass.

| Line build-out option | Follower load with mute closed | Mute depth | Extra parts | Verdict |
|---|---|---|---|---|
| 100 Ω (attempt 1) | 100 Ω | −64 dB | – | wrong: overloads the follower |
| **680 Ω per leg** | **632 Ω** | **−81 dB** | none | **chosen** |
| Separate line drivers (NE5532, Basic) with the mute behind 100 Ω | 9 kΩ | −64 dB | one IC, 8 mA per rail more (40 mA at the connector, worst case) | better output impedance, but the driver itself would then work into 100 Ω when muted; costs supply current |
| Series mute element | 9 kΩ | −60 dB with a shunt behind it | two MOSFET pairs per channel, floating gate drive in the signal path | more parts, distortion risk |

| Option | Depth | Distortion when open | Parts | Verdict |
|---|---|---|---|---|
| **Back-to-back MOSFET shunt** | −81 dB behind 680 Ω (line), −37 dB behind 4.7 Ω (headphones) | none: blocks both polarities up to ±30 V, 100 pF across a low-impedance node | Basic | **chosen** |
| JFET shunt (MMBFJ113, premium-v1) | −40 dB behind 10 kΩ only | needs a negative gate bias and a high series resistance | Extended | not usable at headphone impedance |
| Bipolar muting transistor | −40 to −50 dB | ordinary types clip the negative half-wave above 0.5 V unless biased negative, and then exceed their 5–6 V base-emitter rating; special muting transistors are Extended | – | rejected |
| Relay in the headphone path | complete | none | Extended, 28 mA coil (140 mW) continuously | costs 6 % of the power budget for ever |
| Amplifier with enable pin (OPA1622) | complete | – | – | see §5 |

−37 dB on the headphone output turns a worst-case 1 V supply-collapse transient into 14 mV; together with the DC-coupled, ground-referenced signal path (no large capacitor charges through an output) that is the pop suppression. The supervisor is two LM393 sections, three RC networks and one SS8550 as gate driver. Gate drive rule for the schematic phase (open item O4): each pair has its own gate-source resistor and its own isolating diode from the common driver, and the driver is high-impedance when the mute is open, so the gates float with the common source node; a ground-referenced gate would turn the lower FET on during negative half-waves (AO3400A threshold is as low as 0.65 V). A simulation deck for the mute timing exists from premium-v1 (`sim/mute.cir`, `sim/power_sequence.cir`) and is to be adapted.

## 8. Power [18, 19, 20, 21]

### 8.1 Rail voltage

> **Corrected by the schematic phase (2026-11-20).** The chosen rails are +8.26 / −7.89 V typical; headroom 5.0 dB at the low end and 5.5 dB nominal (not 5.3 dB); +15.2 dBu at the input; 300 Ω headphones get 3.56 V RMS (42 mW) sustained; worst-case idle 382 mA. Reference: `04` §2, §6, §9.5.

| Rails | Headroom over ADC full scale | Input range before pad | 300 Ω headphone maximum | Worst-case idle at USB | Verdict |
|---|---|---|---|---|---|
| +5 V only (rail-to-rail op-amps) | −2 dB (clips below DAC full scale) | +5 dBu | 1.6 V RMS, 8 mW | ≈ 150 mA | fails [3] and [8] |
| ±5 V (charge-pump inverter) | below 0 dB with OPA1679 (input range +3 V) | +9 dBu | 3.2 V RMS, 34 mW | ≈ 230 mA | pad would have to move to the high-impedance input; negative rail from a second switching frequency |
| **+8.2 V / −7.8 V** (9 V boost) | **5.3 dB** | **+15.0 dBu** | **2.8 V RMS, 27 mW sustained; 3.5 V RMS on peaks** (limited on purpose, §5) | **350 mA** | **chosen** |
| ±10 V (premium-v1, other op-amps) | 9 dB as documented there; 7.5 dB with OPA1679 | +17 dBu | 5.5 V RMS, 100 mW | ≈ 390 mA; exceeds 500 mA with headphones in LOW | needed a current-limit switch and overload supervisor in premium-v1 |

### 8.2 Power tree

> **Corrected by the schematic phase (2026-11-20).** As built: two polyfuses in parallel, a 2 A power bead (BLM18PG121, 50 mΩ) and 4.7 µF on VBUS, then an **AO3401A inrush soft switch** (O1 closed: 4.9 µF direct, 25 µC step); boost at **9.05 V** with output-voltage soft start; capacitance multipliers **220 Ω + 470 µF** (1.5 Hz), not 470 Ω + 100 µF; the **78L05 is fed from the raw +9 V rail through 33 Ω**, not from +8.2 V; the DAC regulator filter is 4.4 Ω + 100 µF and the DAC's digital supply is on it too; LEDs and comparators on `+5V` (named `+5V_SYS` here). Reference: `04` §9, C-055, C-057, C-065.

| Stage | Choice | Why this one |
|---|---|---|
| Input protection | Polyfuse 0.75 A hold / 1.5 A trip, USBLC6-2 (TVS on VBUS and D±), ferrite 600 Ω + 10 µF | Short-circuit and overcurrent protection [33]; at most 10 µF directly on VBUS (USB inrush rule). **Inrush is an open item (O1):** in a boost converter the output capacitors charge from VBUS through the inductor and the diode at plug-in, and soft start does not limit that. The schematic phase adds up everything that charges directly (input, boost output, raw-rail filter and pump capacitors), compares it with the USB inrush limit (10 µF equivalent, 50 µC) and limits it if needed (smaller capacitors ahead of the LC filters, or a series NTC / P-MOSFET soft switch) |
| Boost | **TPS61085**, 1.2 MHz fixed-frequency PWM (corrected by the schematic phase, R-M4: the part has no forced-PWM mode; it goes discontinuous below about 50 mA of output current and skips pulses only below about 4 mA, and the load here is never below 50 mA: `docs/04_schematic_notes.md` §9.3), 10 µH, +9.05 V | The same converter as premium-v1 (its design notes and `sim/negative_rail.cir` are reused). The MT3608 at USD 0.06 was the cost-first candidate: it drops into pulse skipping at light load, which puts bursts into the audio band, and its clones vary. USD 0.48 for a guaranteed fixed frequency is the one place where the dearer part was kept because noise outranks cost |
| Negative rail | Diode-capacitor inverter on the boost switch node (2 × B5819W, 2 capacitors), about −8.6 V under load | No second converter, same frequency, Basic parts. Kept from premium-v1 |
| Filtering | LC (ferrite or 10 µH + 22 µF) on each raw rail, then a **capacitance multiplier** per rail (MMBT3904 / SS8550, 470 Ω + 100 µF, corner 3 Hz) → +8.2 V / −7.8 V | Replaces the TPS7A39 dual LDO (USD 5.60, the dearest part of premium-v1) with four Basic parts. The rails are not regulated and not exactly symmetric; DC-coupled op-amp stages do not care (their supply rejection is > 90 dB at low frequency), and the slow RC ramp gives a soft, pop-free start |
| Headphone amplifier supply | taken behind the LC filters, ahead of the multipliers, **through 100 Ω / 1 W per rail with 470 µF behind each** | its half-wave supply currents stay out of the small-signal rails; the resistors bound the power that can enter the stage (§5) |
| +5 V analog | **78L05** from +8.2 V → ADC analog supply and meter reference | The ADC's full scale is proportional to its supply, so it must not follow VBUS (4.4–5.25 V). 40 µV noise; costs 20 mA from the boosted rail (50 mA at the connector), accepted for a clean converter supply |
| 3.3 V digital | XC6206P332 (Basic) from `+5V_SYS` | 0.25 V dropout, works at 4.4 V VBUS; an AMS1117 (1.1 V dropout) would not |
| 3.3 V DAC analog | second XC6206P332 behind a 4.7 Ω / 100 µF filter | keeps MCU supply noise out of the DAC reference; no second switching frequency |
| LEDs, comparators | `+5V_SYS` | switching LED currents never touch an analog rail |

### 8.3 Power budget

> **Corrected by the schematic phase (2026-11-20).** **The tables and the statement of this section are superseded.** Loads added by the schematic: TL072 (2.8 / 5 mA per rail), a fifth LM393, signal currents (2.6 mA per rail), the VBUS path resistance (0.175 / 0.26 Ω). Final figures (typical / worst case): idle 243 / 382 mA; line mute closed 266 / 410 mA; music 287 / 435 mA; LOW 32 Ω full scale 335 / 493 mA; LOW 80 Ω 296 / 446 mA; HIGH 300 Ω full scale 300 / 451 mA; HIGH 150 Ω full scale 334 / 491 mA; HIGH 300 Ω hard clipping 336 / 489 mA; HIGH 150 Ω hard clipping 377 / 536 mA; LOW 16 Ω full scale 388 / 556 mA; mono plug 527 / 710 mA; both outputs shorted 536 / 721 mA. Reference: `04` §9.5, C-064, C-065.

Computed by `support/power_budget.py` (own script: project arithmetic). Typical = datasheet typical currents, 5.0 V, 82 % converter efficiency. Worst case = every part at its datasheet maximum at the same time, 4.5 V at the connector, 78 % efficiency.

| Load | Typical | Worst case |
|---|---:|---:|
| 2 × OPA1679 (8 mA each per rail) | 16 mA per rail | 20 mA |
| NJM4556AD (through its 100 Ω supply resistors) | 9 mA per rail | 12 mA |
| 78L05 + 2 × PCM1808 analog (positive rail only) | 20 mA | 28 mA |
| Mute driver, bias | 1 mA per rail | 2 mA |
| Positive rail / negative rail | 46 mA / 26 mA | 62 mA / 34 mA |
| → boost converter input | 156 mA | 242 mA |
| RP2040 + flash + PCM5102A + ADC logic (3.3 V) | 63 mA | 93 mA |
| LEDs, 4 × LM393, dividers | 8 mA | 15 mA |
| **Idle, no headphones** | **226 mA (1.13 W)** | **350 mA (1.58 W)** |

With headphones plugged in, both channels, **continuous sine**, Volume fully up. Every row includes the **closed line mute** (two volume followers into 680 Ω each: 12 mA typical / 14 mA worst case at the connector at digital full scale). Where the signal asks for more than the stage delivers cleanly (§5.2), the row gives the current at the onset of clipping and the row "hard clipping" gives the upper end.

| Case | Typical | Worst case | |
|---|---:|---:|---|
| Line mute closed, no headphone load | 238 mA | 364 mA | within 500 mA |
| Music (crest factor ≥ 12 dB), peaks of 70 mA into 32 Ω, any setting | 277 mA | 410 mA | within 500 mA |
| LOW, 80 Ω, digital full scale | 268 mA | 399 mA | within 500 mA |
| LOW, 32 Ω, digital full scale | 307 mA | **444 mA** | within 500 mA |
| HIGH, 300 Ω, digital full scale (clean) | 272 mA | 403 mA | within 500 mA |
| HIGH, 300 Ω, hard clipping | 306 mA | 440 mA | within 500 mA |
| HIGH, 150 Ω, digital full scale (onset of clipping) | 300 mA | 431 mA | within 500 mA |
| HIGH, 150 Ω, hard clipping | 346 mA | **484 mA** | within 500 mA |
| LOW, 16 Ω, digital full scale | 360 mA | 506 mA | 6 mA over in the worst-case corner |
| HIGH, 80 Ω, onset of clipping / hard clipping | 329 / 387 mA | 463 / 530 mA | over in the worst-case corner when clipped hard |
| HIGH, 32 Ω, onset of clipping / hard clipping | 372 / 440 mA | 511 / 588 mA | over in the worst-case corner |
| Mono TS plug in the headphone jack, overdriven | 492 mA | 647 mA | fault |
| **Both headphone outputs shorted, overdriven: the largest current the device can draw** | **501 mA** | **657 mA** | fault |

Statement for requirement 19 (schematic phase, 2026-11-20; C-064, C-065): the device declares 500 mA. With every part at its data-sheet maximum, 4.5 V at the connector, the real resistance of the VBUS path (0.26 Ω) and the line mute closed it stays within 500 mA when idle (382 mA), with any music signal (435 mA), for a continuous sine up to digital full scale in LOW into ≥ 32 Ω (493 mA) and in HIGH into ≥ 150 Ω (491 mA), and for hard clipping in HIGH into ≥ 300 Ω (489 mA). Hard clipping in HIGH into 150 Ω exceeds it in the worst case (536 mA; 377 mA typical). With both headphone outputs shorted the current is bounded by the supply resistors at 721 mA worst case, 536 mA typical. Typical idle: 243 mA (1.21 W). (This replaces the architecture-phase statement, which also contained hard clipping in HIGH into 150 Ω with 484 mA.)

Outside that envelope (a continuous full-level sine into 16 Ω, or into 32–80 Ω on HIGH, or a shorted output) the current exceeds 500 mA only with worst-case parts and is **bounded by design at about 660 mA worst case, 500 mA typical**: the 100 Ω supply resistors of the headphone stage cannot pass more (§5.3). What happens then:

- On a source that does not sag (charger, power bank, most computer ports, which supply well over 500 mA): the device keeps running; the headphone amplifier dissipates at most 387 mW against a derated rating of 525 mW and each supply resistor at most 0.52 W of its 1 W. Nothing is outside its rating, for any duration.
- On a port that limits at 500 mA: VBUS sags and the supervisor mutes at 4.1 V; that removes the load and the device recovers after its power-up delay.
- The polyfuse (0.75 A hold) is not involved; it covers faults on the board.

A current-limit switch (TPS2553, as in premium-v1) would bring the fault current under 500 mA as well; it is not fitted because the bound above already makes the faults harmless (about CHF 0.80 per unit and one Extended type saved). The first unit is measured in these cases (test plan, risk P1).

The capacitance multipliers carry the follower currents of the closed line mute (up to 10 mA peak per channel); their pass transistors and the 470 Ω base resistors are to be sized for 80 mA, not for the quiescent current only (open item O6).

Idle power [18]: 1.13 W typical, always on, no standby.

### 8.4 Power banks [20]

No keep-alive circuit. Power banks switch off below about 50–100 mA; the device draws 243 mA typical when idle (schematic phase), and never less than about 160 mA (all quiescent currents at two thirds of typical). The current is continuous (no sleep mode exists), so there is no pulsed-load case either.

## 9. Grounding, isolation, chassis [21]

- **One ground net, one solid plane on In1.Cu** (A09). Digital parts (USB connector, RP2040, flash, 3.3 V regulator, boost converter) sit in the rear right corner; the converters sit between them and the analog section; the bass input is in the opposite front corner, as far from the switch node as the board allows.
- All external grounds except the two front jacks enter at the rear edge (USB, line outputs, DI), close to each other, so currents between connected devices cross only that edge of the plane and not the analog section.
- **USB ground loop, assessed** (A28): computer → USB shield → our ground → line-output sleeve → mains-earthed monitor is the classic loop. Isolation (ADuM3160 class plus an isolated DC/DC converter) would break it for CHF 8–10 and 0.4 W; rejected. Instead: line outputs are impedance-balanced (A10), so a balanced monitor input rejects the loop voltage with a TRS cable; the DI output has a ground lift; the instrument and the headphones are floating loads. With TS cables into unbalanced monitors and an earthed desktop PC, hum is possible, as with every bus-powered interface without isolation; the test plan measures it and the manual names the cure (TRS cables, or a laptop on its power supply's two-pin plug).
- **Chassis**: the aluminium profile and the ground copper on the inside of both panel PCBs form a closed shield. Each panel has exposed copper rings around its four screw holes (the screws cut into the profile's bare aluminium) and around the pot and jack holes. The shield is joined to circuit ground by the three pot bushings (the pot bodies are soldered to ground on the board, their nuts clamp the panel copper); the rear panel reaches the same potential through the profile. The USB receptacle shell is soldered to the ground plane. A pad for a ground spring finger between the board's rear edge and the rear panel copper is provided, unpopulated, as an option for the EMC tests. The Neutrik jacks have plastic bodies and do not bond.
- LED currents, the MCU and the converter logic return through the digital corner; the analog rails are only loaded by op-amps.

## 10. USB-C sink and protection [19, 33]

> **Corrected by the schematic phase (2026-11-20).** As built: two polyfuses in parallel, a 2 A bead, 4.7 µF and an inrush soft switch on VBUS; series resistors 680 Ω (line), 5 Ω (headphones), 150 Ω (input), 47 Ω + 1.5 kΩ (DI); BAV99 clamps on line and headphone pins to the rails, at the ADC pins to their own divider, and on the DI pins to ground and to a floating reservoir (phantom tolerant). Reference: `04` §5, §8, §9.

- 16-pin USB 2.0 Type-C receptacle; **5.1 kΩ from CC1 to ground and 5.1 kΩ from CC2 to ground** (two separate resistors); works with C-to-C and A-to-C cables, chargers and power banks.
- USBLC6-2SC6 at the connector on D+ / D− and VBUS; D+ / D− routed as a 90 Ω pair [28].
- Polyfuse, ferrite and 10 µF as in §8.2.
- ESD on the audio connectors: every jack contact that leaves the box has a series resistor (680 Ω line, 4.7 Ω headphone, 1.5 kΩ DI, 1 kΩ input) and a BAV99 pair to the rails or a capacitor to chassis (the clamps on the ADC inputs go to ground and to the ADC supply pin only behind a series resistor that keeps the injected current below 1 mA, because a 78L05 cannot sink current: open item O7); the mute MOSFETs' body diodes clamp the outputs as well.

## 11. Mechanical concept and through-hole parts [22, 23, 24]

> **Corrected by the schematic phase (2026-11-20).** Parts as chosen by the schematic phase: panel connector **2 × 7** pins (header C2881827, socket C3975133; pin table in `04` §10); line jacks **HOOYA PJ-611C** (C309280; the PJ-612 is a vertical jack); pots **2 × Alps RK09L12B0A31** (dual 50 kΩ log, Gain and Volume) and **1 × RK09L1220A1B** (dual 100 kΩ linear, Mix), all horizontal with M9 bushing and 15 mm shaft (the RK09K has no bushing); supply resistors are SMD (4 × 100 Ω 1206 per rail); through-hole capacitors: 5 × 470 µF / 16 V, 2 × 47 µF / 63 V, 1 × 100 nF film (the gain-leg capacitors are 100 µF ceramics, machine-assembled). The rows below that differ are superseded. Reference: `04` §1, §11, C-051, C-053, C-061, C-063.

One flat board in the box's slot, connectors on the front and rear edges. The front panel PCB is the second level: it carries the two toggles and the six LEDs and plugs onto a **2 × 6 pin header with 1.27 mm pitch** (8.6 mm long) at the front edge of the main board, between the Mix and Volume pot bodies, where 11 mm are free (A06–A08). A 2.54 mm header (15.2 mm) does not fit between any two pots.

Front-panel connector (12 pins, all low impedance or DC): 5 meter LED lines, connected LED, `+5V_SYS`, `PAD`, `HPG_L`, `HPG_R` (1.7 kΩ nodes), 2 × ground. Pin assignment rule for the schematic phase (open item O8): the pad node sits in front of up to 40 dB of gain, so the toggle switches the **grounded end** of the pad's shunt resistor (the wire is then either at ground or a floating stub behind 462 Ω), and the two ground pins sit between the three audio pins and the six LED pins.

All through-hole parts are soldered by hand (A30) and bought as loose LCSC parts:

| Part | Choice | LCSC | Stock | USD | Status |
|---|---|---|---:|---:|---|
| Bass input [22] and headphone jack | Neutrik **NMJ6HCD2**, nut-mounted, T/R/S each with a normal contact | C368502 | 561 | 3.26 | footprint and 3D model exist from premium-v1; axis 7.5 mm above the board |
| Line L / R | HOOYA **PJ-612** 6.35 mm stereo, PCB right-angle | C309284 | 825 | 0.53 | pin-out and nose geometry to be confirmed by the schematic phase; fallback NMJ6HCD2 |
| DI output | HOOYA **DIN-327** XLR male, PCB right-angle | C309324 | 1 263 | 0.66 | to be confirmed; fallback Neutrik NC3MAAH-0 (C368531, 808, USD 1.57, footprint exists) |
| Gain | Alps **RK09K** single 10 kΩ, right-angle | C209767 | 3 453 | 0.92 | taper and shaft height to be confirmed from the Alps code table. The gain law needs a reverse-log (C) taper in the feedback leg, or a linear pot with a law-shaping resistor; a plain linear pot would put most of the 40 dB into the last tenth of the rotation (open item O7) |
| Mix, Volume | Alps **RK09L** dual 10 kΩ (linear / log), right-angle | e.g. C380211, C470448 | 637 / 2 610 | 1.21–1.78 | exact codes for right-angle mounting to be confirmed |
| Pad toggle | Dailywell **2MS1T1B1M1QES** SPDT, panel-mounted by its bushing | C496169 | 3 738 | 1.49 | on the front panel PCB, terminals joined to panel pads by wire stubs (works with solder-lug and PC-pin terminals; the library text and the Dailywell key disagree on which this code has) |
| Headphone-gain toggle | Dailywell **2MD1T1B1M1QES** DPDT | C496170 | 500 | 1.41 | on the front panel PCB |
| Ground lift | SHOU HAN **SK12D07VG4** right-angle slide switch | C393937 | 98 342 | 0.03 | on the main board, lever through the rear panel |
| LEDs | Lite-On **LTST-C230** reverse-mount 1206: green KGKT, orange KFKT, red KRKT | C125106, C284942, C125107 | 20 897 / 730 / 52 913 | 0.04–0.06 | on the inside of the front panel, shining through 2 mm holes |
| Panel connector | 2 × 6 pin header 1.27 mm right-angle + SMD socket | generic | – | ≈ 0.50 | exact pair chosen by the schematic phase |
| Headphone amplifier | **NJM4556AD**, DIP-8 (optional 8-pin socket), with two 100 Ω / 1 W supply resistors | C2838125 | 182 | 0.48 | stock is thin: JLCPCB's library shows 182, LCSC's public pages showed 0–12 on different snapshots; second sources DigiKey (about 3 400, listed "not recommended for new designs") and the SIP-8 version NJM4556AL; emergency substitute in the same socket: NE5532P (C5326), with less output current (risk P8) |
| Large capacitors | through-hole electrolytics (100 µF rail filters, 470 µF gain leg, 2 × 470 µF headphone supply, 2 × 63 V for the DI) and one film capacitor at the input, soldered by hand | generic | – | ≈ 0.60 | by hand so that they cost no Extended feeder fee (open item O5) |

The bass jack is the dearest single part of the unit (USD 3.26). It stays: [22] ranks its robustness above cost. Using the same jack for the headphones costs USD 2.70 more than a no-name jack but its switch contacts are known and its footprint exists; replacing it is listed as a possible saving in §13.3.

## 12. Compliance by design [33, 34]

> **Corrected by the schematic phase (2026-11-20).** Figures in this section that changed: the headphone amplifier's bound is 389 mW (413 mW at the high end of the rails), 341 mW simulated with shorted outputs; the hottest parts in that fault are the supply resistor networks at 372 mW each (four 1206 parts of 250 mW); XLR pins 2 and 3 have a phantom-tolerant diode clamp (two BAV99 per pin to ground and to a floating 100 V reservoir); every series part of the VBUS path is rated for the fault current (`04` §9.6). Reference: `04` §5, §6, §9.6, C-065, C-067.

| Rule | Measure in the architecture |
|---|---|
| **EMC** (2014/30/EU, VEMV; EN 55032 class B, EN 55035) | One switching regulator at a fixed 1.2 MHz with a shielded inductor and a small hot loop; LC filter on both raw rails; ferrite and capacitor on VBUS so converter ripple does not leave on the cable; highest clock 61 MHz inside the MCU, 12.288 MHz on a short track with series resistor; uninterrupted ground plane under every signal [24]; USB pair 90 Ω with the ESD array at the connector; closed shield from the aluminium profile and the ground copper of both panels, bonded to circuit ground at the pots (§9); series resistor and clamp or capacitor on every connector pin |
| **ESD** | USBLC6-2 on USB; BAV99 clamps and series resistors on all audio pins; metal pot shafts, toggle levers and panel copper are on chassis, so a discharge to a control goes into the shield, not into a signal |
| **RoHS / ChemRRV** | Only parts listed as RoHS in the JLCPCB library (the library flag is checked again in the JLCPCB phase); lead-free HASL [27]; lead-free solder for the hand-soldered joints (stated in the assembly guide) |
| **Product safety** (GPSR (EU) 2023/988, PrSG) | The Low Voltage Directive and the Swiss NEV do not apply: the only supply is USB 5 V DC, the highest internal voltage is 9 V, both far below 75 V DC. Polyfuse 0.75 A on VBUS for faults on the board; every output can be shorted indefinitely: line and DI outputs by their series resistors (680 Ω, 1.5 kΩ), the headphone outputs because the amplifier's 100 Ω supply resistors bound its dissipation to 387 mW against a derated rating of 525 mW (§5.3), also with a mono plug and on a source that does not sag; the hottest parts in such a fault are the two 1 W supply resistors at 0.52 W; 1.1 W in an aluminium box of 300 cm² surface stays within a few kelvin of ambient; panel PCB edges are routed and the box profile is deburred and anodised; the headphone amplifier can exceed 110 dB SPL, so the manual carries a hearing warning and the LOW setting is the documented default for in-ears |
| **WEEE / VREG, marking** | Rear panel silkscreen reserves: product name, "prototype v1", manufacturer placeholder `<name, address, e-mail>`, serial-number field, crossed-out bin, "5 V ⎓ 0.5 A", and an empty field for the CE mark |
| **CE mark** [34] | Not applied on prototype v1. The documents `docs/12_compliance.md` and `docs/13_user_manual.md` are written in the docs phase |

## 13. Cost [Phil. Cost]

> **Corrected by the schematic phase (2026-11-20).** After the schematic phase: **CHF 57.6 per finished unit** (357 SMD parts, 944 joints, USD 11.72 of SMD parts and USD 17.40 of loose parts per unit plus knobs and feet); CHF 63.9 if the 11 part prices that could only be estimated are twice the estimate; **worst case CHF 74.1** (all estimates at the top of their range, estimated part prices doubled, 15 Extended types). The table below is the architecture-phase estimate (CHF 56.5 / 66.6). Reference: `support/cost_estimate.py`, `04` §11.

### 13.1 Estimate for 5 finished units

> **Corrected by the schematic phase (2026-11-20).** Superseded by the figures in the note under §13: CHF 57.6 per unit, worst case CHF 74.1.

Computed by `support/cost_estimate.py`. V = price read from the JLCPCB library, JLCPCB's published fee table or the JLCMC product page on 2026-11-20; E = estimate. 1 USD = 0.84 CHF (A33).

| Item (for 5 units) | USD | CHF | CHF per unit | Basis |
|---|---:|---:|---:|---|
| Main PCB, 4 layers, 100 × 100 mm, lead-free HASL | 15.00 | 12.60 | 2.52 | E (range 8–30) |
| Front and rear panel PCBs, 2 layers, black, 106 × 55 mm | 12.00 | 10.08 | 2.02 | E (range 8–20) |
| Economic PCBA fees: setup 8.18, stencil 1.53, 11 Extended types × 3.07, about 650 joints per board × 0.0016 | 48.68 | 40.89 | 8.18 | V fees, E joint count |
| SMD parts incl. 10 % attrition (USD 10.75 per board) | 59.13 | 49.67 | 9.93 | V for ICs, E for passives |
| Loose parts: jacks, XLR, pots, switches, LEDs, header, headphone amplifier with its supply resistors, through-hole capacitors, knobs, feet (USD 19.74 per unit) | 98.71 | 82.91 | 16.58 | V except capacitors, knobs, feet, header |
| Shipping JLCPCB + LCSC, one parcel | 25.00 | 21.00 | 4.20 | E (range 18–35) |
| 5 boxes JLCMC K102-10655-H7-L100, USD 2.9757 each (screws included) | 14.88 | 12.50 | 2.50 | **V** (unit price on the public product page) |
| Shipping JLCMC | 15.00 | 12.60 | 2.52 | E (range 10–25) |
| Swiss import VAT 8.1 % on the JLCPCB/LCSC parcel | | 17.59 | 3.52 | calculated |
| Customs clearance fee, CHF 16 + 3 % of the value (Swiss Post tariff for non-neighbouring countries) | | 22.51 | 4.50 | E (a courier's own tariff may differ) |
| **Total** | 288.39 | **282.35** | **56.47** | |

**CHF 56.5 per finished unit**, CHF 3.5 under the target. The change of the headphone amplifier to the through-hole version is cost-neutral: USD 0.22 more for the part and USD 0.25 for resistors and capacitors, one feeder fee (USD 3.07 per order) less.

**Worst case: CHF 66.6 per unit** (script output: CHF 333.01 for five): every estimated line at the top of its range at the same time (main PCB USD 30, panels USD 20, shipping USD 35 and USD 25) and 15 Extended part types instead of 11 (four capacitor or inductor types turning out to be Extended, open item O5). Over the target, CHF 13.8 under the hard limit of CHF 80. The reviewer's own estimate of the worst case was CHF 67–68; the difference is the box price, which is now a read value.

The LCSC parts travel in the JLCPCB parcel: LCSC's public FAQ describes combining an LCSC order with a JLCPCB order (same account and currency); the JLCPCB phase writes the procedure into the order settings.

### 13.2 Cost drivers

| Share | Item |
|---:|---|
| 29 % | loose through-hole parts, of which the two Neutrik jacks alone are CHF 5.50 per unit |
| 26 % | shipping, VAT and clearance for both orders (CHF 14.8 per unit; roughly CHF 9 per unit at 10 units) |
| 18 % | SMD parts (converters 2.75, op-amps 2.20, MCU and flash 1.37 USD) |
| 14 % | PCBA fixed fees; each Extended type costs CHF 0.52 per unit at 5 units |
| 8 % | bare PCBs |
| 4 % | boxes |

### 13.3 Savings: taken, considered, rejected

> **Corrected by the schematic phase (2026-11-20).** Two rows changed: the line jacks are low-cost HOOYA PJ-611C parts (the PJ-612 does not fit); the headphone jack stays a Neutrik NMJ6HCD2. Cuts against premium-v1 now read: headroom 5.0–5.5 dB.

Taken, compared with premium-v1 (about CHF 280):

| Change | Saves per unit (about) |
|---|---:|
| CNC enclosure → catalogue extrusion with PCB panels | CHF 95 |
| Standard PCBA, both sides, 100 part types, ENIG, two board sections → Economic PCBA, one side, one board ≤ 100 × 100 mm, HASL | CHF 60 |
| Subwoofer output and instrument Thru removed (SPEC) | CHF 8 |
| PCM1865 → 2 × PCM1808 | CHF 4.50 |
| TPS7A39 tracking LDO → capacitance multipliers | CHF 4.70 |
| OPA1622 → NJM4556AD (DIP-8) with supply resistors | CHF 2.40 |
| 4 × OPA1678 + 2 × OPA1692 → 2 × OPA1679 | CHF 5.00 |
| TPS2553 limiter, Type-C current sensing, overload supervisor → polyfuse | CHF 1.50 |
| JFET + bipolar mutes → MOSFET pairs (Basic) | CHF 1.00 |
| Through-hole parts soldered by hand instead of by JLCPCB | CHF 6 |
| Meter: TL064 + reference network simplified, light pipes → LEDs on the panel PCB | CHF 2 |

Considered and rejected:

| Saving | Would save per unit | Why not |
|---|---:|---|
| MT3608 instead of TPS61085 | CHF 0.40 | pulse skipping at light load, clone spread; noise outranks cost |
| TL072 / NE5532 (Basic) instead of OPA1679 | CHF 1.70 | input noise, phase reversal, pot crackle, supply current (§4) |
| MCU-driven meter | CHF 0.40 | meter would depend on firmware (A18) |
| MCU clock without an oscillator option | – | taken; the oscillator footprint stays unpopulated. *(Correction 2026-11-20, firmware phase: with firmware 2.0.0 the oscillator X601 / R629 cannot be used and must not be fitted, because BCK and LRCK would not be synchronous to it; the footprint is not a remedy for risk P2 on this board, which is settled by measurement. See C-F08, risk FW10, `docs/06_firmware_notes.md` §3.4.)* |
| ES7210 + ES8156 converters | CHF 1.00 | register set-up from sparse documentation, microphone-level inputs (§3.2) |
| ADC supply straight from VBUS | CHF 0.50 and 50 mA | converter full scale and noise would follow the USB supply |
| No-name jack for the bass input | CHF 2.30 | [22] |
| No-name switched jack for the headphones | CHF 2.30 | **open**: possible once a part with a documented sleeve switch is confirmed; not taken blind |
| 2-layer board | CHF 1 | [24] requires 4 layers; also the ground plane is the main noise measure |
| SMD electrolytics and C0G input capacitor assembled by JLCPCB | −CHF 1–2 (dearer) | probably Extended types; through-hole versions are soldered by hand with the other through-hole parts |
| No mute circuit, rely on DC coupling | CHF 0.70 | [14] asks for power-down suppression; studio monitors are on the line outputs |
| Box from a Swiss distributor (Bopla Filotec F 1048-100, 105 × 48 × 100 mm, public catalogue drawing) | −CHF 31 (dearer) | it is the documented fallback if the JLCMC box cannot be used; with the complete set at the RS Switzerland list price (CHF 31.94) the unit costs **about CHF 88, over the hard limit**; the profile alone (order number 97118100, without covers, which are not needed) has to cost under about CHF 24 to stay below CHF 80, and that price was not found (`docs/03_enclosure_concept.md` §2) |
| Line outputs with their own NE5532 drivers | −CHF 0.10 and 40 mA | 680 Ω build-out resistors do the job without a part (§7) |
| Front panel assembled by JLCPCB | −CHF 2.50 (dearer) | six LEDs by hand (A07) |

Cut compared with premium-v1 in function, apart from what the SPEC removed: 110 dB recording converter (now 99 dB), about 2–4 dB of headroom (5.3 dB now), 100 Ω line-output impedance (now 680 Ω), the guaranteed-current limiter with its use of 1.5 A sources, the crystal-grade audio clock, flush light pipes, the 0.56 kg machined case.

## 14. Dimensions and what limits them [Phil. Compact]

| | Size | Limited by |
|---|---|---|
| Box | 106 × 55 × 100 mm (W × H × D), about 106 × 57 × 125 mm with feet, knobs and toggles | |
| Width 106 mm | | the 100 mm board rule [24] and, equally, the five control columns of the front panel with 5.75 mm between neighbours and the five rear connectors; the next narrower profiles (97 and 95 mm) take a 90 mm board at most |
| Height 55 mm | | needed: about 45 mm outside (toggle above a 16 mm high jack, XLR socket). The 47 mm profile of this width (BR9273) is sold in 120 mm length only, so the next height that exists in 100 mm length is taken: **8 mm higher than the electronics need**. The extra height is used for a larger meter pitch, the marking band on the rear panel and clearance over the toggles |
| Depth 100 mm | | the shortest length this profile is sold in; the circuit would fit about 80 mm (A40) |
| Board | 100 × 100 mm, 4 layers, parts on top | the box |

## 15. Design-philosophy check

> **Corrected by the schematic phase (2026-11-20).** Cost is CHF 57.6 (worst case CHF 74.1) after the schematic phase.

| Point | Finding |
|---|---|
| Bass first, no extras | No microphone input, effects, display, buttons, app. One input, three knobs, two toggles |
| Analog feel | Pots, toggles and LEDs act on analog circuits; the meter is analog. The only digital parts are the USB bridge and converters; nothing digital is in the monitor path |
| Simple, always on | No power switch, no enable sequencing, no I²C configuration; converters are pin-strapped |
| Compact | Smallest catalogue profile that is actually sold in 100 mm length and takes a 100 mm board and the control row; 8 mm higher than needed (§14) |
| Cost | CHF 56.5, worst case CHF 66.6 (§13) |
| **Overcomplicated in premium-v1, replaced** | Current-limit switch + Type-C current sensing + overload supervisor → lower rails and a polyfuse. Tracking LDO → RC ramp. Differential drive of one ADC channel and precision clamp references → divider and two diodes. Two op-amp types → one. Two board sections with header and FFC → one board; the panel PCB does the second level. Six comparators of supervisor logic → two |
| **Still more complicated than one would like** | The front panel is an assembly (LEDs, toggles, connector) and not just a plate: it is what a vertical meter and toggles above the jacks cost on a single board (A06). The simpler alternative, a horizontal meter and toggles beside the jacks with every part on the main board, would change the specified panel layout and widen it past the 100 mm board; it is the recommendation if the SPEC's layout can be relaxed in a later revision |
| Bad idea avoided | A pad at the jack (noise, wiring at the Hi-Z node); a relay (permanent 140 mW); a second switching converter; digital metering |

## 16. Hand-over to the next phases

> **Corrected by the schematic phase (2026-11-20).** Open items O1–O8, O13 and O14 are closed (`04` §13). New open items for the later phases: N-4 … N-22 in `04` §16 and `docs/11_risks.md`.

1. **Schematic**: reuse from premium-v1 the input buffer and gain stage (new rails, OPA1679), the meter detector, the boost + inverter, the USB-C front end and the RP2040 core; new are the PCM1808 pair, the capacitance multipliers, the MOSFET mutes, the NJM4556A stage and the panel connector. Re-run and adapt all simulation decks; add one for the MOSFET mute and one for the capacitance-multiplier start-up. Limits in `sim/limits.json` come from the level table of §2 as it stands (5.3 dB), not from rounder numbers.
2. **Schematic**: confirm the open part data of §11 from datasheets; choose the inductor.
3. **PCB**: board 100.0 × 100.0 mm, provisional until the slot width of the box is confirmed (A41, `docs/03_enclosure_concept.md` §5). Control positions on the front edge from `enclosure/concept/concept_params.py`.
4. **Firmware**: three changes of §3.1; system clock 61.44 MHz; pin-strapped converters.
5. **Enclosure**: verify the box (A41) first.
6. Every phase: update the running cost figure in `DECISIONS.md`.

### Open items carried forward from review attempt 1 (must be answered by the phase named)

| No. | From | Phase | Item |
|---|---|---|---|
| O1 | M1 | schematic | **USB inrush**: sum every capacitor that charges directly from VBUS at plug-in (input, boost output through inductor and diode, raw-rail LC, pump capacitors), compare with the USB limit, state the result, limit it if needed |
| O2 | M2, N-B1 | schematic, docs | **Headphone stage, electrical and thermal.** Confirm from the datasheet and by simulation: the NJM4556AD's output swing versus current (the 2.8 V dropout assumed in `support/power_budget.py`), and the stage's behaviour with 100 Ω / 470 µF in each rail (stability, rail sag on a 31 Hz tone, recovery from clipping). **Thermal criterion: amplifier dissipation ≤ 525 mW (DIP-8 at 50 °C) in every case of §5.3 including both outputs shorted and a mono TS plug, on a source that does not sag; supply resistors ≤ 60 % of their rating in a sustained short.** If the simulation shows more than the bound, raise the supply resistors. Original text: NJM4556A has no defined 70 mA limit: decide between 4.7 Ω and 10 Ω output resistors, and put the measurement of the HIGH / 32 Ω case into the test plan (risk P1) |
| O3 | M3 | schematic | **Input noise including 1/f**: integrate the OPA1679 noise curve from 20 Hz to 20 kHz with 0 Ω and 10 kΩ sources; target ≤ −115 dBu shorted |
| O4 | M4 | schematic | **Mute gate drive**: gates float with the common source (gate-source resistor, one isolating diode per pair, high-impedance driver); simulate with ±6 V swing, all four pairs on one driver, including crosstalk between pairs |
| O5 | M5 | schematic, jlcpcb | **Extended count including capacitors and the inductor**: budget 11, limit 15. Large electrolytics, the 63 V DI capacitors and the input film capacitor are through-hole and hand-soldered; any SMD capacitor type that is Extended counts. Report the count and the cost effect (CHF 0.52 per type per unit) |
| O6 | B2, M8 | schematic | Size the capacitance multipliers for 80 mA; check the XC6206 dissipation (worst case (5.25 − 3.3) V × 93 mA = 181 mW against 250 mW in SOT-23; split the load or use the SOT-89 version if the margin is too small) and the effect of the 4.7 Ω / 100 µF filter and the regulator's ripple rejection on the DAC noise |
| O7 | M12 | schematic | Gain-pot taper or gain law (reverse log); ADC input clamps placed so that the ADC pins stay inside their ratings without pushing current into the 78L05 |
| O8 | M13 | schematic, enclosure | Panel connector pin assignment: grounds between the audio pins and the LED pins; the pad toggle switches the grounded end of the shunt |
| O9 | M9 | enclosure | Rear marking band drawn to scale before the connector positions are frozen: crossed-out bin at least 7 mm high (EN 50419), CE field at least 5 mm, room to write name, address and e-mail |
| O10 | M6 | jlcpcb | Order settings: procedure for combining the LCSC loose-parts order with the JLCPCB order; real clearance tariff of the carrier chosen |
| O11 | M14 | jlcpcb, user | Prices and stock come from `support/jlc_parts.py` (JLCPCB's parts-search endpoint); the public part pages confirm part number, package and library type but show no stock or price. Confirm both in the quote before ordering |
| O12 | B1 | enclosure, user | Box inner dimensions (A41): STEP model in a browser or one sample before PCBs are ordered |
| O13 | N-M5 | schematic | Headphone amplifier offset: the NJM4556A's bias current (up to 0.5 µA) across the 6.8 kΩ divider adds up to 4 mV in HIGH and changes with the toggle; match the feedback network's impedance and put the result in the offset budget (§5.1) |
| O14 | N-M6 | schematic | State the tolerance of the +8.2 V rail (unregulated capacitance multiplier) and take the headroom limit in `sim/limits.json` at its low end (0.3 V less costs 0.4 dB) |
| O15 | N-M7 | docs, enclosure | The [19] envelope and the clean output depend on LOW for low-impedance headphones: say so in the user manual, and label the toggle on the panel with the impedance ranges (e.g. "LOW ≤ 80 Ω / HIGH ≥ 150 Ω") |
| O16 | N-M8 | docs | "Verify the box before ordering any PCB" goes to the top of the pre-order checklist in the documents of the docs phase, not only into the risk table |
| O17 | N-M1 | pcb, enclosure | Jack positions stay adjustable until the box is verified: if the profile has ribs over the board edges, both front jacks move inward by up to 1.6 mm (`docs/03_enclosure_concept.md` §5) |
