# bass-(inter)face · prototype v1 — JLCPCB order settings (PCB + PCBA)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | JLCPCB order package: what to select on the order pages (SPEC 26–29) |
| Date | 2026-11-20 (stock and prices queried on this day) |
| Board | `hardware/bass-interface.kicad_pcb`, sha256 `5daf6fc14cd4cac432eae528df1279d4c68d0e9a533df2f3cec9b890861b58b0` |
| Files | `gerbers.zip`, `bom.csv`, `cpl.csv` in this folder |

Nothing has been ordered, uploaded or paid for. Option names are those of jlcpcb.com as far as they are known; where the page words an option differently, choose by the value given here.

## 0. Before you start (in this order)

1. **Secure the two thin-stock parts first.** `TPS7A3901DSCR` (C2685819) had **10 pieces** in JLCPCB's library on 2026-11-20 (30 two days earlier, 6 during the day); the board needs 5. `ACJS-MHOM` (C4991596) had 66; the board needs 20. In your JLCPCB account open *Parts Manager → Order Parts → JLCPCB Parts* and pre-order 5 × C2685819 and 20 × C4991596 (they are then reserved for your assembly order; the price is the same as in the BOM).
   If C2685819 is gone: *Parts Manager → Order Parts → Global Sourcing Parts*, search `TPS7A3901DSCR`, buy 6 pieces, wait until they are in "My Parts Lib" (typically 1–2 weeks), then place the assembly order. Fees: `cost_estimate.md` §6. No Global Sourcing is needed while the stock lasts, so there is no `global_sourcing.csv`.
2. Re-run the stock check on the day you order: `.venv/bin/python jlcpcb/src/stock_check.py` (rewrites `stock_check.csv`; every row must say OK).
3. Open `hardware/bass-interface.kicad_pcb` in KiCad once and go through `docs/05_layout_notes.md` §16. If you change anything, the whole package must be regenerated (`jlcpcb/src/README.md`).

## 1. Upload

jlcpcb.com → *Order now* → upload **`gerbers.zip`**. The viewer must show a 4-layer board of **113.4 × 122.4 mm**: a large section (main board, 113.4 × 93.4 mm) and a narrow one (front board, 103 × 24 mm) joined by three bridges.

## 2. PCB options

| Option | Select | Why |
|---|---|---|
| Base Material | FR-4 | |
| Layers | **4** | SPEC 21–25 |
| Dimensions | 113.4 × 122.4 mm (read from the file) | |
| PCB Qty | **5** | |
| Product Type | Industrial/Consumer electronics | |
| **Different Design** | **2** | The file holds two boards joined by mouse-bite bridges. JLCPCB counts designs "separated by v-cuts, mouse bites or milling slots". See §5 |
| Delivery Format | Single PCB. If the page forces a choice after "Different Design = 2", take *Panel by Customer*, 1 column × 1 row | The outline is one closed contour; the panel is the file itself |
| PCB Thickness | **1.6 mm** | stack-up |
| PCB Color | Green | cheapest, shortest lead time; not visible in the enclosure |
| Silkscreen | White | |
| Material Type | FR-4 TG135–140 (or the 4-layer default the page offers at no surcharge) | |
| Surface Finish | **ENIG**, gold thickness 1 U" | RP2040 QFN-56 with 0.4 mm pitch, two 0.5 mm pitch SON-10 with exposed pad, TSSOP-30 at 0.5 mm, USB-C at 0.5 mm, FFC connectors: flat pads matter. HASL (uneven pads) saves about USD 15–20 for the lot and risks bridges or opens under the QFN; rejected (`cost_estimate.md` §8) |
| Outer Copper Weight | **1 oz** | |
| Inner Copper Weight | **0.5 oz** | |
| Specify Layer Sequence | Yes: L1 `…-F_Cu.gtl`, L2 `…-In1_Cu.g1`, L3 `…-In2_Cu.g2`, L4 `…-B_Cu.gbl` | L2 is the ground plane; the USB pair on L1 needs it as reference |
| **Impedance Control** | **Yes**, stack-up **JLC04161H-7628** | 90 Ω USB pair: 0.25 mm tracks, 0.15 mm gap on L1 over L2 (decision D-084). No surcharge for this stack-up |
| Via Covering | **Tented** | all 666 vias are tented in the file (0.3 mm drill, 0.6 mm pad) |
| Min via hole size / diameter | 0.3 mm / 0.45 mm (the default; the board uses 0.3 mm / 0.6 mm) | no surcharge |
| Board Outline Tolerance | ±0.2 mm (regular) | |
| Confirm Production File | **Yes** | free; lets you look at JLCPCB's CAM data for the bridges and the inner layers before production |
| Mark on PCB / Remove Order Number | default (cheapest) | the boards are inside the enclosure |
| Electrical Test | Flying Probe Fully Test | default |
| Gold Fingers | **No** | |
| Castellated Holes | **No** | |
| Edge Plating | **No** | |
| Press-fit holes, blind/buried vias, back drill, via-in-pad | none | |
| Min track / spacing in the file | 0.15 mm / 0.15 mm | inside the standard capability, no surcharge |

Remark for the PCB (field *PCB Remark*):

> Two sections joined by three mouse-bite bridges (0.5 mm holes in the outline layer, 0.8 mm pitch). Please keep the bridges and do not change the outline. The four 3.6 mm circles in the outline layer are unplated mounting holes. Inner layer L3 (In2) is a split power plane with eight areas: gaps of 0.3 mm are intended.

## 3. PCB assembly options

Switch *PCB Assembly* on.

| Option | Select | Why |
|---|---|---|
| **PCBA Type** | **Standard** | Parts on both sides. JLCPCB's Economic service places one side only (capabilities page, 2026-11-20). Why both sides: `docs/05_layout_notes.md` §5 (decision D-122) |
| **Assembly Side** | **Both Sides** | main board: ICs and connectors on top, 248 chip parts below; front board: panel parts in front, 62 parts on the rear |
| PCBA Qty | **5** (all boards) | |
| **Edge Rails / Fiducials** | **Added by JLCPCB** | Standard PCBA needs rails. The file has three 1 mm fiducials per side on the main section and no rails. Ask for rails on the **left and right** edges only (remark below): jacks, USB-C and the FFC connector overhang the other edges |
| Tooling Holes | Added by JLCPCB | |
| **Confirm Parts Placement** | **Yes** | USD 0.45; JLCPCB shows its placement review before production |
| Parts Selection | By Customer | upload `bom.csv` / `cpl.csv` |
| Through-hole parts | **assembled by JLCPCB** (do not deselect them) | SPEC 26: 13 parts, 79 joints, all in the library as hand-soldered parts (§6) |
| Board Cleaning | Yes if offered at small cost | flux residue next to the 10 MΩ input node and the megohm supervisor nodes |
| Bake Components, Conformal Coating, X-ray, Function Test, Programming | No | no BGA; firmware is flashed over USB (`firmware/README.md`) |
| Depanel boards & edge rails before delivery | Yes for the rails. The two sections may stay joined | you cut the three bridges yourself (assembly guide) |
| Solder paste | default lead-free SAC305 | |

Remark for assembly (field *PCBA Remark*; copy it):

> 1) Assemble both sides. 2) Please add the edge rails on the two long edges (left/right in the top view, 122.4 mm). The other two edges carry overhanging connectors (6.35 mm jacks, XLR, USB-C, FFC connector). Attach the rails with mouse bites or as JLCPCB sees fit; components are within 1 mm of these edges (no V-cut next to them).
> 3) All through-hole parts must be HAND-SOLDERED, not wave or selective soldered: SMD parts sit within 1.4 mm of their solder joints on the solder side:
> J501: C505 Q502 R507 · J502: C511 Q504 R514 R515 · J503: C520 Q505 · J504: C527 R531 · J505: C532 C533 R536 · RV301: C201 R204 R209 U201 U204 · RV302: R211 R216 R220 U202 U205 · RV303: C310 R309 U302 · SW301: R304 · SW302: R311.
> 4) The front section (narrow board) carries its through-hole parts (RV301–RV303, SW301, SW302), six LEDs and FFC connector J301 on the top side; their pins are soldered on the bottom side between SMD parts.
> 5) J301 and J302 are FFC connectors: keep the slide locks closed. 6) Do not separate the two sections if this needs extra handling of the assembled boards; rails may be removed.

## 4. BOM and CPL upload

1. Upload **`bom.csv`** (columns Comment, Designator, Footprint, LCSC, Quantity) and **`cpl.csv`** (Designator, Val, Package, Mid X, Mid Y, Rotation, Layer). 109 BOM lines, 468 placements (158 top, 310 bottom).
2. The parts page must match every line by its LCSC number: 67 Basic, 5 Preferred Extended, 37 Extended; nothing "unmatched", nothing "shortfall". If a part shows a shortfall, stop and use the fallback in `stock_check.csv` (column `fallback`).
3. The full BOM with manufacturer and manufacturer part number for every line (SPEC deliverable 6) is **`stock_check.csv`** (and `hardware/bom_schematic.csv`); `bom.csv` is JLCPCB's upload format and has no manufacturer column.
4. Not in the files on purpose: 19 test pads, 6 fiducials, and the **FFC jumper** (24 conductors, 1.0 mm pitch, 50 mm, **type B = contacts on opposite sides**, LCSC **C42434354**, SHOU HAN FFC-1.0-24P-50mm-B). It is a loose part that JLCPCB cannot fit: order 10 pieces from lcsc.com (about USD 1 plus shipping) or any equal cable.

## 5. The two-section outline: rule, fee and risk (stated plainly)

- **Rule.** JLCPCB's order page asks for the number of different designs in a file "separated by v-cuts, mouse bites or milling slots". This file has two.
- **Fees.** PCBA: *Panel fee* = USD 51.12 × (designs − 1) for double-sided Standard PCBA (JLCPCB "PCB Assembly Cost" page, updated 2026-10-22) = **USD 51.12**. PCB: a surcharge for the second design is added by the quote page; JLCPCB publishes no table for it (estimate in `cost_estimate.md`).
- **Risk.** If you enter "1", the order may be put on hold and re-priced by the reviewer, or the front section may be treated as scrap frame. Entering 2 is the safe choice and is in the estimate. If the order is refused altogether, the fallback is two orders, with a restriction: the front section (103 × 24 mm) is below JLCPCB's 70 × 70 mm minimum for Standard PCBA and cannot be ordered alone; it would go as a panel at least 70 mm high with rails (e.g. two front sections side by side), in a second order beside the main board. Extra cost not estimated here (a second setup, stencil and set of feeder fees, plus new panel data).
- The mouse bites follow JLCPCB's capability table (hole 0.5–0.8 mm, 0.2–0.3 mm web between holes; here 0.5 mm holes at 0.8 mm pitch, five per row; the middle bridge has 2 + 2 holes beside a 3.4 mm ground web on L2). JLCPCB's own guide recommends 0.6 mm holes and five to eight per set: within tolerance, not ideal. The sections are 5 mm apart (minimum 1.2 mm).
- The front section has no fiducials of its own; it is placed from the main section's fiducials across the bridges. JLCPCB adds rail fiducials when it adds the rails.

## 6. Through-hole parts: what JLCPCB's library says (2026-11-20)

All nine through-hole part numbers are flagged *assemblyProcess = THT*, *assemblyMode = manualWeld* (hand soldering) and can be ordered for assembly; none needs a fixture or a special fee according to the library, and none is marked as unavailable for assembly.

| Part | LCSC | Qty / board | Stock | Side |
|---|---|---|---|---|
| Neutrik NMJ6HCD2 (J101, J401) | C368502 | 2 | 591 | top, main |
| Amphenol ACJS-MHOM (J501–J504) | C4991596 | 4 | 66 | top, main |
| Neutrik NC3MAAH (J505) | C368463 | 1 | 231 | top, main |
| SHOU HAN SK12D07VG4 (SW501) | C393937 | 1 | 68 000 | top, main |
| Alps RK09L1140A2U (RV301) | C470448 | 1 | 2 610 | panel face, front |
| Alps RK09L1240A12 (RV302) | C380211 | 1 | 639 | panel face, front |
| Alps RK09L12D0A1T (RV303) | C470488 | 1 | 188 | panel face, front |
| Dailywell 2MS1T1B1M2QES (SW301) | C908280 | 1 | 708 | panel face, front |
| Dailywell 2MD3T1B1M2QES (SW302) | C908283 | 1 | 210 | panel face, front |

All through-hole parts are on the top side of their section, so one hand-soldering pass from below is enough. The USB-C receptacle (SMD) has four shell legs in slots; they are soldered with the reflow or by hand.

## 7. FFC connector and cable (hand-over check)

- **J301 / J302 = JUSHUO AFA07-S24FCA-00 (C262726): bottom contact, confirmed.** Manufacturer drawing "1.0 Pitch H=2.5 FPC ZIF R/A **Lower** Type", part-number key `AFA07-S ** F * A`: contact type **F = Lower** (E would be Upper), plating C = matte tin, packing A = tape and reel. JLCPCB's library attribute says "Contact Type: Bottom Contact". Cable thickness 0.3 mm.
- **Cable C42434354 = type B, confirmed from the library attributes only**: "Contact Location: Reverse", 24 conductors, 1 mm pitch, 50 mm, 4 mm stripped, 8 mm stiffeners at both ends, 0.3 mm insert thickness. No manufacturer drawing is published for it: look at the cable when it arrives (contacts on opposite faces at the two ends) before plugging it in.
- With two bottom-contact connectors and a type-B cable, pin n of J301 meets pin n of J302 only for the cable path of `docs/05_layout_notes.md` §6 (J301 mouth downwards, J302 mouth to the front, one 90° bend). The test plan measures the rails at J302 / U101 before the front board is trusted.

## 8. Placement preview: what to check (step 9 of the procedure)

After the BOM / CPL step JLCPCB shows both sides with the parts drawn on the board. Check at least:

1. **U605 RP2040** (QFN-56): pin-1 dot at the corner marked by the triangle on the silkscreen.
2. **U706 TPS7A3901, U401 OPA1622** (SON-10): pin-1 dot at the silkscreen triangle. Both have a per-part rotation rule (270°).
3. **U705 TPS61085** (VSSOP-8) and the four **OPA1678** (U101, U301, U302, U501; two of them on the bottom): pin 1 at the triangle.
4. **U603 PCM1865, U604 PCM5102A** (TSSOP), **U606 flash**, **U502 / U503**, the six **LM393** and **U201** (SOIC, four of them on the bottom): pin 1.
5. **All SOT-23 parts** (49): three pads under three leads. Per-part rule 180° instead of the database's −90°.
6. **J701 USB-C**: opening towards the board edge. Per-part rule 0° instead of the database's 180°.
7. **Seven electrolytic capacitors** (C108, C109, C530, C531, C717, C721, C809): the "+" of the silkscreen at the chamfered corners of the can base. Per-part rule 0° instead of the database's 180°.
8. **Six LEDs** on the front section (D203–D208) and the diodes on the bottom: cathode mark as on the silkscreen.
9. **J301 / J302**: latch side towards the cable (J302: towards the front edge of the main board; J301: towards the lower edge of the front board).
10. **Bottom side:** switch the preview to the bottom side and check pin 1 of U201 and U301, the cathode of D201, and one SOT-23 (Q502). The bottom-side angle rule (180° − KiCad angle) is the one kicad-jlcpcb-tools and KiKit both use; it is not proven against JLCPCB's machines.
11. Through-hole parts are drawn at the right place; **J501–J504 (ACJS-MHOM) may be missing from the preview** because JLCPCB has no footprint drawing for this part (`rotation_check.md` §4): their pins fit one way only.

Full table and method: `rotation_check.md`.

## 9. Step by step

1. §0: pre-order C2685819 and C4991596; re-run the stock check.
2. Upload `gerbers.zip`; check size 113.4 × 122.4 mm and 4 layers.
3. Set the PCB options of §2; paste the PCB remark.
4. In the Gerber viewer look at L2 (solid ground, one area, crossing only the middle bridge) and L3 (eight areas, no copper in the bridges).
5. Switch on PCB Assembly; set the options of §3; paste the assembly remark.
6. Next → upload `bom.csv` and `cpl.csv`.
7. Parts page: 109 lines matched, none missing, none deselected. Note the totals.
8. Compare the quote with `cost_estimate.md`; a difference of more than about 15 % deserves a look (usually a part price or the design count).
9. Placement preview: the checks of §8. Do not correct a rotation in the viewer without re-reading `rotation_check.md`; note what you change.
10. Shipping: DHL Express or the cheapest tracked option to Switzerland; declare the real value. Import VAT is collected by the carrier.
11. Save to cart. **Stop here and read the summary once more before paying.** Answer the production-file confirmation and the placement confirmation e-mails (both were requested above).
12. Separately: order the FFC jumpers (C42434354) from lcsc.com; order the enclosure (`enclosure/order/`).

## 10. Lead time (estimate)

Standard PCBA: 4 or more working days for assembly after the boards (4-layer ENIG: about 4–5 days), plus the hand soldering, plus 3–5 days express shipping: plan on two and a half to three weeks, and one to two weeks more if a part has to come through Global Sourcing.
