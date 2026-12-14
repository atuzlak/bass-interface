# bass-(inter)face · prototype v1 — Review of phase `architecture` (attempt 3, cost-first revision)

| | |
|---|---|
| Reviewer | independent reviewer subagent |
| Date | 2026-11-20 |
| Reviewed | revision 3 of the architecture documents (headphone stage reworked after N-B1; minor notes N-M1…N-M8) |
| Result | **PASS**: no blocking finding; 12 minor notes for later phases |

## 1. What was checked and how

- Re-read `SPEC.md` and the changed files: `DECISIONS.md` (C-008, C-015, C-044…C-046), `docs/00_assumptions.md` (A12, A21, A39, A49, A50), `docs/01_block_diagram.md`, `docs/02_architecture.md` (§1, §2, §5, §8, §11, §12, §16), `docs/02_parts_availability.csv`, `docs/03_enclosure_concept.md`, `docs/11_risks.md`, both `support/` scripts.
- `.venv/bin/python scripts/phase.py check architecture`: **9/9 PASS** (existence checks only).
- Re-ran `support/power_budget.py` and `support/cost_estimate.py`; both reproduce the documents. Recomputed by hand:
  - power bound per rail 9.0² / 400 = 203 mW and 8.6² / 400 = 185 mW, together 387 mW;
  - largest clean sine into 32 Ω: (8.6 − 0.9 − 2.8) / (1 + 200 / (π · 36.7)) = 1.79 V peak → 1.10 V RMS at the load, 38 mW; into 300 Ω 2.82 V RMS, 27 mW;
  - LOW 32 Ω full scale 307 mA typical; idle 226 / 350 mA;
  - cost: fees USD 48.68 with 11 Extended types, total CHF 282.35 = CHF 56.47 per unit, worst case CHF 66.60.
- Headphone stage, checked specifically (section 4): time constant, rail sag and ripple on a sustained 31 Hz note, SPL at realistic and at maximum level, supply rejection, fault bound with tolerances, resistor rating.
- Whole-architecture sweep for further cases of the N-B1 / B2 kind (a part outside its rating or its characterised load in a documented operating case). Every stage's load, every regulator's and transistor's dissipation, and the voltage ratings on VBUS and on the rails were gone through. Results are in section 5; nothing blocking was found.
- Public pages: JLCPCB part page for C2838125 (NJM4556AD, DIP-8, Extended: confirmed), TI's TPS61085 datasheet text via web search. A public copy of the NJM4556A datasheet could not be opened in this attempt; the 700 mW (DIP8) and 300 mW (DMP8) ratings rest on the search result of attempt 2, which quoted two datasheet revisions with the same figures.
- Process: the only file created during this run in the project tree that is an image, model, PDF, HTML or archive is `enclosure/out/mockup_concept.png`. No request to any internal interface.

## 2. Earlier findings

| Finding | Status | Evidence |
|---|---|---|
| B1 box | Resolved (attempt 2) | unchanged; first fallback is now JLCMC BR9204 `K106-11050-H7-L100`, USD 2.8115, inside the budget (C-046, A50) |
| B2 line mute | Resolved (attempt 2) | unchanged; closed line mute is in every headphone row |
| B3 headroom | Resolved (attempt 2) | unchanged except the headphone row |
| B4 front panel | Resolved (attempt 2) | unchanged |
| **N-B1 headphone amplifier dissipation and protection** | **Resolved** | NJM4556AD in DIP-8 with 100 Ω / 1 W and 470 µF in each supply rail. The power that can enter the stage is bounded at 387 mW for any load, signal, short or mono plug on a source that does not sag: 74 % of the 525 mW assumed at 50 °C. With the boost output 3 % high and the negative rail at 9.0 V the bound is about 430 mW, still inside. Each resistor sees at most 0.52 W in the model and 0.81 W if a rail were shorted outright, inside 1 W. The "nothing is damaged" and "short-circuit proof" wording is replaced by what limits the current (C-045); the polyfuse is described as board-fault protection only |
| N-M1 jack bodies at the board edge | Fixed (`03` §5 item 6, O17) | |
| N-M2 RS number | Fixed (829-5433) | |
| N-M3 in-budget fallback | Fixed (C-046) | |
| N-M4 marking band size | Fixed (65 × 20 mm) | |
| N-M5 bias-current offset | Carried as O13; maximum offset now given as 25 mV | |
| N-M6 rail tolerance | Carried as O14 | see R-M3 |
| N-M7 LOW / HIGH labelling | Carried as O15 | |
| N-M8 box check at the top of the pre-order list | Carried as O16 | |

## 3. Requirements

| Req | Result | Evidence |
|---|---|---|
| Phil. (bass first, analog feel, simple, compact, cost, branding, version) | ✅ | unchanged; CHF 56.47, worst case CHF 66.60 |
| Front / back panel definitions | ✅ | unchanged |
| 1, 2 Bass input, mono | ✅ | R-M2 for the gain-stage network |
| 3 Headroom | ✅ | 5.3 dB recorded design value; R-M3 |
| 4 Meter | ✅ | |
| 5 Full low end at the outputs, even at high volume | ✅ | section 4: no frequency-dependent loss; the sustained limit is the same at 31 Hz and at 1 kHz within 0.5 dB |
| 6, 7 Analog monitoring, standalone | ✅ | |
| 8 Headphones 32–300 Ω, loud and clean | ✅ | section 4: 108–115 dB SPL sustained with common headphones, in the range of commercial bus-powered interfaces; the reduction is recorded (A21, A39, P15) |
| 9, 10, 12 Line mute, line outputs, DI | ✅ | |
| 14 Pop suppression | ✅ | R-M5 |
| 15, 16, 17 USB audio | ✅ | |
| 18, 20 Always on, power banks | ✅ | |
| 19 USB-C sink, budget, solution | ✅ | within 500 mA worst case when idle, with music and with any sine on the matching gain setting (444 / 484 mA); outside that bounded at about 660 mA worst case, 500 mA typical; a TPS2553 is named as the way to close it |
| 21 Noise | ✅ | R-M4 |
| 22, 23, 24, 25 | ✅ | DIP-8 is a through-hole part on the top side |
| 26 Parts in stock, ≤ 15 Extended | ✅ | 11 machine-assembled Extended types. NJM4556AD: in the JLCPCB library (182), thin on LCSC; for five pieces with named alternates this is an acceptable recorded risk (P8), see R-M6 |
| 27, 28 | ✅ | |
| 30, 31 Box, panels | ✅ | |
| 33 Protection, safety | ✅ | bound by design, independent of polyfuse and supervisor |
| 34 | ✅ | |
| Tools, deliverables 1–3 | ✅ | C-044…C-046 complete in form; running cost table updated |

## 4. The headphone stage judged against requirements 5 and 8

- **Time constant.** 100 Ω × 470 µF = 47 ms, corner 3.4 Hz. A held bass note lasts seconds, so the reservoirs do not help it: the rails settle at V − 100 Ω × average current. The documents say this ("sustained is also what a held low bass note is").
- **Realistic loud listening.** 100 dB SPL sustained needs about 1.3 mW into a 32 Ω headphone of 99 dB/mW (0.2 V RMS, rail sag 0.5 V) and about 2 mW into a 300 Ω headphone of 97 dB/mW (0.77 V RMS, sag 0.2 V). Both are 11–15 dB below the clean limit. No distortion mechanism is active there.
- **Maximum sustained level.** 38 mW into 32 Ω at 99 dB/mW is about 115 dB SPL; 44 mW into 80 Ω at 96 dB/mW about 112 dB; 30 mW into 250 Ω at 96 dB/mW about 111 dB; 27 mW into 300 Ω at 97 dB/mW about 111 dB; an insensitive 55 Ω studio headphone at 91 dB/mW still reaches about 107 dB. That is "loud" by any hearing-safety measure and comparable to what bus-powered interfaces on the market deliver.
- **Low end specifically.** Above a few hertz the limit depends on the average current only, so it is the same for 31 Hz and 1 kHz. The one low-frequency effect is ripple on the reservoirs within a cycle: at 31 Hz the capacitor is 10.9 Ω, which gives about 0.27 V of ripple at the 32 Ω limit and lowers the clean limit there by about 0.5 dB (0.1 dB into 300 Ω). The script ignores it; it is small (R-M1).
- **Supply modulation.** 0.27 V of rail ripple through roughly 80 dB of supply rejection at 31 Hz is about 27 µV against 1.1 V of signal, −92 dB. Not audible. The slow rail movement with the signal envelope lies below 10 Hz and is rejected the same way.
- **What is given up.** A sustained full-scale tone at full volume in HIGH into loads below about 250 Ω clips, and with 300 Ω the margin at digital full scale is under 0.2 dB with maximum quiescent current. Every amplifier clips past its maximum; here the maximum is lower than in attempt 2 and it is stated.

Conclusion: the fix does not trade one SPEC failure for another. It lowers the maximum output to what the supply and the package can carry, and records that. A better arrangement at this cost was looked for and not found: smaller supply resistors lose the bound (39 Ω would pass over 1 W), a current-limit transistor pair bounds current but not dissipation, and a protected 5 V headphone IC cannot drive 300 Ω.

## 5. MINOR notes (none blocks; each names the phase that has to answer it)

| # | Req | Note | Fix |
|---|---|---|---|
| R-M1 | 5, 8 | The clean-output model uses an assumed 2.8 V between rail and output peak at every current and ignores the in-cycle ripple at 31 Hz. At 50–70 mA the NJM4556A probably needs more than 2.8 V, so the 16–32 Ω figures may come out 1–2 dB lower. The 700 mW rating was not read from the datasheet by the architect | Schematic (O2): read the Nisshinbo datasheet (rating, output swing against current, minimum supply voltage), simulate a 31 Hz tone, and correct the table of `02` §5.2 |
| R-M2 | 1, 3 | The gain stage is described as "×1…×100 with a 10 kΩ pot and a 100 Ω gain leg". In a non-inverting stage the current in the gain leg is the input voltage divided by the leg resistance. With the pot as a plain variable feedback resistor and a fixed 100 Ω leg, 0 dB gain at ADC full scale would ask 33 mA peak from the OPA1679, and 62 mA at 6.2 V: the same overload as B2. With the pot wired as a divider, as in premium-v1 (leg about 412 Ω at minimum gain), it is 8 / 15 mA | Schematic (add to O7): the feedback network must present at least 600 Ω to the gain-stage output at every pot position for 6.2 V peak; state the value in the level table |
| R-M3 | 3 | The +8.2 V rail is 9.0 V minus LC drop, minus the multiplier's base-resistor drop (470 Ω × 0.3–0.8 mA at 50 mA load) minus about 0.78 V base-emitter voltage: 7.8–8.0 V, before the boost converter's own ±3 %. Headroom is then 4.8–5.1 dB, not 5.3 dB | Schematic (O14): compute the rail at worst-case load and set the boost voltage so that the rail is 8.2 V at nominal, or record the lower headroom; `sim/limits.json` takes the low end |
| R-M4 | 21 | `02` §8.2 calls the TPS61085 "fixed frequency, forced PWM". The part has no forced-PWM mode; TI's datasheet says it skips pulses at very light load. That was the reason given for rejecting the MT3608. The load here is never below about 0.65 W, far above the skip region, so the conclusion holds, but the wording is wrong | Correct the wording; schematic phase states the minimum load against the pulse-skip threshold |
| R-M5 | 14 | At power-down the headphone amplifier keeps its supply for roughly a second from the 470 µF reservoirs while the stages in front of it lose theirs | Schematic (O4): the mute hold-up must outlast the reservoirs; simulate power-down with them |
| R-M6 | 26, Cost | The NJM4556AD is bought loose. LCSC showed 0–12 pieces; the 182 in the JLCPCB library are assembly stock. The alternates in P8 have no cost attached | JLCPCB phase: name the default plan B and cost it (for example JLCPCB through-hole assembly of this one part: one more Extended type plus the hand-solder fee, about CHF 1 per unit; or a DigiKey order with its shipping) and add it to the worst case |
| R-M7 | 26 | The stock figures of all loose through-hole parts in `docs/02_parts_availability.csv` are JLCPCB assembly-library figures, not LCSC shop stock | JLCPCB phase or user: check LCSC stock of every loose part in a browser (extend O11) |
| R-M8 | 3 | With the pad engaged the input buffer drives the pad (1.46 kΩ), the DI network (1.65 kΩ) and the ADC divider in parallel, about 700 Ω, at up to 6.2 V peak | Schematic: add the loads up; raise the DI or pad impedances if the simulated distortion at +15 dBu is not acceptable |
| R-M9 | 14, 19 | The supervisor mutes at 4.1 V on VBUS; the budget's worst case is computed at 4.5 V. A long thin cable on a weak port can sit between the two | Schematic: state the hysteresis and the VBUS range in which the device runs unmuted; test plan measures with a poor cable |
| R-M10 | 23 | The Dailywell toggle codes contain "Q" (silver contacts). The pad and headphone-gain toggles switch millivolt signals without wetting current, where gold contacts are the usual choice | Schematic: check the contact material in the Dailywell key; take the gold variant if LCSC has it |
| R-M11 | 19 | Signal currents in the pots, dividers and the DI network at full level (a few milliamperes at the connector) are not in the budget. The tightest in-envelope case, HIGH 150 Ω hard clipping at 484 mA worst case, keeps a positive margin | Schematic: add one line for them when the values are known |
| R-M12 | 30 | Unchanged from attempt 2 and well recorded (E1, A41, O12, O16): every panel hole and the board width rest on assumed inner dimensions of the box | User: STEP model in a browser or one sample box before any PCB is ordered |

## 6. Answers to the coordinator's specific questions

- **N-B1:** resolved by design; the bound does not depend on the amplifier's own protection, the polyfuse or the supervisor.
- **Requirements 8 and 5:** met; see section 4.
- **Datasheet figures:** not independently re-read in this attempt (no public copy reachable); carried as R-M1 for the schematic phase.
- **NJM4556AD availability:** acceptable recorded risk for five pieces, not a defect against requirement 26; plan B needs a cost (R-M6).
- **Power:** recomputed and consistent; the statement for requirement 19 is true as written.
- **Cost:** CHF 56.47 and CHF 66.60 reproduced; 11 Extended types.
- **Anything else of N-B1's kind:** two candidates found, both dependent on schematic-level values and therefore handed over with a criterion rather than blocking (R-M2, R-M3).

VERDICT: PASS
