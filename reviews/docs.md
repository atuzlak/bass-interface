# bass-(inter)face · prototype v1 — Review of phase `docs` (attempt 1, cost-first revision)

| | |
|---|---|
| Reviewer | independent reviewer (no part in the work) |
| Date | 2026-11-23 |
| Reviewed | working-tree outputs of the docs phase: `docs/09_assembly_guide.md`, `docs/assembly/`, `docs/10_test_plan.md`, `docs/11_risks.md`, `docs/12_compliance.md`, `docs/13_user_manual.md`, `docs/cost_summary.{json,md}`, `docs/src/cost_summary.py`, `renders/*.png` + `renders/src/` + `renders/README.md`, README additions, `docs/toolchain.md` §8, DECISIONS C-D01…C-D08, assumptions AD1…AD9 |
| Result | **PASS**: no blocker, no major finding; 8 minor findings and 4 notes |

## 1. What I ran and checked

- `.venv/bin/python scripts/phase.py check docs`: **12/12 passed** (CHF 62.50 per unit, warning above the CHF 60 target, under the CHF 80 hard limit; 7 renders > 50 kB).
- **Protected directories:** `git diff --name-only HEAD -- hardware jlcpcb enclosure firmware sim scripts SPEC.md` is empty. `find … -newermt <enclosure commit time>` finds no file changed after commit 15a3aae in those trees, including the git-ignored ones (`enclosure/out/`). `sim/limits.json` is unchanged in this phase.
- **Cost:** I recomputed every line by hand and by script. Parcel A goods + shipping = (15 + 48.43 + 62.97 + 90.01 + 25 + 7.5 + 7.5 + 1.0) USD × 0.84 = CHF 216.22. VAT 8.1 % = 17.51. Clearance 16 + 3 % = 22.49. VAT on the clearance fee = 1.82. The sum of the JSON items is 312.48, which gives 62.496, rounded to 62.50. The reconciliation 239.98 + 70.69 − 0.02 + 1.82 + 0.01 = 312.48 holds. The group subtotals in §2.1 (181.78 / 13.44 / 62.82 / 25.10 / 21.84 / 7.50) hold. "About CHF 37 per unit (60 %) is estimate" holds (188.9 of 312.48). The case deltas hold: 11 Extended +0.574, ENIG +3.367, J701 legs +0.729, loose parts +30 % +5.05. I re-ran `docs/src/cost_summary.py` and the JSON it writes is byte-identical to the delivered file (checked with `cmp` against a copy saved first). The JSON follows the file contract `{"units": 5, "total_chf", "per_unit_chf", "items"}`.
- **Assembly guide against the board:** I parsed the footprint origins of all 19 hand-soldered main-board parts from `hardware/bass-interface.kicad_pcb` (board origin 100/40). Every x / y in §4.2 matches to 0.05 mm. The hand-solder list matches `jlcpcb/loose_parts.csv` line by line (17 lines: 19 main-board parts plus D901–D906, SW901, SW902 and J902 = C2684726 through-hole, per C-J14). Electrolytic count (7), polarity notes, the DNP pads with solder bumps (X601 / R629 / R633) and "C102 / SW501 have no designator" are all correct.
- **Toggle logic** against `docs/04_schematic_notes.md` §6 / §378 and `docs/08_enclosure_notes.md` §4.2. The headphone divider is 6.8 k / (2.2 k + 100 µF) with the toggle grounding `HPG_SW`, so grounded = LOW. Lever up connects the centre lug to the lower lug, so lever up = open = HIGH. This is consistent across the guide, the test plan, the manual and the front-panel inside legend "SW901 lugs, top to bottom: n.c. / GND / PAD".
- **Test plan limits** checked against `sim/limits.json`, key by key: zin, gain_min / max / half, pad, ein_short / 10k, headroom, lf_* / hp_* / di_*, mix_leak, mute, power_sequence, inrush, startup, meter thresholds / hold / release / slap, headphone gains / power / THD, dc_offset, rails, negative_rail. All match, with one small mismatch (m4).
- **VBUS protection** in `docs/12_compliance.md` §3.3 checked against `jlcpcb/bom.csv` (F701, F702 SMD1206P075TFT; FB701, FB704 BLM18PG121SN1D; Q701 AO3401A) and C-101: hold ≈ 1.5 A, trip ≈ 3 A, bead pair 4 A. Correct, and the "0.75 A" misquote of schematic review R2-1 is avoided.
- **Panel texts** checked against both panel `.kicad_pcb` files (`gr_text`) for the manual and compliance §4: −10 dB / 0 dB, CLIP / −6 / −12 / −24 / −36, GAIN, MIX with BASS / USB, VOLUME, HIGH / LOW, PHONES; rear: name, prototype v1, `<name, address, e-mail>`, S/N, 5 V ⎓ 0.5 A, LINE R / L, GND LIFT (LIFT / GND), DI OUT. No CE mark (reserved field). All consistent.
- **Firmware references:** the release UF2 names and SHA256SUMS exist. `dfu-util -d 1209:0001 -e`, TP601 / TP602 / TP603 / TP606 match `firmware/README.md`.
- **Renders:** I opened all seven PNGs and the F.Fab PNG (section 6).
- **Earlier reviews:** I went through every "for the docs phase" item of the pcb, jlcpcb, enclosure, firmware and schematic reviews and traced each one (section 5).

## 2. Requirements (as they apply to this phase)

| SPEC | Result | Evidence |
|---|---|---|
| Cost (≤ 60 target, ≤ 80 hard) | ✅ (target missed, stated) | CHF 62.50 / unit base, recomputed; the missed target is stated in `cost_summary.md` §1, README, K4, DECISIONS running row. Cases 63.07 (11 Ext.), 65.87 (ENIG), ≈ 82.2 all-worst, **explicitly over the hard limit**, with the lever (LCSC knobs −3.0) |
| Deliverable 6 / SPEC 29: `cost_summary.json` + `.md` | ✅ | contract keys present, units = 5, reproducible from `docs/src/cost_summary.py`; full-BOM pointer: see m1 |
| Deliverable 9: assembly guide | ✅ | `09` §1 boxes first + gate R = W with 2.40 / 2.80 thresholds and Route A; §4 19 parts in soldering order (J901 before pots, strips before front jacks, pins cut to 1.2 mm); §5 front panel; §7 J902 soldered with panel mounted, flat washers, board seat, repeated joint check after final tightening; F.Fab PDF / SVG / PNG with title block "Rev: prototype v1" and iBOM |
| Deliverable 10: test plan with EIN, noise floor, dynamic range, THD+N, FR, HP power, idle power | ✅ | `10` A4 / A5 (EIN), A12 / A13 (noise floor, DR), A10 / A11 / A13 / A14 (THD+N), A7–A9 (FR), A15 / A16 (HP power ≥ 30 mW), §5.4 (idle 243 mA / 1.21 W); affordable instruments in §0; sources marked (`sim/limits.json` key, SPEC no., DS, TP) |
| Bring-up safety | ✅ | §1 unpowered visual + resistance checks; §2 current-limited 100 mA → 450 mA with stop criteria; §3 rails with +5VA first; inrush, boost stability, supervisor thresholds |
| FW1–FW16 | ✅ | `10` §7 lists FW1–FW11, FW13–FW16 (FW12 is build-side, stated); FW15 / FW16 use the firmware review's R2-4 / R2-5 wording |
| Deliverable 11: risks / pre-order list | ✅ | `11` "Must check before ordering" items 1–10 in order, box gate first; status table for every earlier ID; I1–I10 inconsistencies; next-revision list; "nothing tested on hardware" stated prominently |
| Deliverable 12: Blender renders, PCB top / bottom + product | ✅ | 7 renders, pcb2blender 2.17.5 + Blender 5.3.0 (C-D02); limits stated in `renders/README.md` / D6 |
| 33 compliance measures | ✅ | `12` §2–§4: EMC / VEMV, RoHS / ChemRRV, GPSR / PrSG, LVD / NEV not applicable below 75 V DC, WEEE / VREG, VBUS short-circuit / overcurrent protection, hot surfaces, sharp edges, hearing warning; rear-panel marking table |
| 34 no CE mark, field reserved, what is needed | ✅ | `12` §4, §8 last paragraph |
| 35 compliance document contents | ✅ | rules EU + CH and why (§2), measures (§3), EMC pre-compliance plan with tinySA / near-field probes / ESD gun (§5), technical file (§7), draft EU DoC (§8), Swiss "handing over = placing on the market" (§9) |
| 36 user manual DE / EN | ✅ | intended use, controls / connections, 5 V ⎓ 0.5 A, hearing / don't open / USB sources, care, disposal with bin, manufacturer placeholder, prototype v1, S/N; ~470 words per language (fits A5 at 8–9 pt, AD8) |
| 37 "before selling" checklist | ✅ | `12` §9 items 1–13 cover every SPEC item (EMC with margin, DoC, technical file 10 years, manufacturer on rear panel, serials + recipient record, printed manual, liability insurance, GPSR EU responsible person, CE last) plus VID:PID and RoHS screws |
| Version marking | ✅ | "prototype v1" in every new document header, assembly drawing title block, renders (PCB silkscreen, rear panel), manual |
| Workflow rules | ✅ | C-D01…C-D08 with SPEC refs, alternatives and reasons; AD1…AD9; running cost row; toolchain §8 with versions; existing tools used (pcb2blender, InteractiveHtmlBom, kicad-cli), own scripts justified; no protected file touched |

## 3. Cost summary: judgement

The arithmetic is right and traceable. The two corrections against the phase documents are legitimate: parcel A's VAT and clearance are recomputed from its real contents (−0.02), and the VAT on the clearance fee is added (+1.82, jlcpcb review m5a). The stale "57.3" line is explicitly not used (I1). The scenarios are stated honestly:

- the base case uses 10 Extended types (the released package), and 11 is named as the **more probable** case at 63.07;
- ENIG is 65.87;
- the all-worst case of ≈ 82.2 is stated plainly as **over the hard limit**, with the fallback order (LCSC knobs, fewer spares) and must-check item 4 as the control.

The hard limit holds in the base case and in every single-factor case. Only the simultaneous all-worst case breaks it. That is a cost risk (K4), not a design defect.

## 4. Assembly guide: judgement

The order sequence is what the enclosure review required: (1) order the 5 JLCMC boxes, (2) measure W, S, the rib height and the screws, (3) apply the gate R = W, (4) only then JLCPCB + LCSC. The table is correct: ≤ 2.40 → 2.5 mm strip, 2.40–2.80 → 2.9 mm strip, > 2.80 → NO-GO / Route A, the same thresholds as `box.md` §4.1, with the corrected formula. The guide explicitly overrides the box-last order of `jlcpcb/order_settings.md` (I4, C-D05). Positions, part numbers and the J902 THT substitution are correct (section 1).

## 5. Items carried from earlier reviews: traced

| From | Item | Where it landed |
|---|---|---|
| enclosure n1 | J902 = C2684726 overrides `bom_schematic.csv`; N4 closed | `09` §1.5 item 2, `11` N4 closed, I5 |
| enclosure n3 / n4 | R = W, boxes first | `09` §1.1–1.3, `11` must-check 1, I3 / I4, C-D05 |
| enclosure n5 | joint check after final tightening | `09` §7.3 step 7, `10` §6.1 step 3 |
| enclosure n6 | barrel fill from the top, strip flush, 3 mm acceptable | `09` §4.1, §4.2 step 12 |
| enclosure n7 | flat washers | `09` §0, §7.2; D8 (cost: m3) |
| enclosure n8 | J902 trial fit / ream | `09` §2.2 item 1, `10` §6.3 |
| enclosure n9 / n10 | clearance remainder from current figures; target missed | `cost_summary.md` §2.2, §1 |
| enclosure n11 | tape price optimistic | D7 |
| enclosure n12 | `enclosure/out/` git-ignored | N13, I10, D6 |
| jlcpcb m1 | 35 rule-set placements | `11` must-check 2, `10` §1.1, `09` §2.1 |
| jlcpcb m2 / m5a / m8 | 11 Extended, VAT on clearance, ENIG vs target | `cost_summary.md` §4, §2.2 |
| jlcpcb m3 | solder on DNP pads | `09` §2.1 |
| jlcpcb m4 | U705 UTC part | `11` I5 / J6 (full BOM: m1) |
| jlcpcb m6 | J701 shell legs | `cost_summary.md` §4 |
| pcb A2-1 | C641 / C643 hand fix, +1V1 ripple, 100 cold starts | `11` must-check 5, `10` §3.3, `09` §8 |
| pcb A2-2 | L1 / L2 "manual re-layout" | `11` status L1 / L2, I6 |
| pcb A2-3, L6, N1 | idle tones, meter crosstalk, ripple at pins | `10` §5.2 N1 / N2, §3.2 |
| pcb A2-6 | F.Fab assembly drawing, C102 / SW501 | `docs/assembly/`, `09` header and §4.2 |
| schematic R2-1 | hold 1.5 A / trip 3 A in compliance | `12` §3.3 |
| schematic R2-2 / R2-3 / R2-4 / R2-6 / R2-7 | pad +13 mA, envelope edges, LED visibility, plug-in transient, DI phantom THD | `10` §5.4, §6.3, §5.3, A21 |
| firmware R2-4 / R2-5 | FW15 / FW16 wording | `10` §7 |
| firmware FW9 | test VID:PID | `09` §6 item 5, `11` must-check 10, `12` §2.5 / §9 item 3 |

## 6. Renders

I looked at every picture:

- **`pcb_top.png`**: the real board. Front jacks J101 / J401 and three Alps pots with J901 between Mix and Volume at the bottom. DIN-327, two PJ-611C and USB-C at the top. C102 (orange film cap) beside J101. U401 drawn on a DIP socket model (stated in D6 / AD7). The silkscreen line "bass-(inter)face · prototype v1 · 2026-11-21" is legible.
- **`pcb_bottom.png`**: mirrored correctly (USB-C now at top left). B.Silk "bass-(inter)face · prototype v1 / 2026-11-21 · main board · JLC04161H-7628 · lead-free", REAR / FRONT. The mask colour is rather washed-out light green, but the picture is honest.
- **`pcb_angle.png`**: the board in perspective; the parts are recognisable.
- **`product_front.png`, `front_panel.png`**: the BR9210-shaped box with the panel legend that matches the KiCad panel file, knobs of 11.5 / 11.5 / 17 mm, LED windows, toggles, the J902 solder joints visible between Mix and Volume (N11, accepted).
- **`product_back.png`**: marking block with name, prototype v1, `<name, address, e-mail>`, S/N field, empty reserved CE field, bin, `5 V ⎓ 0.5 A`, LINE R / L, LIFT / GND slide, XLR with the stand-in insert.
- **`product_open.png`**: the board in the lower-shell slots between the panels.

The captions in `renders/README.md` describe exactly this, and the limits (fit-check meshes, XLR stand-in, DIP socket model) are disclosed.

## 7. Findings

### Blocker
None.

### Major
None.

### Minor

| # | File:line | Finding | Required fix |
|---|---|---|---|
| m1 | `docs/cost_summary.md` (no BOM section); `README.md:89-104` | Deliverable 6 asks for a **full BOM with manufacturer and LCSC numbers**. The jlcpcb review (§6) gave the docs phase the task of naming it, with U705 as UTC 78L05G-AB3-R / C71136. The data exists, spread over `jlcpcb/stock_check.csv` (76 SMD lines with manufacturer / MPN / LCSC; U705 correct), `jlcpcb/loose_parts.csv` (17 lines) and `enclosure/order/hardware_parts.csv`. No document tells the user that these three files together are the full BOM. Only `12` §7 item 2 lists them, in passing, for the technical file, and `hardware/bom_schematic.csv` still carries C2079 / C3975133 | Add a short "Full BOM" section to `docs/cost_summary.md` or the README. It should name the three files as the full BOM, say that they override `hardware/bom_schematic.csv` for U705 (C71136) and J902 (C2684726), and give the line counts. Optionally concatenate them into `docs/bom_full.csv` |
| m2 | `README.md:59-75` | The pre-existing README §3 step 3 ("Check the costs in `jlcpcb/cost_estimate.md`": that file ends with the stale CHF 57.3), §4 (Global Sourcing first, "Economic or Standard") and §5 ("upload the STEP files to JLCCNC (CNC machining…)") contradict the design and SPEC 30 (no CNC). The phase only appended a disclaimer at line 126 | Correct §3 step 3 to point to `docs/cost_summary.md`, and change §5 to "standard JLCMC box, see `enclosure/order/box.md` and `docs/09_assembly_guide.md` §1". If the workflow text must stay generic, mark it as generic at the top of those sections, not only at the end of the file |
| m3 | `docs/cost_summary.md` §2 / `docs/cost_summary.json` | The flat washers that the assembly guide makes **mandatory** (C-E16; `09` §0, §7.2) are not in the cost, and the SPEC asks for "everything included". The amount is small (15 washers, a few francs) but known | Add an estimate line (for example "flat washers 9.5 × 14 × 0.5–1 mm, 15 pcs, CHF 3 (E)", about +0.6 per unit) to the JSON and the md, or show it as a case. Remove the "not in the cost summary" caveats in D8 / AD6 once it is added |
| m4 | `docs/10_test_plan.md:77` vs `:223` | The idle pass limit is "≤ 380 mA" in §2.2 (from `startup.cir` `iin_idle_ma`, 5.0 V) but "≤ 382 mA" in §5.4 (worst case at 4.5 V). Two limits for one quantity, and the voltage is not stated in §2.2 | State "≤ 380 mA at 5.0 V (sim limit)" in §2.2 and "≤ 382 mA at 4.5 V (budget, `04` §9.5)" in §5.4 |
| m5 | `docs/13_user_manual.md:25`, `:54` | "2 = Bass before pad and GAIN (safety track, **at least 5 dB lower**)" is only true with the pad off. ch2 = ch1 − G − 5 dB without pad, but ch1 − G + 4.7 dB with pad. With the pad engaged and Gain below about 4.7 dB, channel 2 is **louder** than channel 1 | Write "about 5 dB lower than channel 1 at minimum gain with the pad off; with the pad on it can be louder" or simply "recorded before pad and GAIN" |
| m6 | `docs/13_user_manual.md:23` | The German text says "die **gelbe** LED (−6)". The fitted LED is orange (LTST-C230KFKT, C284942) and the English text says amber | "die orange LED (−6)" |
| m7 | `docs/cost_summary.md` §5 table, row "No polyimide tape … band A" | Offers −0.6 per unit for leaving the tape off in band A. Both `enclosure/order/box.md` §4.1 (band A: "Tape as below, as a precaution") and `09` §1.3 ("tape as a precaution") keep the tape in band A | Remove the row, or qualify it as "only if the user decides to skip the precaution" |
| m8 | `docs/10_test_plan.md:169` | A6 says "Clean swing at the buffer ≥ 5.85 V peak (`vpk_lowrail`)", but `vpk_lowrail` is ≥ 5.8 V in `sim/limits.json`. 5.85 V is `gain_stage.cir` `clip_pos_v` / `clip_neg_v` | Cite `input_buffer.cir vpk_lowrail ≥ 5.8 V` for the buffer, or `gain_stage.cir clip_*_v ≥ 5.85 V` for the gain stage |

### Notes (no action required for this phase)

- **n1:** The all-worst cost case (≈ CHF 82.2) is over the hard limit. It is honestly stated and controlled by must-check 4. The final reviewer should keep it visible as the main cost risk; the cheapest lever (LCSC knobs) is not yet confirmed to exist.
- **n2:** `docs/11_risks.md:14` "OPEN – must be fixed before ordering: *None*" is correct in the sense of CLAUDE.md (no phase failed). The box gate is correctly framed as a gate with a realistic ≥ 1-in-3 chance of Route A.
- **n3:** The iBOM's embedded metadata is LZ-compressed, so I could not grep the title / revision. The file name and the F.Fab title block ("Rev: prototype v1") carry the version.
- **n4:** SPEC 15's preferred 96 kHz and SPEC 16's three-channel capture (shipped as four channels) are recorded deviations from earlier phases (A01, A03 / C-F02). The test plan and manual describe the device as built.

VERDICT: PASS
