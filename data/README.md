# Data for "Can a current AI model design real hardware?"

Recordings, analysis, simulation results and design instructions for **bass-(inter)face prototype v1**, a USB audio interface for electric bass that was designed by AI agents from a written specification, manufactured and measured. The design itself (schematic, board, parts list, firmware, simulation input, manufacturing data) is at https://github.com/atuzlak/bass-interface.

Author: Aleksandar Tuzlak, atuzlak@ethz.ch, https://people.ee.ethz.ch/~atuzlak/

Paper and this package: https://doi.org/10.5281/zenodo.25204622

## What you can check with it

| Statement in the paper | Where |
|---|---|
| Every measured value and its uncertainty | `measurements/`: recalculate them from the recordings with one command |
| The simulated values, tolerance bands and the 158 limits | `simulation/` |
| What the author asked for, and the 18 inputs during the design | `design_process/` |

## Recalculate the measured values

Tested with Python 3.14:

```
cd measurements
pip install -r requirements.txt
python scripts/make_all.py
```

This reads `recordings/` and `data/bench_readings.csv` and writes `data/` (results, tables, curves) and `figures/`. `data/meas_method.md` describes the set-up, the analysis settings, the uncertainty budget and what the data do not support.

## Recordings

FLAC, 48 kHz, 24 bit, four channels. File name: device, start time, condition. `prototype` is bass-(inter)face prototype v1, `reference` a Focusrite Scarlett Solo (4th generation).

Channels of the prototype: 1 instrument after the gain control, 2 instrument before the gain control, 3 and 4 monitor mix left and right. Channel 1 of the reference is its instrument or line input.

- `right-output` and `left-output`: the line output of the prototype that was connected to its instrument input. The `internal` recordings compare both playback channels inside the device, without a cable.
- Conditions of the loops and of the recordings with shorted input: computer on battery, no charger and no external screen, one device connected at a time, prototype as an open board without a case.
- The three recordings that begin with `uncertainty-only` were made on another day. They give no value of the paper. The analysis uses them to see how well the end stop of the gain control and the noise at maximum gain are reproduced, and puts the result into the uncertainty.
- One unit of each device was measured.

## Voltages

`measurements/data/bench_readings.csv` holds the readings of a multimeter at the prototype (Metex M-3650): output levels, DC at the outputs and supply voltages, with the accuracy from its manual. The date of its last calibration is not known. The analysis uses the output level to express the recordings of the prototype in volts and dBu. No voltage of the reference was measured; its values in volts and dBu assume the published maximum input level within 1 dB.

## Simulation

Results only, calculated with ngspice 45.2. `results_with_tolerance_band.csv` holds the nominal value and the spread over 100 units with randomly varied parts, calculated on 24 November 2026, before the boards were ordered on 27 November. The three `mc_*.csv` files were calculated for the paper from the same 100 units. `limits_158.csv` holds the limits, set on 20 November, with the values; the names are the short names used in the project, and their last part is the unit. `method.md` describes the models and their limits.

## Design process

- `specification.md`: the specification, unchanged.
- `rules.md`, `start_instruction.md`, `agents/`: the rules for the AI agents at the start of the design. They contain general guidance on layout, for example to keep the input stage away from the switching converter. The author set them up with the help of a chat assistant.
- `agents_added_2026-11-24/`: three rules added after the design run. `pcb-fix.md` asks for two capacitors to be moved closer to their pins, as the reviewing agent had recommended.
- `inputs_18.csv`: everything the author sent to the agents during the design, with time and type. Automatic messages after a usage limit are not inputs of the author and are left out. Numbers 14 and 16 are the same text sent twice. A start 24 minutes before number 1, with the same text, was aborted and is not counted.

An earlier design by the same agents, for a more expensive version, was partly reused. Its inputs are not included.

The markers that the program puts around pasted text were removed from the inputs. Nothing else was changed in these files.

## Licence

Data and texts: CC BY 4.0. Scripts: MIT.

`SHA256SUMS` lists the checksum of every file.
