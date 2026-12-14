#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 (cost-first revision) - cost estimate, 5 units (architecture phase; part lines updated by the schematic phase).

Own script: project-specific arithmetic (no existing tool knows the fee structure plus Swiss import).
Prices marked V were read from the JLCPCB parts library on 2026-11-20 (support/jlc_parts.py);
prices marked E are estimates. Reproduces docs/02_architecture.md section 13.
Usage: .venv/bin/python support/cost_estimate.py
"""
UNITS = 5
USD_CHF = 0.84          # mid-market, mid-November 2026 (E)
VAT = 0.081

# (item, qty per unit, USD each, V/E)
# Since the schematic phase (2026-11-20) the part lines are the totals of hardware/bom_schematic.csv
# (hardware/gen/make_bom.py): prices read from the JLCPCB library where a record exists, estimates for the 11 part
# types that were identified from public part pages only (pots, PJ-611C, TL072, inductor, header, through-hole capacitors).
SMD = [
    ("SMD parts, machine-assembled: 76 types, 357 parts (bom_schematic.csv)", 1, 11.72, "V/E"),
]
LOOSE = [
    ("Through-hole parts on the main board: 2 Neutrik jacks, 2 PJ-611C, XLR, 3 pots, NJM4556AD, header, slide switch, 8 capacitors", 1, 13.98, "V/E"),
    ("Front panel parts: 2 toggles, 6 reverse-mount LEDs, socket", 1, 3.42, "V/E"),
    ("DIP-8 socket (optional), wire", 1, 0.15, "E"),
    ("Knobs (3)", 3, 0.50, "E"), ("Rubber feet (4)", 4, 0.10, "E"),
]
EXTENDED_TYPES = 11
SMT_JOINTS = 944         # counted from the schematic BOM
BOX_USD = 2.9757        # V: JLCMC K102-10655-H7-L100, unit price on the public product page, 2026-11-20
BOPLA_CHF = 31.94       # RS Switzerland listing for the Bopla Filotec F 1048-100 set (web search result; VAT assumed not included)


EST_PARTS_USD = 6.74     # per unit: the 11 part types whose price is an estimate (A52); range taken as -30 % ... +100 % (review M-17)


def build(pcb, panels, ship, box_ship, extended, clearance_pct=0.03, clearance_fix=16.0, label="", est_factor=1.0):
    smd = sum(q * p for _, q, p, _ in SMD) * UNITS * 1.10          # 10 % attrition / minimum quantities
    loose = sum(q * p for _, q, p, _ in LOOSE) * UNITS + (est_factor - 1.0) * EST_PARTS_USD * UNITS
    fees = 8.18 + 1.53 + extended * 3.07 + SMT_JOINTS * UNITS * 0.0016
    jlc = pcb + panels + fees + smd + loose
    box = BOX_USD * UNITS
    rows = [
        ("Main PCB, 5 pcs, 4 layers, 100 x 100 mm, lead-free HASL", pcb, "E"),
        ("Front + rear panel PCBs, 5 pcs each, 2 layers, black", panels, "E"),
        (f"Economic PCBA fees (setup, stencil, {extended} Extended types, joints)", fees, "V fees x E counts"),
        ("SMD parts incl. 10 % attrition", smd, "V/E"),
        ("Loose parts (jacks, pots, switches, LEDs, capacitors, knobs, feet)", loose, "V/E"),
        ("Shipping JLCPCB + LCSC combined to Switzerland", ship, "E"),
        ("Boxes, 5 x JLCMC K102-10655-H7-L100 (106*55*100, black)", box, "V"),
        ("Shipping JLCMC to Switzerland", box_ship, "E"),
    ]
    tot_usd = sum(r[1] for r in rows)
    vat = (jlc + ship) * USD_CHF * VAT
    clearance = clearance_fix + clearance_pct * (jlc + ship) * USD_CHF     # Swiss Post tariff for non-neighbouring countries
    box_vat = (box + box_ship) * USD_CHF * VAT
    total = tot_usd * USD_CHF + vat + clearance
    return rows, vat, clearance, box_vat, total, smd, loose, box + box_ship


def main():
    rows, vat, clearance, box_vat, total, smd, loose, boxcost = build(15.0, 12.0, 25.0, 15.0, EXTENDED_TYPES)
    for name, usd, src in rows:
        print(f"{name:68s} {usd:7.2f} USD  {usd*USD_CHF:7.2f} CHF  {usd*USD_CHF/UNITS:6.2f} CHF/unit  [{src}]")
    print(f"{'Swiss import VAT 8.1 % on the JLCPCB/LCSC shipment':68s} {'':11s} {vat:7.2f} CHF  {vat/UNITS:6.2f} CHF/unit")
    print(f"{'Customs clearance fee (CHF 16 + 3 % of the value)':68s} {'':11s} {clearance:7.2f} CHF  {clearance/UNITS:6.2f} CHF/unit  [E]")
    print(f"(VAT on the box shipment would be {box_vat:.2f} CHF: below CHF 5, not levied)")
    print(f"TOTAL {total:.2f} CHF for {UNITS} units = {total/UNITS:.2f} CHF per unit   (goods {sum(r[1] for r in rows):.2f} USD)")
    print(f"per unit: SMD parts {smd/UNITS:.2f} USD, loose parts {loose/UNITS:.2f} USD")
    p2 = build(15.0, 12.0, 25.0, 15.0, EXTENDED_TYPES, est_factor=2.0)
    print(f"with the 11 estimated part prices at twice the estimate, everything else as above: {p2[4]/UNITS:.2f} CHF per unit")
    w = build(30.0, 20.0, 35.0, 25.0, 15, est_factor=2.0)
    print(f"WORST CASE (all estimates at the top of their range, estimated part prices x 2, 15 Extended types): "
          f"{w[4]:.2f} CHF = {w[4]/UNITS:.2f} CHF per unit")
    bopla = BOPLA_CHF * (1 + VAT) + 8.0 / UNITS
    print(f"with the fallback box Bopla Filotec F 1048-100 from a Swiss distributor instead: "
          f"{(total - boxcost*USD_CHF)/UNITS + bopla:.2f} CHF per unit")


if __name__ == "__main__":
    main()
