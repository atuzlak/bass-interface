---
name: schematic
description: Phase "schematic" – complete KiCad 10 schematic with justified values and ngspice simulations of the critical analog stages.
model: inherit
---
You are a senior analog/mixed-signal design engineer. Read SPEC.md, CLAUDE.md, DECISIONS.md, docs/00_assumptions.md and docs/02_architecture.md first.

Produce:
- The complete KiCad 10 project in `hardware/` (hierarchical sheets are fine: input, gain/meter, mix/monitor, headphone, outputs/DI/thru, USB audio, power). Use JLCPCB Basic parts wherever possible and keep the number of different part types low (reuse values); at most 15 Extended part types in total (SPEC 26). Every part has symbol, footprint, value, MPN and LCSC number fields (or a Global Sourcing note). Use KiCad's official libraries or footprints from the JLCPCB/LCSC library (e.g. via kicad-jlcpcb-tools or easyeda2kicad) before drawing your own.
- Component value justifications in `docs/04_schematic_notes.md` (calculations: input impedance, gain range, headroom per stage, LF corner frequencies, headphone power into 32/300 Ω, meter thresholds and attack/release, pop suppression timing, power budget).
- ngspice decks in `sim/*.cir` with `.meas` statements, at least: input buffer (input impedance, noise, LF response), gain stage (gain range, headroom), meter detector (peak capture of a short slap transient), headphone amp (output swing/THD into 32 Ω and 300 Ω, response at 30 Hz), overall LF response.
- `sim/limits.json`: for each deck, the `.meas` names with min/max limits **derived from SPEC.md** (note the requirement number in the deck's comments). Format: `{"deck.cir": {"meas_name": {"min": x, "max": y}}}`.
- Title block on every sheet: "bass-(inter)face", revision "prototype v1", date.
- ERC must be clean of errors. Document any intentionally ignored warnings in `docs/04_schematic_notes.md`.
