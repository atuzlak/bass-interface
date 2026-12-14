#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 (cost-first revision) - USB power budget and headphone-amplifier dissipation.

Own script: project-specific arithmetic, no existing tool does it.
Reproduces the tables in docs/04_schematic_notes.md sections 6 and 9 (schematic phase, 2026-11-20; the architecture
version of this script used an assumed 2.8 V output dropout and the architecture's load list).
Usage: .venv/bin/python support/power_budget.py

Headphone stage model: NJM4556AD (DIP-8) fed from the raw rails through R_SUPPLY per rail with a local
reservoir capacitor. The resistors bound the power that can enter the stage whatever the load does:
at most V^2 / (4 R) per rail.
"""
import math

V_RAW_P, V_RAW_N = 9.03, 8.6           # boost output / diode-capacitor inverter under load (magnitude)
R_SUPPLY = 100.0                       # ohm per rail in front of the headphone amplifier
R_HP_OUT = 5.0                         # ohm, headphone amplifier series resistor
R_LINE = 680.0                         # ohm, line build-out; the closed line mute puts it across each volume follower
G_HIGH, G_LOW = 1.261, 1.261 * 2.2 / 9.0    # amplifier gain (+2.0 dB) and with the 6.8k / 2.2k divider (-10.2 dB)
V_FS = 2.1                             # V RMS on the volume followers at digital full scale, Volume fully up
DROP0, DROP_R = 1.1, 25.0              # V, ohm: NJM4556A output headroom = 1.1 V + 25 ohm x I (datasheet: <= 2.1 V at 40 mA sink, O2)
I_HP_PEAK = 0.060                      # A, largest peak current counted as clean (typical limit 73 mA, 4 V headroom there)
DROPOUT_CLIP = 1.5                     # V left when it is driven hard into clipping (pessimistic for dissipation)
IQ_HP = (0.009, 0.012)                 # A per rail, typical / maximum
PD_DIP8_25C = 0.700                    # W, NJM4556AD absolute maximum at 25 C
T_BOX = 50.0                           # C assumed inside the closed box (35 C room + 15 K)
PD_DERATED = PD_DIP8_25C * (125.0 - T_BOX) / 100.0   # linear derating to 125 C junction

# (name, typ mA, max mA, on +rail, on -rail) - everything on the filtered rails except the headphone amplifier
RAIL_LOADS = [
    ("OPA1679 quad U101 (buffer, gain, meter rectifier x2)", 8.0, 10.0, True, True),
    ("OPA1679 quad U301 (mix L/R, volume L/R)",  8.0, 10.0, True, True),
    ("TL072 U201 (meter peak hold, buffer)",     2.8,  5.0, True, True),
    ("CJ78L05 quiescent (fed from the raw rail)", 3.0,  6.0, True, False),
    ("2 x PCM1808 VCC (5 V analog)",            17.2, 22.0, True, False),
    ("ADC clamp divider + meter ladder on +5VA", 0.7,  0.8, True, False),
    ("mute bias, hold-up, dividers",             0.5,  1.0, True, True),
    ("mute source-node bias 4 x 100 kohm",       0.3,  0.3, False, True),
]
V33_LOADS = [("RP2040, 61.44 MHz, USB active", 25.0, 40.0), ("QSPI flash", 1.0, 5.0),
             ("PCM5102A (DVDD+AVDD+CPVDD)", 25.0, 32.0), ("2 x PCM1808 VDD", 12.0, 16.0)]
V5_LOADS = [("5 x LM393 (meter, supervisor)", 2.5, 5.0), ("LEDs (connected + meter; worst case all six at 1.5 mA)", 5.0, 9.0),
            ("CJ431 reference, dividers, pull-ups", 2.5, 3.0)]
SIGNAL_MA = 2.6   # mA per rail (R-M11), average at full level: gain-stage feedback leg 1.5 (0 dB gain), buffer 0.7, dividers, pots 0.4
CORNERS = ((1, "typ", 5.0, 0.82), (2, "worst", 4.5, 0.78))


def headroom(i):
    return DROP0 + DROP_R * i


def hp_sine(vrms, rl, iq):
    """clean sine, both channels: returns rail current, amplifier rail voltages, amp dissipation, clean?"""
    vpk = vrms * math.sqrt(2)
    ipk = vpk / (rl + R_HP_OUT)
    i = iq + 2 * ipk / math.pi
    vp, vn = V_RAW_P - R_SUPPLY * i, V_RAW_N - R_SUPPLY * i
    p_amp = (vp + vn) * i - 2 * vrms ** 2 / (rl + R_HP_OUT)
    return i, vp, vn, p_amp, min(vp, vn) >= vpk + headroom(ipk)


def hp_max_clean(rl, iq):
    """largest clean continuous sine (V RMS at the amplifier output), both channels driven"""
    rt = rl + R_HP_OUT
    vpk = (V_RAW_N - R_SUPPLY * iq - DROP0) / (1 + DROP_R / rt + R_SUPPLY * 2 / (math.pi * rt))
    vpk = min(vpk, I_HP_PEAK * rt)
    return vpk / math.sqrt(2)


def hp_clipped(loads, iq):
    """hard clipping (square wave) into the given total resistances per channel; a short is R_HP_OUT alone"""
    stage = load = 0.0
    cur = []
    for v_raw in (V_RAW_P, V_RAW_N):
        g = sum(0.5 / r for r in loads)
        v = max((v_raw - R_SUPPLY * iq + R_SUPPLY * g * DROPOUT_CLIP) / (1 + R_SUPPLY * g), DROPOUT_CLIP)
        i = iq + g * (v - DROPOUT_CLIP)
        stage += v * i
        load += sum(0.5 * (v - DROPOUT_CLIP) ** 2 / r for r in loads)
        cur.append(i)
    return cur, stage - load


R_PATH = (0.175, 0.26)   # two polyfuses in parallel: 0.075 typ / 0.145 max (R1max 0.29 each), bead 0.05 (since the pcb phase two in parallel, 0.025: not taken off, the figure stays on the safe side), Q701 0.05 / 0.065


def system_ma(col, vbus, eff, hp_rail_a, line_vrms=0.0):
    """total current at the USB connector; hp_rail_a = (I+ , I-) drawn by the headphone stage from the raw rails.
    vbus is the voltage AT THE CONNECTOR; the converter works from the +5V node behind R_PATH (review B-1)."""
    i_p = sum(l[col] for l in RAIL_LOADS if l[3]) / 1000.0 + hp_rail_a[0]
    i_n = sum(l[col] for l in RAIL_LOADS if l[4]) / 1000.0 + hp_rail_a[1]
    if line_vrms:
        extra = 2 * line_vrms * math.sqrt(2) / (math.pi * R_LINE) + SIGNAL_MA / 1000.0 * line_vrms / V_FS
        i_p += extra
        i_n += extra
    p_boost = (i_p * V_RAW_P + i_n * V_RAW_N) / eff
    direct = (sum(l[col] for l in V33_LOADS) + sum(l[col] for l in V5_LOADS)) / 1000.0
    r = R_PATH[col - 1]
    i = direct + p_boost / vbus
    for _ in range(30):
        i = direct + p_boost / (vbus - r * i)
    return i * 1000.0


def node_v(col, vbus, i_ma):
    return vbus - R_PATH[col - 1] * i_ma / 1000.0


# (label, amplifier V RMS asked for, load ohm, follower V RMS)
CASES = (
    ("LOW, 32 ohm, digital full scale (0.647 V)", V_FS * G_LOW, 32, V_FS),
    ("LOW, 16 ohm, digital full scale (0.647 V)", V_FS * G_LOW, 16, V_FS),
    ("LOW, 80 ohm, digital full scale (0.647 V)", V_FS * G_LOW, 80, V_FS),
    ("HIGH, 300 ohm, digital full scale (2.648 V)", V_FS * G_HIGH, 300, V_FS),
    ("HIGH, 150 ohm, digital full scale (2.648 V)", V_FS * G_HIGH, 150, V_FS),
    ("HIGH, 80 ohm, digital full scale (2.648 V)", V_FS * G_HIGH, 80, V_FS),
    ("HIGH, 32 ohm, digital full scale (2.648 V)", V_FS * G_HIGH, 32, V_FS),
)
FAULTS = (
    ("both outputs shorted to ground", [R_HP_OUT, R_HP_OUT]),
    ("mono TS plug: ring shorted, tip into 32 ohm", [R_HP_OUT, 32 + R_HP_OUT]),
    ("32 ohm, both channels, hard clipping", [32 + R_HP_OUT] * 2),
    ("16 ohm, both channels, hard clipping", [16 + R_HP_OUT] * 2),
    ("80 ohm, both channels, hard clipping", [80 + R_HP_OUT] * 2),
    ("150 ohm, both channels, hard clipping", [150 + R_HP_OUT] * 2),
    ("300 ohm, both channels, hard clipping", [300 + R_HP_OUT] * 2),
)


def main():
    bound = V_RAW_P ** 2 / (4 * R_SUPPLY) + V_RAW_N ** 2 / (4 * R_SUPPLY)
    print(f"headphone stage: NJM4556AD DIP-8, {PD_DIP8_25C*1000:.0f} mW at 25 C, derated to {T_BOX:.0f} C: "
          f"{PD_DERATED*1000:.0f} mW; {R_SUPPLY:.0f} ohm per rail: power into the stage can never exceed "
          f"{bound*1000:.0f} mW ({bound/PD_DERATED*100:.0f} % of the derated rating)")
    print("idle:")
    for (col, name, vbus, eff), iq in zip(CORNERS, IQ_HP):
        tot = system_ma(col, vbus, eff, (iq, iq))
        v = V_RAW_N - R_SUPPLY * iq
        print(f"  {name:6s}: {tot:.0f} mA ({tot*vbus/1000:.2f} W); amplifier rails +{V_RAW_P-R_SUPPLY*iq:.1f}/-{v:.1f} V, "
              f"dissipation {(V_RAW_P+V_RAW_N-2*R_SUPPLY*iq)*iq*1000:.0f} mW")
    t = [system_ma(c, v, e, (iq, iq), V_FS) for (c, _, v, e), iq in zip(CORNERS, IQ_HP)]
    print(f"  line mute closed, no headphone load: typ {t[0]:.0f} mA, worst {t[1]:.0f} mA")
    print("largest clean continuous sine, both channels (V RMS at the load, mW per channel), Iq typ / max:")
    for rl in (16, 32, 80, 150, 250, 300, 600):
        o = []
        for iq in IQ_HP:
            va = hp_max_clean(rl, iq)
            vl = va * rl / (rl + R_HP_OUT)
            o.append(f"{vl:.2f} V {vl*vl/rl*1000:.0f} mW")
        print(f"  {rl:4d} ohm: {o[0]:>18s} / {o[1]:>18s}")
    print("continuous sine, both channels, line mute closed:")
    print(f"  {'case':46s} {'typ mA':>7s} {'worst mA':>9s} {'amp mW typ/max':>15s}  clean?")
    for label, hv, hr, lv in CASES:
        row, pa, ok = [], [], []
        for (c, _, v, e), iq in zip(CORNERS, IQ_HP):
            va = min(hv, hp_max_clean(hr, iq))                # beyond this the stage clips; current does not rise further in this model
            i, vp, vn, p, clean = hp_sine(va, hr, iq)
            row.append(system_ma(c, v, e, (i, i), lv)); pa.append(p * 1000); ok.append(hv <= hp_max_clean(hr, iq) + 1e-9)
        note = "yes" if all(ok) else ("at the limit" if ok[0] else f"clips above {hp_max_clean(hr, IQ_HP[0]):.2f} V")
        print(f"  {label:46s} {row[0]:7.0f} {row[1]:9.0f} {pa[0]:7.0f}/{pa[1]:.0f}      {note}")
    print("music (crest factor >= 12 dB), peaks of 55 mA into 32 ohm:")
    row = []
    for (c, _, v, e), iq in zip(CORNERS, IQ_HP):
        i, vp, vn, p, clean = hp_sine(0.055 * 37 / math.sqrt(2) / 4, 32, iq)
        row.append((system_ma(c, v, e, (i, i), V_FS / 4), p * 1000))
    print(f"  typ {row[0][0]:.0f} mA, worst {row[1][0]:.0f} mA, amplifier {row[0][1]:.0f}/{row[1][1]:.0f} mW")
    print("faults and overdrive (hard clipping, source does not sag), line mute closed:")
    for label, loads in FAULTS:
        row, pa = [], []
        for (c, _, v, e), iq in zip(CORNERS, IQ_HP):
            cur, p = hp_clipped(loads, iq)
            row.append(system_ma(c, v, e, cur, V_FS)); pa.append(p * 1000)
        print(f"  {label:46s} {row[0]:7.0f} {row[1]:9.0f} {pa[0]:7.0f}/{pa[1]:.0f}  "
              f"({max(pa)/PD_DERATED/10:.0f} % of {PD_DERATED*1000:.0f} mW)")


def path():
    print("VBUS path (review B-1): connector -> 2 polyfuses || -> beads FB701 || FB704 -> Q701 -> +5V node (resistance still counted with ONE bead: 25 mohm pessimistic)")
    print(f"  resistance {R_PATH[0]*1000:.0f} mohm typical, {R_PATH[1]*1000:.0f} mohm worst case")
    for label, i in (("worst-case idle", 0.0), ("worst-case envelope edge 500 mA", 500.0), ("shorted outputs, worst case", -1.0)):
        if i == 0.0:
            i = system_ma(2, 4.5, 0.78, (IQ_HP[1], IQ_HP[1]))
        if i < 0:
            i = system_ma(2, 4.5, 0.78, hp_clipped([R_HP_OUT, R_HP_OUT], IQ_HP[1])[0], V_FS)
        v = node_v(2, 4.5, i)
        print(f"  {label:34s} {i:4.0f} mA: +5V node {v:.2f} V at 4.5 V connector voltage "
              f"(start threshold 4.14 V +/- 0.09 V: margin to its upper tolerance {v - 4.23:+.2f} V; mute threshold 3.89 V)")


def regulators():
    print("regulators (O6):")
    i33 = (40 + 5 + 16, 25 + 1 + 12)
    i33a = (32, 25)
    for name, (imax, ityp), drop in (("XC6206 +3V3 (RP2040, flash, ADC logic)", i33, 0.0), ("XC6206 +3V3A (PCM5102A)", i33a, 4.4)):
        p = (5.25 - 3.3 - drop * imax / 1000) * imax
        print(f"  {name:42s} {ityp} / {imax} mA, worst-case dissipation {p:.0f} mW of 250 mW (SOT-23, 25 C) / 187 mW (50 C)")
    for name, i in (("typ", 24.2), ("max", 32.3)):
        vin = V_RAW_P - 33 * i / 1000
        print(f"  CJ78L05 {name}: input {vin:.2f} V, {i:.1f} mA, dissipation {(vin - 5) * i:.0f} mW (SOT-89: 500 mW)")


if __name__ == "__main__":
    main()
    path()
    regulators()
