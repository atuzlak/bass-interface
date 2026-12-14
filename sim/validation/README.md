# bass-(inter)face · prototype v1 — simulation vs measurement (`sim/validation/`)

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) |
| Document | `sim/validation/README.md` (phase sim_validation, round-1 preparation, 2026-11-24) |
| Serves | `docs/10_test_plan.md` §2–§5 (SPEC requirements 1–10, 12, 14, 18–21) |
| Status | **Nothing has been built or measured.** Every "measurement" in `out/selftest/` is SYNTHETIC |

The decks in `sim/` (unchanged) prove the design against `sim/limits.json`. This folder turns the same circuit into
the **quantities the bench measures**, in the units and file formats of the measurement kit
(`docs/measurements/`), adds **Monte Carlo tolerance bands**, and compares a measured unit with them.

```sh
.venv/bin/python sim/validation/run_all.py            # full: nominal + 100 Monte Carlo units -> sim/validation/out/   (~25 min, 8 cores)
.venv/bin/python sim/validation/run_all.py --quick    # nominal + 10 units -> sim/validation/out/quick/  (~3 min)
.venv/bin/python sim/validation/compare.py docs/measurements/unit01            # -> unit01/sim_compare/report.md, plots/
.venv/bin/python sim/validation/selftest.py           # runs --quick, SYNTHETIC inside / outside units, checks verdicts
```

## 1. What is simulated

Every deck is generated from a template in `simval/decks.py` that copies the netlist of the schematic-phase deck
named below (values from `hardware/gen/design.py`), and runs with `ngspice -b`. Models: `sim/models.inc` (unchanged).
**Names are the schematic's designators** (C107, R509, `MQ401` = MOSFET Q401, `XU301C` = U301 section C …), so
`mc_components.csv` and an OUTSIDE row point at the real board part. Merged parts are `lump.R415_R418` /
`Rlump_R404_R405`, stand-ins `model.*`, set-up elements `Rgen`, `Rload_*`, `Cdec_*` (C-V11); the self-test checks
every name against a `kicad-cli` netlist export of `hardware/bass-interface.kicad_sch`.

| Group | Bench quantity (test-plan ID) | Netlist from | Output in `out/` |
|---|---|---|---|
| `ac` | frequency response bass input → line out (A7, Gain 0 / max), → headphones (A8, 32 Ω LOW / 300 Ω HIGH), → recording ch1 / ch2 (A9), → DI (A20); input impedance (A1), gains (A2, A3, A15, A19, A20-level) | `lf_response.cir`, `gain_stage.cir`, `input_buffer.cir`, `headphone_amp.cir`, `mute.cir` | `<TEST>__<path>__<cond>__fr.csv` (nominal, REW layout), `band__…__fr.csv` |
| `noise` | output noise density and integrated noise 20 Hz – 20 kHz, unweighted and A-weighted: EIN input shorted (A4) and 10 kΩ source (A5), line-out noise at Gain 0 (A12), headphone noise LOW 32 Ω (A17) | `input_noise.cir` + whole chain | `<TEST>__…__spectrum.csv` (REW RTA layout, Blackman-Harris 7), `band__…__density.csv` |
| `thd1k`, `thd31` | THD vs level at the line out (1 kHz, 31.25 Hz, Gain 0), clip point (THD 0.1 % and 1 %), headroom above ADC full scale (A6), max clean output (A12-maxout), model THD at +4 dBu (A10) and at 4 V RMS / 31 Hz (A11) | chain, transient | `thd_vs_level__line-l__{1khz,31hz}-gain-0.csv`, `band__thd_vs_level__…1khz….csv` |
| `hp` | headphone output power at THD 1 % into 32 / 150 / 300 Ω, HIGH, both channels, 31.25 Hz and 1 kHz (A16); levels and THD at digital full scale (A15) | `headphone_amp.cir` | `hp_power__hp-l__{32,150,300}r-high__31hz.csv` |
| `pop` | USB plug-in / pull pops, headphone-plug line mute timing, un-mute delay, supervisor thresholds at the connector (§5.3, §3.5) | `power_sequence.cir` | `pop__usb-plug-hp-plug-usb-pull__envelope.csv` |
| `dc` | DC offsets at the headphone jack and line out, HIGH / LOW step (A18) | `dc_offset.cir` | (scalars) |
| `supply` | start-up peak, rail settling, idle current at 5.0 / 4.5 V, idle power, currents with headphone loads (§2.2, §5.4), rails (§3.1) | `startup.cir` + headphone stage | `supply__startup-idle-5v0.csv` |

All scalar results: `sim_metrics.csv` (id, condition, unit, nominal, min, median, max, N, kind, allowance, test-plan
target), `sim_vs_targets.csv` (nominal and whole band against the limits of `docs/measurements/tools/targets.csv`),
`mc_runs.csv` (every unit), `mc_components.csv` (every drawn value), `run_info.json` / `.csv` (mode, runtime,
set-up, failures).

**Test set-up modelled** (command-line options of `run_all.py`; defaults): generator source impedance 100 Ω
(`--rgen`), 300 pF instrument cable into the bass input (`--cable-pf`), 300 pF measurement cables on the outputs
(`--out-cable-pf`), reference-interface input 10 kΩ ∥ 100 pF (`--rin-ref`, `--cin-ref-pf`), headphone loads with a
9.1 kΩ / 1 kΩ divider to the reference input. For the noise runs the generator is replaced by the shorting plug or
the 10 kΩ plug (no cable). Input impedance (A1) is that of the device behind the cable.

**Monte Carlo** (`simval/core.py`): resistors ±1 %, capacitors ±10 % (film, C0G, X7R), the 100 µF X5R parts ±20 %
(their own tolerance code M), electrolytics ±20 %, potentiometer tracks ±20 %, all uniform; op-amp and comparator
offsets Gaussian with σ = typical, clipped at the data-sheet maximum (`vos` parameter of the models); CJ431 ±1 %;
boost reference 1.230 … 1.246 V (rails follow); OPA1679 noise between the data-sheet curve and table figures;
NJM4556A quiescent current typical … maximum; supply-current loads between ⅔ × typical and maximum, converter
efficiency 78 … 86 %, VBUS path 0.15 … 0.26 Ω. A unit's draw depends only on (seed, run, part), so run *k* is the
same unit in every deck. The band = min … max over the nominal unit and all Monte Carlo units; the median is over
the Monte Carlo units. Full run: 100 units per metric; `--quick`: 10.

## 2. What is not simulated (data sheets and measurement only)

- **ADC and DAC** (PCM1808, PCM5102A): A13 dynamic range / THD+N, A14 playback path, A25 meter thresholds in dBFS,
  A26 loopback. The ADC inputs are simulated only up to the pin (A9), with the converter's digital high-pass as an
  ideal RC. Compare with the data sheets (99 dB(A), −93 dB, 112 dB) and RMAA.
- **USB and firmware**: enumeration, clocks, jitter (N3), USB whine (N5), DAC-side spurs (N4), suspend current.
- **Layout**: crosstalk between converters (N1), meter-into-monitor crosstalk (N2), ripple at the pins (§3.2), ground
  bounce, the 1.2 MHz boost converter (behavioural in `supply`, not switched).
- **Hum and ground loops** (N6, N7): mains coupling and set-up ground loops are not in any deck. A measured noise
  spectrum with 50 / 100 / 150 Hz lines will therefore be flagged OUTSIDE in the noise-density comparison; that is
  the intended finding.
- **Intrinsic distortion** of the op-amps: the macro-models show clipping, slew and current limiting, and the
  modelled junction capacitance of the open mute MOSFETs, nothing more. THD rows are of kind *floor*.
- **Pops**: the stages' real thump at power-up is unknown; `power_sequence.cir` puts a 1 V source behind each output
  resistor for the whole run. Pop rows are of kind *ceiling* (the model is pessimistic on purpose), and the pop
  envelope shows that source passing while the outputs are un-muted (not a pop).
- **Supply current**: the converter is behavioural (efficiency 78 … 86 %), the digital and converter currents are
  data-sheet values; the band spreads them between ⅔ × typical and maximum. It is a plausibility band, not a
  prediction.
- **Not swept**: mono L = R (A22, by construction), Mix leakage (A23), line mute depth (A24), meter (A25), DI source
  impedance (A20-Zout): the decks in `sim/` cover them. `report.md` lists **every** target of `targets.csv`: the
  simulated ones in the comparison table, all others in "Targets not compared with the simulation" with the reason.
- **ADC divider details**: the 100 pF at each ADC divider node and the BAV99 pin clamps are not in the chain deck
  (100 pF on 3 kΩ is a 0.5 MHz pole).

## 3. Model sources

| Part | Model | Source |
|---|---|---|
| OPA1679 | `OPAMP` macro-model in `sim/models.inc` (GBW 16 MHz, SR 9 V/µs, 4.0–4.5 nV/√Hz with 1/f, VOS 0.5 / 2 mV, input range, output swing vs load, current limit) | TI SBOS855 (read 2026-11-20) |
| NJM4556A | `NJM4556` (headroom 1.1 V + 25 Ω × I, 73 mA limit, 10 nV/√Hz, VOS 0.5 / 6 mV, IB 50 / 500 nA, IQ 4.5 / 6 mA per amplifier) | JRC / Nisshinbo data sheet Ver. 2011-06-08 |
| TL072, LM393, CJ431 | `TL072`, `COMP` / `COMPS`, `REF431` | ST / generic data sheets |
| AO3400A, AO3401A | VDMOS, typical and low-threshold corner | AOS data sheets |
| MMBT3904, SS8550, 1N4148, BAV99, B5819W | SPICE models in `sim/models.inc` | vendor / generic |
| Boost converter (TPS61085) and inverter | behavioural (output-voltage soft start, efficiency) | `sim/startup.cir`, TI data sheet |

Every model is behavioural and was written for this project from data-sheet figures; no vendor SPICE model is
used (see the header of `sim/models.inc`).

## 4. After the first measurement

1. Measure unit 01 with the measurement kit (`docs/measurements/README.md`) into `docs/measurements/unit01/`
   (REW exports in `raw/` named `<TEST>__<path>__<condition>__<kind>.txt`, meter readings in `manual.csv`, the
   gain to the line out in `device.toml` `params.ein_gain_db`, any divider in `params.path_gain_db`).
2. **Model your actual set-up**: measure the generator output impedance (open-circuit vs 600 Ω load) and look up
   the reference interface's input impedance; note the cable lengths (about 100 pF per metre). Re-run with them,
   e.g. `run_all.py --rgen 50 --cable-pf 200 --rin-ref 20000` (into a separate `--out` folder if the default
   bands should stay).
3. `compare.py docs/measurements/unit01` → `unit01/sim_compare/report.md`, `compare.csv`, `deviation__*.csv`,
   `plots/*.png`. Read the verdicts:
   - **INSIDE** / **WITHIN ALLOWANCE**: the unit behaves like the circuit with in-tolerance parts.
   - **OUTSIDE** on a *band* row: a wrong part value, an assembly fault, a set-up error (check the set-up first: cable,
     load, calibration, path gain), or a model error. Frequency-response rows flag individual frequencies; noise rows
     flag 1/3-octave bands (a line at 50 Hz is hum, N6; at 1 kHz or 48 kHz multiples, USB / DAC, N4 / N5).
   - **OUTSIDE** on a *floor* row (THD): above the test-plan limit; the model cannot predict intrinsic distortion,
     so the cause is a part, the layout or the reference interface (check its loopback THD+N first).
   - **OUTSIDE** on a *ceiling* row (pops): louder than even the pessimistic 1 V stand-in.
   - *target* rows (A2-half) are judged against the test-plan window only: the simulated value is one taper point.
   - **NOT SIMULATED**: the file or reading carries a condition that was not simulated (it is never judged against
     another condition's band). For `manual.csv` readings of metrics simulated under several conditions, add a
     `condition` column (`5v0` / `4v5` for 5.4-idle, `gain-0` / `gain-max`, `32r-low` / `300r-high`) or write the
     supply voltage with the value (`251 mA at 5.0 V`); A7-20kHz without a condition is taken at Gain max.
4. If the measurement shows a systematic model error (not a unit fault), correct the model in `sim/models.inc` or
   the template in `simval/decks.py` (never the targets), re-run the full simulation and record the change in
   `DECISIONS.md`. A deviation in the reference interface's own response is calibrated out in REW, not in the model.
5. `--strict` makes `compare.py` exit 1 on any OUTSIDE row (for scripted checks of units 02–05).

Allowances added on both sides of the band (measurement uncertainty, `simval/metrics.py`): frequency response
0.1 dB per point, gains 0.2 dB, noise / EIN 1 dB, noise density 1.5 dB per 1/3 octave, headphone noise 12 %, power
5 % (C-V13), levels 3 %, clip point 0.3 dB, offsets 0.3–0.5 mV, currents 5 %, timings 10–25 %, thresholds 30 mV.

## 5. Results of the full run (`out/`, 2026-11-24)

Nominal + 100 Monte Carlo units, 808 deck jobs, **2018 s** on 8 processes (Intel i7-8550U, 4 cores), no failed job,
two pop-deck runs (units 32 and 89) repeated with Gear integration (C-V09). Re-run in attempt 2 after the designator
rename (C-V11): every number identical to the attempt-1 run. 80 compared metrics, 30 curve files.
Full table: `out/sim_vs_targets.csv` (nominal and whole band against `targets.csv`).

| Test | Simulated nominal | Band (min … max, 101 units) | Target | Band vs target |
|---|---|---|---|---|
| A4 EIN, shorted, Gain max | −116.7 dBu (−118.8 dBu(A)) | −116.7 … −115.3 dBu | ≤ −115 dBu | PASS |
| A5 EIN, 10 kΩ | −111.3 dBu | −111.3 … −110.8 dBu | ≤ −109.6 dBu | PASS |
| A12 line noise, Gain 0 / dynamic range | −115.0 dBu / 129.7 dB | −115.0 … −113.5 dBu / 127.9 … 129.7 dB | ≤ −100 dBu / ≥ 110 dB | PASS |
| A17 headphone noise LOW 32 Ω | 2.44 µV | 2.43 … 2.46 µV | ≤ 5 µV | PASS |
| A7 line 10 / 30 Hz, Gain max | −0.070 / −0.007 dB | ≥ −0.10 / ≥ −0.010 dB | ≥ −1 / −0.25 dB | PASS |
| **A7 line 20 kHz, Gain max** | −0.44 dB | −0.60 … −0.30 dB | ≥ −0.5 dB | **MARGINAL** (pot +20 % with C107 +10 %) |
| A8 headphones 10 / 30 Hz / 20 kHz | −0.012 / −0.001 / −0.032 dB (300 Ω HIGH) | within 0.04 dB | ≥ −1 / −0.25 / −0.2 dB | PASS |
| **A2-max** gain | 40.18 dB | 38.85 … 41.29 dB | 39.5 … 41 dB | **FAIL at both edges** (pot track ±20 %; the test plan itself notes 38.8 … 41.2) |
| A6 headroom (1 kHz / 31 Hz) | 5.59 / 5.59 dB | 5.41 … 5.80 / 5.39 … 5.80 dB | ≥ 4.9 dB | PASS |
| **A12-maxout** (THD 0.1 %, line out) | +14.64 dBu | +14.45 … +14.84 dBu | ≥ +14.6 dBu | **MARGINAL** (rails with the boost tolerance) |
| A10 THD+N +4 dBu, 1 kHz (model) | 0.0012 % | 0.0012 … 0.0013 % | ≤ 0.01 % | PASS (floor; the open mute pair's junction capacitance) |
| A16 headphone power 32 / 300 / 150 Ω | 40.8 / 44.3 / 56.7 mW | 36.1 … 41.7 / 38.9 … 45.2 / 49.8 … 58.0 mW | ≥ 30 mW | PASS |
| A15 levels 300 Ω HIGH / 32 Ω LOW at full scale | 2.59 / 0.560 V RMS | 2.58 … 2.59 / 0.552 … 0.568 V | 2.5 … 2.7 / 0.5 … 0.6 V | PASS |
| A18 offsets HP / line | – | ≤ 4.2 mV / ≤ 3.1 mV | ≤ 25 / 10 mV | PASS |
| §5.3 pops plug-in HP / line, pull HP / line | 10.6 / 13.2 / 10.0 / 0.07 mV | ≤ 10.7 / 14.4 / 10.1 / 0.10 mV | ≤ 30 / 30 / 30 / 0.3 mV | PASS (ceiling) |
| §5.3 un-mute delay, mute after pull, line mute in / out | 1.02 s, 0.30 ms, 2.4 ms, 92 ms | 0.91 … 1.13 s, ≤ 0.35 ms, ≤ 2.7 ms, 83 … 101 ms | as the test plan | PASS |
| **§3.5 supervisor at the connector, falling / rising** | 3.95 / 4.19 V | 3.91 … 4.03 / 4.14 … 4.27 V | 3.93 … 4.02 / 4.18 … 4.27 V | **FAIL / MARGINAL**: the window is narrower than the ±0.09 V threshold tolerance the same test-plan line states |
| **§3.1 +8V2 / −7V8 at idle** | 8.25 / −7.82 V | 8.09 … 8.41 / −8.01 … −7.67 V | 8.1 … 8.4 / −8.0 … −7.7 V | **edges outside by ≤ 0.03 V** (boost ±2.4 %; rails scaled, C-V03) |
| Idle current 5.0 V / 4.5 V, idle power | 255 / 275 mA, 1.27 W | 239 … 316 / 258 … 342 mA, 1.19 … 1.58 W | ≤ 382 mA | PASS |
| Currents at 4.5 V: LOW 32 Ω FS / HIGH 150 Ω FS / 300 Ω clip / 150 Ω clip | 353 / 350 / 339 / 379 mA | ≤ 424 / 421 / 409 / 452 mA | ≤ 500 mA (150 Ω clip: record) | PASS |
| Start-up peak, rails settled | 385 mA, 0.66 s | 349 … 445 mA, 0.59 … 0.73 s | ≤ 500 mA, ≤ 1.0 s | PASS |

The marked rows are not design failures found here for the first time: they show that some test-plan windows are
**narrower than the spread of in-tolerance parts** (A2-max, §3.1, §3.5) or sit at the edge of it (A7-20kHz at Gain
max, A12-maxout). A real unit outside those windows but inside the Monte Carlo band is a healthy unit; `compare.py`
reports both views (band verdict here, target status in the measurement kit's `results.md`). The limits were not
changed (CLAUDE.md); the observation is reported to the orchestrator for `docs/10_test_plan.md`.

## 6. Files

| File | Purpose |
|---|---|
| `run_all.py` | orchestrator: groups × units in a process pool, aggregation, CSV output |
| `compare.py` | simulation vs a measured device folder, via `docs/measurements/tools/bifmeas` (readers, metrics, calibration, path gain); no second REW / RMAA parser |
| `selftest.py` | `--quick` run, read-back of the sim files through bifmeas, SYNTHETIC inside / outside devices, verdict checks |
| `simval/core.py` | tolerance draws, deck templating, ngspice runner, coherent FFT |
| `simval/decks.py` | deck templates and the set-up |
| `simval/tasks.py` | one simulation task per group and unit; metric names = `targets.csv` IDs |
| `simval/metrics.py` | unit, kind and allowance of every metric |
| `simval/designators.py` | traceability guard: deck and token names against the schematic netlist (C-V11) |
| `simval/rewcsv.py` | CSV writers in the REW text-export layout |
| `out/` | full run (kept in git, with `run_all_full.log`); `out/quick/` and `out/selftest/` are regenerated by the self-test and git-ignored (`.gitignore`) |
