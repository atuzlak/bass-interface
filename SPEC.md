You are a senior hardware engineer specializing in pro-audio products (analog audio, mixed-signal design, USB audio, industrial and mechanical design). Design a complete, buildable product: a compact desktop USB audio interface dedicated to electric bass, called "bass-(inter)face".

You do the full engineering work and produce all design files. I will order the boards from JLCPCB with PCB assembly (PCBA): JLCPCB fabricates the PCBs and assembles all components, including through-hole parts. The enclosure is also made by JLCPCB's mechanical service JLCCNC (CNC machining or sheet metal, no 3D printing). I only put the enclosure together, flash firmware if needed, and test. I'm an electrical engineering student: I can follow technical explanations and review your work, but the design itself is your job.

**This must be done in one shot.** Complete the entire design, all phases and all deliverables, in a single run without waiting for my input. The quality and consistency of the design depend on it being done as one coherent piece of work.

## Design philosophy (very important)
- **Bass first.** No mic inputs, effects, amp/cab simulation, screen, tuner, metronome, Bluetooth, companion app or buttons. Bass players want a clean, honest analog signal; I use my own pedals and tuner.
- **Analog feel.** Real potentiometers, physical switches, LEDs. Digital parts only where unavoidable (USB audio), invisible to the user. No digital mixing or DSP in the signal path.
- **Simple, clean, minimal, premium.** It is on whenever USB power is connected. No power button, no standby, no wake-up logic.
- **Compact.** As small as possible without compromises. About 120 × 40 mm front panel and about 100 mm deep is the upper limit; go smaller wherever you can, but never at the cost of audio performance, low noise, connector robustness, comfortable knob spacing or stability on the desk. State the final dimensions and what limits them. Flat box (not angled), heavy enough and with grippy rubber feet so plugged-in cables don't move or tip it.
- **Cost.** As cheap as possible without compromises: cut cost wherever it doesn't hurt sound quality, low noise, robustness, usability or the premium feel (e.g. JLCPCB Basic parts instead of Extended ones, fewer unique parts, the cheaper PCBA option, a simpler enclosure process). State the cost per unit, the main cost drivers and the savings you considered and rejected.
- **Branding.** Product name "bass-(inter)face" on the front panel, PCB silkscreen and documentation. Minimal, consistent labelling.
- **Version marking.** This is "prototype v1". Mark it as such on the PCB silkscreen (e.g. "bass-(inter)face · prototype v1" with the date), discreetly on the enclosure (e.g. laser-marked on the bottom, not on the front panel), and in the title block of every schematic sheet, drawing and document.

## Front panel (left to right)
Knobs sit in the upper/middle area, jacks at the bottom. No buttons.
- **Bass column:** -10 dB pad toggle switch (for active basses) on top; 6.35 mm bass input mounted low, near the bottom edge, so cable weight pulls down instead of tipping the box; small "instrument connected" LED next to the jack
- **Gain** potentiometer with a 5-LED vertical meter (3 green, 1 amber, 1 red clip with short peak hold)
- **Mix** potentiometer (direct bass ↔ computer playback)
- **Volume** potentiometer, large (headphones and monitor outputs)
- **Headphone column:** headphone gain toggle switch (low for in-ears / high for high-impedance studio headphones) on top; single 6.35 mm headphone jack mounted low, near the bottom edge

## Back panel
- USB-C
- Balanced L/R line outputs (6.35 mm TRS)
- Mono subwoofer output (6.35 mm TRS, balanced)
- XLR DI output (balanced, mic level, bass signal) with ground-lift switch
- Buffered instrument thru output (to feed a bass amp in parallel)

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
10. Balanced line outputs for studio monitors.
11. Subwoofer output: mono sum of the monitor mix, full-range (the subwoofer uses its own crossover), follows the volume knob and is muted together with the monitor outputs when headphones are plugged in. Small desk monitors can't reproduce a low B, so the sub output makes practicing through speakers work properly.
12. XLR DI output so the box also works as a stage DI box.
13. Instrument thru output is buffered, so long cables to a bass amp don't lose treble with passive basses.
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
23. Through-hole for jacks/pots/switches is fine; jacks must be mechanically robust (panel-mounted or with strong PCB anchoring).

### PCB layout
24. One entire inner layer is a dedicated, uninterrupted ground plane.
25. The other inner layer is a power plane split into one area per supply voltage. Generate the split with kicad-splitplane (https://github.com/atuzlak/kicad-splitplane, docs: https://people.ee.ethz.ch/~atuzlak/kicad-splitplane.html): place the power vias first, then run it on the power layer with all supply nets that share it (CLI: `--list-nets` to find the nets, then e.g. `--layer In2.Cu --nets <nets>`), fill the zones and run DRC. Fix every warning it reports (trapped vias, narrow necks, split zones) by moving vias or adjusting settings, and rerun until it is clean.

### Manufacturing (JLCPCB PCBA)
26. Every component is assembled by JLCPCB, including through-hole parts (jacks, pots, switches). Use parts in stock in the JLCPCB/LCSC parts library, preferably Basic and Preferred Extended parts, and keep the number of different Extended parts low (each one adds a feeder loading fee). For parts not in the library, use JLCPCB Global Sourcing, including its fees in the cost estimate.
27. Place all components on the top side if possible, so the cheaper Economic PCBA can be used. If the design needs Standard PCBA (e.g. because of double-sided placement or specific parts), state why.
28. Use JLCPCB's 4-layer manufacturing capabilities as the design rules and a JLCPCB standard 4-layer stackup. Route USB D+/D− as a 90 Ω differential pair, calculated with JLCPCB's impedance calculator for that stackup.
29. Produce a JLCPCB-ready order package: Gerber and drill files as a zip, BOM and CPL (pick-and-place) in JLCPCB's format with verified component rotations, and the order settings to select (PCBA type, stackup, thickness, surface finish, quantity).

### Manufacturing (enclosure)
30. The enclosure is manufactured by JLCCNC, JLCPCB's mechanical service: CNC machining or sheet metal. No 3D printing. Compare the suitable options (look and feel, weight and stability, precision, cost, lead time) against the design philosophy and pick one. Design every part within that process's design guidelines (wall thickness, bend radii, minimum hole sizes, tolerances, threads).
31. Labels and the product name are made by JLCPCB as part of the enclosure order where the process allows it (e.g. laser marking or silkscreen on anodized aluminium), not with stickers.
32. Produce an enclosure order package: one STEP file per part, 2D drawings (PDF) with critical dimensions, tolerances and threads, label artwork as vector files, the order settings to select (process, material, finish, colour, marking, quantity), and a cost estimate. Screws, standoffs and rubber feet are listed with sources (e.g. JLCMC, or regular suppliers).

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
6. Full BOM with manufacturer and LCSC part numbers, and a cost estimate for 5 assembled boards (PCB, assembly fees, parts, sourcing fees, shipping estimate).
7. Firmware source code (if any) with build and flash instructions.
8. Enclosure design (parametric source in OpenSCAD, CadQuery/build123d or FreeCAD), front/back panel drawings, label layout, a rendered mockup, and the JLCPCB enclosure order package (requirement 32).
9. Assembly guide, step by step.
10. Test and bring-up plan with target specs (EIN, noise floor, dynamic range, THD+N, frequency response, headphone output power, idle power consumption) and how to measure them with affordable equipment.
11. Risks and things I must verify before ordering.
12. 3D renders of the assembled PCB (top and bottom) and of the complete product in its enclosure, made in Blender.

## How to work
Work through these phases in a single run: (1) assumptions, toolchain, block diagram, architecture, enclosure concept with manufacturing method and mockup; (2) schematic and simulation; (3) PCB layout; (4) firmware (if any); (5) JLCPCB order package and BOM; (6) enclosure and its order package; (7) assembly guide, test plan, risks, renders; (8) final review of the whole design. Check every decision against these requirements and the design philosophy. Point out anything that is a bad idea or overcomplicated and propose a better alternative.
