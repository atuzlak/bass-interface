# bass-(inter)face · prototype v1 — PCB attempt 3: stages (2026-11-20)

Start: `hardware/layout/candidates/attempt2_H_fin2.kicad_pcb` = `out/pcb/v3/s0.kicad_pcb` (1 clearance error, 9 open connections,
split-plane exit code 1). Every stage is `out/pcb/v3/s<N>.kicad_pcb`; the gate DRC result of each is in `s<N>.drc.json`.

| Stage | Tool | What | Errors / open after it |
|---|---|---|---|
| s1 | `fix01_led1a.py` | LED1_A diagonal on the front board moved 0.08 mm away from a +5V_F via (0.134 → ≥ 0.15 mm) | 0 / 9 |
| s2 | `rr.py` (free space) | MUTE_PWR_C joined (the path existed; the attempt-2 search had started from the wrong cells) | 0 / 8 |
| s3 | `fix02_u706.py` | U706 pins 2 / 3 (LDO_EN, LDO_SS): VRAW_P leg moved 0.58 mm, one via per pin, C724 moved 0.45 mm; LDO_SS closed | 0 / 7 |
| s4 | `fix03_q501.py` | Q501.2 ground: C503 moved 0.77 mm, ground via between R504 and C503 | 0 / 6 |
| s5 | `rr.py` (free space) | LDO_EN laid from its new via to R817 / C808 | 0 / 5 |
| s6 | `fix04_r617.py` | R617.2 ground: ADC_BCK shifted 0.2 mm, ground via at 98.05 / 69.75 | 0 / 4 |
| s7 | `fix05_necks.py` | two vias moved (LINE_L_DRV, M_HW) to remove the two In2.Cu slivers of attempt 2 | 0 / 4 |
| s8 | `fix06_r214.py` | R214 moved from the lower edge of the front board to the pocket below U204 (M_T3 was open over 20 mm) | 0 / 5 (M_T2 now open too) |
| s9, s10 | `rr.py` depth 3 | M_T2, M_T3 joined; nets cut and re-laid: LED3_A, LED3_K, LED2_K, M_DET, M_DETC, M_HW, M_T5, F_GAIN_B, F_GAIN_W, F_PAD, F_BASS | (pad-less islands until pruned) |
| s11, s12 | `rr.py` depth 3, `prune.py` | I2C_SDA joined (cut: QSPI nets, MCU_XSMT, I2S_BCK); duplicates, islands and dead ends removed | 0 / 2 |
| s14 | `fix07_boost.py` | boost switch node redrawn: BOOST_SW 0.4 / 1.0 mm straight between U705.5, L701.2 and D701.2; +5V_SW feed of L701 moved to the left side of the inductor | 0 / 2 |
| s15 | `fix08_u605.py` | RP2040 corner: RUN gets its own via under the pin, ADC_INT takes the corner path, SWCLK 0.15 mm lower | 0 / 2 |
| s16, s17 | `rr.py` (`RR_FREE=+3V3`), `prune.py` | ADC_INT joined (41.5 mm, 6 vias; cut and re-laid: the +3V3 stub of the I2C pull-ups, DAC_OL, DAC_OR, DAC_VNEG, I2C_SCL, I2C_SDA, I2S_DIN, I2S_DO2, MCU_DIN, SWCLK) | 0 / 1 (+5V_F plane) |
| s18, s19 | `fix09_plane.py`, `rr.py` | ADC_VREF via moved; F_GAIN_B hop removed (the net was then joined without it); plane via of R224 (+5V_F) removed | 0 / 1 (R224 pad 1) |
| s20 – s28 | `rr.py`, `fix10` – `fix12` | dead ends: track for R224 with vias (new plane seeds, split fails), plane via at other positions (split fails or the tool stops), single-layer track (no path) | not used |
| sB, sB_split | `prune.py`, `../finish.py split` | pruned s19; kicad-splitplane on it: **exit code 0** | 0 / 1 |
| sC, sD | `silkfix.py`, `fix13_silk.py` | 29 reference designators on pads hidden; date line and front-board line moved | **0 violations / 1 open connection** — candidate `../candidates/attempt3_sD.kicad_pcb` |
