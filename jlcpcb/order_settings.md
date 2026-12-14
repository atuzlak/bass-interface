# bass-(inter)face · prototype v1 — JLCPCB / LCSC order settings (main board, Economic PCBA)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 (cost-first revision) |
| Document | JLCPCB order package: what to select on the order pages (SPEC 26–29) |
| Date | 2026-11-23, board hash and round-1 note updated 2026-11-26 (parts data: kicad-jlcpcb-tools parts database, build 2026-11-22) |
| Board | `hardware/bass-interface.kicad_pcb`, sha256 `0f6e5fcfd70d994bc56f0a0d5708efbc3e156f62369d3fc91550bc22f9b2c691 (2026-11-26, after the silkscreen-only change)` |
| Files | `gerbers.zip`, `bom.csv`, `cpl.csv`, `stock_check.csv`, `loose_parts.csv`, `rotation_check.md`, `cost_estimate.md` in this folder |

Nothing has been ordered, uploaded or paid for, and no quote was requested. Option names are those of jlcpcb.com as far as they are known from its public help pages; where the page words an option differently, choose by the value given here. Prices are in `cost_estimate.md`.

> **Round 1 (first order, 2026-11-26): see `orders/round1/README.md`.** Round 1 is the **main PCB only** (PCB qty 5, PCBA qty 2, main-board through-hole parts for one unit, Alps pots for five; user decision, DECISIONS.md C-R01). In round 1 skip everything this document says about the front and rear panel PCBs, the box (JLCMC, order C) and the enclosure items of the LCSC order: §0 items A2, A3 and C, §1 step 1, §6 rows of the front panel PCB, §7 steps 2 and 5, §11 steps 1 (box), 9, 10 ("three items") and 13. **§4 PCBA Qty: 2 instead of 5**, and ignore the "assemble all 5" advice in §0; the other 3 bare boards stay unassembled. The rest of this document is for the full 5-unit order and stays as it is.

## 0. What is ordered where

| Order | Contents | Where | Shipment |
|---|---|---|---|
| **A. JLCPCB**, one order | 1. Main board: 5 PCBs, 4 layers, with **Economic PCBA** on the top side (this document). 2. Front panel PCB, 5 pcs. 3. Rear panel PCB, 5 pcs (both: `enclosure/order/order_settings.md`, bare boards, no assembly) | jlcpcb.com, **one cart, one checkout** | one parcel |
| **B. LCSC**, one order | The loose parts that are soldered by hand: `loose_parts.csv` (17 lines), plus the knobs / small hardware the enclosure phase lists from LCSC (`enclosure/order/hardware_parts.csv`) | lcsc.com, same account | **combined with order A** (section 7) |
| **C. JLCMC**, separate | The aluminium boxes (`enclosure/order/box.md`) | jlcmc.com | separate parcel (JLCMC cannot be combined with A and B) |

**Minimum quantities.** JLCPCB makes at least 5 PCBs per design. For the main board it offers to assemble 2 or all 5; **assemble all 5** (5 units are the build; assembling 2 would leave 3 bare boards and save only the parts, about USD 11 per board, while setup, stencil and feeder fees stay the same).

**Why Economic and not Standard PCBA.** All 358 machine-placed parts are on the top side, the board is a single 100 × 100 mm 4-layer board of 1.6 mm with a standard stack-up, green mask and lead-free HASL, the smallest pitch is 0.4 mm (RP2040 QFN-56; JLCPCB's stated minimum IC pin spacing for Economic is 0.4 mm), the smallest chip size is 0603 (minimum 0402), and no part needs a special process. Economic: setup USD 8.18, stencil USD 1.53, USD 3.07 per Extended part type, nothing for Basic types. Standard would cost USD 25.56 setup, USD 8.21 stencil, USD 1.53 feeder fee for **each** of the 76 part types, two fixtures (USD 16.42) and packing: about USD 125 more for the lot (CHF 21 per unit).

**Through-hole parts: soldered by hand, not by JLCPCB** (SPEC 26 asks for the cheaper way). The 19 through-hole parts of the main board (11 part types, 97 joints) are bought loose from LCSC and soldered by the user. JLCPCB's through-hole assembly would add 11 Extended part types (11 × USD 3.07), hand-soldering labour (USD 3.58) and 485 joints at USD 0.0164: USD 45.30 for the lot = **CHF 7.6 per unit more**, and it would bring the board to 21 Extended types against the limit of 15. The parts cost the same either way. List: section 6.

## 1. Before you start (in this order)

1. **Verify the box first** (`docs/11_risks.md` E1): the board width and the front jack positions depend on the slot dimensions of the JLCMC profile. Do not order PCBs before that check is done.
2. **Re-check stock on the day you order.** Update the parts database (`jlcpcb/src/README.md`, step 0) and run `.venv/bin/python jlcpcb/src/stock_check.py`; every row of `stock_check.csv` and `loose_parts.csv` must say OK. Thin today: none of the assembled parts (smallest margin: OPA1679IDR, 2 493 in stock for 10 needed). Loose parts to look at: NJM4556AD (172 in JLCPCB's library; LCSC's own stock is shown only in its cart), NMJ6HCD2 (405), both Alps pots (about 1 100 each, but **discontinued**: section 9).
3. Open `hardware/bass-interface.kicad_pcb` in KiCad once (`reviews/pcb.md` section 8, item 7). If you change anything on the board, regenerate the whole package (`jlcpcb/src/README.md`).
4. Read `rotation_check.md` section 2: 35 placements of 9 polarised part types could not be checked against JLCPCB's footprint drawings in this run. You check them in the placement preview (section 8).

## 2. Upload

jlcpcb.com → *Order now* → upload **`gerbers.zip`**. The viewer must show a **4-layer** board of **100 × 100 mm** with rounded corners (0.5 mm).

Contents of the zip (KiCad 10.0.8 `kicad-cli`, Protel extensions, no X2 attributes, coordinates relative to the board's top left corner):

| File | Layer |
|---|---|
| `bass-interface-F_Cu.gtl` | L1 top copper (signal) |
| `bass-interface-In1_Cu.g1` | L2 inner 1: solid ground plane |
| `bass-interface-In2_Cu.g2` | L3 inner 2: split power plane, six areas |
| `bass-interface-B_Cu.gbl` | L4 bottom copper (signal) |
| `…-F_Mask.gts`, `…-B_Mask.gbs` | solder mask |
| `…-F_Paste.gtp`, `…-B_Paste.gbp` | paste (bottom is empty: no SMD parts below) |
| `…-F_Silkscreen.gto`, `…-B_Silkscreen.gbo` | silkscreen |
| `…-Edge_Cuts.gm1` | board outline |
| `…-PTH.drl`, `…-NPTH.drl` | Excellon drill files, metric: 1 044 plated holes (944 vias of 0.3 mm, 12 slots), 6 unplated holes |

## 3. PCB options

| Option | Select | Why |
|---|---|---|
| Base Material | FR-4 | |
| Layers | **4** | SPEC 24 |
| Dimensions | 100 × 100 mm (read from the file) | SPEC 24; JLCPCB's low price class for boards up to 100 × 100 mm is expected to apply (confirm in the quote) |
| PCB Qty | **5** | minimum |
| Product Type | Industrial/Consumer electronics | |
| Different Design | 1 | |
| Delivery Format | Single PCB | no panel, no rails needed for Economic PCBA |
| PCB Thickness | **1.6 mm** | stack-up; Economic PCBA allows 0.8–1.6 mm |
| PCB Color | **Green** | as in the board file; the Economic PCBA combination for 4 layers; cheapest and fastest. The board is inside the box (the panels are black, they are separate items) |
| Silkscreen | White | |
| Material Type | FR-4 TG135–140 (the default at no surcharge) | |
| Surface Finish | **LeadFree HASL** | SPEC 27, RoHS (SPEC 33). No part needs ENIG: finest pitch 0.4 mm QFN, no BGA. Risk and the ENIG alternative: section 10 |
| Outer Copper Weight | **1 oz** | |
| Inner Copper Weight | **0.5 oz** | |
| Specify Layer Sequence | Yes: L1 `…-F_Cu.gtl`, L2 `…-In1_Cu.g1`, L3 `…-In2_Cu.g2`, L4 `…-B_Cu.gbl` | L2 is the ground plane and the reference of the USB pair |
| **Impedance Control** | **Yes**, stack-up **JLC04161H-7628** | SPEC 28: USB pair 0.25 mm tracks / 0.15 mm gap on L1 over L2 for 90 Ω (decision C-108). Standard stack-up, no surcharge expected; Economic PCBA accepts standard stack-ups only |
| Via Covering | **Tented** | all 944 vias (0.3 mm drill, 0.6 mm pad) are tented in the file |
| Min via hole size / diameter | 0.3 mm / 0.45 mm (default; the board uses 0.3 mm / 0.6 mm) | no surcharge |
| Board Outline Tolerance | ±0.2 mm (regular) | the 100.0 mm width must enter the box slots: see `docs/11_risks.md` E1 |
| Confirm Production File | Yes if offered free, otherwise No | lets you see JLCPCB's CAM data of the inner layers before production |
| Mark on PCB | "Remove Mark" if free, otherwise the default order number at any position | inside the box |
| Electrical Test | Flying Probe Fully Test | default |
| Gold Fingers, Castellated Holes, Edge Plating | **No** | |
| Blind / buried vias, back drill, press-fit, via-in-pad (filled) | none | the nine vias in the RP2040 pad are ordinary tented-type 0.3 mm vias inside the pad opening, not filled vias |
| Min track / spacing in the file | 0.15 mm / 0.15 mm | standard capability |

**PCB Remark** (copy):

> prototype v1. (1) The USB-C receptacle J701 overhangs the rear board edge by 1.3 mm on purpose (panel-mounted product). (2) Inner layer L3 (In2) is a split power plane with six areas; the gaps between the areas are intended. L2 (In1) is a solid ground plane. (3) The nine 0.3 mm vias in the exposed pad of U604 (QFN-56) are intended ground vias: please do not remove or plug them.

## 4. PCB assembly options

Switch *PCB Assembly* on.

| Option | Select | Why |
|---|---|---|
| **PCBA Type** | **Economic** | section 0 |
| **Assembly Side** | **Top Side** | every part is on the top side (SPEC 24) |
| **PCBA Qty** | **5** | all boards |
| Edge Rails / Fiducials | Not needed for Economic; if the page asks: "Added by JLCPCB" | the board has three 1 mm fiducials on the top side; jacks and the USB-C receptacle sit at the front and rear edges, so rails, if any, belong on the two side edges |
| **Confirm Parts Placement** | **Yes** | USD 0.45; JLCPCB shows its placement review before production. Needed because of section 8 |
| Parts Selection | By Customer | upload `bom.csv` / `cpl.csv` |
| Through-hole parts | **none assembled by JLCPCB** | they are not in the BOM (section 6) |
| Solder paste | default lead-free (Sn96.5 Ag3.0 Cu0.5) | RoHS |
| Board Cleaning | Yes if offered at small cost | flux residue beside the 10 MΩ input node (R101) and the megohm nodes of the meter and supervisor |
| Bake Components, Conformal Coating, X-ray, Function Test, Programming, Photo Confirmation | No | no BGA; firmware is flashed over USB (`firmware/README.md`) |
| Packaging | default (antistatic bubble bag) | |

**PCBA Remark** (copy):

> prototype v1, Economic PCBA, top side only. (1) Not in BOM/CPL on purpose, please leave unpopulated: all through-hole parts (J101, J401, J501, J502, J503, J901, RV101, RV301, RV302, SW501, U401, C102, C407, C409, C505, C507, C722, C725, C731) and the do-not-place parts X601, R629, R633. (2) J701 (USB Type-C, C165948) overhangs the board edge by 1.3 mm on purpose; its four shell legs go into plated slots. (3) U604 (RP2040, QFN-56, 0.4 mm pitch): pin 1 at the silkscreen mark. (4) U705 is ordered as C71136 (78L05G-AB3-R), SOT-89.

## 5. BOM and CPL upload

1. Upload **`bom.csv`** (columns Comment, Designator, Footprint, LCSC, Quantity) and **`cpl.csv`** (Designator, Val, Package, Mid X, Mid Y, Rotation, Layer). **76 BOM lines, 358 placements, all "top".** Both were written by the fabrication code of kicad-jlcpcb-tools (run without its window, `jlcpcb/src/make_bom_cpl.py`).
2. The parts page must match every line by its LCSC number: **65 Basic, 1 Preferred Extended (27 Ω, C25190), 10 Extended**; nothing unmatched, nothing short. The ten Extended types: OPA1679IDR, PCM5102APWR, RP2040, PCM1808PWR, TPS61085DGKR, P25Q16SH, USBLC6-2SC6, TYPE-C-31-M-12, SMD1206P075TFT, SWPA4030S100MT.
   - If the page shows **C25190 as plain Extended** (the Preferred flag comes from a library snapshot of 2026-11-18 and is not in the parts database): accept it, USD 3.07 more (CHF 0.6 per unit); 11 types are still within the limit of 15.
   - If the page shows **more than 11 Extended types**, a Basic part has changed its status: stop and compare with `stock_check.csv`.
3. JLCPCB lists the footprints that have no BOM line (the 19 through-hole parts, X601, R629, R633) and asks whether to continue: **yes, do not place**.
4. **U705 is ordered as C71136** (UTC 78L05G-AB3-R, Basic) although the schematic field says C2079 (CJ78L05, Extended): cost swap, decision C-J03. Same package and pin order.
5. The full list with manufacturer and manufacturer part number is `stock_check.csv` (assembled parts) and `loose_parts.csv` (hand-soldered parts); `bom.csv` is JLCPCB's upload format.
6. Not in the files on purpose (`src/excluded_parts.csv`): 3 do-not-place parts (X601, R629, R633), 19 through-hole parts, 6 net ties (NT701–NT706), 22 test pads, 3 fiducials.

## 6. Parts soldered by hand (order B, `loose_parts.csv`)

| Where | Designators | Part | LCSC | Per unit |
|---|---|---|---|---:|
| Main board | J101, J401 | Neutrik NMJ6HCD2, 6.35 mm jack (bass input, headphones) | C368502 | 2 |
| Main board | J501, J502 | HOOYA PJ-611C, 6.35 mm jack (line L / R) | C309280 | 2 |
| Main board | J503 | HOOYA DIN-327, XLR male | C309324 | 1 |
| Main board | RV101, RV302 | Alps RK09L12B0A31, 2 × 50 kΩ log (Gain, Volume) | C470474 | 2 |
| Main board | RV301 | Alps RK09L1220A1B, 2 × 100 kΩ linear (Mix) | C470470 | 1 |
| Main board | U401 | NJM4556AD, DIP-8 (headphone amplifier) | C2838125 | 1 |
| Main board | J901 | 2 × 7 header, 1.27 mm, right angle, X1321WR-2x07J-C40D18 | C2881827 | 1 |
| Main board | SW501 | SK12D07VG4 slide switch (ground lift) | C393937 | 1 |
| Main board | C407, C409, C722, C725, C731 | 470 µF / 16 V electrolytic, 8 × 12 mm | C43823 | 5 |
| Main board | C505, C507 | 47 µF / 63 V electrolytic, 6.3 × 11 mm | C359195 | 2 |
| Main board | C102 | 100 nF / 63 V film, 5 mm pitch | C600429 | 1 |
| Front panel PCB | SW901 | Dailywell 2MS1T1B1M1QES toggle, SPDT (pad) | C496169 | 1 |
| Front panel PCB | SW902 | Dailywell 2MD1T1B1M1QES toggle, DPDT (headphone gain) | C496170 | 1 |
| Front panel PCB | D901, D902, D903, D906 | LTST-C230KGKT green, reverse mount | C125106 | 4 |
| Front panel PCB | D904 | LTST-C230KFKT orange, reverse mount | C284942 | 1 |
| Front panel PCB | D905 | LTST-C230KRKT red, reverse mount | C125107 | 1 |
| Front panel PCB | J902 | 2 × 7 socket, 1.27 mm, straight through-hole, XKB X1321FV-2x07-C43D24 (soldered from the panel's outside face; replaces the SMD socket C3975133 of the schematic BOM, DECISIONS.md C-J14) | C2684726 | 1 |

Quantities to order for 5 units, with a few spares of the cheap parts, are in `loose_parts.csv` (column `qty_to_order`). LCSC may round a quantity up to its minimum or multiple: accept it. Not on the list: a DIP-8 socket for U401 (optional; soldering the NJM4556AD directly gives the better heat path, a socket is only needed for plan B of section 9) and wire for the two toggle switches.

JLCPCB's own part pages state that parts bought through JLCPCB "cannot be shipped separately": loose parts must come from LCSC.

## 7. One shipment for JLCPCB and LCSC (open item O10)

LCSC's FAQ "Combine LCSC & JLCPCB orders" (read 2026-11-23) describes the service: same customer account and same currency on both sites; the combined order cannot be split again; shipping is recalculated for the combined parcel; **LCSC can combine one JLCPCB order only**.

1. Use the same account (same customer ID) and USD on jlcpcb.com and lcsc.com.
2. Put the main board (with PCBA), the front panel PCB and the rear panel PCB into the JLCPCB cart and check them out **together as one order**. Save the cart first and read the summary once more before paying.
3. On lcsc.com put the parts of `loose_parts.csv` (and the enclosure phase's LCSC items) into the cart. At checkout choose to **combine with the JLCPCB order** just placed. If the JLCPCB order is not offered there, ask LCSC support before paying.
4. Shipping method: the cheapest tracked method to Switzerland (see `cost_estimate.md` section 6); declare the real value. Swiss import VAT (8.1 %) and the carrier's clearance fee are charged to you on delivery unless a duty-paid method is offered and chosen at checkout.
5. The box order (C, JLCMC) is placed separately.

## 8. Placement preview: what to check

After the BOM / CPL step JLCPCB shows the board with the parts drawn on it. Full table and method: `rotation_check.md` (291 of 358 placements verified against the library drawings; 67 not, of which 35 are polarised).

**Verified in this run (look anyway):**

1. **U604 RP2040** (QFN-56): pin-1 dot at the corner marked on the silkscreen.
2. **U704 TPS61085** (VSSOP-8), **U603 PCM5102A** (TSSOP-20), **U202, U203, U204, U802, U803 LM393** (SOIC-8), **U701 USBLC6** (SOT-23-6): pin 1.
3. **J701 USB-C**: opening towards the rear board edge, shell 1.3 mm outside the outline.
4. **Diodes D401, D403, D501, D503, D701, D705, D801, D803 (1N4148W) and D702, D703, D704, D802 (B5819W)**: cathode bar as on the silkscreen.
5. **Q101, Q102, Q103, Q201, Q702, Q801 (MMBT3904), Q701 (AO3401A), U801 (CJ431)**: three pads under three leads.
6. **Y601 crystal**.

**Not verified against a drawing: check each one**

7. **U101, U301 (OPA1679, SOIC-14), U201 (TL072, SOIC-8), U605 (flash, SOIC-8), U601, U602 (PCM1808, TSSOP-14)**: pin-1 dot of the preview at the pin-1 mark of the silkscreen. A wrong rule would show them turned by 180°.
8. **U705 (78L05, SOT-89)**: tab on the wide pad, three leads on the three small pads.
9. **SOT-23 parts without a drawing: Q401–Q404, Q501–Q504 (AO3400A), Q703, Q802–Q805 (SS8550), U702, U703 (XC6206), D201, D402, D404, D502, D504–D508, D601–D604 (BAV99)**: three pads under three leads. A wrong rule would show them turned by 90°.

If a part is turned in the preview, correct it there (or tell JLCPCB in the placement confirmation) and note the change. Do not correct a part of the "verified" group without reading `rotation_check.md` again.

## 9. Parts with a supply risk, and what to do

| Part | Finding (2026-11-23) | Action |
|---|---|---|
| **Alps RK09L12B0A31** (Gain, Volume; 2 × 50 kΩ log) | Listed as obsolete by a distributor index (last-time buy 2025-10-31, last shipment 2026-01-31); not in Alps' current RK09L list. JLCPCB's library holds 1 089 pieces | Enough for this build: order now, and take 2 spares if a later repair matters. **No electrical drop-in exists** in Alps' current list: every current RK09L dual is 10 kΩ. Mechanical drop-in (same footprint, horizontal, 15 mm flat shaft, M9 bushing): **RK09L12B0A4S** (2 × 10 kΩ log 15A, no detent, C28224284, 20 in the library). It changes the Gain law and the load on the stages that drive the pots, so it needs a schematic revision, not just another order line |
| **Alps RK09L1220A1B** (Mix; 2 × 100 kΩ linear) | **No centre detent** (distributor description: "dual unit, horizontal, 15 mm, without detent, 100 kΩ B"); RS lists it as discontinued; not in Alps' current list. Library stock 1 111 | Enough for this build. Mechanical drop-in with a centre detent: **RK09L122002H** (2 × 10 kΩ linear 1B, 15 mm flat shaft, centre detent, C25481564, 14 in the library); it also needs a schematic check (the cross-fader then loads the sources with 10 kΩ instead of 100 kΩ) |
| **NJM4556AD** (DIP-8) | 172 in JLCPCB's library; LCSC's own stock was 0–12 in earlier snapshots (risk P8) | Plan B: buy NJM4556AD from a franchised distributor that delivers to Switzerland duty paid (cost: `cost_estimate.md` section 7). Emergency stand-in for bring-up only: NE5532P in a DIP-8 socket (less output current: not for the release). The SMD version NJM4556AM (C3018893, 3 454 in stock) does **not** fit the footprint and was rejected for its power rating (decision C-044) |
| **NMJ6HCD2** (2 per unit) | 405 in the library | Any Neutrik distributor as second source |
| **SMD1206P075TFT** polyfuse | 13 349 in stock. Data sheet values (third-party copies of the manufacturer's table): hold 0.75 A, trip 1.5 A at 23 °C, 8 V, 100 A, R min 0.090 Ω, R1 max 0.290 Ω, hold current 0.59 A at 50 °C and 0.41 A at 85 °C | Agrees with the design assumptions (0.6 A at 50 °C, 90–290 mΩ; two in parallel carry 0.25 A each in normal use). Read the manufacturer's sheet on JLCPCB's part page once before ordering |

## 10. Lead-free HASL and the 0.4 mm QFN (risk P6)

JLCPCB's Economic PCBA accepts 0.4 mm IC pin spacing and does not ask for ENIG for QFN packages; ENIG is the usual advice for BGA and finer pitches. Lead-free HASL pads are less flat than ENIG pads, so a bridge or an open pin under the RP2040 is possible; JLCPCB inspects optically (AOI), and a QFN can be reworked with hot air. If JLCPCB's review asks for ENIG, or if you prefer the safe side: select **ENIG, 1 U"** instead; estimated extra cost USD 15–20 for the 5 boards (about CHF 3.4 per unit, still inside the hard limit).

## 11. Step by step

1. Section 1: box verified, stock re-checked.
2. Upload `gerbers.zip`; check 100 × 100 mm and 4 layers; in the Gerber viewer look at L2 (one solid area) and L3 (six areas).
3. Set the PCB options of section 3; paste the PCB remark.
4. Switch on PCB Assembly; set the options of section 4; paste the PCBA remark.
5. Next → upload `bom.csv` and `cpl.csv`.
6. Parts page: 76 lines matched, none short; 10 Extended (11 if the 27 Ω resistor is not Preferred). Confirm "do not place" for the parts without a BOM line.
7. Placement preview: the checks of section 8.
8. Compare the quote with `cost_estimate.md` section 1. A difference of more than about 15 % deserves a look (usually the bare-board price, a part price or the Extended count).
9. Save to cart. Add the two panel PCBs (`enclosure/order/order_settings.md`) to the same cart.
10. **Stop and read the summary once more before paying.** Check out the three items as one order.
11. LCSC: cart from `loose_parts.csv`, combine with the JLCPCB order (section 7), pay.
12. Answer JLCPCB's placement confirmation e-mail.
13. JLCMC: order the boxes separately (`enclosure/order/`).

## 12. Lead time (estimate)

4-layer boards with lead-free HASL: about 4–5 working days; Economic PCBA: 1–3 working days after the boards; the combined parcel leaves when the LCSC parts and the three board items are together; shipping 5–12 days depending on the method. Plan on two to three weeks.
