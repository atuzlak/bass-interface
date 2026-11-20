# bass-(inter)face · prototype v1 — review of phase `jlcpcb` (attempt 1)

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | Independent review of the JLCPCB order package (SPEC 26–29, deliverables 5–6, philosophy "Cost") |
| Date | 2026-11-20 |
| Board reviewed | `hardware/bass-interface.kicad_pcb`, sha256 `5daf6fc1…61b58b0` (unchanged during the review) |
| Gate | `.venv/bin/python scripts/phase.py check jlcpcb` → 14/14 (re-run by me, twice) |

Package files as reviewed (sha256, first 16 hex digits). `bom.csv`, `cpl.csv`, `stock_check.csv`, `cost_estimate.md` and `rotation_check.md` were rewritten by the phase agent at 10:02–10:04 while this review was running; everything below refers to this final state.

| File | sha256 |
|---|---|
| `jlcpcb/gerbers.zip` | `b25228bc89beda43` |
| `jlcpcb/bom.csv` | `20bb05bb21b765d4` |
| `jlcpcb/cpl.csv` | `68d4200761a46e95` |
| `jlcpcb/stock_check.csv` | `d6a71b6ad1c998d9` |
| `jlcpcb/order_settings.md` | `7deee33e646c57f4` |
| `jlcpcb/cost_estimate.md` | `fae88328b43f29ec` |
| `jlcpcb/rotation_check.md` | `67addf38a7d82b59` |

## 1. Summary

The package is orderable as delivered. I found no blocker and no major finding.

- **Gerbers** are exactly what the delivered board produces: I re-exported from a copy of the board with `kicad-cli` 10.0.8 (`--check-zones`) and all 13 files are identical apart from the date lines.
- **BOM and CPL** contain each of the 468 assembled footprints exactly once, with the right LCSC number, side and position. The 25 excluded footprints are the 19 test pads and 6 fiducials.
- **Rotations**: my own placement code (written independently of `rotation_check.py`) agrees with the CPL for all 464 placements that have library data. I checked the library data itself against a fresh download for 19 part numbers covering every polarised class.
- **Stock**: 49 live queries match `stock_check.csv`. Nothing is short. Two parts are thin (TPS7A3901DSCR 10 in stock for 5 needed, ACJS-MHOM 66 for 20) and the pre-order instruction covers them.
- **Cost**: the arithmetic is right and every assembly unit price matches JLCPCB's price page of 2026-10-22. The PCB price, shipping and clearance fee are estimates and are labelled as such.

What I could not verify: JLCPCB's bottom-side rotation convention against a real machine (finding N3), the PCB price (no quote was made), and fresh library footprints for more than 19 part numbers, because EasyEDA's server throttled my requests after 13.

## 2. Requirement table

| Req. | Verdict | Evidence |
|---|---|---|
| 26 – everything assembled by JLCPCB, parts in stock, few Extended parts, Global Sourcing fees | ✅ | 109 BOM lines, all found in JLCPCB's library today. All nine through-hole part numbers return `assemblyProcess = THT`, `assemblyMode = manualWeld`, `fixtureFlag = False`. Library split confirmed live: 67 Basic, 5 Preferred Extended, 37 Extended (28 SMD + 9 THT). No Global Sourcing needed; contingency fees stated in `cost_estimate.md` §6. The FFC jumper is a loose part and correctly not in the BOM. |
| 27 – top side if possible, else say why Standard | ✅ | 158 top / 310 bottom placements (main 144 / 248, front 14 / 62), counted on the board. Reason stated (`order_settings.md` §3, `docs/05` §5, D-122). JLCPCB's capabilities page confirms Economic is single-sided only. The saving given up (≈ USD 184) is stated and re-added by me. |
| 28 – JLCPCB 4-layer rules, standard stack-up, 90 Ω pair | ✅ | Order settings name JLC04161H-7628, 1.6 mm, 1 oz / 0.5 oz, impedance control. Drills: 0.3 mm vias (666), plated slots 0.6–1.1 mm wide, NPTH 0.65 / 1.6 mm, all inside JLCPCB's capability. 0.25 / 0.15 mm pair over 0.21 mm prepreg gives about 92 Ω by a closed-form estimate (the calculator value was reviewed in the PCB phase). |
| 29 – Gerber + drill zip, BOM, CPL with verified rotations, order settings | ✅ | §3–§6 below. |
| Deliverable 5 – order package | ✅ | All files of the file contract present; `global_sourcing.csv` correctly absent. |
| Deliverable 6 – full BOM with manufacturer and LCSC numbers, cost for 5 boards | ✅ | `stock_check.csv` carries MPN, manufacturer, LCSC and designators for all 109 lines (`bom.csv` is JLCPCB's upload format without manufacturer, see N5). Cost estimate covers PCB, assembly fees, parts, sourcing and shipping. |
| Philosophy "Cost" – cost per unit, drivers, savings considered and rejected | ✅ | USD ≈ 157 landed per board, five drivers ranked, nine rejected savings with reasons (`cost_estimate.md` §5, §8). |
| Version marking | ✅ | "bass-(inter)face · prototype v1" heads `order_settings.md`, `cost_estimate.md`, `rotation_check.md`, `src/README.md`; both silkscreen strings plot with the "·" (rendered from the zip). |
| Decisions recorded | ✅ | D-160 … D-169 in `DECISIONS.md`; toolchain additions in `docs/toolchain.md` §7. `scripts/`, `sim/`, `hardware/` and `SPEC.md` are unmodified. |

## 3. Gerbers (task 1)

| Check | Result |
|---|---|
| Content of the zip | 11 Gerbers + 2 drill files: `F_Cu.gtl`, `In1_Cu.g1`, `In2_Cu.g2`, `B_Cu.gbl`, `F/B_Mask.gts/.gbs`, `F/B_Paste.gtp/.gbp`, `F/B_Silkscreen.gto/.gbo`, `Edge_Cuts.gm1`, `PTH.drl`, `NPTH.drl`. Protel names JLCPCB recognises. No job or map file. |
| Corresponds to the delivered board | Re-export from a byte-identical copy: 13 of 13 files identical after removing date lines. Nothing from a stale board. |
| Plane copper | In1 738 241 bytes, one region. In2 790 018 bytes, eight regions. Both carry 755 flashes. |
| Outline | One closed outline, 113.4 × 122.4 mm, with 34 inner contours: 28 mouse-bite circles of 0.5 mm, two slots between the sections (37.5 × 5 and 20.5 × 5 mm), four 3.6 mm mounting holes. Board area 129.7 cm². |
| Drills | 755 plated (smallest 0.3 mm, 21 slots), 4 unplated. Same origin as the Gerbers (absolute, negative Y), which is also the CPL origin. |
| Silkscreen "·" | Rendered the front-board string from the zip: "bass-(inter)face · prototype v1 · 2026-11-20" plots with both dots. The main-board string does too. |
| Flat-panel collisions | Bounding boxes from `hardware/bass-interface.step`: the noses of J101 / J401 end 2.3 mm short of the toggle bodies on the front section, so the joined panel can be assembled. |

## 4. BOM and CPL (task 2)

Compared against the board through the pcbnew API.

- 493 footprints on the board, 468 in the CPL, no duplicate, none missing, none extra. The 25 not listed are 19 `TestPoint_Pad_D1.5mm` and 6 `Fiducial_1mm_Mask2mm`, all flagged as excluded on the board.
- BOM: 109 lines, 468 designators, every quantity equals its designator count. Value, footprint and LCSC number of every designator match the board fields, and the LCSC numbers match `hardware/bom_schematic.csv` (109 lines, 0 differences).
- Layer matches the board side for all 468 rows. C517 / C518 are `bottom`; C206 is `top` at (87.36, 141.82) on the front section.
- Positions equal the footprint anchor except for seven parts whose anchor is not their centre (J301, J302, J505, J701, RV301–RV303); there the plugin's pad-centre position is used, and the pad-level fit below confirms it lands on the pads.

## 5. Rotations (task 3)

**Method.** My script places the library footprint at the CPL position and angle and measures each library pad against the board pad of the same number. Top side: `p = P + R(θ)·q`. Bottom side: mirror left-right, rotate clockwise as seen from the top, `p = P + R(−θ)·(−qx, qy)`. For each part I also tried +90°, +180° and +270°; "next best" is the smallest error among those.

**Library data.** Fresh downloads for 13 part numbers through easyeda2kicad's API client, then 6 more through a second route after the server returned 403. All 19 agree with the phase's cache in `src/ee_footprints/`. For the remaining part numbers I used the cache.

| Class | Part checked | Side | KiCad angle → CPL | Library footprint | Error at CPL angle | Next best | Data | Result |
|---|---|---|---|---|---|---|---|---|
| QFN-56 | U605 RP2040 | top | 0 → 0 | LQFN-56 | 0.01 mm, 57 pads | 6.09 | fresh | ✅ |
| TSSOP-30 | U603 PCM1865 | top | 90 → 0 | TSSOP-30 …-BL | 0.01 | 6.39 | fresh | ✅ |
| TSSOP-20 | U604 PCM5102A | top | 90 → 0 | TSSOP-20 …-BL | 0.01 | 5.80 | fresh | ✅ |
| VSSOP-8 | U101, U501 OPA1678 | top | 90 → 0 | VSSOP-8 …-BL | 0.09 | 3.37 | fresh | ✅ |
| VSSOP-8 | U301, U302 OPA1678 | bottom | 0 → 90 | same | 0.09 | 3.37 | fresh | ✅ |
| VSSOP-8 | U705 TPS61085 | top | 90 → 0 | VSSOP-8 …-BL | 0.02 | 3.31 | fresh | ✅ |
| SOIC-8 | U802–U804 LM393 | top | 90 → 0 | SOIC-8 …-BL | 0.23 | 4.65 | fresh | ✅ |
| SOIC-8 | U203–U205 LM393 | bottom | 90 → 0, 0 → 90 | same | 0.23 | 4.65 | fresh | ✅ |
| SOIC-8 | U502 OPA1692, U606 flash | top | 90 → 0, 0 → 270 | SOIC-8 …-BL | 0.12, 0.06 | 4.54 | fresh | ✅ |
| SOIC-14 | U201 TLV9304 | bottom | 90 → 0 | SOIC-14 …-BL | 0.14 | 6.57 | fresh | ✅ |
| SON-10 | U401 OPA1622 | top | 0 → 270 | VSON-10 …-BL-EP | 0.01, 11 pads | 2.52 | fresh | ✅ |
| SON-10 | U706 TPS7A3901 | top | 0 → 270 | WSON-10 …-BL-EP | 0.08, 11 pads | 2.51 | fresh | ✅ |
| SOT-23 | Q101 MMBT3904 (29 pcs, both sides) | top | 0 → 180 | SOT-23-3 …-BR | 0.06 | 1.95 | fresh | ✅ |
| SOT-23 | U601 / U202 CJ431 | top / bottom | 0 → 180, 90 → 270 | SOT-23-3 …-BR | 0.30 | 2.19 | fresh | ✅ |
| SOT-23 | 2N7002, MMBFJ113, 2SC3326, AO3401A | both | all rows | …-BR | ≤ 0.30 | ≥ 1.95 | cache | ✅ |
| SOT-23-5 | U702 LP5907 | top | 90 → 270 | SOT-23-5 …-BR | 0.16 | 2.26 | fresh | ✅ |
| SOT-23-6 | U704 TPS2553, U701 USBLC6 | top | 0 → 180, 90 → 0 | …-BR, …-BL | 0.21, 0.01 | ≥ 2.11 | cache | ✅ |
| SOD-123 | D201 1N4148W | bottom | 90 → 90 | SOD-123F …-RD, pad 1 = K | 0.08; K lands on `M_N1` (board pad 1) | 2.39 | fresh | ✅ |
| SOD-123 / SMA | D702 B5819W, D501 BZT52, D701 SS14 | bottom / top | all rows | pad 1 = cathode | ≤ 0.05; cathode on board pad 1 | ≥ 2.32 | cache | ✅ |
| LED 0603 | D207 red KT-0603R | top | 0 → 0 | LED-SMD …-R-RD, pad 1 = **A** | 0.04 by function; A lands on `LED5_A` | – | fresh | ✅ |
| LED 0603 | D203 green NCD0603G1 | top | 0 → 0 | LED0603-RD_1, pad 1 = **K** | 0.01; K lands on `LED1_K` | 1.12 | fresh | ✅ |
| LED 0603 | D206 amber, D208 white | top | 0 → 0 | …-R-RD, pad 1 = A | ≤ 0.06 by function; K on `LED4_K`, `F_CONN_K` | – | cache | ✅ |
| Electrolytic | C108 (5 × C2895277) | top | 90 → 90 | CAP-SMD …-FD-1 | 0.00; pad 1 on `GAIN_C`, pad 2 on GND | 5.94 | fresh | ✅ |
| Electrolytic | C530 (2 × C51953411) | top | 0 → 0 | CAP-SMD …-FD_1 | 0.00 | 5.94 | fresh | ✅ |
| Crystal 3225 | Y601, Y602 | top | 0 → 0 | CRYSTAL-SMD_4P …-BL | 0.00, 4 pads | 1.97 | cache | ✅ |
| USB-C | J701 | top | 180 → 180 | USB-C_SMD-TYPE-C-31-M-12_1 | 0.12, pads matched by name (A1B12→A1, B8→B8 …), shell legs on SH | 3.18 | fresh | ✅ |
| FFC 24-pin | J301, J302 | top | 180 → 180 | FPC-SMD_P1.00-24P | 0.18, 26 pads | 1.96 | cache | ✅ |
| Inductor, beads | L701, FB701–703 | both | – | not polarised | ≤ 0.09 | – | cache | ✅ |
| Toggles, slide switch | SW301, SW302, SW501 | top | – | pin pattern symmetric under 180° | 0.00 | – | cache | ✅ |
| Pots | RV301–RV303 | top | −90 → 180 | RES-ADJ-TH_RK09L… | 0.05, terminals 1–3 / 1–6 | ≥ 3.57 | cache | ✅ |
| 6.35 mm jack | J101, J401 NMJ6HCD2 | top | −90 → −90 | AUDIO-TH_NMJ6HCD2 | 0.00; library pads 1–6 land on T, R, S, TN, RN, SN | – | cache | ✅ |
| XLR | J505 | top | 180 → 180 | CONN-TH_NC3MAAH | 0.13 | 2.79 | cache | ✅ |
| 6.35 mm jack | J501–J504 ACJS-MHOM | top | – | none in the library | not verifiable | – | – | see N6 |
| Chip R / C | all 0603 / 0805 / 1206 rows | both | – | not polarised | ≤ 0.12 | – | cache | ✅ |

Three points I checked specifically because the per-part rules contradict the community database:

- **Electrolytics (0° instead of the database's 180°).** In the fresh data the symbol of C2895277 has its "+" drawn at pin 1, and the footprint of C51953411 carries a "+" text on the pad-1 side. Pad 1 is at −4.2 mm in both, the same side as KiCad's `CP_Elec` pad 1. 0° is right; 180° would have reversed all seven.
- **LEDs.** Matched by pad number, the red, amber and white LEDs look 180° wrong; matched by function they are right, because their library pad 1 is the anode. I confirmed the pin names of the red and green LED in fresh data.
- **Bottom side.** The plugin's rule (180° − KiCad angle, then add the correction) is the same rule KiKit 1.8.1 uses for JLCPCB (`MirrorBottom`), and I derived it independently from the mirror model above. The two tools and the derivation agree; none of this is proof against JLCPCB's machines (N3).

## 6. Stock, library type, order settings, cost, FFC (tasks 4–7)

**Stock (49 live queries, 2026-11-20).** All seven thin-stock parts, all nine THT parts, every IC, and a sample of passives: stock, price breaks, `lossNumber`, `leastPatchNumber` and library type agree with `stock_check.csv` (stock of fast-moving parts differs by a few pieces). The quantity rule (5 × parts per side + attrition per side, at least the minimum, no attrition for hand-soldered parts) reproduces the file, e.g. C15850: 5 × 37 + 2 × 10 = 205. The parts total re-adds to USD 297.56 and the THT group to USD 106.87.

Fallbacks: TPS7A3901DSCT has 0 in stock (as stated), OPA1622IDRCT 10, TLV9354IDR 574, NC3MAAH-0 808, RK09L12D0A1W 119. See N2 for the XLR.

**Order settings.** Checked against JLCPCB's capabilities page and price page:

- Standard PCBA: 2 to 80 000 pieces, so 5 is allowed. Single-board minimum 70 × 70 mm: the panel is 113.4 × 122.4 mm. Edge rails and fiducials are required for Standard, so "Added by JLCPCB" is right.
- "Different Design = 2" follows JLCPCB's help page: boards separated by slots or stamp holes count as different designs. The PCBA panel fee of USD 51.12 × (designs − 1) is on the price page.
- The hand-solder remark lists the same 29 parts as `docs/05` §16a.
- Counts in the text (666 vias, 13 THT parts, 79 joints, 109 lines, 468 placements, 67 / 5 / 37) are all right.
- I found no instruction that is wrong. Three may draw a query from JLCPCB's reviewer; they are documented as J-R3, J-R5 and J-R6.

**Cost.** Every row re-added:

| Item | File | Re-added | Status |
|---|---|---|---|
| Assembly fees | 309.17 | 51.12 + 51.12 + 16.42 + 153.00 + 10.06 + 6.48 + 3.58 + 16.42 + 0.52 + 0.45 = 309.17 | unit prices match the price page |
| Components | 297.56 | 297.56 from `stock_check.csv` | live prices |
| JLCPCB total | ≈ 677 | 70 + 309.17 + 297.56 = 676.73 | PCB 70 is an estimate |
| VAT | ≈ 57 | (677 + 30) × 0.081 = 57.3 | calculated |
| Landed | ≈ 787 | 677 + 30 + 57 + 23 = 787 | shipping and clearance are estimates |
| Per board | ≈ 157 | 787 / 5 = 157.4 | |
| Economic saving | ≈ 184 | 42.94 + 14.89 + 42.94 + 67.04 + 16.42 + 0.52 = 184.75 | |

Verified on JLCPCB's page: setup, panel, stencil, feeder loading "USD 1.53 for basic and extended components" under Standard, joint prices, labour, fixtures, packing, placement confirmation, and that the handling fee applies only when Economic is also possible. This confirms the central cost argument of D-163: under Standard PCBA a Basic part saves no fee over an Extended one. Not verifiable without a quote: PCB price, the PCB surcharge for the second design, whether fixtures and THT feeder fees are charged, shipping.

My own joint count is 1 254 SMT (file: 1 258) and 79 manual; the difference is three cents.

**FFC.** JLCPCB's library describes C262726 as "24P Bottom Contact" and C42434354 as "Reverse" contact location, 24P, 1 mm, 5 cm. Geometry re-derived: J302 holds the cable with contacts down; after the 90° upward bend the former top face meets the front board, where J301's contacts are. That needs contacts on opposite faces, so type B is right. J301 and J302 are the same footprint at the same X and angle, and the bend keeps X, so pin n meets pin n.

## 7. Findings

No blocker. No major finding.

### Minor (non-blocking)

**N1 – The fallback "two separate orders" does not work as written.** `order_settings.md` §5, `cost_estimate.md` §8, risks P-R6 / J-R3. The front section is 103 × 24 mm; JLCPCB's Standard PCBA needs a single board or panel of at least 70 × 70 mm. Fix: reword the fallback as "front section ordered as a panel of at least 70 mm height with rails (e.g. 2-up)", and drop or re-estimate the "≈ USD 120 more".

**N2 – XLR fallback is described wrongly.** `stock_check.csv`, row C368463, and `src/stock_check.py` `FALLBACK`. NC3MAAH-0 is called "without latch". A male XLR receptacle has no latch; in Neutrik's AA series the suffix concerns the ground / shell contact, so the part may lack the pin that sits on pad `G` of J505. Fix: change the text to "NC3MAAH-0: check the ground-contact variant against the Neutrik drawing before use". The existing "only after comparing the drawing" already prevents harm.

**N3 – The bottom-side rotation convention is agreed by two tools, not proven.** 310 placements are on the bottom, among them U201, U203–U205, U301, U302, 24 SOT-23 and 10 diodes. Fix: add one explicit line to `order_settings.md` §8: "switch the preview to the bottom side and check pin 1 of U201 and U301, the cathode of D201, and one SOT-23 (Q502)".

**N4 – Rails and near-edge parts.** `order_settings.md` §3 remark 2, risk J-R6. Parts stand 0.3–1.2 mm from the two edges that get rails. Fix: add to the remark "attach the rails with mouse bites or as JLCPCB sees fit; components are within 1 mm of these edges", so the reviewer does not choose a V-cut that cannot be made next to the parts.

**N5 – Manufacturer column.** `bom.csv` is JLCPCB's upload format and has no manufacturer. Deliverable 6 is met by `stock_check.csv`. Fix: the docs phase should name `stock_check.csv` (or `hardware/bom_schematic.csv`) as "the full BOM".

**N6 – ACJS-MHOM (J501–J504) cannot be checked.** JLCPCB's library has no footprint drawing for C4991596, although the part is stocked and flagged for hand-soldered assembly. Documented as J-R5; the four jacks may be missing from the preview. Nothing to fix in the package.

**N7 – Mouse-bite holes are 0.5 mm circles in the outline layer**, at the lower limit of JLCPCB's table and not drill hits. Documented as J-R3; "Confirm Production File" is requested, which is the right safeguard.

**N8 – Cosmetic.** Silkscreen extends up to 3 mm beyond the outline at the connectors (JLCPCB clips it), and the reference of J101 is partly cut (J-R10).

**N9 – Number of Extended parts.** 28 Extended SMD types is not "low" in the sense of SPEC 26, but under Standard PCBA it costs nothing extra (verified above), and the choices belong to earlier phases that passed. Worth one sentence in the final documents.

**N10 – Coverage of my own check.** Fresh library data for 19 of 108 part numbers; the rest rests on the phase's cache, which matched in all 19 cases.

## 8. What the user must check on JLCPCB's pages before paying

1. **Stock of C2685819 (TPS7A3901DSCR) and C4991596 (ACJS-MHOM)**: pre-order both first; re-run `jlcpcb/src/stock_check.py` on the day.
2. **Gerber viewer**: 4 layers, 113.4 × 122.4 mm; L2 one solid plane, L3 eight areas, the three bridges present.
3. **Parts page**: 109 lines matched, none unmatched, none in shortfall, none deselected.
4. **Placement preview, top**: pin-1 dot of U605, U603, U604, U401, U706, U705; the "+" of the seven electrolytics at the chamfered corners; USB-C opening at the board edge; cathode marks of D203–D208; one SOT-23.
5. **Placement preview, bottom**: pin 1 of U201 and U301, cathode of D201, one SOT-23 (Q502).
6. **J501–J504** may not be drawn; that is expected.
7. **The quote**: PCB price (estimate USD 70, range 55–95), "Different Design" surcharge, whether fixtures (USD 16.42) and THT feeder fees (USD 13.77) appear. A total outside roughly USD 620–740 before shipping deserves a look.
8. **Remarks** pasted in both fields; "Confirm Production File" and "Confirm Parts Placement" ticked; answer both confirmation e-mails.
9. **The FFC cable on arrival**: contacts on opposite faces at the two ends, before plugging it in.

## 9. Hand-over

**Docs phase**
- Name `jlcpcb/stock_check.csv` as the full BOM with manufacturer and LCSC numbers (N5).
- Assembly guide: inspect the 29 SMD parts beside through-hole joints on arrival; cut the three bridges with side cutters; check the FFC type before plugging.
- Carry items 1–9 of §8 into the "verify before ordering" list of `docs/11_risks.md`.
- Correct the two texts of N1 and N2 if the jlcpcb phase is not reopened for them.

**Final review**
- Bounding boxes in `hardware/bass-interface.step` show RV302 and RV303 overlapping J301 by 0.33 mm in Y at Z 1.6–4.1 mm. This is a box overlap including the pot's mounting lugs, not a confirmed collision, and it belongs to the PCB phase; look at the real solids once.
- Confirm that the hashes in the table at the top are the committed ones.

**Orchestrator**
- The package files changed while the review was running. If they change again, the BOM / CPL comparison and the rotation check must be repeated (`out/review_jlcpcb/cmp.py`, `rot_all.py`).

VERDICT: PASS
