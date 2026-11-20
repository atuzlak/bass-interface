#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - part table (value -> LCSC / MPN / footprint).

Resistors are UNI-ROYAL 0603WAF (1 %, JLCPCB Basic where the value is a Basic part); everything else is
listed explicitly.  `parts_db.json` is the snapshot of the JLCPCB library for every LCSC code used
(written by `python resolve_parts.py`, which uses support/jlc_parts.py).
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "parts_db.json"
DB = json.loads(DB_PATH.read_text()) if DB_PATH.exists() else {}
WANTED_R = set()

FP = dict(
    R0603="Resistor_SMD:R_0603_1608Metric", R0805="Resistor_SMD:R_0805_2012Metric",
    C0603="Capacitor_SMD:C_0603_1608Metric", C0805="Capacitor_SMD:C_0805_2012Metric",
    C1206="Capacitor_SMD:C_1206_3216Metric", CE10="Capacitor_SMD:CP_Elec_10x10.5",
    SOT23="Package_TO_SOT_SMD:SOT-23", SOT235="Package_TO_SOT_SMD:SOT-23-5", SOT236="Package_TO_SOT_SMD:SOT-23-6",
    SOIC8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", SOIC14="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    SOD123="Diode_SMD:D_SOD-123", SMA="Diode_SMD:D_SMA", LED0603="LED_SMD:LED_0603_1608Metric",
    L0603="Inductor_SMD:L_0603_1608Metric",
)


def r_code(ohms):
    """UNI-ROYAL 4-digit resistance code"""
    if ohms == 0:
        return "0000"
    if ohms < 10:
        return f"{round(ohms * 100):03d}K"
    if ohms < 100:
        return f"{round(ohms * 10):03d}J"
    e = 0
    v = ohms
    while v >= 1000:
        v /= 10
        e += 1
    return f"{round(v):03d}{e}"


def r_ohms(val):
    m = re.fullmatch(r"([\d.]+)([RkM]?)", val)
    return float(m.group(1)) * {"": 1, "R": 1, "k": 1e3, "M": 1e6}[m.group(2)]


# explicit resistors that are not 0603WAF 1 %
R_SPECIAL = {
    "150k 0.1%": ("C326734", FP["R0603"]),   # YAGEO RT0603BRD07150KL
    "18k 0.1%": ("C309650", FP["R0603"]),    # YAGEO RT0603BRD0718KL
    "0R 0805": ("C17477", FP["R0805"]),
}


def R(val):
    if val in R_SPECIAL:
        code, fp = R_SPECIAL[val]
        return part(code, val, fp)
    mpn = f"0603WAF{r_code(r_ohms(val))}T5E"
    WANTED_R.add(mpn)
    code = DB.get("_r", {}).get(mpn)
    return part(code, val, FP["R0603"], mpn=mpn)


# key: (LCSC, value text, footprint)
TABLE = {
    # ---- capacitors
    "100n": ("C14663", "100n 50V X7R", FP["C0603"]),
    "1u": ("C15849", "1u 50V X5R", FP["C0603"]),
    "2u2": ("C23630", "2u2 16V X5R", FP["C0603"]),
    "4u7": ("C19666", "4u7 16V X5R", FP["C0603"]),
    "10u": ("C15850", "10u 25V X5R", FP["C0805"]),
    "10u 6V3": ("C19702", "10u 10V X5R", FP["C0603"]),
    "100u 6V3": ("C15008", "100u 6V3 X5R", FP["C1206"]),
    "4u7 25V": ("C1779", "4u7 25V X5R", FP["C0805"]),
    "10n": ("C57112", "10n 50V X7R", FP["C0603"]),
    "1n": ("C1588", "1n 50V X7R", FP["C0603"]),
    "33n": ("C21117", "33n 50V X7R", FP["C0603"]),
    "470n": ("C1623", "470n 25V X7R", FP["C0603"]),
    "47n": ("C1622", "47n 50V X7R", FP["C0603"]),
    "470p": ("C1620", "470p 50V X7R", FP["C0603"]),
    "220p": ("C1603", "220p 50V X7R", FP["C0603"]),
    "100p": ("C14858", "100p 50V C0G", FP["C0603"]),
    "47p": ("C1671", "47p 50V C0G", FP["C0603"]),
    "22p": ("C1653", "22p 50V C0G", FP["C0603"]),
    "15p": ("C1644", "15p 50V C0G", FP["C0603"]),
    "100n C0G": ("C97946", "100n 50V C0G", FP["C1206"]),
    "4n7 C0G": ("C85980", "4n7 50V C0G", FP["C0603"]),
    "18p": ("C1647", "18p 50V C0G", FP["C0603"]),
    "470u": ("C2895277", "470u 25V", FP["CE10"]),
    "100u 63V": ("C51953411", "100u 63V", FP["CE10"]),
    # ---- semiconductors
    "OPA1678": ("C2863133", "OPA1678IDGKR", "Package_SO:VSSOP-8_3x3mm_P0.65mm"),   # SOIC version C192421: stock fell to 12 on 2026-11-18
    "OPA1692": ("C2060550", "OPA1692IDR", FP["SOIC8"]),
    "OPA1622": ("C2876559", "OPA1622IDRCR", "Package_SON:Texas_S-PVSON-N10_ThermalVias"),
    "TLV9304": ("C2873295", "TLV9304IDR", FP["SOIC14"]),
    "LM393": ("C7955", "LM393DR2G", FP["SOIC8"]),
    "CJ431": ("C3113", "CJ431", FP["SOT23"]),
    "MMBT3904": ("C20526", "MMBT3904", FP["SOT23"]),
    "2SC3326": ("C27829", "2SC3326-B", FP["SOT23"]),
    "MMBFJ113": ("C891686", "MMBFJ113", FP["SOT23"]),
    "2N7002": ("C8545", "2N7002", FP["SOT23"]),
    "AO3401A": ("C15127", "AO3401A", FP["SOT23"]),
    "1N4148W": ("C81598", "1N4148W", FP["SOD123"]),
    "B5819W": ("C8598", "B5819W", FP["SOD123"]),
    "SS14": ("C2480", "SS14", FP["SMA"]),
    "BZT52C5V1": ("C173407", "BZT52C5V1", FP["SOD123"]),
    "LED_R": ("C2286", "red KT-0603R", FP["LED0603"]),
    "LED_W": ("C2290", "white KT-0603W", FP["LED0603"]),
    "LED_G": ("C84267", "green NCD0603G1", FP["LED0603"]),
    "LED_Y": ("C165983", "amber BL-HJC36G-AV", FP["LED0603"]),
    "RP2040": ("C2040", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm"),
    "W25Q16": ("C131025", "W25Q16JVSSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm"),
    "PCM1865": ("C181312", "PCM1865DBTR", "Package_SO:TSSOP-30_4.4x7.8mm_P0.5mm"),
    "PCM5102A": ("C107671", "PCM5102APWR", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"),
    "TPS61085": ("C113659", "TPS61085DGKR", "Package_SO:VSSOP-8_3x3mm_P0.65mm"),
    "TPS7A39": ("C2685819", "TPS7A3901DSCR", "Package_SON:Texas_DSC0010J_ThermalVias"),
    "LP5907": ("C80670", "LP5907MFX-3.3", FP["SOT235"]),
    "TPS2553": ("C55266", "TPS2553DBVR", FP["SOT236"]),
    "USBLC6": ("C7519", "USBLC6-2SC6", FP["SOT236"]),
    # ---- magnetics, crystals
    "L22u": ("C83472", "22uH SWPA4030S220MT", "bassface_ee:IND-SMD_L4.0-W4.0_SLW4010S"),
    "FB": ("C14709", "BLM18PG121SN1D", FP["L0603"]),
    "XTAL12": ("C9002", "12MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    "XTAL24": ("C70568", "24.576MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    # ---- electromechanical
    "USBC": ("C165948", "TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    "NMJ6HCD2": ("C368502", "NMJ6HCD2", "Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal"),
    "ACJS": ("C4991596", "ACJS-MHOM", "bassface:Jack_6.35mm_Amphenol_ACJS-MHOM_Horizontal"),
    "XLR": ("C368463", "NC3MAAH", "Connector_Audio:Jack_XLR_Neutrik_NC3MAAH_Horizontal"),
    "POT_GAIN": ("C470448", "10k lin RK09L1140A2U", "Potentiometer_THT:Potentiometer_Alps_RK09L_Single_Vertical"),
    "POT_MIX": ("C380211", "2x10k lin RK09L1240A12", "Potentiometer_THT:Potentiometer_Alps_RK09L_Double_Vertical"),
    "POT_VOL": ("C470488", "2x10k log RK09L12D0A1T", "Potentiometer_THT:Potentiometer_Alps_RK09L_Double_Vertical"),
    "SW_SPDT": ("C908280", "2MS1T1B1M2QES", "bassface_ee:SW-TH_2MS1T1B1M2QES-5"),
    "SW_DPDT": ("C908282", "2MD1T1B1M2QES", "bassface_ee:SW-TH_2MD1T1B1M2QES-5"),
    # planned part since 2026-11-18 (C908282: 5 in stock): on-off-on, same footprint; centre and one end = Low
    "SW_DPDT3": ("C908283", "2MD3T1B1M2QES (on-off-on)", "bassface_ee:SW-TH_2MD1T1B1M2QES-5"),
    "SW_SLIDE": ("C393937", "SK12D07VG4", "bassface_ee:SW-TH_SK12D07VG4"),
    # board-to-board: two identical 24-pin 1.0 mm FFC connectors, bottom contact, drawer lock (PCB phase, D-081)
    "FFC24": ("C262726", "AFA07-S24FCA-00", "bassface_ee:FPC-SMD_P1.00-24P_LCS-XJ-H2.5"),
}


def part(code, value, fp, mpn=None):
    info = DB.get(code or "", {})
    return dict(Value=value, Footprint=fp, LCSC=code or "TBD", MPN=info.get("mpn") or mpn or "",
                Manufacturer=info.get("manufacturer") or "", JLC_Library=info.get("library") or "")


def P(key):
    code, value, fp = TABLE[key]
    return part(code, value, fp)
