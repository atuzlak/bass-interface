# bass-(inter)face · prototype v1 — System block diagram

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 01 – Block diagram (SPEC deliverable 2) |
| Phase / date | architecture · 2026-11-12 · revision 3 (±10 V rails, two op-amp types, worst-case power budget, Type-C current advertisement, regulator shut-off on overload) |

Three views of the same system: the analog path, the USB audio path and the power path. Part choices and the reasons are in `02_architecture.md`.
Levels: ADC full scale = 2.31 V RMS (+9.5 dBu) and DAC full scale = 2.1 V RMS (+8.7 dBu) on the internal monitor bus. Brackets are SPEC requirement numbers.

## 1. Analog signal path (works without computer, enumeration or firmware) [1–14]

```mermaid
flowchart LR
  subgraph FRONT_IN["Front panel"]
    JIN["BASS IN<br/>6.35 mm Neutrik NMJ6HCD2<br/>tip-normal shorts input when empty"]
    PAD["PAD toggle<br/>0 / -10 dB"]
    GAINPOT(["GAIN pot"])
    METER["5-LED meter<br/>-36 / -24 / -12 / -6 / -2 dBFS<br/>peak detect, clip hold"]
    CONLED(("connected<br/>LED"))
  end

  JIN -->|"Hi-Z node, 2.2 MOhm"| BUF["Input buffer x1<br/>OPA1678, 10 V split rails<br/>accepts +17 dBu"]
  JIN -. "sleeve-normal contact" .-> CONLED

  BUF --> THRUDRV["Thru driver x1, OPA1692<br/>ground-compensated"] --> JTHRU["THRU OUT<br/>6.35 mm TS<br/>jack insulated from panel"]
  BUF --> DIDRV["DI driver, OPA1692<br/>-20 dB, 150 Ohm per leg<br/>impedance-balanced<br/>phantom-proof"] --> JXLR["DI OUT XLR-M<br/>+ GND LIFT switch"]
  BUF --> PAD --> GAIN["Gain stage<br/>0 ... +40 dB, DC gain 1<br/>OPA1678"]
  GAINPOT -.- GAIN

  GAIN --> BASS(("BASS<br/>post-gain"))
  BASS --> DET["Full-wave peak detector<br/>attack under 0.1 ms<br/>TL064 + 3x LM393<br/>2.5 V reference ladder"] --> METER

  BASS -->|"same signal to L and R"| MIXPOT(["MIX pot<br/>dual linear cross-fade"])
  DACL["from DAC L"] --> MIXPOT
  DACR["from DAC R"] --> MIXPOT
  MIXPOT --> MIXBUF["Mix buffers L/R x1<br/>OPA1678"]
  MIXBUF --> BUS(("MONITOR BUS<br/>L / R"))

  BUS --> VOLPOT(["VOLUME pot<br/>dual log"]) --> VOLBUF["Volume buffers L/R x1<br/>OPA1678"]

  VOLBUF --> HPSW["PHONES toggle<br/>Low -6 dB / High +12 dB<br/>(input attenuator)"] --> HPAMP["Headphone amp x4<br/>OPA1622, DC-coupled<br/>enable = mute"] --> JHP["PHONES<br/>6.35 mm Neutrik NMJ6HCD2"]

  VOLBUF --> MONMUTE{{"Monitor mute<br/>10 kOhm + MMBFJ113 shunt at driver inputs<br/>+ BJT shunt at outputs"}}
  JHP -. "sleeve-normal contact:<br/>plug in = mute monitors" .-> MONMUTE
  MONMUTE --> LDRV["Line drivers L/R x2, OPA1678<br/>impedance-balanced"] --> JLINE["LINE L / LINE R<br/>6.35 mm TRS"]
  LDRV --> SUBSUM["Sub: L+R sum, buffer, OPA1692<br/>impedance-balanced"] --> JSUB["SUB OUT<br/>6.35 mm TRS"]

  SUP["Supervisor<br/>(2x LM393 on +5 V, analog)<br/>power-up delay, fast power-fail,<br/>raw-rail headroom, limiter FAULT,<br/>regulator enable"] -.-> MONMUTE
  SUP -.-> HPAMP
  SUP -. "BJT shunts" .-> JTHRU
  SUP -. "BJT shunts" .-> JXLR

  BUF -->|"ch 2: safety, pre-gain"| ADCTAP[/"to ADC"/]
  BASS -->|"ch 1: bass, post-gain<br/>differential via OPA1692 inverter"| ADCTAP
  BUS -->|"ch 3/4: loopback L/R"| ADCTAP
```

Notes
- The bass reaches both mix-pot gangs, so it is always centred in headphones, monitors and loopback [2].
- Headphone, line and sub outputs are DC-coupled: no output capacitors, flat to DC, no LF distortion [5].
- Everything in this diagram is analog and powered from the ±10 V rails (comparators from +5 V); no part of it is controlled by firmware [6, 7].
- Every ADC input is protected by a 1 kΩ resistor and a clamp at ±3.27 V on the ground-centred side of its coupling capacitor: collector-base diodes of MMBT3904 into two tracking shunt references (`02_architecture.md` §4).
- Overload (average headphone power above the USB budget): the raw-rail headroom comparator mutes all outputs before the regulators leave regulation, then the ±10 V regulator is switched off and the unit restarts through its normal power-up sequence.

## 2. USB audio path [15–17]

```mermaid
flowchart LR
  HOST["Computer<br/>macOS / Linux / Windows 10+<br/>class driver (UAC2)"] <-->|"USB-C, USB 2.0 full speed<br/>D+/D- 90 Ohm pair, ESD (USBLC6-2)"| MCU

  subgraph DIG["Digital island (3.3 V, rear right of the board)"]
    MCU["RP2040 + W25Q16 flash<br/>TinyUSB: UAC2 4 in / 2 out, 24-bit 48 kHz<br/>bMaxPower 500 mA<br/>async with feedback endpoint<br/>DFU runtime -> ROM bootloader<br/>12 MHz crystal"]
  end

  subgraph CONV["Converters (on the analog/digital border = star point)"]
    ADC["PCM1865 ADC, 4 ch, 2.1 Vrms<br/>ch 1 differential 110 dB<br/>ch 2-4 single-ended 106 dB<br/>I2S clock MASTER, 24.576 MHz crystal"]
    DAC["PCM5102A DAC<br/>2 ch, 112 dB, 2.1 Vrms ground-centred<br/>hardware mode, PLL from BCK<br/>XSMT soft-mute"]
  end

  ADC -->|"BCK 3.072 MHz, LRCK 48 kHz"| MCU
  ADC -->|"BCK, LRCK"| DAC
  ADC -->|"DOUT: ch 1/2 · DOUT2: ch 3/4"| MCU
  MCU -->|"DIN: playback L/R"| DAC
  MCU -->|"I2C: ADC set-up"| ADC
  MCU -->|"XSMT (pull-down = muted by default)"| DAC

  A1[/"ch 1 BASS post-gain"/] --> ADC
  A2[/"ch 2 BASS pre-gain (safety)"/] --> ADC
  A3[/"ch 3/4 MONITOR BUS L/R"/] --> ADC
  DAC -->|"L / R, RC filter"| MIX[/"to MIX pot"/]
```

| USB channel | Direction | Content |
|---|---|---|
| Out 1/2 | computer → device | playback L/R → DAC → Mix pot |
| In 1 | device → computer | bass, dry, after the Gain stage (what the meter shows) |
| In 2 | device → computer | bass, dry, before pad and Gain (fixed 0 dB "safety" track) |
| In 3/4 | device → computer | loopback: the analog monitor bus L/R, digitised by the second ADC pair. No digital mixing anywhere [16] |

## 3. Power path [18–21]

```mermaid
flowchart LR
  USBC["USB-C receptacle<br/>CC1/CC2: 5.1 kOhm Rd<br/>VBUS 5 V, max 500 mA"] --> PROT["ESD clamp (USBLC6-2)<br/>ferrite + 10 uF"]
  PROT --> V5["+5V (filtered)"]

  V5 --> LDOD["LP5907-3.3"] --> V33D["+3V3<br/>RP2040, flash, converter logic"]
  V5 --> LDOA["LP5907-3.3"] --> V33A["+3V3A<br/>ADC and DAC analog supplies<br/>(both 3.3 V rails: 88 mA typ, 136 mA max)"]
  V5 --> LEDS["LEDs, 6x LM393, 3x CJ431 references<br/>(RC filtered, own return)<br/>8 mA typ, 18 mA max"]

  V5 --> ILIM["TPS2553 current-limit switch<br/>default: 262 / 299 / 342 mA<br/>1.5 A or 3 A source: 543 / 604 / 672 mA<br/>soft start, FAULT to supervisor"]
  ILIM --> BOOST["TPS61085 boost<br/>650 kHz fixed frequency, 22 uH<br/>+11.7 V raw"]
  BOOST -->|"switch node"| CP["Diode-capacitor inverter<br/>-11.3 V raw"]
  BOOST --> FILTP["LC filter"]
  CP --> FILTN["LC filter"]
  FILTP --> TRK["TPS7A39 dual tracking LDO<br/>+10 V / -10 V, 150 mA each<br/>ratiometric soft start"]
  FILTN --> TRK
  TRK --> VP["+10V<br/>26 mA typ, 33 mA max idle"]
  TRK --> VN["-10V<br/>26 mA typ, 33 mA max idle"]
  VP --> ANA["All op-amps, headphone amp,<br/>meter, mute circuits"]
  VN --> ANA

  V5 -. "VBUS monitor (fast)" .-> SUP["Supervisor"]
  FILTN -. "negative raw rail:<br/>start threshold, headroom" .-> SUP
  ILIM -. "FAULT" .-> SUP
  SUP -. "RAILS_EN" .-> TRK
  USBC -. "CC1 / CC2 voltage" .-> CCDET["2 comparators (LM393)<br/>above 0.66 V = source offers 1.5 A or 3 A"]
  CCDET -. "switch second RILIM resistor" .-> ILIM
```

| | Typical | Worst case (4.5 V, maximum supply currents, 78 % efficiency) | Hard limit |
|---|---|---|---|
| Idle current at the port | ≈ 243 mA (1.2 W) | 374 mA | – |
| Analog branch at idle vs limiter threshold | 146 of 299 mA | 220 of 262 mA | – |
| Highest possible port current | – | – | 342 (limiter max) + 136 (digital max) + 18 (LEDs, comparators, references) = **496 mA** on a default-power port; 826 mA when the source advertises 1.5 A or 3 A |
| Power-bank keep-alive [20] | not needed: idle draw is at least twice the usual 50–100 mA cut-off thresholds | | |

Power-plane nets for the split plane on In2.Cu [25]: `+5V`, `+3V3`, `+3V3A`, `+10V`, `-10V` (raw converter rails stay local on the outer layers).
