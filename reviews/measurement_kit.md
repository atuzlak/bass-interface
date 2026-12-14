# Review: measurement_kit (round-1 preparation)

Reviewer: independent senior reviewer · 2026-11-24 · bass-(inter)face prototype v1

Scope: `docs/measurements/` (README, templates, tools incl. `bifmeas`, `selftest.py`, `example_unit00/`), DECISIONS.md C-M01..C-M12, `docs/toolchain.md` §9, `docs/00_assumptions.md` §11 (AM1–AM3). The pcb_fix changes are already committed and are not part of this review.

## History

| Attempt | Verdict | Findings |
|---|---|---|
| 1 | FAIL | **B1** spur metrics treated hum / whine as the "test tone" and deleted it (N6 hum at −80 dBu read −142.8 dBu PASS; N5 whine at −95 dBu read −147.2 dBu PASS). **B2** noise files with a strong line were silently dropped (A12 with a hummy line-r read PASS). **M1** THD+N with Hann on a non-coherent tone read about 0.26 % instead of 0.005 % (false FAIL on A14 / A11-ch1). **M2** the headphone 10:1 divider was ignored (A17 20 dB optimistic). m1 inconsistent A13 file name; m2 three test-plan rows missing; m3 short-plan scope; m4 RMAA A-weighted THD+N against an unweighted limit; m5 reference floor only 8 dB below A17 |
| 2 | PASS (this review) | all attempt-1 findings fixed and verified independently; three new minors (m6–m8) |

## Checks run (attempt 2)

- `.venv/bin/python scripts/phase.py check measurement_kit`: **6/6 PASS**, self-test **102/102**.
- `git diff HEAD --stat -- scripts SPEC.md sim`: **empty**, so `sim/limits.json` is unchanged.
- `git status`: the measurement_kit changes are uncommitted as described (`DECISIONS.md`, `docs/00_assumptions.md`, `docs/toolchain.md`, `docs/measurements/`).
- I re-ran my own attempt-1 scratch tests (t1, t2) and added new adversarial tests:
  - t4: windows × coherent / off-bin tones and window-name variants.
  - t5: a fresh unit folder made with `new_device.py`, with 13 crafted BH7 / Hann spectra, evaluated with `unit_report.py`.

## Requirement table

| Requirement (phase brief / CLAUDE.md) | Status | Evidence |
|---|---|---|
| README: step-by-step workflow | ✅ | §0 quick start, §4 table per test-plan section |
| README: equipment (reference interface, REW, RMAA, USB meter, 32 / 300 Ω loads, scope, TinySA + near-field probes) | ✅ | §1. Reference floor now ≤ −114 dBu, and A17 is called "typically reference-limited" |
| README: setting levels, incl. divider handling | ✅ | §3.5: high-level headphone tests go through the divider and `[params.path_gain_db]`; A17 / N5 headphone tests go without it. `templates/setup.md` row says the same |
| README: REW exports (FR, spectrum, distortion) and RMAA | ✅ | §5 (BH7 required for THD / THD+N / spurs), §6.1 |
| README: file naming | ✅ | §6.2. A13 name now `A13__rec-ch1__ref-to-inst__rmaa.htm` in README, example and results (m1 fixed) |
| README: fair comparison; ASR as orientation only | ✅ | §2. Set-up mismatch WARNING; external data never marked best (self-test) |
| `templates/setup.md` | ✅ | BH7 and divider ratio rows added |
| `templates/results.md`: every test-plan target, limits faithful | ✅ | 163 rows. The 160 rows checked in attempt 1 are unchanged apart from scope and the A13-THDN source order. The 3 new rows are checked below |
| `templates/comparison.md` (bass-(inter)face + 3 devices) | ✅ | unchanged, regenerated |
| tools: (a) import, (b) results / plots, (c) comparison, technically correct | ✅ | B1, B2, M1, M2 fixed and reproduced (table below) |
| Existing libraries used | ✅ | pandas `read_csv` / `read_html`, numpy, matplotlib, tomllib |
| `selftest.py`: synthetic files in a temp folder, exit 0 | ✅ | 102 checks, including hum, whine, a hummy multi-file target, off-bin Hann / BH7 and a divider case |
| `example_unit00/` clearly SYNTHETIC; nothing presented as measured | ✅ | banners, `synthetic = true`, raw headers, watermarks. No unit01 data. One deliberate FAIL (A8-20kHz), explained |
| "prototype v1" marking | ✅ | README, templates, reports, plots |
| Decisions / toolchain / assumptions | ✅ | C-M08..C-M12; AM2 updated (≤ −114 dBu) |
| scripts/, SPEC.md, sim/limits.json unchanged | ✅ | git diff empty |

## Verification of the attempt-1 fixes

| Finding | Independent test (my own spectra, not the kit's synth) | Result |
|---|---|---|
| B1 | N6: 50 Hz hum at −80 dBu (limit −90) | **−80.14 dBu FAIL** (at 50 Hz) ✅ |
| B1 | N5: 1 kHz whine at −95 dBu (limit −105) | **−95.22 dBu FAIL** ✅ |
| B1 | N4: two files. Silence with a 1 kHz line at −95 dBu; `10khz-m1dbfs-tone` with the declared 10 kHz stimulus | silence file **−95.21 FAIL**; tone file −141.7 with "stimulus 10000 Hz and harmonics excluded" stated; worst file wins ✅ |
| B1 | N1 (rec-ch1, dBFS): spur −100 dBFS (limit −110) | **−100.2 FAIL** ✅ |
| B2 | A12: line-l clean (−104 dBu) and line-r with 50 Hz hum (total ≈ −95.4 dBu) | **−95.38 FAIL**, "worst of 2", both files listed, largest line named ✅ |
| B2 / token parsing | A5 condition `10k-gain-max` (could be misread as a 10 kHz stimulus) | evaluated, not skipped: EIN −108 dBu FAIL (limit −109.6) ✅. The regex needs `hz`, so `10k`, `1k2-load` and `32r-low-short` are not stimuli |
| B2 / token parsing | condition `m1dbfs-tone` without a frequency | noise metrics raise CHECK ("names no frequency"). A14-noise selects `silence` files only, so OPEN is correct; THD+N still evaluated at the target frequency ✅ |
| M1 | THD+N with true value 0.00483 % (expected values from my own coherent reference): BH7 off-bin 1 kHz / 31 Hz / +100 ppm | 0.00482 / 0.00484 / 0.00484 % ✅ |
| M1 | Hann, rectangular, BH4 and flat top, off-bin | all refused with MetricError, "tone x bins off the bin centre … use Blackman-Harris 7" ✅ (no false FAIL) |
| M1 | Hann, rectangular, BH4 and flat top, bin-centred | 0.00483 % ✅ (REW FFT-friendly tones on the same clock keep working) |
| M1 | multi-file A10: BH7 file passes, Hann off-bin file refused | **CHECK**, with the passing value and "not evaluated" listed; the refused file is not dropped ✅ |
| M2 | A17: hp-l through a divider with `"hp-l" = -20.0` (reference reads −120 dBu, at load −100 dBu = 7.7 µV); hp-r direct 2.05 µV | **7.743 µV FAIL**, "path gain −20 dB removed" noted; hp-r 2.052 µV unchanged ✅ |
| M2 | is path gain applied twice? | Applied only in `targets._spectrum_dbu()`, once per absolute level. EIN = (dBu − path gain) − `ein_gain_db`; `noise_uv` derives from the same dBu; `spur_dbfs` and ratios (THD, FR) are untouched. Code read and the A17 numbers confirm a single application ✅ (but see m8 for the comparison plot) |
| m2 | new rows | **A6-swing** "≥ 5.85 V peak (+14.6 dBu)", source `vpk_lowrail`: test-plan A6 wording and limit. **A12-maxout** "≥ +14.6 dBu": test-plan A12 "max clean output (≥ +14.6 dBu)". The condition "THD+N 0.1 %" is the test plan's own "clean" criterion from A6, so not invented. **A16-150** "record (design 55 mW)": test-plan A16 "Also 150 Ω in HIGH", design 55 mW. No new or changed limits ✅ |
| m3 | 2.3-peak, 2.3-charge, 5.3-unmute | scope `all` ✅ |
| m4 | A13-THDN | `thdn_db@1000\|rmaa:thdn_dba`; the RMAA fallback is labelled "A-weighted RMAA value" in the notes and the condition ✅ |
| m5 | AM2 / README §1 | ≤ −114 dBu, A17 reference-limited rule ✅ |

Also re-checked: A-weighting, white-noise integration (−100.81 vs −100.80 dBFS), dBFS / dBV → dBu and the ENBW table, all unchanged and correct.

## Findings (attempt 2)

No blocker or major findings.

### m6: minor. Window-name lookup falls back to the wrong window for name variants

`rew.window_enbw()` does a first-match prefix search in dict order, so `"blackman"` (ENBW 1.727) wins over the longer keys:
- `"Blackman-Harris 7 term"`, `"Blackman Harris 7"` and `"Blackman-Harris-7 (BH7)"` all give **1.727** instead of 2.631.
- `"Blackman-Harris 4 term"` gives 1.727 instead of 2.004.

The effect is silent: noise integrates 1.8 dB too high, which is pessimistic but could false-FAIL A4, whose design margin is 1.6 dB. BH7 is also not recognised, so off-bin THD+N is refused as CHECK. The exact "Blackman-Harris 7" spelling the README prescribes works, and the error is in the conservative direction. AM1 / C-M07 already require cross-checking A4 against the REW screen on the first real export.

**Fix:**
- Normalise spaces and hyphens.
- Match the longest key first.
- Return None (CHECK, asking for `fft_window`) for anything ambiguous.
- Add a self-test case for name variants.

### m7: minor. The Hann coherence tolerance of 0.005 bin still lets some leakage through

A Hann tone 0.004 bin off-centre is accepted and reads THD+N 0.0063 % instead of 0.0048 %, i.e. about 0.004 % of added leakage. Near the 0.01 % limits of A10 / A14 that is a possible false FAIL. In practice REW's FFT-friendly tones on one clock are exactly centred, and cross-clock cases are far outside the tolerance and refused.

**Fix:** tighten to about 0.001 bin, or estimate the leakage from the offset and add it to the notes.

### m8: minor. The comparison noise-density plot ignores path_gain_db

`compare.py` (A12 noise-density overlay) converts with `to_dbu()` only, without `path_gain_db`. A device measured through an attenuator on its monitor output would plot too low. The metric table itself is correct.

**Fix:** subtract `targets.path_gain_db(d, fs[0])`.

## Summary

All four blocking and major findings of attempt 1 are fixed. I verified each one with independently generated spectra and with adversarial cases aimed at the new logic:
- name tokens that look like frequencies;
- tone files without a frequency;
- mixed valid and refused files on one target;
- path gain on one channel only.

Each case either gives the correct number or an explicit CHECK, and no file is dropped silently. Limits remain faithful to `docs/10_test_plan.md`, the example data is clearly SYNTHETIC, and `scripts/`, `SPEC.md` and `sim/` are untouched. The remaining minors (m6–m8) all err in the conservative direction or affect only a plot. They should be fixed before the first real unit is evaluated, but they do not block this phase.

VERDICT: PASS
