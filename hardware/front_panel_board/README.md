# Front board · bass-(inter)face prototype v1

A small board, 106 × 55 mm with two layers, that connects to J901 of the main board. It carries

- the pad switch (−10 dB for loud basses),
- the switch for the headphone level (low / high),
- the level meter with five LEDs and the LED that shows the USB connection,

and has holes and labels for the jacks and the three potentiometers of the main board.

**Designed, not built.** The measured unit works without it: nothing is connected to J901. The pad is then off, the headphone level is at *high*, and the LEDs are missing.

| File | Contents |
|---|---|
| `bass-interface-front-panel.kicad_pro`, `.kicad_pcb` | KiCad project. The circuit is in the sheet [`../front_panel.kicad_sch`](../front_panel.kicad_sch) of the main project |
| `panel.pretty/` | footprints used on this board |
| `bass-interface-front-panel-gerbers.zip` | manufacturing files |

| Part | Type | LCSC |
|---|---|---|
| SW901 | toggle switch Dailywell 2MS1T1B1M1QES | C496169 |
| SW902 | toggle switch Dailywell 2MD1T1B1M1QES | C496170 |
| D901, D902, D903, D906 | green LED LTST-C230KGKT, reverse mount | C125106 |
| D904 | orange LED LTST-C230KFKT, reverse mount | C284942 |
| D905 | red LED LTST-C230KRKT, reverse mount | C125107 |
| J902 | socket 2 × 7, 1.27 mm, XKB X1321FV-2x07-C43D24 | C2684726 |

Ordering: 2 layers, 1.6 mm, lead-free HASL, no assembly. The LEDs, the socket and the wires to the switches are soldered by hand on the side marked INSIDE; the pins of the socket are soldered on the other side. Section 1.3 of the [test plan](../../docs/10_test_plan.md) describes the first test.
