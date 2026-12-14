# bass-(inter)face · prototype v1 — Assembly guide

| | |
|---|---|
| Product / version | bass-(inter)face · prototype v1 (cost-first revision) |
| Document | `docs/09_assembly_guide.md` [SPEC deliverable 9] |
| Phase / date | docs · 2026-11-23 |
| Covers | ordering in the right sequence, receiving and inspecting the parts, hand soldering of the main board and the front panel, firmware, first power-up, closing the box |
| Companion documents | `docs/10_test_plan.md` (every measurement named here), `docs/11_risks.md` (must-check list before ordering), `enclosure/order/box.md` (box and the go / no-go gate), `jlcpcb/order_settings.md`, `enclosure/order/order_settings.md`, `firmware/README.md` |
| Assembly drawings | `docs/assembly/bass-interface-prototype-v1-assembly-F_Fab.pdf` (A4 with title block), `…-F_Fab.png` (6 566 × 7 392 px, about 65 px/mm, every designator readable when zoomed), `…-F_Fab.svg` (vector), `…-ibom.html` (interactive BOM: search a designator, it lights up on the board; tick-boxes "Placed" / "Checked") |

**Nothing of this has been built yet.** The steps follow the design files and the parts' drawings; where a step depends on a dimension of a real part, it says so and tells you what to measure first.

Only 142 of the 408 designators fit on the silkscreen (`reviews/pcb.md` A2-6). Use the F.Fab drawing or the interactive BOM to find a part. **C102 and SW501 have no designator on the board** (both are unique; positions in section 4.2).

---

## 0. Tools and consumables

| | For |
|---|---|
| Temperature-controlled soldering iron (chisel tip 1.6–2.4 mm, a fine tip for J901 / J902), lead-free solder wire 0.5–0.7 mm (SAC305 or Sn99.3Cu0.7), flux pen, desoldering braid | everything; **lead-free only** (RoHS, `docs/12_compliance.md`) |
| Flush cutters | lead trimming; six jack pins cut to 1.2 mm |
| Caliper with depth rod (or feeler gauges and a steel rule) | box measurement, pin length |
| Steel rule and a sharp knife, cutting mat | polyimide strips 2.5 mm or 2.9 mm wide |
| Polyimide (Kapton) tape, ≥ 6 mm wide, about 0.06 mm thick | Route B insulation (`hardware_parts.csv` item 10) |
| Multimeter with continuity and 200 Ω / 20 kΩ ranges | all ohmmeter checks |
| Fine sandpaper (240–400) | breaking the routed panel edges |
| **3 flat washers per unit**, inner Ø 9.2–9.5 mm, outer Ø 13–16 mm, ≤ 1 mm thick, **never serrated** (nylon or fibre preferred) | under the pot nuts (C-E16, enclosure review n7). Use the pots' own washers if Alps supplies flat ones; otherwise buy 15 (not in the cost summary; a few francs) |
| Small screwdriver (cross recess, size 1), 11 mm / 14 mm spanners or a nut driver for the jack and pot nuts | panels |
| 5 V bench supply with current limit (or a USB power meter and a current-limited USB source), oscilloscope if available | first power-up, `docs/10_test_plan.md` |
| A USB-C data cable and a computer | firmware |

---

## 1. Order sequence: boxes first, then the PCBs

**Do not order any PCB before step 1.3 says GO.** The board's six outer front-jack joints sit over the slot ledge of the box, and only a measurement of the real box tells whether insulation tape is enough (enclosure decision C-E12, Route B) or whether the board must be revised first (Route A).

### 1.1 Order the five boxes (JLCMC)

JLCMC BR9210, part number **`K102-10655-H7-L100`** (black, 100 mm), quantity 5, on jlcmc.com (separate order and parcel; `enclosure/order/box.md` §1). These are the production boxes, so there is no separate sample order. If the box is rejected, about CHF 25 is lost and nothing else.

### 1.2 Measure one box

Measure the eleven items of `enclosure/order/box.md` §4 on one box. The decisive one is **item 6, the width W of the lower slot ledge**: from the slot floor (the face the board's side edge points at) to the ledge's inner end, **on both sides, at the front end of the lower shell**, with the caliper's depth rod or a feeler and a steel rule. Take the larger of the two sides. Also:

- item 1, slot width S floor to floor (design 100.6; accept 100.2 … 101.2; below 100.1 the board does not go in);
- item 7, rib height under the ledge (≤ 4.6 mm; otherwise the six jack pins of step 4.6 must be cut shorter than 1.2 mm);
- item 11, the screws: head form, thread, whether the channels are tapped; and **ohmmeter from a screwed-in screw to bare aluminium** (the panel-to-box bond, `docs/08_enclosure_notes.md` §6).

### 1.3 Go / no-go gate (corrected formula: R = W)

The worst-case reach of the ledge under the board is **R = W**: the board can touch the slot floor, because it is located only by the panels (screws in 3.4 mm holes, bushings and jack noses in their holes). This corrects the formula R = W − g of `box.md` §4.1, which credited 0.1 mm of edge gap that the board does not guarantee (enclosure review n3). The thresholds stay the same:

| Measured W (= R) | Decision | Board strip (step 4.1) |
|---|---|---|
| ≤ 1.93 mm | **GO** (band A): the ledge ends before the pads; tape as a precaution | 2.5 mm |
| 1.93 … **2.40 mm** | **GO** (band B) | **2.5 mm** |
| 2.40 … **2.80 mm** | **GO** (band C) | **2.9 mm** |
| **> 2.80 mm** | **NO-GO** (band D): **do not order the main board.** Route A first: move J101 and J401 0.8–1.0 mm inwards in a manual board edit (the layout scripts no longer reproduce the board, C-118), re-run DRC, re-release `jlcpcb/` and re-check the panels. Knob gaps then shrink to about 4.05 mm | – |

The drawing's nominal value (W = 2.75 mm, scaled from a picture, ± 0.3) lies in band C, 0.05 mm from band D: **Route A has a real chance (roughly one in three or more)**. Write the measured W and S into `docs/11_risks.md` (N2) before ordering.

If a dimension other than W is out of range, `box.md` §4 says what changes (panels are regenerated in a minute from `enclosure/params.py`; a board change means manual re-layout).

### 1.4 The other checks before paying

Go through **"Must check before ordering"** at the top of `docs/11_risks.md` (placement preview of the 35 listed designators, stock on the order day, quote against estimate, one look at the board in KiCad, 1:1 print with real parts, impedance calculator, HASL vs ENIG, LCSC combination, USB IDs).

### 1.5 Place the orders

1. **JLCPCB, one cart, one checkout** (`jlcpcb/order_settings.md` §2–§5, §11 steps 2–10): main board with Economic PCBA (`jlcpcb/gerbers.zip`, `bom.csv`, `cpl.csv`), front panel and rear panel PCBs (`enclosure/order/order_settings.md`, `…-front-panel-gerbers.zip`, `…-rear-panel-gerbers.zip`). Answer the placement-confirmation e-mail only after the preview check of `jlcpcb/order_settings.md` §8.
2. **LCSC, combined with that JLCPCB order** (`jlcpcb/order_settings.md` §7): the 17 lines of `jlcpcb/loose_parts.csv` (socket J902 = **C2684726**, through-hole; not the SMD socket C3975133 that `hardware/bom_schematic.csv` still names) and the fasteners of `enclosure/order/hardware_parts.csv` items 2–5. Consider two spare pots of each type: both Alps types are discontinued (risk J2).
3. **RS Switzerland**: knobs RS 299-4907 (2 packs of 5) and RS 467-6027 (5), unless an LCSC knob ≤ 11.5 mm for a 6 mm D shaft was found (saves CHF 3 per unit, `docs/cost_summary.md` §5).
4. **DIY / electronics shop**: rubber feet (≥ 20), polyimide tape, flat washers (section 0).

Note: `jlcpcb/order_settings.md` §0 and §11 step 13 list the JLCMC box order last. That predates the box gate; the sequence of this section (boxes first) is the one to follow (enclosure review n4).

---

## 2. Receiving and inspection

### 2.1 Count and look

| Item | Check |
|---|---|
| 5 main boards, assembled | 358 SMD parts each; nothing missing, no tombstones, no bridges. Use a loupe on the RP2040 (U604, QFN-56, 0.4 mm pitch on lead-free HASL: risk J7), the PCM5102A (U603), the PCM1808s (U601, U602) and the TPS61085 (U704) |
| Polarised placements | The **35 placements set by rule** (`jlcpcb/order_settings.md` §8 items 7–9) on every board: pin-1 dot at the silkscreen mark for U101, U301, U201, U605, U601, U602; three leads on three pads for Q401–Q404, Q501–Q504, Q703, Q802–Q805, U702, U703, D201, D402, D404, D502, D504–D508, D601–D604; tab on the wide pad for U705. Procedure and pass criteria: `docs/10_test_plan.md` §1.1 |
| Empty footprints | **X601, R629, R633 stay empty** (do-not-place). Their pads come back **with solder bumps**: the stencil has openings there (jlcpcb review m3). This is normal; do **not** fit X601 or R629: with firmware 2.0.0 the oscillator would fight GPIO21 and BCK / LRCK would not be synchronous to it (FW10) |
| 5 front + 5 rear panel PCBs | black mask, white legend, "prototype v1" on the rear panel and on the inside face of the front panel; bare tinned rings around the pot holes (inside), the line-jack holes (rear, outside) and the screw holes; **no CE mark printed** (reserved 12 × 8 mm field with corner ticks) |
| Loose parts | against `jlcpcb/loose_parts.csv`; pots: two RK09L12B0A31 (2 × 50 kΩ log) per unit for Gain and Volume, one RK09L1220A1B (2 × 100 kΩ lin) for Mix: **keep them apart, they look alike** |
| Boxes, knobs, feet, screws, washers | against `enclosure/order/hardware_parts.csv` |

### 2.2 Checks on real parts before soldering anything

1. **J902 socket into the panel holes** (enclosure review n8): push one socket into the 14 holes of one front panel from the inside face. The holes are 0.70 mm finished for 0.45 mm square pins (diagonal 0.64 mm); with JLCPCB's hole tolerance a hole can come out at about 0.62 mm. If the socket does not go in with light pressure, ream the holes with a 0.7 mm drill by hand. Remove it again.
2. **Header and socket mate** (N14, AE13): plug one socket J902 onto one header J901 by hand: firm, full depth. Note which header row is the upper one (odd pins: the row farther from the board edge).
3. **Toggles** (`docs/08_enclosure_notes.md` §4.2): with the ohmmeter, find which lug the centre lug connects to in each lever position. Expected: **lever up connects centre to the lower lug.** SW901 (SPDT, pad): lower lug = `PAD_SW`, so lever up = −10 dB pad on. SW902 (DPDT, headphone gain): upper lugs = `HPG_SW_R` / `HPG_SW_L`, so lever up = open = HIGH, lever down = grounded = LOW. If your part behaves the other way, the legends `-10 dB` / `0 dB` and `HIGH` / `LOW` would be upside down: mount the toggle rotated by 180° (the wire stubs of step 5.3 reach either way).
4. **Pot terminal 1 = counter-clockwise end** (`reviews/pcb.md` §8 item 4): ohmmeter between terminal 1 and the wiper (2), turn fully counter-clockwise: about 0 Ω.
5. **Slide switch SW501** (ground lift): note which end of the lever travel connects the centre pin to which side; after soldering, the rear-panel legend reads `LIFT` on the left, `GND` on the right (seen from the rear). Check in step 7.5.
6. **XLR J503 flange holes**: through holes for M3 × 10 with a nut (expected) or blind holes for self-tapping screws (then use 2.9 × 6.5 mm self-tapping pan heads).
7. **Knobs**: Sifam bore 10 mm deep with a D flat that fits the pots' 6 mm D shaft (flat 4.5 mm); RS PRO 17 mm depth 15.3 mm.
8. **Box screws** (box.md §4 item 11): decide between the thread-forming PB3X8 (untapped channels) and the machine screw PM3X8 (tapped).

### 2.3 Prepare the panels

Break the routed edges of all panel PCBs with fine sandpaper (no sharp edges: SPEC 33). Blow off the dust. Do not sand the bare rings.

---

## 3. Order of work

1. Main board: hand soldering (section 4).
2. Front panel: LEDs and toggles (section 5).
3. **Bring-up of the open board** with the front panel plugged on and screwed to the pots: `docs/10_test_plan.md` §1–§4 (resistance checks, current-limited first power-up, rails, USB enumeration). Fix faults now; the box is much harder to work in.
4. Firmware (section 6).
5. Into the box (section 7), then the box checks of `docs/10_test_plan.md` §6.

---

## 4. Main board: the 19 hand-soldered parts

### 4.1 Before the first joint: polyimide strips on the bottom face (Route B)

On the **bottom face** of the board, along **both side edges**, over the **front 25 mm** (from the front edge, where the pots and front jacks are), stick one strip of polyimide tape:

- width **2.5 mm** (bands A and B of step 1.3) or **2.9 mm** (band C);
- strip edge flush with the board edge; cut the strip with a steel rule and a knife on the mat (± 0.1 mm is achievable; 3.0 mm is still acceptable, the pin blade stays ≥ 0.13 mm clear);
- press it down firmly over the six outer pad rings of J101 (TN, SN, RN) and J401 (T, R, S).

The strip masks the outer part of those pads and, at 2.9 mm, the outer 0.37 mm of each plated hole. Solder will wet the barrel and the pad on the other side; that is intended. Polyimide survives soldering temperatures.

### 4.2 Parts, positions and order

Positions: footprint origin in mm, board seen from above with the **front edge towards you**, x from the left edge, y from the **rear** edge (y = 100 is the front edge). Solder in the order of the table: low parts first, the header before the pots, the connectors that face a panel last.

| Step | Ref | Part (LCSC) | x / y | Notes |
|---:|---|---|---|---|
| 1 | **C102** | 100 nF / 63 V film, 5 mm pitch (C600429) | 23.8 / 80.9 | **no designator on the silkscreen**: the film-capacitor outline just left of U101, behind J101. Not polarised. Bass input coupling: keep flux residue off (high-impedance node), clean with isopropanol |
| 2 | **SW501** | SK12D07VG4 slide switch (C393937) | 34.0 / 2.2 | **no designator on the silkscreen**; the outline at the **rear** edge between the XLR (J503) and LINE L (J501). Lever towards the rear edge; seat it flat |
| 3 | **U401** | NJM4556AD, DIP-8 (C2838125) | 79.6 / 60.4 | **soldered directly, no socket** (better heat path; the footprint's 3D model shows a socket, the part goes straight in). Pin-1 notch as the silkscreen. Plan B only (part out of stock): socket + NE5532P for bring-up, not for release (`jlcpcb/order_settings.md` §9) |
| 4 | **J901** | 2 × 7 header, 1.27 mm, right angle (C2881827) | 60.4 / 92.2 | **before the pots**: 0.68 mm to each pot body. Body flat on the board, pins parallel to the board pointing to the front edge. Fine tip, little solder, check every gap between the 14 joints with a loupe (0.22 mm between pads) |
| 5 | **C505, C507** | 47 µF / 63 V electrolytic, 6.3 × 11 mm (C359195) | 34.4 / 27.9; 26.4 / 27.9 | **polarity**: minus stripe to the pad marked on the silkscreen. DI output coupling |
| 6 | **C407, C409, C722, C725, C731** | 470 µF / 16 V electrolytic, 8 × 12 mm (C43823) | 93.3 / 62.6; 70.0 / 70.8; 9.0 / 38.8; 18.6 / 38.8; 45.0 / 60.6 | **polarity** as the silkscreen. Headphone supply reservoirs (C407, C409), multiplier capacitors (C722, C725), hold-up (C731). A reversed 16 V electrolytic on a −7.8 V rail fails |
| 7 | **J501, J502** | HOOYA PJ-611C 6.35 mm jack, LINE L / LINE R (C309280) | 49.0 / 0.0; 66.0 / 0.0 | rear edge. Insert both and **J503**, put the rear panel on as a jig with the two jack nuts finger-tight, solder one pin of each, check that the panel sits flat, remove the panel, solder the rest |
| 8 | **J503** | HOOYA DIN-327 XLR male (C309324) | 15.0 / 2.7 | as step 7. Flange at the board's top face |
| 9 | **RV101** | Alps RK09L12B0A31, 2 × 50 kΩ log (C470474) | 27.5 / 95.0 | **Gain** |
| 10 | **RV301** | **Alps RK09L1220A1B, 2 × 100 kΩ lin** (C470470) | 43.6 / 95.0 | **Mix**: the **linear** pot, not the log one. It has **no centre detent** (J2) |
| 11 | **RV302** | Alps RK09L12B0A31, 2 × 50 kΩ log (C470474) | 64.6 / 95.0 | **Volume** |
| 12 | **J101, J401** | Neutrik NMJ6HCD2 6.35 mm jack (C368502): J101 bass input, J401 headphones | 19.5 / 83.2; 96.8 / 83.2 | **strips of step 4.1 in place.** Steps 9–12: insert the three pots and both front jacks, put the **front panel** on as a jig (pot nuts and jack nuts finger-tight, **flat washers under the pot nuts**), solder one pin of each part, check that the panel sits flat on all five, remove the panel, solder the rest with **normal joints**. Check the barrel fill of the six outer pins **from the top side** (enclosure review n6) |

### 4.3 Lead trimming

- **Cut the six outer pins of J101 (TN, SN, RN) and J401 (T, R, S) to 1.2 mm** below the board's bottom face (measure with the caliper). Uncut, they collide with the rib beside the box's screw channels (N3; the measured rib height of step 1.2 may ask for shorter).
- Trim every other through-hole lead to ≤ 1.5 mm. The free height under the board is 3.9 mm, and only 1.8 mm within 4.5 mm of the side edges.
- No solder spikes on the bottom face over the strips.

### 4.4 Checks of the main board

1. Visual: every joint wetted, no bridges (J901 in particular), polarity of the seven electrolytics, U401 pin 1.
2. The resistance checks of `docs/10_test_plan.md` §1.2 before any power.

---

## 5. Front panel PCB

All parts go on the **inside face** (the face without the large legend; it carries "prototype v1" and the part names).

### 5.1 LEDs D901–D906 (reverse mount)

| Ref | Colour | LCSC | Window (panel x / z, seen from the front) |
|---|---|---|---|
| D901, D902, D903 | green | C125106 | meter −36, −24, −12 dB: 41.025 / 29, 33, 37 |
| D904 | orange | C284942 | meter −6 dB: 41.025 / 41 |
| D905 | red | C125107 | CLIP: 41.025 / 45 |
| D906 | green | C125106 | "instrument connected", above the BASS jack: 14.35 / 29 |

The lens points **through the board into the 1.8 × 2.4 mm window**. **Polarity**: cathode to the pad marked on the inside silkscreen (anode = `+5V_L`, cathode = `LEDn_K` / `CONN_LED_K`). Tack one pad, check the lens is centred in the window from the outside, solder the other pad, reflow the first.

### 5.2 Toggles SW901, SW902

- SW901 (SPDT, Dailywell 2MS1T1B1M1QES, C496169): left hole, `-10 dB` / `0 dB`.
- SW902 (DPDT, Dailywell 2MD1T1B1M1QES, C496170): right hole, `HIGH` / `LOW`.
- Through the 5.2 mm hole from the inside, **nut on the outside**, lever vertical. Lever **up = −10 dB on / HIGH** (as checked in step 2.2.3).

### 5.3 Wire stubs

Nine stubs of 0.5 mm tinned copper wire (component-lead offcuts, about 10 mm) from the toggle lugs to the pads beside them: SW901 lower lug → `PAD_SW` pad, centre lug → GND pad (upper lug not connected); SW902 upper lugs → `HPG_SW_R` / `HPG_SW_L` pads, centre lugs → GND pads (lower lugs not connected). Keep the stubs short and straight.

**Ohmmeter check now** (panel alone): SW901 lever up: `PAD_SW` pad to GND below 1 Ω; lever down: open. SW902 lever up (HIGH): both `HPG_SW` pads to GND open; lever down (LOW): below 1 Ω.

### 5.4 Socket J902: later

J902 is soldered with the panel mounted on the board (section 7.2), so that it aligns itself.

---

## 6. Firmware

The analog path (bass → headphones, line outputs, DI, meter) works **without** firmware; the firmware only provides USB audio. Details: `firmware/README.md` §4–§5.

1. **First flash** (blank board): connect a USB-C **data** cable to a computer. The blank RP2040 starts its ROM boot loader by itself: a drive **`RPI-RP2`** appears. Copy **`firmware/release/bass-interface-prototype-v1-fw2.0.0.uf2`** onto it (check it against `firmware/release/SHA256SUMS` first). The drive disappears and the unit enumerates as **"bass-(inter)face prototype v1"**: 2 channels out, 4 channels in, 24 bit, 48 kHz.
2. If no drive appears: bridge **TP601 (BOOT)** to **TP602 (GND)** with tweezers while plugging in. Still nothing: check +3V3 (TP706), the crystal Y601, R621 / R622, the flash U605 (`docs/10_test_plan.md` §4).
3. **Later updates, case closed** (SPEC 17): `dfu-util -d 1209:0001 -e`, then copy the new UF2 to the `RPI-RP2` drive (`firmware/README.md` §5).
4. The fallback images (`…-2in2out.uf2`, `…-fb1014.uf2`, `…-fb1616.uf2`) are used only when the test procedure of `firmware/README.md` §8 asks for them.
5. **USB IDs: the firmware uses the pid.codes test IDs 1209:0001 (and 1209:0002 for the fallback). They must be replaced by an allocated VID:PID (`BF_USB_VID` / `BF_USB_PID`, rebuild) before any unit leaves your bench** (FW9, `docs/12_compliance.md` §9).

---

## 7. Into the box

### 7.1 Ledge strips

On each **lower slot ledge** of the lower half shell, over the **front 30 mm**, stick a strip of polyimide tape cut to the ledge's measured width. (With the board strip of step 4.1, a board that rests on the ledge touches it tape on tape.)

### 7.2 Front panel onto the board, J902 from the outside

1. Plug the socket J902 fully onto the header J901 (pin 1 / 2 at the right end seen from the front, odd pins in the upper row).
2. Put the front panel over the pot shafts and jack noses so that the socket's 14 pins enter the plated holes; push the socket against the panel's inside face.
3. Fasten the three pot nuts, each on a **flat washer of ≥ 13 mm outer diameter, never a serrated one** (ten panel tracks pass 5.9–6.3 mm from the pot axes under the nut corners: N9, C-E16), and the two jack nuts. Moderate torque; look at the solder mask around the nuts afterwards.
4. **Solder the 14 pins of J902 from the outside face** and cut them flush. (These 14 small joints between Mix and Volume are the only solder visible on the front: N11, accepted.)
5. Check the J901 pins against the panel with the ohmmeter: pin 1 (`PAD_SW`) to GND (pin 2): below 1 Ω with the pad toggle up, open down.

### 7.3 Slide in, close

1. Slide the board with the front panel into the **lower shell from the front**, the board in the lower slots.
2. **Board seat** (`docs/08_enclosure_notes.md` §3.1): the front panel's outline is flush with the profile's outer faces on both sides (fingertip; this centres the board to about ± 0.1 mm). Looking along the slot from the open rear end, a strip of paper (0.1 mm) slides in above and below the board on both sides. **Do not push the board up against the slot lip**: the track `LDLY_Q` runs 0.2 mm under it.
3. **Electrical check of the six joints, step 1** (`docs/10_test_plan.md` §6.1): `HP_L`, `HP_R`, `IN_SN` against GND, now and after each of the following steps.
4. Put on the upper shell.
5. Rear panel over the USB-C receptacle, the line-jack noses, the slide lever and the XLR: two line-jack nuts; two **M3 × 10 pan-head screws from outside** through the 3.5 mm holes and the XLR flange, **M3 nuts behind the flange** (one flat towards the side wall).
6. Eight **pan-head 3 × 8 mm** panel screws, four per panel (thread-forming PB3X8 for untapped channels, machine PM3X8 for tapped ones; a thread-forming screw also cuts through the anodising and makes the chassis bond). Tighten crosswise, firmly but without stripping the channel.
7. **Repeat the electrical check of the six joints after the final tightening**, with plugs inserted in J101 and J401 and pressed down and sideways (`docs/10_test_plan.md` §6.1; enclosure review n5): tightening can shift the board.

### 7.4 Knobs, feet

- **Knobs**: turn each pot fully counter-clockwise. Gain and Mix: Sifam 11.5 mm (RS 299-4907), pushed **fully on** (skirt 3.4 mm off the panel, 1.4 mm above the nut), pointer at about 7 o'clock. Volume: RS PRO 17 mm (RS 467-6027), pushed on **until the skirt is about 0.5 mm above the pot nut** (it is deeper than the free shaft), pointer at about 7 o'clock.
- **Feet**: four self-adhesive rubber feet under the lower shell, about 12 mm from the corners, on a clean, grease-free surface.

### 7.5 Final checks before first use

`docs/10_test_plan.md` §6: panel – profile – panel continuity, jack sleeves to the box, the six joints (done in 7.3), slide-switch direction (`GND` position: XLR pin 1 to the box below 1 Ω; `LIFT`: open), LED visibility, USB plug latching through the panel, standalone function on a charger.

### 7.6 Serial number and records

Write a serial number into the `S/N` field of the rear panel (permanent marker or engraving pen) and record it with the unit's test results (`docs/10_test_plan.md` §10). The rear panel's manufacturer line is still the placeholder `<name, address, e-mail>`: fine for your own use; **before a unit is given to anybody**, follow the checklist in `docs/12_compliance.md` §9.

---

## 8. Recovery and rework notes

- **RP2040 does not enumerate** although +3V3 and the crystal are fine: suspect the QFN joints (lead-free HASL, risk J7). Add flux and reflow with hot air (about 350 °C, low airflow, preheat the board from below if possible), then repeat the USB test of `docs/10_test_plan.md` §4.
- **A front jack has to come out**: the Neutrik jack's ten joints need a large tip and braid; protect the polyimide strip.
- **Firmware hangs or does not start**: TP601 + TP602 at plug-in → boot loader drive (`firmware/README.md` §5); TP603 (RUN) to GND resets the RP2040. The analog monitoring keeps working in every one of these states.
- **Recommended hand fix before ordering** (not a rework step on the delivered boards): moving C641 next to RP2040 pin 45 and C643 next to pin 23 in KiCad (`reviews/pcb.md` A2-1). If the boards were ordered without it, the test plan measures the +1V1 ripple and repeated cold starts (`docs/10_test_plan.md` §3.3).
