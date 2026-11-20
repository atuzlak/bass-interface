# bass-(inter)face · prototype v1 — Architecture decisions

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 02 – Architecture: trade-offs and final choices (SPEC deliverable 3) |
| Phase / date | architecture · 2026-11-12 · revision 3 (after review attempt 2: ADC clamp junction ratings, raw-rail tolerance stack, overload recovery, limiter threshold on 1.5 A / 3 A sources, meter scale) |

Brackets are SPEC requirement numbers. Stock, library type and prices were read from the JLCPCB parts library on 2026-11-12
with `support/jlc_parts.py`; the full snapshot is `docs/02_parts_availability.csv`. Datasheet figures quoted here were read from the
manufacturer PDFs (TI, Neutrik, Amphenol, Dailywell), not from memory. The power figures are reproduced by `support/power_budget.py`.
Every choice has an entry in `DECISIONS.md`.

## 1. The design in one page

| Function | Choice | LCSC | Library | Stock | USD |
|---|---|---|---|---|---|
| USB audio bridge | Raspberry Pi **RP2040**, TinyUSB, UAC2 full speed, 4 in / 2 out, 24-bit / 48 kHz | C2040 | Extended | 83 063 | 1.09 |
| Program flash | Winbond W25Q16JVSSIQ, 16 Mbit | C131025 | Extended | 12 123 | 1.19 |
| MCU crystal | 12 MHz 3225 | C9002 | **Basic** | 495 455 | 0.10 |
| ADC | TI **PCM1865**, 4 ch, 24-bit, 2.1 V RMS inputs, I²S clock master | C181312 | Extended | 730 | 6.57 |
| Audio crystal | 24.576 MHz 3225 (512 × 48 kHz) | C70568 | Extended | 5 919 | 0.10 |
| DAC | TI **PCM5102A**, 2 ch, 112 dB, 2.1 V RMS ground-centred, hardware mode | C107671 | Extended | 305 | 1.36 |
| Op-amps at the Hi-Z input and behind pots | TI **OPA1678** (dual, CMOS input, 4.5 nV/√Hz, 2 mA/ch), 4 pcs | C192421 | Extended | 2 784 | 0.86 |
| Op-amps in low-impedance-driven positions | TI **OPA1692** (dual, 4.2 nV/√Hz, 0.65 mA/ch), 2 pcs | C2060550 | Extended | 2 923 | 1.15 |
| Headphone amplifier | TI **OPA1622** (dual, 145 mA, 2.6 mA/ch, pop-free enable) | C2876559 | Extended | 253 | 3.75 |
| Meter and supervisor | discrete: TL064 peak detector (1) + LM393 comparators on +5 V (6) + CJ431 2.5 V references (3: meter ladder, ±clamp references) | C6959 / C7955 / C3113 | Extended / **Basic** / **Basic** | 6 007 / 329 422 / 555 582 | 0.33 / 0.06 / 0.04 |
| Boost converter | TI **TPS61085**, 650 kHz fixed frequency, + diode-capacitor inverter on the switch node | C113659 | Extended | 23 224 | 0.55 |
| ± rail regulator | TI **TPS7A39** dual tracking LDO, **±10 V** | C2685819 | Extended | 174 | 5.61 |
| 3.3 V regulators | TI **LP5907-3.3**, 2 pcs (digital, converter-analog) | C80670 | Extended | 63 110 | 0.16 |
| USB budget guard | TI **TPS2553** current-limit switch, RILIM 88.7 kΩ (262 / 299 / 342 mA); a second resistor is switched in when the source advertises 1.5 A or 3 A (543 / 604 / 672 mA) | C55266 | Extended | 53 910 | 0.55 |
| USB ESD | ST USBLC6-2SC6 | C7519 | Extended | 20 119 | 0.16 |
| USB-C receptacle | 16-pin USB 2.0, TYPE-C-31-M-12 | C165948 | Extended | 279 849 | 0.19 |
| Front jacks (bass in, phones) | Neutrik **NMJ6HCD2**, T/R/S with normals, nut-mounted | C368502 | Extended | 772 | 3.27 |
| Rear jacks (L, R, Sub, Thru) | Amphenol **ACJS-MHOM**, stereo, metal bushing and nut | C4991596 | Extended | 72 | 1.83 |
| DI connector | Neutrik **NC3MAAH**, XLR male, horizontal PCB | C368463 | Extended | 238 | 1.67 |
| Mute elements | **MMBFJ113** JFET (2) and 2SC3326 muting transistor (5) | C891686 / C27829 | Extended | 756 / 7 788 | 0.11 / 0.10 |
| ADC input clamps | MMBT3904 used as collector-base diodes (base tied to emitter), 2 per ADC pin + 2 reference-tracking diodes = 12 | C20526 | **Basic** | > 4 M | 0.01 |

Rails: `+5V` (filtered VBUS) · `+3V3` · `+3V3A` · `+10V` · `−10V`.
Port current: idle ≈ 240 mA typical, ≤ 374 mA worst case; never more than 496 mA on a default-power port (hardware limit), see §8.3.

## 2. Level plan and gain structure

| Node | Nominal | Maximum | Comment |
|---|---|---|---|
| Bass jack | −20…0 dBu | +17 dBu (±8 V peak) | 2.2 MΩ ∥ 100 pF, film coupling capacitor, tip-normal shorts the input when empty. Limit is the OPA1678 common-mode range, (V+) − 2 V |
| Input buffer out | same | +17 dBu | feeds Thru, DI, ADC ch 2 (safety) and the pad |
| After pad / gain stage ("BASS") | set by Gain so peaks stay below the red LED | analog clip ≈ 6.4 V RMS (+18.3 dBu) | Gain 0…+40 dB, pad shifts it to −10…+30 dB. **DC gain is 1** (§5) |
| ADC full scale, referred to BASS / monitor bus | 0 dBFS = 2.31 V RMS = +9.5 dBu | – | 2.1 V RMS at the pin × 1.1 for the 1 kΩ protection resistor into 10 kΩ. **The analog monitor path keeps 9 dB of headroom above ADC clipping** [3] |
| DAC full scale on the bus | 2.1 V RMS = +8.7 dBu | – | reads −0.8 dBFS on the loopback channels, so playback at full scale can never clip the loopback |
| Line / Sub out | +4 dBu typical | DAC full scale → +14.7 dBu; analog clip +18.3 dBu | driver gain +6 dB, impedance-balanced, 100 Ω per leg |
| Headphones | – | 6.4 V RMS (135 mW into 300 Ω); 32 Ω and 80 Ω see §6 | Low −6 dB, High +12 dB |
| DI out | ≈ −30 dBu | −3 dBu | instrument signal −20 dB, 150 Ω per leg |
| Thru out | = bass jack | +17 dBu | unity, 100 Ω build-out |

Noise working targets (to be confirmed by the schematic phase): input buffer + gain stage ≈ 6.5 nV/√Hz → EIN ≈ −118 dBu (20 kHz, unweighted)
at +40 dB; the 2.2 MΩ bias resistor does not count because the source shunts it. The pickup itself (≥ 6 kΩ DCR → ≥ 10 nV/√Hz) is noisier than the electronics, which is the definition of "quiet enough".

**DC-offset budget** (the monitor chain is DC-coupled from the gain stage to the headphone and line jacks):

| Contribution | Typical | Maximum |
|---|---|---|
| Input buffer and gain stage (OPA1678, ±0.5 / ±2 mV each, DC gain 1) | 1 mV | 4 mV |
| Mix buffer + volume buffer | 1 mV | 4 mV |
| At the volume buffer output | ≈ 1.5 mV | 8 mV |
| Headphone jack, High (×4, plus OPA1622 offset and 2 µA bias in ≈ 1 kΩ) | ≈ 6 mV | ≈ 40 mV |
| Line jacks (×2) | ≈ 3 mV | ≈ 16 mV |

Targets: ≤ 5 mV typical and ≤ 20 mV maximum at the headphone jack, ≤ 10 mV at the line jacks, ≤ 5 mV across any pot track (no scratching).
The gain stage therefore **must** have unity DC gain (470 µF in its gain leg, −1 dB at 10 Hz at +40 dB). Without it the stage would put up to 0.2 V on BASS at full gain.
If the worst-case simulation still exceeds 20 mV at the headphone jack, the schematic phase adds one film coupling capacitor between BASS and the Mix pot, which removes the first line of the table.

## 3. USB audio bridge [15, 16, 17]

Needed: UAC2, 24-bit, ≥ 3 capture + 2 playback channels, firmware update over USB, parts in the JLCPCB library, a toolchain this run can
actually fetch and build with (GitHub/PyPI only, no logins).

| Option | UAC2 4-in/2-out | Speed / 96 kHz | Firmware update | Power | Cost, parts | Verdict |
|---|---|---|---|---|---|---|
| **RP2040 + TinyUSB** | proven (TinyUSB `uac2_headset`, many open designs) | full speed → 48 kHz / 24-bit | mask-ROM USB bootloader, cannot be bricked; entered by DFU detach | ≈ 25 mA | 1.09 + 1.19 flash + Basic crystal | **chosen** |
| XMOS XU316 / XU208 | reference solution, high speed, 192 kHz | yes | XMOS DFU | ≈ 100 mA | ≈ 8–15 USD, 0.4 mm QFN, extra core supply rail | rejected: XTC toolchain only behind a vendor login (not permitted in this run), highest cost and power |
| STM32F446 + USB3300 ULPI PHY | works (TinyUSB, SAI/TDM) | high speed, 96 kHz | ROM DFU only on the *other* (full-speed) port → own bootloader needed | ≈ 120 mA (+0.4 W) | ≈ 5 USD, 2 big ICs, 2 crystals | rejected: 0.4 W more in a budget that has no room [19], custom bootloader risk |
| Integrated-HS-PHY MCUs (AT32F405, CH32V305, HPM, i.MX RT1011) | stacks exist, little field evidence for multichannel UAC2 | high speed | vendor-specific | 40–80 mA | 2–4 USD | rejected: unproven in exactly the place where a one-shot design cannot debug |
| Fixed-function UAC2 bridge ICs (CM6632A, CT7601, SA9227) | mostly stereo only | high speed | none / vendor tools | – | not in the JLCPCB library | rejected: not sourceable, not 4 channels |
| PCM2900-class USB codecs | UAC1, 16-bit, stereo | – | none | – | cheap | rejected: fails [15] and [16] |

**Final choice: RP2040.** The price is the missing 96 kHz mode (assumption A01). In exchange: about 25 mA, one 7 × 7 mm QFN, the best-documented open UAC2 stack,
and a bootloader in ROM. Firmware outline for the firmware phase:

- USB: full-speed composite device: UAC2 (one clock source fixed at 48 kHz, OUT 2 ch, IN 4 ch, 24-bit in 3-byte subslots, asynchronous with an explicit feedback endpoint)
  + DFU runtime interface. Bandwidth per 1 ms frame: IN 4 × 3 × 48 = 576 (+12) bytes, OUT 288 (+6) bytes, both inside the 1 023-byte packet limit.
- The configuration descriptor declares **bMaxPower = 500 mA** (assumption A33).
- System clock 48 MHz (enough for TinyUSB and three PIO state machines; keeps the MCU current low).
- Clocks: the **ADC is the I²S master** from its own 24.576 MHz crystal (BCK 3.072 MHz, LRCK 48 kHz). The RP2040 is a pure I²S slave on three PIO state machines
  (two data inputs, one data output). The audio clock therefore never passes through the MCU's PLL: jitter is that of a crystal oscillator.
- The RP2040 keeps its 12 MHz crystal (the ROM bootloader requires it).
- I²C: about 20 register writes to the PCM1865 at start-up (master mode, crystal source, 4 channels, DOUT2 on a GPIO, channel 1 differential, channels 2–4 single-ended, analog PGA 0 dB).
- GPIO: DAC XSMT (released only while a playback stream runs). Nothing else: no control of the analog path.
- Fallback if PCM1865 master mode misbehaves on the bench: run the RP2040 system clock at 76.8 MHz (12 MHz × 64 ÷ 10, an exact multiple of 3.072 MHz) and
  let PIO generate BCK/LRCK; the converters then run from their BCK PLLs. This is a firmware-only change; the board routes BCK/LRCK to MCU pins that can be either direction.

## 4. Converters and clocking [15, 16, 3]

| Option | Channels | Dyn. range | Control | Analog interface | Stock / USD | Verdict |
|---|---|---|---|---|---|---|
| **PCM1865** (ADC) + **PCM5102A** (DAC) | 4 in / 2 out | ADC 110 dB differential, 106 dB single-ended; DAC 112 dB | ADC: I²C · DAC: pins | ADC takes 2.1 V RMS directly; DAC delivers 2.1 V RMS ground-centred, no coupling capacitors | 730 / 305 · 6.57 + 1.36 | **chosen** |
| AK4619VN codec | 4 in / 4 out | 106 / 108 dB | I²C | ≈ 0.9 V RMS in and out around VCOM → attenuators, gain stages, output coupling capacitors, VCOM pop | 319 · 4.56 | rejected: saves 3.4 USD on the IC, costs four op-amp stages and electrolytics; single-source codec for everything |
| 2 × PCM1861 (hardware-mode ADC) | 4 in | as PCM1865 | pins | as PCM1865 | **3 in stock** | rejected: not available |
| PCM1840 (hardware-mode quad ADC) | 4 in | 113 dB | pins | differential 2 V RMS inputs → 4 differential drivers; TDM only, which the DAC cannot share | 63 · 4.81 | rejected: more analog parts and supply current, second clock domain for the DAC |
| TLV320ADC5140 | 4 in | 106 dB | I²C | differential, mic-oriented | 2 783 · 4.05 | rejected: no better, differential drive |
| ADAU1979 | 4 in | 109 dB | pins | differential 4.5 V RMS | 1 301 · 5.63 | reasonable second source; rejected for four differential drivers and the 6 × 6 mm LFCSP |
| 2 × PCM1808 | 4 in | 99 dB | pins | 5 V analog supply, single-ended | 50 144 · 0.64 | rejected: 99 dB is not "premium" for the dry bass track |
| ES7210 | 4 in | 102 dB | I²C | mic-oriented | 28 964 · 0.90 | rejected: performance |
| PCM3168A / CS42448 | 6 in / 8 out | 107 / 105 dB | I²C | – | 1 512 · 7.56 / none | rejected: oversized, expensive, TQFP-64 |

**Final choice: PCM1865 + PCM5102A.** Both speak plain 64 fs I²S, so one BCK/LRCK pair serves ADC, DAC and MCU; both interface at 2.1 V RMS,
which keeps the converter front-ends passive; the DAC output is ground-centred, so the playback path into the Mix pot has no coupling capacitor and no turn-on thump.
Read from the PCM186x datasheet: full scale 2.1 V RMS single-ended / 4.2 V RMS differential, input impedance 10 kΩ per pin (PCM1865), crystal oscillator 15–35 MHz,
master mode, second data output DOUT2 on a GPIO for channels 3/4 in I²S mode, 135 mW typical at 3.3 V with four channels.
SNR is 110 dB for a differential input and **106 dB for a single-ended input** (THD+N −93 / −87 dB); the input-referred noise is set by the PGA input, so any attenuation in front of the ADC costs SNR one for one.

**ADC channel use**

| Channel | Source | Mode | Expected dynamic range |
|---|---|---|---|
| 1 — bass, post-gain (the recording channel) | BASS and −BASS (inverter: one OPA1692 section) | **differential** | ≈ 109 dB |
| 2 — bass, pre-gain safety track | input buffer output | single-ended | ≈ 105 dB |
| 3/4 — loopback L/R | monitor bus | single-ended | ≈ 105 dB |

**ADC input protection** (the analog side can swing ±9.4 V; the pin may only see −1.7 … +5.0 V, and at full scale it already swings −1.32 … +4.62 V around its 1.65 V bias, so the window between "transparent" and "clamped" is only 0.38 V at node N: ±2.97 V at 0 dBFS, ±3.35 V at the pin's absolute maximum):

```
 op-amp output ──[ R1 1.0 kΩ ]──●── N ──||── ADC pin (10 kΩ to 1.65 V)
 (0 V centred, up to ±9.4 V)    │      C  film/C0G, −3 dB < 2 Hz
                                ├──►|── +VCL     D+ : anode N, cathode +VCL   (limits positive swing)
                                └──|◄── −VCL     D− : cathode N, anode −VCL   (limits negative swing)

 D+ / D− : MMBT3904 with base tied to emitter, used as its collector-base diode (anode = base, cathode = collector)
 ±VCL    : two shunt references (CJ431), one per polarity, shared by all five pins, each able to absorb 30 mA.
           Each reference senses its output through one more diode-connected MMBT3904 biased at 1 mA, so that
           (VCL + one diode drop) is regulated to 3.22 V; VCL itself is ≈ 2.6 V and tracks the clamp diodes over temperature.
```

- **Why not the revision-2 circuit.** Emitter-base junctions as clamps (emitter at N, base at ∓2.5 V) are reverse-biased by 2.5 V + |N| = 5.5 … 5.7 V on the opposite half-wave, above the 5 V V_EBO of the MMBT3906 and at 95 % of the 6 V of the MMBT3904. Emitter-base avalanche degrades a transistor permanently. That circuit is withdrawn.
- **Clamp element now:** the collector-base junction. It has the same near-ideal 60 mV/decade slope and pA leakage, and a 60 V rating (V_CBO). A plain diode or Zener knee is too soft for the 0.38 V window.
- **Every junction, by hand calculation** (N between −3.33 and +3.33 V including all tolerances; VCL = 2.6 V ± 0.1 V):

| Junction | Worst-case reverse voltage | Rating | Used |
|---|---|---|---|
| D+ collector-base (reverse when N is negative) | VCL + \|N\| = 2.7 + 3.33 = **6.0 V** | V_CBO 60 V | 10 % |
| D− collector-base (reverse when N is positive) | 6.0 V | V_CBO 60 V | 10 % |
| D+ / D− emitter-base | 0 V (base tied to emitter) | V_EBO 6 V | 0 % |
| Reference-tracking diodes | never reverse-biased (forward at 1 mA) | – | – |
| CJ431 cathode-anode | 2.7 V | 36 V | 8 % |
| CJ431 cathode current with four pins clamping at once | 4 × 6.2 mA + 1 mA = 26 mA | 100 mA | 26 % |

- **Clamp voltage:** fault current (9.4 − 3.27) V / 1 kΩ ≈ 6.1 mA. The loop regulates VCL + V_D(1 mA) = 3.22 V, so N is held at 3.22 V + 60 mV·log(6.1) = **3.27 V nominal**. Tolerance: reference ±1 % and two 1 % divider resistors (±47 mV together), diode matching (±10 mV) → **3.21 … 3.33 V**, i.e. the pin stays within −1.68 … +4.98 V: inside the absolute maximum in every corner. Temperature cancels to first order because the reference contains the same junction.
- **Transparency:** the 1 µA point lies 227 mV below the 6.1 mA point: 3.04 V nominal, 2.99 V at the low tolerance end. At 0 dBFS (N = 2.97 V) the clamp therefore conducts **≈ 0.06 µA nominal and ≤ 0.6 µA worst case** (error ≤ 0.6 mV at the very peak, < −74 dB); at −0.5 dBFS it conducts < 1 nA.
- **Asymmetric overdrive.** The clamp limits each half-wave at N, but a heavily clipped signal with unequal duty cycle shifts the charge of the coupling capacitor, so the pin can still be pushed beyond −1.7 V for the short half-wave. The current is then limited by R1 to a few milliamps into the pin's internal protection. This happens only when the analog stage itself is driven into clipping by more than 9 dB above ADC full scale; it is stated here and checked in simulation item 7 with a 30/70 duty-cycle overdriven square wave. If the simulated pin current exceeds 2 mA, a second 470 Ω is placed between the capacitor and the pin (costs 0.4 dB of SNR).
- **Level:** 1 kΩ into 10 kΩ costs 0.83 dB of level and SNR, and defines the full-scale level of §2. No further attenuation and no PGA gain is used.
- Checks for the schematic phase: see simulation item 7 in §15.

DAC: FLT, DEMP, FMT strapped; SCK tied low (clock from BCK via the internal PLL); XSMT with pull-down. Output filter per channel **47 Ω + 22 nF C0G** (154 kHz):
the filter resistance is kept small on purpose, because it is the source impedance at the "USB" end of the Mix pot. With the Mix knob fully at USB the bass is attenuated by
47 Ω / 10 kΩ = −46 dB, not infinitely (the pot's own end resistance gives the same order). Fully at BASS there is no bleed, because the BASS end is driven by an op-amp. The schematic phase checks the PCM5102A's capacitive-load limit for 22 nF behind 47 Ω.

## 5. Op-amps [1, 3, 5, 13, 19]

Requirements by position: the Hi-Z input and every stage behind a pot wiper or a mute resistor need pA input bias current (no DC through pots → no scratching, no offset step when a mute opens);
all stages need low noise, low distortion into 2 kΩ and ±10 V operation. Quiescent current matters more than anything else here, because
**idle power is op-amp count × supply current × rail voltage**, and the worst-case power budget (§8.3) is what limits the headphone output.

| Op-amp | Input | en (1 kHz) | Iq / channel typ / max (25 °C) | USD (dual) | Library | Verdict |
|---|---|---|---|---|---|---|
| **OPA1678** | CMOS, 10 pA | 4.5 nV/√Hz | 2.0 / 2.5 mA | 0.86 | Extended, 2 784 | **chosen for the 8 positions that need pA bias** |
| **OPA1692** | bipolar, 300 nA | 4.2 nV/√Hz | 0.65 / 0.75 mA | 1.15 | Extended, 2 923 | **chosen for the 4 positions driven from a low impedance** |
| OPA1642 | JFET, 2 pA | 5.1 nV/√Hz | 1.8 / 2.3 mA | 1.20 | Extended | equal performance, 40 % dearer, saves almost nothing |
| OPA1656 | CMOS | ≈ 3–4 nV/√Hz | 3.9 mA | 1.24 | Extended | twice the supply current for noise nobody can hear behind a pickup |
| OPA2145 | JFET, 2 pA | 7 nV/√Hz | 0.45 / 0.48 mA | 7.30 | Extended, 91 | would cut the buffers' current by 75 %, but 7 USD each, thin stock, input range only to (V+) − 3.5 V |
| NE5532 | bipolar, 200 nA | 5 nV/√Hz | 4 mA | 0.11 | **Basic** | rejected: bias current unusable at Hi-Z input and pot wipers, double the supply current |
| TL072 | JFET | 15–18 nV/√Hz | 1.4 / 2.5 mA | 0.16 | **Basic** | rejected for audio (noise, drive); also rejected for the meter because of its supply current |

**Final choice: two op-amp types.** Revision 1 used OPA1678 everywhere; the worst-case budget showed that this leaves nothing for the headphones, so the four positions that never see a pot or a mute resistor now use OPA1692 (one more Extended part: 3 USD once).

| Package | Type | Amp A | Amp B | Board |
|---|---|---|---|---|
| U_IN | OPA1678 | input buffer (×1) | gain stage 0…+40 dB, unity DC gain | main, next to the bass jack |
| U_MIX | OPA1678 | mix buffer L | mix buffer R | front, next to the Mix pot |
| U_VOL | OPA1678 | volume buffer L | volume buffer R | front, next to the Volume pot |
| U_LINE | OPA1678 | line driver L (×2) | line driver R (×2) | main, rear (behind the 10 kΩ mute resistors, hence pA bias) |
| U_OUT1 | OPA1692 | Thru driver (×1, ground-compensated) | DI driver | main, rear |
| U_OUT2 | OPA1692 | sub buffer (L+R) | inverter for ADC channel 1 | main |

12 amplifiers, no spare. The gain stage sits on the main board beside the buffer; its Gain pot is on the front board as the ground leg of the feedback network, behind a
small series resistor on the main board, so the inverting node itself never crosses the header.
Gain-pot law: the schematic phase picks either a reverse-log pot or a linear pot in a two-resistor "dB-linear" arrangement; target is ≤ ±4 dB deviation from a straight dB scale.

## 6. Headphone amplifier [5, 8, 14, 19]

| Option | Output | Iq | Pop behaviour | USD | Verdict |
|---|---|---|---|---|---|
| **OPA1622** | 145 mA, ±18 V, −119 dB THD+N at 32 Ω | 5.2 mA typ / 6.6 mA max total | enable pin designed for click-free on/off | 3.75 | **chosen** |
| OPA1688 | 75 mA, ±18 V | 3.2 mA | none → needs an output relay | 0.89 | rejected: relay + driver cost more than the difference and add a coil load |
| TPA6120A2 | 700 mA, current feedback | 26 mA | none | 2.63 | rejected: 0.5 W idle, relay, 10 Ω output resistors recommended |
| NJM4556A | 70 mA | 9 mA | none | 0.25 | rejected: distortion and noise a class below, relay |
| INA1620 | OPA1622 + matched resistors | 5.2 mA | enable | 8.50 | rejected: pays for resistors that are not needed in a non-inverting stage |
| 5 V "capless" headphone ICs (TPA6130 etc.) | ≈ 1.5 V RMS | low | good | ≈ 1 | rejected: cannot drive 300 Ω loudly [8] |

**Final choice: OPA1622**, non-inverting, fixed gain ×4 (+12 dB), DC-coupled output with a small series resistor (≈ 2.2 Ω) for stability into cable capacitance.
The Low/High switch is an 18 dB attenuator *in front of* the amplifier (switched on the front board at low impedance), so the feedback node never leaves the main board
and the amplifier's noise gain is constant. Output noise ≈ 2 µV in the Low position.

**What it delivers.** The amplifier itself could deliver far more; the figures are set by the ±10 V rails and by the USB power budget of §8.3
(continuous sine, both channels driven in phase, which is the bass-in-the-centre case):

| Load | Default-power port, typical unit | Default-power port, guaranteed at the worst-case corner (§8.3) | Source advertising 1.5 A or 3 A (§8.2), guaranteed |
|---|---|---|---|
| 300 Ω | 6.4 V RMS, **135 mW** per channel | 2.1 V RMS, 15 mW continuous; music peaks to 6.4 V RMS | 6.4 V RMS, **135 mW** (rail-limited) |
| 80 Ω | 2.4 V RMS, **74 mW** | 0.56 V RMS, 3.9 mW continuous; music peaks ≈ 60 mW | 4.3 V RMS, **≈ 225 mW** |
| 32 Ω | 0.97 V RMS, **29 mW** | 0.22 V RMS, 1.6 mW continuous; music peaks ≈ 25 mW | 1.7 V RMS, **≈ 90 mW** |

- "Music peaks": the 470 µF reservoirs and the 200 mA LDO limit supply short peaks; what the budget bounds is the *average* supply current. Programme material with a crest factor of 12 dB reaches peak powers about 16 times its average.
- In SPL terms for typical headphones (100 dB SPL/mW at 32 Ω, 96 dB/mW at 250–300 Ω): typical unit ≈ 115 dB continuous into 32 Ω and ≈ 117 dB into 300 Ω; worst-case corner ≈ 102 dB continuous with ≈ 114 dB peaks; on a 1.5 A / 3 A source ≈ 119 dB into 32 Ω. That is "loud" in both cases [8]; it is not the 100 mW-plus of a mains-powered headphone amplifier, and the documentation must say so.
- The worst-case corner means all of the following at once: 4.5 V at the connector, every IC at its maximum quiescent current, 78 % converter efficiency and a limiter at the bottom of its tolerance band.
- Above these levels the unit does not distort or brown out: it mutes cleanly and restarts (§10, "overload").
- **The answer to "if not possible, propose a solution" [19]:** default USB power cannot feed a ±10 V analog chain *and* tens of milliwatts into 32 Ω in every tolerance corner. The solution adopted is the Type-C current advertisement (§8.2): on a legacy or default-power port the unit stays inside 500 mA with the figures of columns 2 and 3; on a source that advertises 1.5 A or 3 A (most USB-C chargers, power banks and current laptops) the limiter threshold is raised and the headphone output is no longer budget-limited. Nothing for the user to set. Both columns go into the test plan as target specifications (hand-over to the docs phase).

## 7. LED meter driver [4]

| Option | Verdict |
|---|---|
| **Discrete: precision full-wave peak detector with FET-input hold buffer (one TL064) + 5 comparators + 1 comparator as clip-hold timer (3 × LM393 on +5 V)** | **chosen**: free choice of thresholds, works without firmware, about 0.5 USD, 1 mA per rail |
| LM3915 / LM3916 bar-graph driver | rejected: the TI original is discontinued; the library only has DIP-18 through-hole clones (0.55–0.64 USD). Fixed 3 dB steps for 10 LEDs, 18-pin DIP on a 26 mm high front board, and it still needs an external fast peak detector and a clip-hold circuit |
| MCU ADC + PWM LEDs | rejected: digital in the user interface, dead in a firmware fault, violates the spirit of [6] and "analog feel" |
| TL072 (Basic) as detector op-amp | rejected in revision 2: up to 5 mA per rail worst case for a meter; TL064 does the same job at 1 mA (slew rate 3.5 V/µs is ample for a < 0.1 ms attack on bass signals) |

Behaviour: detector attack < 0.1 ms, release ≈ 0.3 s; thresholds −36 / −24 / −12 dBFS green, −6 dBFS amber, −2 dBFS red (referred to ADC full scale, §2); the red LED is stretched to ≈ 0.7 s by its own RC and the sixth comparator.
**One scale:** the detector output is scaled so that ADC full scale = 2.50 V (clamped at 3.0 V). The threshold ladder is a resistor chain on a dedicated 2.495 V shunt reference (CJ431 on +5 V), so the thresholds are 1.99 V (−2 dBFS), 1.25 V, 0.63 V, 0.158 V and 0.040 V (−36 dBFS; the LM393's ±5 mV offset is ±1 dB there). All thresholds lie inside the LM393 input range at the lowest supply (4.5 V − 1.5 V = 3.0 V).
LED noise control [21]: 1–1.5 mA high-efficiency LEDs, supplied from the 5 V side through an RC filter, comparator outputs slowed with a capacitor, LED return current routed
to the power-entry ground, not through the analog zone.

## 8. Power tree [18, 19, 20, 21]

### 8.1 Rails and why ±10 V

| Option for the analog supply | Analog clip above ADC full scale | 300 Ω headphones | Worst-case idle current of the analog branch (limiter minimum: 262 mA) | Verdict |
|---|---|---|---|---|
| Single 5 V, virtual ground | – | 1.2 V RMS | – | rejected: fails [3] and [8] |
| ±5 V (charge pump from VBUS) | 0 dB | 2.5 V RMS, 20 mW | – | rejected: ADC full scale already needs ±3.3 V; unregulated, depends on VBUS droop |
| ±9 V | 8 dB | 5.7 V RMS, 107 mW | 201 mA | workable; 1 dB less everywhere for 19 mA |
| **±10 V** | **9 dB** | **6.4 V RMS, 135 mW** | **220 mA** | **chosen**: generous headroom [3], proper voltage for high-impedance headphones [8], 16 % limiter margin even at the worst-case corner |
| ±12 V (revision 1) | 11 dB | 7.5 V RMS, 190 mW | ≈ 257 mA (with the present op-amp set) | rejected in revision 2: the budget closes only at typical values; at the worst-case corner the idle current alone reaches the limiter |
| ±15 V | 13 dB | 9.5 V RMS | > 300 mA | rejected: exceeds the budget at idle |

### 8.2 Topology

| Block | Choice | Alternatives and why not |
|---|---|---|
| USB-C sink [19] | 16-pin USB 2.0 receptacle, **5.1 kΩ from CC1 and from CC2 to ground** (separate resistors), shield to chassis, USBLC6-2SC6 on D± and VBUS, ferrite + 10 µF on VBUS (≤ 10 µF directly on VBUS for the inrush rule) | USB-PD negotiation: not needed (the Type-C current advertisement is read by two comparators, see the row "Use of a stronger source") |
| Budget guard and inrush | **TPS2553** in front of the boost converter only, **RILIM = 88.7 kΩ 1 %** → 262 / 299 / 342 mA (min / nom / max from the datasheet equations, resistor tolerance included), constant-current type, soft start, FAULT output used (§10) | none: the boost inductor and diode would charge the reservoir capacitors straight from VBUS (inrush), and a fault could pull the port far over 500 mA. Limiter in front of *everything*: an overload would brown out the MCU and drop USB, and the worst-case current left for the analog branch would be lower (387 − 154 = 233 mA) |
| Use of a stronger source [19, 8] | **Type-C current advertisement:** two comparators (one LM393) watch CC1 and CC2. Above 0.66 V (the source advertises 1.5 A: 0.70–1.16 V, or 3 A: 1.31–2.04 V; default power is 0.25–0.61 V) a 2N7002 switches 84.5 kΩ in parallel with RILIM → 543 / 604 / 672 mA. Port maximum then 672 + 136 + 18 = 826 mA of the ≥ 1 500 mA offered. If the source lowers its advertisement the threshold follows within microseconds (the standard allows 60 ms) | Rejected alternatives: no use of the advertisement (revision 2: "deliberate limit"; leaves 1.6 mW guaranteed into 32 Ω); USB-PD negotiation (needs a PD controller and firmware; contradicts "digital only where unavoidable"); MCU reading CC through its ADC (firmware dependency in the power path). Cost of the adopted option: one Basic LM393, one Basic 2N7002, four resistors; purely analog; invisible to the user; a USB-A-to-C cable (56 kΩ Rp) and every legacy port read as default power |
| Positive raw rail | **TPS61085**, 5 V → **+11.7 V**, **650 kHz** fixed-frequency PWM, 22 µH, soft-start capacitor, 0.1 % feedback divider | 1.2 MHz setting: smaller inductor but higher switching loss, and efficiency is what the worst-case budget needs; MT3608 / SX1308 (0.10 USD): thin datasheets, skip-mode behaviour at light load not specified; +11.5 V (revision 2): no tolerance stack, see below |
| Negative raw rail | two Schottky diodes + two capacitors on the boost switch node → ≈ −11.3 V at idle | TPS65131 dual converter (3.44 USD, second inductor): more parts, no benefit after the LDO; a second switcher (inverting): second frequency → beat tones, exactly what [21] warns about |
| ±10 V regulation | **TPS7A39**: one IC, both polarities, ≥ 50 dB PSRR to 2 MHz, 21 µV RMS noise, outputs track ratiometrically during start-up, one enable, ≥ 200 mA current limit per rail; dropout ≤ 0.35 V at 110 mA; the weaker (negative) raw rail keeps ≥ 1.0 V of headroom in the worst case, see the tolerance stack below | TPS7A4901 + TPS7A3001 (3.85 USD, well stocked): the fallback if TPS7A39 stock (174) runs out; two ICs, soft-start capacitors must be matched for tracking; 78L10/79L10 or LM317/LM337: no enable, no tracking → turn-on thumps |
| 3.3 V | two **LP5907-3.3** from +5 V: `+3V3` (MCU, flash, converter logic) and `+3V3A` (converter analog supplies) | buck converter: second switching frequency for 0.15 W saved; AMS1117 (Basic): 1.1 V dropout fails at VBUS = 4.5 V and its PSRR is poor against USB whine |
| Filtering | LC (ferrite + 10 µF) after the boost and after the inverter, 470 µF reservoir on each raw rail, RC/ferrite decoupling per op-amp group | – |

There is **one** switching frequency in the product (650 kHz, more than thirty times the top of the audio band), so there is nothing to synchronise and no
difference tone can exist [21]. The converter always runs in fixed-frequency PWM because the analog idle load (≥ 50 mA at 11.7 V) keeps it in continuous or near-continuous conduction (22 µH: ripple ≈ 0.2 A, average input ≥ 0.14 A).

**Raw-rail tolerance stack** (why +11.7 V, and why headroom is sensed instead of an absolute voltage):

| Quantity | Minimum | Nominal | Maximum |
|---|---|---|---|
| Boost output: V_FB 1.238 V ± 0.65 % (datasheet), divider 0.1 % | 11.60 V | 11.70 V | 11.80 V |
| Boost diode minus two inverter diodes (B5819W, 30…110 mA) | −0.45 V | −0.40 V | −0.35 V |
| Inverter droop, ≈ 1.2 Ω at 33 mA (idle) … 110 mA (peak) | −0.13 V | −0.04 V | −0.04 V |
| **Negative raw rail, magnitude** | **11.02 V** (peak load) | 11.26 V | 11.41 V |
| TPS7A39 negative dropout at 110 mA, −10 V output ± 1.5 % | | | 0.35 V → raw must stay beyond −10.50 V |
| **Headroom of the negative raw rail over the regulated −10 V** | **≥ 0.87 V** at peak load (1.02 V at nominal −10.0 V output) | 1.26 V | 1.56 V |
| Supervisor threshold on that headroom (raw minus regulated, so the output tolerance cancels) | 0.55 V | 0.60 V | 0.65 V |
| Window normal operation → mute | ≥ 0.22 V | | |
| Window mute → dropout (0.35 V) | ≥ 0.20 V | | |

The positive raw rail has 1.6 V of headroom or more and is never the limiting one, so only the negative rail is supervised. Sensing headroom rather than an absolute voltage removes the LDO output tolerance and the reference tolerance of the comparator from the stack.
With +11.5 V (revision 2) and absolute thresholds the same stack left windows of about 0.05 V. The price of +0.2 V is 4 mA at the port in the worst case.

### 8.3 Power budget, typical and worst case

Conditions. **Typical:** VBUS 5.0 V, typical quiescent currents, boost + inverter efficiency 84 %. **Worst case:** VBUS 4.5 V at the connector (4.45 V at the boost input),
maximum quiescent currents at 25 °C from the datasheets, efficiency 78 %, limiter at the edge of its tolerance band. Reproduce with `.venv/bin/python support/power_budget.py`.

| Consumer | Rail | Typical | Worst case |
|---|---|---|---|
| 8 × OPA1678 amplifier (2.0 / 2.5 mA) | ±10 V | 16.0 mA | 20.0 mA |
| 4 × OPA1692 amplifier (0.65 / 0.75 mA) | ±10 V | 2.6 mA | 3.0 mA |
| OPA1622, 2 channels (2.6 / 3.3 mA) | ±10 V | 5.2 mA | 6.6 mA |
| TL064 meter detector (0.2 / 0.25 mA × 4) | ±10 V | 0.8 mA | 1.0 mA |
| LDO ground current, dividers, clamp references, mute bias | ±10 V | 1.5 mA | 2.0 mA |
| **Analog rails, per rail** | | **26.1 mA** | **32.6 mA** |
| Boost output power: 11.7 V × 2 × rail current | | 0.61 W | 0.76 W |
| **Analog branch current at the limiter** (÷ efficiency ÷ input voltage) | +5 V | **146 mA** | **220 mA** |
| RP2040 at 48 MHz, USB active | +3V3 | 25 mA | 50 mA |
| Flash, pull-ups | +3V3 | 3 mA | 7 mA |
| PCM1865 (135 mW typical, 145 mW maximum) | +3V3 / +3V3A | 41 mA | 44 mA |
| PCM5102A (idle / full-scale output) | +3V3 / +3V3A | 19 mA | 35 mA |
| **Digital branch** (linear regulators: rail current = 5 V current) | +5 V | **88 mA** | **136 mA** |
| LEDs (≤ 6 × 1.5 mA), 6 × LM393, 3 × CJ431 references | +5 V | **8 mA** | **18 mA** |
| **Idle total at the port** | | **≈ 243 mA = 1.2 W** | **374 mA = 1.68 W** |

| Limiter and port limit | Minimum | Nominal | Maximum |
|---|---|---|---|
| TPS2553 threshold with RILIM = 88.7 kΩ ± 1 % (IOS = 25230 / R^1.016, 23950 / R^0.977, 22980 / R^0.94) | 262 mA | 299 mA | 342 mA |
| **Highest possible port current** = limiter maximum + digital maximum + 5 V maximum | | | 342 + 136 + 18 = **496 mA ≤ 500 mA** |
| Threshold when the source advertises 1.5 A / 3 A (RILIM ∥ 84.5 kΩ = 43.3 kΩ) | 543 mA | 604 mA | 672 mA (port: 826 mA of ≥ 1 500 mA offered) |

| Margin: is the limiter outside normal operation? | Typical | Worst case |
|---|---|---|
| Analog branch at idle / limiter threshold that applies | 146 / 299 mA | 220 / 262 mA |
| Margin | 153 mA (51 %) | 42 mA (16 %) |
| Power this leaves for the headphone load, after conversion | 0.64 W | 0.15 W |
| Continuous sine into 32 Ω / 80 Ω / 300 Ω, both channels | 29 / 74 / 135 mW | 1.6 / 3.9 / 15 mW |
| The same on a source advertising 1.5 A / 3 A (limited by the LDO's 200 mA and the rails) | 121 / 300 / 135 mW | 91 / 227 / 135 mW |

- The limiter is a **fault protection**: with no headphone load it is never reached, even at the worst-case corner. It is reached only when the average headphone power exceeds the last row; what happens then is defined in §10.
- Over the full −40…125 °C range the op-amp maxima are about 12 % higher (OPA1678 2.8 mA); the unit works at room temperature inside a case that warms by about 4 K, so the 25 °C maxima are the relevant ones.
- "Reasonably low" idle power [18]: 1.2 W typical. What was done to get there from revision 1 (1.75 W): rails ±12 → ±10 V, four amplifiers changed to OPA1692, TL072 → TL064, comparators moved to the 5 V side, 650 kHz switching.
- Hold-up after VBUS disappears (470 µF per raw rail, idle load): the negative rail stays in regulation for ≈ 20 ms typical and **≥ 9 ms worst case** (0.7 V of usable headroom at 33 mA); the positive rail longer. The mute circuit needs < 1 ms (§10).
- **Assumptions that carry the worst-case margin** and must be confirmed by the schematic phase (hand-over, §15): converter efficiency 84 % typical / 78 % minimum at 60–70 mA load including the inverter, and the 25 °C maximum supply currents.

### 8.4 Power-bank keep-alive [20]

Idle draw ≈ 240 mA typical and not below ≈ 200 mA for any combination of parts. Typical power banks switch off when the load stays below 50–100 mA for 30 s or more.
The device stays at least two times above that, so **no keep-alive circuit is needed and none is fitted.** (If a later low-power version idled below 100 mA, the fix would be a periodic 150 mA / 100 ms dummy-load pulse, not a constant load.)

## 9. Grounding and isolation concept [21]

**Ground.** One net `GND`, one uninterrupted plane on In1.Cu (assumption A04). Separation is geometric:

- Rear right: USB-C, ESD, limiter, boost converter and its inverter, MCU, flash, crystal. Their return currents close locally under themselves.
- Centre: ADC and DAC straddle the border; their decoupling returns define the **star point** where "analog" and "digital" meet.
- Left and front: bass jack, input buffer and gain stage, Thru/DI/line/sub drivers; front board: mix, volume, meter. The headphone amp sits front right next to its jack,
  with its supply decoupling and the headphone ground return connected at the jack sleeve.
- The boost converter's hot loop (switch, diode, output capacitor) is kept on the top layer over solid plane, the farthest point from the bass jack (diagonal ≈ 110 mm).
- No signal trace crosses a gap in the power plane (In2.Cu) [25].

**Chassis — decided, not left to the bench.** The Amphenol ACJS-MHOM has a metal bore and thread that is its sleeve contact ("chassis ground connection" in the distributor data). Consequences, taken as design facts:

- The rear panel is bonded to `GND` through the bushings of **Line L, Line R and Sub**, three points within 35 mm on the rear edge. This rear-edge zone *is* the chassis bond. The USB-C shell and the XLR shell land on the same panel; `CHASSIS` and `GND` are joined on the board along that edge only, and nowhere else.
- The **Thru jack is insulated from the panel**: an oversize hole and a pair of nylon shoulder washers for a 3/8 in bushing (enclosure hardware list). Without that, the panel would short the 10 Ω in its sleeve and the ground compensation would do nothing.
- The Neutrik NMJ6HCD2 front jacks have a plastic housing and nose; they are assumed to be insulated from the front panel. This is checked with an ohmmeter on the first parts; if it is wrong, the same shoulder-washer set is used on the bass input so that its sleeve reaches ground only through the board, at the input buffer.
- XLR pin 1 goes to chassis (AES48); the lift switch opens it (10 nF remains for RF).

**Ground loops and USB isolation, assessed.**

| Loop | Path | Mitigation in v1 |
|---|---|---|
| Computer (earthed) ↔ powered monitors / sub (earthed) | USB ground ↔ audio cable screen | impedance-balanced outputs: the receiver rejects the ground difference as common mode. TS cable into an unbalanced monitor: no rejection, like every non-isolated interface |
| Computer ↔ stage box / mixer | via the DI cable | ground-lift switch on XLR pin 1 |
| Computer ↔ bass amp (earthed) | via the Thru cable screen | ground-compensated Thru driver on an insulated jack: sleeve tied to ground through 10 Ω, the driver adds the sleeve voltage to the signal (≈ 30–40 dB hum rejection); or use the DI |
| USB "whine" (computer supply noise on VBUS and ground) | conducted | ferrite + LC on VBUS, every rail re-regulated by an LDO with ≥ 50 dB PSRR to 2 MHz, chassis bond at the rear edge so shield currents do not flow through the analog zone |

Full galvanic isolation (USB isolator ADuM3160 class + 2 W isolated DC/DC) would remove the first three loops completely. It was **not fitted**: it costs about 8–10 USD and
20 % of the power budget (isolated converter efficiency), adds an unsynchronised second switching frequency, and the balanced/lifted outputs already break the loops in the intended set-ups.
Because the device is full speed, an isolator remains possible for v2 without touching the audio design.

## 10. Muting and pop suppression [9, 11, 14, 19]

No relay, no microcontroller. An analog supervisor built from LM393 comparators (powered from +5 V, so it works before and after the analog rails) produces two mute lines and the regulator enable:

| Line | State | Acts on |
|---|---|---|
| `RAILS_EN` | high when VBUS > 4.2 V **and** the negative raw rail is beyond −10.6 V at start (LDO still off, converter unloaded) **and** no fault is latched | TPS7A39 enable |
| `MUTE_PWR` | asserted (= muted) when any of: `RAILS_EN` low · headroom of the negative raw rail < 0.6 V (§8.2) · TPS2553 `FAULT` low; and for 0.6 s after the regulated rails are up again | OPA1622 enable (headphones), BJT shunts on Line L, Line R, Sub, Thru and DI hot legs, DAC XSMT (wired-AND with the MCU pin) |
| `MUTE_MON` | `MUTE_PWR` **or** a plug is in the headphone jack (sleeve-normal contact open) | JFET shunts at the two line-driver inputs (so Line L, Line R and Sub together), plus the BJT shunts on those three outputs |

| Event | What happens |
|---|---|
| Power-up | Boost converter soft-starts into the unloaded reservoirs → negative raw rail good → `RAILS_EN` → TPS7A39 ramps +10 V and −10 V together (ratiometric tracking), so every DC-coupled op-amp output stays at 0 V during the ramp → outputs un-mute 0.6 s later. The DAC is in soft-mute until a stream runs |
| Power-down | The VBUS comparator mutes everything in < 1 ms and drops `RAILS_EN`; the reservoirs keep the rails in regulation for ≥ 9 ms; the BJT shunts keep their base drive from a small hold-up capacitor while the rails collapse |
| **Overload** (average headphone power above the budget, or a shorted output) | The boost converter is a constant-power load: once the limiter is in constant-current mode the converter's input collapses towards its 2.2 V lockout and it stops delivering; at that input it could not even carry the idle load, so removing the headphone load alone would not bring it back. Therefore: (1) the negative raw rail's headroom falls below 0.6 V → `MUTE_PWR` within < 1 ms, while both LDOs are still in regulation (≥ 0.2 V above dropout); (2) the same event latches a fault for ≈ 0.3 s, which **drops `RAILS_EN`: the TPS7A39 is switched off**, the regulated rails ramp down together with all outputs already muted, and the converter sees no load at all; (3) the converter's input recovers, it soft-starts into the reservoirs; (4) from here the sequence is **exactly the power-up sequence** above, which is the one that is designed and simulated anyway. A sustained overload repeats this cycle about once per second: silence, no thump, no USB drop-out (the digital branch is not behind the limiter), no thermal cycling of the limiter. `FAULT` (7.5 ms deglitch) holds the latch for slow or thermal faults. If simulation item 5 shows that the converter does not restart reliably from a collapsed input at the worst-case corner, the same latch also pulses the boost converter's EN pin |
| Headphones in [9, 11] | sleeve-normal contact opens → `MUTE_MON` → line and sub fall silent with a ≈ 10 ms ramp (JFET gate RC). Depth: JFET shunt −40 dB at the driver input plus BJT shunt ≈ −40 dB at the output → **≈ 80 dB** |
| Headphones out | `MUTE_MON` releases after ≈ 0.3 s, ramped |
| Bass cable in/out | tip-normal contact shorts the amplifier input while the jack is empty; no DC on the input node; sleeve mates before tip (assumption A19) |

Comparator count: meter 6, supervisor 4 (VBUS, raw-rail start threshold, raw-rail headroom, timer/latch), Type-C advertisement 2 = 12 = six LM393.

**Mute elements.**

- Input shunt: **MMBFJ113** (pinch-off −0.5 … −3 V, ≤ 100 Ω on) behind a **10 kΩ** series resistor → −40 dB. Un-muted, its gate is at −10 V. The node can carry at most ±4.6 V
  before the ×2 line driver itself clips, so the gate-channel voltage is never less negative than −5.4 V: at least 2.4 V beyond the worst-case pinch-off, i.e. the JFET is off at every level the path can pass.
  (Revision 1 used MMBFJ111, whose −3 … −10 V pinch-off cannot be guaranteed off.) The 10 kΩ adds 12.8 nV/√Hz, which puts the line-output noise floor at ≈ −105 dBu; the line drivers are OPA1678, so opening or closing the shunt causes no offset step.
- Output shunt: 2SC3326 (≈ 1 Ω on, V_EBO 25 V) after the 100 Ω build-out resistor; base at −10 V when un-muted.
- Without power the JFETs conduct: the monitor outputs are muted by default.

A relay per output was the alternative: six changeover contacts for Line/Sub/Thru/DI plus two for headphones = four signal relays, ≈ 4 USD, ≈ 80 mA of coil current
that the budget does not have. Rejected.

## 11. Board partition, controls and connectors [22, 23, 26, 27]

One PCB design, two sections joined by break-off bridges (assumption A05), all parts on the top side:

| Section | Carries | Size (concept) |
|---|---|---|
| **Main board** (horizontal, 3.5 mm above the tray floor) | all jacks, XLR, USB-C, lift switch, power, MCU, converters, input buffer and gain stage, Thru/DI/line/sub drivers, headphone amp, mute supervisor | ≈ 114 × 88 mm |
| **Front board** (vertical, behind the front panel, plugs into the main board with a right-angle 2 × 12 header) | 3 pots, 2 toggles, 6 LEDs, pad attenuator, mix and volume buffers, headphone attenuator, meter | ≈ 108 × 26 mm, lower corners notched over the two front jacks |

Header signals (24 pins, grounds interleaved between audio lines): buffer output to the pad, pad output, gain-pot leg, BASS (to the Mix pot and meter), DAC L/R, monitor bus L/R, volume L/R, headphone-amp inputs L/R, +10 V, −10 V, 2.5 V meter reference return, +5 V LED, LED return, connected-LED line.

| Control / connector | Part | LCSC | Stock | Note |
|---|---|---|---|---|
| Bass in, Phones | Neutrik NMJ6HCD2 | C368502 | 772 | 18.2 × 15.7 mm body, axis 7.5 mm above the board, Ø 11.4 mm panel hole, nut-mounted; T/R/S each with a normal contact (input short, plug detection) |
| Line L, Line R, Sub, Thru | Amphenol ACJS-MHOM | C4991596 | 72 | 15.75 × 12.7 mm, axis 6.5 mm, Ø 10 mm hole, metal bushing = sleeve (§9). Fallback with more stock: Hooya PJ-611A (C309279, 588, 12.6 mm wide, plastic body, different footprint) |
| DI out | Neutrik NC3MAAH | C368463 | 238 | 25.3 mm flange, Ø 22 mm hole, two M3 flange holes |
| USB | TYPE-C-31-M-12 | C165948 | 279 849 | 16-pin, mid-mount, 4 through-hole shell tabs |
| Ground lift | Shou Han **SK12D07VG4**, SPDT slide, 4 mm handle | C393937 | 72 471 | recessed in a slot on purpose (must not be moved by accident on stage). The schematic phase confirms the handle direction (parallel to the board) from the drawing; alternative MSK12C02 (C431540) |
| Pad | Dailywell **2MS1T1B1M2QES**, SPDT on-on | C908280 | 759 | Dailywell part-number key (from the datasheet): `M2` = PC through-hole, `M1` = solder lug, `B1` bushing 10-48 UNS (4.8 mm) → panel hole Ø 5.2 mm |
| Phones gain | Dailywell **2MD1T1B1M2QES**, DPDT on-on, PC through-hole | **C908282** | **36** | replaces C496170 of revision 1, which is the solder-lug (`M1`) version. Thin stock, accepted for a batch of 5 and recorded as risk A7. Fallback: CAX MTS202YB-10.8 (C56132233, 196; larger body, M6 bushing, needs its own footprint and a Ø 6.2 mm hole) |
| Gain | Alps RK09K, single, 10 kΩ | e.g. C202373 | 5 492 | taper to be confirmed from the Alps code table by the schematic phase |
| Mix | Alps RK09L, dual, 10 kΩ linear | e.g. C470448 | 2 905 | " |
| Volume | Alps RK09L, dual, 10 kΩ log | e.g. C470463 | 733 | " ; a 9 mm pot under a 19 mm knob is the "large" volume control |
| LEDs | 0603 SMD on the front board (red C2286 Basic; green and amber from the Basic list) | – | – | avoids height-critical through-hole LEDs |
| Light pipes (6) | rigid clear press-fit panel light pipe, 2 mm class (e.g. Bivar PLP2 series) | not a JLCPCB assembly part | – | panel hardware, fitted by the user; type, length and hole are fixed by the enclosure phase and listed in `enclosure/order/hardware_parts.csv` |
| Thru jack insulation | nylon shoulder washer pair for a 3/8 in bushing | not a JLCPCB assembly part | – | enclosure hardware (§9) |

Through-hole parts: jacks, XLR, pots, toggles, slide switch, headers, USB shell tabs. All on the top side → Economic PCBA is the target [27].

## 12. PCB constraints handed to the layout phase [24, 25, 28]

- Stack-up: JLCPCB standard 4-layer, 1.6 mm, F.Cu signal / In1.Cu solid `GND` / In2.Cu split power (`+5V`, `+3V3`, `+3V3A`, `+10V`, `−10V`, made with kicad-splitplane) / B.Cu signal.
- USB D± as a 90 Ω differential pair from JLCPCB's impedance calculator for the chosen stack-up; the pair is short (connector → ESD → MCU, all in the rear-right corner).
- Hi-Z node (jack tip → coupling capacitor → buffer input): a few millimetres long, guard ring driven from the buffer output, no plane cut-outs, no digital trace within 15 mm.
- Front and main sections joined by 2–3 mouse-bite bridges (KiKit or drawn directly); bridge positions away from the header and the pots.
- `CHASSIS` joins `GND` only along the rear connector edge (§9).

## 13. First cost estimate per unit (batch of 5)

Prices: JLCPCB library on 2026-11-12; fees from JLCPCB's published PCBA price structure; the enclosure is an estimate because JLCCNC quotes only after a logged-in upload (assumption A28). The JLCPCB and enclosure phases replace these figures with itemised ones.

| Item | Per batch of 5 | Per unit |
|---|---|---|
| ICs and semiconductors (§1) | | ≈ 30 |
| Connectors, pots, switches, headers | | ≈ 24 |
| Passives, electrolytics, inductor, LEDs (≈ 250 parts, almost all Basic) | | ≈ 5 |
| 4-layer PCB ≈ 114 × 121 mm incl. front board | ≈ 35 | 7 |
| Assembly: set-up + stencil ≈ 10; ≈ 30 Extended part types × 3 USD ≈ 90; SMT placement ≈ 6; through-hole soldering ≈ 20 | ≈ 130 | 26 |
| Shipping (DHL-class), without import VAT | ≈ 30 | 6 |
| **Assembled electronics** | | **≈ 98 USD** |
| Enclosure: 4 CNC parts in 6061, bead-blasted, black anodised, laser-marked (estimate, range 60–120) | ≈ 425 | ≈ 85 |
| Knobs (3), feet, screws, standoffs, light pipes, shoulder washers | | ≈ 12 |
| Enclosure shipping | ≈ 25 | 5 |
| **Complete unit** | | **≈ 200 USD (range 170–240)** |

**Main cost drivers:** (1) the CNC enclosure, ≈ 43 % of the unit; (2) the Extended-part fees, ≈ 19 USD per unit at 5 boards (they fall to under 5 USD at 20 boards);
(3) connectors and controls, ≈ 24 USD; (4) PCM1865 + TPS7A39 + OPA1622, ≈ 16 USD.

**Savings taken:** Basic parts for all comparators, crystals, diodes, small transistors and passives; no relays; no transformer; no isolator;
3 USD of MCU + flash instead of an XMOS solution; rear jacks at 1.83 instead of 3.27 USD; converters that need no op-amp front-ends; single switching converter; all parts on one side (Economic PCBA); one PCB order for both boards; 2.5-D-only machining of the enclosure.

**Savings considered and rejected** (they would hurt sound, robustness or feel):

| Saving | Would save | Why not |
|---|---|---|
| Sheet-metal enclosure | ≈ 40 USD | see `03_enclosure_concept.md`: alignment, mass, feel, marking |
| Generic 0.5 USD jacks everywhere | ≈ 10 USD | plastic nuts and unknown contact quality on the two jacks that are used daily; rear already uses the cheaper Amphenol |
| One op-amp type (OPA1678 everywhere) | 3 USD per batch + 0.6 USD per board | costs 46 mA at the port in the worst case, which is the whole headphone margin |
| NE5532 / TL072 (Basic) instead of OPA1678 / OPA1692 | ≈ 7 USD | bias current at the Hi-Z input and pot wipers, noise, and a supply current the budget cannot carry |
| AK4619 single codec | ≈ 3.4 USD | four extra op-amp stages, coupling capacitors |
| 78L10 / 79L10 instead of TPS7A39 | ≈ 5 USD | no tracking, no enable → thumps [14], poor HF PSRR [21] |
| MT3608 instead of TPS61085 | 0.45 USD | unspecified light-load behaviour next to an audio circuit |
| Dropping the BJT output shunts | 0.5 USD | power-down thumps into powered monitors and a PA |
| Thinner tray floor (3 mm) | ≈ 3 USD | 100 g less mass, no thread engagement for the panel screws |

## 14. Where the SPEC was overcomplicated, and the simpler alternative chosen

| SPEC wording | Simpler alternative used | Ref. |
|---|---|---|
| Symmetrically driven balanced outputs (implied) | impedance-balanced outputs | A03 |
| Separate AGND / DGND with star point | one plane, partitioned by placement | A04 |
| "Synchronised" switching regulators | only one switching regulator exists | A17 |
| Pad at the instrument jack (implied) | pad after the buffer, at low impedance | A08 |
| DFU class bootloader | DFU detach into the ROM bootloader | A02 |
| 96 kHz preferred | fixed 48 kHz, one clock, no rate switching | A01 |
| USB isolation "assess" | assessed, not fitted; loops handled at the outputs | A18 |
| Keep-alive "if needed" | not needed | A16 |
| Electronic pop suppression at the bass jack (implied) | the jack's own shorting contact | A19 |
| Mute by relay (common practice) | shunt JFET/BJT, default-muted without power | §10 |

## 15. Open points and simulation list for the schematic phase

Simulate with ngspice (each item becomes a deck with limits):

1. Input buffer and gain stage: noise (EIN), LF response (−1 dB at 10 Hz including the 470 µF gain-leg capacitor at +40 dB), clipping levels on ±10 V.
2. **DC offsets**: worst-case stack-up from the bass jack to the headphone and line jacks against the targets of §2.
3. Peak detector: attack < 0.1 ms, release, clip hold, threshold accuracy.
4. Headphone amp into 32 Ω and 300 Ω with cable capacitance (stability, swing).
5. **Overload**, at the worst-case corner (4.45 V at the converter input, limiter 262 mA, maximum supply currents, 78 % efficiency): the limiter modelled as a current source, the converter as a regulated constant-power stage with its 2.2 V lockout and soft start, reservoirs, headroom comparator, fault latch, `RAILS_EN`, mute. Confirm that `MUTE_PWR` asserts before either LDO leaves regulation, that the converter restarts with the LDO off (otherwise add the EN pulse), that the cycle equals the power-up sequence, and that no output moves by more than a few millivolts. Repeat with the 543 mA threshold.
6. Power-up and power-down: rail ramps (tracking), mute timing, hold-up ≥ 9 ms; negative raw rail over the tolerance stack of §8.2.
7. **ADC input clamp**: THD at −1 dBFS and at 0 dBFS; clamp voltage at ±9.4 V drive over −10…+60 °C and over the reference tolerance (pin must stay inside −1.7 … +5.0 V); error current at 0 dBFS ≤ 1 µA; **asymmetric overdrive**: 30/70 duty-cycle square wave at ±9.4 V, pin voltage and pin current (limit 2 mA); reference loop stability with four pins clamping. **Plus, by hand calculation in the schematic notes (SPICE BJT models have no junction breakdown): the rated reverse voltage of every clamp junction against its worst-case stress**, as in the table of §4.
8. **Mute JFET**: off-state distortion at the maximum node level (±4.6 V) with the worst-case pinch-off (−3 V); mute depth with 100 Ω on-resistance.
9. Negative raw rail under load (charge-pump output resistance) keeps ≥ 0.5 V above the TPS7A39 dropout at 110 mA.
10. LF response of the DI and Thru coupling; ground-compensated Thru driver (rejection of a voltage on the sleeve).

Hand-over items that are assumptions here and must be closed by the named phase:

- **Schematic phase:** converter efficiency at 60–70 mA load including the inverter (datasheet curves or simulation) against the 84 % / 78 % used in §8.3; supply currents against the 25 °C maxima; if either is worse, re-run `support/power_budget.py` and report the new margin.
- **Firmware phase:** RP2040 at 48 MHz as PIO I²S slave has about 15 system clocks per 3.072 MHz bit-clock period; verify the sampling margin of the PIO programs. The power budget already allows a higher system clock (50 mA allowance for the MCU).
- **Docs phase:** both headphone columns of §6 (default-power port and 1.5 A / 3 A source) are target specifications in the test plan, together with a bench measurement of idle current, converter efficiency and the overload cycle.

Open points:

1. Confirm the PCM1865 master-mode register set, the differential/single-ended input routing and the DOUT2 pin against the register map; keep BCK/LRCK on MCU pins usable in both directions (§3 fallback).
2. Confirm pot tapers and shaft types from the Alps code tables for the in-stock part numbers; choose the gain-law circuit.
3. Confirm the SK12D07VG4 handle direction; pick the green and amber LED types; check whether any chosen part is flagged "Standard PCBA only".
4. Measure on the first parts whether the NMJ6HCD2 nose is insulated from its sleeve contact (assumed yes, §9).
5. Check the PCM5102A capacitive-load limit for the 47 Ω + 22 nF output filter (§4).
