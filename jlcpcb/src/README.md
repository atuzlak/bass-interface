# bass-(inter)face · prototype v1 — how the JLCPCB package is generated

Version: prototype v1 (cost-first revision) · 2026-11-23. Everything in `jlcpcb/` is generated from
`hardware/bass-interface.kicad_pcb` (read from a temporary copy; `hardware/` is never written to).
After any board change run all steps again, in this order, from the project root.

| Step | Command | Writes |
|---|---|---|
| 0. Parts database | see below | `out/jlcpcb_partsdb/parts-fts5.db` (5.4 GB, not in git) |
| 1. Gerber + drill | `TMPDIR=<writable dir> jlcpcb/src/export_gerbers.sh` | `jlcpcb/gerbers.zip`, `src/drill_report.txt` |
| 2. BOM + CPL | `python3 jlcpcb/src/make_bom_cpl.py` (system Python: needs KiCad's `pcbnew`) | `jlcpcb/bom.csv`, `jlcpcb/cpl.csv`, `src/applied_corrections.csv`, `src/excluded_parts.csv` |
| 3. Rotation check | `python3 jlcpcb/src/rotation_check.py [--propose]` | `src/rotation_check.json` |
| 4. Rotation table | `python3 jlcpcb/src/rotation_report.py` | `jlcpcb/rotation_check.md` |
| 5. Stock | `.venv/bin/python jlcpcb/src/stock_check.py` | `jlcpcb/stock_check.csv`, `jlcpcb/loose_parts.csv`, `src/stock_summary.json` |
| 6. Cost | `.venv/bin/python jlcpcb/src/cost_estimate.py` | prints the numbers of `jlcpcb/cost_estimate.md` |
| 7. Gerber read-back | `.venv/bin/python jlcpcb/src/render_gerbers.py` (gerbonara) | `jlcpcb/inspection/*.png`, layer and object counts |
| 8. Gate | `.venv/bin/python scripts/phase.py check jlcpcb` | – |

## Step 0: the parts database of kicad-jlcpcb-tools

The plugin downloads its parts database as a split zip from its documented public location
(`library.py`: `https://bouni.github.io/kicad-jlcpcb-tools/`, rebuilt daily by the plugin's GitHub workflow).
The same files are fetched here by hand, because the plugin's downloader is part of its wxPython window:

```
mkdir -p out/jlcpcb_partsdb && cd out/jlcpcb_partsdb
n=$(curl -s https://bouni.github.io/kicad-jlcpcb-tools/chunk_num_fts5.txt)      # 12 on 2026-11-23
for i in $(seq -f %03g 1 $n); do curl -sSfO https://bouni.github.io/kicad-jlcpcb-tools/parts-fts5.db.zip.$i; done
cat parts-fts5.db.zip.* > parts-fts5.db.zip && unzip -o parts-fts5.db.zip    # then delete the zip parts
```

`partsdb.py` reads it (exact part numbers or full-text search). Build used for the delivered files:
2026-11-22 14:29 UTC, 7 173 603 parts, 351 of them Basic (Gerbers, BOM, CPL, `cost_estimate.md`);
`stock_check.csv` / `loose_parts.csv` were regenerated for the pre-order check from build 2026-11-26 16:03 UTC,
7 175 718 parts (`jlcpcb/preorder_stock_check.md`). The database has no "Preferred Extended" flag,
no attrition figures and no footprints; `stock_check.py` says where those come from.

## Inputs kept here

| File | What |
|---|---|
| `cpl_rotations_db.csv` | JLCKicadTools rotation database, the file kicad-jlcpcb-tools downloads (copy of 2026-11-20) |
| `rotation_overrides.csv` | per-part rules of this board (replace a database rule for one LCSC number) |
| `bom_substitutions.csv` | parts ordered under another LCSC number than the board field (cost swaps; DECISIONS.md C-J03) |
| `ee_footprints/*.json` | JLCPCB / EasyEDA library footprints downloaded on 2026-11-20 for the premium design; the files of 56 part types of this board are used by `rotation_check.py`. Nothing was downloaded in this run |
| `rotation_notes.md` | notes section of the rotation table |

## Why scripts of our own

- **BOM / CPL:** kicad-jlcpcb-tools is a wxPython dialog. `make_bom_cpl.py` runs its `Fabrication` class unchanged
  (BOM grouping, positions, rotation and offset corrections, DNP handling); only the window and the parts table are replaced.
- **Gerbers:** `kicad-cli` with JLCPCB's settings (Protel extensions, no X2, mask subtracted from silkscreen, Excellon
  metric, PTH and NPTH separate, slots as routed holes, drill / place origin as the plugin uses it).
- **Rotation check:** nothing in the tools compares a CPL with JLCPCB's library footprints without querying EasyEDA's
  interface (the plugin's new `jlcfootprint` module does, but needs those answers); `rotation_check.py` works on the cached drawings.
- **Stock and cost:** the parts database is the plugin's; the lookup around it and the fee arithmetic are ours.

## Left over from the premium design (not used, to be deleted by the user)

`fetch_ee_footprints.py` and `ee_from_repo.py` (they query EasyEDA's interface, which this run does not use) and the
`ee_footprints/*.json` files of parts that are no longer on the board. They could not be removed in this run
(the run's safety check refused the removal command); they have no effect on the package.
