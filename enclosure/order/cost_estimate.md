# bass-(inter)face · prototype v1 — enclosure cost estimate

| | |
|---|---|
| Product | bass-(inter)face |
| Version | prototype v1 |
| Document | Enclosure cost estimate for 1 set and for 5 sets (SPEC 32, Phil. "Cost") |
| Phase / date | enclosure · 2026-11-20 |

**This is an estimate, not a quote.** JLCCNC shows prices only after the files are uploaded from a logged-in account, which this design run must not do
(CLAUDE.md: no logins, no uploads, no orders). JLCCNC publishes no price list for standard CNC orders; the only published prices are those of the
"Monthly CNC Prototyping Subsidy" (2 – 7 USD per part, 6061, bead blast + anodise included; jlccnc.com/events/monthly-cnc-prototyping-subsidy, read 2026-11-20).
These parts do **not** qualify for it (custom text is excluded, parts with side features are limited to 100 × 90 × 55 mm; tray and lid are 120 mm long and have threads in their end faces), so it is not used below.
**Get the instant quote before ordering and replace the figures in this file.**

## 1. Basis of the estimate

Bottom-up, per part: material + machine time + set-up share + finishing + marking.

| Assumption | Value | Where it comes from |
|---|---|---|
| 6061 stock | 6 USD/kg, stock = part envelope + 3 mm per side | commodity price level 2026, small quantities |
| Machine time, 3-axis | 28 USD/h | typical rate of Chinese online CNC services; JLCCNC does not publish its rate |
| Set-up and programming per part number | 40 USD (tray), 30 USD (lid, panels), shared by the quantity | one-off; this is why one set costs almost twice as much per set as five |
| Bead blast + black anodise | 3 – 5 USD per part in a shared batch | JLCCNC lists it as a standard finish; batch minimum unknown |
| Laser marking | 2 – 3 USD per marked face | standard option; price not published |
| Uncertainty | **−25 % / +35 %** | no published prices; the instant quote decides |

| Part | Stock (mm) | Removed | Machine time | Features that cost time |
|---|---|---|---|---|
| Tray | 126 × 100 × 40 (1.36 kg) | 83 % | ≈ 40 min, 3 set-ups | 31 mm deep open channel, 4 bosses, 8 threads in three directions |
| Lid | 126 × 100 × 12 (0.41 kg) | 75 % | ≈ 20 min, 3 set-ups | face milling around two rails, relief pocket, 4 threads in the end faces |
| Front panel | 126 × 46 × 5 (0.08 kg) | 58 % | ≈ 15 min, 1 – 2 set-ups | 17 holes, 3 pockets with 0.9 mm floor, 2 reliefs, chamfers |
| Rear panel | 126 × 46 × 5 (0.08 kg) | 60 % | ≈ 13 min, 1 – 2 set-ups | 11 holes, bay with 0.9 mm floor, 2 slots, chamfers |

## 2. Estimate

| Part | Per part at **1 set** (USD) | Per part at **5 sets** (USD) |
|---|---|---|
| Tray `BIF-P1-01` (machining 19 + material 8 + set-up 40 / 8 + finish 5 + marking 2) | 74 | 42 |
| Lid `BIF-P1-02` (9 + 2.5 + 30 / 6 + 4) | 46 | 22 |
| Front panel `BIF-P1-03` (7 + 0.5 + 30 / 6 + 3 + 3) | 44 | 20 |
| Rear panel `BIF-P1-04` (6 + 0.5 + 30 / 6 + 3 + 3) | 43 | 19 |
| **Four CNC parts, per set** | **≈ 207** (range 155 – 280) | **≈ 103** (range 77 – 139) |
| Hardware per set (`hardware_parts.csv`: screws, feet, 3 knobs, nuts, washers, 6 light pipes, FFC) | ≈ 11 | ≈ 11 |
| Shipping share (express from China, 0.5 kg for one set / 2.3 kg for five; 30 / 45 USD per parcel) | ≈ 30 | ≈ 9 |
| **Enclosure per unit** | **≈ 250 USD** | **≈ 123 USD** |
| **Total** | **≈ 250 USD for 1 set** | **≈ 615 USD for 5 sets** |

Customs duty and import VAT are not included (they depend on the destination).

## 3. Lead time

| Step | Time |
|---|---|
| Review and DFM questions | 0 – 1 business day (JLCCNC answers manual inquiries within 24 h) |
| Machining | from 3 business days (published) |
| Bead blast, anodising, laser marking | + 2 – 4 business days (JLCCNC states that anodising adds time; no figure published) |
| Transfer to the shipping centre | + 1 day (published) |
| Express shipping | 3 – 7 days |
| **Order to door** | **about 2 – 3 weeks** |

## 4. Cost drivers and what was done about them

| Driver | Share of the four parts at 5 sets | Measure taken | Saving considered and rejected |
|---|---|---|---|
| Tray (deep channel, 83 % of the block becomes chips) | 41 % | channel open at both ends, no closed corners, bosses in the same set-up, underside left plain (feet glued on laser-marked rings instead of machined recesses: one set-up less) | separate floor plate + two side bars (6 parts, visible joints, more screws); sheet-metal U (see `docs/08_enclosure_notes.md` §1) |
| Set-up / programming | 25 – 30 % at 5 sets, about 60 % at 1 set | four part numbers only; each panel machined from one face; one material, one finish | one-piece tub (cannot be assembled); identical front and rear blanks (no saving: the holes are the work) |
| Finish and marking | ≈ 20 % | one batch, standard black; all labels by the same laser pass that also makes the contact rings (no masking order) | raw machined or clear anodised (cheaper by a few USD, loses the premium look and the label contrast); silkscreen / UV print (wears off); stickers (not allowed) |
| Tolerances | small | ISO 2768-m everywhere, ±0.1 on hole positions, ±0.05 on five dimensions only | – |
| Countersunk screws | – | button-head screws: no countersinks, and the head sits on a bare ring (chassis bond) | flush countersunk heads (nicer, 8 more operations, no reliable contact through the anodised cone) |

Compared with the concept figure (≈ 85 USD per set at 5 sets, `docs/03_enclosure_concept.md` §7): + 18 USD, caused by the three pot pockets, the light-pipe reliefs and the recessed bay, which the concept did not have, and by a more conservative set-up share.

## 5. Order one set first?

Recommended: **one set first (≈ 250 USD)**, the remaining four after the first unit is assembled (≈ 4 × 130 USD). The enclosure is drawn to 3D models of the panel parts that could not be checked against physical parts
(`docs/11_risks.md` E-R1 … E-R4). One wrong seating plane makes five panels scrap; a first article limits that to one. If the parts are measured on the delivered boards first and agree with `enclosure/out/fit_report.md`, ordering five at once saves about 150 USD.
