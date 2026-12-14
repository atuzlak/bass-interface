# bass-(inter)face · prototype v1 — System block diagram

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | 01 – Block diagram (SPEC deliverable 2) |
| Phase / date | architecture · 2026-11-20, revision 3; **brought into line with the schematic on 2026-11-20** (`docs/04_schematic_notes.md`, C-051…C-066) | 
| Earlier | architecture revision 3 (revision 2: line build-out 680 Ω, tap points of DI and capture channel 2 at the buffer output; revision 3: headphone amplifier in DIP-8 behind 100 Ω supply resistors) |

Three views of the same system: analog path, USB audio path, power path. Part choices and reasons are in `docs/02_architecture.md`.
Signal names in `CODE` style are the net names proposed for the schematic.

## 1. Analog path

Everything in this diagram works with USB power alone: no computer, no enumeration, no firmware [6, 7].

```mermaid
flowchart LR
    subgraph FRONT["Front panel"]
        JIN["BASS IN<br/>6.35 mm Neutrik NMJ6HCD2<br/>tip shorted to ground when empty<br/>sleeve-normal contact = connected LED"]
        PAD["PAD toggle<br/>-10 dB"]
        GAIN["GAIN pot<br/>0 ... +40 dB"]
        MIX["MIX pot<br/>dual linear, cross-fade"]
        VOL["VOLUME pot<br/>dual log"]
        HPSW["PHONES GAIN toggle<br/>LOW / HIGH"]
        JHP["PHONES<br/>6.35 mm TRS<br/>sleeve-normal contact = plug detect"]
        LEDS["5-LED meter<br/>+ connected LED<br/>(on the panel PCB, 2x7 header 1.27 mm)"]
    end

    subgraph BASS["Bass channel (mono)"]
        BUF["Input buffer x1<br/>OPA1679, 2.3 Mohm<br/>accepts +15 dBu"]
        PADNET["Pad network<br/>0 / -10 dB"]
        GST["Gain stage<br/>OPA1679, x1 ... x100<br/>DC gain 1"]
    end

    subgraph MON["Monitor bus (stereo)"]
        MIXB["Mix followers L/R<br/>OPA1679"]
        VOLB["Volume followers L/R<br/>OPA1679"]
        HPA["Headphone amp<br/>NJM4556AD DIP-8, +2 dB<br/>5 ohm outputs<br/>100 ohm in each supply rail"]
    end

    MET["Meter<br/>full-wave rectifier (OPA1679)<br/>peak hold + buffer (TL072)<br/>5 comparators + clip hold (3 x LM393)<br/>thresholds from +5VA"]
    MUTE["Mute switches<br/>back-to-back AO3400 pairs<br/>to ground"]
    SUP["Supervisor<br/>2 x LM393 + RC, default muted<br/>power-up delay, VBUS-fail, plug detect"]

    subgraph REAR["Rear panel"]
        JL["LINE L / LINE R<br/>6.35 mm HOOYA PJ-611C, impedance-balanced<br/>TS compatible, 680 ohm source"]
        XLR["DI OUT XLR<br/>mic level, impedance-balanced"]
        LIFT["GND LIFT slide switch"]
    end

    DAC[/"from DAC L/R<br/>(computer playback)"/]
    ADC1[\"to ADC 1: bass post-gain (ch 1)<br/>bass pre-gain (ch 2)"\]
    ADC2[\"to ADC 2: loopback L/R (ch 3/4)"\]

    JIN --> BUF --> PADNET --> GST
    PAD -.-> PADNET
    GAIN -.-> GST
    BUF -->|"BASS_PRE, -12 dB, before the pad"| ADC1
    GST -->|"BASS, -7 dB"| ADC1
    GST --> MET --> LEDS
    BUF -->|"before the pad: -20.8 dB, 183 ohm per leg"| XLR
    LIFT -.-> XLR
    GST -->|"BASS to both gangs (centred)"| MIX
    DAC --> MIX
    MIX --> MIXB
    MIXB -->|"MIX_L / MIX_R, -7 dB"| ADC2
    MIXB --> VOL --> VOLB
    VOLB -->|"680 ohm per leg"| JL
    VOLB --> HPA
    HPSW -.->|"-12 dB at the amp input"| HPA
    HPA --> JHP
    JHP -.->|"plug detect"| SUP
    SUP --> MUTE
    MUTE -.->|"shunt behind the 680 ohm"| JL
    MUTE -.->|"headphone outputs"| JHP
```

Notes

- The bass is mono and is fed to both gangs of the Mix pot, so it is centred in headphones and on both line outputs [2].
- The loopback channels are taken from the analog mix bus after the Mix followers: the computer receives exactly what is heard, before the Volume control. Nothing is mixed digitally [16].
- Line outputs are muted when a headphone plug is inserted (jack contact → supervisor → mute switches) [9]. The shunt sits behind a 680 Ω build-out resistor, so the volume followers, which also drive the headphone amplifier, work into 630 Ω or more while it is closed.
- The DI output and capture channel 2 (`BASS_PRE`) are both taken at the buffer output, before the pad: neither changes with the pad or the Gain control.
- Headroom: 5.0 dB above ADC full scale with the rails at their low end (5.9 V peak), 5.5 dB at nominal rails (6.27 V peak) (`docs/04_schematic_notes.md` §2).
- All stages are DC-coupled from the gain stage to the outputs; the only coupling capacitors in the monitor path are at the input jack and in the gain-setting leg [5].

## 2. USB audio path

```mermaid
flowchart LR
    PC["Computer<br/>macOS / Linux / Windows 10+<br/>class driver, no installation"]
    USBC["USB-C receptacle<br/>USB 2.0, full speed<br/>D+/D- 90 ohm pair<br/>USBLC6-2 ESD protection"]
    MCU["RP2040 + QSPI flash + 12 MHz crystal<br/>TinyUSB: UAC2, 24-bit, 48 kHz<br/>2 playback / 4 capture channels<br/>asynchronous with feedback endpoint<br/>DFU-runtime detach to ROM bootloader"]
    CLK["Clock master = RP2040<br/>MCLK 12.288 MHz, BCK 3.072 MHz, LRCK 48 kHz<br/>all divided from the 12 MHz crystal"]
    ADCA["ADC 1: PCM1808<br/>ch 1 bass, ch 2 bass pre-gain"]
    ADCB["ADC 2: PCM1808<br/>ch 3/4 loopback L/R"]
    DACX["DAC: PCM5102A<br/>2.1 V RMS, ground-centred<br/>XSMT soft mute"]
    ANA1[\"BASS, BASS_PRE"\]
    ANA2[\"MIX_L, MIX_R"\]
    ANA3[/"to MIX pot"/]

    PC <-->|"USB"| USBC <--> MCU
    MCU --- CLK
    CLK -->|"MCLK, BCK, LRCK"| ADCA
    CLK -->|"MCLK, BCK, LRCK"| ADCB
    CLK -->|"BCK, LRCK"| DACX
    ADCA -->|"I2S data 1"| MCU
    ADCB -->|"I2S data 2"| MCU
    MCU -->|"I2S data out"| DACX
    ANA1 --> ADCA
    ANA2 --> ADCB
    DACX --> ANA3
```

Notes

- The converters are configured by pin straps only (PCM1808: slave mode, I²S, 256 fs; PCM5102A: I²S, internal PLL from BCK). There is no I²C bus and no register set-up, so the audio hardware does not depend on firmware state.
- The firmware only moves samples between USB and I²S. No gain, no mixing, no filtering in the digital domain (Phil.).
- Without a host the RP2040 still runs the clocks; the analog path does not need them [6, 7].

## 3. Power path

```mermaid
flowchart LR
    VBUS["USB-C VBUS 5 V<br/>CC1 / CC2: 5.1 kohm to ground"]
    PROT["2 polyfuses 0.75 A in parallel<br/>TVS (USBLC6-2)<br/>power bead 2 A + 4.7 uF"]
    SOFT["Inrush soft switch<br/>AO3401A, 0.2 s ramp"]
    V5["+5V"]
    LDOD["XC6206 3.3 V<br/>+3V3 digital<br/>RP2040, flash, converter logic"]
    LDOA["RC filter + XC6206 3.3 V<br/>+3V3A<br/>DAC analog + charge pump"]
    BOOST["TPS61085 boost<br/>1.2 MHz fixed-frequency PWM<br/>+9.05 V"]
    INV["Diode-capacitor inverter<br/>on the switch node<br/>-8.6 V"]
    FP["LC filter"]
    FN["LC filter"]
    CMP["Capacitance multiplier<br/>NPN, RC 1.5 Hz"]
    CMN["Capacitance multiplier<br/>PNP, RC 1.5 Hz"]
    VP["+8V2<br/>2 x OPA1679, TL072"]
    VN["-7V8<br/>2 x OPA1679, TL072"]
    HP["Headphone amp rails<br/>after LC, through 100 ohm (4 x 1206) + 470 uF per rail<br/>+8.1 V / -7.7 V idle<br/>NJM4556AD"]
    REG5["33 ohm + 78L05<br/>+5VA<br/>2 x PCM1808 analog, meter ladder, ADC clamp divider"]
    MISC["LEDs, comparators,<br/>supervisor"]
    HOLD["Diode + hold-up capacitor<br/>mute gate supply"]

    VBUS --> PROT --> SOFT --> V5
    V5 --> LDOD
    V5 --> LDOA
    V5 --> MISC
    V5 --> BOOST
    BOOST --> FP
    BOOST --> INV --> FN
    FP --> CMP --> VP
    FN --> CMN --> VN
    FP --> HP
    FN --> HP
    FP --> REG5
    FP --> HOLD
```

Notes

- One switching regulator, one frequency (1.2 MHz, far above the audio band), so no beat tones can form [21]. Three filter stages between its switch node and any op-amp: output capacitors, LC filter, capacitance multiplier (or the 78L05).
- The headphone amplifier takes its pulsed supply current ahead of the capacitance multipliers, so it cannot modulate the rails of the small-signal stages. The 100 Ω resistors in its rails bound the power that can enter the stage to 389 mW (413 mW with the rails at their high end), which is its protection against shorted outputs on any source (`docs/02_architecture.md` §5.3).
- The device is on whenever VBUS is present: no enable pin is switched, no standby [18].
- Split power plane on In2.Cu [25]: `+5V`, `+3V3`, `+3V3A`, `+5VA`, `+8V2`, `-7V8` (the raw rails `+9V_RAW` and `-9V_RAW` stay local to the power corner as tracks or small zones).
- Statement for requirement 19 (schematic phase, 2026-11-20; C-064, C-065): the device declares 500 mA. With every part at its data-sheet maximum, 4.5 V at the connector, the real resistance of the VBUS path (0.26 Ω) and the line mute closed it stays within 500 mA when idle (382 mA), with any music signal (435 mA), for a continuous sine up to digital full scale in LOW into ≥ 32 Ω (493 mA) and in HIGH into ≥ 150 Ω (491 mA), and for hard clipping in HIGH into ≥ 300 Ω (489 mA). Hard clipping in HIGH into 150 Ω exceeds it in the worst case (536 mA; 377 mA typical). With both headphone outputs shorted the current is bounded by the supply resistors at 721 mA worst case, 536 mA typical. Typical idle: 243 mA (1.21 W). Details: `docs/04_schematic_notes.md` §9.5.
