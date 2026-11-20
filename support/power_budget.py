#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - power budget, typical and worst case.

Reproduces the numbers of docs/02_architecture.md section 8.3 so that later
phases can re-run them when a part or a rail changes. Sources of the figures:
TI datasheets (OPA1678, OPA1692, OPA1622, TLV9304, TPS7A39, TPS2553, PCM1865,
PCM5102A) read on 2026-11-12, updated by the schematic phase (docs/04_schematic_notes.md section 10); RP2040 and LED figures are design allowances.

Run:  .venv/bin/python support/power_budget.py
"""
import math

RAIL = 10.0            # +/- analog rails, V
V_RAW = 11.7           # boost output, V, 0.1 % divider (negative raw rail is about -11.3 V from the switch-node inverter)
RILIM_K = 88.8         # TPS2553 current-limit resistor, kOhm, 1 %: 82k + 6.8k (schematic phase), default USB power
RILIM_HI_K = 43.27     # 88.8k parallel 84.4k (82k + 2.4k): selected when the source advertises 1.5 A or 3 A on CC
HP_IPK_MAX = 0.145     # OPA1622 output current limit, A (the headphone amp runs from the RAW rails since the
                       # schematic phase, review item S4: the TPS7A39 no longer carries headphone current)

# per-rail analog quiescent current, mA: (count, typ, max at 25 degC)
ANALOG = {
    "OPA1678 amplifiers": (8, 2.0, 2.5),
    "OPA1692 amplifiers": (4, 0.65, 0.75),
    "OPA1622 channels": (2, 2.6, 3.3),
    "TLV9304 amplifiers (meter)": (4, 0.15, 0.19),
    "ADC clamp references (2 x CJ431, 4.7k to each rail)": (1, 1.55, 1.6),
    "LDO ground current, feedback and supervisor dividers": (1, 0.5, 0.7),
}
DIGITAL = {            # mA from the 3.3 V LDOs = mA at 5 V: (typ, max)
    "RP2040 (48 MHz, USB active)": (25, 50),
    "flash, pull-ups": (3, 7),
    "PCM1865 (135 mW typ, 145 mW max)": (41, 44),
    "PCM5102A (idle / full-scale)": (19, 35),
}
FIVE_V = {             # mA directly from +5V: (typ, max)
    "LEDs (6 x 1.3 mA max)": (4, 8),
    "6 x LM393": (2.4, 6),
    "references (2 x CJ431 at 2 mA), dividers, pull-ups": (4.5, 6),
}
CASES = {"typical": dict(vbus=5.0, drop=0.03, eff=0.84), "worst": dict(vbus=4.5, drop=0.05, eff=0.78)}


def ios(r_k):
    """TPS2553 datasheet equations (1): min, nom, max in mA, including a 1 % resistor."""
    lo = 25230 / (r_k * 1.01) ** 1.016
    nom = 23950 / r_k ** 0.977
    hi = 22980 / (r_k * 0.99) ** 0.94
    return lo, nom, hi


def hp(p_out_w, load, ipk_ldo=1.0):
    """Continuous sine, both channels in phase, class AB from +/-V_RAW: returns (Ipk mA, Vrms, mW per channel)."""
    v_swing = V_RAW - 0.5 - 1.0                           # OPA1622 on the raw rails: 1 ohm + ferrite drop, 1 V output headroom
    ipk = p_out_w / (4 / math.pi * V_RAW)                 # A
    ipk = min(ipk, v_swing / load, ipk_ldo)
    vrms = ipk * load / math.sqrt(2)
    return ipk * 1e3, vrms, vrms ** 2 / load * 1e3


lo, nom, hi = ios(RILIM_K)
print(f"TPS2553 with RILIM = {RILIM_K} kOhm 1 %: IOS min/nom/max = {lo:.0f} / {nom:.0f} / {hi:.0f} mA")
res = {}
for name, c in CASES.items():
    i = 1 if name == "typical" else 2
    rail_ma = sum(v[0] * v[i] for v in ANALOG.values())
    dig = sum(v[i - 1] for v in DIGITAL.values())
    five = sum(v[i - 1] for v in FIVE_V.values())
    p_out = V_RAW * 2 * rail_ma / 1e3
    vin = c["vbus"] - c["drop"]
    i_ana = p_out / c["eff"] / vin * 1e3
    lim = nom if name == "typical" else lo
    p_spare = (lim - i_ana) / 1e3 * vin * c["eff"]
    res[name] = (rail_ma, p_out, i_ana, dig, five, lim, p_spare)
    print(f"\n[{name}] VBUS {c['vbus']} V, efficiency {c['eff']:.0%}")
    print(f"  analog rails: {rail_ma:.1f} mA per rail -> boost output {p_out:.3f} W -> {i_ana:.0f} mA at the limiter input")
    print(f"  digital {dig} mA, 5 V loads {five:.0f} mA -> idle total {i_ana + dig + five:.0f} mA = {(i_ana + dig + five) * c['vbus'] / 1e3:.2f} W")
    print(f"  limiter threshold used: {lim:.0f} mA -> margin {lim - i_ana:.0f} mA ({(lim - i_ana) / lim:.0%}) = {p_spare:.2f} W for headphones")
    for load in (32, 80, 300):
        ipk, vr, mw = hp(p_spare, load)
        print(f"    {load:3d} Ohm: Ipk {ipk:4.1f} mA, {vr:.2f} V RMS, {mw:5.1f} mW per channel (continuous sine, both channels)")
# ---- source advertises 1.5 A / 3 A (CC voltage above 0.66 V): second limiter threshold
lo2, nom2, hi2 = ios(RILIM_HI_K)
print(f"\nhigh threshold (RILIM_eff = {RILIM_HI_K} kOhm): IOS min/nom/max = {lo2:.0f} / {nom2:.0f} / {hi2:.0f} mA")
for name, c in CASES.items():
    rail_ma, p_out, i_ana, dig, five, lim, _ = res[name]
    lim2 = nom2 if name == "typical" else lo2
    vin = c["vbus"] - c["drop"]
    p_spare = (lim2 - i_ana) / 1e3 * vin * c["eff"]
    ipk_ldo = HP_IPK_MAX
    print(f"  [{name}] margin {lim2 - i_ana:.0f} mA = {p_spare:.2f} W; OPA1622 allows {ipk_ldo * 1e3:.0f} mA peak per channel")
    for load in (32, 80, 300):
        ipk, vr, mw = hp(p_spare, load, ipk_ldo)
        print(f"    {load:3d} Ohm: Ipk {ipk:4.1f} mA, {vr:.2f} V RMS, {mw:5.1f} mW per channel")
print(f"  maximum port current on such a source = {hi2:.0f} + {sum(v[1] for v in DIGITAL.values())} + {sum(v[1] for v in FIVE_V.values()):.0f} mA (source offers >= 1500)")
dig_max = sum(v[1] for v in DIGITAL.values())
five_max = sum(v[1] for v in FIVE_V.values())
print(f"\nmaximum port current = IOS max {hi:.0f} + digital max {dig_max} + 5 V max {five_max:.0f} = {hi + dig_max + five_max:.0f} mA (limit 500)")
