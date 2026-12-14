# bass-(inter)face · prototype v1 — Compliance (EU and Switzerland)

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) — desktop USB audio interface for electric bass, powered from USB-C 5 V |
| Document | `docs/12_compliance.md` [SPEC 33, 34, 35, 37; deliverable 13] |
| Phase / date | docs · 2026-11-23 |
| Status | **Prototype for the designer's own use. No CE mark. Not assessed by any test laboratory; nothing has been measured (there is no hardware yet).** This document is an engineering guide, not legal advice; check the legal texts named here in their current version (EUR-Lex for the EU, fedlex.admin.ch for Switzerland) before a unit is handed to anybody |

## 1. Summary

| Area | EU | Switzerland | Applies to prototype v1 as built for own use? | Before a unit is sold or given away |
|---|---|---|---|---|
| EMC | Directive 2014/30/EU | EMC ordinance VEMV (SR 734.5) | design measures taken (§3); no obligation while the units stay with the maker | EMC pre-compliance (§5) passed with margin, technical file, DoC, CE mark |
| Hazardous substances | RoHS Directive 2011/65/EU (with (EU) 2015/863) | ChemRRV (SR 814.81), annex on electrical and electronic equipment | RoHS-compliant parts, lead-free HASL, lead-free solder (§3.2) | supplier declarations in the technical file; RoHS is part of the CE DoC |
| Product safety | General Product Safety Regulation (EU) 2023/988 | Product Safety Act PrSG (SR 930.11) and ordinance PrSV | design measures (§3.3) | risk assessment, warnings in the manual, traceability, GPSR seller obligations |
| Low voltage | Directive 2014/35/EU: **does not apply** | NEV (SR 734.26): **does not apply** | – | – (5 V DC is below the 75 V DC lower limit) |
| Waste and marking | WEEE Directive 2012/19/EU | VREG (SR 814.620) | crossed-out bin and marking on the rear panel (§4) | official bin artwork, take-back / registration duties (§8) |
| Radio, batteries, common charger | RED 2014/53/EU, Batteries Regulation (EU) 2023/1542, Directive (EU) 2022/2380 | corresponding Swiss rules | **do not apply**: no radio, no battery; the common-charger rules are part of the radio rules | – |

## 2. Which rules apply, and why

### 2.1 EMC: Directive 2014/30/EU, VEMV (SR 734.5)

The device is electrical equipment liable to generate electromagnetic disturbance (switching converter at 1.2 MHz, 12 / 12.288 / 61.44 MHz clocks, USB full speed) and to be affected by it (high-impedance instrument input with up to 40 dB of gain). It is not a component for professional installation only, nor a kit for radio amateurs, so the EMC Directive and in Switzerland the VEMV apply as soon as it is made available on the market. Harmonised standards giving the presumption of conformity for multimedia equipment:

- **EN 55032 (CISPR 32), class B** — emissions (residential environment, SPEC 33);
- **EN 55035 (CISPR 35)** — immunity.

EN 61000-3-2 / -3-3 (mains harmonics, flicker) do not apply: the device has no mains port; it is supplied by the USB port of a computer or by a USB charger, which carries its own conformity.

### 2.2 Hazardous substances: RoHS 2011/65/EU, ChemRRV

Electrical and electronic equipment (category 3 / 4: IT / consumer equipment). Lead, mercury, cadmium, hexavalent chromium, PBB, PBDE and the four phthalates are restricted. In Switzerland the ChemRRV adopts the same restrictions. RoHS conformity is declared in the same EU DoC as EMC and is part of the CE marking.

REACH (EC) 1907/2006, Article 33: if an article contains a substance of very high concern above 0.1 % by weight, the recipient must be told. Ask the suppliers of the bought hardware (screws listed "not RoHS" in the library: §3.2) for their declarations.

### 2.3 Product safety: GPSR (EU) 2023/988, PrSG

Consumer product: the general safety requirement applies. The Low Voltage Directive 2014/35/EU and the Swiss NEV (SR 734.26) apply only from 75 V DC (50 V AC); **the device runs from USB 5 V and generates at most about ± 9 V internally, so neither applies** (SPEC 33). The remaining hazards are therefore handled under the GPSR / PrSG: electrical energy from the USB source (short circuit, overcurrent, heating), hot surfaces, sharp edges, mechanical stability, and **hearing damage** from the headphone amplifier. EN IEC 62368-1 (audio / video / ICT equipment safety) is the reference used for those hazards even though it is not mandatory here; EN 50332 (sound pressure of personal music players) does not formally apply (not a portable player) but its warning practice is followed in the manual.

### 2.4 Waste: WEEE 2012/19/EU, VREG (SR 814.620)

Electrical and electronic equipment: crossed-out wheeled-bin symbol (EN 50419) on the product, separate collection, information to the user. In Switzerland the VREG obliges manufacturers and importers to take back and to finance disposal; in practice this is done through a take-back system (SENS eRecycling or Swico) with an advance recycling fee.

### 2.5 USB (not law, but relevant)

The device is a USB 2.0 full-speed device with a USB-C receptacle and 5.1 kΩ Rd pull-downs on CC1 / CC2 (default USB power, no USB-PD). It is **not USB-IF certified**: do not use the USB logos. Known deviations from the USB 2.0 specification, stated openly:

- **current before configuration**: the device draws its operating current (about 243 mA typical) as soon as it is powered, against 100 mA allowed before configuration (risk S11). Required for stand-alone use on a charger [7];
- **suspend current**: about **0.24 A in USB suspend**, against 2.5 mA allowed (risk FO-4b, AF3): the analog path stays on by design [18];
- **USB IDs**: firmware 2.0.0 uses the pid.codes **test** IDs **1209:0001 / 1209:0002**. They must be replaced by an allocated VID:PID before any unit is given to anybody (pid.codes allocates PIDs to open-source hardware projects; otherwise a USB-IF vendor ID is needed) (FW9, FO-4a).

## 3. Design measures taken

### 3.1 EMC [33]

| Measure | Where |
|---|---|
| **One switching converter**, TPS61085 at a fixed 1.2 MHz (far above audio), continuous conduction at the device's load (no pulse skipping into the audio band, `docs/04_schematic_notes.md` §9.3); its loop kept small (about 5 × 4.5 mm); the inverter runs from the same switch node, so there is only one switching frequency (nothing to synchronise) | `04` §9.3, `05` |
| Filtering behind the converter: ferrite bead + 2 × 10 µF per raw rail, then capacitance multipliers (36 dB at 100 Hz, 56 dB at 1 kHz, ≥ 40 dB at 1.2 MHz rejection), local regulators for converters and digital parts | `04` §9.4, `rails.cir` |
| **VBUS filtering**: 4.7 µF + 100 nF at the connector, two power beads BLM18PG121 (FB701 ∥ FB704, 120 Ω at 100 MHz), soft switch Q701 limits inrush | `04` §9.1–9.2, C-101 |
| **ESD protection on every external connector**: USB D+ / D− and VBUS: USBLC6-2SC6 (U701) at the receptacle; bass input: 150 Ω + 100 pF and transistor-junction clamps to the rails; line and headphone outputs: series resistors (680 Ω / 5 Ω) and BAV99 clamps to the rails; DI (XLR): 47 Ω + two BAV99 per pin into a floating reservoir (phantom-safe); all jack sleeves and the USB shell on ground, which is bonded to the box | `04` §3, §5, §8 |
| **Short return paths**: 4-layer board with an uninterrupted ground plane on In1.Cu under every signal; MCLK and BCK on F.Cu over solid ground, 33 Ω source series resistors on all clocks and data lines; USB pair 90 Ω differential over solid ground | `05`, `reviews/pcb.md` §6 |
| **Shielding**: extruded aluminium box; both panels are PCBs with ground pours on both faces, bonded to the board's ground through the pot frames, the J902 ground pins and the line-jack nuts, and to the box through eight screws in the profile's screw channels | `docs/08_enclosure_notes.md` §6 |
| Weak points known: the panel seams are closed only at the screws; anodised profile faces do not conduct (the screws are the contact); the 22 mm XLR opening; LRCK crosses one plane split (A2-4) | measured in §5 |

### 3.2 Hazardous substances [33]

- All 76 assembled part types and the 17 loose part types are bought from JLCPCB / LCSC, whose library lists RoHS status; finish **lead-free HASL**, assembly with **lead-free (SAC305) paste**; hand soldering with lead-free wire (assembly guide §0). Leaded HASL was rejected (`jlcpcb/cost_estimate.md` §9).
- Panel PCBs: lead-free HASL.
- Open item: the LCSC library lists the steel screws PM3X8, PM3X10 and the M3 nuts as "not RoHS" (`enclosure/order/hardware_parts.csv` items 3–5): plating may contain Cr(VI) or the listing may be incomplete. Before a hand-over, replace them with screws declared RoHS-compliant (stainless steel A2, a few cents each) or obtain a declaration. The thread-forming PB3X8 (item 2) has no such remark.

### 3.3 Product safety [33]

| Hazard | Measure |
|---|---|
| Short circuit / overcurrent from VBUS | **Two resettable fuses SMD1206P075TFT in parallel (F701 ∥ F702): hold ≈ 1.5 A, trip ≈ 3 A at 23–25 °C** (≈ 1.2 A hold at 50 °C); **every series part of the VBUS path is rated for the trip current** (bead pair FB701 ∥ FB704 4 A, Q701 4 A). They act on board faults; a USB source limits its own current as well. (The figure "0.75 A" sometimes quoted is the rating of **one** fuse.) The headphone outputs are bounded by 100 Ω supply resistors: both outputs shorted draw at most 721 mA (worst case) with every part ≤ 65 % of its rating (`04` §9.5, §9.6, C-101) |
| Hot surfaces | Total dissipation ≤ 1.2 W idle, ≤ 3.6 W in the worst fault case, spread over a 106 × 55 × 100 mm aluminium box; the hottest part (NJM4556AD) ≤ 341 mW of 525 mW at 50 °C. Measured in the test plan (§5.4: box surface target ≤ 43 °C) |
| Sharp edges | Panel PCB edges broken with sandpaper; box edges radiused (R 2 mm); screws pan-head (assembly guide §2.3) |
| Stability | 320 g box on four rubber feet; jacks low on the front so cable weight pulls down |
| Hearing | Headphone amplifier delivers up to about 44 mW into 32 Ω: well above the level for safe listening. **Warning in the manual** (start with the volume down; take breaks); pop suppression at power-up, power-down and plugging (SPEC 14, `04` §7) |
| Misuse | Only USB sources that meet the USB specifications (manual); no user-serviceable parts; not to be opened while connected |
| Operating conditions | Indoors, 0–40 °C (manual; thermal derating assumes 50 °C inside the box, risk P16) |

## 4. Marking on the rear panel (checked against the delivered panel files)

Checked in `enclosure/out/panel_check.txt` (75 checks, 0 failed) and against the panel board file and mock-up:

| SPEC 33 / 34 item | On `enclosure/panels/rear/bass-interface-rear-panel.kicad_pcb`, outside face (silkscreen) | Status |
|---|---|---|
| Product name | `bass-(inter)face` (2.2 mm) | ✓ |
| Version | `prototype v1` (1.3 mm) | ✓ |
| Manufacturer name and contact | literal placeholder **`<name, address, e-mail>`** | ✓ as required; **must be replaced by the real name, postal address and e-mail before any hand-over** |
| Serial number | `S/N` with a white 28 × 4.6 mm write-on field | ✓ |
| Crossed-out wheeled bin | 7.5 mm high with the bar underneath, drawn from lines | ✓ for the prototype; **replace with the official EN 50419 artwork before any hand-over** (AE11) |
| Input rating | `5 V ⎓ 0.5 A` above the USB-C slot | ✓ (to be confirmed by measurement, §6) |
| **CE mark** | **not printed**; a 12 × 8 mm area with four corner ticks is reserved next to the bin | ✓ [34] |
| Connector names | `USB-C`, `LINE R`, `LINE L`, `GND LIFT` (`LIFT` / `GND`), `DI OUT` | ✓ |

The front panel carries the product name `bass-(inter)face` and the control labels; the main board's silkscreen carries `bass-(inter)face · prototype v1 · 2026-11-21` (top) and `bass-(inter)face · prototype v1` (bottom).

## 5. EMC pre-compliance test plan (affordable equipment)

Purpose: find problems and measure the margin before paying a laboratory, or to support a self-declaration with confidence. Pre-compliance is **relative** (comparison against limits with a large uncertainty, typically ± 6 dB); aim for **at least 6 dB margin** below the class B limits.

### 5.1 Equipment

| Item | Typical choice | Cost |
|---|---|---|
| Spectrum analyser 100 kHz – ≥ 1 GHz (ideally up to 6 GHz) with peak and quasi-peak-like detectors | tinySA Ultra (to 6 GHz), or a used benchtop analyser | CHF 150–1 000 |
| Near-field probe set (H-field loops, E-field stub) | commercial or home-made from semi-rigid coax | CHF 30–150 |
| RF current clamp for cable common-mode current | a split ferrite with a few turns, calibrated against a known current, or a commercial clamp | CHF 30–300 |
| Small broadband antenna (log-periodic PCB antenna 0.6–6 GHz, biconical or dipole for 30–300 MHz) | | CHF 30–100 |
| LISN for the USB charger's mains side (**mains voltage: use a commercial LISN or have it done by someone qualified**), or a 5 V DC LISN between charger and unit as a relative indicator | | rent / CHF 100–300 |
| ESD simulator (IEC 61000-4-2 network, ± 8 kV) | rent, or borrow from a university lab | rent |
| Handheld licence-free radio (PMR446, 0.5 W) and a mobile phone | for qualitative radiated immunity | – |
| A reference product known to be compliant (e.g. a commercial USB audio interface) | relative comparison in the same set-up | – |

### 5.2 Configuration

Representative set-up: unit on a wooden table, 1 m USB cable to a laptop on battery (and, separately, to a USB charger on mains), bass cable 3 m to a passive bass (or a 10 kΩ plug), headphones (32 Ω) plugged, line outputs into 3 m cables terminated in 10 kΩ, XLR into a 3 m microphone cable terminated in 1.2 kΩ. Modes: idle; USB audio streaming 4 in / 2 out with a 1 kHz tone; meter LEDs cycling (31 Hz tone at the input). Also with the box open, for diagnosis only.

### 5.3 Emissions (EN 55032 class B)

1. **Scan the board and the box with the near-field probes** (H-loop 1–2 cm above the parts, then along the panel seams, the XLR opening, the USB receptacle): record the spectrum 150 kHz – 1 GHz. Expected sources: 1.2 MHz converter and harmonics, 3.072 MHz BCK, 12 MHz crystal and USB full-speed edges, 12.288 MHz MCLK, 61.44 MHz system clock, the PLLs. Note which sources leak out of the box.
2. **Cable common-mode currents** with the current clamp on the USB cable, each line cable and the bass cable, 30–300 MHz. Cable currents are the usual radiators of a small box: a few µA at 100 MHz on a 1 m cable is already near the class B limit. Convert with the clamp's transfer impedance and compare with the reference product in the same set-up.
3. **Radiated, relative**: antenna at 1 m (or 3 m) in a quiet room, ambient recorded first with the unit off; turntable by hand, both polarisations. Compare peaks with the class B limit (scaled to the distance used) and with the reference product. Frequency range at least 30 MHz – 1 GHz; whether measurements above 1 GHz are required depends on the highest internal frequency (the RP2040's PLL VCOs run above 1 GHz): plan to scan up to 6 GHz.
4. **Conducted emissions on the mains port** (unit on a USB charger, LISN on the charger's mains side, 150 kHz – 30 MHz): the 1.2 MHz converter and its harmonics are the candidates. Use the charger the user will ship with or recommend.
5. Pass (pre-compliance): every peak ≥ 6 dB below the class B limit, or no higher than the reference product.

### 5.4 Immunity (EN 55035)

Performance criteria for an audio product: during the test, **audio breakthrough** at the outputs must stay low (record the line output and listen to the headphones; EN 55035 gives an audio-specific assessment), and the device must recover by itself (USB audio may drop out and come back = criterion B; the analog path must not latch or lose function).

| Test | Basic standard | Level (EN 55035, residential) | Affordable approach |
|---|---|---|---|
| **ESD** | EN 61000-4-2 | ± 4 kV contact (screws, panels, jack sleeves, USB shell, knob shafts if reachable), ± 8 kV air (knobs, LED windows, seams, toggles) | rented ESD simulator; 10 discharges per point and polarity; no damage, no latch-up, self-recovery |
| Radiated RF | EN 61000-4-3 | 3 V/m, 80 MHz – 1 GHz, 80 % AM 1 kHz, plus spot frequencies up to 6 GHz | qualitative only: PMR446 radio (0.5 W) at 0.5–1 m and a mobile phone in a call next to the unit and its cables, Gain at maximum: record the 1 kHz breakthrough at the line output |
| Conducted RF | EN 61000-4-6 | 3 V, 150 kHz – 80 MHz (on cables that can be longer than 3 m) | not possible without a CDN; inject through the clamp as an indicator, or leave to the laboratory |
| EFT / burst, surge | EN 61000-4-4, -4-5 | for ports with long cables / mains | via the charger: leave to the laboratory |
| Power-frequency magnetic field | – | only for magnetically sensitive equipment | not needed (no magnetic sensors) |

### 5.5 If something fails

In order of cost: a clip-on ferrite on the USB cable (and say so in the manual); scraping the anodising at the screw channels or adding conductive tape along the panel seams; ground stitching of the panel pours; a 100 pF capacitor at the affected connector pin; slower clock edges (33 Ω → 68 Ω series resistors); a board revision (ground vias at the LRCK layer changes, A2-4; shorter decoupling paths, A2-1).

## 6. What must be measured before the input rating is final

The rear panel says `5 V ⎓ 0.5 A`. The design stays at or below 500 mA in all normal operation inside the documented envelope (idle 243 mA typical / 382 mA worst case; music, LOW into ≥ 32 Ω and HIGH into ≥ 150 Ω at digital full scale, ≤ 493 mA worst case), but **hard clipping in HIGH into 150 Ω reaches 536 mA in the worst-case corner** (377 mA typical) and both headphone outputs shorted reach 721 mA worst case (risk S1, C-064). Measure the envelope edges on the first unit (`docs/10_test_plan.md` §5.4). If a real unit exceeds 0.5 A in normal use, either change the supply resistors (S1: 150 Ω gives about 505 mA) or change the rating on the panel before any hand-over.

## 7. Technical file (technical documentation)

To be assembled before a hand-over and **kept for 10 years after the last unit is placed on the market** (EMC Directive; the same period is used for the Swiss documentation).

1. General description: product, intended use, version (prototype v1 / the released version), photos (front, rear, inside), the rating.
2. Design documents: schematic (`hardware/bass-interface.kicad_sch` + sheets, as PDF), board layout and stack-up, Gerber package, BOM with manufacturers and LCSC numbers (`jlcpcb/bom.csv`, `jlcpcb/stock_check.csv`, `jlcpcb/loose_parts.csv`, `hardware/bom_schematic.csv` with its noted substitutions), enclosure drawings and panel files.
3. Firmware: version, source reference (git commit), UF2 checksums (`firmware/release/SHA256SUMS`), USB IDs used.
4. List of the harmonised standards applied (EN 55032, EN 55035; EN IEC 62368-1 as safety reference; EN 50419 for the marking; EN IEC 63000 for RoHS documentation) and how each requirement is met where none is applied.
5. EMC assessment: the analysis of §3.1, the pre-compliance results of §5 (set-ups, photos, spectra, margins), the laboratory report if one is made.
6. Safety assessment / risk analysis under the GPSR / PrSG (§3.3), including the hearing-safety warning and the temperature measurements.
7. RoHS evidence: supplier declarations or the distributor's RoHS statements for every part (JLCPCB / LCSC part pages), the lead-free process (HASL, SAC305), the screw replacement of §3.2.
8. Test records: the test logs of every unit (`docs/10_test_plan.md` §9), serial numbers.
9. User manual (`docs/13_user_manual.md`) in the languages of the markets, and the label artwork (rear panel).
10. The signed EU Declaration of Conformity (§8) and the record of who received which unit (§9).
11. Change history (git log) and the list of known deviations (USB current before configuration and in suspend).

## 8. Draft EU Declaration of Conformity

*Draft. Not to be signed for prototype v1 until every item of §9 is done. Text in angle brackets is to be completed.*

> **EU Declaration of Conformity**
>
> 1. Product: USB audio interface for electric bass, model **bass-(inter)face**, version **<released version, e.g. v1.0>**, serial numbers **<from … to …>**.
> 2. Name and address of the manufacturer: **<name, postal address, e-mail>**. *(For EU sales by a manufacturer established in Switzerland: name and address of the authorised representative / responsible economic operator in the EU: <…>.)*
> 3. This declaration of conformity is issued under the sole responsibility of the manufacturer.
> 4. Object of the declaration: the product described in 1, a USB-powered (5 V DC) desktop audio interface with analog instrument input, headphone and line outputs, balanced DI output and USB Audio Class 2.0 interface; firmware version **<…>**.
> 5. The object of the declaration described above is in conformity with the relevant Union harmonisation legislation:
>    - Directive 2014/30/EU (electromagnetic compatibility);
>    - Directive 2011/65/EU as amended by Delegated Directive (EU) 2015/863 (restriction of hazardous substances).
> 6. References to the relevant harmonised standards used, in relation to which conformity is declared:
>    - EN 55032:<year> (class B), EN 55035:<year>;
>    - EN IEC 63000:2018 (technical documentation for RoHS).
> 7. Notified body: not applicable (internal production control, module A).
> 8. Additional information: the product is supplied from a USB port or USB power adapter at 5 V DC; Directive 2014/35/EU does not apply (below 75 V DC). Product safety is assessed under Regulation (EU) 2023/988.
>
> Signed for and on behalf of: **<name>**
> Place and date of issue: **<…>**
> Name, function: **<…>**  Signature: **<…>**

For Switzerland, the same declaration covers the VEMV (SR 734.5) and the ChemRRV; the CE marking is accepted in Switzerland for these products. Add the Swiss legal references (VEMV, ChemRRV) to item 5 if the declaration is used for Swiss units.

**What would be needed to affix the CE mark [34]:** EMC conformity shown (pre-compliance with margin, or a laboratory report against EN 55032 class B and EN 55035), RoHS conformity documented, the technical file of §7 complete, the DoC above signed, the manufacturer's name and postal address and a type / serial identification on the product, the manual with the safety information in the required languages. Then the CE mark (at least 5 mm high, the official proportions) is printed in the reserved 12 × 8 mm field of the rear panel (the panel PCB is re-ordered with the mark; no sticker, SPEC 31).

## 9. What changes the moment a unit is sold or given away

- **In Switzerland, handing a product over for use counts as placing it on the market, whether it is paid for or free** (PrSG). From that moment the maker is the manufacturer in the legal sense, with all obligations: product safety (PrSG), EMC (VEMV), substances (ChemRRV), take-back (VREG), and liability for defects under the Product Liability Act (PrHG, SR 221.112.944), which applies whether or not money is paid.
- **In the EU**, the same applies when the unit is made available on the EU market: CE marking under the EMC and RoHS Directives, the GPSR obligations, WEEE registration in the member state where it is sold (and an authorised representative if the maker is not established there). A manufacturer outside the EU that sells directly to EU consumers needs a **responsible economic operator established in the EU** (GPSR, together with Regulation (EU) 2019/1020), named on the product or its packaging, and must handle safety information, recalls and the Safety Business Gateway.
- **Labelling and documents** become mandatory: manufacturer name and postal address plus an electronic contact on the product (rear panel), type and serial number, the manual with the safety information in the language(s) of the place of sale (for Switzerland: the official language(s) of the region; German and English are provided), the DoC.
- **USB IDs**: the pid.codes test IDs are no longer acceptable.
- **Prototype status ends**: the unit is a product; changes after hand-over need the technical file updated.

### Before selling or giving away a unit [37]

Do these in order. **Only after all of them: the CE mark.**

1. ☐ **EMC pre-compliance** measurements of §5 done, **passed with margin (≥ 6 dB)**, results in the technical file; every issue found **fixed** (and re-measured), or a laboratory test passed.
2. ☐ First-unit tests of `docs/10_test_plan.md` passed, in particular the USB current at the envelope edges (§6 of this document) and the box temperature; the input rating on the rear panel matches the measurement.
3. ☐ **USB VID:PID**: the test IDs 1209:0001 / 0002 replaced by an allocated pair (`BF_USB_VID` / `BF_USB_PID`, rebuild, re-flash every unit, update the udev rule and the documentation) (FW9).
4. ☐ RoHS evidence collected; the "not RoHS" screws and nuts replaced (§3.2).
5. ☐ **Technical file complete** (§7) and **kept for 10 years** after the last unit is handed over.
6. ☐ **Declaration of Conformity signed** (§8), with the real model / version, serial range and standards.
7. ☐ **Manufacturer name and contact filled in on the rear panel**: replace `<name, address, e-mail>` on the panel artwork with the real name, postal address and e-mail, replace the line-drawn bin with the **official crossed-out-bin artwork (EN 50419)**, and re-order the rear panels (silkscreen only: no stickers, SPEC 31).
8. ☐ **Serial numbers assigned** (S/N field) and a **record kept of who received which unit** (name, date, serial number, firmware version), for recalls and safety information.
9. ☐ **Printed manual included** (`docs/13_user_manual.md`, German and English; add French / Italian for those regions of Switzerland), with the manufacturer's real name and contact filled in.
10. ☐ **Liability insurance checked for selling** (product liability under the PrHG applies to gifts as well; check whether a private liability policy covers it, or take a business policy).
11. ☐ **Take-back / recycling**: Switzerland: take-back obligation under the VREG (membership of SENS eRecycling or Swico, or own take-back). EU: WEEE registration in the member state of sale.
12. ☐ **For sales into the EU: the GPSR requirements for sellers outside the EU**: a responsible person (economic operator) established in the EU, named on the product or packaging with contact details; product identification; safety information; registration on any online marketplace used; an accident / recall procedure.
13. ☐ **CE mark only after all of the above**: print it in the reserved field of the rear panel (re-order the panel).
