You are a senior hardware engineer specializing in pro-audio products (analog audio, mixed-signal design, USB audio, industrial and mechanical design). Design a complete, buildable product: a compact desktop USB audio interface dedicated to electric bass, called "bass-(inter)face".

You do the full engineering work and produce all design files. I will order from JLCPCB/LCSC: JLCPCB fabricates the PCB and assembles the SMD parts with its cheap Economic PCBA; the through-hole parts (jacks, pots, switches) are either assembled by JLCPCB or soldered by me, whichever is cheaper. The enclosure is a standard extruded aluminium box with front and rear panels made as PCBs. I put it together, flash the firmware and test. I'm an electrical engineering student: I can follow technical explanations and review your work, but the design itself is your job.

**Cost-first revision.** This is a redesign of an earlier, more expensive version (git tag `premium-v1`, about CHF 280 per unit). Its design files are still in the project folder and in that tag: reuse whatever still fits the new requirements (e.g. firmware, input stage, simulations, parts research) instead of starting from zero, but don't assume anything there meets this SPEC.

**This must be done in one shot.** Complete the entire design, all phases and all deliverables, in a single run without waiting for my input. The quality and consistency of the design depend on it being done as one coherent piece of work.

## Design philosophy (very important)
- **Bass first.** No mic inputs, effects, amp/cab simulation, screen, tuner, metronome, Bluetooth, companion app or buttons. Bass players want a clean, honest analog signal; I use my own pedals and tuner.
- **Analog feel.** Real potentiometers, physical switches, LEDs. Digital parts only where unavoidable (USB audio), invisible to the user. No digital mixing or DSP in the signal path.
- **Simple, clean, minimal.** It is on whenever USB power is connected. No power button, no standby, no wake-up logic.
- **Compact.** Minimize the area: choose the **smallest** standard box whose front panel still fits all controls with comfortable spacing, and make the single PCB (at most 100 × 100 mm) as small as that box and good analog layout allow. Smaller is also cheaper. State the final dimensions and what limits them (usually the front-panel controls). Flat box (not angled), with grippy rubber feet so plugged-in cables don't move or tip it.
- **Cost (top priority).** Target: **≤ CHF 60 per finished unit**, hard limit **CHF 80**, for a build of 5 units, counting everything: PCB, assembly, parts, enclosure, panels, knobs, screws, feet, shipping, Swiss import VAT and clearance fees. Cost outranks size and looks; it does not outrank low noise, headroom, the full low end, the bass input jack's robustness or correct USB-C power. Use JLCPCB Basic parts wherever possible, few different part types, cheap proven chips (e.g. NE5532-class op-amps where the noise budget allows), the cheapest PCBA option. State the cost per unit, the main cost drivers and the savings you considered and rejected.
- **Branding.** Product name "bass-(inter)face" on the front panel, PCB silkscreen and documentation. Minimal, consistent labelling.
- **Version marking.** This is "prototype v1". Mark it as such on the PCB silkscreen (e.g. "bass-(inter)face · prototype v1" with the date), discreetly on the rear panel PCB, and in the title block of every schematic sheet, drawing and document.

## Front panel (left to right)
Knobs sit in the upper/middle area, jacks at the bottom. No buttons.
- **Bass column:** -10 dB pad toggle switch (for active basses) on top; 6.35 mm bass input mounted low, near the bottom edge, so cable weight pulls down instead of tipping the box; small "instrument connected" LED next to the jack
- **Gain** potentiometer with a 5-LED vertical meter (3 green, 1 amber, 1 red clip with short peak hold)
- **Mix** potentiometer (direct bass ↔ computer playback)
- **Volume** potentiometer, large (headphones and monitor outputs)
- **Headphone column:** headphone gain toggle switch (low for in-ears / high for high-impedance studio headphones) on top; single 6.35 mm headphone jack mounted low, near the bottom edge

## Back panel
- USB-C
- Unbalanced L/R line outputs (6.35 mm TS)
- XLR DI output (balanced, mic level, bass signal) with ground-lift switch

## Requirements

### Analog signal path
1. Bass input: Hi-Z (≥ 1 MΩ, ideally higher), passive and active basses (with pad), flat down to ~10 Hz (5-string low B ≈ 31 Hz), gain ~0 to +40 dB, very low noise.
2. The bass is mono: route it centered to both headphone channels and both monitor outputs (never left-only).
3. Generous headroom in all analog stages for slap/pop transients (high crest factor).
4. The LED meter uses fast peak detection so short slap peaks are shown reliably.
5. Headphone amp and all output coupling deliver the full low end (down to ~30 Hz) without loss or distortion, even at high volume.

### Monitoring and outputs
6. Fully analog, zero-latency monitoring path from bass input to headphones and line outputs. It must work without the computer, USB enumeration or firmware.
7. Standalone mode: with only USB-C power (charger/power bank, no computer), bass to headphones and monitors works.
8. Headphone amp drives 32–300 Ω loudly and cleanly, with the low/high gain switch.
9. Plugging in headphones automatically mutes the monitor line outputs (jack switch contact); unplugging restores them.
10. Unbalanced L/R line outputs (6.35 mm TS) for studio monitors.
11. *(removed in the cost-first revision: no subwoofer output)*
12. XLR DI output so the box also works as a stage DI box.
13. *(removed in the cost-first revision: no instrument thru)*
14. Automatic pop/click suppression when plugging or unplugging the bass and headphones, and on power-up and power-down.

### USB audio
15. USB-C, USB Audio Class 2.0 compliant (driverless on macOS, Linux, Windows 10+), 24-bit, 48 kHz minimum, up to 96 kHz preferred.
16. 2 channels from the computer. Channels to the computer:
    - bass (dry, mono)
    - loopback stereo: implemented by digitizing the analog monitor mix bus with a second stereo ADC input, so the computer receives exactly what I hear (for streaming/recording). No digital mixing.
17. Firmware updates over USB (DFU) without opening the case, if the chosen USB audio chip needs firmware.

### Power
18. The device is on whenever USB-C power is present. No standby or auto power-off. Keep idle power consumption reasonably low (state it).
19. Correct USB-C sink implementation (CC resistors, ESD protection). Calculate the full power budget and stay within default USB power; if not possible, propose a solution.
20. Make sure the device's current draw does not cause common USB power banks to auto-shut-off. State the current draw and the solution if needed.

### Noise
21. Quiet: no audible hiss, hum, USB whine, LED noise or ground-loop noise. Clean power tree from USB 5 V, strict analog/digital separation, solid grounding (AGND/DGND, star point, chassis), USB ground-loop mitigation (assess isolation). Switching regulators synchronized or filtered so they produce no audible tones.

### Mechanical
22. Bass input jack: high-retention, robust type that grips the plug firmly, so a cable that gets stepped on or pulled doesn't easily come out.
23. Through-hole for jacks/pots/switches is fine. Apart from the bass input jack, standard low-cost jacks, pots and switches are fine (preferably from the JLCPCB/LCSC library), as long as they mount solidly to the PCB and the panel.

### PCB layout
24. One single PCB of at most 100 × 100 mm, 4 layers, all components on the top side. One entire inner layer is a dedicated, uninterrupted ground plane.
25. The other inner layer is a power plane split into one area per supply voltage. Generate the split with kicad-splitplane (https://github.com/atuzlak/kicad-splitplane, docs: https://people.ee.ethz.ch/~atuzlak/kicad-splitplane.html), preferably through its MCP server (`list_power_nets`, `split_plane`) and following its agent skill; the CLI with `--json` is the fallback. Place the power vias first, then split the power layer with all supply nets that share it (`use_rules=True`, `report=True`), fill the zones and run DRC. Fix every warning it reports (trapped vias, narrow necks, split zones) by moving vias or adjusting settings, and rerun until it is clean.

### Manufacturing (JLCPCB/LCSC)
26. The SMD parts are assembled by JLCPCB with **Economic PCBA** (one side). Use parts in stock in the JLCPCB/LCSC library: Basic parts wherever possible, **at most 15 different Extended part types** (each one costs a feeder fee). No Global Sourcing unless it is cheaper overall. Through-hole parts: JLCPCB through-hole assembly or hand soldering by me, whichever is cheaper; state which.
27. Lead-free HASL surface finish unless a chosen part really needs ENIG (state why).
28. Use JLCPCB's 4-layer manufacturing capabilities as the design rules and a JLCPCB standard 4-layer stackup. Route USB D+/D− as a 90 Ω differential pair, calculated with JLCPCB's impedance calculator for that stackup.
29. Produce one JLCPCB-ready order package for everything from JLCPCB/LCSC in a single order and shipment: main board (Gerber/drill zip, BOM and CPL in JLCPCB format with verified rotations), the front and rear panel PCBs, any loose parts from LCSC, and the order settings to select. `docs/cost_summary.json` states the cost of 5 finished units (see deliverable 6).

### Enclosure
30. A standard extruded aluminium enclosure available from LCSC or a Swiss distributor (no import fees), chosen early (in the architecture phase) by price and fit; the PCB is designed to fit its board slots. No CNC machining, no 3D printing.
31. Front and rear panels are PCBs (1.6 or 2.0 mm, black solder mask, white silkscreen labels, ground copper on the inside face connected to chassis/ground as designed), ordered in the same JLCPCB order. All labels, the product name and "prototype v1" are silkscreen; no stickers.
32. Produce an enclosure package: the chosen box (manufacturer, part number, supplier, price, inner dimensions), the panel PCBs as KiCad projects plus Gerber zips, a fit check of PCB and panels in the box, mockup renders, and a list of knobs, screws and feet with sources and prices.

### Compliance (EU and Switzerland)
33. Design the product so it can meet the rules for selling or giving away an electronic device in the EU and Switzerland, and document how:
    - **EMC:** EU EMC Directive 2014/30/EU and the Swiss EMC ordinance VEMV (SR 734.5); target EN 55032 class B (emissions) and EN 55035 (immunity) for multimedia equipment. Design measures: filtered and synchronized switching regulators, short return paths, ESD protection on every external connector, ferrites/filtering on USB VBUS, shielding through the ground copper of the panel PCBs and the aluminium box.
    - **Hazardous substances:** RoHS 2011/65/EU and Swiss ChemRRV: RoHS-compliant parts only, lead-free HASL and lead-free solder.
    - **Product safety:** EU General Product Safety Regulation (EU) 2023/988 and the Swiss Product Safety Act (PrSG). The Low Voltage Directive / Swiss NEV does not apply below 75 V DC (USB 5 V); state this. Short-circuit and overcurrent protection on VBUS, no hot surfaces, no sharp edges, and a hearing-safety warning in the manual (headphone amp can be loud).
    - **Waste and marking:** WEEE 2012/19/EU and Swiss VREG: crossed-out bin symbol. Rear panel silkscreen: product name, "prototype v1", manufacturer name and contact (placeholder `<name, address, e-mail>` for me to fill in), serial-number field, crossed-out bin, the actual input rating (e.g. "5 V ⎓ 0.5 A").
34. **CE mark:** prototype v1 is for my own use; it gets **no CE mark** until the EMC requirements have actually been verified by measurement. Reserve space for the CE mark on the rear panel and document exactly what would be needed to affix it.
35. Produce `docs/12_compliance.md`: which rules apply and why (EU and CH), the design measures taken, an EMC pre-compliance test plan with affordable equipment (e.g. near-field probes and a low-cost spectrum analyzer, ESD gun if available), the technical-file contents, a draft EU Declaration of Conformity, and what changes legally the moment a unit is sold or given away (in Switzerland, handing a product over for use, paid or free, counts as placing it on the market).

36. Produce a user manual `docs/13_user_manual.md` in German and English: intended use, controls and connections, input rating, safety notes (hearing: start with the volume turned down; don't open the device while connected; use only USB sources that meet USB specifications), care, disposal (crossed-out bin, return to a collection point), manufacturer name and contact (placeholder), "prototype v1" and the serial-number field. Keep it short enough to print on two A5 pages.
37. In `docs/12_compliance.md`, add a step-by-step **"Before selling or giving away a unit"** checklist: EMC pre-compliance measurements done and passed with margin, any remaining issues fixed; signed Declaration of Conformity; technical file complete and kept for 10 years; manufacturer name and contact filled in on the rear panel; serial numbers assigned and a record of who received which unit; printed manual included; liability insurance checked for selling; for sales into the EU, the requirements of the EU General Product Safety Regulation for sellers outside the EU (responsible person in the EU); CE mark only after all of the above.

## Software and tools
Use existing tools and plugins first. Before choosing tools, go through the curated KiCad tool list awesome-kicad (https://github.com/joanbono/awesome-kicad) and use what fits (e.g. for automation, BOM/Gerber export, panelization, 3D/rendering, review and simulation) alongside kicad-splitplane. Only write your own scripts or implementations when no suitable tool exists, and say why. Use the newest stable version of every tool (e.g. KiCad 10). Before starting, list the complete toolchain you will use (with versions) and what each tool is for. Preferred tools (use better ones if you know them, and justify):
- **KiCad 10** (or newer, if available) for schematic and PCB; **kicad-cli** for ERC, DRC, Gerbers, drill files, pick-and-place, BOM and renders
- **kicad-splitplane** for the split power plane (see requirement 25)
- **JLCPCB tools plugin for KiCad** (e.g. kicad-jlcpcb-tools, including its parts database) for LCSC part selection, stock and Basic/Extended status, rotation corrections and JLCPCB-ready BOM/CPL files
- **ngspice** (built into KiCad) to simulate the critical analog stages (input buffer, gain stage, meter detector, headphone amp, low-frequency response)
- **OpenSCAD, FreeCAD or CadQuery/build123d** for the enclosure; KiCad STEP export to check PCB-to-enclosure fit
- **Blender with a KiCad import plugin (e.g. pcb2blender)** for photorealistic PCB and product renders; check that the plugin supports the KiCad version used

## Deliverables (actual files, not just descriptions)
1. Assumptions: anything ambiguous, contradictory or unrealistic is listed with the assumption you made and why, instead of stopping to ask.
2. System block diagram (analog path, USB audio path, power path).
3. Architecture decisions with trade-offs and a final choice (USB audio chip/codec with 3 input channels, op-amps, headphone amp, LED meter driver).
4. Complete schematic as a KiCad project, with component values justified.
5. PCB layout: 4 layers (signal / GND plane / split power plane / signal), ERC and DRC clean, plus the JLCPCB order package (requirement 29).
6. Full BOM with manufacturer and LCSC part numbers, and `docs/cost_summary.json` plus `docs/cost_summary.md`: cost of 5 finished units (PCB, assembly, parts, box, panels, knobs, screws, feet, shipping, Swiss VAT and clearance) and the cost per unit in CHF.
7. Firmware source code (if any) with build and flash instructions.
8. Enclosure package (requirement 32): chosen standard box, front/rear panel PCBs with labels, fit check and rendered mockups.
9. Assembly guide, step by step.
10. Test and bring-up plan with target specs (EIN, noise floor, dynamic range, THD+N, frequency response, headphone output power, idle power consumption) and how to measure them with affordable equipment.
11. Risks and things I must verify before ordering.
12. 3D renders of the assembled PCB (top and bottom) and of the complete product in its enclosure, made in Blender.
13. `docs/12_compliance.md` (requirements 35 and 37) and the user manual `docs/13_user_manual.md` (requirement 36).

## How to work
Work through these phases in a single run: (1) assumptions, toolchain, block diagram, architecture with a per-unit cost estimate, choice of the standard box with mockup; (2) schematic and simulation; (3) PCB layout; (4) firmware (if any); (5) JLCPCB/LCSC order package and BOM; (6) enclosure: panel PCBs, fit check, mockups; (7) assembly guide, test plan, risks, renders; (8) final review of the whole design. Check every decision against these requirements and the design philosophy. Point out anything that is a bad idea or overcomplicated and propose a better alternative.
