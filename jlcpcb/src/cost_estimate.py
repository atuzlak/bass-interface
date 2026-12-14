#!/usr/bin/env python3
"""bass-(inter)face · prototype v1 (cost-first revision) — cost of the JLCPCB / LCSC order, 5 units.

Own script (project arithmetic; same structure as support/cost_estimate.py of the architecture phase).
Inputs: src/stock_summary.json (part totals from the kicad-jlcpcb-tools parts database), JLCPCB's
published Economic PCBA fees (help page "PCB Assembly Cost", last updated 2026-10-22, read 2026-11-23),
and estimates (E) for what only the quote page shows: bare board price, shipping, clearance.
The box, the panel PCBs, knobs, screws and feet are costed by the enclosure phase
(enclosure/order/cost_estimate.md); the planning values of the architecture phase stand in for them
here only to show a per-unit total.
Usage: .venv/bin/python jlcpcb/src/cost_estimate.py
"""
import json
from pathlib import Path

SRC = Path(__file__).resolve().parent
S = json.load(open(SRC / "stock_summary.json"))
UNITS = 5
USD_CHF = 0.84      # E, as in support/cost_estimate.py
VAT = 0.081
JOINTS = 946        # SMD pads of the 358 placed parts (counted on the board; USB-C shell legs included)
THT_JOINTS = 97     # plated pins of the 19 through-hole parts of the main board
FEE = dict(setup=8.18, stencil=1.53, extended=3.07, joint=0.0016, confirm=0.45,
           manual_joint=0.0164, hand_labour=3.58)


def jlc(pcb=15.0, ship=25.0, ext=None, extra=0.0, enclosure_in_parcel=21.5):
    ext = S["extended"]["types"] if ext is None else ext
    fees = FEE["setup"] + FEE["stencil"] + ext * FEE["extended"] + JOINTS * UNITS * FEE["joint"] + FEE["confirm"]
    smd = S["smd_parts_usd_5_boards_incl_attrition"]
    loose = S["loose_usd_5_units_incl_spares"]
    goods = pcb + fees + smd + loose + extra
    parcel = goods + enclosure_in_parcel + ship                 # value the import VAT is charged on
    vat_all = parcel * USD_CHF * VAT
    clear_all = 16.0 + 0.03 * parcel * USD_CHF
    share = (goods + ship) / parcel                             # this phase's share of VAT and clearance
    return dict(pcb=pcb, fees=fees, smd=smd, loose=loose, extra=extra, ship=ship, goods=goods,
                vat=vat_all * share, clear=clear_all * share, vat_all=vat_all, clear_all=clear_all,
                total_chf=(goods + ship) * USD_CHF + (vat_all + clear_all) * share,
                parcel_total_chf=parcel * USD_CHF + vat_all + clear_all)


def line(name, usd, chf=None):
    chf = usd * USD_CHF if chf is None else chf
    u = f"{usd:8.2f}" if usd is not None else " " * 8
    print(f"{name:76s} {u} USD {chf:8.2f} CHF {chf / UNITS:6.2f} CHF/unit")


def main():
    n = jlc()
    ext = S["extended"]["types"]
    line("Main PCB, 5 pcs, 4 layers, 100 x 100 mm, 1.6 mm, lead-free HASL (E, 7-30)", n["pcb"])
    line(f"Economic PCBA fees: setup 8.18, stencil 1.53, {ext} x 3.07 Extended, {JOINTS * UNITS} joints, confirm 0.45", n["fees"])
    line(f"SMD parts, 5 boards incl. attrition and minimum quantities ({S['bom_lines']} lines)", n["smd"])
    line(f"Loose parts from LCSC, hand-soldered, incl. spares ({S['loose_lines']} lines) (E)", n["loose"])
    line("Shipping of the combined JLCPCB + LCSC parcel to Switzerland (E, 15-35)", n["ship"])
    line("Swiss import VAT 8.1 %, share of this phase's goods", None, n["vat"])
    line("Clearance fee (CHF 16 + 3 %), share of this phase's goods (E)", None, n["clear"])
    print(f"JLCPCB phase total: {n['total_chf']:.2f} CHF = {n['total_chf'] / UNITS:.2f} CHF per unit")
    box = (2.9757 * 5 + 15.0) * USD_CHF
    rest = 21.5 * USD_CHF + (n["vat_all"] - n["vat"]) + (n["clear_all"] - n["clear"]) + box
    print(f"enclosure-phase planning values (panels 12, knobs 7.5, feet 2 USD in the same parcel; box 14.88 + 15 USD shipping): {rest:.2f} CHF = {rest / UNITS:.2f} CHF per unit")
    tot = n["total_chf"] + rest
    print(f"FINISHED UNIT, planning total: {tot:.2f} CHF = {tot / UNITS:.2f} CHF per unit")
    print()
    for name, kw in [
        ("27R resistor not Preferred Extended (+1 feeder fee)", dict(ext=ext + 1)),
        ("ENIG instead of lead-free HASL (E, +18 USD)", dict(pcb=33.0)),
        ("NJM4556AD from a franchised distributor instead of LCSC (E: 6 x 1.5 USD + 9 USD shipping, minus LCSC line)", dict(extra=6 * 1.5 + 9 - 2.86)),
        ("all loose-part prices +30 %", dict(extra=0.3 * S["loose_usd_5_units_incl_spares"])),
        ("PCB 30 USD, shipping 35 USD (top of both ranges)", dict(pcb=30.0, ship=35.0)),
        ("worst case: PCB 30, shipping 35, loose parts +30 %, 15 Extended types", dict(pcb=30.0, ship=35.0, ext=15, extra=0.3 * S["loose_usd_5_units_incl_spares"])),
        ("best case: PCB 7, shipping 15", dict(pcb=7.0, ship=15.0)),
    ]:
        v = jlc(**kw)
        print(f"{name:108s} {v['total_chf'] / UNITS:6.2f} CHF/unit  ({(v['total_chf'] - n['total_chf']) / UNITS:+.2f})")
    print()
    # through-hole parts assembled by JLCPCB instead of by hand (main board only: 11 part types, 19 parts)
    tht_types = 11
    tht = tht_types * FEE["extended"] + FEE["hand_labour"] + THT_JOINTS * UNITS * FEE["manual_joint"]
    print(f"JLCPCB through-hole assembly instead of hand soldering: {tht_types} more Extended types x 3.07 + labour 3.58 + "
          f"{THT_JOINTS * UNITS} joints x 0.0164 = {tht:.2f} USD = {tht * USD_CHF / UNITS:.2f} CHF per unit more, "
          f"and {ext + tht_types} Extended types (limit 15)")
    one_saved = FEE["extended"] * USD_CHF * (1 + VAT + 0.03) / UNITS
    print(f"one Extended type less saves {one_saved:.2f} CHF per unit")


if __name__ == "__main__":
    main()
