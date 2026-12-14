# Review: phase `sim_validation` (round-1 preparation, attempt 2)

Reviewer: independent senior reviewer, 2026-11-24.

Scope:
- the attempt-2 state of `sim/validation/`, including the new `simval/designators.py`;
- the regenerated full run in `out/`;
- DECISIONS.md C-V11…C-V15;
- `docs/00_assumptions.md` AV1–AV3 and `docs/11_risks.md` V1–V4.

Nothing has been built or measured. Every "measured" device below is SYNTHETIC.

## How I checked (attempt 2)

### Phase check
I ran `.venv/bin/python scripts/phase.py check sim_validation` myself: **6/6 PASS**, self-test **82/82**, exit 0.

### Unchanged files
`git status` and `git diff HEAD` show no change to any of these:
- `SPEC.md`, `scripts/`
- `sim/*.cir`, `sim/models.inc`, `sim/limits.json`
- `docs/10_test_plan.md`, `docs/measurements/`

### Designators (M1), checked independently of the phase's own guard
1. **Value check.** I rendered all 12 nominal decks with `designators.all_decks()`. I compared every designator-named element against my own attempt-1 `kicad-cli` netlist export (`scratchpad/nl.json`). All element and token names exist in the schematic with matching values.
2. **Net-consistency check.** This is stronger than the phase's value-only guard. Every deck node must map to one schematic net across all the R / C elements named after board parts. Result: no conflict in the AC, noise, THD, DC or pop decks. The only conflicts are deliberate:
   - The headphone and supply decks drive both channels from one `vol` source, so VOL_L and VOL_R are tied.
   - `C715` in the supply deck: see m-a.
3. **Semiconductors and IC sections, checked by hand against the netlist:**
   - U802A / B and U803A / B: inputs and outputs on the right pins, e.g. U802A in+ = VB_DIV, in− = VREF, out = PWR_BAD_N.
   - Q801–Q805: C / B / E on the right nets.
   - D801, D803, D705: right orientation.
   - MQ401 / 402, MQ501 / 502; U301C is the volume follower (pins 8 / 9 / 10).
   - U801 is the CJ431.
   - All correct.
4. **Leftover legacy names.** No legacy name (R716 / R717 / R718 / R720 / R722 / R724 / R725, C716 / C721 / C724 / C730, U804) is left in `out/*.csv`, `run_info.json`, the log, the README or the code. The only place they remain is the `LEGACY_DRAW_KEYS` map itself.
5. **The `mc_components.csv` header** now carries the schematic names: C107–C109, R509–R513, C505 / C506, R601–R604, C602 / C604, R303, R305–R310, C305 / C306, C501 / C502, C403–C405, R708 / R709, R711–R714, C722 / C725 / C731, U802A…U803B. Merged parts appear as `lump.*`, `model.*`, `load.*`.
6. **`LEGACY_DRAW_KEYS`.** It has no two new names mapped to one legacy key. Computing the effective draw key of every one of the 152 names gives exactly two shared keys:
   - `R401` with `lump.R401_R402`;
   - `R408` with `lump.R408_R409`.

   In each pair the lump is a merged element that contains the real resistor, in another deck, so the correlation is physically reasonable. It is the same as attempt 1.

### Is the full run really regenerated?
- `out/` files are dated 14:31, and `run_info.json` is dated 2026-11-24 14:31.
- The Gear-retry messages now name `ao3400a-instance` of `MQ501`.
- The values I recorded in attempt 1 are reproduced exactly:

  | Metric | Value (band) |
  |---|---|
  | A4 | −116.7393 (−116.7393 … −115.2728) dBu |
  | A2-max | 38.85059 … 41.28919 dB |
  | A16-32 | 36.12589 … 41.73183 mW |
  | 5.4-idle | 238.69 … 316.33 mA (5v0) and 258.03 … 341.67 mA (4v5) |
  | A1-1kHz | 1.140921 … 1.293861 MΩ |
  | A12-DR | 127.94 … 129.66 dB |

- n_mc is 100 per metric in `out/` and 10 in `out/quick/`.
- The only kind change is A2-half → `target`, which is what C-V11 claims.

### Guard foolability
I probed `check_names` and `check_netlist` with names of the right value but the wrong part:
- `R301` 1 M placed on the node where R307 belongs;
- 680 Ω parts R106 / R109 / R501 interchanged.

**Both pass the guard.** The guard compares values only, so a same-value swap is invisible to it (see m-b). With my net-consistency check, no such swap exists in the current decks. The guard does flag stale names that do not exist on the board or carry a wrong value: the self-test checks this with C103, R720 and U804.

### Adversarial devices re-run
I re-ran my attempt-1 cases plus new ones, built from the full-run `out/` bands with `selftest.make_device` (scratchpad `rv/adv.py`, not in the repo):

| Case | Attempt 1 | Attempt 2 |
|---|---|---|
| C107 47 p (A7 gain-max HF droop) | curve OUTSIDE | curve OUTSIDE ✅ |
| 41 kHz pole on A8 300 Ω HIGH | OUTSIDE | OUTSIDE ✅ |
| FR `A8__hp-l__32r-high__fr` with −6 dB notch | **no curve row** | curve row and A8-10Hz / 20kHz / 30Hz / peak all **NOT SIMULATED** with "condition 32r-high (simulated: 300r-high, 32r-low)" ✅ |
| A16-32 at 80 % / 81 % (33.0 mW) / 94 % | OUTSIDE / WITHIN ALLOWANCE / – | OUTSIDE / **OUTSIDE** / INSIDE ✅ |
| 5.4-idle manual without a condition | INSIDE against the union band | **NOT SIMULATED**, with the instruction to add a `condition` column ✅ |
| 5.4-idle +10 % with `condition` = 5v0 | – | INSIDE against the 5v0 band 239…316 mA. Correct: the supply band is a documented plausibility band |
| "291 mA at 5.0 V" in the measured cell | – | parsed as 5v0, judged against the 5v0 band ✅ |
| A7-20kHz manual −0.1 dB | INSIDE against the union band | judged at gain-max: **OUTSIDE** (0.20 dB beyond) ✅ |
| A15-300HIGH +6 %, 5.3-unmute +30 % | OUTSIDE | OUTSIDE ✅ |
| A2-half 31 dB / 22 dB | – | OUTSIDE / CONSISTENT (test-plan window 20…30 dB) ✅ |

### Report coverage (m4)
All **163** IDs of `targets.csv` appear in the self-test's `inside/sim_compare/report.md`. Missing: none (checked by script).

### 5 % headphone-power allowance (m3)
C-V13 adds up the worst cases:
- load resistor ±0.5 %;
- true-RMS meter at 31 Hz ±1 % of reading, i.e. ±2 % in power;
- the THD-1 % point repeatable to ±0.1 dB, i.e. ±2.3 % in power (10^(0.2/10) = 1.047).

The sum is 4.8 %. The arithmetic is right, and the assumptions are reasonable for a hand-set THD-1 % point at the steep clipping knee. A linear sum of worst cases is the conservative choice; RSS would give 3.1 %. The justification holds. It does not cover macro-model error in the NJM4556A output swing, but README / AV3 already present OUTSIDE as "look here", not as a verdict on the unit.

### LM393 offset (my attempt-1 observation)
onsemi's LM393 family data sheet (LM393/D) gives V_IO ±1.0 mV typical, ±5.0 mV maximum at 25 °C. The product page gives a 5.0 mV maximum for LM293/393 and 2.0 mV for LM393A. I read these from data-sheet mirrors and the onsemi product page, not the official PDF.

C-V03 and the README still state "σ = data-sheet typical … LM393 2 / 5 mV". For the fitted LM393DR2G, 2 mV is twice the typical, so the label is wrong (m-c). The effect is negligible and conservative:
- 2 mV at the comparator, divided by the 56k / (33k + 56k) = 0.629 divider, is about 3 mV at the +5V node;
- that is small against the ±0.09 V tolerance in V1 and the §3.5 band of 3.91…4.03 V.

V1's statement stays true.

## Requirement table (attempt 2)

| Requirement (brief / SPEC) | | Evidence |
|---|---|---|
| `run_all.py`, `--quick`, `ngspice -b`, CSVs in `out/` in the kit's units and format | ✅ | unchanged since attempt 1; bifmeas read-back in self-test step 2 |
| FR into headphones and line outs with the set-up modelled (generator Z, 300 pF cable, reference input Z) | ✅ | `decks.Setup`, AV1 |
| Noise density, integrated noise and EIN, unweighted and A-weighted | ✅ | recomputed in attempt 1; values identical in attempt 2 |
| THD vs level, clip point, headphone power 32 / 150 / 300 Ω, pops, supply current | ✅ | unchanged results |
| Monte Carlo R ±1 %, C ±10 %, electrolytics ±20 %, op-amp offset; 100 full / 10 quick; min / median / max | ✅ | `sim_metrics.csv` n_mc 100 / 10; draws identical to attempt 1 |
| `compare.py` with overlay, deviations, flags, PNGs, report table; uses bifmeas | ✅ | adversarial table; no silent drop, no union band |
| `selftest.py` checks in-band and out-of-band verdicts | ✅ | 82/82, including the guard (2b) and my adversarial cases (step 5) |
| README: simulated / not simulated, model sources, use after the first measurement | ✅ | README §1–§4; allowance list updated (5 %) |
| Decks faithfully reproduce the schematic (values, topology, **designators**) | ✅ | value and net-consistency checks above |
| `sim/*.cir`, `limits.json`, `docs/10_test_plan.md`, `scripts/`, `SPEC.md` unchanged | ✅ | git |
| Nothing presented as measured; synthetic labelled | ✅ | banners, `synthetic = true`, "SIMULATION" CSV header |
| V1–V4 truthful; limits not changed | ✅ | V2 now names C107; numbers match `sim_vs_targets.csv` |
| Decisions recorded with alternatives (C-V11…C-V15), cost unchanged | ✅ | DECISIONS.md |

## Findings (attempt 2)

No blocker or major findings. Attempt 1's M1 and m1–m5 are fixed and verified (history below).

### m-a (minor): the supply deck's soft-start model capacitor carries the designator `C715`

`C715 vc 0 470n` sits in a behavioural RC to ground, together with `model.R_ss` (2 × R710). On the board, C715 is the 470 n feed-forward capacitor between BOOST_FF and BOOST_FB. The value matches and the tolerance belongs to that part, so the simulation is fine. But it is the one designator-named element whose nodes do not correspond to the board, which is what the `model.*` convention of C-V11 exists for.

**Fix:** rename it `model.C_ss` (draw key unchanged) and keep the comment that it represents C715.

### m-b (minor): the designator guard checks values only

`check_names` and `check_netlist` accept a name of the wrong part if its value is within 2 %. Same-value parts are common: 1 M, 680 Ω, 100 k, 10 k. For example, `R301` on the R307 node passes. Today's decks are correct (my net-consistency check), but the guard will not catch such a regression.

**Fix:** add a connectivity check to step 2b. Map deck nodes to schematic nets through the two-terminal elements with designator names, and require a consistent mapping. Use an allow-list for deliberate merges: the shared `vol` drive and the `model.*` elements.

### m-c (minor): the LM393 offset σ is labelled "data-sheet typical" but is twice the onsemi typical

C-V03 and the README list "LM393 2 / 5 mV". The fitted onsemi LM393DR2G is specified at ±1.0 mV typical, ±5.0 mV maximum. The effect is only about 3 mV at the +5V node and makes the band wider, so it is conservative.

**Fix:** use σ = 1 mV with the onsemi source, or keep 2 mV and state it as a deliberate margin.

### Observations
- `R401` and `R408` share their draw with the lump that contains them in the supply deck (`lump.R401_R402`, `lump.R408_R409`). This is physically sensible and identical to attempt 1. No action needed.
- Measurement_kit minors m6 / m7 remain open in that phase. They do not affect the simulation files, which use the exact window name.

## History

### Attempt 1: FAIL

| Finding | Attempt 1 | Status in attempt 2 |
|---|---|---|
| **M1** (major) | 40 of 111 toleranced tokens carried legacy designators naming different or non-existent board parts (C103 / C104 / C105, C501 ↔ C502, C503, R511–R515, R603 ↔ R607, C601 / C603, R305–R314, C303 / C304, C405, R411, R413, R716 / R717 / R718 / R720…R725, C716 / C721 / C724 / C730, U803.vref); `R408` reused at 6.8 k and 8.6 k | **Fixed**, verified by value check, net-consistency check, semiconductor pin check and output scan; `NameClash` guard added |
| m1 | FR / noise files with an unsimulated condition silently dropped | **Fixed**: NOT SIMULATED / NOT COMPARED / NOT EVALUATED rows (verified with the notch file) |
| m2 | manual readings judged against the union of conditions | **Fixed**: per-condition judgement, optional `condition` column, "at 5.0 V" parsing, A7-20kHz at gain-max (verified) |
| m3 | 10 % headphone-power allowance passed 81 % of nominal | **Fixed**: 5 % with a worst-case-sum justification; 81 % is now OUTSIDE (verified) |
| m4 | targets missing from `report.md` | **Fixed**: all 163 listed (verified by script) |
| m5 | A2-half band from an untoleranced taper point | **Fixed**: kind `target`, 20…30 dB window (31 dB OUTSIDE, 22 dB CONSISTENT, verified) |

In attempt 1 the following were already verified and remain valid:
- fidelity of topology and values against the schematic;
- the Monte Carlo distributions;
- the noise, EIN and A-weighting maths (recomputed to 0.01 dB);
- bifmeas read-back;
- truthfulness of V1–V4;
- unchanged protected files.

Attempt 1 verdict: `FAIL` (M1).

## Summary

Every attempt-1 finding is fixed, and I verified each fix with my own tools rather than the phase's:
- the netlist-based value and net-consistency checks;
- the adversarial devices;
- a script over the report.

The full run was really regenerated under the new names and reproduces the reviewed attempt-1 results exactly. The 5 % allowance is justified. The remaining three minors (a model capacitor carrying a designator, a value-only guard, the LM393 σ label) do not affect any result or verdict. They should be cleaned up the next time this folder is touched.

VERDICT: PASS
