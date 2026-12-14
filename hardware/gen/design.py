#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 (cost-first revision) - the circuit, as a description (2026-11-20).

Run:  .venv/bin/python hardware/gen/design.py      (writes hardware/*.kicad_sch and hardware/lib/bassface.kicad_sym)
      hardware/gen/erc.sh                           (regenerate, re-save in KiCad 10 format, ERC summary)
Values are justified in docs/04_schematic_notes.md; the block notes are the short form.
Replaces the premium design description (git show premium-v1:hardware/gen/design.py).
"""
from core import B, Design
import parts
from kisch import box_symbol

d = Design()
for rail in ("+3V3A", "+8V2", "-7V8"):
    d.power_symbol(rail)
d.dual_pot()
POT2 = "bassface:R_Potentiometer_Dual_x2"
d.clone("Reference_Voltage:TL431DBZ", "bassface:CJ431", {"K": "2", "REF": "1", "A": "3"})
d.add_custom("bassface:PCM1808", box_symbol("PCM1808", [
    (13, "VINL", "input"), (14, "VINR", "input"), (1, "VREF", "passive"), None,
    (3, "VCC", "power_in"), (2, "AGND", "power_in"), (4, "VDD", "power_in"), (5, "DGND", "power_in")], [
    (6, "SCKI", "input"), (8, "BCK", "bidirectional"), (7, "LRCK", "bidirectional"), (9, "DOUT", "output"), None,
    (10, "MD0", "input"), (11, "MD1", "input"), (12, "FMT", "input")],
    desc="Stereo 24-bit 96 kHz audio ADC, single-ended inputs, pin-strapped, TSSOP-14"))

GND, P5, P33, P33A, P5A, VP, VN = "GND", "+5V", "+3V3", "+3V3A", "+5VA", "+8V2", "-7V8"
# branch nets (pcb phase, C-106): each leaves its rail at ONE net tie on sheet power, so that only the consumers standing together at the
# source use the split plane and everything further away is fed by its own track from that star point
P5L, VPB, VNB, P5AM, P33AD = "+5V_L", "+8V2_B", "-7V8_B", "+5VA_M", "+3V3_AD"
JACK = "Connector_Audio:NMJ6HCD2"

# =====================================================================================================  1  INPUT
s = d.sheet("input", "Bass input, Hi-Z buffer, pad, gain stage 0 ... +40 dB [1,3,14,22]", "main")
b = B(s, "Bass input jack and Hi-Z buffer (U101A)",
      "Zin = 3 x 1 Mohm || 10 Mohm = 2.31 Mohm, || about 110 pF.  HPF 100 nF (film) x 3 Mohm = 0.53 Hz.  10 Mohm gives the jack side of the\n"
      "capacitor a DC path.  Tip-normal contact shorts the input while the jack is empty (pop suppression [14]).  150 ohm + 100 pF = RF filter;\n"
      "two MMBT3904 collector-base diodes (pA leakage) clamp to the rails.  Buffer accepts -7.3 ... +6.2 V (+15 dBu): input range of the OPA1679.\n"
      "U101: A = buffer, B = gain stage, C + D = meter rectifier (sheet meter).  Load on BUF_OUT: 607 ohm with the pad switched in, 1.5 kohm without.")
b.U(JACK, "NMJ6HCD2", {"T": "IN_TIP", "TN": GND, "R": GND, "RN": None, "S": GND, "SN": "IN_SN"}, prefix="J")
b.R("10M", "IN_TIP", GND); b.R("150R", "IN_TIP", "IN_A"); b.C("100p", "IN_A", GND); b.C("100n film", "IN_A", "IN_HIZ")
b.R("1M", "IN_HIZ", "IN_B1"); b.R("1M", "IN_B1", "IN_B2"); b.R("1M", "IN_B2", GND)
b.CBD("IN_HIZ", VP); b.CBD("-7V8_C", "IN_HIZ")   # own branch from the regulator: no supply current of U301 on the clamp reference (review N5)
u1 = b.quad("OPA1679", ("IN_HIZ", "BUF_OUT", "BUF_OUT"), ("PAD_OUT", "GAIN_INV", "BASS"),
            (GND, "M_N1", "M_O1"), (GND, "M_N2", "M_ABS"), VP, VN)
b.C("100n", VP, GND); b.C("100n", VN, GND); b.C("10u", VP, GND); b.C("10u", VN, GND)
b = B(s, "Pad -10 dB and gain stage 0 ... +40 dB (U101B), unity gain at DC",
      "Pad: 680 ohm in series, 330 ohm to PAD_SW; the panel toggle grounds PAD_SW (-9.7 dB) or leaves it open (0 dB) [O8].\n"
      "G = 1 + Rf / 680,  Rf = (both 50 kohm log gangs of RV101 in series) || 220 kohm = 0 ... 68.8 kohm: 0 ... +40.2 dB, about linear in dB.\n"
      "The feedback network never presents less than 680 ohm to the output (R-M2); all loads on BASS together: 627 ohm.\n"
      "Gain leg returns through 2 x 100 uF X5R (0 V bias): DC gain 1, -3 dB at 1.2 Hz.  22 pF: 105 kHz at +40 dB.")
b.R("680R", "BUF_OUT", "PAD_OUT"); b.R("330R", "PAD_OUT", "PAD_SW")
rv = b.U(POT2, "POT_LOG", {1: "GAIN_INV", 2: "GAIN_M", 3: "GAIN_M", "MP": GND}, prefix="RV")
b.U(POT2, "POT_LOG", {4: "GAIN_M", 5: "BASS", 6: "BASS"}, unit=2, ref=rv, bom=False)
b.R("220k", "BASS", "GAIN_INV"); b.C("22p", "BASS", "GAIN_INV")
b.R("680R", "GAIN_INV", "GAIN_C"); b.C("100u", "GAIN_C", GND); b.C("100u", "GAIN_C", GND)
b = B(s, "Instrument-connected LED driver",
      "Sleeve-normal contact: grounded while the jack is empty, open with a plug in -> Q103 sinks 1.3 mA through the LED on the front panel.")
b.R("47k", P5L, "IN_SN"); b.R("10k", "IN_SN", "IN_SN_B"); b.C("100n", "IN_SN", GND); b.NPN("IN_SN_B", "CONN_Q", GND)
b.R("2.2k", "CONN_Q", "CONN_LED_K"); b.C("100n", "CONN_LED_K", GND)

# =====================================================================================================  2  METER
s = d.sheet("meter", "Peak meter: full-wave rectifier, peak hold, 5 LED comparators, clip hold [4]", "main")
b = B(s, "Peak detector and hold (U201 TL072; the rectifier U101C/D is drawn on sheet input)",
      "Rectifier (U101C, U101D): M_ABS = 0.75 x |BASS|; ADC full scale (3.316 V peak on BASS) -> 2.487 V.\n"
      "Attack: 100 ohm x 100 nF.  Release: 3 Mohm x 100 nF = 0.3 s.  Hold diode Q201 = MMBT3904 collector-base junction (pA leakage).\n"
      "U201B buffers the hold capacitor: the five LM393 inputs (25 ... 250 nA each) must not load a 3 Mohm node.  220 pF + 10 kohm: loop compensation.")
b.R("100k", "BASS", "M_N1"); b.R("100k", "M_N1", "M_HW"); b.BAV99("M_HW", "M_O1", "M_N1")
b.R("100k", "BASS", "M_N2"); b.R("49.9k", "M_HW", "M_N2"); b.R("75k", "M_N2", "M_ABS"); b.C("22p", "M_N2", "M_ABS")
b.dual("TL072", ("M_ABS", "M_FB", "M_O3"), ("M_HOLD", "M_DET", "M_DET"), VP, VN)
b.C("100n", VP, GND); b.C("100n", VN, GND)
b.CBD("M_O3", "M_PK"); b.R("100R", "M_PK", "M_HOLD"); b.C("100n", "M_HOLD", GND)
b.R("1M", "M_HOLD", "M_RL1"); b.R("1M", "M_RL1", "M_RL2"); b.R("1M", "M_RL2", GND)
b.R("10k", "M_HOLD", "M_FB"); b.C("220p", "M_O3", "M_FB"); b.R("10k", "M_DET", "M_DETC")
b = B(s, "Threshold ladder on +5VA (ratiometric with the ADC full scale), comparators, LED lines",
      "Taps: 2.211 / 1.226 / 0.621 / 0.158 / 0.0392 V = -1.0 / -6.1 / -12.1 / -24.0 / -36.1 dBFS; they track the ADC full scale (0.6 x VCC).\n"
      "Red LED: U204A discharges 1 uF, U204B keeps the LED on until it has recharged through 1.22 Mohm to the -1 dBFS tap: 0.72 s.\n"
      "LED current 1.2 ... 1.5 mA from +5V (not from an analog rail); 2.2 kohm + 470 nF: 0.35 ms edges, 1.7 V step on the lines to the panel [21].")
b.R("22k", P5AM, "M_TA"); b.R("1.5k", "M_TA", "M_T5"); b.R("6.8k", "M_T5", "M_TB"); b.R("1.5k", "M_TB", "M_T4")
b.R("5.1k", "M_T4", "M_T3"); b.R("3.9k", "M_T3", "M_T2"); b.R("1k", "M_T2", "M_T1"); b.R("330R", "M_T1", GND)
b.C("100n", "M_T5", GND)
b.dual("LM393", ("M_T1", "M_DETC", "LED1_O"), ("M_T2", "M_DETC", "LED2_O"), P5L, GND)
b.dual("LM393", ("M_T3", "M_DETC", "LED3_O"), ("M_T4", "M_DETC", "LED4_O"), P5L, GND)
b.dual("LM393", ("M_T5", "M_DETC", "M_CLIP_N"), ("M_CH", "M_T5", "LED5_O"), P5L, GND)
for i in range(3):
    b.C("100n", P5L, GND)
b.C("10u", P5L, GND)
b.R("100R", "M_CLIP_N", "M_CH"); b.C("1u", "M_CH", GND); b.R("1M", P5AM, "M_CHA"); b.R("220k", "M_CHA", "M_CH")
for n in range(1, 6):
    b.R("2.2k", f"LED{n}_O", f"LED{n}_K"); b.C("470n", f"LED{n}_K", GND)

# =====================================================================================================  3  MIX / MONITOR
s = d.sheet("mix_monitor", "Mix cross-fader, Volume, mix and volume followers, headphone gain divider [2,6,8,16]", "main")
b = B(s, "Mix cross-fader and mix followers (U301A/B)",
      "RV301 dual 100 kohm linear between BASS (both gangs: the bass is always centred [2]) and DAC_L / DAC_R.  CCW = bass, CW = computer.\n"
      "MIX_L / MIX_R = analog monitor bus = what the loopback ADC records [16].  DC-coupled: at most 6 mV across the pot, no wiper current (CMOS inputs).")
rv = b.U(POT2, "POT_LIN", {1: "BASS", 2: "MIX_WL", 3: "DAC_L", "MP": GND}, prefix="RV")
b.U(POT2, "POT_LIN", {4: "BASS", 5: "MIX_WR", 6: "DAC_R"}, unit=2, ref=rv, bom=False)
b.R("1M", "MIX_WL", GND); b.R("1M", "MIX_WR", GND)
b.quad("OPA1679", ("MIX_WL", "MIX_L", "MIX_L"), ("MIX_WR", "MIX_R", "MIX_R"),
       ("VOL_WL", "VOL_L", "VOL_L"), ("VOL_WR", "VOL_R", "VOL_R"), VPB, VNB)
b.C("100n", VPB, GND); b.C("100n", VNB, GND); b.C("10u", VPB, GND); b.C("10u", VNB, GND)
b = B(s, "Volume (U301C/D) and headphone gain divider",
      "RV302 dual 50 kohm log.  VOL_L / VOL_R drive the line outputs (680 ohm) and the headphone divider.\n"
      "Divider 6.8k / 2.2k = -12.2 dB, switched at the grounded end by the panel toggle (HPG_SW_x: ground = LOW, open = HIGH).\n"
      "100 uF in the shunt leg: the DC source resistance of the amplifier input is 6.8 kohm in both positions, so the toggle makes no DC step (O13);\n"
      "shelf 0.7 Hz.  1 Mohm keeps the open end at 0 V.  Follower load: 680 ohm (line mute closed) || 9 kohm = 632 ohm.")
rv = b.U(POT2, "POT_LOG", {1: GND, 2: "VOL_WL", 3: "MIX_L", "MP": GND}, prefix="RV")
b.U(POT2, "POT_LOG", {4: GND, 5: "VOL_WR", 6: "MIX_R"}, unit=2, ref=rv, bom=False)
b.R("1M", "VOL_WL", GND); b.R("1M", "VOL_WR", GND)
for c in "LR":
    b.R("6.8k", f"VOL_{c}", f"HPG_{c}"); b.R("2.2k", f"HPG_{c}", f"HPGC_{c}"); b.C("100u", f"HPGC_{c}", f"HPG_SW_{c}")
    b.R("1M", f"HPG_SW_{c}", GND)

# =====================================================================================================  4  HEADPHONE
s = d.sheet("headphone", "Headphone amplifier NJM4556AD, supply resistors, mute, jack [5,8,9,14]", "main")
b = B(s, "Headphone amplifier, gain 1.26 (+2.0 dB), DC-coupled; LOW -10.2 dB / HIGH +2.0 dB re mix bus",
      "Rf = 6.8k + 1.8k, Rg = 33k: G = 1.261; Rf || Rg = 6.82 kohm = source resistance at the + input (bias-current offset cancels, O13).\n"
      "Output through 2 x 10 ohm in parallel (5 ohm).  Mute: back-to-back AO3400A to ground behind the 5 ohm (-39 dB), closed at power-up / power-down.\n"
      "BAV99 to the amplifier rails = ESD path for tip and ring.  HP_SN (sleeve-normal contact) opens when a plug is in -> line outputs muted [9].")
u = b.dual("NJM4556AD", ("HPG_L", "HPA_NL", "HPA_OL"), ("HPG_R", "HPA_NR", "HPA_OR"), "VHP_P", "VHP_N")
for c in "LR":
    b.C("100p", f"HPG_{c}", GND)
    b.R("6.8k", f"HPA_O{c}", f"HPA_F{c}"); b.R("1.8k", f"HPA_F{c}", f"HPA_N{c}"); b.R("33k", f"HPA_N{c}", GND)
    b.C("22p", f"HPA_O{c}", f"HPA_N{c}")
    b.R("10R", f"HPA_O{c}", f"HP_{c}"); b.R("10R", f"HPA_O{c}", f"HP_{c}")
    b.MUTE(f"HP_{c}", "MUTE_HP", f"MH{c}"); b.BAV99("VHP_N", f"HP_{c}", "VHP_P")
b.U(JACK, "NMJ6HCD2", {"T": "HP_L", "TN": None, "R": "HP_R", "RN": None, "S": GND, "SN": "HP_SN"}, prefix="J")
b = B(s, "Amplifier supply: 100 ohm / 1 W (4 x 100 ohm 1206, 2 in series x 2 in parallel) and 470 uF per rail",
      "From the LC-filtered raw rails, ahead of the capacitance multipliers.  The resistors bound the power that can enter the stage:\n"
      "at most V^2 / 4R = 205 mW + 185 mW for any load, signal, short or mono plug (docs/04_schematic_notes.md section 6).\n"
      "Worst case per 1206 resistor: 0.13 W of its 0.25 W.")
for rail, mid in (("VRAW_P", "VHP_PM"), ("VRAW_N", "VHP_NM")):
    out = "VHP_P" if rail == "VRAW_P" else "VHP_N"
    b.R("100R 1206", rail, mid); b.R("100R 1206", rail, mid); b.R("100R 1206", mid, out); b.R("100R 1206", mid, out)
b.CP("470u", "VHP_P", GND); b.C("100n", "VHP_P", GND); b.CP("470u", GND, "VHP_N"); b.C("100n", "VHP_N", GND)
b.FLAG("VHP_P"); b.FLAG("VHP_N")

# =====================================================================================================  5  OUTPUTS
s = d.sheet("outputs", "Line outputs L/R with mute, DI output (XLR) with ground lift [10,12,14,33]", "main")
for c in "LR":
    b = B(s, f"Line output {c}: 680 ohm build-out, mute shunt, impedance-balanced TRS (TS compatible)",
          "Tip = VOL through 680 ohm, ring = 680 ohm to ground, sleeve = ground (A10).  Mute pair behind the 680 ohm: -82 dB.\n"
          "BAV99 to the rails + 100 pF: ESD and RF.  2.1 Vrms (+8.7 dBu) at digital full scale, +14.5 dBu maximum into 10 kohm.")
    b.R("680R", f"VOL_{c}", f"LINE_{c}"); b.MUTE(f"LINE_{c}", "MUTE_LINE", f"ML{c}"); b.BAV99(VNB, f"LINE_{c}", VPB)
    b.C("100p", f"LINE_{c}", GND); b.R("680R", f"LINE_{c}_RING", GND)
    b.U(JACK, "PJ611C", {"T": f"LINE_{c}", "TN": None, "R": f"LINE_{c}_RING", "RN": None, "S": GND, "SN": None}, prefix="J")
b = B(s, "DI output: passive -20.8 dB from the buffer (before pad and Gain), 183 ohm per leg, impedance-balanced, phantom tolerant [12]",
      "1.5k / (2 x 300 ohm in parallel) = -20.8 dB, + 47 ohm.  Cold leg: the same impedances to ground.  47 uF / 63 V block +48 V phantom\n"
      "(+ towards the XLR pin); -3 dB at 4.3 Hz into a 1.2 kohm microphone input.  47 ohm and the two 300 ohm share the charge of a shorted,\n"
      "phantom-charged capacitor (54 mJ).  SW501 opens XLR pin 1 (ground lift); 10 nF stays for RF.  Shell = ground.\n"
      "ESD on pins 2 / 3 (review M-9, [33]): two BAV99 per pin, each used as two diodes in series: one to ground (conducts below -1.2 V),\n"
      "one to DI_CLP, a 50 nF / 100 V reservoir (2 x 100 nF in series, 10 Mohm each) that floats up to the phantom voltage: nothing conducts\n"
      "with +48 V on the pins or with the 0.56 V peak of the largest signal.")
b.R("1.5k", "BUF_OUT", "DI_X"); b.R("300R", "DI_X", GND); b.R("300R", "DI_X", GND); b.R("47R", "DI_X", "DI_HX")
b.CP("47u 63V", "DI_HOT", "DI_HX"); b.R("100k", "DI_HOT", GND); b.C("100p", "DI_HX", GND)   # behind the 47 uF: no phantom voltage on the 50 V part (review R2-5, C-102)
b.BAV99("DI_HOT", None, "DI_CLP"); b.BAV99(GND, None, "DI_HOT")
b.R("1.5k", "DI_Y", GND); b.R("300R", "DI_Y", GND); b.R("300R", "DI_Y", GND); b.R("47R", "DI_Y", "DI_CX")
b.CP("47u 63V", "DI_COLD", "DI_CX"); b.R("100k", "DI_COLD", GND); b.C("100p", "DI_CX", GND)
b.BAV99("DI_COLD", None, "DI_CLP"); b.BAV99(GND, None, "DI_COLD")
b.C("100n", "DI_CLP", "DI_CLM"); b.C("100n", "DI_CLM", GND); b.R("10M", "DI_CLP", "DI_CLM"); b.R("10M", "DI_CLM", GND)
b.U("Connector_Audio:NC3MAAH", "XLR", {1: "DI_PIN1", 2: "DI_HOT", 3: "DI_COLD", "G": GND}, prefix="J")
b.U("Switch:SW_SPDT", "SW_SLIDE", {2: "DI_PIN1", 1: GND, 3: None}, prefix="SW")
b.C("10n", "DI_PIN1", GND)

# =====================================================================================================  6  USB AUDIO
s = d.sheet("usb_audio", "USB audio: RP2040, 2 x PCM1808 ADC with input dividers and clamps, PCM5102A DAC [15,16,17]", "main")
b = B(s, "ADC input dividers, coupling and pin clamps (ch 1 BASS, ch 2 BUF_OUT, ch 3 / 4 MIX_L / MIX_R)",
      "6.2k / (5.6k || 60k ADC) = 0.452: 0 dBFS = 3.316 V peak = 2.345 Vrms on BASS and the mix bus (1.0 dB above the DAC's 2.1 Vrms).\n"
      "15k / (5.6k || 60k) = 0.2545: 0 dBFS = 5.89 V peak = 4.17 Vrms (+14.6 dBu) at the buffer output (ch 2).\n"
      "2.2 uF x 63 kohm = 1.15 Hz.  100 pF C0G: RF only, the PCM1808 has its own antialias filter.\n"
      "Pin clamp (O7): one BAV99 per ADC pin to ADC_CLO (0.57 V) and ADC_CHI (4.43 V), a 1k / 6.8k / 1k divider on +5VA with 100 uF each.  The pin cannot\n"
      "leave -0.25 V ... VCC + 0.25 V (rating -0.3 V ... VCC + 0.3 V) for any overdrive, also asymmetric or after a DC jump, with at most 1.5 mA\n"
      "through the divider impedance (2.9 kohm).  Clamp current flows into the divider's lower resistors, never into the 78L05.  Reverse-biased by\n"
      ">= 0.5 V at full scale: no distortion (sim/adc_clamp.cir).")
for i, (src, pin, top) in enumerate((("BASS", "ADC1_L", "6.2k"), ("BUF_OUT", "ADC1_R", "15k"),
                                     ("MIX_L", "ADC2_L", "6.2k"), ("MIX_R", "ADC2_R", "6.2k"))):
    n = f"AD{i + 1}_N"
    b.R(top, src, n); b.R("5.6k", n, GND); b.C("100p", n, GND); b.C("2u2", pin, n); b.BAV99("ADC_CLO", pin, "ADC_CHI")
b.br()
b.R("1k", P5A, "ADC_CHI"); b.R("6.8k", "ADC_CHI", "ADC_CLO"); b.R("1k", "ADC_CLO", GND)
b.C("100u", "ADC_CHI", GND); b.C("100u", "ADC_CLO", GND)
b = B(s, "2 x PCM1808 ADC: slave mode, I2S 24 bit, 256 fs system clock from the RP2040",
      "MD1 = MD0 = 0: slave; FMT = 0: I2S.  VCC = +5VA (78L05): the full scale is 0.6 x VCC and must not follow VBUS.  VDD = +3V3.\n"
      "U601: L = bass after Gain (capture ch 1), R = bass at the buffer (ch 2).  U602: L / R = analog monitor mix (ch 3 / 4).")
for k, (inl, inr) in enumerate((("ADC1_L", "ADC1_R"), ("ADC2_L", "ADC2_R")), start=1):
    b.U("bassface:PCM1808", "PCM1808", {13: inl, 14: inr, 1: f"ADC{k}_VREF", 3: P5A, 2: GND, 4: P33AD, 5: GND,
                                         6: "I2S_MCLK", 8: "I2S_BCK", 7: "I2S_LRCK", 9: f"ADC{k}_DO", 10: GND, 11: GND, 12: GND})
    b.C("100n", f"ADC{k}_VREF", GND); b.C("10u", f"ADC{k}_VREF", GND)
    b.C("100n", P5A, GND); b.C("10u", P5A, GND); b.C("100n", P33AD, GND)
    b.R("33R", f"ADC{k}_DO", f"I2S_DO{k}")
b = B(s, "PCM5102A DAC: hardware mode, PLL from BCK, ground-centred 2.1 Vrms outputs",
      "All three supplies on +3V3A (own regulator behind an RC filter).  SCK = GND: the DAC makes its clocks from BCK.\n"
      "Output filter 47 ohm + 3.3 nF (1 MHz): 47 ohm is the source impedance at the computer end of the Mix pot (bleed -66 dB).\n"
      "10 kohm from DAC_L / DAC_R to ground define the computer end of the Mix pot while the DAC has no clocks (review M-7).\n"
      "XSMT: low = soft mute.  High (0.96 x DVDD through 1 kohm / 22 kohm) only if the RP2040 drives it AND the supervisor is not muting\n"
      "(U802B, open collector, through a Schottky); with GPIO15 floating, 22 kohm holds it low against the Schottky's leakage (review M-5).")
b.U("Audio:PCM5102A", "PCM5102A", {"CPVDD": P33A, "AVDD": P33A, "DVDD": P33A, "CPGND": GND, "AGND": GND, "DGND": GND, "CAPP": "DAC_CAPP",
                                   "CAPM": "DAC_CAPM", "VNEG": "DAC_VNEG", "LDOO": "DAC_LDOO", "OUTL": "DAC_OL", "OUTR": "DAC_OR",
                                   "DEMP": GND, "FLT": GND, "SCK": GND, "FMT": GND, "BCK": "I2S_BCK", "LRCK": "I2S_LRCK",
                                   "DIN": "I2S_DIN", "XSMT": "DAC_XSMT"})
b.C("2u2", "DAC_CAPP", "DAC_CAPM"); b.C("2u2", "DAC_VNEG", GND); b.C("2u2", "DAC_LDOO", GND)
b.C("100n", P33A, GND); b.C("100n", P33A, GND); b.C("100n", P33A, GND); b.C("10u", P33A, GND)
b.R("47R", "DAC_OL", "DAC_L"); b.C("3n3", "DAC_L", GND); b.R("47R", "DAC_OR", "DAC_R"); b.C("3n3", "DAC_R", GND)
b.R("1k", "MCU_XSMT", "DAC_XSMT"); b.R("22k", "DAC_XSMT", GND)
b.R("10k", "DAC_L", GND); b.R("10k", "DAC_R", GND)
b = B(s, "RP2040 USB audio bridge (TinyUSB UAC2, 4 in / 2 out, 24 bit / 48 kHz), flash, 12 MHz crystal",
      "I2S clock master: system clock 61.44 MHz; GPIO21 (clock output) = MCLK 12.288 MHz, GPIO10 = BCK 3.072 MHz, GPIO11 = LRCK 48 kHz (PIO).\n"
      "GPIO12 / 13 = ADC data, GPIO14 = DAC data, GPIO15 = DAC un-mute.  X601 + R6xx (not fitted): option for a 12.288 MHz oscillator (C-006).\n"
      "BOOT: short TP601 to TP602 (GND) while plugging in -> ROM USB bootloader; normal updates use DFU detach (A02).")
gp = {f"GPIO{i}": None for i in range(26)}
gp.update({"GPIO26/ADC0": None, "GPIO27/ADC1": None, "GPIO28/ADC2": None, "GPIO29/ADC3": None})
gp.update({"GPIO20": "MCU_GPIN0", "GPIO0": "UART_TX", "GPIO1": "UART_RX", "GPIO10": "MCU_BCK", "GPIO11": "MCU_LRCK",
           "GPIO12": "I2S_DO1", "GPIO13": "I2S_DO2", "GPIO14": "MCU_DIN", "GPIO15": "MCU_XSMT", "GPIO21": "MCU_MCLK"})
gp.update({"IOVDD": P33, "DVDD": "+1V1", "VREG_VIN": P33, "VREG_VOUT": "+1V1", "USB_VDD": P33, "ADC_AVDD": P33, "GND": GND, "TESTEN": GND,
           "XIN": "XIN", "XOUT": "XOUT", "SWCLK": "SWCLK", "SWDIO": "SWDIO", "RUN": "RUN", "USB_DM": "MCU_DM", "USB_DP": "MCU_DP",
           "QSPI_SD0": "QSPI_SD0", "QSPI_SD1": "QSPI_SD1", "QSPI_SD2": "QSPI_SD2", "QSPI_SD3": "QSPI_SD3", "QSPI_SCLK": "QSPI_SCLK",
           "~{QSPI_SS}": "QSPI_SS"})
b.U("MCU_RaspberryPi:RP2040", "RP2040", gp)
b.U("Memory_Flash:W25Q16JVSS", "P25Q16", {1: "QSPI_SS", 2: "QSPI_SD1", 3: "QSPI_SD2", 4: GND, 5: "QSPI_SD0", 6: "QSPI_SCLK", 7: "QSPI_SD3", 8: P33})
b.U("Device:Crystal_GND24", "XTAL12", {1: "XIN", 3: "XTAL_O", 2: GND, 4: GND}, prefix="Y")
b.R("1k", "XOUT", "XTAL_O"); b.C("22p", "XIN", GND); b.C("22p", "XTAL_O", GND)
b.R("27R", "MCU_DP", "USB_DP"); b.R("27R", "MCU_DM", "USB_DM")
b.R("33R", "MCU_MCLK", "I2S_MCLK"); b.R("33R", "MCU_BCK", "I2S_BCK"); b.R("33R", "MCU_LRCK", "I2S_LRCK"); b.R("33R", "MCU_DIN", "I2S_DIN")
b.R("100k", "I2S_BCK", GND); b.R("100k", "I2S_LRCK", GND)
b.U("Oscillator:ASE-xxxMHz", "OSC", {1: P33, 2: GND, 3: "OSC_OUT", 4: P33}, prefix="X")
b.U("Device:R", "33R DNP", {1: "OSC_OUT", 2: "I2S_MCLK"}, prefix="R")
b._add("Device:R", "R", parts.P("33R DNP"), {1: "OSC_OUT", 2: "MCU_GPIN0"}, ref="R633")   # FO-1: not fitted; lets a later firmware clock the RP2040 from X601
b.R("10k", P33, "QSPI_SS"); b.R("1k", "QSPI_SS", "BOOT"); b.R("10k", P33, "RUN")
for i in range(8):
    b.C("100n", P33, GND)
b.C("1u", P33, GND); b.C("1u", "+1V1", GND); b.C("100n", "+1V1", GND); b.C("100n", "+1V1", GND); b.C("10u", P33, GND)
b.TP("BOOT", "BOOT"); b.TP(GND, "GND"); b.TP("RUN", "RUN"); b.TP("SWCLK", "SWCLK"); b.TP("SWDIO", "SWDIO")
b.TP("UART_TX", "TX"); b.TP("UART_RX", "RX")

# =====================================================================================================  7  POWER
s = d.sheet("power", "USB-C sink, inrush soft switch, 3.3 V, boost + inverter, capacitance multipliers, +5VA [18,19,20,21,33]", "main")
b = B(s, "USB-C receptacle (sink), ESD, polyfuse, ferrite, inrush soft switch",
      "5.1 kohm Rd on CC1 and on CC2.  USBLC6-2 on D+ / D- and VBUS.  Two polyfuses 0.75 A in parallel (1.5 A hold, 3.0 A trip at 25 C, 45 ... 145 mohm): faults on the board only.\n"
      "FB701 || FB704 = 2 x BLM18PG121 power bead, 2 A / 50 mohm each: 4 A, above the 3 A trip current of the fuse pair (R2-1) (the 0.5 A bead of the raw rails must not be used here: review B-1).\n"
      "Directly on VBUS at plug-in: 0.1 + 4.7 uF + the gate network = 4.9 uF (USB limit 10 uF).  Everything else sits behind Q701:\n"
      "1 uF gate-source keeps it off at the plug-in step (VGS 0.24 V), 1 Mohm / 47 nF (gate-drain) then ramp +5V in about 0.2 s with at most\n"
      "60 mA (O1, sim/inrush.cir).  D701 empties the gate network when the plug is pulled, so the next plug-in is soft again.\n"
      "Shell = GND (one ground net, A09).")
b.R("5.1k", "CC1", GND); b.R("5.1k", "CC2", GND)
b.U("Connector:USB_C_Receptacle_USB2.0_16P", "USBC", {"VBUS": "VBUS", "GND": GND, "CC1": "CC1", "CC2": "CC2", "D+": "USB_DP", "D-": "USB_DM",
                                                       "SBU1": None, "SBU2": None, "SHIELD": GND}, prefix="J")
b.U("Power_Protection:USBLC6-2SC6", "USBLC6", {1: "USB_DP", 6: "USB_DP", 3: "USB_DM", 4: "USB_DM", 2: GND, 5: "VBUS"})
b.C("100n", "VBUS", GND); b.U("Device:Polyfuse", "PTC", {1: "VBUS", 2: "VBUS_F"}, prefix="F"); b.U("Device:Polyfuse", "PTC", {1: "VBUS", 2: "VBUS_F"}, prefix="F")
b.L("FBP", "VBUS_F", "+5V_IN")
# second bead in parallel (pcb phase, review R2-1, C-101): 2 x 2 A covers the 3 A trip current of the polyfuse pair; own number so nothing is renumbered
b._add("Device:FerriteBead", "FB", parts.P("FBP"), {1: "VBUS_F", 2: "+5V_IN"}, ref="FB704")
b.C("4u7", "+5V_IN", GND)
b.PMOS("SS_G", P5, "+5V_IN"); b.C("1u", "+5V_IN", "SS_G"); b.C("47n", "SS_G", P5); b.R("1M", "SS_G", GND); b.D("1N4148W", GND, "SS_G")
b.FLAG("VBUS"); b.FLAG(P5); b.FLAG(GND)
b = B(s, "3.3 V regulators (XC6206P332): +3V3 for RP2040, flash and ADC logic; +3V3A for the DAC",
      "+3V3: 61 mA worst case -> 119 mW at 5.25 V (SOT-23: 250 mW, 187 mW at 50 C).  +3V3A: 32 mA -> 55 mW, behind 4.4 ohm + 100 uF (O6).\n"
      "No switching regulator on the 3.3 V side: one switching frequency in the whole product [21].")
b.U("Regulator_Linear:XC6206PxxxMR", "XC6206", {"VI": P5, "GND": GND, "VO": P33}); b.C("1u", P5, GND); b.C("1u", P33, GND)
b.R("2.2R", P5, "V3A_M"); b.R("2.2R", "V3A_M", "V3A_IN"); b.C("100u", "V3A_IN", GND)
b.U("Regulator_Linear:XC6206PxxxMR", "XC6206", {"VI": "V3A_IN", "GND": GND, "VO": P33A}); b.C("1u", P33A, GND)
b.FLAG("V3A_IN")
b = B(s, "Boost converter TPS61085, 1.2 MHz, +9.05 V, and diode-capacitor inverter on the switch node",
      "VBOOST = 1.238 V x (1 + 82k / 13k) = 9.05 V (+/-2.4 % with 1 % resistors).  FREQ = high: 1.2 MHz, 10 uH.  Compensation 13k + 3.3 nF (datasheet).\n"
      "Start-up: SS = 1 uF ramps the current limit over about 50 ms; 82 kohm + 470 nF across the upper feedback resistor let VBOOST rise from\n"
      "5.1 V to 9.05 V with tau = 77 ms, so the four 470 uF reservoirs charge without an input-current peak (371 mA worst case, sim/startup.cir).\n"
      "Inverter: 4.7 uF flying capacitor, 2 x B5819W -> about -8.6 V under load.  Each raw rail: ferrite + 2 x 10 uF.\n"
      "Fixed-frequency PWM down to about 4 mA of load, pulse skipping below (datasheet 8.1); the load here is never below 50 mA (R-M4).")
b.U("Regulator_Switching:TPS61085DGK", "TPS61085", {"VIN": P5, "EN": "BOOST_EN", "FREQ": P5, "SS": "BOOST_SS", "GND": GND,
                                                     "SW": "BOOST_SW", "FB": "BOOST_FB", "COMP": "BOOST_COMP"})
b.C("10u", P5, GND); b.C("1u", P5, GND)
b.R("100k", P5, "BOOST_EN"); b.C("1u", "BOOST_SS", GND); b.R("13k", "BOOST_COMP", "BOOST_CC"); b.C("3n3", "BOOST_CC", GND)
b.L("L10u", P5, "BOOST_SW"); b.D("B5819W", "BOOST_SW", "VBOOST"); b.C("10u", "VBOOST", GND); b.C("10u", "VBOOST", GND)
b.R("82k", "VBOOST", "BOOST_FB"); b.R("13k", "BOOST_FB", GND); b.R("82k", "VBOOST", "BOOST_FF"); b.C("470n", "BOOST_FF", "BOOST_FB")
b.L("FB", "VBOOST", "VRAW_P"); b.C("10u", "VRAW_P", GND); b.C("10u", "VRAW_P", GND)
b.C("4u7 25V", "BOOST_SW", "PUMP_X"); b.D("B5819W", "PUMP_X", GND); b.D("B5819W", "VPUMP_N", "PUMP_X"); b.C("10u", GND, "VPUMP_N")
b.L("FB", "VPUMP_N", "VRAW_N"); b.C("10u", GND, "VRAW_N"); b.C("10u", GND, "VRAW_N")
b.FLAG("VRAW_P"); b.FLAG("VRAW_N"); b.TP("VRAW_P", "VRAW+"); b.TP("VRAW_N", "VRAW-")
b = B(s, "Capacitance multipliers -> +8V2 / -7V8, +5VA regulator, mute hold-up supply",
      "Base filter 220 ohm + 470 uF = 1.5 Hz; rails ramp with 0.1 s (soft start, no thump).  Load 20 ... 45 mA: +8.27 V / -7.9 V nominal,\n"
      "+7.9 V / -7.5 V at the low end (boost -2.4 %, 0 C, maximum load, minimum hFE) (O6, O14).\n"
      "+5VA: CJ78L05 fed from the raw rail through 33 ohm (not from +8V2: its 25 mA would double the multiplier's load and drop).\n"
      "V_HOLD: 1N4148W + 1 kohm + 470 uF from the raw rail: gate supply of the mute switches, alive for seconds after the rails are gone.")
b.R("220R", "VRAW_P", "CM_BP"); b.CP("470u", "CM_BP", GND); b.NPN("CM_BP", "VRAW_P", VP); b.C("10u", VP, GND); b.C("10u", VP, GND)
b.R("220R", "VRAW_N", "CM_BN"); b.CP("470u", GND, "CM_BN"); b.PNP("CM_BN", "VRAW_N", VN); b.C("10u", GND, VN); b.C("10u", GND, VN)
b.R("33R", "VRAW_P", "V5A_IN"); b.C("10u", "V5A_IN", GND)
b.U("Regulator_Linear:L78L05_SOT89", "78L05", {"IN": "V5A_IN", "GND": GND, "OUT": P5A}); b.C("10u", P5A, GND); b.C("100n", P5A, GND)
b.D("1N4148W", "VRAW_P", "V_HOLD"); b.R("1k", "V_HOLD", "V_HOLD_C"); b.CP("470u", "V_HOLD_C", GND); b.C("100n", "V_HOLD", GND)
b.FLAG(VP); b.FLAG(VN); b.FLAG("V5A_IN"); b.FLAG("V_HOLD")
b.TP(VP, "+8V2"); b.TP(VN, "-7V8"); b.TP(P5A, "+5VA"); b.TP(P33, "+3V3"); b.TP(P33A, "+3V3A"); b.TP(P5, "+5V"); b.TP(GND, "GND")
b.TP(GND, "GND spring (option)")
b = B(s, "Star points: net ties (copper only, no part) where the branch nets leave their rails",
      "+5V_L: comparators, supervisor, panel LEDs (their currents return to the source, not through the analog supply area).  +8V2_B / -7V8_B: monitor\n"
      "op-amp U301, line clamps, mute bias, taken at the capacitance multiplier outputs.  +5VA_M: meter thresholds.  +3V3_AD: ADC logic supply.\n"
      "Only the consumers that stand together at each source use the split power plane (In2.Cu); every branch is one track from its tie [21, 25].")
b.TIE(P5, P5L); b.TIE(VP, VPB); b.TIE(VN, VNB); b.TIE(P5A, P5AM); b.TIE(P33, P33AD); b.TIE(VN, "-7V8_C")
for n in (P5L, VPB, VNB, P5AM, P33AD, "-7V8_C"):
    b.FLAG(n)

# =====================================================================================================  8  SUPERVISOR
s = d.sheet("supervisor", "Supervisor: VBUS monitor, power-up delay, mute drivers, headphone detect, DAC mute [9,14,19]", "main")
b = B(s, "VBUS monitor, power-up delay, line-mute logic (U801, U802 LM393; reference CJ431 2.495 V)",
      "U801A: PWR_BAD_N low when +5V < 3.89 V (falling), released above 4.13 V (rising); hysteresis 470 kohm.  At the connector add 0.1 ... 0.2 V (R-M9).\n"
      "PWR_BAD_N empties the delay capacitor (1 uF) in < 0.5 ms.  U801B: RUN_N low 1.0 s after +5V is good (1.47 Mohm x 1 uF).\n"
      "U802B: MUTE_N = not RUN: pulls DAC_XSMT low (Schottky) and holds the line delay at 0.  U802A: RUN_LINE_N low 70 ms after RUN,\n"
      "and only while no headphone plug is in (HP_SN open -> Q805 empties the 100 nF).  All outputs are open collectors: OFF = muted,\n"
      "so a dead or browned-out comparator supply mutes.")
b.R("1.2k", P5L, "VREF"); b.REF431("VREF", "VREF", GND)
b.R("33k", P5L, "VB_DIV"); b.R("56k", "VB_DIV", GND); b.C("10n", "VB_DIV", GND); b.R("470k", "VB_DIV", "PWR_BAD_N")
b.R("100k", P5L, "PWR_BAD_N")
b.R("1M", P5L, "DLY_A"); b.R("470k", "DLY_A", "DLY"); b.C("1u", "DLY", GND); b.R("100R", "DLY", "DLY_D"); b.D("1N4148W", "DLY_D", "PWR_BAD_N")
b.dual("LM393", ("VB_DIV", "VREF", "PWR_BAD_N"), ("VREF", "DLY", "RUN_N"), P5L, GND)
b.dual("LM393", ("VREF", "LDLY", "RUN_LINE_N"), ("DLY", "VREF", "MUTE_N"), P5L, GND)
b.C("100n", P5L, GND); b.C("100n", P5L, GND)
b.R("100k", P5L, "MUTE_N"); b.D("B5819W", "DAC_XSMT", "MUTE_N"); b.D("1N4148W", "LDLY", "MUTE_N")
b.R("1M", P5L, "LDLY"); b.C("100n", "LDLY", GND)
b.R("100k", P5L, "HP_SN"); b.C("100n", "HP_SN", GND); b.R("100k", "HP_SN", "HPS_B"); b.R("1k", "LDLY", "LDLY_Q"); b.NPN("HPS_B", "LDLY_Q", GND)
b.TP("PWR_BAD_N", "PWR_BAD"); b.TP("RUN_N", "RUN_N"); b.TP("RUN_LINE_N", "RUN_LINE")
b = B(s, "Mute drivers: MUTE_HP and MUTE_LINE (+8.3 V = muted, -7.8 V = open)",
      "Default state is MUTED: Q801 / Q803 are turned on by 220 kohm to ground as soon as V_HOLD exists (from the first millisecond after plug-in,\n"
      "and for seconds after power is lost).  Un-muting needs an active comparator output (RUN_N, RUN_LINE_N) that turns on Q802 / Q804,\n"
      "which short the driver's base to its emitter.  Open: the driver line is pulled to -7V8 through 1 Mohm, so the isolating diode of every\n"
      "mute pair stays reverse-biased for any signal swing and the gates float with their sources (O4, sim/mute.cir).  Hold-up drain 0.1 mA.")
for drv, run, q in (("MUTE_HP", "RUN_N", "MH"), ("MUTE_LINE", "RUN_LINE_N", "ML")):
    b.PNP(f"{q}_B", drv, "V_HOLD"); b.R("220k", f"{q}_B", GND); b.R("1M", drv, VNB)
    b.PNP(f"{q}_I", f"{q}_B", "V_HOLD"); b.R("1M", "V_HOLD", f"{q}_I"); b.R("220k", f"{q}_I", run)
b.TP("MUTE_HP", "MUTE_HP"); b.TP("MUTE_LINE", "MUTE_LINE")

# =====================================================================================================  9  FRONT PANEL
s = d.sheet("front_panel", "Front panel connector J901 (main board) and the parts on the front panel PCB: toggles, LEDs [O8]", "main")
b = B(s, "Panel connector 2 x 7, 1.27 mm: right-angle header J901 on the main board, socket J902 on the panel PCB",
      "Pin n of J901 = pin n of J902.  1 PAD_SW | 2 GND | 3 GND | 4 HPG_SW_L | 5 HPG_SW_R | 6 GND | 7 GND | 8 +5V | 9 CONN_LED_K | 10 ... 14 LED1 ... LED5.\n"
      "Every audio pin has only ground pins as neighbours; a full ground / supply column separates them from the LED lines (O8).\n"
      "All three audio lines are the GROUNDED ends of shunt resistors: ground when the function is on, an open stub behind 330 ohm / 2.2 kohm when off.")
pins = {1: "PAD_SW", 2: GND, 3: GND, 4: "HPG_SW_L", 5: "HPG_SW_R", 6: GND, 7: GND, 8: P5L, 9: "CONN_LED_K",
        10: "LED1_K", 11: "LED2_K", 12: "LED3_K", 13: "LED4_K", 14: "LED5_K"}
CONN = "Connector_Generic:Conn_02x07_Odd_Even"
b.U(CONN, "HDR14", pins, prefix="J")
b.U(CONN, "SKT14", pins, prefix="J")
b = B(s, "On the front panel PCB (hand-soldered, not on the main board): pad toggle, headphone-gain toggle, meter and connected LEDs",
      "SW901 (SPDT): PAD_SW to ground = -10 dB pad.  SW902 (DPDT): HPG_SW_L / R to ground = LOW (-10 dB), open = HIGH (+2 dB).\n"
      "Silver contacts (Dailywell code Q): acceptable here because each contact only grounds a >= 330 ohm shunt leg (R-M10).\n"
      "D901 ... D903 green (-36 / -24 / -12 dBFS), D904 orange (-6), D905 red (-1, held 0.7 s), D906 green (instrument connected).\n"
      "Reverse-mount 1206 LEDs on the inside of the panel, shining through 2 mm holes.  Panel ground copper joins GND through the pot bushings.")
b.U("Switch:SW_SPDT", "SW_SPDT", {2: GND, 1: "PAD_SW", 3: None}, prefix="SW")
sw = b.U("Switch:SW_DPDT_x2", "SW_DPDT", {2: GND, 1: "HPG_SW_L", 3: None}, prefix="SW")
b.U("Switch:SW_DPDT_x2", "SW_DPDT", {5: GND, 4: "HPG_SW_R", 6: None}, unit=2, ref=sw, bom=False)
for n, col in ((1, "LED_G"), (2, "LED_G"), (3, "LED_G"), (4, "LED_O"), (5, "LED_R")):
    b.LED(col, P5L, f"LED{n}_K")
b.LED("LED_G", P5L, "CONN_LED_K")

if __name__ == "__main__":
    d.write()
    print("sheets:", [(s.name, s.paper) for s in d.sheets])
    print("components:", len(d.bom), " nets:", len(d.netlist))
