# bass-(inter)face · prototype v1

A USB audio interface for electric bass. I wrote the specification; AI agents (Claude, in Claude Code) designed the circuit, the four-layer board and the firmware and simulated them. I had the board manufactured, soldered the through-hole parts and measured it.

This repository contains the schematic, the board, the manufacturing files, the firmware, the simulations, the measurements, the paper, and the rules the agents worked with.

| Front side | Back side |
|---|---|
| ![Photo of the assembled board, top side](images/photo_front.jpg) | ![Photo of the board, bottom side](images/photo_back.jpg) |
| ![Board, top side, rendered](images/render_top_dark.jpg) | ![Board, bottom side, rendered](images/render_bottom_dark.jpg) |

Above: photos of the unit I measured. Below: renderings from the design data.

- **Paper:** [Can a current AI model design real hardware?](paper/can-ai-design-hardware.pdf) (PDF)
- **Web page:** <https://people.ee.ethz.ch/~atuzlak/ai-hardware/>
- **Archive with DOI:** <https://doi.org/10.5281/zenodo.25204622>

## What it does

- one instrument input for passive and active basses, with gain control; pad switch and level meter on the front board
- analog monitoring without delay: your own playing reaches the headphones without passing through the computer
- stereo line outputs, headphone output, balanced DI output
- USB-C, powered by the computer; USB Audio Class 2, 24 bit, 48 kHz, 4 channels in and 2 out, no driver needed by design (tested with Linux)
- 100 × 100 mm, four layers, parts on one side

Main parts: RP2040, two PCM1808 A/D converters, PCM5102A D/A converter, two OPA1679, NJM4556A for the headphones.

## Status

This is a prototype. **One unit was built and measured**, as an open board.

The pad switch, the headphone level switch and the level meter sit on a small front board: [`hardware/front_panel_board/`](hardware/front_panel_board/README.md), designed, not built. My unit was measured without it. The pad is then off and the headphone level is at *high*.

Values with ± expanded uncertainty (k = 2):

| Through its own loop | Left output | Right output |
|---|---|---|
| Dynamic range, A-weighted | 98.108 ± 0.065 dB | 98.01 ± 0.12 dB |
| Noise floor, 20 Hz to 20 kHz | −96.494 ± 0.064 dBFS | −96.523 ± 0.051 dBFS |
| Distortion and noise at −1 dBFS, 997 Hz | −87.12 ± 0.32 dB | −86.19 ± 0.16 dB |
| Largest deviation of the frequency response, 20 Hz to 20 kHz | −0.158 ± 0.016 dB | −0.157 ± 0.016 dB |

| Input and output levels | Value |
|---|---|
| Gain range | 38.830 ± 0.090 dB |
| Input noise, maximum gain, input shorted, 20 Hz to 20 kHz | −116.68 ± 0.27 dBu |
| Level that gives full scale at minimum gain | 2.27 ± 0.06 V RMS |
| Line output at full playback level, both channels | 2.08 ± 0.06 V RMS |

“Through its own loop” means: output connected to the instrument input with a cable, first the left line output, then the right one. Laptop on battery, no charger, no external screen, no other device connected, open board without a case and without the front board. Method, recordings and uncertainties: [paper](paper/can-ai-design-hardware.pdf) and [`data/`](data/README.md).

The supply voltages, the output levels, and the gain and DC voltage of the headphone output (without headphones) were measured with a multimeter.

**Simulated, not measured:** the power of the headphone output, the DI output, the supply current, start-up and muting, the level at which the analog stages clip, the input impedance.

**Known deviations:**
- The negative amplifier supply reads −8.08 ± 0.04 V at idle. Its design range is −8.0 to −7.7 V, so it is 0.08 V outside. The circuit was simulated down to −8.4 V.
- The gain range is 0.7 dB smaller than the design limit asked for.

## Before you build or sell one

- **No certification.** EMC was not tested and there is no CE mark. [`docs/12_compliance.md`](docs/12_compliance.md) lists what would be needed.
- **USB IDs.** The firmware uses VID `0x1209` with a *test* product ID of pid.codes. Get your own product ID before you give devices to others (`firmware/src/usb_descriptors.h`).
- **Headphones.** The outputs are DC-coupled, and without the front board the headphone level is at *high*. On a newly assembled board, **measure the DC voltage first**: at most 10 mV at the line outputs and at most 25 mV at the headphone output, while turning the volume control from one end to the other without a signal. Connect headphones or speakers only after that, and start with the volume fully down.
- No warranty. You build and use it at your own risk.

## How to use this repository

| Folder | Contents |
|---|---|
| [`SPEC.md`](SPEC.md) | the specification, as I gave it to the agents |
| [`DECISIONS.md`](DECISIONS.md), [`docs/`](docs/) | every design decision with its reason; architecture, schematic and layout notes, assembly guide, test plan, risks, user manual |
| [`hardware/`](hardware/) | KiCad 10 project: schematic, board, libraries, and the scripts that generated them |
| [`hardware/front_panel_board/`](hardware/front_panel_board/README.md) | small front board with the pad switch, the headphone level switch and the level meter: designed, not built |
| [`sim/`](sim/) | 14 ngspice decks with limits, and a Monte Carlo simulation of the part tolerances |
| [`firmware/`](firmware/README.md) | source, build script, tests and ready UF2 files |
| [`jlcpcb/`](jlcpcb/order_settings.md) | Gerbers, parts list and placement file for JLCPCB |
| [`paper/`](paper/) | the paper and its LaTeX source |
| [`data/`](data/README.md) | recordings, analysis scripts and simulation results of the paper |
| [`CLAUDE.md`](CLAUDE.md), [`.claude/agents/`](.claude/agents/), [`reviews/`](reviews/) | the rules for the agents and the reviews of each step |
| [`docs/design_sessions/`](docs/design_sessions/index.html) | the complete sessions with the agents, as HTML pages ([readable on the project page](https://people.ee.ethz.ch/~atuzlak/ai-hardware/sessions/)) |

**Open.** Open `hardware/bass-interface.kicad_pro` with KiCad 10 or newer. A few 3D models are missing in the 3D view, see [THIRD_PARTY.md](THIRD_PARTY.md); the board itself is complete.

**Simulate.** Install ngspice (45 or newer), then run `cd sim && bash run.sh *.cir`. The limits are in `sim/limits.json`; `python3 scripts/check.py schematic`, run from the top folder, compares the results with them and runs the electrical rule check. The Monte Carlo simulation is described in [`sim/validation/README.md`](sim/validation/README.md).

**Firmware.** `firmware/release/` contains ready UF2 files. A new board appears as a USB drive: copy `bass-interface-prototype-v1-fw2.0.0.uf2` onto it. To build it yourself, run `bash firmware/build.sh`; it downloads about 1.5 GB of tools into `firmware/.deps/`. Details: [`firmware/README.md`](firmware/README.md).

**Order.** Follow [`jlcpcb/order_settings.md`](jlcpcb/order_settings.md). These are the files my boards were made from. Check stock, and check the position and rotation of every part in the preview. The through-hole parts are ordered separately (`jlcpcb/loose_parts.csv`).

**Assemble and test.** [`docs/09_assembly_guide.md`](docs/09_assembly_guide.md) and [`docs/10_test_plan.md`](docs/10_test_plan.md). Supplies first, then the DC voltages at the outputs, then sound.

The design documents were written by the agents before the boards were ordered. Where they say "nothing has been built or measured yet", that was true then; the measured values are in this file, in the paper and in `data/`. They also refer to files that are not part of this repository, for example a case, order records and large renders; the earlier design version they mention is described below. For the same reason `scripts/check.py enclosure` (and with it `final`) fails here, `architecture` misses two files about the case and `docs` misses the renders; the other checks do not need these files. `scripts/phase.py`, which tracked the progress of the agents, does not run here.

## How it came to be

| Date (2026) | Step |
|---|---|
| 12 Nov | Workflow set up (`CLAUDE.md`, agents, checks); a first design run with a more expensive specification starts |
| 12–20 Nov | First run: architecture, schematic with simulations, firmware, a four-layer board, an order package and a milled case, estimated at about CHF 280 per unit. Saved as `premium-v1`, never ordered |
| 20 Nov | Specification rewritten to put cost first (`SPEC.md`); the second run starts from the first run's files and reuses what fits |
| 20–23 Nov | Second run: architecture, schematic with simulations, board, firmware, JLCPCB package and documents; project-wide review passed |
| 24–26 Nov | Preparation for the order: two decoupling capacitors moved to the RP2040 pins, measurement tools, Monte Carlo simulation, an independent pre-order check |
| 27 Nov | Boards and parts ordered (JLCPCB, LCSC) |
| 11–14 Dec | Through-hole parts soldered, first power-up, measurements |
| 15 Dec | Paper and data published |

![How the design was made. Top: the loop every design phase went through, from the specification over the phase agent and the automatic checks to an independent review, with failed reviews sent back. Bottom: the timeline of both design runs and the preparation of the order, one bar per phase, with the review results and the author's inputs.](docs/figures/workflow.png)

Each step is documented where it happened: the decisions with their reasons in `DECISIONS.md` (the first run's log is in the tag below), the reviews in `reviews/`, my 18 inputs from the second run on in `data/design_process/inputs_18.csv`, and my inputs during the first run in [`docs/design_history/`](docs/design_history/README.md).

The complete sessions with the agents, from the first run to the preparation of the order, are in [`docs/design_sessions/`](docs/design_sessions/index.html); GitHub shows them as source code, so they are also [readable on the project page](https://people.ee.ethz.ch/~atuzlak/ai-hardware/sessions/). Private details are blacked out, and content of third parties (web pages, data sheets) is replaced by a note with its source. I drafted the specification and the workflow rules with the help of Claude chat; those conversations are not published.

### Earlier design version

The agents did not start from nothing. A first design run with a more expensive specification produced the version `premium-v1`, estimated at about CHF 280 per unit; it was never ordered, built or measured. The specification was then rewritten to put cost first, and the second run, which produced prototype v1, started from those files and reused what fitted. The design files refer to that version as the git tag `premium-v1`.

To make the design process reconstructable, it is in this repository as that tag: [`premium-v1`](https://github.com/atuzlak/bass-interface/tree/premium-v1), or `git checkout premium-v1`. It is a snapshot of the files of 2026-11-20 without the history, with the same exclusions as this branch (3D models and footprint data of unclear licence). Its own specification, agent rules and reviews are included, and so is the milled aluminium case designed for that version, which was not ordered either.

## How to cite

Aleksandar Tuzlak (2026). *Can a current AI model design real hardware?* Preprint, Zenodo. <https://doi.org/10.5281/zenodo.25204622>

The paper and its data package (recordings, analysis scripts, simulation results) are archived there. GitHub also offers the reference under "Cite this repository" (from `CITATION.cff`).

## Licence

Hardware: CERN-OHL-S-2.0. Firmware and scripts: MIT. Texts, pictures and data: CC BY 4.0. Parts by others keep their own licences. Details: [LICENSE.md](LICENSE.md) and [THIRD_PARTY.md](THIRD_PARTY.md).

Author: Aleksandar Tuzlak
