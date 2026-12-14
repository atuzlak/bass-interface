# Simulation method

All results of this part are **simulations**, not measurements. A simulated value has no measurement uncertainty; what is given instead is a **tolerance band**: how far parts inside their tolerance move the value.

## 1. What was simulated

The analog part of the device from the instrument input to the pins of the converters and to the analog outputs: input buffer, switchable input pad, gain stage, monitor mix and volume stages, line outputs, headphone amplifier, balanced DI output, peak-level meter, output mute switches with their supply supervisor, and the supply (plug-in inrush, start-up, generation and filtering of the two analog rails). The converters, the digital part, USB and the firmware are not simulated.

Two sets of simulations exist:

1. **Stage decks** (14 netlists, one per stage or question). Each runs the nominal circuit or a stated worst-case corner (rails at their low or high end, minimum-gain transistors, low-threshold switches, reduced capacitance) and checks its results against a limit file: 158 limits in total, 158 met when re-run for this paper.
2. **Tolerance analysis** of the quantities that are measured on the bench: the whole signal chain in one netlist, with the test set-up modelled (generator with 100 ohm source impedance, 300 pF cable at the input and at each output, 10 kohm parallel 100 pF load at the line output, resistive headphone loads; shorting plug or 10 kohm plug for the noise runs), simulated for the nominal unit and 100 Monte Carlo units.

| Stage deck simulates | Limits | Met |
|---|---|---|
| input buffer | 10 | 10 |
| input noise of buffer and gain stage | 4 | 4 |
| gain stage and input pad | 17 | 17 |
| peak-level meter detector | 15 | 15 |
| headphone amplifier | 23 | 23 |
| low-frequency response of all signal paths | 16 | 16 |
| output mute switches | 11 | 11 |
| power sequencing and mute timing | 16 | 16 |
| plug-in inrush current | 5 | 5 |
| supply start-up | 5 | 5 |
| converter input scaling and protection | 14 | 14 |
| DC offset budget of the monitor path | 8 | 8 |
| analog supply rail filters | 10 | 10 |
| negative supply rail generation | 4 | 4 |

## 2. Simulator

ngspice 45.2 (open-source SPICE), always in batch mode (`ngspice -b`), one process per netlist run. Analyses: AC small-signal (responses, impedances, gains), noise (output and input-referred density), transient (clipping, distortion by FFT over a whole number of periods, start-up, switching transients) and operating point (rails, offsets). Default simulator temperature (27 degC) unless a corner states another.

## 3. Models and their origin

No vendor SPICE model is used. Every active device is a behavioural model written for this project from figures of the manufacturer's data sheet:

- operational amplifiers: gain-bandwidth product, slew rate, input voltage noise including the 1/f region, offset voltage, bias current, input common-mode range, output swing as a function of load current, current limit, supply current (the output current is drawn from the supply pins);
- headphone amplifier: the same structure with its data-sheet output swing and current limit;
- comparators, shunt reference: threshold behaviour with supply dependence;
- MOSFET switches: typical and low-threshold corner; small-signal transistors and diodes: standard SPICE model cards;
- switching converter: behavioural (soft-start law of the output voltage and an efficiency figure), not switched; the converters' digital high-pass is an ideal first-order RC.

Consequence: distortion results show clipping, slew limiting, common-mode limiting and current limiting only. The intrinsic distortion of the amplifiers is not in the models, so simulated distortion is a lower bound.

## 4. Tolerance sampling (Monte Carlo)

- 100 units plus the nominal unit (n = 101 per quantity), fixed seed 20261124.
- independent draw per part and unit; a unit keeps its draws in every deck, so unit k is the same simulated unit for every quantity.
- Varied:
  - resistors: uniform, plus/minus 1 %
  - film, C0G and X7R capacitors: uniform, plus/minus 10 %
  - high-value ceramic and electrolytic capacitors: uniform, plus/minus 20 %
  - potentiometer track resistance: uniform, plus/minus 20 %
  - amplifier and comparator input offset voltages: Gaussian, sigma = data-sheet typical, clipped at the data-sheet maximum
  - voltage references: uniform: shunt reference plus/minus 1 %, converter reference over its data-sheet range (plus/minus 0.65 %)
  - amplifier voltage noise: uniform between the two data-sheet figures (noise curve and noise table)
  - headphone amplifier quiescent current: uniform, typical to maximum
  - supply currents of the digital parts and converters: uniform, two thirds of typical to maximum
  - converter efficiency: uniform, 78 % to 86 %
  - resistance of the supply input path: uniform, 0.15 to 0.26 ohm
- Not varied: temperature, the model parameters not listed above (for example gain-bandwidth product and slew rate), the potentiometer taper, the test set-up.
- **Band** = smallest to largest value over the nominal unit and all Monte Carlo units (not a confidence interval). The data file also holds the 2.5th and 97.5th percentiles, median, mean and standard deviation, and the number of Monte Carlo units inside the limit.
- The run behind the scalar results: 808 netlist runs, 34 min on 8 processes, 0 failed runs; 2 transient runs converged only after a change of the integration method (Gear instead of trapezoidal).
- For the curves of the recording path at both gain end stops and for the input-referred noise density the same units were simulated again for this paper (same templates, same seed; the gain of every unit agrees with the run on file).

## 5. How the quantities are derived

- Frequency response: level relative to the unit's own level at 1 kHz; corner frequencies by logarithmic interpolation of the -3 dB crossing (sweep 0.1 Hz to 1 MHz, 48 points per decade).
- Noise: density integrated from 20 Hz to 20 kHz, unweighted and A-weighted. The equivalent input noise in the main table is the output noise divided by the gain at 1 kHz (the bench method); the input-referred density and the row marked "frequency-resolved referral" use the gain at each frequency, which gives a value about 0.1 dB higher at maximum gain because the gain falls towards 20 kHz.
- Maximum level and headroom: the level at which the simulated distortion reaches 0.1 % (and 1 %), found by bisection; headroom is that level relative to the converter's full scale.
- Headphone power: both channels driven, level at 1 % distortion, 31 Hz and 1 kHz.
- Start-up: input current and rails after plug-in at 5.0 V with a behavioural converter.
- Switching transients: a 1 V source behind each output stands in for the unknown thump of the stages while the supplies move; the results are upper bounds.

## 6. What the simulation cannot show

- model error: every active device is a behavioural macro-model written from data-sheet figures, no vendor SPICE model
- intrinsic distortion of the amplifiers (distortion figures are lower bounds; they show clipping, slew and current limits only)
- board parasitics and layout: crosstalk, ground bounce, coupling of the switching converter (behavioural, not switched)
- the converters (ADC, DAC), USB, clocks and firmware: the analog path is simulated up to the converter pins
- hum, ground loops and interference from the test set-up
- temperature (all Monte Carlo runs at the simulator default of 27 degC), ageing, and the potentiometer taper
- correlation between parts of one reel: every part is drawn independently
- the real power-up thump of the stages: transients are upper bounds from a 1 V stand-in source

## 7. Bands that cross their limit

The nominal unit meets every limit. For 8 of the 70 quantities with a limit the tolerance band reaches beyond the limit, i.e. the limit window is narrower than the spread of in-tolerance parts:

| Quantity | Nominal | Band | Limit | Monte Carlo units inside |
|---|---|---|---|---|
| Gain at the maximum end stop (dB) | 40.18 | 38.85 to 41.29 | 39.5 to 41 | 65 of 100 |
| Line output at 20 kHz re 1 kHz, maximum gain (dB) | -0.44 | -0.60 to -0.30 | >= -0.5 | 83 of 100 |
| Maximum clean line output level (THD 0.1 %), 1 kHz (dBu) | 14.64 | 14.45 to 14.84 | >= 14.6 | 51 of 100 |
| Maximum clean line output level (THD 0.1 %), 31 Hz (dBu) | 14.63 | 14.43 to 14.84 | >= 14.6 | 43 of 100 |
| Positive analog rail at idle (V) | 8.25 | 8.09 to 8.41 | 8.1 to 8.4 | 97 of 100 |
| Negative analog rail at idle (V) | -7.82 | -8.01 to -7.67 | -8 to -7.7 | 92 of 100 |
| Supply supervisor threshold at the connector, falling (V) | 3.95 | 3.91 to 4.03 | 3.93 to 4.02 | 85 of 100 |
| Supply supervisor threshold at the connector, rising (V) | 4.19 | 4.14 to 4.27 | 4.18 to 4.27 | 75 of 100 |

