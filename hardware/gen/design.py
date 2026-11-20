#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - the circuit, as a description (2026-11-12).

Run:  .venv/bin/python hardware/gen/design.py      (writes hardware/*.kicad_sch and hardware/lib/bassface.kicad_sym)
Values are justified in docs/04_schematic_notes.md; the numbers in the block notes are the short form.
"""
from core import B, Design
from kisch import box_symbol

# Board-to-board connection (changed by the PCB phase, 2026-11-18, decision D-081): the right-angle 2 x 12 pin header and
# its 8.5 mm socket cannot be placed (the mated pair needs 25 mm of height in front of the front board, where the pots are).
# J301 (front) and J302 (main) are now two identical 24-pin 1.0 mm FFC connectors (bottom contact), joined by a 50 mm
# "reverse" (type B, contacts on opposite faces) FFC jumper.  Both connectors are placed with pin 1 towards the phones side,
# so pin n of J301 is pin n of J302 (derivation in docs/05_layout_notes.md).
d = Design()
d.power_symbol("+3V3A")
d.dual_pot()
POT2 = "bassface:R_Potentiometer_Dual_x2"
d.clone("Reference_Voltage:TL431DBZ", "bassface:CJ431", {"K": "2", "REF": "1", "A": "3"})
d.add_custom("bassface:TPS2553", box_symbol("TPS2553", [(1, "IN", "power_in"), (3, "EN", "input"), (2, "GND", "power_in")],
                                             [(6, "OUT", "power_out"), (4, "~{FAULT}", "open_collector"), (5, "ILIM", "passive")],
                                             desc="Precision adjustable current-limited power switch, SOT-23-6"))
d.add_custom("bassface:PCM1865", box_symbol("PCM1865", [
    (3, "VINL1/VIN1P", "input"), (1, "VINL2/VIN1M", "input"), (4, "VINR1/VIN2P", "input"), (2, "VINR2/VIN2M", "input"),
    (29, "VINL3/VIN4P", "input"), (30, "VINR3/VIN3P", "input"), (27, "VINL4/VIN4M", "input"), (28, "VINR4/VIN3M", "input"),
    (5, "MICBIAS", "passive"), (6, "VREF", "passive"), (10, "XI", "input"), (9, "XO", "output"), (15, "SCKI", "input"),
    (8, "AVDD", "power_in"), (7, "AGND", "power_in")], [
    (17, "BCK", "bidirectional"), (16, "LRCK", "bidirectional"), (18, "DOUT", "output"), (22, "GPIO0/DOUT2", "bidirectional"),
    (21, "GPIO1/INTA", "bidirectional"), (20, "GPIO2/INTB", "bidirectional"), (19, "GPIO3/INTC", "bidirectional"),
    (23, "SDA", "bidirectional"), (24, "SCL", "input"), (25, "AD", "input"), (26, "MD0", "input"), None,
    (11, "LDO", "passive"), (13, "DVDD", "power_in"), (14, "IOVDD", "power_in"), (12, "DGND", "power_in")],
    desc="4-channel 24-bit audio ADC, 2.1 Vrms inputs, I2C control, TSSOP-30"))

GND, P10, N10, P5, P33, P33A = "GND", "+10V", "-10V", "+5V", "+3V3", "+3V3A"

# =====================================================================================================  1  INPUT
s = d.sheet("input", "Bass input, Hi-Z buffer, gain stage [1,3,14,22]", "main")
b = B(s, "Bass input jack and Hi-Z buffer",
      "Zin = 3 Mohm || 10 Mohm = 2.3 Mohm, || ~120 pF.  HPF 100 nF x 3 Mohm = 0.53 Hz.  10 Mohm gives the jack side of the capacitor a DC path.\n"
      "  Tip-normal contact shorts the input while the jack is empty (pop suppression [14]).\n"
      "220 ohm + two MMBT3904 collector-base diodes (pA leakage) to the rails protect the OPA1678 input; accepts +17 dBu.  Guard the IN_HIZ node with BUF_OUT copper (PCB).")
b.U("Connector_Audio:NMJ6HCD2", "NMJ6HCD2", {"T": "IN_TIP", "TN": GND, "R": GND, "RN": None, "S": GND, "SN": "IN_SN"}, prefix="J")
b.R("10M", "IN_TIP", GND); b.R("220R", "IN_TIP", "IN_A"); b.C("100p", "IN_A", GND); b.C("100n C0G", "IN_A", "IN_HIZ"); b.R("3M", "IN_HIZ", GND)
b.CBD("IN_HIZ", P10); b.CBD(N10, "IN_HIZ")
u1 = b.dual("OPA1678", ("IN_HIZ", "BUF_OUT", "BUF_OUT"), ("PAD_OUT", "GAIN_INV", "BASS"), P10, N10)
b.C("100n", P10, GND); b.C("100n", N10, GND); b.C("10u", P10, GND); b.C("10u", N10, GND)
b = B(s, "Gain stage 0 ... +40 dB, unity gain at DC",
      "G = 1 + (47k || t*10k) / (430 || (100 + (1-t)*10k)),  t = rotation of the linear Gain pot RV301 (front board).\n"
      "t=0: 0 dB, t=0.5: +22 dB, t=1: +40.2 dB.  Gain leg returns through 2 x 470 uF: DC gain = 1; -3 dB at 2.1 Hz (+40 dB).\n"
      "47k bounds the gain if the wiper lifts.  PAD_OUT comes from the pad switch on the front board (0 / -10 dB).")
b.R("1M", "PAD_OUT", GND); b.R("47k", "BASS", "GAIN_INV"); b.C("47p", "BASS", "GAIN_INV")
b.R("430R", "GAIN_INV", "GAIN_C"); b.R("100R", "GAIN_B", "GAIN_C"); b.CP("470u", "GAIN_C", GND); b.CP("470u", "GAIN_C", GND)
b = B(s, "Instrument-connected LED driver",
      "Sleeve-normal contact opens when a plug is in: IN_SN is pulled high, Q103 sinks the LED on the front board.")
b.R("100k", P5, "IN_SN"); b.R("100k", "IN_SN", "IN_SN_G"); b.C("100n", "IN_SN_G", GND); b.NMOS("IN_SN_G", "CONN_LED_K", GND)

# =====================================================================================================  2  METER
s = d.sheet("meter", "Peak meter: full-wave peak detector, 5 LEDs, clip hold [4]", "front")
b = B(s, "Full-wave precision rectifier and peak detector",
      "M_ABS = 0.75 x |BASS|  (ADC full scale 3.469 V peak -> 2.60 V).  Attack: 100 ohm x 100 nF (< 0.1 ms).  Release: 3 Mohm x 100 nF = 0.3 s.\n"
      "Hold diode Q201 = MMBT3904 collector-base junction (pA leakage, 60 V).  U201 = TLV9304 (0.5 mV offset, 150 uA/amp; TL064 pin-compatible).")
Q4 = "Amplifier_Operational:TL064"
u = b.U(Q4, "TLV9304", {3: GND, 2: "M_N1", 1: "M_O1"}, unit=1)
b.U(Q4, "TLV9304", {5: GND, 6: "M_N2", 7: "M_ABS"}, unit=2, ref=u, bom=False)
b.U(Q4, "TLV9304", {10: "M_ABS", 9: "M_FB", 8: "M_O3"}, unit=3, ref=u, bom=False)
b.U(Q4, "TLV9304", {12: "M_HOLD", 13: "M_DET", 14: "M_DET"}, unit=4, ref=u, bom=False)
b.U(Q4, "TLV9304", {4: "+10V_F", 11: "-10V_F"}, unit=5, ref=u, bom=False)
b.C("100n", "+10V_F", GND); b.C("100n", "-10V_F", GND)
b.R("100k", "F_BASS", "M_N1"); b.R("100k", "M_N1", "M_HW"); b.D("1N4148W", "M_O1", "M_N1"); b.D("1N4148W", "M_HW", "M_O1")
b.R("100k", "F_BASS", "M_N2"); b.R("49.9k", "M_HW", "M_N2"); b.R("75k", "M_N2", "M_ABS"); b.C("100p", "M_N2", "M_ABS")
b.CBD("M_O3", "M_PK"); b.R("100R", "M_PK", "M_HOLD"); b.C("100n", "M_HOLD", GND); b.R("3M", "M_HOLD", GND)
b.R("10k", "M_HOLD", "M_FB"); b.C("220p", "M_O3", "M_FB"); b.R("10k", "M_DET", "M_DETC")
b = B(s, "Threshold ladder, comparators, LEDs",
      "Ladder on 2.495 V (CJ431): 2.02 / 1.26 / 0.64 / 0.162 / 0.040 V = -2.2 / -6.3 / -12.2 / -24.1 / -36.2 dBFS.\n"
      "Red (clip) LED: comparator 5 discharges C (1 uF), comparator 6 keeps the LED on until it has recharged through 1 Mohm to the 2.02 V tap: ~0.5 s.\n"
      "LED currents 1.0 ... 1.3 mA, supplied from +5V_F (RC-filtered on the main board).")
b.R("1.2k", "+5V_F", "M_VREF"); b.REF431("M_VREF", "M_VREF", GND)
b.R("3.9k", "M_VREF", "M_T5"); b.R("6.2k", "M_T5", "M_T4"); b.R("5.1k", "M_T4", "M_T3"); b.R("3.9k", "M_T3", "M_T2")
b.R("1k", "M_T2", "M_T1"); b.R("330R", "M_T1", GND)
b.dual("LM393", ("M_T1", "M_DETC", "LED1_K"), ("M_T2", "M_DETC", "LED2_K"), "+5V_F", GND)
b.dual("LM393", ("M_T3", "M_DETC", "LED3_K"), ("M_T4", "M_DETC", "LED4_K"), "+5V_F", GND)
b.dual("LM393", ("M_T5", "M_DETC", "M_CLIP_N"), ("M_CH", "M_T5", "LED5_K"), "+5V_F", GND)
for i in range(3):
    b.C("100n", "+5V_F", GND)
b.C("10u", "+5V_F", GND)
b.R("100R", "M_CLIP_N", "M_CH"); b.C("1u", "M_CH", GND); b.R("1M", "+5V_F", "M_CH")
for n, col, r in ((1, "LED_G", "1.8k"), (2, "LED_G", "1.8k"), (3, "LED_G", "1.8k"), (4, "LED_Y", "2.4k"), (5, "LED_R", "2.4k")):
    b.R(r, "+5V_F", f"LED{n}_A"); b.LED(col, f"LED{n}_A", f"LED{n}_K")
b.R("1.8k", "+5V_F", "LEDC_A"); b.LED("LED_W", "LEDC_A", "F_CONN_K")

# =====================================================================================================  3  MIX / MONITOR
s = d.sheet("mix_monitor", "Pad, Gain pot, Mix, Volume, phones gain switch, board-to-board FFC [2,6,8,16]", "front")
b = B(s, "Board-to-board FFC (front board J301 / main board J302, 24-pin 1.0 mm, 50 mm type-B jumper)",
      "J301 pin n = J302 pin n (identical connectors, both with pin 1 towards the phones side; cable with contacts on opposite faces).\n"
      "The two sides are different nets on purpose (F_ prefix = front board).  Conductor order: supplies and the LED line at pins 1-6,\n"
      "playback / monitor lines in the middle, the bass pre-gain lines (PAD, gain-pot wiper) at pins 19-24, grounds between the groups.")
front = {1: "+5V_F", 3: "F_CONN_K", 4: "-10V_F", 6: "+10V_F", 8: "F_HPIN_R", 9: "F_HPIN_L", 10: "F_VOL_L", 11: "F_VOL_R",
         13: "F_MON_R", 14: "F_MON_L", 16: "F_DAC_R", 17: "F_DAC_L", 19: "F_BUF", 20: "F_PAD", 22: "F_BASS", 23: "F_GAIN_W",
         24: "F_GAIN_B"}
main = {1: "HDR_P5", 3: "CONN_LED_K", 4: "HDR_N10", 6: "HDR_P10", 8: "HPIN_R", 9: "HPIN_L", 10: "VOL_L", 11: "VOL_R",
        13: "MON_R", 14: "MON_L", 16: "DAC_R", 17: "DAC_L", 19: "BUF_OUT", 20: "PAD_OUT", 22: "BASS", 23: "GAIN_INV",
        24: "GAIN_B"}
for m in (front, main):
    for g in (2, 5, 7, 12, 15, 18, 21):
        m[g] = GND
CONN = "Connector_Generic:Conn_01x24"
b.U(CONN, "FFC24", front, prefix="J")
b.s.board = "main"
b.U(CONN, "FFC24", main, prefix="J")
b.R("2.2R", P10, "HDR_P10"); b.R("2.2R", N10, "HDR_N10"); b.R("10R", P5, "HDR_P5"); b.C("10u", "HDR_P5", GND)
b.s.board = "front"
b.C("10u", "+10V_F", GND); b.C("10u", "-10V_F", GND)
b.FLAG("+10V_F"); b.FLAG("-10V_F"); b.FLAG("+5V_F")
b = B(s, "Pad switch and Gain pot",
      "PAD: 4.7k / 2.2k = -9.9 dB, source impedance 1.5 kohm; in the 0 dB position the gain stage is driven directly by the buffer.\n"
      "RV301 is the feedback element of the gain stage on the main board (CCW end = BASS, wiper = inverting node).")
b.U("Switch:SW_SPDT", "SW_SPDT", {2: "F_PAD", 1: "F_BUF", 3: "F_PADTAP"}, prefix="SW")
b.R("4.7k", "F_BUF", "F_PADTAP"); b.R("2.2k", "F_PADTAP", GND)
b.U("Device:R_Potentiometer", "POT_GAIN", {1: "F_BASS", 2: "F_GAIN_W", 3: "F_GAIN_B"}, prefix="RV")
b = B(s, "Mix cross-fader and monitor bus buffers",
      "Dual linear pot between BASS (both gangs: bass always centred [2]) and DAC L/R.  100 uF at each track end block the DC offsets\n"
      "(no DC across the pot, wipers referenced by 1 Mohm); 100 uF is 51 ohm at 31 Hz, so the end-stop isolation stays >= 42 dB at low B (46.6 dB above 150 Hz).  MON_L/R = analog monitor bus = what the loopback ADC channels record [16].")
b.C("100u 6V3", "F_BASS", "MIX_B"); b.R("1M", "MIX_B", GND)
b.C("100u 6V3", "F_DAC_L", "MIX_DL"); b.C("100u 6V3", "F_DAC_R", "MIX_DR")
rv = b.U(POT2, "POT_MIX", {1: "MIX_B", 2: "MIX_WL", 3: "MIX_DL"}, prefix="RV")
b.U(POT2, "POT_MIX", {4: "MIX_B", 5: "MIX_WR", 6: "MIX_DR"}, unit=2, ref=rv, bom=False)
b.R("1M", "MIX_WL", GND); b.R("1M", "MIX_WR", GND)
b.dual("OPA1678", ("MIX_WL", "F_MON_L", "F_MON_L"), ("MIX_WR", "F_MON_R", "F_MON_R"), "+10V_F", "-10V_F")
b.C("100n", "+10V_F", GND); b.C("100n", "-10V_F", GND)
b = B(s, "Volume and phones gain switch",
      "Dual log pot, buffers.  PHONES switch: High = direct (amp gain +12 dB); Low = 4.7k / 680 = -18.0 dB -> -5.8 dB overall.\n"
      "The switch only shorts the 4.7k, so the amplifier input never floats while the lever moves (no pop).")
rv = b.U(POT2, "POT_VOL", {1: GND, 2: "VOL_WL", 3: "F_MON_L"}, prefix="RV")
b.U(POT2, "POT_VOL", {4: GND, 5: "VOL_WR", 6: "F_MON_R"}, unit=2, ref=rv, bom=False)
b.R("1M", "VOL_WL", GND); b.R("1M", "VOL_WR", GND)
b.dual("OPA1678", ("VOL_WL", "F_VOL_L", "F_VOL_L"), ("VOL_WR", "F_VOL_R", "F_VOL_R"), "+10V_F", "-10V_F")
b.C("100n", "+10V_F", GND); b.C("100n", "-10V_F", GND)
sw = b.U("Switch:SW_DPDT_x2", "SW_DPDT3", {2: "F_VOL_L", 1: "F_HPIN_L", 3: None}, prefix="SW")
b.U("Switch:SW_DPDT_x2", "SW_DPDT3", {5: "F_VOL_R", 4: "F_HPIN_R", 6: None}, unit=2, ref=sw, bom=False)
b.R("4.7k", "F_VOL_L", "F_HPIN_L"); b.R("680R", "F_HPIN_L", GND); b.R("4.7k", "F_VOL_R", "F_HPIN_R"); b.R("680R", "F_HPIN_R", GND)

# =====================================================================================================  4  HEADPHONE
s = d.sheet("headphone", "Headphone amplifier OPA1622 [5,8,9,14]", "main")
b = B(s, "Headphone amplifier, gain x4.08 (+12.2 dB), DC-coupled",
      "Supplied from the filtered RAW rails (+11.7 / -11.3 V, 470 uF reservoirs), not from the +/-10 V regulator: headphone peak currents\n"
      "never load the TPS7A39 (review item S4).  EN = 0.25 x (+10V) (100k / 33k): the amplifier cannot be enabled before the regulated rail\n"
      "exists, i.e. before its raw supply rails are complete; Q401 pulls EN low while MUTE_PWR_C is high (power-up, power-down, overload).\n"
      "2.2 ohm isolates cable capacitance.  HP_SN = sleeve-normal contact: opens when a plug is inserted -> monitor mute [9].")
HP = "Amplifier_Audio:OPA1622"
u = b.U(HP, "OPA1622", {1: "HPA_INL", 10: "HPA_NL", 9: "HPA_OL", 8: "HP_EN"}, unit=1)
b.U(HP, "OPA1622", {5: "HPA_INR", 6: "HPA_NR", 7: "HPA_OR"}, unit=2, ref=u, bom=False)
b.U(HP, "OPA1622", {2: "VHP_P", 3: GND, 4: "VHP_N", 11: "VHP_N"}, unit=3, ref=u, bom=False)
for c in "LR":
    b.R("220R", f"HPIN_{c}", f"HPA_IN{c}"); b.C("220p", f"HPA_IN{c}", GND); b.R("47k", f"HPA_IN{c}", GND)
    b.R("1.2k", f"HPA_O{c}", f"HPA_N{c}"); b.C("100p", f"HPA_O{c}", f"HPA_N{c}"); b.R("390R", f"HPA_N{c}", GND)
    b.R("2.2R", f"HPA_O{c}", f"HP_{c}")
b.R("1R", "VRAW_P", "VHP_P"); b.R("1R", "VRAW_N", "VHP_N")
b.C("10u", "VHP_P", GND); b.C("100n", "VHP_P", GND); b.C("10u", "VHP_N", GND); b.C("100n", "VHP_N", GND)
b.FLAG("VHP_P"); b.FLAG("VHP_N")
b.R("100k", P10, "HP_EN"); b.R("33k", "HP_EN", GND); b.C("100n", "HP_EN", GND); b.R("100k", "MUTE_PWR_C", "HP_EN_G"); b.NMOS("HP_EN_G", "HP_EN", GND)
b.U("Connector_Audio:NMJ6HCD2", "NMJ6HCD2", {"T": "HP_L", "TN": None, "R": "HP_R", "RN": None, "S": GND, "SN": "HP_SN"}, prefix="J")

# =====================================================================================================  5  OUTPUTS
s = d.sheet("outputs", "Line L/R, Sub, DI (XLR), Thru, ADC inverter [10,11,12,13,14]", "main")
for c in "LR":
    b = B(s, f"Line output {c}: mute + driver x2 (+6 dB), impedance-balanced",
          "10 uF + 1 Mohm removes upstream DC (0.016 Hz).  4.7k + MMBFJ113 shunt = -34 dB (worst case) monitor mute, gate ramp 1 Mohm x 10 nF = 10 ms.\n"
          "2SC3326 shunt behind the 100 ohm build-out = another -38 dB (the DI shunt works behind 47 ohm: about -30 dB).  Hot and cold leg both 100 ohm || 470 pF.  Sleeve = CHASSIS.")
    p = f"L{c}_"
    b.C("10u", f"VOL_{c}", p + "A"); b.R("4.7k", p + "A", p + "B"); b.R("1M", p + "B", GND)
    b.JFET(p + "G", p + "B", GND); b.R("1M", "MUTE_MON_C", p + "G"); b.C("10n", p + "G", GND)
    b.R("4.7k", f"LINE_{c}_DRV", p + "N"); b.C("100p", f"LINE_{c}_DRV", p + "N"); b.R("4.7k", p + "N", GND)
    b.R("100R", f"LINE_{c}_DRV", f"LINE_{c}_HOT"); b.R("100R", f"LINE_{c}_COLD", GND)
    b.C("470p", f"LINE_{c}_HOT", GND); b.C("470p", f"LINE_{c}_COLD", GND)
    b.NPN("2SC3326", p + "QB", f"LINE_{c}_HOT", GND); b.R("4.7k", "MUTE_MON_C", p + "QB"); b.C("100n", p + "QB", GND)
    b.U("Connector_Audio:NMJ6HCD2", "ACJS", {"T": f"LINE_{c}_HOT", "TN": None, "R": f"LINE_{c}_COLD", "RN": None, "S": "CHASSIS", "SN": "CHASSIS"}, prefix="J")
b = B(s, "Line drivers (OPA1678) and Sub output (mono sum, OPA1692)",
      "SUB = (L + R) / 2 of the line-driver outputs: follows Volume, muted with the monitors [11]; a centred bass leaves at line level.")
b.dual("OPA1678", ("LL_B", "LL_N", "LINE_L_DRV"), ("LR_B", "LR_N", "LINE_R_DRV"), P10, N10)
b.C("100n", P10, GND); b.C("100n", N10, GND); b.C("10u", P10, GND); b.C("10u", N10, GND)
b.R("10k", "LINE_L_DRV", "SUB_SUM"); b.R("10k", "LINE_R_DRV", "SUB_SUM")
u2 = b.dual("OPA1692", ("SUB_SUM", "SUB_DRV", "SUB_DRV"), (GND, "INV_N", "BASS_INV"), P10, N10)
b.C("100n", P10, GND); b.C("100n", N10, GND)
b.R("100R", "SUB_DRV", "SUB_HOT"); b.R("100R", "SUB_COLD", GND); b.C("470p", "SUB_HOT", GND); b.C("470p", "SUB_COLD", GND)
b.NPN("2SC3326", "SUB_QB", "SUB_HOT", GND); b.R("4.7k", "MUTE_MON_C", "SUB_QB"); b.C("100n", "SUB_QB", GND)
b.U("Connector_Audio:NMJ6HCD2", "ACJS", {"T": "SUB_HOT", "TN": None, "R": "SUB_COLD", "RN": None, "S": "CHASSIS", "SN": "CHASSIS"}, prefix="J")
b.R("4.7k", "BASS", "INV_N"); b.R("4.7k", "INV_N", "BASS_INV"); b.C("47p", "INV_N", "BASS_INV")
b = B(s, "Thru output: unity, ground-compensated, jack insulated from the panel [13]",
      "THRU = BUF_OUT + V(sleeve): the sleeve reaches GND only through 10 ohm, the driver adds the sleeve voltage -> hum between the\n"
      "computer ground and the bass-amp ground is rejected by ~34 dB (1 % resistors).  10 uF blocks DC (0.16 Hz into 100 kohm).")
u3 = b.dual("OPA1692", ("TH_P", "TH_N", "THRU_DRV"), ("DI_A", "DI_DRV", "DI_DRV"), P10, N10)
b.C("100n", P10, GND); b.C("100n", N10, GND)
b.R("2.2k", "BUF_OUT", "TH_P"); b.R("2.2k", "TH_P", "THRU_SLV"); b.R("2.2k", GND, "TH_N"); b.R("2.2k", "TH_N", "THRU_DRV")
b.C("100p", "TH_N", "THRU_DRV")
b.R("100R", "THRU_DRV", "TH_X"); b.C("10u", "TH_X", "THRU_HOT"); b.R("100k", "THRU_HOT", "THRU_SLV")
b.NPN("2SC3326", "TH_QB", "THRU_HOT", "THRU_SLV"); b.R("4.7k", "MUTE_PWR_C", "TH_QB"); b.C("100n", "TH_QB", GND)
b.R("10R", "THRU_SLV", GND); b.C("100n", "THRU_SLV", GND)
b.U("Connector_Audio:NMJ6HCD2", "ACJS", {"T": "THRU_HOT", "TN": None, "R": "THRU_SLV", "RN": None, "S": "THRU_SLV", "SN": "THRU_SLV"}, prefix="J")
b = B(s, "DI output: -20 dB, 147 ohm per leg, impedance-balanced, phantom-proof, ground lift [12]",
      "10k / 1.1k = -20.1 dB.  100 uF / 63 V block +48 V phantom (-3 dB at 2.2 Hz into 1.2 kohm).  Back-to-back 5.1 V zeners absorb the\n"
      "charge of the capacitor if a powered pin is shorted, so nothing is dumped into the +/-10 V rails.  SW501 opens XLR pin 1 (10 nF stays).")
b.R("10k", "BUF_OUT", "DI_A"); b.R("1.1k", "DI_A", GND)
b.R("47R", "DI_DRV", "DI_X"); b.D("BZT52C5V1", "DI_Z", "DI_X"); b.D("BZT52C5V1", "DI_Z", GND)
b.NPN("2SC3326", "DI_QB", "DI_X", GND); b.R("4.7k", "MUTE_PWR_C", "DI_QB"); b.C("100n", "DI_QB", GND)
b.CP("100u 63V", "DI_HC", "DI_X"); b.R("100R", "DI_HC", "DI_HOT"); b.R("47k", "DI_HC", GND)
b.CP("100u 63V", "DI_CC", "DI_CX"); b.R("100R", "DI_CC", "DI_COLD"); b.R("47k", "DI_CC", GND); b.R("47R", "DI_CX", GND)
b.C("220p", "DI_HOT", "CHASSIS"); b.C("220p", "DI_COLD", "CHASSIS")
b.U("Connector_Audio:NC3MAAH", "XLR", {1: "DI_PIN1", 2: "DI_HOT", 3: "DI_COLD", "G": "CHASSIS"}, prefix="J")
b.U("Switch:SW_SPDT", "SW_SLIDE", {2: "DI_PIN1", 1: "CHASSIS", 3: None}, prefix="SW")
b.C("10n", "DI_PIN1", "CHASSIS")

# =====================================================================================================  6  USB AUDIO
s = d.sheet("usb_audio", "USB audio: RP2040, PCM1865 ADC with input clamps, PCM5102A DAC [15,16,17]", "main")
b = B(s, "ADC input protection: 1 kohm + collector-base clamp diodes to +/-VCL (tracking shunt references)",
      "Each ADC pin: 1 kohm, 2 + 2 clamp diodes at the ground-centred node, 10 uF, 680 ohm, pin (10 kohm to 1.65 V).  0 dBFS = 3.17 V peak at the node.\n"
      "+/-VCL = 2.495 V / beta - 3 Vd x (1/beta - 1), beta = 2.4k / 3.4k: three junctions in the divider make VCL fall with temperature like the clamp diodes.\n"
      "0 dBFS = 2.453 Vrms (+10.0 dBu) on BASS / the monitor bus.  VCL = 2.77 V, clamp level 3.45 V at 6 mA (pin stays inside -1.7 ... +5.0 V), < 1 uA at 0 dBFS.  See sim/adc_clamp.cir.")
for i, (src, pin) in enumerate((("BASS", "ADC_1P"), ("BASS_INV", "ADC_1M"), ("BUF_OUT", "ADC_2"), ("MON_L", "ADC_3"), ("MON_R", "ADC_4"))):
    n = f"CL{i + 1}_N"
    b.R("1k", src, n); b.CBD(n, "VCLP"); b.CBD(n, "VCLP"); b.CBD("VCLN", n); b.CBD("VCLN", n); b.C("1n", n, GND)
    b.C("10u", n, f"CL{i + 1}_C"); b.R("680R", f"CL{i + 1}_C", pin)
b.br()
b.R("4.7k", P10, "VCLP"); b.REF431("VCLP", "VCP_R", GND); b.C("10u", "VCLP", GND)
b.R("1k", "VCLP", "VCP_R"); b.R("2.4k", "VCP_R", "VCP_D1"); b.CBD("VCP_D1", "VCP_D2"); b.CBD("VCP_D2", "VCP_D3"); b.CBD("VCP_D3", GND)
b.R("4.7k", "VCLN", N10); b.REF431(GND, "VCN_R", "VCLN"); b.C("10u", GND, "VCLN")
b.R("1k", GND, "VCN_R"); b.R("2.4k", "VCN_R", "VCN_D1"); b.CBD("VCN_D1", "VCN_D2"); b.CBD("VCN_D2", "VCN_D3"); b.CBD("VCN_D3", "VCLN")
b = B(s, "PCM1865 ADC: I2S clock master from its 24.576 MHz crystal",
      "Ch 1 = BASS differential (VIN1P/VIN1M), ch 2 = BUF_OUT (VINR1, safety track), ch 3/4 = monitor bus (VINL3/VINR3).\n"
      "I2C address 0x4A (AD = GND).  DOUT2 (ch 3/4) on GPIO0.  BCK 3.072 MHz and LRCK 48 kHz also clock the DAC and the RP2040 (slave).")
b.U("bassface:PCM1865", "PCM1865", {3: "ADC_1P", 1: "ADC_1M", 4: "ADC_2", 2: None, 29: "ADC_3", 30: "ADC_4", 27: None, 28: None,
                                     5: None, 6: "ADC_VREF", 10: "ADC_XI", 9: "ADC_XO", 15: GND, 8: P33A, 7: GND,
                                     17: "ADC_BCK", 16: "ADC_LRCK", 18: "ADC_DO1", 22: "ADC_DO2", 21: None, 20: None, 19: "ADC_INT",
                                     23: "I2C_SDA", 24: "I2C_SCL", 25: GND, 26: GND, 11: "ADC_LDO", 13: P33, 14: P33, 12: GND})
b.C("1u", "ADC_VREF", GND); b.C("100n", P33A, GND); b.C("10u", P33A, GND); b.C("100n", P33, GND); b.C("10u", P33, GND)
b.C("100n", "ADC_LDO", GND); b.C("10u 6V3", "ADC_LDO", GND)
b.U("Device:Crystal_GND24", "XTAL24", {1: "ADC_XI", 3: "ADC_XO", 2: GND, 4: GND}, prefix="Y")
b.C("18p", "ADC_XI", GND); b.C("18p", "ADC_XO", GND)
b.R("100k", "I2S_BCK", GND); b.R("100k", "I2S_LRCK", GND)
b.R("33R", "ADC_BCK", "I2S_BCK"); b.R("33R", "ADC_LRCK", "I2S_LRCK"); b.R("33R", "ADC_DO1", "I2S_DO1"); b.R("33R", "ADC_DO2", "I2S_DO2")
b.R("2.2k", P33, "I2C_SDA"); b.R("2.2k", P33, "I2C_SCL")
b = B(s, "PCM5102A DAC: hardware mode, PLL from BCK, ground-centred 2.1 Vrms outputs",
      "Output filter 47 ohm + 4.7 nF C0G (720 kHz): the load stays above 1 kohm up to 34 kHz (datasheet minimum); 47 ohm is the source\n"
      "impedance at the USB end of the Mix pot.  XSMT: pulled low = soft mute; high only if the RP2040 drives it AND the supervisor is not muting.")
b.U("Audio:PCM5102A", "PCM5102A", {"CPVDD": P33A, "AVDD": P33A, "DVDD": P33, "CPGND": GND, "AGND": GND, "DGND": GND, "CAPP": "DAC_CAPP",
                                   "CAPM": "DAC_CAPM", "VNEG": "DAC_VNEG", "LDOO": "DAC_LDOO", "OUTL": "DAC_OL", "OUTR": "DAC_OR",
                                   "DEMP": GND, "FLT": GND, "SCK": GND, "FMT": GND, "BCK": "I2S_BCK", "LRCK": "I2S_LRCK",
                                   "DIN": "I2S_DIN", "XSMT": "DAC_XSMT"})
b.C("2u2", "DAC_CAPP", "DAC_CAPM"); b.C("2u2", "DAC_VNEG", GND); b.C("2u2", "DAC_LDOO", GND)
b.C("100n", P33A, GND); b.C("10u", P33A, GND); b.C("100n", P33, GND); b.C("100n", P33A, GND)
b.R("47R", "DAC_OL", "DAC_L"); b.C("4n7 C0G", "DAC_L", GND); b.R("47R", "DAC_OR", "DAC_R"); b.C("4n7 C0G", "DAC_R", GND)
b.R("10k", "MCU_XSMT", "DAC_XSMT"); b.R("100k", "DAC_XSMT", GND); b.R("100k", "MUTE_PWR_C", "XSMT_G"); b.NMOS("XSMT_G", "DAC_XSMT", GND)
b = B(s, "RP2040 USB audio bridge (TinyUSB UAC2, 4 in / 2 out, 24 bit / 48 kHz), flash, 12 MHz crystal",
      "I2S slave on PIO: GPIO10 BCK, GPIO11 LRCK (inputs; usable as outputs for the firmware fallback), GPIO12/13 ADC data, GPIO14 DAC data.\n"
      "GPIO4/5 I2C to the ADC, GPIO15 DAC un-mute, GPIO16 ADC interrupt.  BOOT: short TP601-TP602 while plugging in -> ROM USB bootloader.")
gp = {f"GPIO{i}": None for i in range(26)}
gp.update({"GPIO26/ADC0": None, "GPIO27/ADC1": None, "GPIO28/ADC2": None, "GPIO29/ADC3": None})
gp.update({"GPIO0": "UART_TX", "GPIO1": "UART_RX", "GPIO4": "I2C_SDA", "GPIO5": "I2C_SCL", "GPIO10": "I2S_BCK", "GPIO11": "I2S_LRCK",
           "GPIO12": "I2S_DO1", "GPIO13": "I2S_DO2", "GPIO14": "MCU_DIN", "GPIO15": "MCU_XSMT", "GPIO16": "ADC_INT"})
gp.update({"IOVDD": P33, "DVDD": "+1V1", "VREG_VIN": P33, "VREG_VOUT": "+1V1", "USB_VDD": P33, "ADC_AVDD": P33, "GND": GND, "TESTEN": GND,
           "XIN": "XIN", "XOUT": "XOUT", "SWCLK": "SWCLK", "SWDIO": "SWDIO", "RUN": "RUN", "USB_DM": "MCU_DM", "USB_DP": "MCU_DP",
           "QSPI_SD0": "QSPI_SD0", "QSPI_SD1": "QSPI_SD1", "QSPI_SD2": "QSPI_SD2", "QSPI_SD3": "QSPI_SD3", "QSPI_SCLK": "QSPI_SCLK",
           "~{QSPI_SS}": "QSPI_SS"})
b.U("MCU_RaspberryPi:RP2040", "RP2040", gp)
b.U("Memory_Flash:W25Q16JVSS", "W25Q16", {1: "QSPI_SS", 2: "QSPI_SD1", 3: "QSPI_SD2", 4: GND, 5: "QSPI_SD0", 6: "QSPI_SCLK", 7: "QSPI_SD3", 8: P33})
b.U("Device:Crystal_GND24", "XTAL12", {1: "XIN", 3: "XTAL_O", 2: GND, 4: GND}, prefix="Y")
b.R("1k", "XOUT", "XTAL_O"); b.C("22p", "XIN", GND); b.C("22p", "XTAL_O", GND)
b.R("27R", "MCU_DP", "USB_DP"); b.R("27R", "MCU_DM", "USB_DM"); b.R("33R", "MCU_DIN", "I2S_DIN")
b.R("10k", P33, "QSPI_SS"); b.R("1k", "QSPI_SS", "BOOT"); b.R("10k", P33, "RUN")
for i in range(8):
    b.C("100n", P33, GND)
b.C("1u", P33, GND); b.C("1u", "+1V1", GND); b.C("100n", "+1V1", GND); b.C("100n", "+1V1", GND); b.C("10u", P33, GND)
b.TP("BOOT", "BOOT"); b.TP(GND, "GND"); b.TP("RUN", "RUN"); b.TP("SWCLK", "SWCLK"); b.TP("SWDIO", "SWDIO")
b.TP("UART_TX", "TX"); b.TP("UART_RX", "RX")

# =====================================================================================================  7  POWER
s = d.sheet("power", "USB-C sink, 3.3 V, current limiter, boost + inverter, +/-10 V tracking LDO [18,19,20,21]", "main")
b = B(s, "USB-C receptacle (sink), ESD, input filter, chassis bond",
      "5.1 kohm Rd on CC1 and CC2 (separate).  USBLC6-2 on D+/D- and VBUS.  Ferrite + 4.7 uF: < 10 uF directly on VBUS.\n"
      "CHASSIS (USB shell, XLR shell, Line/Sub jack sleeves) joins GND only through R701/R702 at the rear edge.")
b.R("0R 0805", "CHASSIS", GND); b.R("0R 0805", "CHASSIS", GND); b.C("100n", "CHASSIS", GND)
b.R("5.1k", "CC1", GND); b.R("5.1k", "CC2", GND)
b.U("Connector:USB_C_Receptacle_USB2.0_16P", "USBC", {"VBUS": "VBUS", "GND": GND, "CC1": "CC1", "CC2": "CC2", "D+": "USB_DP", "D-": "USB_DM",
                                                       "SBU1": None, "SBU2": None, "SHIELD": "CHASSIS"}, prefix="J")
b.U("Power_Protection:USBLC6-2SC6", "USBLC6", {1: "USB_DP", 6: "USB_DP", 3: "USB_DM", 4: "USB_DM", 2: GND, 5: "VBUS"})
b.C("100n", "VBUS", GND); b.L("FB", "VBUS", P5); b.C("4u7", P5, GND); b.C("100n", P5, GND)
b.FLAG("VBUS"); b.FLAG(P5); b.FLAG(GND); b.FLAG("CHASSIS")
b = B(s, "3.3 V regulators (LP5907): +3V3 digital, +3V3A converter analog", "No switching regulator on the 3.3 V side: one switching frequency in the whole product [21].")
b.U("Regulator_Linear:LP5907MFX-3.3", "LP5907", {1: P5, 3: P5, 2: GND, 4: None, 5: P33}); b.C("1u", P5, GND); b.C("2u2", P33, GND)
b.U("Regulator_Linear:LP5907MFX-3.3", "LP5907", {1: P5, 3: P5, 2: GND, 4: None, 5: P33A}); b.C("1u", P5, GND); b.C("2u2", P33A, GND)
b = B(s, "USB budget guard TPS2553 (analog branch only) with Type-C current advertisement",
      "RILIM 82k + 6.8k = 88.8k -> 262 / 299 / 342 mA (min / nom / max).  ILIM_HI (source advertises 1.5 A or 3 A, see supervisor sheet) switches\n"
      "82k + 2.4k = 84.4k in parallel -> 543 / 604 / 672 mA.  Port maximum on a default port: 342 + 136 + 18 = 496 mA.")
b.U("bassface:TPS2553", "TPS2553", {1: P5, 3: P5, 2: GND, 6: "+5V_SW", 4: "FAULT_BUS", 5: "ILIM"})
b.C("1u", P5, GND); b.R("82k", "ILIM", "ILIM_A"); b.R("6.8k", "ILIM_A", GND); b.R("82k", "ILIM", "ILIM_B"); b.R("2.4k", "ILIM_B", "ILIM_SW"); b.NMOS("ILIM_HI", "ILIM_SW", GND)
b.C("10u", "+5V_SW", GND); b.C("10u", "+5V_SW", GND)
b = B(s, "Boost converter TPS61085, 650 kHz, +11.7 V, and diode-capacitor inverter on the switch node",
      "VBOOST = 1.238 V x (1 + 152.2k / 18k) = 11.71 V (0.1 % divider).  Inverter: 4.7 uF flying capacitor, 2 x B5819W -> about -11.3 V.\n"
      "Each raw rail: ferrite + 10 uF + 470 uF reservoir (hold-up, headphone peaks).  Soft start 100 nF.  Compensation 100k + 33 nF (datasheet eq. 9 for 490 uF).")
b.U("Regulator_Switching:TPS61085DGK", "TPS61085", {"VIN": "+5V_SW", "EN": "BOOST_EN", "FREQ": GND, "SS": "BOOST_SS", "GND": GND,
                                                     "SW": "BOOST_SW", "FB": "BOOST_FB", "COMP": "BOOST_COMP"})
b.R("100k", "+5V_SW", "BOOST_EN"); b.C("100n", "BOOST_SS", GND); b.R("100k", "BOOST_COMP", "BOOST_CC"); b.C("33n", "BOOST_CC", GND)
b.L("L22u", "+5V_SW", "BOOST_SW"); b.D("SS14", "BOOST_SW", "VBOOST"); b.C("10u", "VBOOST", GND); b.C("10u", "VBOOST", GND)
b.R("2.2k", "VBOOST", "BOOST_FBT"); b.R("150k 0.1%", "BOOST_FBT", "BOOST_FB"); b.R("18k 0.1%", "BOOST_FB", GND)
b.L("FB", "VBOOST", "VRAW_P"); b.C("10u", "VRAW_P", GND); b.CP("470u", "VRAW_P", GND)
b.C("4u7 25V", "BOOST_SW", "PUMP_X"); b.D("B5819W", "PUMP_X", GND); b.D("B5819W", "VPUMP_N", "PUMP_X"); b.C("10u", GND, "VPUMP_N")
b.L("FB", "VPUMP_N", "VRAW_N"); b.C("10u", GND, "VRAW_N"); b.CP("470u", GND, "VRAW_N")
b.FLAG("VRAW_P"); b.FLAG("VRAW_N"); b.TP("BOOST_EN", "BOOST_EN"); b.TP("VRAW_P", "VRAW+"); b.TP("VRAW_N", "VRAW-")
b = B(s, "+/-10 V dual tracking LDO TPS7A39",
      "+10V = 1.188 V x (1 + 88.8k / 12k) = 9.98 V.   -10V = -1.188 V x 84.4k / 10k = -10.03 V.  NR/SS 1 uF: both rails ramp together in\n"
      "about 0.23 s (load rises slowly: no limiter overshoot), so every DC-coupled op-amp output stays at 0 V (pop suppression [14]).  Load: small-signal stages only, about 28 mA per rail.")
b.U("Regulator_Linear:TPS7A39", "TPS7A39", {"INP": "VRAW_P", "EN": "LDO_EN", "NR/SS": "LDO_SS", "GND": GND, "INN": "VRAW_N", "OUTN": N10,
                                             "FBN": "LDO_FBN", "BUF": "LDO_BUF", "FBP": "LDO_FBP", "OUTP": P10})
b.C("10u", "VRAW_P", GND); b.C("10u", GND, "VRAW_N"); b.C("1u", "LDO_SS", GND)
b.R("82k", P10, "LDO_FBPA"); b.R("6.8k", "LDO_FBPA", "LDO_FBP"); b.R("12k", "LDO_FBP", GND); b.C("10n", P10, "LDO_FBP")
b.R("82k", N10, "LDO_FBNA"); b.R("2.4k", "LDO_FBNA", "LDO_FBN"); b.R("10k", "LDO_FBN", "LDO_BUF"); b.C("10n", N10, "LDO_FBN")
b.C("10u", P10, GND); b.C("10u", P10, GND); b.C("10u", GND, N10); b.C("10u", GND, N10)
b.TP(P10, "+10V"); b.TP(N10, "-10V"); b.TP(P33, "+3V3"); b.TP(P5, "+5V"); b.TP(GND, "GND")

# =====================================================================================================  8  SUPERVISOR
s = d.sheet("supervisor", "Analog supervisor: rail enable, fault latch, mute lines, Type-C current detection [9,14,19]", "main")
b = B(s, "References, VBUS monitor, raw-rail headroom and start comparators (U802, U803)",
      "FAULT_BUS (wired-AND, low = fault): VBUS < 4.2 V | headroom of the negative raw rail over -10 V < 0.6 V | |raw| < 10.4 V | TPS2553 FAULT.\n"
      "Headroom: two identical 0.1 % dividers 18k / 150k to +3V3 (HR_A from VRAW_N, HR_B from -10V); 3 Mohm shifts HR_B by 63 mV = 0.59 V.\n"
      "Timer: FAULT_BUS discharges C (1 uF); RAILS_EN returns 0.3 s after the last fault -> the TPS7A39 restarts exactly as at power-up.")
b.R("1.2k", P5, "VREF"); b.REF431("VREF", "VREF", GND)
b.R("10k", "VREF", "VREF_H"); b.R("10k", "VREF_H", GND); b.C("100n", "VREF_H", GND)
b.R("47k", P5, "VB_DIV"); b.R("20k", "VB_DIV", GND); b.C("10n", "VB_DIV", GND)
b.R("18k 0.1%", P33, "HR_A"); b.R("150k 0.1%", "HR_A", "VRAW_N"); b.C("10n", "HR_A", GND)
b.R("18k 0.1%", P33, "HR_B"); b.R("150k 0.1%", "HR_B", N10); b.R("3M", "HR_B", N10); b.C("10n", "HR_B", GND)
b.R("12k", P33, "ST_REF"); b.R("15k", "ST_REF", GND)
b.dual("LM393", ("VB_DIV", "VREF_H", "FAULT_BUS"), ("HR_B", "HR_A", "FAULT_BUS"), P5, GND)
b.dual("LM393", ("ST_REF", "HR_A", "FAULT_BUS"), ("T_NODE", "ST_REF", "RAILS_EN"), P5, GND)
b.C("100n", P5, GND); b.C("100n", P5, GND)
b.R("10k", "+5V_HOLD", "FAULT_BUS")
b.R("470k", P33, "T_NODE"); b.C("1u", "T_NODE", GND); b.D("1N4148W", "T_NODE", "FAULT_BUS"); b.R("3M", "RAILS_EN", "T_NODE")
b.R("100k", P5, "RAILS_EN"); b.R("10k", "RAILS_EN", "LDO_EN"); b.C("470n", "LDO_EN", GND)
b.TP("FAULT_BUS", "FAULT"); b.TP("RAILS_EN", "RAILS_EN")
b = B(s, "Mute lines: MUTE_PWR_C and MUTE_MON_C (+4.7 V = muted, -10 V = un-muted)",
      "+5V_HOLD (470 uF behind a Schottky) keeps the mute alive while the rails collapse.  D_PWR is charged from the +10V rail (2.2 Mohm x 1 uF, clamped to +5V_HOLD): it cannot rise before the\n"
      "regulated rail exists; un-mute 0.4 ... 1.5 s after the rails are complete, for every AO3401A threshold.  D_MON (220k x 1 uF) is held low while MUTE_PWR_C is high (2N7002) and by the phones-jack contact (HP_SN):\n"
      "plug in = monitors muted after ~10 ms, plug out = released after ~0.3 s.  Lines idle at -10 V through 47k.")
b.D("B5819W", P5, "HOLD_A"); b.R("47R", "HOLD_A", "+5V_HOLD"); b.CP("470u", "+5V_HOLD", GND); b.C("100n", "+5V_HOLD", GND)
b.R("2.2M", P10, "D_PWR"); b.C("1u", "D_PWR", GND); b.D("1N4148W", "D_PWR", "FAULT_BUS"); b.D("1N4148W", "D_PWR", "+5V_HOLD")
b.PMOS("D_PWR", "MUTE_PWR_C", "+5V_HOLD"); b.R("47k", "MUTE_PWR_C", N10)
b.R("220k", "+5V_HOLD", "D_MON"); b.C("1u", "D_MON", GND)
b.R("100k", "MUTE_PWR_C", "MON_Q_G"); b.R("100R", "D_MON", "MON_Q_D"); b.NMOS("MON_Q_G", "MON_Q_D", GND)
b.PMOS("D_MON", "MUTE_MON_C", "+5V_HOLD"); b.R("47k", "MUTE_MON_C", N10)
b.R("100k", "+5V_HOLD", "HP_SN"); b.R("100k", "HP_SN", "HP_SN_G"); b.C("100n", "HP_SN_G", GND)
b.R("100R", "D_MON", "HP_Q_D"); b.NMOS("HP_SN_G", "HP_Q_D", GND)
b.TP("MUTE_PWR_C", "MUTE_PWR"); b.TP("MUTE_MON_C", "MUTE_MON")
b = B(s, "Type-C current advertisement detector (U804)",
      "CC > 0.657 V (source offers 1.5 A or 3 A; default power is <= 0.61 V, 1.5 A >= 0.70 V) -> ILIM_HI -> limiter 543 / 604 / 672 mA.\n"
      "22k x 1 uF = 22 ms filter against USB-PD BMC traffic on CC (review item S3); ILIM_HI is low by default and rises with 100k x 100 nF.")
b.R("22k", "CC1", "CC1_F"); b.C("1u", "CC1_F", GND); b.R("22k", "CC2", "CC2_F"); b.C("1u", "CC2_F", GND)
b.R("56k", "VREF", "CC_REF"); b.R("20k", "CC_REF", GND); b.C("100n", "CC_REF", GND)
b.dual("LM393", ("CC_REF", "CC1_F", "CC_ADV_N"), ("CC_REF", "CC2_F", "CC_ADV_N"), P5, GND)
b.C("100n", P5, GND); b.R("100k", P5, "CC_ADV_N"); b.NMOS("CC_ADV_N", "ILIM_HI", GND); b.R("100k", P5, "ILIM_HI"); b.C("100n", "ILIM_HI", GND)

if __name__ == "__main__":
    d.write()
    print("sheets:", [(s.name, s.paper) for s in d.sheets])
    print("components:", len(d.bom), " nets:", len(d.netlist))
