# bass-(inter)face · prototype v1 — rotation and placement check of the CPL file

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | JLCPCB order package: rotation table (SPEC 29) |
| Date | 2026-11-20 |
| Board | `hardware/bass-interface.kicad_pcb`, sha256 `5daf6fc1…61b58b0` |

## 1. Result

- 468 placements in `cpl.csv` (109 part numbers): **464 verified**, 0 failed, 4 without JLCPCB library footprint data (section 4, note 1).
- 18 part numbers carry a per-part rule (`src/rotation_overrides.csv`); they are marked in section 3.
- Largest remaining pad-centre error of a verified part: 0.30 mm (limit 0.35 mm; a wrong rotation gives 0.9 mm or more on every package used here).

## 2. Method

1. `src/make_bom_cpl.py` runs the fabrication code of **kicad-jlcpcb-tools** on the delivered board: position = centre of the soldered pads, angle = KiCad angle (bottom side: 180° − angle) + correction. Corrections come from the database the plugin downloads (JLCKicadTools `cpl_rotations_db.csv`, copy in `src/`) and from per-part rules, which outrank it.
2. `src/rotation_check.py` takes the **JLCPCB / EasyEDA library footprint of each LCSC part** (downloaded with the API client of easyeda2kicad 1.0.1, cached in `src/ee_footprints/`; a few came from `hardware/lib/bassface_ee.pretty`, downloaded the same way by earlier phases), places it at the CPL position and angle exactly as JLCPCB's placement viewer does (bottom side mirrored), and measures the distance of every library pad to the pad of the same number on the board. This is a pin-1 check for every part, not only a pattern check.
3. Two-pin diodes and LEDs are matched **by function**, not by number: the EasyEDA symbol says which pad is cathode and which is anode (pad 1 is the anode on the KENTO / BrtLed LEDs and the cathode on the NationStar LED).
4. Where the check failed, the script searched the angle (0 / 90 / 180 / 270°) and shift that fit, and that angle became a per-part rule. No part needed a position offset above 0.1 mm.

JLCPCB's engineers review placements too, but the preview on the order page shows exactly what this check computes: look at the parts of section 3 there before paying (`order_settings.md` step 9).

## 3. Rotation table per part class

Correction = degrees added to the KiCad angle. "Database" = rule of `cpl_rotations_db.csv` that matched the footprint name; "Applied" = what is in `cpl.csv`.


### ICs: SOIC-8 / SOIC-14

Compared: pin 1 and all pins by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| SOIC-14_3.9x8.7mm_P1.27mm | C2873295 | TLV9304IDR | 1 | bottom | SOIC-14_L8.7-W3.9-P1.27-LS6.0-BL | `^SOIC-` → 270° | 270° | 0.14 mm | verified |
| SOIC-8_3.9x4.9mm_P1.27mm | C2060550 | OPA1692IDR | 2 | top | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | `^SOIC-` → 270° | 270° | 0.12 mm | verified |
| SOIC-8_3.9x4.9mm_P1.27mm | C7955 | LM393DR2G | 6 | bottom + top | SOIC-8_L5.0-W4.0-P1.27-LS6.0-BL | `^SOIC-` → 270° | 270° | 0.23 mm | verified |
| SOIC-8_5.3x5.3mm_P1.27mm | C131025 | W25Q16JVSSIQ | 1 | top | SOIC-8_L5.3-W5.3-P1.27-LS8.0-BL | `^SOIC-` → 270° | 270° | 0.06 mm | verified |

### ICs: TSSOP-20 / TSSOP-30

Compared: pin 1 and all pins by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| TSSOP-20_4.4x6.5mm_P0.65mm | C107671 | PCM5102APWR | 1 | top | TSSOP-20_L6.5-W4.4-P0.65-LS6.4-BL | `^TSSOP-` → 270° | 270° | 0.01 mm | verified |
| TSSOP-30_4.4x7.8mm_P0.5mm | C181312 | PCM1865DBTR | 1 | top | TSSOP-30_L7.8-W4.4-P0.50-LS6.4-BL | `^TSSOP-` → 270° | 270° | 0.01 mm | verified |

### ICs: VSSOP-8

Compared: pin 1 and all pins by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| VSSOP-8_3x3mm_P0.65mm | C113659 | TPS61085DGKR | 1 | top | VSSOP-8_L3.0-W3.0-P0.65-LS5.0-BL | `^VSSOP-8_` → 180° | **270° (per-part rule)** | 0.02 mm | verified |
| VSSOP-8_3x3mm_P0.65mm | C2863133 | OPA1678IDGKR | 4 | bottom + top | VSSOP-8_L3.0-W3.0-P0.65-LS4.9-BL | `^VSSOP-8_` → 180° | **270° (per-part rule)** | 0.09 mm | verified |

### ICs: QFN-56 (RP2040)

Compared: pin 1 and all 57 pads by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm | C2040 | RP2040 | 1 | top | LQFN-56_L7.0-W7.0-P0.4-EP | none | 0° | 0.01 mm | verified |

### ICs: WSON-10 / VSON-10 with exposed pad

Compared: pins 1-10 by number, exposed pad by its centre.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| Texas_DSC0010J_ThermalVias | C2685819 | TPS7A3901DSCR | 1 | top | WSON-10_L3.0-W3.0-P0.50-BL-EP | none | **270° (per-part rule)** | 0.22 mm | verified |
| Texas_S-PVSON-N10_ThermalVias | C2876559 | OPA1622IDRCR | 1 | top | VSON-10_L3.0-W3.0-P0.50-BL-EP1.65 | none | **270° (per-part rule)** | 0.15 mm | verified |

### ICs: SOT-23-5 / SOT-23-6

Compared: all pins by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| SOT-23-5 | C80670 | LP5907MFX-3.3/NOPB | 2 | top | SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.16 mm | verified |
| SOT-23-6 | C55266 | TPS2553DBVR | 1 | top | SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.21 mm | verified |
| SOT-23-6 | C7519 | USBLC6-2SC6 | 1 | top | SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL | `^SOT-23` → -90° | 270° | 0.01 mm | verified |

### Transistors, references: SOT-23

Compared: pins 1-3 by number (asymmetric pattern).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| SOT-23 | C15127 | AO3401A | 2 | bottom + top | SOT-23_L2.9-W1.3-P1.90-LS2.4-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.21 mm | verified |
| SOT-23 | C20526 | MMBT3904(RANGE:100-300) | 29 | bottom + top | SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.06 mm | verified |
| SOT-23 | C27829 | 2SC3326-B,LF | 5 | bottom | SOT-23-3_L2.9-W1.6-P1.90-LS2.8-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.30 mm | verified |
| SOT-23 | C3113 | CJ431 | 4 | bottom + top | SOT-23-3_L2.9-W1.6-P1.90-LS2.8-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.30 mm | verified |
| SOT-23 | C8545 | 2N7002 | 7 | bottom + top | SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.06 mm | verified |
| SOT-23 | C891686 | MMBFJ113 | 2 | bottom | SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR | `^SOT-23` → -90° | **180° (per-part rule)** | 0.06 mm | verified |

### Diodes: SOD-123, SMA

Compared: cathode / anode by function (EasyEDA symbol pin names K / C / - and A / +).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| D_SMA | C2480 | SS14 | 1 | top | SMA_L4.2-W2.6-LS5.0-RD_1 | none | 0° | 0.04 mm | verified |
| D_SOD-123 | C173407 | BZT52C5V1 | 2 | bottom | SOD-123_L2.7-W1.6-LS3.7-RD | none | 0° | 0.01 mm | verified |
| D_SOD-123 | C81598 | 1N4148W | 5 | bottom | SOD-123F_L2.7-W1.6-LS3.8-RD | none | 0° | 0.09 mm | verified |
| D_SOD-123 | C8598 | B5819W SL | 3 | bottom | SOD-123_L2.7-W1.6-LS3.7-RD-1 | none | 0° | 0.05 mm | verified |

### LEDs: 0603

Compared: cathode / anode by function (EasyEDA symbol pin names).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| LED_0603_1608Metric | C165983 | BL-HJC36G-AV-TRB | 1 | top | LED0603-R-RD_AMBER | none | 0° | 0.06 mm | verified |
| LED_0603_1608Metric | C2286 | KT-0603R | 1 | top | LED-SMD_L1.6-W0.8-R-RD | none | 0° | 0.04 mm | verified |
| LED_0603_1608Metric | C2290 | KT-0603W | 1 | top | LED0603-R-RD_WHITE | none | 0° | 0.01 mm | verified |
| LED_0603_1608Metric | C84267 | NCD0603G1 | 3 | top | LED0603-RD_1 | none | 0° | 0.01 mm | verified |

### Electrolytic capacitors: 10 x 10.5 mm

Compared: pad 1 = positive in both libraries (see note 3).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| CP_Elec_10x10.5 | C2895277 | RVT470UF25V67RV0022 | 5 | top | CAP-SMD_BD10.0-L10.3-W10.3-LS11.0-FD-1 | `^CP_Elec_10x10` → 180° | **0° (per-part rule)** | 0.00 mm | verified |
| CP_Elec_10x10.5 | C51953411 | RVT63V100M10X10 | 2 | top | CAP-SMD_BD10.0-L10.3-W10.3-LS11.0-FD_1 | `^CP_Elec_10x10` → 180° | **0° (per-part rule)** | 0.00 mm | verified |

### Crystals: 3225 4-pin

Compared: pads 1-4 by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| Crystal_SMD_3225-4Pin_3.2x2.5mm | C70568 | X322524576MOB4SI | 1 | top | CRYSTAL-SMD_4P-L3.2-W2.5-BL | none | 0° | 0.00 mm | verified |
| Crystal_SMD_3225-4Pin_3.2x2.5mm | C9002 | X322512MSB4SI | 1 | top | CRYSTAL-SMD_4P-L3.2-W2.5-BL | none | 0° | 0.00 mm | verified |

### Inductor 4 x 4 mm, ferrite beads

Compared: pads by number (not polarised).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| IND-SMD_L4.0-W4.0_SLW4010S | C83472 | SWPA4030S220MT | 1 | top | IND-SMD_L4.0-W4.0_SLW4010S | none | 0° | 0.00 mm | verified |
| L_0603_1608Metric | C14709 | BLM18PG121SN1D | 3 | bottom + top | L0603 | none | 0° | 0.09 mm | verified |

### USB-C receptacle

Compared: 12 signal pads by name (A1/B12 ...), 4 shell pads.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| USB_C_Receptacle_HRO_TYPE-C-31-M-12 | C165948 | TYPE-C-31-M-12 | 1 | top | USB-C_SMD-TYPE-C-31-M-12_1 | `^USB_C_Receptacle_HRO_TYPE-C-31-M-12*` → 180° | **0° (per-part rule)** | 0.12 mm | verified |

### FFC connectors 24-pin

Compared: pads 1-24 and both mounting pads by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| FPC-SMD_P1.00-24P_LCS-XJ-H2.5 | C262726 | AFA07-S24FCA-00 | 2 | top | FPC-SMD_P1.00-24P_LCS-XJ-H2.5 | none | 0° | 0.18 mm | verified |

### Toggle switches, slide switch (through-hole)

Compared: all pins by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| SW-TH_2MD1T1B1M2QES-5 | C908283 | 2MD3T1B1M2QES-5 | 1 | top | SW-TH_2MD3T1B1M2QES-5 | none | 0° | 0.00 mm | verified |
| SW-TH_2MS1T1B1M2QES-5 | C908280 | 2MS1T1B1M2QES-5 | 1 | top | SW-TH_2MS1T1B1M2QES-5 | none | 0° | 0.00 mm | verified |
| SW-TH_SK12D07VG4 | C393937 | SK12D07VG4 | 1 | top | SW-TH_SK12D07VG4 | none | 0° | 0.00 mm | verified |

### Potentiometers (through-hole)

Compared: terminals by number (1-3, 4-6); mounting lugs are named differently and not compared.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| Potentiometer_Alps_RK09L_Double_Vertical | C380211 | RK09L1240A12 | 1 | top | RES-ADJ-TH_RK09L1240A12 | none | **270° (per-part rule)** | 0.05 mm | verified |
| Potentiometer_Alps_RK09L_Double_Vertical | C470488 | RK09L12D0A1T | 1 | top | RES-ADJ-TH_RK09L1240A12 | none | **270° (per-part rule)** | 0.05 mm | verified |
| Potentiometer_Alps_RK09L_Single_Vertical | C470448 | RK09L1140A2U | 1 | top | RES-ADJ-TH_RK09L1140A65 | none | **270° (per-part rule)** | 0.05 mm | verified |

### 6.35 mm jacks (through-hole)

Compared: all pins by number.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| Jack_6.35mm_Amphenol_ACJS-MHOM_Horizontal | C4991596 | ACJS-MHOM | 4 | top | – | none | 0° | – | no library drawing exists (note 1) |
| Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal | C368502 | NMJ6HCD2 | 2 | top | AUDIO-TH_NMJ6HCD2 | none | 0° | 0.00 mm | verified |

### XLR (through-hole)

Compared: pins 1-3 and ground pin.

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| Jack_XLR_Neutrik_NC3MAAH_Horizontal | C368463 | NC3MAAH | 1 | top | CONN-TH_NC3MAAH | none | 0° | 0.12 mm | verified |

### Chip resistors 0603 / 0805

Compared: pads by number (not polarised).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| R_0603_1608Metric | C21190 | 0603WAF1001T5E | 10 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22764 | 0603WAF1101T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22765 | 0603WAF1201T5E | 4 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22775 | 0603WAF1000T5E | 14 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22790 | 0603WAF1202T5E | 2 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22809 | 0603WAF1502T5E | 1 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22859 | 0603WAF100JT5E | 2 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22935 | 0603WAF1004T5E | 11 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22936 | 0603WAF100KT5E | 2 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22938 | 0603WAF2204T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22939 | 0603WAF220KT5E | 4 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22940 | 0603WAF2401T5E | 6 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22961 | 0603WAF2203T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C22962 | 0603WAF2200T5E | 3 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23018 | 0603WAF3901T5E | 2 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23138 | 0603WAF3300T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23140 | 0603WAF330JT5E | 5 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23151 | 0603WAF3900T5E | 2 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23156 | 0603WAF3004T5E | 4 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23162 | 0603WAF4701T5E | 18 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23170 | 0603WAF4300T5E | 1 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23178 | 0603WAF4703T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23182 | 0603WAF470JT5E | 5 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23184 | 0603WAF4992T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23186 | 0603WAF5101T5E | 3 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23206 | 0603WAF5602T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23212 | 0603WAF6801T5E | 2 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23228 | 0603WAF6800T5E | 7 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23242 | 0603WAF7502T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C23254 | 0603WAF8202T5E | 4 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C25190 | 0603WAF270JT5E | 2 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C25803 | 0603WAF1003T5E | 20 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C25804 | 0603WAF1002T5E | 13 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C25819 | 0603WAF4702T5E | 8 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C309650 | RT0603BRD0718KL | 3 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C31850 | 0603WAF2202T5E | 2 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C326734 | RT0603BRD07150KL | 3 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C4177 | 0603WAF1801T5E | 4 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C4184 | 0603WAF2002T5E | 2 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C4190 | 0603WAF2201T5E | 8 | bottom + top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C4216 | 0603WAF3302T5E | 1 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C4260 | 0603WAF6201T5E | 1 | bottom | R0603 | none | 0° | 0.07 mm | verified |
| R_0603_1608Metric | C7250 | 0603WAF1005T5E | 1 | top | R0603 | none | 0° | 0.07 mm | verified |
| R_0805_2012Metric | C17477 | 0805W8F0000T5E | 2 | top | R0805 | none | 0° | 0.09 mm | verified |

### Chip capacitors 0603 / 0805 / 1206

Compared: pads by number (not polarised).

| Footprint (KiCad) | LCSC | Part | n | Side | JLCPCB library footprint | Database | Applied | Max. error | Result |
|---|---|---|---|---|---|---|---|---|---|
| C_0603_1608Metric | C14663 | CC0603KRX7R9BB104 | 56 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C14858 | CL10C101JB8NNNC | 7 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C15849 | CL10A105KB8NNNC | 13 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1588 | CL10B102KB8NNNC | 5 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1603 | CL10B221KB8NNNC | 5 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1620 | 0603B471K500NT | 6 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1623 | CL10B474KA8NNNC | 1 | bottom | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1647 | CL10C180JB8NNNC | 2 | top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1653 | CL10C220JB8NNNC | 2 | top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C1671 | CL10C470JB8NNNC | 2 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C19666 | CL10A475KO8NNNC | 1 | bottom | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C19702 | CL10A106KP8NNNC | 1 | bottom | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C21117 | CL10B333KB8NNNC | 1 | bottom | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C23630 | CL10A225KO8NNNC | 5 | bottom | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C57112 | 0603B103K500NT | 8 | bottom + top | C0603 | none | 0° | 0.07 mm | verified |
| C_0603_1608Metric | C85980 | GRM1885C1H472JA01D | 2 | bottom | C0603 | none | 0° | 0.07 mm | verified |
| C_0805_2012Metric | C15850 | CL21A106KAYNNNE | 37 | bottom + top | C0805 | none | 0° | 0.05 mm | verified |
| C_0805_2012Metric | C1779 | CL21A475KAQNNNE | 1 | top | C0805 | none | 0° | 0.05 mm | verified |
| C_1206_3216Metric | C15008 | CL31A107MQHNNNE | 3 | bottom | C1206 | none | 0° | 0.12 mm | verified |
| C_1206_3216Metric | C97946 | GRM31C5C1H104JA01L | 1 | top | C1206 | none | 0° | 0.12 mm | verified |

## 4. Notes

1. **Amphenol ACJS-MHOM (J501–J504, C4991596): not verifiable.** JLCPCB lists, prices and stocks the part and flags it for hand-soldered through-hole assembly, but its library entry has no footprint drawing (easyeda2kicad: no data, as already noted in `docs/toolchain.md`). The CPL gives the centre of the six pins and the KiCad angle. The pin pattern is not symmetric (rows 7.23 mm and 4.2 mm from the jack axis), so the part fits one way only. JLCPCB may leave it out of the preview or ask for a drawing (risk J-R5).
2. **Per-part rules and the database.** The database rules are keyed on KiCad footprint names; what JLCPCB's preview shows depends on how the library footprint of the individual part number is drawn. EasyEDA encodes the pin-1 corner in the footprint name: `…-BL` (bottom left) or `…-BR` (bottom right). The database rule `^SOT-23 → −90°` fits the `-BL` drawings (USBLC6-2SC6, verified with it) and is wrong by 90° for the `-BR` drawings, which is what all six SOT-23 part numbers, the TPS2553 and the LP5907 of this board have: they need 180°. In the same way `^VSSOP-8_ → 180°` does not fit the two VSSOP-8 parts of this board (270°; the database has that value only under the older KiCad footprint name `VSSOP-8_3.0x3.0mm_P0.65mm`). The rules `^SOIC- → 270°` and `^TSSOP- → 270°` were confirmed unchanged on both board sides (LM393 is on both sides), which also confirms the bottom-side handling of the check.
3. **Electrolytic capacitors.** The EasyEDA symbol pins are just named 1 and 2. Polarity was taken from the drawings themselves: the symbol has its "+" at pin 1, and the footprint has the chamfered corners (and, for C51953411, a "+" text) at pad 1. KiCad's `CP_Elec_10x10.5` has pad 1 = "+" on the same side, so no rotation is needed; the database's 180° would have reversed all seven capacitors in the preview.
4. **USB-C receptacle.** The library footprint (`USB-C_SMD-TYPE-C-31-M-12_1`) and KiCad's footprint have the same orientation; the 12 signal pads were matched by name (A1/B12, A4/B9, …, B1/A12) and the shell legs by position. The database's 180° refers to an earlier drawing.
5. **LEDs and diodes** were matched by function. Library pad 1 is the anode on KT-0603R (red), KT-0603W (white) and BL-HJC36G-AV (amber) and the cathode on NCD0603G1 (green); matched by pad number, three of the four LED types would have been turned the wrong way. All four end at 0°. Diodes: pad 1 = cathode in both libraries (1N4148W, B5819W, BZT52C5V1, SS14).
6. **Pad-centre differences of 0.2–0.3 mm that are not placement errors** (the library footprint is drawn with other pad sizes than KiCad's): 2SC3326 and CJ431 (library drawing with 2.8 mm lead span, KiCad `SOT-23` pads reach from 0.20 to 1.68 mm from the centre line, the leads end at about 1.4 mm: still on the pads), LM393 0.23 mm, TPS7A3901 0.22 mm (exposed pad drawn as one pad in the library, as pad plus thermal vias in KiCad), TPS2553 and AO3401A 0.21 mm, FFC connector 0.18 mm (difference between pad centre and library origin along the insertion direction).
7. **Chip resistors, chip capacitors, ferrite beads and the inductor** are not polarised; they were checked for position and for 0° / 180° like every other part, each part number against its own library drawing. EasyEDA's server limits the number of requests, so the drawings were downloaded in several slow passes; all 108 that exist are in `src/ee_footprints/`.
8. **Limits of the check.** It proves that the CPL agrees with JLCPCB's library drawings as downloaded on 2026-11-20. JLCPCB can redraw a footprint, and its engineers may still turn a part after their own review: keep "Confirm Parts Placement" ticked and look at the parts of `order_settings.md` §8 in the preview.

