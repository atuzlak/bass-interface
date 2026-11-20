# Parts by others

## Contained in this repository

| What | Where | Origin and licence |
|---|---|---|
| KiCad symbols and footprints | embedded in `hardware/*.kicad_sch`, `hardware/bass-interface.kicad_pcb` and the front board; changed copies in `hardware/lib/bassface.pretty/` (Neutrik jack, pin header, Alps potentiometer), `hardware/lib/bassface.kicad_sym` and `hardware/front_panel_board/panel.pretty/` (reverse-mount LED) | KiCad libraries, CC BY-SA 4.0 with an exception for designs: [`LICENSES/KiCad-libraries.md`](LICENSES/KiCad-libraries.md). The changed copies stay under CC BY-SA 4.0 |
| Symbols and footprints of the switches and the inductor | `hardware/lib/bassface_ee.kicad_sym`, `hardware/lib/bassface_ee.pretty/` | converted with easyeda2kicad from the EasyEDA / LCSC part library; no licence is stated there for single parts. They are not covered by the licences of this repository |
| Rotation table for JLCPCB | `jlcpcb/src/cpl_rotations_db.csv` | JLCKicadTools, as distributed with kicad-jlcpcb-tools (MIT, © 2022 bouni) |
| Firmware parts (TinyUSB patch, `quirk_os_guessing`, board header, pico-sdk import file) and the code inside the UF2 files | `firmware/` | MIT and BSD-3-Clause: [`firmware/THIRD_PARTY_NOTICES.md`](firmware/THIRD_PARTY_NOTICES.md) |
| Interactive parts list | `docs/assembly/bass-interface-prototype-v1-ibom.html` | made with InteractiveHtmlBom (MIT); the notices of the program libraries are inside the file |

The simulation models in `sim/models.inc` were written for this project from data-sheet values. No manufacturer models are used.

## Left out

- **3D models from the EasyEDA / LCSC part library** (jacks, USB connector, switches, inductor), because their terms do not clearly allow redistribution. KiCad shows these parts without a body. The footprint names in the board file say which models they were.
- **Footprint data downloaded from JLCPCB / EasyEDA** (`jlcpcb/src/ee_footprints/`). `jlcpcb/src/rotation_check.py` needs them; the result of the check is in `jlcpcb/rotation_check.md`.
- **Data sheets and product pictures** of manufacturers. The documents name their titles and sources.

## Trademarks

The names of companies and products belong to their owners and are used here to identify parts and devices. This project is not connected with them.
