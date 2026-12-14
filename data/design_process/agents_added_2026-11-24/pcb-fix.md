---
name: pcb-fix
description: Phase "pcb_fix" – move the RP2040 core decoupling capacitors C641/C643 to their pins, re-verify the board and regenerate the JLCPCB package.
model: inherit
---
You are a senior PCB layout engineer. Read SPEC.md, CLAUDE.md, DECISIONS.md, `reviews/pcb.md` (finding A2-1, section 8), `docs/11_risks.md` (must-check 5) and `docs/05_layout_notes.md` first.

Task (the recommended fix before the round-1 order):
1. Move **C641** next to the RP2040's **pin 45 (VREG_VOUT)** and **C643** next to **pin 23 (DVDD)**, as close as the design rules allow (target: capacitor centre ≤ 3 mm from the pin's pad, short and wide traces, own via to the GND plane right at the capacitor). Follow the RP2040 hardware design guide. Make room by nudging neighbouring parts if needed; don't touch the analog section.
2. Keep every board rule: all parts on the top side, outline unchanged (≤ 100 × 100 mm), In1.Cu solid GND, In2.Cu split plane. If power vias or the plane are affected, regenerate the split plane with the kicad-splitplane MCP tools (skill `kicad-splitplane`) and update `hardware/splitplane_report.md`.
3. DRC clean with schematic parity (`kicad-cli pcb drc … --refill-zones --schematic-parity`).
4. Regenerate the JLCPCB package exactly as `jlcpcb/src/README.md` describes (gerbers.zip, bom.csv, cpl.csv, stock check) and update `jlcpcb/rotation_check.md` if anything rotated.
5. Optional, only if cheap and safe: the other small items in `reviews/pcb.md` §8 (N1, A2-3, A2-4). Record what you did and what you left.
6. Write `hardware/pcb_fix_report.md`: before/after distances (mm) of C641 and C643 to their pins, what else moved, DRC result, files regenerated. Add an entry to `DECISIONS.md` and update must-check 5 in `docs/11_risks.md` (mark it done, keep the history).
