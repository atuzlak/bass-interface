# Pre-order stock check, order round 1 (prototype v1)

Date: **2026-11-26** · scope: order round 1 (`orders/round1/README.md`: main PCB only, PCB qty 5, PCBA qty 2, through-hole parts for 1 unit + spares, both Alps pot types for 5 units).
Nothing was ordered, nothing logged in. This file is a check, not a quote: the JLCPCB quote and the LCSC cart are binding.

## Data sources

| Source | Timestamp | Used for |
|---|---|---|
| kicad-jlcpcb-tools parts database, **re-downloaded today** as `jlcpcb/src/README.md` step 0 (12 chunks from `bouni.github.io/kicad-jlcpcb-tools/`, download 2026-11-26 17:44–17:46 UTC) | DB build **2026-11-26 16:03 UTC**, 7 175 718 parts | `jlcpcb/src/stock_check.py` → `jlcpcb/stock_check.csv`, `jlcpcb/loose_parts.csv`, `jlcpcb/src/stock_summary.json` (regenerated, `checked_at` = 2026-11-26) |
| JLCPCB public part-detail endpoint (`cart.jlcpcb.com/.../getComponentDetail`, no login), all 93 LCSC numbers | **2026-11-26 17:47:53 – 17:48:53 UTC** | live cross-check: library type, assembly-library stock, attrition (`lossNumber`) and minimum (`leastNumber`), part status |
| LCSC public product endpoint (`wmsc.lcsc.com/.../product/detail`, no login), the 17 loose-part numbers | same minute | LCSC warehouse stock, minimum order quantity and price ladder of the parts bought loose |

Raw live answers (trimmed to the fields used): `jlcpcb/src/preorder_live_2026-11-26.json`.
The previous database (build 2026-11-22 14:29 UTC) is kept in `out/jlcpcb_partsdb_2026-11-22/` (not in git) for this comparison; the previous `stock_check.csv` / `loose_parts.csv` are the versions in git HEAD.

## 1. BOM / CPL consistency (`jlcpcb/bom.csv`, `jlcpcb/cpl.csv`)

| Check | Result |
|---|---|
| CPL rows (placed refs) | **358** |
| BOM lines | **76** |
| BOM lines without LCSC number | 0 |
| Duplicate LCSC numbers across BOM lines | 0 |
| Designators in BOM (sum of all lines) | 358, all unique |
| Designators in CPL | 358, all unique |
| In CPL but not in BOM / in BOM but not in CPL | none / none |
| DNP footprints on the board (X601, R629, R633) in CPL | none (also none of the 53 refs of `src/excluded_parts.csv`) |
| CPL layer | 358 × `top` |

Result: **consistent**, no mismatch.

## 2. Counts

| | Count |
|---|---|
| BOM lines (SMD types JLCPCB assembles) | 76 |
| Basic | 65 |
| **Extended** (as `stock_check.csv` `library_type`) | **10** (≤ 15, CLAUDE.md) |
| Preferred Extended | 1 (C25190, 27 Ω 0603) |
| Extended incl. C25190, worst case | 11 (≤ 15) |
| Loose parts (`loose_parts.csv`) | 17 lines; 11 of them in `lcsc_round1.csv` |
| Parts out of stock / not found / not orderable | 0 |

Note on C25190: neither the database nor JLCPCB's live part-detail answer carries a "Preferred Extended" flag (live: `componentLibraryType = expand`). The flag still comes only from the library snapshot of 2026-11-18 (`docs/02_parts_availability.csv`), as before. The quote decides; if it is charged as Extended: + USD 3.07 (already stated in `orders/round1/README.md`).

## 3. Flags

Criteria: stock < 2 × round-1 need (SMD: qty per board × 2 + attrition, at least JLCPCB's minimum; THT: `qty_round1` of `lcsc_round1.csv`); Basic ↔ Extended change against the previous `stock_check.csv`; out of stock / discontinued; minimum order quantity above the planned quantity; price change > 10 %.

| LCSC | Part | Where | Round-1 need | Stock 2026-11-22 (DB) | Stock today (DB / live) | Flag | Action |
|---|---|---|---:|---:|---:|---|---|
| C309280 | PJ-611C | LCSC loose | 2 | 1 524 | 1 492 / LCSC 1 120 | **LCSC minimum order 5** | cart forces 5 (+ USD 1.18); keep the extras as spares |
| C393937 | SK12D07VG4 | LCSC loose | 6 | 98 124 | 95 613 / LCSC 92 700 | **LCSC minimum order 20** | cart forces 20 (+ USD 0.45) |
| C2838125 | NJM4556AD | LCSC loose | 2 | 172 | 172 / **LCSC 74** | thin (already on the must-check list); LCSC's own stock is lower than the JLCPCB library figure | 74 ≥ 37 × need: OK for round 1 and for the remaining 4 units; plan B unchanged |
| C368502 | NMJ6HCD2 | LCSC loose | 2 | 405 | 369 / LCSC 369 | thin (already listed); price at qty 2 is USD 3.30 (1–9 tier), not the 2.83 of the 10-piece tier the estimate used | none |
| C470474 | RK09L12B0A31 (Alps) | LCSC loose | 10 | 1 089 | 1 086 / LCSC 1 056 | **discontinued by Alps** (unchanged, `order_settings.md` §9); still listed and orderable | buy all 10 now, as planned |
| C470470 | RK09L1220A1B (Alps) | LCSC loose | 5 | 1 111 | 1 111 / LCSC 1 074 | **discontinued by Alps** (unchanged); price fell 1.792 → 1.373 USD (DB) / 1.388 (LCSC) | buy all 5 now, as planned |
| C14663, C81598, C17901, C545214 | 100n 0603, 1N4148W, 100R 1206, 0.75 A fuse | SMD | – | – | – | live attrition higher than the estimate table of `stock_check.py` (15/14/10/4 instead of 10/10/4/2 pieces) | cost effect < USD 0.10; no action |

Not flagged:
- **Stock < 2 × round-1 need:** none. Lowest SMD margin: OPA1679IDR (C2878631), live stock 2 279 for a need of 4 (285 × the doubled need). Lowest loose margin: NJM4556AD, 74 for a need of 2.
- **Basic ↔ Extended changes:** none. All 76 lines keep their library type (database 2026-11-22 vs 2026-11-26, and live JLCPCB answer agrees: 65 `base`, 11 `expand`).
- **Out of stock / not orderable:** none (live: `componentStatus = yes`, `isBuyComponent = 1` for all 93 numbers). LCSC's product answer carries no lifecycle field, so "discontinued" is known only for the two Alps pots (manufacturer information recorded earlier).
- **Price changes > 10 %** (database 2026-11-22 → 2026-11-26, unit price at the 5-board quantity): C470470 1.792 → 1.373 USD (−23 %, the only one worth more than USD 0.20 per order); C15849 1 µF 0603 0.009 → 0.014, C1779 4.7 µF 0805 0.034 → 0.022, C23630 2.2 µF 0603 0.010 → 0.008, C25819 47 kΩ 0.005 → 0.004, C23178 470 kΩ 0.003 → 0.002 (each below USD 0.25 per order). All other changes ≤ 0.003 USD per piece.

## 4. Cost effect (round 1)

Same model as `orders/round1/README.md` (fees, VAT, clearance and shipping unchanged; Extended count unchanged, so the PCBA fees stay USD 43.89).

| Basis | SMD parts, 2 boards | LCSC loose parts (`lcsc_round1.csv`) | Goods USD | Total ≈ CHF |
|---|---:|---:|---:|---:|
| `orders/round1/README.md` (DB 2026-11-22) | 31.96 | 35.09 | 125.94 | 156.9 |
| DB 2026-11-26, same method | 31.73 | 33.02 | 123.64 | 154.7 |
| Live 2026-11-26 (JLCPCB attrition / minimums, LCSC price ladder at the real quantity incl. the two LCSC minimums above) | 30.55 | 35.88 | 125.32 | 156.3 |

The change is between −0.6 and −2.2 CHF (≤ 1.4 %). It is **not material**: the cost table of `orders/round1/README.md` was **not** changed. `jlcpcb/cost_estimate.md` (5-board estimate) still names the database build of 2026-11-22; its numbers move by less than USD 1 and were not regenerated either.

## 5. Gate

`.venv/bin/python scripts/phase.py check jlcpcb` after regenerating: **15 / 15 checks passed** (10 Extended types).

## Verdict

**Ready to order from the parts side.** BOM and CPL are consistent (76 lines, 358 placements, all top, no DNP); every part is in stock with at least 37 × the round-1 need; no library-type change; 10 Extended types (11 if C25190 is charged as Extended), under the limit of 15. In the LCSC cart, expect the minimum quantities of PJ-611C (5) and SK12D07VG4 (20). The Alps pots are discontinued but stocked; buy them in this order, as planned. Re-check on the order day if it falls later than 2026-11-27 (stock data are from 2026-11-26 16:03 UTC, DB, and 17:48 UTC, live).
