# bass-(inter)face · prototype v1 — review of phase `jlcpcb` (attempt 1)

| | |
|---|---|
| Product | bass-(inter)face, prototype v1 (cost-first revision) |
| Reviewed | `jlcpcb/` (order package for the main board), DECISIONS C-J01 … C-J13, assumptions AJ1 … AJ9, risks J1 … J11 |
| Date | 2026-11-23 |
| Reviewer | independent reviewer (did not make the package) |
| Board | `hardware/bass-interface.kicad_pcb`, sha256 `551eac73…36e290` (same as stated in `order_settings.md`; `git status` shows no change in `hardware/` against HEAD 1a44f58) |
| Scope | Enclosure, panel PCBs, knobs and the box are the enclosure phase's and were not reviewed |

## 1. Result

No blocker and no major finding. The package is consistent with the committed board, the files are in the form JLCPCB accepts, the cost figures recompute, and the limits of what was verified are stated in the package itself. Nine minor findings (section 4), a list of things only the user can check (section 5) and items for the docs phase (section 6).

The one point that needs the user's attention before paying: **35 polarised placements were set by rule and not checked against a JLCPCB drawing** (finding m1). They are listed by designator in `order_settings.md` section 8 and "Confirm Parts Placement" is ordered. I accept this as a flagged residual risk, not as a defect of the package (reasoning in section 3.3).

## 2. Requirements

| Req. | Subject | | Evidence (my own measurement unless stated) |
|---|---|---|---|
| gate | `phase.py check jlcpcb` | ✅ | Run by me: 15/15 passed (76 BOM lines, BOM = CPL designators, stock covers all, 10 Extended) |
| 24 | One board ≤ 100 × 100 mm, 4 layers, all parts on top | ✅ | Outline Gerber: 100.000 × 100.000 mm, 0.5 mm corner arcs. 411 footprints, all on F.Cu; CPL: 358 rows, all `top`; `B_Paste` is empty |
| 24 / 25 | In1 solid ground, In2 split power plane, both filled in the Gerbers | ✅ | In1: one GND zone, 8758.5 mm² plus the four known slivers at J901, no tracks. In2: six filled areas (+8V2, −7V8, +3V3A, +5V, +3V3, +5VA), one piece each, no tracks. Gerber files 1.11 MB and 0.97 MB (filled); picture `jlcpcb/inspection/inner_2_copper.png` shows six areas |
| 26 | Economic PCBA, one side, parts in stock, Basic where possible, ≤ 15 Extended, no Global Sourcing, through-hole by the cheaper way | ✅ | All 76 LCSC numbers found in the parts database (build 2026-11-22 14:29 UTC): library type, stock and price in `stock_check.csv` equal the database for every line. Database: 65 Basic, 11 Extended (C25190 is "Extended" there; the package counts it as Preferred, finding m2). Still ≤ 15. Public part pages of C165948, C2040, C25190, C71136 read by me: "PCBA type: Economic and Standard". Hand soldering against JLCPCB through-hole assembly recomputed: 11 × 3.07 + 3.58 + 485 × 0.0164 = USD 45.30 more: hand soldering is cheaper, stated |
| 27 | Lead-free HASL unless a part needs ENIG | ✅ | `order_settings.md` sections 3 and 10. JLCPCB's capability page (read by me): Economic PCBA minimum IC pin spacing 0.4 mm, lead-free HASL on green 1.6 mm boards is a listed combination. Residual risk and ENIG fallback documented (J7); see m8 |
| 28 | JLCPCB rules, standard stack-up, impedance | ✅ | JLC04161H-7628 with impedance control in the order settings and on the board's B.SilkS. Design rules were reviewed in the pcb phase |
| 29 | Order package: Gerber / drill zip, BOM and CPL in JLCPCB format **with verified rotations**, loose parts, order settings, single order and shipment | ✅ with a stated limit | Gerbers identical to a fresh export (section 3.1). BOM / CPL match the board (3.2). Rotations: 291 of 358 verified, 67 not (35 polarised), flagged by designator (3.3, m1). Loose parts: 17 lines with LCSC number, quantity, price. Order structure A / B / C documented; panels are the enclosure phase's |
| 33 (RoHS) | Lead-free finish and solder | ✅ | LeadFree HASL, SAC305 paste in the order settings; leaded HASL rejected in `cost_estimate.md` section 9 |
| Cost | ≤ CHF 60 target, CHF 80 hard limit, 5 units | ✅ | Recomputed: this order CHF 238.55 = 47.71 per unit; with the architecture's CHF 9.30 enclosure allowance 57.0 (57.6 if the 27 Ω resistor is charged as Extended); worst case 60.25 → 69.6 per finished unit. Fees equal JLCPCB's published table (3.5) |
| Version | "prototype v1" on the silkscreen | ✅ | F.Silkscreen: `bass-(inter)face · prototype v1 · 2026-11-21` (visible in `inspection/top_silk.png`); B.Silkscreen: `bass-(inter)face · prototype v1` and stack-up line. Every document of the package carries it |
| Rules | No edits to `scripts/`, `SPEC.md`, `sim/limits.json`, `hardware/`; no weakened check; no undocumented vendor endpoint; nothing ordered | ✅ | `git status` / `git diff HEAD` for these paths: empty. No network code in `jlcpcb/src/*.py` / `.sh` of this phase. Details in 3.6 |
| Decisions in files | DECISIONS, assumptions, risks, toolchain, running cost | ✅ | C-J01 … C-J13, AJ1 … AJ9, J1 … J11, toolchain section "Added by the JLCPCB phase"; running cost in C-J12 |

## 3. What I verified, and how

### 3.1 Gerbers and drill files

- Unzipped `gerbers.zip` to scratch: 13 files, `…-F_Cu.gtl`, `-In1_Cu.g1`, `-In2_Cu.g2`, `-B_Cu.gbl`, `-F/B_Mask.gts/.gbs`, `-F/B_Paste.gtp/.gbp`, `-F/B_Silkscreen.gto/.gbo`, `-Edge_Cuts.gm1`, `-PTH.drl`, `-NPTH.drl`. Protel extensions, no job file in the archive.
- **Made from the current board:** I exported the committed board again with kicad-cli 10.0.8 and the options of `src/export_gerbers.sh`; all 13 files are identical to the zip contents apart from the creation-date lines.
- Outline: 0 … 100 mm in X, 0 … −100 mm in Y (origin = board's top left corner, the drill / place origin at page 100 / 40 mm), four 0.5 mm corner arcs.
- Drill: PTH 1 044 hits, of them 943 × 0.3 mm (the only via size) and 12 G85 slots (4 × 0.6, 2 × 0.8, 6 × 1.1 mm); NPTH 6 holes (2 × 0.65 mm USB-C pegs, 4 × 2.2 mm jack pegs). Metric, decimal, same origin as the Gerbers.
- **Vias tented:** of 943 via positions none has a flash on `B_Mask`, and exactly one on `F_Mask`, which is the centre of the RP2040's exposed pad (pad 57). Nine GND vias lie inside that pad, as claimed.
- **Paste:** no aperture on any through-hole pad, test pad, fiducial or net tie (checked J101, U401, C407, TP701, FID1, NT701); the 16 SMD pads of J701 have paste, its shell legs do not. The DNP parts **do** have paste (finding m3).

### 3.2 BOM and CPL against the board (pcbnew, my own script)

- 411 footprints: 358 placed + 19 through-hole + 3 DNP + 6 net ties + 22 test pads + 3 fiducials. The 358 placed ones are exactly the CPL rows and the BOM designators (76 lines, quantity = number of designators on every line). X601, R629, R633, NT701–NT706, all TP and FID are absent.
- Value and footprint of every CPL / BOM row equal the board's, and the LCSC number equals the board field and `hardware/bom_schematic.csv`, with the single stated exception U705 (C71136 instead of C2079).
- Positions: Mid X = board X − 100, Mid Y = −(board Y − 40), i.e. the same origin and Y sign as the Gerbers; 356 rows agree with the footprint origin within 0.01 mm. Two differ because the plugin writes the pad centre: U705 by 0.30 mm and J701 by 1.46 mm; J701's position is confirmed by the library drawing (pads within 0.12 mm).
- Format: `Comment, Designator, Footprint, LCSC, Quantity` and `Designator, Val, Package, Mid X, Mid Y, Rotation, Layer`, millimetres without unit suffix: the form kicad-jlcpcb-tools writes and JLCPCB's upload accepts.
- Joints: 946 SMD pads on the 358 parts (plus the 4 shell legs of J701, see m6); through-hole: 19 parts, 11 types, 97 joints. All as stated.

### 3.3 Rotations

- Independent spot check with my own placement arithmetic against the cached library drawings (drawing placed at Mid X / Mid Y, rotated counter-clockwise by the CPL angle, pads compared by number): U604 RP2040 0.01 mm, U704 TPS61085 0.02, U603 PCM5102A 0.01, U701 USBLC6 0.01, U202 / U803 LM393 0.23, Y601 0.00, Q101 MMBT3904 0.06, Q701 AO3401A 0.21, U801 CJ431 0.30, D401 1N4148W 0.08 and D702 / D802 B5819W 0.05 (pad 1 = cathode in both libraries), J701 0.11 on the pads with equal names. Pin 1 lands on pin 1 in every case. The "verified" group is verified.
- The cache holds no drawing for C2500, C20917, C8542, C5446, C2878631, C6961, C7466814, C55513, C71136: the count of 35 unverified polarised placements is correct, and the designator list in `order_settings.md` section 8 (items 7–9) is complete: 2 + 1 + 1 + 2 + 1 + 8 + 5 + 2 + 13 = 35.
- Plausibility of the rules used: every SOIC / TSSOP / VSSOP drawing in the cache (17 part types of both designs, among them a SOIC-14) is of the "‑BL" kind, for which the database rule 270° is right; all seven three-pin SOT-23 drawings in the cache are of the "‑BR" kind, for which 180° is right. There is no SOT-89 drawing at all: U705 rests on the database rule alone.
- **Judgement.** A wrong SOT-23 or SOT-89 rule gives a 90° error (leads not on pads), which JLCPCB's own review and the preview both show at a glance; a wrong SOIC / TSSOP rule gives 180° and is visible only by the pin-1 dot, which is why section 8 names those six ICs separately. With "Confirm Parts Placement" ordered and the list in the order settings, the risk is communicated clearly and is caught before production. Verifying further would have required the vendor interface this run may not use. Accepted as minor (m1), and first item of section 5.

### 3.4 U705 substitution (C71136 for C2079)

- Board: pad 1 `+5VA` (output), pad 2 `GND` (with tab), pad 3 `/power/V5A_IN`.
- UTC 78LXX data sheet, ordering table (found independently through a web search of distributor copies): `78LXXG-AB3-R, SOT-89, pin assignment O G I`. Pin 1 output, 2 ground, 3 input: matches the board. The parts database lists C71136 as UTC 78L05G-AB3-R, SOT-89-3, **Basic**, stock 346 206; JLCPCB's part page says "Economic and Standard".
- The mismatch with the schematic / board field is recorded in C-J03, AJ9, risk J6, `order_settings.md` section 5 item 4, the PCBA remark, `rotation_check.md` note 6 and `src/bom_substitutions.csv`, and the generator applies the substitution itself, so a regenerated BOM keeps it.
- **Decision: acceptable as a documented BOM substitution for this order.** It must be carried into the documentation BOM and into the source at the next schematic touch (m4).

### 3.5 Stock and cost

- Source: `out/jlcpcb_partsdb/parts-fts5.db`, meta table: 7 173 603 parts, 2026-11-22T14:29 UTC, file time 2026-11-22 14:30. The plugin's `library.py` names `https://bouni.github.io/kicad-jlcpcb-tools/` as its download location; `chunk_num_fts5.txt` there reads 12 today, as recorded. 351 Basic parts in the database, as stated.
- Estimates are labelled: `stock_check.csv` and `loose_parts.csv` carry date and source per row; `cost_estimate.md` marks every line DB / FEE / E.
- Fees against JLCPCB's help page "pcb-assembly-price" (last updated 2026-10-22, read by me): Economic setup 8.18, stencil 1.53, Extended 3.07, SMT joint 0.0016, manual joint 0.0164, hand-soldering labour 3.58, confirm placement 0.45, packing free; Standard 25.56 / 8.21 / 1.53 per type / fixtures 8.21 each. All equal to the figures used.
- Recomputed: 15.00 + 48.43 + 62.97 + 88.48 + 25.00 = USD 239.88 = CHF 201.50; VAT 8.1 % = 16.32; clearance (16 + 3 % of the whole parcel) share = 20.73; total 238.55, 47.71 per unit. Sums of `stock_check.csv` (62.97, 2 437 pieces) and `loose_parts.csv` (88.48) equal the document. Worst case 60.25 per unit recomputed. Price tiers checked for the loose parts (e.g. RK09L1220A1B at 5 pieces: 1.792).
- Nothing required is missing from this order's scope: bare boards, fees, parts with attrition, loose parts with spares, shipping, VAT, clearance. Solder and tools are not required by the SPEC.

### 3.6 Rules and leftovers

- `git status` / `git diff HEAD`: no change in `scripts/`, `SPEC.md`, `sim/`, `hardware/`, `support/`. Limits untouched.
- `support/jlc_parts.py`: file time 2026-11-12, nothing in `support/` newer than 2026-11-21; no output of it exists in this phase's files. The phase's scripts contain no network call (grep for http / requests / urllib / curl / subprocess: only a URL in a comment).
- `out/jlcpcb_partsdb/download.log` is not a download log: it holds a Python traceback of a first attempt to start the plugin's own downloader module, which stopped at `import cachetools` while importing, before any request (the `.pyc` files in `tools/kicad-jlcpcb-tools/common/__pycache__/` of 00:17 come from that attempt). See m7.
- **Leftover files.** `src/fetch_ee_footprints.py` would call EasyEDA's component interface through easyeda2kicad's API client (a vendor interface) for every LCSC number of `bom.csv` that has no cached file. It was **not** run in this phase: every file in `src/ee_footprints/` is dated 2026-11-20 09:35 … 10:02, none is newer, and the nine part numbers it would have fetched are still missing. `src/ee_from_repo.py` makes no network request (it converts footprints from `hardware/lib/`). 56 of the 111 cached files are read by `rotation_check.py`; the other 55 are read by nothing. None of these files enters `gerbers.zip`, `bom.csv` or `cpl.csv`. Leaving them was correct; they are named in `src/README.md` and C-J13.

## 4. Findings

### Blocker / major

None.

### Minor

| No. | Finding | Fix |
|---|---|---|
| m1 | **35 polarised placements (9 part types) are set by rule, not verified against a drawing** (SPEC 29 asks for verified rotations). Flagged in `rotation_check.md` section 2, `order_settings.md` sections 1 and 8, risk J1; "Confirm Parts Placement" is ordered. U705 (SOT-89) has no verified relative on this board at all | No change to the files needed. User: section 5 item 1. If a later run may use the plugin's footprint check, verify the nine part numbers and move them to the verified group |
| m2 | **C25190 (27 Ω) is counted as "Preferred Extended" (no fee), but the parts database and JLCPCB's public part page (read today) both say "Extended".** The only source of the flag is the snapshot of 2026-11-18. The base case is therefore more likely 11 Extended types: + USD 3.07, CHF 48.29 for this order, **CHF 57.6 per finished unit** instead of 57.0. Documented as a sensitivity (AJ2, J4), still ≤ 15 types and under the target | Docs phase: use 11 Extended types / CHF 57.6 as the base figure in `docs/cost_summary.*`, or state both |
| m3 | **Paste apertures on the pads of the three DNP parts** (X601: 4, R629: 2, R633: 2). The stencil prints paste there and the pads come back with solder bumps. Harmless, and convenient if the options are fitted later, but the package does not say so | One sentence in the assembly guide / order settings ("the empty pads of X601, R629, R633 carry solder: intended") |
| m4 | **U705: schematic / board field (C2079, CJ78L05) differs from the order BOM (C71136, 78L05G-AB3-R)**, and `hardware/bom_schematic.csv` still lists the CJ part. Acceptable for this order (3.4), but two sources of truth | Docs phase: the full BOM (deliverable 6) lists the UTC part with a note. Next schematic touch: change the `LCSC` / value field in schematic and board (field-only edit), then delete the line from `bom_substitutions.csv` |
| m5 | Cost model, small omissions, none changes the conclusion: (a) Swiss VAT is also charged on the carrier's clearance fee (about CHF 1.7 for the lot, CHF 0.3 per unit); (b) the Standard-PCBA comparison leaves out the handling fee (≥ USD 14.93), so Standard is even dearer than stated; (c) the clearance tariff (CHF 16 + 3 %) and the rate 0.84 CHF/USD are carried over from the architecture phase without a fresh source | Docs phase: add (a) to the cost summary; mark (c) as estimate there too |
| m6 | The four shell legs of J701 are through-hole joints. JLCPCB may bill them as manual joints with the hand-soldering labour fee (4 × 5 × 0.0164 + 3.58 ≈ USD 3.9, CHF 0.7 per unit) instead of as SMT joints. Not in the sensitivity table | Add the line to `cost_estimate.md` section 7 when the file is next touched; compare in the quote |
| m7 | `out/jlcpcb_partsdb/download.log` contains a traceback, not a record of the download; the provenance of the database rests on the README text and the database's own meta table (both consistent, 3.5) | Replace the log by the commands actually run and the sha256 of `parts-fts5.db`; the user re-downloads before ordering anyway |
| m8 | ENIG fallback: + CHF 3.4 per unit puts the finished unit at about CHF 60.4 (61.0 with m2), slightly **above the CHF 60 target** though far below the hard limit. `order_settings.md` section 10 says only "still inside the hard limit" | Say it in the cost summary. Lead-free HASL as first choice is in line with SPEC 27 and JLCPCB's stated 0.4 mm capability; the documented risk and fallback are reasonable |
| m9 | Small inaccuracies in the texts: `order_settings.md` section 5 item 3 expects JLCPCB to list "footprints that have no BOM line" (JLCPCB sees only BOM and CPL, so it will list nothing; no action needed from the user); `src/README.md` says `ee_from_repo.py` queries EasyEDA (it does not); the silkscreen date 2026-11-21 is older than the board (known from the pcb review) | Correct when the files are next touched |

## 5. Must check before ordering (user)

1. **Placement preview** (`order_settings.md` section 8): pin-1 dot against the silkscreen mark for U101, U301, U201, U605, U601, U602; three leads on three pads for Q401–Q404, Q501–Q504, Q703, Q802–Q805, U702, U703, D201, D402, D404, D502, D504–D508, D601–D604; tab on the wide pad for U705. Answer JLCPCB's confirmation only after this.
2. **Parts page of the quote:** 76 lines matched, none short; U705 reads 78L05G-AB3-R (not a `-C-R` variant); count of Extended types (10 or 11); every part offered for Economic PCBA.
3. **Stock on the order day:** update the parts database and re-run `jlcpcb/src/stock_check.py`; LCSC cart for the 17 loose parts (NJM4556AD: 172 in JLCPCB's library, LCSC's own stock unknown; NMJ6HCD2: 405).
4. **Quote against `cost_estimate.md`:** bare-board price (estimate USD 15), shipping (USD 25), how the J701 shell legs are billed (m6), whether a duty-paid shipping method is offered; real clearance fee of the chosen carrier.
5. **Gerber viewer:** 4 layers, 100 × 100 mm, L2 one solid area, L3 six areas; layer order L1 `.gtl`, L2 `.g1`, L3 `.g2`, L4 `.gbl`; stack-up JLC04161H-7628 selectable with Economic PCBA at no surcharge.
6. **Lead-free HASL or ENIG** for the 0.4 mm QFN: decide knowingly (m8); if JLCPCB's review asks for ENIG, accept.
7. **Combined shipment:** LCSC checkout offers "combine with the JLCPCB order" for the order just placed (same account, same currency); otherwise ask LCSC support before paying (J8).
8. **Pots:** both Alps types are discontinued and RK09L1220A1B (Mix) has **no centre detent**; order them with the first order and consider two spares of each (J2). A later build needs a schematic revision to 10 kΩ pots.
9. Read the polyfuse data sheet on JLCPCB's part page once (J9), and the items of `reviews/pcb.md` section 8 (box dimensions first, open the board once in KiCad, impedance calculator).
10. Delete the leftover files named in `jlcpcb/src/README.md` if wanted; do not run `fetch_ee_footprints.py`.

## 6. Items for the docs phase

| Item |
|---|
| `docs/cost_summary.json` / `.md`: this order CHF 238.55 (47.71 per unit) plus the enclosure phase's own figure in place of the CHF 9.30 allowance; state the 11-Extended case (m2), VAT on the clearance fee (m5a), the ENIG case against the CHF 60 target (m8), the worst case (69.6) and which lines are estimates |
| Full BOM (deliverable 6) with manufacturer and LCSC numbers from `stock_check.csv` + `loose_parts.csv`; U705 as UTC 78L05G-AB3-R / C71136 with the note that the schematic field still says C2079 (m4) |
| Risks (`docs/11_risks.md`): keep J1 … J11; add the schematic-field change for U705 and the pot redesign for a later build as open items for the next revision; pot obsolescence and the missing centre detent of the Mix pot also belong in the user-facing text (the Mix knob has no click at centre) |
| Assembly guide: the 19 hand-soldered main-board parts and the front-panel parts from `order_settings.md` section 6, in soldering order (header J901 before the pots, per the pcb review); NJM4556AD soldered directly (socket optional); the empty pads of X601, R629, R633 carry solder (m3); C102 and SW501 have no silkscreen designator |
| Test plan: first power-up check of +5VA (U705, UTC part: 4.9 … 5.1 V), USB enumeration as the test of the QFN soldering on HASL (J7), visual check of the 35 placements of m1 on the delivered boards before power is applied |
| Pre-order checklist in the risks / assembly documents: section 5 of this review |
| Toolchain: already extended by this phase; add nothing unless the docs phase uses new tools |

VERDICT: PASS
