# bass-(inter)face · prototype v1 — Assumptions

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | 00 – Assumptions (SPEC deliverable 1) |
| Phase / date | architecture · 2026-11-12 · revision 3 (after review attempts 1 and 2) |

Everything in `SPEC.md` that is ambiguous, contradictory, unrealistic or overcomplicated is listed here with the
assumption made and the reason. Nothing was asked back. Numbers in brackets are SPEC requirement numbers;
"Phil." means the design philosophy section. Each item that is a design decision also has an entry in `DECISIONS.md`.

Items marked **DEVIATION** do not deliver the SPEC text literally. They are the ones to read first.

## 1. Deviations from the SPEC text

### A01 — USB audio runs at 48 kHz / 24-bit only; 96 kHz is not offered  [15] — DEVIATION (of a "preferred", not of a "minimum")
- **SPEC:** UAC2, 24-bit, "48 kHz minimum, up to 96 kHz preferred".
- **Assumption:** The device is a USB *full-speed* UAC2 device with one fixed sample rate: 48 kHz, 24-bit, 4 channels in, 2 channels out.
- **Why:** 96 kHz with 4-in/2-out at 24-bit needs 1 164 + 582 bytes per millisecond, which does not fit a full-speed frame
  (one isochronous packet is limited to 1 023 bytes). It needs USB high-speed, and every high-speed option fails another
  part of the SPEC or philosophy: XMOS (the standard answer) needs a vendor toolchain behind a login, which this run may not use;
  an STM32 + ULPI PHY adds about 0.4 W (the power budget in [19] has no room for it), two more ICs, and loses the ROM
  bootloader on the audio port; the cheap integrated-PHY MCUs have unproven UAC2 stacks. A full-speed RP2040 with TinyUSB is the
  most widely proven open UAC2 implementation, costs about 1 USD, draws about 30 mA and has an unbrickable ROM bootloader.
- **Cost of the deviation:** none that is audible for a bass interface (the 20 kHz bandwidth of 48 kHz is ten times the
  highest bass harmonic that matters). Projects running at 96 kHz will have the OS resample.
- **Upgrade path:** v2 could swap the USB bridge for a high-speed part; the converters chosen (PCM1865, PCM5102A) already support 96/192 kHz.

### A02 — "DFU" is implemented as DFU-runtime detach into the RP2040 ROM USB bootloader  [17] — DEVIATION in protocol, not in function
- **SPEC:** "Firmware updates over USB (DFU) without opening the case".
- **Assumption:** The firmware exposes a standard DFU *runtime* interface. `DFU_DETACH` (e.g. `dfu-util -e`) or the SDK's
  reset interface (`picotool reboot -u -f`) reboots the chip into its mask-ROM bootloader; the new image is then written as a UF2 file
  (drag-and-drop mass storage, or `picotool load`). The download itself is therefore not the DFU class protocol.
- **Why:** The ROM bootloader cannot be erased or broken by a bad update. A self-written DFU-mode bootloader in flash would
  follow the letter of [17] but could brick the device, and it is more firmware for no user benefit.
- **Limit:** if a firmware is so broken that it no longer enumerates, the case must be opened once to bridge the two
  `BOOT` pads on the PCB while plugging in USB. The analog path keeps working regardless [6].

### A03 — Line, subwoofer and DI outputs are impedance-balanced, not driven on both legs  [10, 11, 12]
- **SPEC:** "Balanced L/R line outputs", "subwoofer output (TRS, balanced)", "XLR DI output (balanced)".
- **Assumption:** Each of these outputs drives the hot leg from an op-amp through a build-out resistor; the cold leg is
  tied to ground through an identical impedance. This is a balanced output in the sense of IEC 60268-3 / AES48: balance is
  defined by equal impedances of the two legs, not by symmetrical voltages. The receiver's common-mode rejection is the same as with a
  cross-driven output.
- **Why it is the better alternative (the symmetric driver is overcomplicated here):**
  1. A desk user will sooner or later plug a TS cable into a TRS output. A symmetric driver then works into a short on the
     cold leg (distortion, heat, supply current); an impedance-balanced output is unaffected.
  2. Half the op-amps and half the mute transistors on the outputs: lower idle power, which is the scarce resource [19].
  3. No level penalty: the hot driver has +6 dB gain, so the maximum output is the same +14.7 dBu a symmetric unity-gain driver would give.
- **Trade-off:** the signal voltages on the cable are not symmetrical, so there is no cancellation of radiated crosstalk
  from the cable. Irrelevant at these lengths and levels.

### A04 — One ground net, partitioned by placement, instead of separate AGND/DGND nets  [21 vs 24 and CLAUDE.md]
- **Contradiction:** [21] asks for "AGND/DGND, star point"; [24] and the project rules ask for one uninterrupted ground plane with a single net (the PCB check enforces "one single ground net").
- **Assumption:** There is one net `GND` and one solid plane. "Analog" and "digital" ground are zones of that plane defined by
  placement: USB, boost converter and MCU sit at the rear-right; the Hi-Z input and all analog stages sit at the left and front; the
  converters sit on the border and form the star point. No digital or switching return current has a reason to cross the analog zone.
  `CHASSIS` is a separate net, bonded to `GND` at exactly one point next to the USB-C connector.
- **Why:** A split ground with a single bridge is the classic way to build a slot antenna and to force return currents on detours.
  A solid plane with disciplined placement is the lower-noise solution for a mixed-signal board of this size, and it is what the stack-up rule demands.

### A05 — Two boards (main board and front control board) built as one PCB design with a break-off bridge  [26, 27, file contract]
- **Contradiction:** The front panel puts a toggle switch *above* each front jack and pots at mid height, on a 40 mm high panel. A single
  horizontal board cannot carry parts at two heights on one side. The file contract assumes one board file.
- **Assumption:** The electronics are one KiCad PCB with two sections joined by mouse-bite bridges: the **main board** (horizontal: all
  jacks, USB, power, converters, most analog) and a small **front board** (vertical, behind the front panel: three pots, two toggles,
  six LEDs, mix and volume buffers, meter). JLCPCB builds and assembles it as one board; the user snaps the two apart and plugs them together
  with a 2×12 header that JLCPCB has already soldered. No soldering by the user.
- **Why:** One design means one order, one stencil, one set-up fee, and it keeps all parts on the top side (Economic PCBA).
  Panel-mounted switches with hand-soldered wires would violate "every component is assembled by JLCPCB" [26].
- **Risk:** JLCPCB may classify the file as "multiple designs" and add a surcharge (a few USD). Recorded for the JLCPCB phase.

### A06 — Rear jacks are a narrower type than the front jacks  [22, 23, Phil. "Compact"]
- **Problem:** Four Neutrik NMJ6HCD2 (18.2 mm wide), an XLR (25.3 mm), USB-C and the ground-lift switch need about 131 mm. The upper limit is 120 mm.
- **Assumption:** The two front jacks (bass input, headphones) are Neutrik NMJ6HCD2. The four rear jacks (Line L, Line R, Sub, Thru) are
  Amphenol ACJS-MHOM (15.75 mm wide, metal nut), on a 16.25 mm pitch. With that the rear panel fills 114 mm of the 114 mm available: **the rear
  panel is what limits the width.**
- **Consequence:** very fat plug bodies (> 16 mm) cannot sit next to each other on the rear. Normal Neutrik/Rean plugs (15–16 mm) fit.

## 2. Interpretations of ambiguous requirements

### A07 — "High-retention" bass jack  [22]
Interpreted as a jack with full-size nickel-silver spring contacts and a nut-mounted nose (Neutrik NMJ6HCD2, retention by the tip
spring, anchored to the 3 mm front panel and by six solder pins). A latching jack (Neutrik locking type with a release tab) was rejected:
the red release tab is effectively a button on a panel that must have none, it needs a 24 mm cut-out, and a cable that is stepped on should
pull out before it pulls the box off the desk.

### A08 — The −10 dB pad sits after the Hi-Z buffer, not at the jack  [1]
The input buffer runs on ±10 V and accepts ±8 V peak (+17 dBu), more than any active bass delivers, so nothing needs protecting *before* it.
The pad is therefore a low-impedance attenuator between buffer and gain stage. This keeps the input impedance at 2.2 MΩ in both
positions, adds no thermal noise at the high-impedance node, and keeps the switch wiring off the most sensitive node. Effect for the user:
gain range 0…+40 dB without pad, −10…+30 dB with pad. The Thru and DI outputs are taken before the pad (the amp and the stage
box get the unaltered instrument signal).

### A09 — Input impedance 2.2 MΩ  [1]
"≥ 1 MΩ, ideally higher". 2.2 MΩ ∥ ≈ 100 pF. Higher values (10 MΩ) only help piezo pickups, and make an open, unplugged cable noisier.

### A10 — Four capture channels instead of three  [16]
- **SPEC:** bass (dry, mono) + stereo loopback = 3 channels.
- **Assumption:** 4 channels: **1 = bass, post-gain (the recording channel, driven differentially for the ADC's best performance) · 2 = bass, pre-gain at fixed 0 dB ("safety" track) · 3/4 = loopback L/R** of the analog monitor bus.
- **Why:** The ADC is a 4-channel part, and a 4-channel device is the layout every OS and DAW handles without surprises (two stereo
  pairs); an odd 3-channel device is a known source of trouble in Windows shared mode. The fourth channel costs four passive
  parts and gives a track that is independent of the Gain knob and the pad: it clips only when the instrument itself exceeds +9.5 dBu (2.3 V RMS) at the jack, which is 7.5 dB below what the input stage accepts, so a very hot active bass can still clip it. It is invisible to the user (no control, no label). No digital mixing takes place.

### A11 — Standalone mode and the DAC  [6, 7]
Without a host the DAC is held in soft-mute by a pull-down on its XSMT pin; the firmware releases it only while a playback stream is running.
The analog path does not pass through the MCU or the converters at any point, so it works with a charger, a power bank, an
un-enumerated port or an erased flash.

### A12 — Mix knob law  [Front panel, 16]
Linear cross-fade on a dual-gang linear pot: full left = bass only, full right = computer playback (bass 46 dB down, not infinitely: the DAC's 47 Ω output filter resistance and the pot's end resistance set the residual), centre = both at −6 dB.
This is a passive pot followed by a buffer per channel: no summing stage, no clipping risk when both sources are at full scale.

### A13 — Level plan and what "clip" means  [3, 4]
ADC full scale corresponds to 2.31 V RMS (+9.5 dBu) on the internal monitor bus (2.1 V RMS at the pin behind a 1 kΩ protection resistor); DAC full scale is 2.1 V RMS. The analog stages run on ±10 V and clip above 6.4 V RMS,
so the analog monitor path has about 9 dB more headroom than the ADC. The red LED therefore warns of **ADC** clipping
(threshold −2 dBFS, held about 0.7 s); when it flashes, the monitor signal is still clean. Meter thresholds: −36, −24, −12 dBFS (green),
−6 dBFS (amber), −2 dBFS (red). Detector attack < 0.1 ms, release about 0.3 s.

### A14 — Headphone gain switch values and "loud"  [8]
High = +12 dB, Low = −6 dB (18 dB step). With ±10 V rails a typical unit on a default-power port delivers 6.4 V RMS into 300 Ω (135 mW), 74 mW into 80 Ω and 29 mW into 32 Ω per channel, continuous sine on both channels.
At the worst-case corner of the power budget (4.5 V at the connector, all parts at maximum supply current, limiter at its minimum) the guaranteed continuous figures are 15 / 3.9 / 1.6 mW, with music peaks about 16 times higher.
On a source that advertises 1.5 A or 3 A over the CC pins the guaranteed figures are 135 / ≈ 225 / ≈ 90 mW (A15).
Power into headphones is bounded by the USB power budget, not by the amplifier, see A15 and `02_architecture.md` §6 and §8.3.

### A15 — "Stay within default USB power"  [19]
"Default USB power" is taken as 5 V / 500 mA (USB 2.0 device behind 5.1 kΩ Rd resistors; no USB-PD). Every function works within it; nothing relies on a stronger source. The budget is calculated at typical and at worst-case values (`02_architecture.md` §8.3): idle is ≈ 240 mA typical and ≤ 374 mA worst case.
The limit is enforced in hardware: the analog supply branch runs through a TPS2553 current-limit switch whose threshold is 262 / 299 / 342 mA (minimum / nominal / maximum,
tolerance and resistor included), the digital branch needs at most 136 mA and the LEDs, comparators and references at most 18 mA, so a default-power port can never see more than 496 mA.
The limiter is a fault protection: at idle it is not reached even at the worst-case corner. If the average headphone power exceeds the budget (32 Ω headphones, full volume, sine wave),
the boost converter cannot be "soft": it is a constant-power load and its input collapses. This case is therefore handled explicitly: a comparator on the headroom of the negative raw rail mutes all outputs
before the regulators leave regulation and then switches the ±10 V regulator off, so the converter restarts unloaded and the unit comes back through its normal power-up sequence about a second later. USB and the digital side are never disturbed.
With music at any sane listening level this point is not reached.

**Proposed and adopted solution for more headphone power** (the SPEC asks for one where default power is not enough): the unit reads the Type-C current advertisement on the CC pins with two analog comparators.
If the source offers 1.5 A or 3 A, the limiter threshold is raised from 262 / 299 / 342 mA to 543 / 604 / 672 mA (port maximum 826 mA); on any legacy or default-power port nothing changes.
No USB-PD, no firmware, nothing for the user to set (`02_architecture.md` §8.2).

### A16 — Power-bank keep-alive  [20]
Idle draw is about 240 mA at 5 V (1.2 W) and not below about 200 mA for any combination of parts. Common power banks switch off below 50–100 mA. No keep-alive load or pulse circuit is needed, and none is fitted.

### A17 — "Synchronised or filtered" switching regulators  [21]
There is exactly one switching regulator (a 650 kHz fixed-frequency boost converter that also feeds the negative rail through a charge
pump on its switch node). With a single switching frequency there is nothing to synchronise and no beat product can exist. Its ripple is
removed by an LC filter and a tracking dual LDO; all 3.3 V rails are linear. The converters' internal charge pumps and PLLs run far above the audio band.

### A18 — USB isolation  [21]
Assessed and **not fitted** in v1 (details in `02_architecture.md` §9). The realistic hum loops are handled where they occur:
impedance-balanced line and sub outputs, ground-lift on the DI, a ground-compensated Thru output on a jack that is insulated from the panel, a filtered and re-regulated supply.
Because the device is full-speed, an isolator (ADuM3160 class) plus a 2 W isolated DC/DC could be added in a later version without changing the audio design.

### A19 — Pop suppression when plugging the bass  [14]
Handled passively: the tip-normal contact of the input jack shorts the amplifier input to ground while nothing is plugged in, the
input node has no DC on it (film coupling capacitor on the amplifier side, pA bias current), and the sleeve makes contact before the tip.
No electronic mute is placed in the instrument path: it would add series resistance (noise) or a non-linear capacitance at the Hi-Z
node for a benefit that the shorting contact already delivers. The "instrument connected" LED uses the sleeve-normal contact.

### A20 — Subwoofer output level  [11]
Mono sum L+R of the monitor signal after the volume control, scaled so that a centred signal (the bass) leaves the Sub jack at the same level as on each line output.

### A21 — DI output level and ground lift  [12]
"Mic level": the buffered instrument signal attenuated by 20 dB, source impedance 150 Ω per leg, DC-blocked and clamped so that +48 V phantom power from a mixer does no harm.
The switch disconnects XLR pin 1 from the unit's chassis/ground (a 10 nF capacitor remains for RF). No transformer: it would be the largest and most expensive part on the board and is not available in the JLCPCB library.

### A22 — No power LED  [Phil., Front panel]
The front panel list contains no power indicator, so there is none. The "instrument connected" LED lights when a plug is in the bass jack.

### A23 — Meter position  [Front panel]
"Gain potentiometer with a 5-LED vertical meter": the meter column stands immediately to the right of the Gain knob.

### A24 — Flat to 10 Hz  [1, 5]
Target: −1 dB or better at 10 Hz from the bass jack to every analog output; headphone and line outputs are DC-coupled (no output capacitors at all),
so there is no low-frequency loss or capacitor distortion at any load. DC coupling needs an offset budget: the gain stage has unity gain at DC (capacitor in its gain leg), and the targets are ≤ 5 mV typical / ≤ 20 mV maximum at the headphone jack and ≤ 5 mV across any pot (`02_architecture.md` §2). The DI and Thru outputs need DC-blocking capacitors and are dimensioned for −3 dB below 5 Hz.

### A25 — Version marking and date  [Phil.]
Silkscreen text: `bass-(inter)face · prototype v1 · 2026-11-12`. Enclosure: laser-marked on the underside of the tray. Title blocks and documents: "prototype v1".

## 3. Unrealistic or unverifiable points

### A26 — "No audible hiss, hum, whine"  [21]
Not a measurable requirement as written. Working targets for the later phases (to be confirmed by simulation and listed in the test plan):
EIN ≤ −116 dBu (A-weighted, 20 Hz–20 kHz, input shorted, gain +40 dB); line output noise ≤ −100 dBu(A) at minimum gain with Mix at BASS (with Mix at USB the DAC sets the floor: 112 dB below +14.7 dBu = −97 dBu);
ADC path dynamic range ≥ 107 dB(A) on the bass channel (differential) and ≥ 103 dB(A) on the safety and loopback channels (single-ended; the PCM1865 is specified at 106 dB there); DAC path ≥ 108 dB(A); headphone output noise ≤ 3 µV(A) in the Low position with Mix at BASS.

### A27 — Size  [Phil. "Compact"]
Target envelope **120 × 40 × 95 mm** (W × H × D) without feet and knobs. Width is set by the rear connectors (A06). Height is set by the
jack-plus-toggle stack in the bass and headphone columns (15.7 mm jack + 8.1 mm switch + clearances; this stack has less than 1 mm of slack and is an explicit fit-check item for the enclosure phase) on top of a 6 mm floor that is needed for mass.
Depth is set by front jack (27 mm) + rear connectors (25 mm) + about 36 mm of board for power, converters and MCU. Going smaller would cost knob spacing or connector robustness.

### A28 — JLCCNC prices  [30, 32]
JLCCNC only quotes after an upload from a logged-in account, which this run must not use. Enclosure costs are therefore engineering
estimates from the published "from" prices and typical quotes, and are marked as such. The first thing to do before ordering is to get the instant quote.

### A29 — Part availability is a snapshot  [26]
Stock and Basic/Extended status were read from the JLCPCB parts library on 2026-11-12 (`docs/02_parts_availability.csv`). The JLCPCB phase re-checks every BOM line.
Four chosen parts have thin stock: the DPDT toggle 2MD1T1B1M2QES (36), Amphenol ACJS-MHOM (72), TPS7A3901 (174) and OPA1622 (253); alternatives for the first three are named in `02_architecture.md` (CAX MTS202YB; Hooya PJ-611A; TPS7A4901 + TPS7A3001; all need a footprint change). The OPA1622 has no drop-in replacement: the second choice, OPA1688, would need an added output mute.

### A30 — Economic PCBA  [27]
Assumed feasible: all parts on the top side, board about 114 × 121 mm including the front board. Some library parts are flagged "Standard only" by JLCPCB
(this cannot be seen without placing parts in a cart). If one of the chosen parts forces Standard PCBA, the cost estimate grows by roughly 25–35 USD per batch; the JLCPCB phase states it.

### A31 — Tool versions  [Software and tools]
"Newest stable" is taken as what the vendor's stable channel offers on 2026-11-12. Two gaps exist and are recorded in `docs/toolchain.md` and `docs/11_risks.md`:
pcb2blender officially supports KiCad 9.0 / Blender 5.1 while KiCad 10.0.8 / Blender 5.3 are installed; `ngspice -b` cannot create its temp file in this sandbox without a small preload shim; and ngspice 45.2 (the distribution package) could not be confirmed to be the newest stable release, because its project site is not on the network allow-list.

### A32 — Things the SPEC asks for that are deliberately *not* built
- A hardware "DFU" button, a power switch, a power LED, a 3.5 mm headphone jack, a 96 kHz mode, a transformer DI, USB isolation, a keep-alive load. Each is justified above or in `02_architecture.md`.

### A33 — Current before configuration and in USB suspend  [18 vs 19] — DEVIATION from strict USB 2.0 rules
- **Contradiction:** [18] and the philosophy demand "on whenever USB power is present, no standby"; [6, 7] demand that the analog path works without enumeration. USB 2.0 allows a device only 100 mA before it is configured and 2.5 mA while the bus is suspended.
- **Assumption:** The device draws its normal idle current (≈ 240 mA typical, ≤ 374 mA worst case) from the moment VBUS is present, also before configuration and during suspend. The firmware declares bMaxPower = 500 mA.
- **Why:** The alternative is to switch the analog supply by the MCU, which makes the analog path depend on firmware and enumeration and adds a standby state: exactly what the SPEC forbids. USB-C sources must supply at least 500 mA (USB 2.0) on VBUS without negotiation, so no real port is overloaded.
- **Consequence:** The device would not pass a formal USB-IF compliance test for unconfigured and suspend current. A host that cuts VBUS in suspend simply switches the unit off, and it comes back muted and pop-free (`02_architecture.md` §10). Recorded as risk A13.

### A34 — Chassis bond and insulated Thru jack  [21]
The Amphenol rear jacks have a metal bushing that is their sleeve contact. This is taken as a design fact: the rear panel is bonded to ground at the Line L, Line R and Sub jacks (one bonding zone on the rear edge),
and the Thru jack is mounted with insulating shoulder washers in an oversize hole so that its ground-compensated sleeve is not shorted by the panel. The Neutrik front jacks are assumed insulated (plastic nose); this is checked with an ohmmeter on the first parts.


## 4. Assumptions added by the schematic phase (2026-11-12 … 2026-11-18)

### A35 — ADC full scale is +10.0 dBu, analog headroom above it is 8.2 dB  [3, 16]
The ADC protection network (1 kΩ + clamp + 10 µF + 680 Ω) puts ADC full scale at 2.453 V RMS on BASS and the monitor bus (architecture: 2.31 V RMS). The analog stages clip at 8.9 V peak, i.e. 8.2 dB above ADC full scale (7.6 dB with the Gain knob at its 0 dB end stop), not the 9 dB of A13. Taken as "generous": the red LED (−2.2 dBFS) warns 10 dB before the analog path clips.

### A36 — Gain knob law  [1]
"Gain ~0 to +40 dB" is met exactly at the end stops (0.0 / +40.2 dB). In between the law is S-shaped: 10 dB after the first tenth of the rotation, 22 dB at 12 o'clock, 29 dB at nine tenths. A straight dB scale would need a reverse-log pot, which the JLCPCB library does not have in this pot family, or a second amplifier. See D-058.

### A37 — Two board sections, different net names  [26, 27]
The front-board side of the 2 × 12 header uses its own net names (`F_…`), only `GND` is shared. The schematic assumes the header mating described in `docs/04_schematic_notes.md` §13 (rows swap); the PCB phase verifies it on the 3D models.

### A38 — PCM5102A output offset  [5]
Not specified in the datasheet. Assumed up to ±5 mV and therefore blocked by 10 µF in front of the Mix pot.

### A39 — Unused CC pin  [19]
The CC pin that is not connected to the source's pull-up is assumed to sit at 0 V through its own 5.1 kΩ (VCONN is not passed through a cable to the sink side), so "either pin above 0.657 V" is the detection rule.

### A40 — Dates  [Phil. version marking]
Title blocks and silkscreen keep the design date 2026-11-12 (the brief for this phase asks for it); stock figures and simulation results were re-taken on 2026-11-18 and are dated as such.

### A41 — Test pads carry no LCSC number  [26]
The 19 test pads (BOOT, RUN, SWD, UART, rails, supervisor nodes) are bare copper, not assembled parts; their `LCSC` field says so and they are excluded from the BOM.

### A42 — Phones switch has three lever positions  [8, 26]
Only 5 pieces of the on-on DPDT toggle 2MD1T1B1M2QES-5 were in stock on 2026-11-18, so the planned part is the on-off-on version 2MD3T1B1M2QES-5 (C908283, same footprint, 210 in stock). The SPEC asks for a low/high switch: one end position is High, the centre and the other end position are both Low. The panel label and the user documentation must say so. If the on-on type is available at order time it can be fitted without any other change.

### A43 — Start-up time  [18]
"On whenever USB power is connected" is met with a delay: headphones about 1.6 s after plugging in, monitors about 2.0 s (at most 2.5 s over all tolerances). The time is spent charging the reservoirs behind the current limiter, ramping the rails together and waiting until they are complete before anything is un-muted [14].

## Assumptions of the firmware phase (2026-11-18)

The firmware phase runs in parallel with the pcb phase and uses the block A50 … so that the two cannot collide.

### A50 — USB vendor and product ID  [15]
The firmware uses VID:PID 1209:0001 (2-in/2-out fallback firmware: 1209:0002). These are the pid.codes *test* IDs: allowed for a private prototype, not for a device that is handed on. The product string is "bass-(inter)face", the audio function string "bass-(inter)face prototype v1". Before a unit leaves the bench, request a product ID (pid.codes is free for open hardware) and change two lines in `firmware/src/usb_descriptors.h`.

### A51 — The 2-channel capture format carries the two bass channels  [16]
Besides the 4-channel format the capture interface offers a 2-channel format for applications that cannot open four channels. It carries channel 1 (bass) and channel 2 (bass before the gain stage), so channel N is the same signal in every format and the recording channel stays first. Loopback L/R as the 2-channel pair is a build option (`BF_ALT2_FIRST_CHANNEL=2`). A stereo mix of bass and loopback in the firmware would be digital mixing and is not done.

### A52 — No volume or mute control from the computer  [16, Phil.]
The USB audio function has no feature unit: "no digital mixing or DSP in the signal path" includes a digital volume control. Playback level is set with the Mix and Volume knobs; operating systems apply their own software volume where they offer one (Windows, Linux), macOS shows a fixed output level.

### A53 — The ADC's DC-blocking filter stays on  [1, 16]
The PCM1865 contains a 1 Hz high-pass that removes its own offset (−0.04 dB at 10 Hz). It is part of the converter, not a processing step added by this design, and is left enabled so that recordings carry no DC. Everything else in the converter that processes the signal (automatic clipping suppression, digital gain, mixer) is switched off.

### A54 — The USB clock is always reported as valid  [15, 6]
Hosts ask for the validity of the audio clock once during enumeration. At that moment the analog supplies and the ADC crystal may not be up yet (start time A43). The firmware therefore always answers "valid"; while the ADC is not running it sends digital silence and discards playback data. The alternative would make enumeration depend on the analog side.

### A55 — Update tool  [17]
"Firmware update over USB without opening the case" uses the existing tool `dfu-util` to send the DFU detach request and the RP2040 boot loader's drive to receive the file (A02). On Windows the firmware requests the WinUSB driver for its DFU interface by itself (Microsoft OS 2.0 descriptors), so no driver installer is needed; this could not be tested without hardware (risk F-R5).

### A56 — The host operating system is guessed for the playback feedback format  [15]
Full-speed USB Audio 2.0 playback with a feedback endpoint needs a different endpoint size and number format on macOS (3 bytes, 10.14) than on Windows (4 bytes, 16.16); Linux takes both. USB has no way to ask which system is on the other end, so the firmware guesses it from the order in which the host requests the descriptors (existing TinyUSB code, documented for Windows 10–11, Linux 3.16–6.8, macOS Ventura–Sonoma) and answers accordingly; anything it does not recognise is treated like Windows. This works outside the USB specification and is untested on hardware (risk F-R10). Fallback firmware images with a fixed format are provided. Added in firmware revision 2 (review B1).

### A57 — The PCM1865 sends zeros in the unused bits of its 32-bit slots  [16]
The bit-alignment check of the firmware assumes that a 24-bit word in a 32-bit I²S slot is followed by zeros (and that the I²S delay bit is zero). The datasheet does not state it explicitly. If it does not hold, the firmware notices that re-locking does not help, switches the check off and reports it on the UART; audio is not affected.

## 5. Assumptions added by the PCB phase (2026-11-18 … 2026-11-19)

### A60 — Board-to-board connection is an FFC, not a header  [23, 26]
The right-angle header of the architecture and schematic cannot be placed next to the pots (decision D-081). Two 24-pin 1.0 mm FFC connectors and a 50 mm type-B jumper replace it. The cable is a bought part that the user plugs in during assembly, like the knobs; it is listed for the enclosure and assembly phases. The front board is now held by the two toggle bushings only.

### A61 — Standard PCBA, parts on both sides  [27]
"All components on the top side if possible" is read as a preference that gives way when the parts do not fit: 411 parts and seven panel connectors on 113 × 88 mm leave no room for vias and separation on one side (decision D-082, numbers in `05_layout_notes.md` §4). The main board has 3.5 mm under it; the tallest bottom-side part is 0.9 mm.

### A62 — JLCPCB capabilities used as design rules  [28]
Taken from JLCPCB's capability page for multilayer boards as read on 2026-11-18: minimum track and gap 0.09 mm, minimum via drill 0.15 mm, vias of 0.3 mm drill / 0.5 mm diameter and larger without surcharge, copper to routed edge 0.2 mm. Intended: 0.15 … 0.2 mm tracks and gaps and 0.3 / 0.5 mm vias. As delivered after attempt 1 the board also has 0.127 mm tracks, 0.10 mm clearance in the `Default` class and 175 vias of 0.2 mm drill / 0.45 mm pad (`05_layout_notes.md` §3); whether JLCPCB charges extra for those was not verified.

### A63 — Mechanical reference dimensions that could not be read from a drawing  [23]
Seating planes used to place the panel parts: Neutrik NMJ6HCD2 body shoulder 16.75 mm in front of the tip pad (from the EasyEDA STEP model), Neutrik NC3MAAH flange front 20.5 mm in front of the pin row (from the KiCad footprint), toggle shoulder 8.0 mm above the board (STEP model), USB-C shell mouth 3.7 mm in front of the footprint origin. Body height of the dual-gang Alps pots is taken as about 9 mm (Alps catalogue value from memory; the supplier pages could not be fetched). The enclosure phase re-measures them on the STEP models, and the first parts are measured before the enclosure is ordered (risk P-R2).

### A64 — The date on the PCB  [Phil. Version marking]
Silkscreen and title block carry 2026-11-18, the day the layout was started; the schematic sheets keep their design date (A40).
