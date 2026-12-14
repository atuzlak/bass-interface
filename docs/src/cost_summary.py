#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - cost of 5 finished units (SPEC Cost, deliverable 6).

Adds up jlcpcb/cost_estimate.md (JLCPCB / LCSC order, after C-J14) and enclosure/order/cost_estimate.md (attempt 2),
recomputes the VAT and clearance of the one shared JLCPCB + LCSC parcel from the goods that are really in it, and adds
the VAT on the carrier's clearance fee (jlcpcb review m5a).  Writes docs/cost_summary.json.
Run: .venv/bin/python docs/src/cost_summary.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USD = 0.84            # CHF per USD (architecture A33, used by both phase estimates)
VAT = 0.081           # Swiss import VAT
CLR_FIX, CLR_PCT = 16.0, 0.03   # carrier clearance fee CHF 16 + 3 % of the value (estimate, A44)
N = 5

# --- JLCPCB / LCSC order (jlcpcb/cost_estimate.md section 1), USD for 5 units --------------------------------
j_usd = {"main_pcb": 15.00, "pcba_fees": 48.43, "smd_parts": 62.97, "loose_parts": 90.01, "shipping": 25.00}
# --- enclosure items that travel in the same parcel (enclosure/order/cost_estimate.md items 3-5), USD ---------
e_parcel_usd = {"panel_front": 7.50, "panel_rear": 7.50, "lcsc_fasteners": 1.00}

parcel_chf = round((sum(j_usd.values()) + sum(e_parcel_usd.values())) * USD, 2)
parcel_vat = round(parcel_chf * VAT, 2)
parcel_clr = round(CLR_FIX + CLR_PCT * parcel_chf, 2)
parcel_vat_on_clr = round(parcel_clr * VAT, 2)

items = {
    # JLCPCB / LCSC order
    "main_pcb_5pcs_4layer (E)": round(j_usd["main_pcb"] * USD, 2),
    "economic_pcba_fees_10_extended (FEE)": round(j_usd["pcba_fees"] * USD, 2),
    "smd_parts_assembled (DB)": round(j_usd["smd_parts"] * USD, 2),
    "loose_through_hole_and_panel_parts_lcsc (E)": round(j_usd["loose_parts"] * USD, 2),
    "front_panel_pcb_5pcs (E)": round(e_parcel_usd["panel_front"] * USD, 2),
    "rear_panel_pcb_5pcs (E)": round(e_parcel_usd["panel_rear"] * USD, 2),
    "panel_and_xlr_screws_nuts_lcsc (L/E)": round(e_parcel_usd["lcsc_fasteners"] * USD, 2),
    "shipping_jlcpcb_lcsc_parcel (E)": round(j_usd["shipping"] * USD, 2),
    "swiss_vat_jlcpcb_lcsc_parcel": parcel_vat,
    "clearance_fee_jlcpcb_lcsc_parcel (E)": parcel_clr,
    "vat_on_clearance_fee": parcel_vat_on_clr,
    # box parcel (JLCMC)
    "box_jlcmc_br9210_5pcs (R)": 12.50,
    "shipping_jlcmc_parcel (E)": 12.60,
    # RS Switzerland
    "knobs_gain_mix_sifam_299-4907_10pcs (E)": 7.20,
    "knob_volume_rs_467-6027_5pcs (E)": 4.00,
    "rs_delivery (E)": 9.00,
    "vat_on_rs_order": 1.64,
    # DIY store
    "rubber_feet_pack (E)": 4.50,
    "polyimide_tape_roll (E)": 3.00,
}
total = round(sum(items.values()), 2)
per_unit = round(total / N, 2)

# cross-check against the two phase documents
jlc_doc, enc_doc = 239.98, 70.69
booked_parcel_tax = 16.43 + 20.78 + 2.81      # VAT + clearance shares in the two documents
print("parcel goods+shipping CHF", parcel_chf, "VAT", parcel_vat, "clearance", parcel_clr, "VAT on clearance", parcel_vat_on_clr)
print("parcel VAT+clearance booked in the phase documents", round(booked_parcel_tax, 2),
      "recomputed", round(parcel_vat + parcel_clr, 2), "difference", round(parcel_vat + parcel_clr - booked_parcel_tax, 2))
print("documents", jlc_doc + enc_doc, "->", round((jlc_doc + enc_doc) / N, 2), "per unit")
print("this summary", total, "->", per_unit, "per unit")


def landed(usd):                       # cost of an extra USD amount in the shared parcel, incl. VAT, clearance %, VAT on it
    chf = usd * USD
    return chf * (1 + VAT) + CLR_PCT * chf * (1 + VAT)


cases = {
    "11 Extended types (C25190 charged)": landed(3.07) / N,
    "ENIG instead of lead-free HASL (+USD 18)": landed(18) / N,
    "J701 shell legs billed as hand soldering (+USD 3.9)": landed(3.9) / N,
}
for k, v in cases.items():
    print("case %-55s %+.2f per unit -> %.2f" % (k, v, per_unit + v))

out = {"units": N, "total_chf": total, "per_unit_chf": per_unit, "items": items}
(ROOT / "docs/cost_summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print("written docs/cost_summary.json")
