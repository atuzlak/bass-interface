# bass-(inter)face · prototype v1 — Schematic notes

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 04 – Schematic notes: component values, simulation results, power budget, hand-over (SPEC deliverable 4) |
| Phase / date | schematic · 2026-11-12 (design) · 2026-11-18 (stock re-check, simulations completed) · revision 2, 2026-11-18, after review attempt 1 (B1, N1–N10) |

Brackets are SPEC requirement numbers. "Architecture" means `docs/02_architecture.md`; decisions of this phase are D-055 … D-080 in `DECISIONS.md`. Changes of revision 2 are listed in §16.

## 1. What was built, and what is different from the architecture

The schematic is the KiCad 10 project `hardware/bass-interface.kicad_pro`: a top sheet and eight function sheets.

| Sheet | File | Board | Content |
|---|---|---|---|
| top | `bass-interface.kicad_sch` | – | sheet symbols, reading notes |
| input | `input.kicad_sch` | main | bass jack J101, Hi-Z buffer and gain stage U101, connected-LED driver |
| meter | `meter.kicad_sch` | front | full-wave peak detector U201, reference U202, comparators U203–U205, six LEDs |
| mix_monitor | `mix_monitor.kicad_sch` | front (+ J302 and three resistors on main) | header J301/J302, pad switch SW301, Gain RV301, Mix RV302 + U301, Volume RV303 + U302, phones switch SW302 |
| headphone | `headphone.kicad_sch` | main | OPA1622 U401, phones jack J401, enable transistor |
| outputs | `outputs.kicad_sch` | main | line drivers U501, sub + ADC inverter U502, thru + DI U503, jacks J501–J504, XLR J505, lift switch SW501, mute elements |
| usb_audio | `usb_audio.kicad_sch` | main | ADC clamps and references U601/U602, PCM1865 U603, PCM5102A U604, RP2040 U605, flash U606 |
| power | `power.kicad_sch` | main | USB-C J701, ESD U701, LP5907 U702/U703, TPS2553 U704, TPS61085 U705 + inverter, TPS7A39 U706 |
| supervisor | `supervisor.kicad_sch` | main | reference U801, comparators U802–U804, timer, mute-line drivers, Type-C current detection |

468 assembled parts (392 main board, 76 front board) of 110 part types: 67 Basic, 5 Preferred Extended, 38 Extended (list: `hardware/bom_schematic.csv`; library snapshot `hardware/gen/parts_db.json`, read from the JLCPCB library on 2026-11-18). Every symbol carries `Footprint`, `LCSC`, `MPN`, `Manufacturer`, `JLC_Library` and `Board` fields. 19 bare test pads have no LCSC number on purpose (they are copper only, excluded from the BOM).

**How the schematic is made (D-055).** The circuit is described in `hardware/gen/design.py`; `hardware/gen/kisch.py` writes the sheets. Symbols are copied from the official KiCad 10 libraries (and from `hardware/lib/bassface_ee.kicad_sym`, made with easyeda2kicad); every pin ends in a short wire with a net label or a power symbol; each function is a framed block with a title and a note that gives the formula behind its values. The result is checked two ways: KiCad's ERC, and `hardware/gen/verify_netlist.py`, which exports the netlist with `kicad-cli` and compares all 261 nets pin by pin with the description (0 mismatches). To change the circuit, edit `design.py` and run `hardware/gen/erc.sh` (it regenerates, re-saves the sheets in the native KiCad 10 format with `kicad-cli sch upgrade` and runs ERC). The sheets open and can be edited in KiCad 10 like any other schematic; hand edits are lost at the next regeneration.

**Changes against the architecture** (each has a decision entry):

| Topic | Architecture | Schematic | Why |
|---|---|---|---|
| Headphone amp supply (S4) | ±10 V from the TPS7A39 | filtered **raw rails** (+11.7 / −11.3 V) behind 1 Ω | the TPS7A39 is rated 150 mA; headphone peaks would have pushed it into its current limit and pulled the rails of every stage. Now the regulator carries 26 mA per rail, constant |
| ADC full scale | 2.31 V RMS (+9.5 dBu) | **2.453 V RMS (+10.0 dBu)** on BASS and the monitor bus | protection network is now 1 kΩ + clamp + 10 µF + 680 Ω; the 680 Ω limits the pin current in asymmetric overdrive |
| ADC clamp | 2 transistors per pin, 1 tracking diode in the cathode path | **4 per pin** (2 in parallel each way), 3 tracking junctions in the reference divider, VCL = ±2.77 V | review S1 (ohmic drop); the negative reference cannot be built as the mirror image of the positive one with a shunt regulator, the divider form works for both |
| Gain pot | reverse-log pot or "dB-linear" trick, ≤ ±4 dB | linear pot as feedback divider with 430 Ω to the gain leg; S-shaped law, **±7 dB** from a straight line | no reverse-log 9 mm pot in the library; no spare amplifier; noise has priority (§3) |
| Pots | RK09K single, "RK09L1140" as dual | **RK09L1140A2U** (single, linear), **RK09L1240A12** (dual, linear), **RK09L12D0A1T** (dual, 15A log) | the Alps table shows that RK09L114x are single-gang parts; the architecture's "dual" part numbers were single |
| Meter op-amp | TL064 | **TLV9304** (same pin-out) | TL064C offset up to 15 mV per amplifier against a −36 dBFS threshold of 40 mV |
| Input clamp | – | two MMBT3904 collector-base diodes + 220 Ω | Basic parts instead of BAV199 |
| Monitor mute resistor | 10 kΩ | **4.7 kΩ** | halves the distortion from the JFET's voltage-dependent capacitance at 20 kHz; mute depth still 75 dB |
| DC blocking | optional capacitor before the Mix pot | 100 µF at each end of the Mix pot track (bass side and both DAC sides), 10 µF in front of each line driver | worst-case offset at the headphone jack would have been above 20 mV; no DC across any pot; 100 µF keeps the end-stop isolation of the Mix pot at low B (review N1) |
| DAC filter | 47 Ω + 22 nF | 47 Ω + **4.7 nF** | 22 nF would load the PCM5102A below its 1 kΩ minimum above 7 kHz |
| Boost compensation, LDO soft start | not specified / 10 nF class | 100 kΩ + 33 nF; NR/SS **1 µF** (0.23 s ramp) | simulation: with a fast ramp the load step overshoots the 262 mA limiter in the worst-case corner (§9) |
| Comparator reference on the main board | 3 × CJ431 in total | 4 × CJ431 (meter, supervisor, ±clamp) | Type-C threshold needs ±0.5 % |
| Headphone-amp enable, un-mute timing | EN and mute delays from the +5 V side | EN divider and the un-mute timing capacitor are fed from the **regulated +10 V rail** | review B1 / N2: nothing can enable the amplifier or release a mute before the regulated rail exists |
| Phones switch | 2MD1T1B1M2QES-5 (on-on) | **2MD3T1B1M2QES-5** (C908283, on-off-on, same footprint) | 5 pieces of the on-on type left in stock; centre and one end position = Low |
| OPA1678 package | SOIC-8 (C192421) | **VSSOP-8** OPA1678IDGKR (C2863133) | SOIC stock fell from 2 784 to 12 between 12 and 18 Nov; 20 are needed |
| RILIM values | 88.7 k, 84.5 k (Extended) | 82 k + 6.8 k, 82 k + 2.4 k (Basic) | same limiter thresholds, two Extended part types fewer |

## 2. Level plan (updated)

| Node | 0 dBFS / maximum | Note |
|---|---|---|
| Bass jack | +17 dBu (7.75 V peak) accepted | buffer on ±10 V; simulated clean (`input_buffer.cir`) |
| BASS (after gain) and monitor bus | ADC full scale = **2.453 V RMS = 3.469 V peak = +10.0 dBu** | 2.1 V RMS at the pin × (10 k + 1 k + 0.68 k) / 10 k |
| Analog clip on BASS | 8.9 V peak at Gain ≥ 12 o'clock (**8.2 dB** over full scale); 8.3 V peak at the 0 dB end stop (7.6 dB) | at 0 dB the 430 Ω gain-leg resistor loads the output with 19 mA peak |
| DAC full scale on the bus | 2.1 V RMS = −1.35 dBFS on the loopback channels | cannot clip the loopback |
| Line / Sub | +6 dB: DAC full scale → +14.7 dBu | clip +18 dBu |
| Headphones | High +12.1 dB, Low −6.0 dB; 7.2 V RMS maximum (rail-limited) | §7 |
| DI | −20.1 dB unloaded, −22.0 dB into 1.2 kΩ; 147 Ω per leg | |
| Meter | detector 0.75 × \|BASS\|: full scale = 2.602 V; thresholds 2.019 / 1.262 / 0.639 / 0.162 / 0.040 V = −2.2 / −6.3 / −12.2 / −24.1 / −36.2 dBFS | ladder 3.9 k / 6.2 k / 5.1 k / 3.9 k / 1 k / 330 Ω on 2.495 V |

## 3. Input sheet: buffer and gain stage [1, 3, 14, 22]

**Input impedance.** R103 = 3 MΩ to ground behind C102 = 100 nF C0G (1206, GRM31C5C1H104), and R101 = 10 MΩ from the jack tip to ground, which gives the jack side of the capacitor a DC path when an AC-coupled active bass is plugged in (review N5): Zin = 3 MΩ ∥ 10 MΩ = 2.31 MΩ, ∥ (C101 100 pF + amplifier and clamp ≈ 15 pF). Simulated 2.28 MΩ at 100 Hz, 1.28 MΩ at 1 kHz (the 100 pF RF capacitor; a 3 m cable adds 300–500 pF anyway).
High-pass: 1 / (2π · 3 MΩ · 100 nF) = **0.53 Hz**; −0.01 dB at 10 Hz. C0G, not X7R: no piezo effect and no voltage coefficient at the most sensitive node.

**Protection.** R102 = 220 Ω (1.9 nV/√Hz) and two MMBT3904 used as collector-base diodes to ±10 V (leakage pA, 60 V rating). The OPA1678 has pA bias current, so the node carries no DC and the jack's tip-normal contact (TN to ground) removes the plug-in pop [14].

**Buffer.** U101A, unity. Noise at 1 kHz 4.9 nV/√Hz (4.5 amplifier ⊕ 1.9 resistor); 0.69 µV in 20 Hz–20 kHz. Load: pad divider 6.9 kΩ, Thru 4.4 kΩ, DI 11.1 kΩ, ADC channel 2 11.7 kΩ → 1.7 kΩ in total.

**Pad** (front board, SW301): 0 dB position connects the gain stage straight to the buffer (no series resistor, no noise penalty); −10 dB position connects it to the tap of R304/R305 = 4.7 k / 2.2 k: 2.2 / 6.9 = **−9.94 dB**, source impedance 1.5 kΩ. R104 = 1 MΩ holds the amplifier input while the lever travels.

**Gain stage** U101B, non-inverting. The linear Gain pot RV301 (10 kΩ) is the feedback divider: CCW end at the output, wiper at the inverting input, CW end through R107 = 100 Ω to the gain-leg node; R106 = 430 Ω goes from the inverting input to the same node, which returns to ground through C108 ∥ C109 = 940 µF.

G(t) = 1 + (R105 ∥ t·P) / (R106 ∥ (R107 + (1 − t)·P)), t = rotation 0…1, P = 10 kΩ, R105 = 47 kΩ

| Rotation | 0 % | 10 % | 25 % | 50 % | 75 % | 90 % | 100 % |
|---|---|---|---|---|---|---|---|
| Gain | 0.0 dB | 10.6 dB | 16.4 dB | 21.9 dB | 25.9 dB | 28.6 dB | 40.2 dB |

- Range 0 … +40.2 dB (simulated −0.001 / +40.22 dB); with ±20 % pot tolerance the top end is 38.6 … 41.5 dB.
- **Law:** the middle 80 % of the rotation covers 10…29 dB in an almost dB-linear way (0.23 dB per percent); the first and last 10 % are steep. Deviation from a straight 0…40 dB line: up to ±7 dB. The architecture's target was ±4 dB. Reason and alternatives: decision D-058. This is a usability compromise, not a performance one: typical passive basses need 10–25 dB, which is where the law is flat and fine.
- R105 = 47 kΩ keeps the loop closed if the wiper lifts for a moment: gain is then bounded at 40.8 dB instead of open loop (no bang).
- C107 = 47 pF: closed-loop bandwidth at +40 dB about 150 kHz (−0.14 dB at 20 kHz).
- **DC gain = 1:** the gain leg is capacitor-coupled, so the offset of buffer and gain stage is not multiplied (≤ 4 mV on BASS instead of up to 0.4 V).
- **LF corner at +40 dB:** 1 / (2π · (430 ∥ 100) Ω · 940 µF) = 2.1 Hz → −0.21 dB at 10 Hz (−0.3 dB with −20 % capacitance). Two 470 µF / 25 V parts in parallel, the same type as the reservoirs. The capacitors see millivolts of AC and no DC: no electrolytic distortion mechanism is exercised.
- **Noise:** at +40 dB the gain-leg resistance is 81 Ω (1.2 nV/√Hz). Simulated EIN, input shorted, 20 Hz–20 kHz, unweighted: **−118.2 dBu** (target −116 dBu A-weighted).
- **Headroom:** see §2. The 430 Ω is the price of the usable pot law; at the 0 dB end stop it draws 19 mA at clipping. With the pad engaged (the normal case for a hot active bass) the stage never sees more than 2.5 V peak.

**Connected LED:** R108 = 100 kΩ pulls the sleeve-normal contact up; plug in → contact opens → Q103 (2N7002) sinks the white LED on the front board (1.3 mA). R109/C110 = 100 kΩ / 100 nF debounce.

## 4. Meter sheet [4]

- **Rectifier** (U201A/B, classic two-amplifier precision full-wave): R201 = R202 = 100 kΩ, R203 = 100 kΩ, R204 = 49.9 kΩ, R205 = 75 kΩ → M_ABS = 0.75 · |BASS|. The meter loads BASS with 50 kΩ only.
- **Peak detector** (U201C): hold diode Q201 = MMBT3904 collector-base junction (reverse stress 12.5 V of 60 V, pA leakage), R206 = 100 Ω, C204 = 100 nF: attack time constant 10 µs; the amplifier (3 V/µs, 40 mA) charges 100 nF to 2.6 V in under 50 µs. R208 / C205 = 10 kΩ / 220 pF close the loop around the diode without overshoot.
- **Release:** R207 = 3 MΩ × 100 nF = 0.30 s. U201D buffers the hold capacitor (10 pA input), so the five comparators (25–250 nA each) do not discharge it.
- **Why TLV9304:** offset ±0.5 mV typical / 2.5 mV maximum, 150 µA per amplifier. Simulated idle output with 0.5 mV in every stage: 1.8 mV against the lowest threshold of 40.3 mV. A TL064 fits the same footprint if the TLV9304 (stock 173) is gone, with the risk that the first green LED glows without signal on some units.
- **Thresholds:** see §2. U202 (CJ431, 2.1 mA through R210 = 1.2 kΩ) supplies the ladder (122 µA). All thresholds are below 2.02 V, inside the LM393 input range at 4.5 V supply. The detector output can exceed that range at analog clipping (6.7 V); that is allowed for the LM393 as long as the other input is in range, and R209 = 10 kΩ limits the current.
- **Clip hold:** comparator U205A (−2.2 dBFS) discharges C210 = 1 µF through R217 = 100 Ω (16 mA sink limit → 160 µs). U205B keeps the red LED on while C210 recharges through R218 = 1 MΩ up to the 2.02 V tap of the ladder: t = 1 s · ln(5 / 2.98) = **0.52 s** (0.49 … 0.60 s for VBUS 5.25 … 4.5 V; simulated 0.54 s). The comparison is against the 2.02 V tap and not against the 2.495 V reference, so that one input of the comparator is inside the LM393's common-mode range (VCC − 2 V over temperature) even at 4.3 V supply (review N3).
- **LEDs:** 1.0–1.3 mA each (1.8 kΩ green and white, 2.4 kΩ amber and red). Supply +5V_F is filtered on the main board by R303 = 10 Ω and 10 µF; return through header pin 20.
- **Simulated** (`meter_detector.cir`): a single negative 0.25 ms half-sine 0.5 dB above the red threshold is captured within +0.03 dB, reaches 90 % before the peak has passed, and lights the red LED for 0.54 s; a 100 Hz tone at −12 dBFS reads +0.33 dB.

## 5. Mix, volume and phones switch (front board) [2, 6, 8, 16]

- **Mix** RV302 (2 × 10 kΩ linear): both gangs get BASS at the CCW end (bass always centred [2]) and DAC L / DAC R at the CW end. C304 = 100 µF on the bass side and C305/C306 = 100 µF on the DAC sides (1206, 6.3 V, X5R, Basic) block the DC of the sources: no DC across the track, wipers referenced by 1 MΩ. Corners 0.3 Hz and 0.16 Hz. Class-II ceramics are acceptable here: no DC bias (no microphony) and less than 1 % of the signal across them at 30 Hz.
- **End-stop isolation (review N1).** With Mix fully at USB the bass reaches the wiper through 10 kΩ against 47 Ω plus the reactance of the DAC-side capacitor: 47 Ω / 10 kΩ = −46.6 dB above 150 Hz, **−43.2 dB at 31 Hz** (low B) with 100 µF, −42.0 dB simulated with the capacitors at −20 %. The first revision used 10 µF there (−26 dB at 31 Hz, also in the loopback recording); that was the reviewer's finding. At the other end stop (full BASS) the playback leaks through 10 kΩ against C304: −46 dB at 31 Hz. Capacitors behind the wipers would give −46.6 dB at all frequencies, but leave the unknown DAC offset across the track and make the monitor bus drift by millivolts while the knob is turned; the end capacitors were kept and made large instead.
- **Buffers** U301 (mix) and U302 (volume): OPA1678 followers; wipers carry no DC (10 pA), so the pots do not scratch.
- **Volume** RV303: 2 × 10 kΩ, Alps "15A" audio taper. The monitor bus (MON_L/R) is tapped before the pot for the loopback ADC channels [16].
- **Phones switch** SW302: each pole shorts R311/R313 = 4.7 kΩ (High) or leaves it in series with R312/R314 = 680 Ω (Low): 680 / 5380 = −18.0 dB. The amplifier input is never open while the lever moves, so there is no bias-current pop. In High the volume buffer sees 680 Ω (5 mA peak at DAC full scale).
- **Header J301/J302**, 2 × 12, 2.54 mm: see §13.

## 6. Outputs sheet [9, 10, 11, 12, 13, 14]

**Line L/R.** C501 = 10 µF and R502 = 1 MΩ at the driver input remove the offsets of the stages before (corner 0.016 Hz; nothing audible, and no measurable signal across the capacitor). R501 = 4.7 kΩ + Q501 (MMBFJ113) = input shunt: on-resistance ≤ 100 Ω → ≥ 33.6 dB; gate driven from MUTE_MON_C through 1 MΩ / 10 nF (10 ms ramp). Un-muted the gate sits at −10 V and the node can reach ±4.6 V, so the gate-channel voltage is never less negative than −5.4 V (pinch-off ≤ 3 V): the JFET is off at every level. Driver U501: gain 1 + 4.7 k / 4.7 k = 2 (+6 dB), 100 pF across the feedback resistor. Build-out 100 Ω hot, 100 Ω cold to ground, 470 pF on each leg: impedance-balanced. Q502 (2SC3326) shunts the hot leg behind the 100 Ω; its base is at −10 V when un-muted (V_EBO 25 V) and gets 0.85 mA when muted.
Simulated (`mute.cir`): un-muted THD from the JFET 0.0005 % at 1 kHz / 4.6 V peak and 0.006 % at 20 kHz / DAC full scale; mute depth 37 dB (JFET, worst part) and 75 dB (both); the output is 40 dB down 10 ms after the control edge; switching without signal produces 0.4 mV.
Sleeves of Line L, Line R and Sub are on CHASSIS (rear-edge bond, architecture §9).

**Sub.** R517/R518 = 10 kΩ average the two line-driver outputs; U502A buffers; same 100 Ω / 100 Ω output and shunt transistor. It follows Volume and is muted with the monitors [11].

**ADC inverter** U502B: −1 with 4.7 kΩ / 4.7 kΩ, 47 pF: second leg of the differential ADC channel 1.

**Thru** U503A: difference amplifier with four 2.2 kΩ resistors, its reference leg tied to the jack sleeve, which reaches ground only through R531 = 10 Ω: THRU = BUF_OUT + V(sleeve). Simulated hum rejection with all four resistors at their 1 % limits in the worst direction: **−36 dB**. Output: 100 Ω, C526 = 10 µF (0.16 Hz into 100 kΩ, 2.0 Hz into a 10 kΩ worst-case load), 100 kΩ bleed, shunt transistor to the sleeve. Noise ≈ 15 nV/√Hz (−111 dBu). The jack must be insulated from the panel (architecture §9).

**DI** U503B: R532/R533 = 10 kΩ / 1.1 kΩ → −20.1 dB; follower; 47 Ω; 100 µF / 63 V; 100 Ω → pin 2. Pin 3: 100 Ω, 100 µF / 63 V, 47 Ω to ground: 147 Ω per leg, impedance-balanced. −3 dB at 2.4 Hz into a 1.2 kΩ microphone input. 47 kΩ bleeders discharge the capacitors after unplugging.
Phantom power: the capacitors (+ towards the XLR) block 48 V. If a charged pin is shorted, 100 µF discharges through 147 Ω into the driver side; two back-to-back 5.1 V zeners (D501/D502) take that charge to ground. Diodes to the ±10 V rails were rejected: the regulator cannot sink, 4.8 mC would lift the rail by tens of volts.
Ground lift SW501 (slide switch, lever parallel to the board, reached through a slot in the rear panel) opens XLR pin 1 from CHASSIS; C534 = 10 nF stays for RF. The XLR shell is on CHASSIS.

## 7. Headphone sheet [5, 8, 9, 14]

- U401 OPA1622, non-inverting: 1 + 1.2 k / 390 = **4.08 (+12.2 dB)**, 100 pF across 1.2 kΩ; input 220 Ω + 220 pF (3.3 MHz), 47 kΩ to ground (defines the input if the front board is unplugged). 220 Ω also balances the DC resistance of the feedback network (294 Ω) against the 1.2 µA bias current.
- Output: 2.2 Ω outside the loop, DC-coupled to the jack: no output capacitor, flat to DC [5]. Simulated: 30 Hz and 10 Hz response 0.00 dB relative to 1 kHz into 32 Ω; no gain peaking and no overshoot with 2.2 nF of cable.
- **Supply (S4):** VHP_P / VHP_N = raw rails through R411/R412 = 1 Ω with 10 µF + 100 nF at the pins; the 470 µF reservoirs deliver the bass peaks. PSRR of the OPA1622 (> 100 dB at low frequency) plus the LC filter of each raw rail keep the 650 kHz ripple (1.6 mV simulated) out of the output.
- **Swing:** rails +11.6 / −11.2 V under load, 1 V output headroom → 7.2 V RMS. Simulated: 6.5 V RMS into 300 Ω (141 mW) and 1.73 V RMS into 32 Ω (93 mW) without clipping at 1 kHz and at 30 Hz.
- **Power the USB budget allows** (continuous sine, both channels; `support/power_budget.py`):

| Load | Default port, typical unit | Default port, worst-case corner | Source advertising 1.5 A / 3 A, worst case |
|---|---|---|---|
| 300 Ω | 7.2 V RMS, 173 mW | 2.06 V RMS, 14 mW | 7.2 V RMS, 173 mW |
| 80 Ω | 2.39 V RMS, 71 mW | 0.55 V RMS, 3.8 mW | 4.26 V RMS, 227 mW |
| 32 Ω | 0.96 V RMS, 29 mW | 0.22 V RMS, 1.5 mW | 1.70 V RMS, 91 mW |

  Music with a 12 dB crest factor peaks about 16 times higher than its average. Above these averages the unit mutes and restarts (§9); it does not distort. These are the figures for the test plan (docs phase, item D1). They replace the 121 / 300 mW of the architecture, which treated the regulator's current limit as usable output (S4).
- **Noise**, Low position: 2.9 µV in 20 Hz–20 kHz unweighted (target 3 µV A-weighted).
- **Enable (review B1).** HP_EN comes from the **regulated +10 V rail** through R413 / R414 = 100 kΩ / 33 kΩ (2.46 V with the rail up, 2.5 ms with C409 = 100 nF) and is pulled to ground by Q401 while MUTE_PWR_C is above the 2N7002's threshold. The OPA1622 is enabled above 0.82 V and off below 0.78 V (referred to its GND pin; it stays off with EN open; EN input current (V − 0.7 V) / 700 kΩ = 2.5 µA). In revision 1 the pull-up went to +3V3, which is up within a millisecond of plugging in, while the only thing holding EN low (Q401, driven from +5V_HOLD through 47 Ω / 470 µF) needed 10–25 ms: the amplifier was enabled while its raw supply rails were ramping asymmetrically, against datasheet §7.4.2. Now EN cannot exceed 0.25 × V(+10V): the +10 V rail is switched on by RAILS_EN only after the raw rails are complete (0.6 s after plug-in) and by then MUTE_PWR_C has been high for hundreds of milliseconds. At power-down and in an overload the mute line pulls EN low within 0.1 ms; when +5V_HOLD finally discharges, the +10 V rail is long gone, so EN stays at 0 V. Simulated (`power_sequence.cir`, 2N7002 threshold at its maximum of 2.5 V): the highest EN voltage at any moment at which the raw rails are below 20 V in total is **0.024 V** (limit 0.65 V) at power-up, overload restart and power-down, at 4.5 V and 5.25 V; EN crosses 0.8 V 0.75 s after the −10 V rail has reached 99 %.
- **Plug detection** [9]: the sleeve-normal contact of J401 is closed to ground without a plug; a plug opens it, HP_SN rises (100 kΩ pull-up, 100 kΩ / 100 nF: about 10 ms) and Q804 pulls D_MON low → monitors muted.
- **Dissipation:** at the worst abuse case on a strong source (sine, 32 Ω, 1.7 V RMS both channels) the OPA1622 dissipates ≈ 1.0 W; the thermal pad (on VHP_N, not ground) needs copper and vias (hand-over P1). Thermal shutdown protects it.

## 8. USB audio sheet [15, 16, 17]

**ADC input network** (five pins): 1 kΩ → node N → 2 + 2 clamp transistors → 1 nF → 10 µF (X5R, 25 V) → 680 Ω → pin (10 kΩ to 1.65 V).
- Level: pin 2.1 V RMS ↔ BASS 2.453 V RMS; the two resistors cost 1.35 dB of level and SNR in total (0.83 dB in the architecture).
- Low-frequency corner 1 / (2π · 11.7 kΩ · 10 µF) = 1.4 Hz (−0.2 dB at 10 Hz).
- **Clamp references.** A shunt regulator cannot regulate below its 2.495 V reference, and its mirror image for the negative side does not exist. Both references therefore use the same form: divider R_a = 1 kΩ, R_b = 2.4 kΩ, three collector-base junctions in the lower leg: VCL = 2.495 V / β − 3·V_d·(1/β − 1), β = 2.4 / 3.4 → **VCL = ±2.77 V**, falling by about 1.25 × the diode tempco, which is what the clamp diodes need (the simulated clamp level moves by 20 mV between −10 °C and +60 °C). Cathode current 1.5 mA from R = 4.7 kΩ to each rail (CJ431 minimum 1 mA; power budget S2). 10 µF on each reference.
- **Results** (`adc_clamp.cir`, transistor model with R_B and R_C, review S1):

| Quantity | Result | Limit |
|---|---|---|
| Clamp current at the peak of 0 dBFS | 0.33 µA | 1 µA |
| THD added at −1 dBFS / 0 dBFS | 0.0004 % / 0.0023 % | 0.0032 % / 0.03 % |
| Pin voltage at +9.4 V drive, 27 °C / −10 °C / +60 °C | 4.876 / 4.866 / 4.886 V | 5.0 V |
| Worst corner (−10 °C, R_B 18 Ω, R_C 2 Ω, reference +0.5 %, pin bias +2 %) | 4.929 V | 5.0 V |
| Pin voltage at −9.4 V drive | −1.576 V | −1.7 V |
| Asymmetric overdrive, 30/70 duty, ±9.4 V: current into the pin's own protection | 0.48 mA | 2 mA |
| Reference step response, all five pins entering the clamp | 1.3 mV overshoot, no ringing | 100 mV |

- **Junction ratings, by hand** (SPICE models have no breakdown; N between −3.5 and +3.5 V, VCL ≤ 2.85 V):

| Junction | Worst reverse voltage | Rating | Use |
|---|---|---|---|
| Clamp transistor collector-base (off half-wave) | 2.85 + 3.5 = 6.35 V | V_CBO 60 V | 11 % |
| Clamp and tracking transistors, emitter-base | 0 V (tied) | V_EBO 6 V | 0 % |
| Input clamp transistors (input sheet) | 10 + 8 = 18 V | 60 V | 30 % |
| Meter hold diode Q201 | 2.6 + 9.9 = 12.5 V | 60 V | 21 % |
| CJ431 cathode-anode | 2.85 V | 36 V | 8 % |
| CJ431 cathode current, five pins clamping | 5 × 6.1 + 1.5 = 32 mA | 100 mA | 32 % |
| 10 µF coupling capacitors | 1.65 V DC + signal | 25 V | – |

  The CJ431 from the JLCPCB library (C3113) is the ±0.5 % grade; its SOT-23 pin-out is 1 = REF, 2 = cathode, 3 = anode (not the TL431DBZ order), which is why the project library has its own symbol `bassface:CJ431`.

**PCM1865** U603: AVDD from +3V3A, DVDD/IOVDD from +3V3, internal 1.8 V LDO decoupled (100 nF + 10 µF), VREF 1 µF, crystal Y601 24.576 MHz (CL 12 pF) with 2 × 18 pF, SCKI grounded, MD0 = GND (I²C), AD = GND (address 0x4A), 33 Ω in series with BCK, LRCK, DOUT, DOUT2. Unused inputs (pins 2, 27, 28), MICBIAS and GPIO1/2 are not connected.
Channel routing for the firmware (register page 0): 0x06 ADC1L = differential VIN1P/VIN1M (pins 3/1: BASS, BASS_INV) · 0x07 ADC1R = VINR1 single-ended (pin 4: BUF_OUT) · 0x08 ADC2L = VINL3 (pin 29: MON_L) · 0x09 ADC2R = VINR3 (pin 30: MON_R) · 0x0B format I²S, 24-bit · 0x10 GPIO0_FUNC = 101b (DOUT2) · 0x20 SCK_XI_SEL = crystal, MST_MODE = master, CLKDET_EN = 0 with the dividers 0x25–0x27 set for 512 fs / 64 fs · PGA registers 0 dB. The exact bit values are for the firmware phase to take from the datasheet tables; the pins used here are the ones those tables name.

**PCM5102A** U604: FLT, DEMP, FMT low; SCK low (PLL from BCK); charge-pump capacitors 2.2 µF; outputs 47 Ω + 4.7 nF C0G (720 kHz; load ≥ 1 kΩ up to 34 kHz). XSMT: 100 kΩ to ground, RP2040 GPIO15 through 10 kΩ, Q627 pulls it low while MUTE_PWR_C is high (wired-AND).

**RP2040** U605: standard minimal circuit (12 MHz crystal with 2 × 22 pF and 1 kΩ, 27 Ω USB series resistors, 100 nF per supply pin, 1 µF on the core regulator, W25Q16JV flash). GPIO4/5 I²C, GPIO10 BCK, GPIO11 LRCK, GPIO12 ADC data 1/2, GPIO13 ADC data 3/4, GPIO14 DAC data (33 Ω), GPIO15 DAC un-mute, GPIO16 ADC interrupt, GPIO0/1 UART on test pads. R617/R618 = 100 kΩ pull I2S_BCK and I2S_LRCK low until the firmware has made the PCM1865 the clock master (blank flash, bootloader; review N4). BCK/LRCK are on pins that can also be outputs (firmware fallback of the architecture). Recovery: short TP601 (BOOT) to TP602 (GND) while plugging in.

## 9. Power and supervisor sheets [14, 18, 19, 20, 21]

**USB-C** J701: R703/R704 = 5.1 kΩ on CC1 and CC2, USBLC6-2SC6 on D+/D−/VBUS, ferrite FB701 (BLM18PG121, 2 A, 50 mΩ, Basic) + 4.7 µF: about 8 µF effective behind VBUS. Shell on CHASSIS; R701/R702 (0 Ω, 0805) and C701 join CHASSIS and GND at the rear edge.

**TPS2553** U704 in the analog branch only: RILIM = 82 k + 6.8 k = 88.8 kΩ → 262 / 299 / 342 mA; Q701 adds 82 k + 2.4 k in parallel (43.3 kΩ) → 543 / 604 / 672 mA. Port maximum on a default port 342 + 136 + 20 = 498 mA.

**Type-C current detection (S3).** CC1 and CC2 each go through 22 kΩ / 1 µF (22 ms; USB-PD traffic on CC averages to about 0.55 V and is ignored; the standard allows 60 ms) to one comparator of U804. Threshold 2.495 V × 20 / 76 = 0.657 V; tolerance: reference ±0.5 %, resistors ±1 %, offset ±5 mV, bias 250 nA × 22 kΩ = 5.5 mV → 0.634 … 0.680 V, inside the 0.61 … 0.70 V gap. Either comparator pulls CC_ADV_N low, Q805 releases ILIM_HI, which rises through 100 kΩ / 100 nF (10 ms). ILIM_HI is low by default (Q805 conducts whenever the pull-up is present), and the ILIM pin only sees the drain capacitance of Q701 behind 84 kΩ. The statement "follows within microseconds" of the architecture is replaced by "within about 30 ms".

**Boost** U705: 22 µH (SWPA4030S220MT, I_sat 1.3 A, 292 mΩ), SS14, 2 × 10 µF, feedback 2.2 k + 150 k (0.1 %) / 18 k (0.1 %) → 1.238 V × (1 + 152.2 / 18) = **11.71 V**. FREQ low = 650 kHz. Soft start 100 nF. Compensation per datasheet equation 9 for C_OUT = 490 µF: R = 110 · 4.45 · 11.7 · 490 µ / (22 µ · 0.2) → above the 120 kΩ ceiling → **100 kΩ**; C = 11.7 · 490 µ / (7.5 · 0.2 · 100 k) = 38 nF → **33 nF**. Peak inductor current at the high limiter threshold: 0.67 A + 0.1 A ripple = 0.77 A < 1.3 A (S4).
**Inverter:** C718 = 4.7 µF / 25 V flying capacitor on the switch node, D702/D703 = B5819W, 10 µF, ferrite, 10 µF + 470 µF. Simulated with capacitors at half their nominal value and the boost output at its minimum 11.60 V (`negative_rail.cir`): −11.28 V at 32.7 mA, −11.17 V at 110 mA, −10.99 V at 290 mA → output resistance 1.45 Ω (0.97 Ω above 110 mA), headroom over −10 V **1.28 V / 1.17 V / 0.99 V**, ripple 1.6 mV. 290 mA is the idle current plus the 2 × 128 mA peak that the budget allows on a 1.5 A / 3 A source with both channels in phase (review N7); 0.99 V is above the supervisor's worst-case mute threshold of 0.68 V, so the limiter and not the headroom comparator defines the available power.

**TPS7A39** U706: +10 V: 1.188 V × (1 + 88.8 k / 12 k) = 9.98 V; −10 V: −1.188 V × 84.4 k / 10 k = −10.03 V; 10 nF feed-forward; 2 × 10 µF per output. NR/SS = 1 µF → ramp 1.19 V × 1 µF / 5.1 µA = 0.23 s, both rails together (simulated tracking error 23 mV).

**3.3 V:** two LP5907-3.3, 1 µF in, 2.2 µF out.

**Supervisor** (all comparators LM393 on +5 V, outputs wired-AND on FAULT_BUS, pull-up 10 kΩ to +5V_HOLD):

| Comparator | Condition for "fault" (output low) | Values |
|---|---|---|
| U802A | VBUS < 4.18 V | 47 k / 20 k against VREF_H = 1.2475 V (2.495 V halved by R802/R803 = 10 k / 10 k, review N3: inside the comparator's common-mode range at any supply); 10 nF |
| U802B | headroom of the negative raw rail over −10 V < 0.59 V | two identical dividers 18 k / 150 k (0.1 %) from +3V3: HR_A to VRAW_N, HR_B to −10 V; R = 3 MΩ shifts HR_B by 63 mV = 0.59 V. Sensitivity 107 mV/V; tolerance: offset ±5 mV → ±47 mV, divider match ±25 mV, shift ±15 mV → 0.59 ± 0.06 V typical, ± 0.09 V worst |
| U803A | \|VRAW_N\| < 10.4 V (absolute, ratiometric to +3V3: 10.1 … 10.7 V) | HR_A against 12 k / 15 k from +3V3 |
| U704 FAULT | limiter in current limit for more than 7.5 ms | direct |
| U803B | timer: RAILS_EN high when C807 has recharged | R814 = 470 kΩ from +3V3, C807 = 1 µF, D801 to FAULT_BUS, threshold ST_REF = 1.83 V (ratiometric to +3V3 like the charging; in common-mode range, N3), 3 MΩ hysteresis → **0.32 s** after the last fault (0.33 s simulated) |

RAILS_EN → 10 kΩ / 470 nF → LDO_EN: the regulator switches off about 5 ms after a fault, i.e. after the mute.

**Mute lines (revised, review N2).** +5V_HOLD = +5V through D802 (B5819W) and R818 = 47 Ω into C809 = 470 µF: survives the collapse of VBUS (load 5 mA → 0.5 V in 50 ms); the 47 Ω limits the plug-in current of this capacitor to 0.1 A. D_PWR (C811 = 1 µF) is discharged through D803 by FAULT_BUS and is **charged from the regulated +10 V rail** through R819 = 2.2 MΩ, clamped to +5V_HOLD by D804. It drives the AO3401A Q801: gate low → MUTE_PWR_C = +4 V (muted); when D_PWR has risen to within the FET's threshold (0.5 … 1.3 V) of +5V_HOLD the FET opens and R820 = 47 kΩ pulls the line to −10 V (un-muted). Because the charging current comes from the +10 V rail, D_PWR cannot rise before the regulator is on, whatever the tolerances; the delay only has to cover the end of the ramp. D_MON (R821 = 220 kΩ from +5V_HOLD, C812 = 1 µF) drives Q803 for MUTE_MON_C. It is held low by Q802 (2N7002, gate on MUTE_PWR_C) as long as the power mute line is high, and by Q804 (phones plug). The monitor line therefore always releases after the power line, never before. (Revision 1 coupled D_MON to D_PWR with a diode; that let the 220 kΩ of D_MON charge D_PWR and made the monitor line lead by a diode drop.) MUTE_PWR_C acts on: OPA1622 enable, DAC XSMT, shunt transistors of Thru and DI (the DI shunt works behind 47 Ω: about −30 dB, enough for power-up and power-down), and Q802. MUTE_MON_C acts on: JFET gates and shunt transistors of Line L, Line R and Sub.

| Un-mute after the −10 V rail has reached 99 % (simulated) | MUTE_PWR_C | MUTE_MON_C |
|---|---|---|
| nominal parts, 4.5 V | 0.74 s | 1.11 s |
| earliest: AO3401A threshold 1.3 V, capacitors −20 %, slowest regulator ramp | 0.39 s | 0.62 s |
| latest: threshold 0.5 V, capacitors +20 %, fastest ramp, 5.25 V | 1.41 s | – |

**Simulated sequence** (`power_sequence.cir`, behavioural converter and regulator, the real supervisor; worst-case corner: 4.5 V source, 262 mA limiter, 78 % efficiency, maximum supply currents):

| Event | Result |
|---|---|
| Power-up | limiter charges the reservoirs (port current peaks at 471 mA including the digital side), RAILS_EN after 0.63 s, rails ramp together in 0.23 s (tracking error 24 mV), headphone amp enabled and Thru/DI un-muted 0.74 s after the rails have reached 99 %, monitors 1.11 s: sound about 1.6 s (phones) / 2.0 s (monitors) after plugging in; at most 2.5 s in the slowest corner |
| Idle | analog branch 224 mA of 262 mA (the 16 % margin of the budget) |
| Overload (0.25 A average per rail into the headphone amp) | converter input collapses to its lock-out, the headroom comparator fires, the mute line is high 0.1 ms later with both rails still at ±10.1 V; the regulator is switched off; the converter recovers unloaded; restart as at power-up; the cycle repeats every **1.35 s** while the overload lasts and normal operation returns by itself afterwards. Same behaviour with the 543 mA threshold (1.31 s, port maximum 750 mA) |
| Power-down | mute 0.13 ms after VBUS falls below 4.2 V; the −10 V rail leaves regulation 15 ms later |

A boost-EN pulse (option of the architecture) is **not needed**: the converter restarts by itself once the regulator is off. BOOST_EN is on a test pad.

**Finding of this simulation (new risk S-R1).** A boost converter behind a current limiter is unstable once the limiter is active: lower input voltage → more input current. In the worst-case corner the idle current (220–224 mA) is so close to the 262 mA minimum that a fast load step made the converter overshoot into the limiter at every start; with the first values (23 ms regulator ramp, 13 kΩ / 3.3 nF compensation) the unit never came up in simulation. The 0.23 s ramp and the overdamped compensation fix that in the model; the real loop of the TPS61085 is not modelled, so this must be measured on the first board with VBUS reduced to 4.5 V (test plan). If it hiccups at start: raise the limit (R706 6.8 kΩ → 0 Ω gives RILIM 82 kΩ: 284 / 323 / 368 mA, port maximum then 524 mA, 5 % over default power in the extreme corner) or lower the idle current.

## 10. Power budget (updated; `support/power_budget.py`) [18, 19, 20]

| Consumer (per ±rail) | Typical | Maximum 25 °C | Supplied by |
|---|---|---|---|
| 8 × OPA1678 | 16.0 mA | 20.0 mA | ±10 V |
| 4 × OPA1692 | 2.6 mA | 3.0 mA | ±10 V |
| TLV9304 (4 × 0.15 / 0.19 mA) | 0.6 mA | 0.8 mA | ±10 V |
| ADC clamp references (4.7 kΩ to each rail) (S2) | 1.55 mA | 1.6 mA | ±10 V |
| TPS7A39 ground current, feedback and supervisor dividers | 0.5 mA | 0.7 mA | ±10 V |
| **Regulator load** | **21.3 mA** | **26.1 mA** | rated 150 mA |
| OPA1622 | 5.2 mA | 6.6 mA | raw rails |
| **Per rail** | **26.4 mA** | **32.7 mA** | |
| Boost output 2 × 11.7 V × I | 0.62 W | 0.76 W | |
| Analog branch at the limiter (84 % / 78 %) | **148 mA** | **220 mA** | limiter 299 nominal / 262 minimum |
| Digital branch (RP2040, flash, PCM1865, PCM5102A) | 88 mA | 136 mA | LP5907 × 2 |
| +5 V loads: LEDs 4 / 8, six LM393 2.4 / 6, two CJ431 + dividers + pull-ups 4.5 / 6 | 11 mA | 20 mA | +5V |
| **Idle at the port** | **247 mA = 1.24 W** | **376 mA = 1.69 W** | |
| Highest possible port current, default port | | 342 + 136 + 20 = **498 mA** | ≤ 500 mA |
| Highest possible port current, 1.5 A / 3 A source | | 672 + 136 + 20 = 828 mA | ≥ 1500 mA offered |
| Margin of the analog branch at idle | 151 mA (50 %) | 42 mA (16 %) | |

- S2: the clamp references cost 1.55 mA per rail; replacing the TL064 by the TLV9304 saved 0.2 mA; the totals per rail are 26.4 / 32.7 mA against 26.1 / 32.6 mA in the architecture. The worst-case margin is unchanged at 42 mA. Both clamp references run from the ±10 V rails, not from +5 V; the +5 V line carries two CJ431 (meter, supervisor) and is now 20 mA at most.
- While muted, +5V_HOLD supplies up to 4.3 mA of base current (five shunt transistors); with headphones plugged in (monitors muted) it is 2.6 mA. Included in the +5 V maximum.
- Revision 2 added 75 µA (headphone enable divider) and 4 µA (un-mute timing) on +10 V and removed nothing: inside the 0.5 / 0.7 mA line "dividers"; totals unchanged.
- S6, efficiency: estimated from the parts chosen at 0.62 W output: rectifier 0.35 V of 11.7 V (1.5 % of the positive half), two Schottky drops in the inverter (0.6 V of 11.7 V on the negative half: 2.6 % of the total), inductor 292 mΩ × (0.15 A)² = 7 mW (1 %), switch conduction and switching ≈ 40 mW (6 %), controller 0.5 mW, ferrites and limiter (0.1 Ω) 5 mW → about **87 %**; the 84 % / 78 % of the budget are kept. A measurement on the first board is still required (risk A20 stays open); the datasheet curves stop at 6.8 µH and were not usable for 22 µH.
- [20]: idle draw ≥ 200 mA for any combination of parts; no keep-alive circuit.

## 11. Simulation results against the limits

Run all: `sim/run.sh`; table below produced by `sim/results_table.py` on 2026-11-18 with ngspice 45.2. Limits: `sim/limits.json`; the requirement behind each limit is in the header of its deck.

**Models.** No vendor SPICE models were used (TI's are behind a download page and encrypted for other simulators). `sim/models.inc` holds behavioural op-amp, comparator and shunt-reference models written from datasheet figures (gain-bandwidth, slew rate, noise, offset, output swing, output resistance, current limit), and transistor/diode models with typical parameters. Consequences: "thd" results show the absence of clipping, slew limiting, current limiting and of distortion from the passive and protection parts; they are not the amplifiers' own distortion (datasheet: OPA1678 0.0001 %, OPA1622 −119 dB). Stability results of the headphone amp and of the converter loop are plausibility checks, not proofs: both are bench items.

**Limits set or changed after a first result** (stated openly; none was moved to make a failing design pass without a design reason):
- `mute.cir` mute_jfet_db: −38 → −32 dB when the series resistor went from 10 k to 4.7 kΩ (100 Ω against 4.7 kΩ is −33.6 dB by definition); the requirement that counts, mute_total_db ≤ −70 dB, was not touched.
- `power_sequence.cir` mute_at_enable_v: 4 → 3 V. 4 V was arbitrary; 3 V is the level that still gives each shunt transistor 0.5 mA of base current. The result is 4.03 V.
- `power_sequence.cir` (revision 2): unmute_delay_s is now measured from the moment the −10 V rail reaches 99 % (was 95 %), with the same limits 0.3 … 2.5 s, which is stricter; new: unmute_mon_delay_s, the corner measurements unmute_early_s / unmute_mon_early_s ≥ 0.1 s and unmute_late_s ≤ 3 s, and the enable-pin measurements en_rails_low_v (three corners) ≤ 0.65 V and en_after_rails_s ≥ 0.1 s (review B1, N2). New in `lf_response.cir`: mix_leak_31hz_db ≤ −40 dB (N1); in `negative_rail.cir`: headroom_290ma_v ≥ 0.70 V (N7). No existing limit was relaxed in revision 2.
- `gain_stage.cir` headroom_min_gain_db ≥ 6 dB was added next to headroom_db ≥ 8 dB when the simulation showed that the 0 dB end stop clips 0.6 dB earlier (7.6 dB). The architecture's 9 dB is not met anywhere (8.2 dB) because the ADC full-scale level rose by 0.5 dB; see §2 and the risks.

**`sim/input_buffer.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| zin_100hz | 2.281e+06 | 2000000.0 |  | pass |
| zin_1khz | 1.282e+06 | 1000000.0 |  | pass |
| lf_10hz_db | -0.01313 | -0.5 |  | pass |
| lf_30hz_db | -0.002282 | -0.1 |  | pass |
| hf_20khz_db | -0.0009614 | -0.1 |  | pass |
| en_1khz | 4.892e-09 |  | 6e-09 | pass |
| ein_20_20k | 6.918e-07 |  | 1e-06 | pass |
| thd_17dbu_pct | 4.468e-05 |  | 0.1 | pass |
| vpk_17dbu | 7.745 | 7.7 |  | pass |

**`sim/gain_stage.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| gain_min_db | -0.0006152 | -0.5 | 1.0 | pass |
| gain_max_db | 40.22 | 39.0 | 41.5 | pass |
| pad_db | -9.942 | -11.0 | -9.0 | pass |
| lf_10hz_max_db | -0.1969 | -1.0 |  | pass |
| hf_20khz_max_db | -0.1359 | -0.5 |  | pass |
| ein_dbu | -118.2 |  | -116.0 | pass |
| headroom_db | 8.223 | 8.0 |  | pass |
| headroom_min_gain_db | 7.612 | 6.0 |  | pass |
| thd_fs_pct | 0.0007723 |  | 0.1 | pass |
| gain_open_wiper_db | 40.85 |  | 41.5 | pass |

**`sim/meter_detector.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| slap_capture_db | 0.02632 | -1.0 | 0.5 | pass |
| attack_ms | -0.02702 |  | 0.1 | pass |
| ledmin | 0.01169 |  | 0.5 | pass |
| clip_hold_s | 0.5382 | 0.4 | 1.2 | pass |
| release_s | 0.3008 | 0.2 | 0.5 | pass |
| static_err_db | 0.3257 | -0.5 | 0.5 | pass |
| idle_mv | 1.795 |  | 20.0 | pass |

**`sim/headphone_amp.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| gain_high_db | 12.1 | 11.7 | 12.7 | pass |
| gain_low_db | -5.971 | -6.8 | -4.8 | pass |
| v300_rms | 6.481 | 6.4 |  | pass |
| thd_300_pct | 3.269e-06 |  | 0.1 | pass |
| v32_rms | 1.723 | 1.7 |  | pass |
| thd_32_pct | 0.0001401 |  | 0.1 | pass |
| thd_32_30hz_pct | 4.433e-06 |  | 0.1 | pass |
| lf_30hz_db | 0 | -0.1 | 0.1 | pass |
| lf_10hz_db | 0 | -0.1 |  | pass |
| hf_20khz_db | -0.0014 | -0.2 |  | pass |
| peak_db | 0 |  | 3.0 | pass |
| overshoot_pct | 0 |  | 25.0 | pass |
| noise_low_uv | 2.916 |  | 3.0 | pass |

**`sim/lf_response.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| hp_10hz_db | -0.0288 | -1.0 |  | pass |
| line_10hz_db | -0.0288 | -1.0 |  | pass |
| sub_10hz_db | -0.02881 | -1.0 |  | pass |
| adc_10hz_db | -0.1087 | -1.0 |  | pass |
| hp_30hz_db | -0.00319 | -0.3 |  | pass |
| line_30hz_db | -0.00318 | -0.3 |  | pass |
| hp_10hz_maxgain_db | -0.2057 | -1.5 |  | pass |
| di_30hz_db | -0.02381 | -0.5 |  | pass |
| di_f3_hz | 2.286 |  | 5.0 | pass |
| di_level_db | -21.99 | -22.5 | -19.5 | pass |
| thru_10hz_db | -0.01658 | -0.5 |  | pass |
| thru_f3_10k_hz | 1.881 |  | 5.0 | pass |
| thru_gain_db | -0.01792 | -0.3 | 0.3 | pass |
| thru_hum_rej_db | -36.43 |  | -30.0 | pass |
| mix_leak_31hz_db | -42.03 |  | -40.0 | pass |

**`sim/dc_offset.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| hp_high_worst_mv | 16.89 |  | 20.0 | pass |
| hp_low_worst_mv | 0.1539 |  | 20.0 | pass |
| hp_high_worst_neg_mv | 15.74 |  | 20.0 | pass |
| hp_low_worst_neg_mv | 7.565 |  | 20.0 | pass |
| hp_high_typ_mv | 4.315 |  | 5.0 | pass |
| line_worst_mv | 3.941 |  | 10.0 | pass |
| sub_worst_mv | 2.257 |  | 10.0 | pass |
| volpot_worst_mv | 1.995 |  | 5.0 | pass |
| mixpot_worst_mv | 2.494e-05 |  | 5.0 | pass |
| gainpot_worst_mv | 4.519e-05 |  | 5.0 | pass |

**`sim/adc_clamp.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| thd_m1dbfs_pct | 0.0003725 |  | 0.0032 | pass |
| thd_0dbfs_pct | 0.00234 |  | 0.03 | pass |
| iclamp_0dbfs_ua | 0.3314 |  | 1.0 | pass |
| pin_max_27c | 4.876 |  | 5.0 | pass |
| pin_max_m10c | 4.866 |  | 5.0 | pass |
| pin_max_60c | 4.886 |  | 5.0 | pass |
| pin_max_hr | 4.929 |  | 5.0 | pass |
| pin_min_27c | -1.576 | -1.7 |  | pass |
| ipin_asym_ma | 0.4846 |  | 2.0 | pass |
| vclp_overshoot_mv | 1.32 |  | 100.0 | pass |
| vclp_ripple_mv | 2.985e-05 |  | 5.0 | pass |

**`sim/mute.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| thd_unmuted_1k_pct | 0.0004948 |  | 0.001 | pass |
| thd_unmuted_20k_pct | 0.006123 |  | 0.01 | pass |
| mute_jfet_db | -37.45 |  | -32.0 | pass |
| mute_total_db | -75.02 |  | -70.0 | pass |
| mute_time_ms | 10.37 |  | 50.0 | pass |
| unmute_time_ms | 0.6749 |  | 100.0 | pass |
| click_mute_mv | 0.3654 |  | 10.0 | pass |
| click_unmute_mv | 0.3401 |  | 10.0 | pass |

**`sim/negative_rail.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| headroom_idle_v | 1.278 | 1.0 |  | pass |
| headroom_110ma_v | 1.167 | 0.85 |  | pass |
| ripple_idle_mv | 1.591 |  | 20.0 | pass |
| headroom_290ma_v | 0.9911 | 0.7 |  | pass |

**`sim/power_sequence.cir`**

| Measurement | Result | Min | Max | |
|---|---|---|---|---|
| t_rails_s | 0.6283 | 0.2 | 1.5 | pass |
| track_err_v | 0.02414 |  | 0.6 | pass |
| mute_at_enable_v | 4.034 | 3.0 |  | pass |
| unmute_delay_s | 0.7377 | 0.3 | 2.5 | pass |
| idle_branch_ma | 224.3 |  | 262.0 | pass |
| n10_at_ovl_mute_v | -10.11 |  | -9.8 | pass |
| p10_at_ovl_mute_v | 10.11 | 9.8 |  | pass |
| ovl_period_s | 1.347 | 0.5 | 4.0 | pass |
| n10_after_ovl_v | -10.12 |  | -9.8 | pass |
| mute_after_ovl_v | -10.12 |  | -8.0 | pass |
| port_max_ma | 471.1 |  | 500.0 | pass |
| mute_lead_pd_ms | 14.84 | 1.0 |  | pass |
| t_mute_pd_ms | 0.126 |  | 1.0 | pass |
| n10_at_ovl_mute_hi_v | -10.11 |  | -9.8 | pass |
| p10_at_ovl_mute_hi_v | 10.11 | 9.8 |  | pass |
| ovl_period_hi_s | 1.314 | 0.5 | 4.0 | pass |
| n10_after_ovl_hi_v | -10.12 |  | -9.8 | pass |
| port_max_hi_ma | 750.1 |  | 900.0 | pass |
| unmute_mon_delay_s | 1.112 | 0.3 | 2.5 | pass |
| en_rails_low_v | 0.02399 |  | 0.65 | pass |
| en_after_rails_s | 0.7514 | 0.1 |  | pass |
| unmute_early_s | 0.3917 | 0.1 |  | pass |
| unmute_mon_early_s | 0.6173 | 0.1 |  | pass |
| en_rails_low_early_v | 0.02398 |  | 0.65 | pass |
| unmute_late_s | 1.411 |  | 3.0 | pass |
| en_rails_low_late_v | 0.02398 |  | 0.65 | pass |


All 113 limited measurements are inside their limits.

## 12. Review items S1–S8 (reviews/architecture.md §5)

| ID | Resolution |
|---|---|
| S1 | Clamp simulated with R_B/R_C and a worst-case model. Two transistors in parallel per direction, references re-designed (VCL ±2.77 V, three tracking junctions), 680 Ω after the capacitor. Pin ≤ 4.93 V in the worst corner (limit 5.0 V), 0.33 µA at 0 dBFS. CJ431 grade recorded: C3113, ±0.5 %. §8 |
| S2 | Real bias currents entered: 1.55 mA per rail for the clamp references (on ±10 V), two CJ431 on +5 V. Script updated; margin 42 mA unchanged, port maximum 498 mA. §10 |
| S3 | 22 ms RC filter per CC pin, series 22 kΩ, ILIM_HI low by default and RC-delayed, only a FET drain behind 84 kΩ on the ILIM pin. Wording corrected. Hysteresis was left out on purpose: the tolerance gap (0.61 … 0.70 V) has no room for it; the filter and the delay do the job. §9 |
| S4 | Headphone amp moved to the raw rails; the TPS7A39 carries 26 mA per rail and can no longer be pushed into its limit by the headphones. Figures corrected (§7) and the script changed. Inductor: 0.77 A peak of 1.3 A. OPA1622 ≈ 1 W in the abuse case → thermal hand-over P1 |
| S5 | Simulated at both thresholds: mute before the rails move, regulator off, unaided restart, 1.35 s cycle, clean return. §9 |
| S6 | Efficiency estimated at 87 % from the chosen parts; budget figures kept; bench measurement still required. Supply currents re-read from the datasheets. §10 |
| S7 | Stale sentence removed from `docs/02_architecture.md` §8.2 (row "USB-C sink") |
| S8 | PCM1865 routing and register list: §8 · pot tapers decoded from the Alps table, three part numbers changed: §1 · SK12D07VG4: right-angle type, lever parallel to the board (JLCPCB data "Mounting Type: Right Angle", actuator 2 mm) · LEDs: green NCD0603G1 (C84267), amber BL-HJC36G-AV (C165983), red KT-0603R, white KT-0603W (both Basic) · PCM5102A load: filter changed to 4.7 nF · "Standard PCBA only" flags cannot be read without a cart: stays with the JLCPCB phase · Neutrik nose insulation: bench check, unchanged |

## 13. Hand-over

### To the PCB phase

**Board sections.** The `Board` field of every symbol says `main` or `front`. Front board: all of sheets `meter` and `mix_monitor`, except J302, R301, R302, R303 and C301 on sheet `mix_monitor`, which are on the main board.

> **Superseded on 2026-11-18 by the PCB phase (decision D-081, section 17):** J301 / J302 are now two 24-pin 1.0 mm FFC connectors with a 50 mm jumper; pin n of J301 is pin n of J302. The header paragraph and table below describe the withdrawn 2 × 12 header and are kept only as history.

**Header J301 (front, right-angle pins, PZ254R-12-24P) / J302 (main, vertical socket, PM254V-12-24-H85, 8.5 mm high).** The nets on the two sides are different on purpose, so that DRC does not ask for copper between the boards. Rows are swapped in the schematic (`HEADER_SWAP_ROWS = True` in `design.py`), from this geometry: J301 at 0° on the front board seen from the panel side has its pins leaving towards +y (down), odd pins in the row next to the bend, i.e. closest to the board surface. J302 at 0° on the main board seen from above with the front edge at the bottom has its even row towards the rear, i.e. towards the front board. So J301 pin 1 enters J302 pin 2, pin 2 enters pin 1, and so on, with identical x order. **Verify this with the 3D models before routing.** If J302 has to be rotated by 180°, set the flag to False and mirror the placement instead; regenerate with `hardware/gen/erc.sh`.

| J301 pin (front net) | J302 pin (main net) | | J301 pin (front net) | J302 pin (main net) |
|---|---|---|---|---|
| 1 F_BUF | 2 BUF_OUT | | 2 GND | 1 GND |
| 3 F_PAD | 4 PAD_OUT | | 4 GND | 3 GND |
| 5 F_GAIN_W | 6 GAIN_INV | | 6 GND | 5 GND |
| 7 F_GAIN_B | 8 GAIN_B | | 8 F_BASS | 7 BASS |
| 9 GND | 10 GND | | 10 F_DAC_L | 9 DAC_L |
| 11 F_DAC_R | 12 DAC_R | | 12 GND | 11 GND |
| 13 F_MON_L | 14 MON_L | | 14 F_MON_R | 13 MON_R |
| 15 GND | 16 GND | | 16 F_VOL_L | 15 VOL_L |
| 17 F_VOL_R | 18 VOL_R | | 18 F_HPIN_L | 17 HPIN_L |
| 19 F_HPIN_R | 20 HPIN_R | | 20 GND | 19 GND |
| 21 +10V_F | 22 HDR_P10 | | 22 −10V_F | 21 HDR_N10 |
| 23 +5V_F | 24 HDR_P5 | | 24 F_CONN_K | 23 CONN_LED_K |

`GND` is the same net on both sections (the gate check wants one ground net on In1.Cu). The two ground planes are therefore one net without copper between them; DRC will report it as unconnected unless ground copper crosses one break-off bridge or the item is excluded with a documented reason. Decide and record it in the layout notes.

**Plane nets (In2.Cu):** main board `+5V`, `+3V3`, `+3V3A`, `+10V`, `-10V`; front board `+10V_F`, `-10V_F`, `+5V_F`. Local only (outer layers): `VBUS`, `+5V_SW`, `VBOOST`, `VRAW_P`, `VRAW_N`, `VPUMP_N`, `VHP_P`, `VHP_N`, `+5V_HOLD`, `+1V1`, `VCLP`, `VCLN`, `HDR_P10`, `HDR_N10`, `HDR_P5`.

**Differential pair:** `USB_DP` / `USB_DM` (J701 → U701 → R6xx 27 Ω → U605), 90 Ω.

**Critical nets and placement rules**

| Net / part | Rule |
|---|---|
| `IN_TIP`, `IN_A`, `IN_HIZ` | a few millimetres; guard ring on `BUF_OUT`; nothing digital within 15 mm; R101, R102, C101, C102, R103, Q101, Q102 at the jack and U101 |
| `GAIN_INV` (U101 pin 6 → J302 → RV301 wiper) | inverting node of the gain stage: short, between ground pins, C107 (47 pF) and R105 directly at U101; keep `BASS` and `GAIN_B` next to it, no other signal |
| `GAIN_C`, C108/C109 | return of the gain leg to the ground of U101, not near the converter |
| `CL1_N` … `CL5_N`, `VCLP`, `VCLN` | clamp transistors at the 1 kΩ resistors, close to U603; references U601/U602 with their 10 µF as local supplies, returns away from the Hi-Z input (P3) |
| U603 / U604 | on the analog/digital border; Y601 and its capacitors at pins 9/10; analog and digital decoupling returns define the star point |
| `BOOST_SW`, `PUMP_X` | smallest possible loop L701 – U705 – D701 – C(VBOOST) and C718 – D702 – D703; rear right, away from the bass jack; no copper pour under the nodes on other layers except the ground plane |
| `ILIM`, `ILIM_A`, `ILIM_B`, `ILIM_SW` | R705–R708 and Q701 at U704 pin 5 (P2) |
| `HR_A`, `HR_B` | the four 0.1 % resistors and C80x together at U802, away from the switch node |
| U401 | thermal pad is `VHP_N` (not ground): copper area on `VHP_N` with vias to a bottom-side island (P1); decoupling at the pins; headphone ground return (J401 S) joins the plane at the jack |
| `CHASSIS` | joins `GND` only at R701/R702/C701 at the rear edge; `THRU_SLV` must not touch chassis copper (P4) |
| LED currents | `+5V_F` and header pin 20 (ground) carry them; keep that return on the right-hand end of the front board |

**Footprints and heights**

| Part | Footprint | Height above board | Note |
|---|---|---|---|
| J101, J401 NMJ6HCD2 | `Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal` | 15.7 mm, axis 7.5 mm | panel hole Ø 11.4 mm |
| J501–J504 ACJS-MHOM | `bassface:Jack_6.35mm_Amphenol_ACJS-MHOM_Horizontal` | 12.7 mm, axis 6.5 mm | **own footprint**, drawn from Amphenol drawing 55010411-000-1 (EasyEDA has no data for C4991596): holes Ø 1.5 mm at 4.75 / 11.1 / 17.45 mm behind the panel face, rows 7.23 mm and −4.2 mm from the axis; origin = axis at the panel face. The drawing was read as a top view; check the row offsets against a real part or the STEP model before ordering |
| J505 NC3MAAH | `Connector_Audio:Jack_XLR_Neutrik_NC3MAAH_Horizontal` | 25 mm class | |
| J701 | `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` | 3.3 mm | |
| RV301 | `Potentiometer_THT:Potentiometer_Alps_RK09L_Single_Vertical` | body 6.5 mm, shaft 20 mm | pin 1 = CCW end; check the pad order against `bassface_ee:RES-ADJ-TH_RK09L1140A65` (same body) |
| RV302, RV303 | `Potentiometer_THT:Potentiometer_Alps_RK09L_Double_Vertical` | body ≈ 9 mm, shaft 20 mm | gang A pins 1–3, gang B pins 4–6 |
| SW301 / SW302 | `bassface_ee:SW-TH_2MS1T1B1M2QES-5` / `…2MD1T1B1M2QES-5` | lever | common = centre pin (2, 5); SW302 is populated with 2MD3T1B1M2QES-5 (C908283, on-off-on), which has the same terminals |
| SW501 | `bassface_ee:SW-TH_SK12D07VG4` | 4.4 mm, lever sideways | pads 4/5 are the frame: no net |
| J301 / J302 | `bassface_ee:HDR-TH_24P-P2.54-H-M-R2-C12-S2.54` / `…V-F-R2-C12-S2.54-2` | 8.5 mm (socket) | |
| C108, C109, C7xx, C8xx 470 µF/25 V; C5xx 100 µF/63 V | `Capacitor_SMD:CP_Elec_10x10.5` | 10.5 mm | tallest SMD parts |
| L701 | `bassface_ee:IND-SMD_L4.0-W4.0_SLW4010S` | 3 mm | |
| U101, U301, U302, U501 | `Package_SO:VSSOP-8_3x3mm_P0.65mm` | | OPA1678IDGKR |
| U706 | `Package_SON:Texas_DSC0010J_ThermalVias` | | pad = GND |

Reference designators in this document were read from the generated schematic; where a group is written "C7xx", take the exact numbers from the sheet.

### To the firmware phase
- I²S: RP2040 is slave. BCK GPIO10, LRCK GPIO11 (both from the ADC, 3.072 MHz / 48 kHz), ADC DOUT (channels 1/2) GPIO12, ADC DOUT2 (channels 3/4) GPIO13, DAC DIN GPIO14.
- I²C0: SDA GPIO4, SCL GPIO5, 2.2 kΩ pull-ups, PCM1865 at 0x4A. Register plan: §8. ADC interrupt on GPIO16 (optional).
- GPIO15 = DAC un-mute (drive high only while a playback stream runs; the hardware forces mute during power faults regardless).
- Capture channel 1 is differential: full scale 2.453 V RMS on BASS; channels 2–4 single-ended with the same full scale. USB level reference: 0 dBFS = +10.0 dBu.
- UART0 on test pads TX/RX (GPIO0/1), SWD on SWCLK/SWDIO pads, RUN pad, BOOT pad next to a GND pad. 12 MHz crystal, W25Q16JV (2 MB) flash. bMaxPower 500 mA.
- Nothing in the analog path, the meter, the mute logic or the Type-C detection is controlled by firmware.

### To the enclosure phase
- Panel parts and holes: front J101, J401 (Ø 11.4 mm), SW301, SW302 (10-48 UNS bushing, Ø 5.2 mm), RV301–RV303 (M9 × 0.75 bushing, flat 6 mm shaft, 20 mm long: all three are the same RK09L family now), six light pipes over D2xx (five meter LEDs) and the white connected LED; rear J501 Line L, J502 Line R, J503 Sub, J504 Thru (Ø 10 mm; **Thru insulated**), J505 XLR, J701 USB-C, SW501 lift (slot).
- Knob direction: clockwise = more gain / towards USB / louder, provided pin 1 of the Alps footprints is the CCW end (PCB phase checks).
- Toggle positions: PAD lever towards SW301 pin 3 closes pins 2–1 (0 dB) on this switch family (lever moves away from the closed contact); PHONES High = SW302 pins 2–1 / 5–4 closed. Label after the PCB orientation is fixed.
- Sound after about 1.6 s (phones) / 2.0 s (monitors) from plugging in; no power LED.
- **PHONES switch has three positions** (on-off-on part): the end position that closes pins 2–1 / 5–4 is High, the centre and the other end are both Low. Label the panel accordingly (for example "HI" at one end and "LO" spanning centre and the other end), after the lever direction is confirmed (E1).
- If the on-on type 2MD1T1B1M2QES-5 (C908282) is in stock again at order time it can be fitted instead (same footprint, two positions).

### To the JLCPCB phase
- Stock on 2026-11-18 (re-read after the review): TPS7A3901 30, ACJS-MHOM 68, TLV9304 173, OPA1622 192, SW302 2MD3T1B1M2QES-5 210, PCM1865 715, PCM5102A 8 646, OPA1678IDGKR 7 136. The on-on toggle C908282 is down to 5 and is no longer the planned part (review N6). Re-check all; alternative for U201: TL064CDT (C6959).
- 38 Extended part types (the architecture expected about 30); the five Preferred Extended resistor values carry no feeder fee. Parts cost of the BOM at single-board prices: 61.1 USD.
- 0.1 % resistors: 150 kΩ (C326734) × 3 and 18 kΩ (C309650) × 3.
- Test pads (TPxxx) are copper only: not in BOM or CPL.

### Hand-over items of the schematic review (reviews/schematic.md §9), for the later phases

| ID | Phase | Item |
|---|---|---|
| P1 | pcb | Verify the J301/J302 row swap with the 3D models before routing (a wrong mapping swaps +10 V and −10 V on the front board). S-R5 |
| P2 | pcb | Verify the own ACJS-MHOM footprint against the Amphenol STEP model or drawing (view direction, six pins). S-R4 |
| P3 | pcb | Pin 1 = CCW on the Alps footprints; pad order of RV301 against the EasyEDA footprint. S-R9 |
| P4 | pcb | U401 pad is `VHP_N`, not ground: copper island with vias; TPS2553 ILIM parts at the pin; clamp references as local supplies; `THRU_SLV` clear of chassis copper |
| P5 | pcb | `GAIN_INV` crosses the header: shortest route, ground pins on both sides, C107 and R105 at U101 |
| P6 | pcb | LED return current (up to 6 mA, switching with the meter) shares the header ground pins with the Volume pot reference: all eight ground pins to the planes on both boards with short vias, LED supply and return at the far end from pins 13–19; expect ≤ 20 µV |
| P7 | pcb | `GND` on two board sections (S-R8): decide and document |
| F1 | firmware | PCM1865 register plan of §8 (crystal, master, DOUT2 on GPIO0, channel 1 differential, PGA 0 dB); confirm bit values against the datasheet |
| F2 | firmware | GPIO10/11 are inputs (I²S slave) until the ADC is master (100 kΩ pull-downs fitted); GPIO15 high only while a playback stream runs; 0 dBFS = +10.0 dBu |
| F3 | firmware | Configure the ADC without waiting for USB enumeration (standalone use with a charger) |
| J1 | jlcpcb | Stock: SW302 (now C908283, 210), TPS7A3901, ACJS-MHOM, TLV9304, OPA1622: re-check |
| J2 | jlcpcb | Extended count: try Basic green/amber LEDs and a Basic zener; include 38 (or fewer) feeder fees in the cost estimate |
| J3 | jlcpcb | "Standard PCBA only" flags; through-hole parts on the top side; the front board as part of the same panel |
| E1 | enclosure | Six light pipes (five meter LEDs + connected LED); toggle labels only after the lever direction is confirmed; the phones switch has three positions (C908283) |
| E2 | enclosure | Thru jack insulated; Line L / R / Sub and XLR shell bond the rear panel |
| D1 | docs | Headphone power table of §7 (three columns) into the test plan |
| D2 | docs | First bring-up tests: 4.5 V through 0.15 Ω, watch TP801 / TP802 (S-R1); power-up pop at the headphone jack with a scope (B1); un-mute timing of both mute lines; plug-in pop with an active bass (N5); behaviour at the temperature extremes of a desk (N3) |
| D3 | docs | One signal-flow figure per schematic sheet (N8); tell the user about the gain law, the start time (1.6 … 2.5 s) and the mute-and-restart behaviour on overload |
| – | orchestrator | Commit `sim/limits.json` together with the decks so that later changes are traceable; `.claude/settings.local.json` is untracked and `hardware/gen/__pycache__` deletions are staged: check before `git add -A`. The stray file `sim/3)` has been deleted |

## 14. ERC

`kicad-cli sch erc --format json --severity-error --exit-code-violations -o out/erc.json hardware/bass-interface.kicad_sch`: 0 violations. With `--severity-all` (errors, warnings and exclusions): also **0**. No warning is ignored or excluded.
Points that ERC cannot see and that were handled by hand: unused pins carry no-connect flags (jack normals, PCM1865 inputs 2/27/28, RP2040 GPIOs, SBU pins, unused switch throws); the title block of every sheet carries title "bass-(inter)face – …", revision "prototype v1", date 2026-11-12 (design date, A40) and a comment line "values last changed 2026-11-18"; PWR_FLAG symbols mark the nets that are powered through passive parts (VBUS, +5V, GND, CHASSIS, VRAW_P, VRAW_N, VHP_P, VHP_N, +10V_F, −10V_F, +5V_F); the project library tables list the official KiCad libraries by `${KICAD10_SYMBOL_DIR}` / `${KICAD10_FOOTPRINT_DIR}` so that the check also runs on a machine without a global KiCad configuration.

## 15. Open points and things that were not verified

- No stage was verified with a vendor SPICE model or on hardware; §11 states what the behavioural models can and cannot show.
- Start-up at the worst-case corner (S-R1, §9) and the stability of the boost loop with 22 µH and 490 µF are bench items.
- The ACJS-MHOM footprint and the header mating were derived from drawings and footprint geometry, not from parts.
- Pin 1 = CCW for the Alps footprints and the lever/contact relation of the toggles are assumptions until the PCB phase checks the 3D models.
- PCM1865 register values are a plan; the firmware phase confirms them.
- "Standard PCBA only" flags of the chosen parts are unknown.


## 16. Revision 2 (2026-11-18): what changed after review attempt 1

| Finding | Change | Evidence |
|---|---|---|
| **B1** OPA1622 enabled while its supplies ramp | EN divider R413/R414 = 100 kΩ / 33 kΩ + C409 = 100 nF from the regulated **+10 V** rail instead of 10 kΩ to +3V3; Q401 stays as the mute override. D-075 | `power_sequence.cir`: EN ≤ 0.024 V whenever the raw rails are below 20 V, three corners (limit 0.65 V); EN high 0.75 s after the rails are complete. §7 |
| N1 bass leak at the Mix end stops at low frequency | C304/C305/C306 22 µF / 10 µF → **100 µF** (Basic, 1206). D-076 | `lf_response.cir` mix_leak_31hz_db = −42.0 dB with −20 % capacitors (limit −40 dB). §5 |
| N2 un-mute timing against tolerances; monitor line not simulated and leading | D_PWR charged from +10 V through 2.2 MΩ and clamped to +5V_HOLD; D_MON discharged by Q802 from MUTE_PWR_C instead of the coupling diode. D-077 | both lines and the threshold / capacitor / ramp corners are in the deck: earliest 0.39 s / 0.62 s after the rails, latest 1.41 s. §9 |
| N3 LM393 common-mode range with 2.495 V on an input | U802A against 1.2475 V (VBUS divider 47 k / 20 k), U803B against ST_REF 1.83 V (timer 470 kΩ), U205B against the 2.02 V ladder tap (clip hold 0.52 s). D-078 | all comparator inputs ≤ 2.02 V on at least one side; `meter_detector.cir`, `power_sequence.cir` |
| N4 floating I²S clocks without firmware | R617/R618 = 100 kΩ to ground | netlist |
| N5 no DC path on the jack side of C102 | R101 = 10 MΩ tip to ground; R103 2.2 MΩ → 3 MΩ so that Zin stays above 2 MΩ (2.28 MΩ simulated). D-079 | `input_buffer.cir` |
| N6 phones toggle stock | SW302 is now C908283 (on-off-on, 210 in stock); three-position behaviour documented for panel and user. D-080, A42 | `hardware/bom_schematic.csv` |
| N7 negative rail at 290 mA | case added | headroom 0.99 V (limit 0.70 V) |
| N8 overlapping texts | text placement in `kisch.py` reworked (references beside transistors, above the labels of ICs with top pins, values of passives moved clear of the rail names); net labels 1.0 mm. The sheets remain label-connected: signal-flow figures are item D3 for the docs phase | PDF export looked at |
| N9 text errors | sheet note Q103; notes: 471 mA, cycle time, stock figures; title blocks carry "values last changed 2026-11-18" | – |
| N10 DI shunt depth | wording: about −30 dB behind 47 Ω | §9, sheet note |
| stale comment in `headphone_amp.cir` | corrected (4.7 kΩ) | – |


## 17. Revision 3 (2026-11-18, PCB phase): board-to-board connection changed to an FFC

The PCB phase checked the header of section 13 against the 3D models (hand-over item P1) and found that it cannot be built: a right-angle 2 × 12 header on the panel side of the front board, plugged into an 8.5 mm socket on the main board, puts its solder rows 24 … 26 mm above the tray floor, exactly at the height of the three pots, and it is 30.5 mm long while the widest gap between two pot bodies is 14 mm. Details and the alternatives that were examined: `docs/05_layout_notes.md` section 6, decision D-081.

Change in `hardware/gen/design.py` and `parts.py` (schematic regenerated, ERC 0 violations, `verify_netlist.py` 0 mismatches, all 149 schematic checks still pass):

- J301 (front board) and J302 (main board): **JUSHUO AFA07-S24FCA-00** (LCSC C262726, 1.0 mm pitch, 24 pins, bottom contact, drawer lock, 6 092 in stock on 2026-11-18, Extended), footprint `bassface_ee:FPC-SMD_P1.00-24P_LCS-XJ-H2.5` from easyeda2kicad. One part type instead of two (one feeder fee less).
- Cable (not assembled by JLCPCB, listed for the enclosure / assembly phases): 24-pin 1.0 mm FFC, **50 mm, type B (contacts on opposite faces)**, for example LCSC C42434354.
- No other component and no net changed. Only the pin assignment of the two connectors is new, **pin n to pin n**:

| Pin | Front net | Main net | | Pin | Front net | Main net |
|---|---|---|---|---|---|---|
| 1 | +5V_F | HDR_P5 | | 13 | F_MON_R | MON_R |
| 2 | GND | GND | | 14 | F_MON_L | MON_L |
| 3 | F_CONN_K | CONN_LED_K | | 15 | GND | GND |
| 4 | −10V_F | HDR_N10 | | 16 | F_DAC_R | DAC_R |
| 5 | GND | GND | | 17 | F_DAC_L | DAC_L |
| 6 | +10V_F | HDR_P10 | | 18 | GND | GND |
| 7 | GND | GND | | 19 | F_BUF | BUF_OUT |
| 8 | F_HPIN_R | HPIN_R | | 20 | F_PAD | PAD_OUT |
| 9 | F_HPIN_L | HPIN_L | | 21 | GND | GND |
| 10 | F_VOL_L | VOL_L | | 22 | F_BASS | BASS |
| 11 | F_VOL_R | VOL_R | | 23 | F_GAIN_W | GAIN_INV |
| 12 | GND | GND | | 24 | F_GAIN_B | GAIN_B |

Order: supplies and the LED line at one end; playback, monitor and volume lines in the middle; the pre-gain bass lines (PAD, gain-pot wiper) at the other end, separated from every playback line by ground conductors, so that playback cannot leak into the bass recording at up to +40 dB of gain. The wiper conductor (inverting node) lies between BASS and the grounded gain leg, which are parts of the same feedback network.

### Addendum 2026-11-20 (PCB phase, attempt 2)

- FFC parts re-checked with `support/jlc_parts.py`: connector C262726 6 092 in stock (Extended, 0.161 USD); cable C42434354 "FFC-1.0-24P-50mm-B" 200 in stock (0.103 USD). The cable is a loose part: order it with the boards, it is not placed by JLCPCB (assembly guide).
- The schematic was not changed in PCB attempt 2. Hand-over to the JLCPCB phase: both sides carry parts (Standard PCBA, decision D-122); the enclosure is 100 mm deep (D-123).
