# bass-(inter)face · prototype v1 — cost estimate for 5 assembled boards (JLCPCB)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | JLCPCB order package: cost estimate (SPEC 26, 27, deliverable 6, philosophy "Cost") |
| Date | 2026-11-20 |
| Scope | 5 boards (main + front section each), fabricated and fully assembled by JLCPCB, delivered to Zürich. Enclosure: `enclosure/order/cost_estimate.md` |

All amounts in USD. Nothing was ordered; no quote was requested with the project files (uploading was not allowed in this run), so the PCB price and the shipping are estimates. The assembly fees are JLCPCB's published unit prices applied to counts taken from the board.

## 1. Summary

| | USD | Source |
|---|---:|---|
| PCB fabrication, 5 pcs, 4 layers, ENIG, 113.4 × 122.4 mm, two designs | ≈ 70 | **estimate** (range 55–95), §2 |
| Assembly, fixed fees (setup, panel, stencil, feeder loading, fixture, labour, packing, placement confirmation) | 292.63 | published prices × counts, §3 |
| Assembly, per-joint fees | 16.54 | published prices × counts, §3 |
| Components incl. attrition | 297.57 | live library prices of 2026-11-20, §4 |
| Global Sourcing | 0.00 | not needed today, §6 |
| **JLCPCB order total** | **≈ 677** | |
| Shipping to Switzerland (express, about 1.2 kg) | ≈ 30 | **estimate**, §7 |
| Swiss import VAT 8.1 % on goods + shipping | ≈ 57 | calculated, §7 |
| Carrier's customs clearance fee | ≈ 23 | **estimate**, §7 |
| **Total landed** | **≈ 787** | |
| **Per assembled board (5 pcs)** | **≈ 157** | (≈ 135 before shipping and tax) |

FFC jumper cables (not fitted by JLCPCB): 10 × C42434354 from lcsc.com, about USD 1 plus a small-parcel shipment, or added to another LCSC order.

## 2. PCB fabrication (estimate)

4 layers, 1.6 mm, stack-up JLC04161H-7628 with impedance control (no surcharge for this stack-up), ENIG 1 U", green, 1 oz / 0.5 oz, tented vias, 0.3 mm smallest hole, 0.15 mm tracks: all inside the standard capability. The board is larger than 100 × 100 mm, so JLCPCB's special price for small 4-layer boards does not apply.

| Item | USD | |
|---|---:|---|
| 4-layer board, 5 pcs, 139 cm² each, lead-free HASL basis | ≈ 40 | estimate |
| ENIG surcharge | ≈ 18 | estimate |
| Second design in the file ("Different Design" = 2) | ≈ 12 | estimate; JLCPCB publishes no table, the quote page adds it |
| **PCB** | **≈ 70** | read the real figure from the quote page (order_settings.md step 8) |

## 3. Assembly fees: Standard PCBA, both sides

Unit prices: JLCPCB help page "PCB Assembly Cost: What Does the Price Include?" (jlcpcb.com/help/article/pcb-assembly-price), "Last updated on Oct 22, 2026", read 2026-11-20. Counts: from the delivered board and the live library data.

| Fee | Unit price | Count | USD |
|---|---|---|---:|
| Setup fee, double-sided | 51.12 | 1 | 51.12 |
| Panel fee, double-sided | 51.12 × (designs − 1) | 2 designs | 51.12 |
| Stencil, double-sided | 16.42 | 1 | 16.42 |
| **Feeder loading** ("Basic/Extend": every machine-placed part type) | 1.53 | **100 SMD part types** | **153.00** |
| SMT assembly | 0.0016 / joint | 1 258 joints × 5 | 10.06 |
| Manual assembly (hand-soldered joints) | 0.0164 / joint | 79 joints × 5 | 6.48 |
| Hand-soldering labour | 3.58 / order | 1 | 3.58 |
| Fixtures, rigid board, 1–29 pcs | 2 × 8.21 | if charged | 16.42 |
| Packing | 0.50 + 0.00003 × cm² | 694 cm² | 0.52 |
| Confirm parts placement | 0.45 | 1 | 0.45 |
| **Assembly fees** | | | **309.17** |

Notes on the counts:

- **Feeder loading is the largest fee and it does not depend on Basic / Extended.** In Standard PCBA JLCPCB charges USD 1.53 for every part type that goes onto the pick-and-place machine ("For Standard PCBA orders, all basic and extended components require feeder loading"). The BOM has 109 part types: 100 SMD (67 Basic, 5 Preferred Extended, 28 Extended) and 9 through-hole. Through-hole parts carry no feeder fee according to JLCPCB's article of 2026-10-13 ("How to Reduce Prototype PCB Assembly Cost"); if the quote charges them as well, add USD 13.77.
- The **real number of Extended part types is 37** (28 SMD + 9 through-hole), plus 5 Preferred Extended; under Economic PCBA the fee would be USD 3.07 for each of the 28 Extended SMD types (the hand-over figure of "38 Extended feeder fees" is replaced by this count; it does not apply to Standard PCBA).
- SMT joints: one per SMD pad (exposed pads counted once). Manual joints: 75 pins of the 13 through-hole parts and the 4 shell legs of the USB-C receptacle.
- "Pre-reflow soldering" (USD 0.016 / joint) is listed on the price page without a condition; it is not in the sum. If JLCPCB treats the hand-soldered joints as pre-reflow joints instead of manual ones, the difference is below USD 1.
- The fixture row is in the sum although it may not be charged for a 5-piece order.
- No handling fee (it applies only when an order could also be built as Economic), no single-board surcharge (bulk orders only), no X-ray (no BGA; QFN and SON are inspected optically).

## 4. Components

`stock_check.csv` (live query of 2026-11-20) is the full BOM of deliverable 6: manufacturer, manufacturer part number, LCSC number and designators for all 109 lines (`bom.csv` is JLCPCB's upload format without manufacturer; `hardware/bom_schematic.csv` is the schematic-side list). 109 lines, all in JLCPCB's own library and in stock in the needed quantity. Quantity = 5 boards + JLCPCB's attrition per part type and board side, at least the part's minimum quantity; price break of that quantity.

| Group | USD |
|---|---:|
| Through-hole panel parts: 6 jacks, XLR, 3 pots, 2 toggles, slide switch per board (9 types) | 106.88 |
| ICs and other Extended SMD parts (28 types): PCM1865 32.79, TPS7A3901 28.00, 4 × OPA1678 26.34, OPA1622 16.47, 2 × OPA1692 9.89, PCM5102A 7.43, flash 6.32, RP2040 5.42 … | 164.20 |
| Preferred Extended (5 resistor values) | 0.26 |
| Basic parts (67 types, 2 975 pieces incl. attrition and minimum quantities) | 26.23 |
| **Components, 5 boards incl. attrition** | **297.57** |
| of which fitted on the boards (without attrition and minimum quantities) | 285.74 |

That is USD 57 of parts per board.

## 5. Main cost drivers

1. **Components, USD 298 (38 % of the landed total).** One third of it is the nine panel parts (Neutrik and Amphenol jacks, Alps pots, toggles): the connector robustness and feel the SPEC asks for. The codec, the ±10 V LDO, and the audio op-amps are the next third.
2. **Feeder loading, USD 153 (19 %).** 100 part types at USD 1.53. At five boards this fee is USD 30.60 per board; at 50 boards it would be USD 3.
3. **Fixed fees of two-sided assembly and of the two-section file, USD 119 (15 %)**: setup 51.12, panel fee 51.12, stencil 16.42.
4. **Shipping, VAT and clearance, about USD 110 (14 %).**
5. PCB about USD 70 (9 %).

About USD 350 of the JLCPCB total is independent of the quantity (assembly fixed fees, most of the PCB price). Ten boards instead of five would cost roughly USD 100 per board before shipping and tax.

## 6. Global Sourcing (not needed today; contingency)

Every part is in JLCPCB's library and in stock, so no part has to be sourced. Two parts are thin (`stock_check.csv`, `order_settings.md` §0):

| Part | Stock | Needed | If it sells out |
|---|---:|---:|---|
| TPS7A3901DSCR (U706), C2685819 | 10 | 5 | Global Sourcing of the same part number (distributor price about USD 5–6 each for 6 pcs, **estimate**). JLCPCB's Global Sourcing terms: no shipping charge; customs duty of 3–30 % on some part categories; parts that do not arrive on a reel are charged a manual handling fee of at most USD 0.078 per component. Expected extra cost: USD 5–15, and one to two weeks |
| ACJS-MHOM (J501–J504), C4991596 | 66 | 20 | Global Sourcing of the same part. Connectors and switches need a commodity inspection at import: **USD 20 per part type** according to JLCPCB's Global Sourcing terms, plus duty. Expected extra cost: USD 25–40. Pre-ordering the 20 pieces from the present stock avoids this |

## 7. Shipping and import to Switzerland (estimate)

- Weight: about 150 g per assembled board (PCB 41 g, eight large connectors, pots, seven 10 mm electrolytics), 0.75 kg for five, about 1.2 kg packed.
- Express courier (DHL / FedEx), 3–5 working days: about **USD 25–35**. Slower tracked services are USD 10–15 cheaper and take two to three weeks.
- Switzerland abolished industrial customs duties in 2024: **no duty**. **Import VAT 8.1 %** on goods plus shipping: (677 + 30) × 0.081 ≈ **USD 57**. It is collected by the courier together with its clearance fee (about CHF 15–25 depending on the courier and the value; **USD 23** assumed).
- A university purchase (ETH) may be handled through the institute's customs account; the VAT is then not a cost of the project. The table in §1 shows the private-import case.

## 8. Savings: applied, considered and rejected

**Applied**

| Saving | Effect |
|---|---|
| Stack-up JLC04161H-7628 with 0.25 mm / 0.15 mm USB pair (decision D-084) | impedance control without surcharge |
| 0.3 mm vias, 0.15 mm tracks, no via-in-pad, no blind vias, tented vias | standard PCB price class |
| Every part from JLCPCB's own library | no Global Sourcing fees, no consigned parts |
| All through-hole parts on the top side of their section | one hand-soldering pass |
| Green solder mask, standard TG, default marking | no surcharges |
| No X-ray, no conformal coating, no function test | – |

**Considered and rejected**

| Saving | Would save | Why not |
|---|---:|---|
| **Economic PCBA (all parts on one side)** | ≈ 184 (37 per board): setup 8.18 instead of 51.12, stencil 1.53 instead of 16.42, panel fee 8.18 instead of 51.12, feeder fees only for the 28 Extended SMD types at 3.07 (85.96 instead of 153.00), no fixtures | Needs a board about 40 % larger. The enclosure is at the SPEC's size limit; the PCB phase decided for two-sided placement (D-122) and the board is final for this phase. It is the one large saving and the first thing to revisit if the size limit is ever relaxed |
| **Basic parts instead of Extended ones (LEDs, zener, C0G capacitors …)** | 0 in fees | Under Standard PCBA the loading fee is the same for Basic and Extended parts. The price differences are cents; a swap would only add risk (LED colour and brightness are matched to the meter resistors). No part was swapped (decision D-163) |
| **Fewer part types** (37 SMD types are used once per board) | 1.53 per removed type, perhaps 10–15 in total | Every candidate changes a value (e.g. 4.7 µF 25 V 0805 → the 10 µF 25 V 0805 already used 37 times, 15 k / 56 k / 75 k divider resistors). That is a schematic decision with simulation, not a BOM edit; listed for a later revision |
| Lead-free HASL instead of ENIG | ≈ 18 | 0.4 mm pitch QFN-56 and two SON-10 with exposed pads on the same board: uneven HASL pads are a known cause of bridges and opens. One failed board costs more than the saving |
| Declaring one design instead of two | 51.12 + ≈ 12 | Against JLCPCB's rule for files with mouse-bite-separated boards; the order can be held or re-priced (`order_settings.md` §5) |
| Two separate orders (main, front) | – (costs more; not estimated) | The front section (103 × 24 mm) is below the 70 × 70 mm minimum of Standard PCBA: it would need its own panel at least 70 mm high with rails, plus a second setup, stencil and set of feeder fees |
| Soldering the through-hole parts yourself | ≈ 10–26 (manual joints, labour, perhaps the fixtures) | SPEC 26: JLCPCB assembles everything; 79 joints per board next to SMD parts |
| Cheaper jacks, pots or switches | up to ≈ 15 per board | connector robustness and feel are excluded from cost cutting by the SPEC; decided in the architecture phase |
| Slow shipping | ≈ 10–15 | acceptable if time does not matter; not assumed |

## 9. What is exact and what is estimated

| Figure | Status |
|---|---|
| Assembly unit prices | JLCPCB's published price page, updated 2026-10-22, read 2026-11-20 |
| Economic = one side only, Standard needs edge rails and fiducials | JLCPCB capabilities page (jlcpcb.com/capabilities/pcb-assembly-capabilities), read 2026-11-20 |
| Part types, joints, placements | counted on the delivered board |
| Component prices, stock, attrition, minimum quantities | JLCPCB's parts library, live query 2026-11-20 (`stock_check.csv`) |
| PCB price, second-design surcharge for the PCB, fixtures, board cleaning | **estimates**; the quote page gives the real figures |
| Shipping, clearance fee, Global Sourcing contingency prices | **estimates** |
| Exchange rate | not applied; JLCPCB bills in USD (about CHF 0.8–0.9 per USD in recent years: check on the day) |
