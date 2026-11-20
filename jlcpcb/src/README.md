# bass-(inter)face · prototype v1 — how the JLCPCB package is generated

Version: prototype v1 · 2026-11-20. Everything in `jlcpcb/` is generated from `hardware/bass-interface.kicad_pcb`
(read from a temporary copy; `hardware/` is never written to). After any board change run all steps again, in this order.

| Step | Command (from the project root) | Writes |
|---|---|---|
| 1. Gerber + drill | `jlcpcb/src/export_gerbers.sh` | `jlcpcb/gerbers.zip`, `src/drill_report.txt` |
| 2. BOM + CPL | `python3 jlcpcb/src/make_bom_cpl.py` (system Python: needs KiCad's `pcbnew`) | `jlcpcb/bom.csv`, `jlcpcb/cpl.csv`, `src/applied_corrections.csv` |
| 3. Library footprints | `.venv/bin/python jlcpcb/src/fetch_ee_footprints.py` (easyeda2kicad API client; the server limits the request rate, the script stops at the first refusal and can be run again), `python3 jlcpcb/src/ee_from_repo.py` | `src/ee_footprints/*.json` |
| 4. Rotation check | `python3 jlcpcb/src/rotation_check.py [--propose]` | `src/rotation_check.json`; exit code 0 = every placement verified |
| 5. Stock | `.venv/bin/python jlcpcb/src/stock_check.py` | `jlcpcb/stock_check.csv`, `src/stock_summary.json` |
| 6. Rotation table | `python3 jlcpcb/src/rotation_report.py` | `jlcpcb/rotation_check.md` |
| 6a. Gerber read-back | `.venv/bin/python jlcpcb/src/render_gerbers.py` (gerbonara) | `jlcpcb/inspection/*.png`, layer and object counts |
| 7. Gate | `.venv/bin/python scripts/phase.py check jlcpcb` | – |

Inputs kept here: `cpl_rotations_db.csv` (JLCKicadTools database, the file kicad-jlcpcb-tools downloads; fetched 2026-11-20),
`rotation_overrides.csv` (per-part rules of this board), `rotation_notes.md` (notes section of the rotation table).

Why scripts of our own: kicad-jlcpcb-tools is a wxPython dialog; its fabrication code is used unchanged, only the window and the
parts table are replaced (decision D-160). Nothing in the tool checks a CPL against JLCPCB's library footprints, so the check is ours (D-162).
