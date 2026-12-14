# bass-(inter)face · prototype v1 — cost estimate for the JLCPCB / LCSC order (5 units)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | JLCPCB order package: cost estimate (SPEC 26, 29, deliverable 6, philosophy "Cost") |
| Date | 2026-11-23 |
| Scope | Main board: 5 PCBs with Economic PCBA, the loose parts soldered by hand (main board and front panel PCB), shipping to Switzerland, Swiss import VAT and clearance. **Not in this document:** box, panel PCBs, knobs, screws, feet: `enclosure/order/cost_estimate.md`. The docs phase adds both up in `docs/cost_summary.json` |
| Reproduce | `.venv/bin/python jlcpcb/src/stock_check.py && .venv/bin/python jlcpcb/src/cost_estimate.py` |

Exchange rate used: 1 USD = 0.84 CHF (estimate, as in the architecture phase). Nothing was ordered and no quote was requested (nothing may be uploaded in this run).

**What is confirmed and what is an estimate**

| Mark | Meaning |
|---|---|
| **DB** | Read from the parts database of kicad-jlcpcb-tools (build 2026-11-22 14:29 UTC, 7 173 603 parts): price breaks, stock and Basic / Extended of JLCPCB's assembly library. Not a quote: the quote page is binding |
| **FEE** | JLCPCB's published fee (help page "PCB Assembly Cost: What Does the Price Include?", last updated 2026-10-22, read 2026-11-23) multiplied by a count taken from the board |
| **E** | Estimate. No public page gives the figure: bare-board price, shipping, clearance fee, attrition quantities, LCSC's own prices for the loose parts |

## 1. Summary

| Item | USD | CHF | CHF per unit | Source |
|---|---:|---:|---:|---|
| Main PCB, 5 pcs, 4 layers, 100 × 100 mm, 1.6 mm, lead-free HASL, green | 15.00 | 12.60 | 2.52 | **E** (range 7–30), section 2 |
| Economic PCBA fees: setup, stencil, 10 Extended types, 4 730 joints, placement confirmation | 48.43 | 40.68 | 8.14 | **FEE**, section 3 |
| SMD parts for 5 boards, with attrition and minimum quantities (76 lines) | 62.97 | 52.89 | 10.58 | **DB** prices, **E** attrition, section 4 |
| Loose parts from LCSC, soldered by hand, with spares (17 lines) | 90.01 | 75.61 | 15.12 | **E** (JLCPCB library prices as indicator), section 5 |
| Through-hole assembly by JLCPCB | 0.00 | 0.00 | 0.00 | not used, section 5 |
| Global Sourcing fees | 0.00 | 0.00 | 0.00 | not needed, section 8 |
| Shipping of the combined JLCPCB + LCSC parcel to Switzerland | 25.00 | 21.00 | 4.20 | **E** (range 15–35), section 6 |
| Swiss import VAT 8.1 % (this phase's share of the parcel) | | 16.43 | 3.29 | calculated, section 6 |
| Carrier's clearance fee, CHF 16 + 3 % (this phase's share) | | 20.78 | 4.16 | **E**, section 6 |
| **JLCPCB phase total** | **241.41** | **239.98** | **48.00** | |

Running total for the finished unit, with the planning values of the architecture phase for everything the enclosure phase owns (panel PCBs USD 12, knobs USD 7.50, feet USD 2 in the same parcel; boxes USD 14.88 plus USD 15 shipping; their share of VAT and clearance): CHF 46.47 for 5 = CHF 9.29 per unit.

**Finished unit: CHF 57.3 (target ≤ 60, hard limit 80).** Before this phase: CHF 57.6. The enclosure phase replaces the CHF 9.29 by its own figure. Includes the J902 substitution of the enclosure review (C-J14, through-hole socket C2684726 instead of the SMD socket C3975133: + USD 1.53 per order, + CHF 0.29 per unit with VAT and clearance; JLCPCB phase total before it: CHF 47.71 per unit).

Cost drivers of this order: loose through-hole parts 31 % (the two Neutrik jacks alone CHF 4.7 per unit, the three pots CHF 4.1), SMD parts 22 %, shipping + VAT + clearance 24 %, assembly fees 17 % (of which the ten Extended feeder fees CHF 5.2 per unit), bare board 5 %.

## 2. Bare board (estimate)

4 layers, 100 × 100 mm, 1.6 mm, stack-up JLC04161H-7628 with impedance control, lead-free HASL, green, 1 oz / 0.5 oz, tented vias, smallest hole 0.3 mm, tracks 0.15 mm: all inside the standard capability, no surcharge item is known. JLCPCB publishes no price table (its notice of 2026-08-03 on the price adjustment for 1-, 2- and 4-layer boards points to the quote page), so **USD 15 is an estimate, range USD 7–30**. Read the real figure from the quote page (`order_settings.md` step 8).

## 3. Assembly fees: Economic PCBA, top side

| Fee | Unit price (USD) | Count | USD |
|---|---|---|---:|
| Setup fee | 8.18 | 1 | 8.18 |
| Stencil | 1.53 | 1 | 1.53 |
| Feeder loading, Extended part types | 3.07 | **10** | 30.70 |
| Feeder loading, Basic and Preferred Extended | 0 | 65 + 1 | 0.00 |
| SMT assembly | 0.0016 per joint | 946 joints × 5 | 7.57 |
| Confirm parts placement | 0.45 | 1 | 0.45 |
| Packing | free for Economic | | 0.00 |
| **Assembly fees** | | | **48.43** |

- Joints: one per SMD pad of the 358 placed parts, counted on the board (946, the four shell legs of the USB-C receptacle included; the schematic phase estimated 944).
- **Extended types: 10** (limit 15, SPEC 26): OPA1679IDR, PCM5102APWR, RP2040, PCM1808PWR, TPS61085DGKR, P25Q16SH-SSH-IR, USBLC6-2SC6, TYPE-C-31-M-12, SMD1206P075TFT, SWPA4030S100MT. One less than before this phase: the 78L05 is now a Basic part (section 9).
- The 27 Ω resistor C25190 is counted as Preferred Extended (no feeder fee in Economic PCBA, JLCPCB "PCB assembly FAQs"). The flag comes from the library snapshot of 2026-11-18; the parts database has no such flag. If the quote shows it as Extended: + USD 3.07 (section 7).
- Not charged in Economic PCBA: fixtures, handling fee, rails. No X-ray (no BGA).

## 4. SMD parts (assembled by JLCPCB)

`stock_check.csv` holds every BOM line with manufacturer, part number, LCSC number, library type, quantity, stock, unit price at the needed quantity, and designators. All 76 lines are in JLCPCB's library and in stock in the needed quantity (smallest margin: OPA1679IDR, 2 493 for 10).

| Group | Types | Pieces ordered | USD |
|---|---:|---:|---:|
| Extended: 2 × OPA1679 7.90, PCM5102A 7.45, RP2040 5.43, 2 × PCM1808 5.22, TPS61085 3.02, flash 1.44, USBLC6 1.09, USB-C 0.94, 2 polyfuses 0.55, inductor 0.43 | 10 | 73 | 33.46 |
| Preferred Extended: 27 Ω | 1 | 20 | 0.04 |
| Basic | 65 | 2 344 | 29.47 |
| **SMD parts, 5 boards** | **76** | **2 437** | **62.97** |
| of which fitted on the boards (358 parts × 5) | | 1 790 | 56.10 |

Quantity = 5 × parts per board + attrition, at least JLCPCB's minimum for the part. **The attrition and minimum figures are estimates**: JLCPCB's figures recorded on 2026-11-20 for the same package classes (for example 0603: 10 extra, minimum 20; SOT-23: 5 extra, minimum 10; ICs: none), table in `src/stock_check.py`. They add USD 6.87 to the lot.

All eleven prices that the schematic phase had to estimate (assumption A52: both pots, PJ-611C, TL072, inductor, 100 Ω 1206, header, socket, three through-hole capacitors) are now read from the database; the open range of review note M-17 is closed for these parts. Basic status confirmed in the database for all passives named in M-18 (C15008, C1017, C14709) and for C17901 and C6961; the inductor C38117 is Extended, as assumed.

## 5. Through-hole and panel parts: soldered by hand

**Decision (SPEC 26): no through-hole part is assembled by JLCPCB.**

| | USD for 5 | CHF per unit |
|---|---:|---:|
| Hand soldering by the user: 19 parts and 97 joints per main board | 0.00 | 0.00 |
| JLCPCB through-hole assembly: 11 more Extended part types × 3.07 + hand-soldering labour 3.58 + 485 joints × 0.0164 | 45.30 | 7.61 |

JLCPCB's assembly would also raise the Extended count to 21 (limit 15), and the parts themselves cost the same. Hand soldering is cheaper for every single part, because each through-hole type brings its own USD 3.07 fee (CHF 0.57 per unit with tax) for one to five joints' worth of work.

`loose_parts.csv` is the LCSC order list (17 lines; quantities for 5 units with spares of the cheap parts):

| Part | LCSC | Qty | Unit USD | USD | |
|---|---|---:|---:|---:|---|
| Neutrik NMJ6HCD2 jack | C368502 | 10 | 2.825 | 28.25 | main board |
| Alps RK09L12B0A31, 2 × 50 kΩ log | C470474 | 10 | 1.546 | 15.46 | main board |
| Alps RK09L1220A1B, 2 × 100 kΩ lin | C470470 | 5 | 1.792 | 8.96 | main board |
| Dailywell toggle SPDT 2MS1T1B1M1QES | C496169 | 5 | 1.495 | 7.48 | front panel |
| Dailywell toggle DPDT 2MD1T1B1M1QES | C496170 | 5 | 1.415 | 7.08 | front panel |
| HOOYA PJ-611C jack | C309280 | 10 | 0.389 | 3.89 | main board |
| Socket 2 × 7, 1.27 mm, straight through-hole, XKB X1321FV-2x07-C43D24 (C-J14) | C2684726 | 6 | 0.569 | 3.41 | front panel |
| HOOYA DIN-327 XLR | C309324 | 5 | 0.663 | 3.32 | main board |
| NJM4556AD, DIP-8 | C2838125 | 6 | 0.476 | 2.86 | main board |
| Header 2 × 7, 1.27 mm, right angle | C2881827 | 6 | 0.388 | 2.33 | main board |
| 47 µF / 63 V | C359195 | 13 | 0.141 | 1.83 | main board |
| 470 µF / 16 V | C43823 | 30 | 0.046 | 1.38 | main board |
| LED green, reverse mount | C125106 | 30 | 0.040 | 1.20 | front panel |
| 100 nF / 63 V film | C600429 | 7 | 0.166 | 1.16 | main board |
| LED orange, reverse mount | C284942 | 10 | 0.061 | 0.61 | front panel |
| LED red, reverse mount | C125107 | 10 | 0.048 | 0.48 | front panel |
| Slide switch SK12D07VG4 | C393937 | 10 | 0.032 | 0.32 | main board |
| **Loose parts, 5 units** | | | | **90.01** | main board 69.75, front panel 20.25 |

Fitted value per unit: USD 17.30 (main board 13.55, front panel parts 3.75).

J902 is ordered as C2684726 (XKB X1321FV-2x07-C43D24, straight through-hole) instead of the schematic BOM's SMD socket C3975133 (HCTL PM127-2-07-S-4.3): the enclosure review (M2) requires a through-hole socket soldered from the panel's outside face (DECISIONS.md C-E05, C-E14, C-J14). 6 × USD 0.569 = 3.41 instead of 6 × 0.314 = 1.88: + USD 1.53 per order. Stock 262 and price from the parts database build 2026-11-22 (estimate, like every loose part). The swap is listed in `src/bom_substitutions.csv` and applied by `src/stock_check.py`; J902 is not on the main board, so `bom.csv`, `cpl.csv` and `gerbers.zip` are unchanged.

**All loose-part prices are estimates**: they are the prices of JLCPCB's assembly library, which normally follow LCSC's. LCSC's own price, stock, minimum quantity and multiple could not be read (its public pages show none without a browser session); the LCSC cart is binding. A change of ± 30 % on the whole list is ± CHF 5.1 per unit. Stock in JLCPCB's library is sufficient for every line; supply notes for the pots, the NJM4556AD and the Neutrik jack are in `order_settings.md` section 9.

## 6. Shipping, VAT, clearance (estimates)

- **One parcel** for JLCPCB order (main boards, panel PCBs) and the LCSC parts (`order_settings.md` section 7): about 0.8 kg. **USD 25 is an estimate (range 15–35)**; the checkout shows the methods and prices for the Swiss address.
- **Swiss import VAT 8.1 %** on goods plus shipping. For the whole parcel (USD 262.91 with the enclosure phase's items): CHF 17.89; this phase's share CHF 16.43. No customs duty: Switzerland abolished duties on industrial goods on 2024-01-01.
- **Clearance fee: CHF 16 + 3 % of the value** (the postal tariff used since the architecture phase; express carriers charge a comparable fixed fee). Whole parcel CHF 22.63, this phase's share CHF 20.78. **Estimate**: the real fee depends on the carrier chosen at checkout. If JLCPCB offers a duty-paid method for Switzerland at checkout, compare it: it replaces VAT-on-delivery and the clearance fee.
- The box (JLCMC) is a separate parcel and is in the enclosure estimate.

## 7. What can change the figure

| Case | CHF per unit | Change |
|---|---:|---:|
| Estimate (this document) | 48.00 | |
| Best case: bare boards USD 7, shipping USD 15 | 44.62 | −3.38 |
| 27 Ω resistor charged as Extended | 48.57 | +0.58 |
| ENIG instead of lead-free HASL (estimate + USD 18; `order_settings.md` section 10) | 51.37 | +3.38 |
| NJM4556AD not available at LCSC: 6 pieces from a franchised distributor (estimate USD 1.50 each + USD 9 shipping, delivered duty paid) | 50.84 | +2.84 |
| All loose-part prices 30 % higher | 53.06 | +5.06 |
| Bare boards USD 30 and shipping USD 35 (top of both ranges) | 52.69 | +4.69 |
| **Worst case**: boards 30, shipping 35, loose parts + 30 %, 15 Extended types | **60.62** | +12.62 |

With the enclosure planning value of CHF 9.29 the worst case of this order gives CHF 69.9 per finished unit: above the target, below the hard limit of CHF 80. (The enclosure phase states its own worst case.)

## 8. Global Sourcing

Not needed: every assembled part is in JLCPCB's own library and in stock, and the loose parts are in LCSC's catalogue. There is therefore no `global_sourcing.csv`. If a part runs out before the order, the fallbacks in `order_settings.md` section 9 come first; Global Sourcing (JLCPCB buys the part from a distributor, with its handling fee and one to two weeks of delay) would only be the last step for an assembled IC.

## 9. Savings taken and rejected in this phase

| | Per unit | Decision |
|---|---:|---|
| **78L05: UTC 78L05G-AB3-R (C71136, Basic) instead of CJ78L05 (C2079, Extended)** | − CHF 0.57 | **taken** (C-J03): same SOT-89 pin order (output, ground, input), same ratings, output 4.90–5.10 V (± 2 %; the usual 78L05 figure is ± 4 %) |
| Hand soldering of all through-hole parts instead of JLCPCB assembly | − CHF 7.61 | **taken** (confirms C-026) |
| Economic instead of Standard PCBA | about − CHF 21 | **taken** (confirms C-029) |
| Basic replacement for the 10 µH inductor, the polyfuse, the USB ESD array, the flash, the USB-C receptacle | − CHF 0.57 each | rejected: the Basic library (351 parts in the database) has no power inductor, no resettable fuse, no SOT-23-6 ESD array and no USB-C receptacle; the only Basic flash is a 128 Mbit part in the wide SOIC-8 that does not fit the footprint and costs USD 2 more |
| 22 Ω or 33 Ω (Basic) instead of 27 Ω for the USB series resistors | 0 or − CHF 0.57 | rejected: 27 Ω is the RP2040's specified value; the part is expected to be free of the feeder fee anyway |
| Assembling only 2 of the 5 boards | none per finished unit | rejected: 5 units are the build |
| Leaded HASL | about − CHF 0.2 (estimate) | rejected: RoHS (SPEC 27, 33) |
| No "Confirm Parts Placement" | − CHF 0.08 | rejected: 35 polarised placements could not be verified in this run |
| ENIG | + CHF 3.4 | not taken; fallback if JLCPCB asks for it |
