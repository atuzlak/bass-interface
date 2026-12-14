# bass-(inter)face · prototype v1 — Cost of 5 finished units

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) |
| Document | `docs/cost_summary.md` with `docs/cost_summary.json` [SPEC Cost, deliverable 6] |
| Phase / date | docs · 2026-11-23 |
| Sources | `jlcpcb/cost_estimate.md` (JLCPCB / LCSC order after C-J14: CHF 239.98 for 5) and `enclosure/order/cost_estimate.md` (attempt 2: CHF 70.69 for 5). Reproduce: `.venv/bin/python docs/src/cost_summary.py` |
| Exchange rates | **1 USD = 0.84 CHF**, 1 GBP = 1.12 CHF (mid-November 2026, estimates used by every phase). Swiss import VAT 8.1 %. No customs duty (abolished on industrial goods 2024-01-01) |
| Status | **Nothing was ordered and no quote was requested.** The figures are estimates; what each rests on is in section 3 |

## 1. Result

| | CHF for 5 units | CHF per unit |
|---|---:|---:|
| **Finished unit, base case** | **312.48** | **62.50** |
| Target [SPEC Cost] | | 60.00 |
| Hard limit [SPEC Cost] | | 80.00 |

**The CHF 60 target is missed by CHF 2.50. The CHF 80 hard limit is kept in the base case, with CHF 17.50 to spare.** If every estimate lands at the top of its range at the same time, the unit costs about **CHF 82**, which is **over the hard limit** (section 4). The one identified saving that brings the base case under the target is the LCSC knob (section 5).

The phase documents give CHF 62.1 (48.00 + 14.14). This summary is CHF 0.36 higher per unit for two corrections (section 2.2): the shared parcel's VAT and clearance are recomputed from the goods that are really in it (−0.02 for the lot), and the Swiss VAT on the carrier's clearance fee is added (+1.82 for the lot; jlcpcb review m5a).

## 2. Line items

`docs/cost_summary.json` holds the same lines (CHF for 5 units). Marks: **R** read on a public page (2026-11-23), **DB** JLCPCB library price from the kicad-jlcpcb-tools database of 2026-11-22, **FEE** JLCPCB's published assembly fee × a count taken from the board, **L** LCSC library price, **E** estimate.

### 2.1 Items

| # | Item | Parcel | CHF for 5 | CHF per unit | Mark | Source |
|---:|---|---|---:|---:|---|---|
| 1 | Main PCB, 5 pcs, 4 layers 100 × 100 mm, JLC04161H-7628, lead-free HASL (USD 15.00) | A: JLCPCB + LCSC | 12.60 | 2.52 | E (USD 7–30) | jlcpcb §2 |
| 2 | Economic PCBA fees: setup 8.18, stencil 1.53, 10 Extended types × 3.07, 4 730 joints × 0.0016, placement confirmation 0.45 (USD 48.43) | A | 40.68 | 8.14 | FEE | jlcpcb §3 |
| 3 | SMD parts for 5 boards, 76 lines, 2 437 pieces with attrition (USD 62.97) | A | 52.89 | 10.58 | DB (attrition E) | jlcpcb §4, `jlcpcb/stock_check.csv` |
| 4 | Loose parts from LCSC, hand-soldered: jacks, pots, XLR, NJM4556AD, header, socket J902 (C2684726), toggles, LEDs, electrolytics, film capacitor, slide switch; with spares (USD 90.01) | A | 75.61 | 15.12 | E (library prices) | jlcpcb §5, `jlcpcb/loose_parts.csv` |
| 5 | Front panel PCB, 5 pcs, 106 × 55 mm, 2 layers, black / white (USD 7.50) | A | 6.30 | 1.26 | E (USD 4–12) | enclosure item 4 |
| 6 | Rear panel PCB, 5 pcs (USD 7.50) | A | 6.30 | 1.26 | E | enclosure item 5 |
| 7 | Panel screws PB3X8 / PM3X8, XLR screws M3 × 10, M3 nuts, bag allowance (USD 1.00) | A | 0.84 | 0.17 | L / E | enclosure item 3 |
| 8 | Shipping of parcel A to Switzerland (USD 25) | A | 21.00 | 4.20 | E (USD 15–35) | jlcpcb §6 |
| 9 | Swiss import VAT 8.1 % on parcel A (goods + shipping CHF 216.22) | A | 17.51 | 3.50 | calculated | this summary |
| 10 | Carrier's clearance fee on parcel A, CHF 16 + 3 % of CHF 216.22 | A | 22.49 | 4.50 | E (tariff) | this summary |
| 11 | VAT 8.1 % on that clearance fee | A | 1.82 | 0.36 | calculated | jlcpcb review m5a |
| 12 | Box JLCMC BR9210 `K102-10655-H7-L100`, 5 × USD 2.9757 | B: JLCMC | 12.50 | 2.50 | R | `enclosure/order/box.md` |
| 13 | Shipping of parcel B (USD 15; VAT under the CHF 5 threshold, not levied) | B | 12.60 | 2.52 | E (USD 10–25) | enclosure item 2 |
| 14 | Knobs Gain / Mix, Sifam DR110 soft-touch 11.5 mm, RS 299-4907, 10 pcs | C: RS Switzerland | 7.20 | 1.44 | E (RS UK × 1.3) | enclosure item 7 |
| 15 | Knob Volume, RS PRO 17 mm, RS 467-6027, 5 pcs | C | 4.00 | 0.80 | E | enclosure item 8 |
| 16 | RS delivery | C | 9.00 | 1.80 | E | enclosure item 9 |
| 17 | VAT 8.1 % on items 14–16 | C | 1.64 | 0.33 | calculated | enclosure item 10 |
| 18 | Rubber feet, one pack of ≥ 20 | D: DIY store | 4.50 | 0.90 | E | enclosure item 11 |
| 19 | Polyimide (Kapton) tape, one roll (Route B insulation) | D | 3.00 | 0.60 | E (optimistic, enclosure review n11) | enclosure item 12 |
| | **Total** | | **312.48** | **62.50** | | |

By group: main board order (items 1–4) CHF 181.78 = 36.36 per unit; panels and fasteners (5–7) 13.44 = 2.69; parcel A shipping, VAT, clearance (8–11) 62.82 = 12.56; box with its shipping (12–13) 25.10 = 5.02; knobs (14–17) 21.84 = 4.37; feet and tape (18–19) 7.50 = 1.50.

### 2.2 Reconciliation with the two phase documents (no double counting)

| | CHF for 5 |
|---|---:|
| `jlcpcb/cost_estimate.md` §1 (carries parcel A's whole shipping, and its own share of VAT 16.43 and clearance 20.78) | 239.98 |
| `enclosure/order/cost_estimate.md` §1 (carries parcel B, RS, DIY items and the panels' remainder of parcel A's VAT and clearance, 2.81) | 70.69 |
| Sum of the two documents (62.13 per unit) | 310.67 |
| Parcel A's VAT + clearance recomputed from what is really in it: 17.51 + 22.49 = 40.00 instead of 16.43 + 20.78 + 2.81 = 40.02. (The jlcpcb document's "whole parcel" of USD 262.91 still contained the architecture's planning values for knobs and feet, which now come from RS and a DIY store; the enclosure review's n9 estimate of +0.13 used that figure) | −0.02 |
| VAT on the clearance fee (jlcpcb review m5a) | +1.82 |
| Rounding | +0.01 |
| **This summary** | **312.48** |

Counted once only: parcel A's shipping (jlcpcb), the socket J902 (jlcpcb loose parts; `enclosure/order/hardware_parts.csv` item 14 lists it for reference only), the five boxes (enclosure). **The stale line "Finished unit: CHF 57.3" in `jlcpcb/cost_estimate.md` §1 is not used**: it was built on the architecture's CHF 9.29 planning value for the enclosure, which the enclosure phase replaced by 14.14.

Not counted, because the SPEC does not ask for them: solder, flux, tools, a bench supply, measuring equipment, the user's time.

## 3. What each figure rests on

| Firm (published fee or page price) | Database prices (not a quote) | Estimates |
|---|---|---|
| Economic PCBA fees (JLCPCB help page, updated 2026-10-22, read 2026-11-23); box price USD 2.9757 (JLCMC page, 2026-11-23); VAT rate 8.1 % | SMD part prices, Basic / Extended status and stock from the kicad-jlcpcb-tools database of 2026-11-22; LCSC fastener prices | Bare main board (USD 15), both panel PCBs (USD 7.50 each), both shipping costs, clearance tariff (CHF 16 + 3 %), attrition quantities, all loose-part prices (JLCPCB library prices as stand-in for LCSC's), RS prices (RS UK × 1.3), RS delivery, feet, tape, exchange rate |

About **CHF 37 per unit (60 %) is estimate** (items 1, 4–8, 10, 11, 13–19); the JLCPCB quote page, the LCSC cart, the RS cart and the JLCMC cart give the binding figures before anything is paid (`docs/11_risks.md`, must-check item 4).

## 4. Cases

Each case changes only the item named; per-unit deltas include the VAT, the 3 % clearance share and the VAT on it where the item travels in parcel A.

| Case | Change per unit | Finished unit | Against target / limit |
|---|---:|---:|---|
| **Base case** (10 Extended types, lead-free HASL) | – | **62.50** | target missed by 2.50, limit kept |
| **11 Extended types**: the 27 Ω resistor C25190 is charged as Extended (+ USD 3.07). The parts database and JLCPCB's public part page both say "Extended"; only a library snapshot of 2026-11-18 said "Preferred". **This is the more probable outcome** (jlcpcb review m2) | +0.57 | **63.07** | target missed by 3.07; 11 of 15 types |
| USB-C shell legs (J701, 4 through-hole legs) billed as hand soldering with the labour fee (+ USD 3.9; jlcpcb review m6) | +0.73 | 63.23 | |
| **ENIG instead of lead-free HASL** (+ USD 18; only if JLCPCB's review asks for it because of the 0.4 mm QFN, risk J7) | +3.37 | **65.87** (66.44 with 11 Extended) | target missed, limit kept |
| NJM4556AD not at LCSC: 6 pieces from a franchised distributor, duty paid (jlcpcb §7) | +2.84 | 65.34 | |
| All loose-part prices 30 % higher | +5.06 | 67.56 | |
| Best case of the JLCPCB order (bare boards USD 7, shipping USD 15) | −3.38 | 59.12 | under the target |
| JLCPCB order at its worst (boards USD 30, shipping USD 35, loose parts + 30 %, 15 Extended types): 60.62 per unit instead of 48.00 | +12.62 | 75.12 | under the limit |
| Enclosure at its worst (JLCMC shipping USD 25, panels USD 12 each, RS + 30 % and delivery CHF 12, feet and tape CHF 8 each, pot nuts bought): 21.2 instead of 14.14 | +7.06 | 69.56 | under the limit |
| **Both worst cases at once**: 60.62 + 21.2 = 81.8 per the two documents, + about 0.4 VAT on the larger clearance fee | +19.7 | **≈ 82.2** | **over the hard limit by about CHF 2** |

The all-worst case needs every estimate at the top of its range at the same time. It is recorded as cost risk N5 / K4 in `docs/11_risks.md`. Before paying, compare the quote and the carts with section 2; if the sum heads past CHF 80, take the LCSC knob saving and drop the spare parts first.

## 5. Main cost drivers, and savings

Drivers (base case, per unit): loose through-hole and panel parts 15.12 (24 %; the two Neutrik jacks 4.7, the three Alps pots 4.1), shipping + VAT + clearance of parcel A 12.56 (20 %), SMD parts 10.58 (17 %), Economic PCBA fees 8.14 (13 %; of which the ten Extended feeder fees 5.2), box with shipping 5.02 (8 %), knobs from RS 4.37 (7 %).

| Saving | Per unit | Status |
|---|---:|---|
| **Knobs from LCSC in parcel A** (≤ 11.5 mm for a 6 mm D shaft, about USD 0.50 each) instead of RS with its own delivery and VAT | **−3.0** | **would reach CHF 59.5 (under the target).** Not taken: no such knob could be identified from this machine. Look in the LCSC cart before ordering at RS (`enclosure/order/cost_estimate.md` §3) |
| No polyimide tape (only if the measured ledge is in band A, `box.md` §4.1) | −0.6 | only after measuring |
| Leaded HASL | about −0.2 | rejected: RoHS [27, 33] |
| JLCPCB through-hole assembly instead of hand soldering | +7.6 | rejected (C-026, jlcpcb §5) |
| Standard instead of Economic PCBA | about +21 | rejected (C-029) |
| Fewer spares in `loose_parts.csv` | up to −1 | possible on the order day; spares of the discontinued pots are worth keeping (J2) |

Savings taken in earlier phases are listed in `jlcpcb/cost_estimate.md` §9 and `enclosure/order/cost_estimate.md` §3. For comparison: premium-v1 cost about CHF 280 per unit.
