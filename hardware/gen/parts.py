#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 (cost-first revision) - part table (value -> LCSC / MPN / footprint / assembly).

Resistors are UNI-ROYAL 0603WAF (1 %, JLCPCB Basic for every value used here); everything else is listed explicitly.
`parts_db.json` is the snapshot of what is known about every LCSC code used:
  - source "architecture snapshot" / entries dated 2026-11-18: read from the JLCPCB assembly library (stock, price, library type);
  - source "public part page": part number, package and library type read from jlcpcb.com/partdetail/<code> in the schematic
    phase (2026-11-20); those pages show no stock and no price, so both are None and are re-read in the JLCPCB phase (open item O11).
Assembly classes (field "Assembly" on every symbol):
  SMD   = "JLCPCB SMD (Economic PCBA)"            machine-assembled on the main board
  THT   = "hand-soldered THT"                     loose LCSC part, soldered by hand on the main board (A30)
  PANEL = "hand-soldered, front panel PCB"        loose LCSC part on the front panel PCB (not on the main board)
  DNP   = "not fitted (DNP)"
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "parts_db.json"
DB = json.loads(DB_PATH.read_text()) if DB_PATH.exists() else {}
WANTED_R = set()

SMD, THT, PANEL, DNP = ("JLCPCB SMD (Economic PCBA)", "hand-soldered THT", "hand-soldered, front panel PCB", "not fitted (DNP)")

FP = dict(
    R0603="Resistor_SMD:R_0603_1608Metric", R1206="Resistor_SMD:R_1206_3216Metric",
    C0603="Capacitor_SMD:C_0603_1608Metric", C0805="Capacitor_SMD:C_0805_2012Metric",
    C1206="Capacitor_SMD:C_1206_3216Metric",
    SOT23="Package_TO_SOT_SMD:SOT-23", SOT236="Package_TO_SOT_SMD:SOT-23-6", SOT89="Package_TO_SOT_SMD:SOT-89-3",
    SOIC8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", SOIC14="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    SOD123="Diode_SMD:D_SOD-123", L0805="Inductor_SMD:L_0805_2012Metric",
    LED0603="LED_SMD:LED_0603_1608Metric", LEDREV="LED_SMD:LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm",
    POT2="bassface:Potentiometer_Alps_RK09L_Double_Horizontal",   # KiCad pad pattern, stepped courtyard (pcb phase, C-105)
    NMJ="bassface:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal_Pad2.4mm",   # KiCad footprint with 2.4 mm pads (pcb phase, C-104)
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
    "100R 1206": ("C17901", FP["R1206"]),     # UNI-ROYAL 1206W4F1000T5E, 0.25 W: headphone supply resistors (2S2P = 100 ohm / 1 W)
}


def R(val):
    if val in R_SPECIAL:
        code, fp = R_SPECIAL[val]
        return part(code, val.replace(" 1206", " 0.25W 1206"), fp)
    mpn = f"0603WAF{r_code(r_ohms(val))}T5E"
    WANTED_R.add(mpn)
    code = DB.get("_r", {}).get(mpn)
    if code is None:
        raise KeyError(f"resistor value {val} ({mpn}) is not in parts_db.json: use a value that is")
    return part(code, val, FP["R0603"], mpn=mpn)


# key: (LCSC, value text, footprint, assembly)
TABLE = {
    # ---- capacitors, machine-assembled (all JLCPCB Basic)
    "100n": ("C14663", "100n 50V X7R", FP["C0603"], SMD),
    "1u": ("C15849", "1u 50V X5R", FP["C0603"], SMD),
    "2u2": ("C23630", "2u2 16V X5R", FP["C0603"], SMD),
    "4u7": ("C19666", "4u7 16V X5R", FP["C0603"], SMD),
    "4u7 25V": ("C1779", "4u7 25V X5R", FP["C0805"], SMD),
    "10u": ("C15850", "10u 25V X5R", FP["C0805"], SMD),
    "100u": ("C15008", "100u 6V3 X5R", FP["C1206"], SMD),
    "10n": ("C57112", "10n 50V X7R", FP["C0603"], SMD),
    "3n3": ("C1613", "3n3 50V X7R", FP["C0603"], SMD),
    "47n": ("C1622", "47n 50V X7R", FP["C0603"], SMD),
    "470n": ("C1623", "470n 25V X7R", FP["C0603"], SMD),
    "220p": ("C1603", "220p 50V X7R", FP["C0603"], SMD),
    "100p": ("C14858", "100p 50V C0G", FP["C0603"], SMD),
    "22p": ("C1653", "22p 50V C0G", FP["C0603"], SMD),
    # ---- capacitors, through-hole, hand-soldered (no feeder fee, open item O5)
    "470u": ("C43823", "470u 16V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", THT),
    "47u 63V": ("C359195", "47u 63V", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", THT),
    "100n film": ("C600429", "100n 63V film", "Capacitor_THT:C_Rect_L7.2mm_W3.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2", THT),
    # ---- semiconductors
    "OPA1679": ("C2878631", "OPA1679IDR", FP["SOIC14"], SMD),
    "TL072": ("C6961", "TL072CDT", FP["SOIC8"], SMD),
    "NJM4556AD": ("C2838125", "NJM4556AD", "Package_DIP:DIP-8_W7.62mm_Socket", THT),
    "LM393": ("C7955", "LM393DR2G", FP["SOIC8"], SMD),
    "CJ431": ("C3113", "CJ431", FP["SOT23"], SMD),
    "MMBT3904": ("C20526", "MMBT3904", FP["SOT23"], SMD),
    "SS8550": ("C8542", "SS8550", FP["SOT23"], SMD),
    "AO3400A": ("C20917", "AO3400A", FP["SOT23"], SMD),
    "AO3401A": ("C15127", "AO3401A", FP["SOT23"], SMD),
    "BAV99": ("C2500", "BAV99", FP["SOT23"], SMD),
    "1N4148W": ("C81598", "1N4148W", FP["SOD123"], SMD),
    "B5819W": ("C8598", "B5819W", FP["SOD123"], SMD),
    "RP2040": ("C2040", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", SMD),
    "P25Q16": ("C7466814", "P25Q16SH-SSH-IR", FP["SOIC8"], SMD),
    "PCM1808": ("C55513", "PCM1808PWR", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", SMD),
    "PCM5102A": ("C107671", "PCM5102APWR", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", SMD),
    "TPS61085": ("C113659", "TPS61085DGKR", "Package_SO:VSSOP-8_3x3mm_P0.65mm", SMD),
    "78L05": ("C2079", "CJ78L05", FP["SOT89"], SMD),
    "XC6206": ("C5446", "XC6206P332MR", FP["SOT23"], SMD),
    "USBLC6": ("C7519", "USBLC6-2SC6", FP["SOT236"], SMD),
    "PTC": ("C545214", "0.75A SMD1206P075TFT", "Fuse:Fuse_1206_3216Metric", SMD),
    # ---- magnetics, crystal
    "L10u": ("C38117", "10uH SWPA4030S100MT", "bassface_ee:IND-SMD_L4.0-W4.0_SLW4010S", SMD),
    "FB": ("C1017", "600R@100MHz 0.5A GZ2012D601TF", FP["L0805"], SMD),          # raw rails only (<= 0.2 A)
    "FBP": ("C14709", "120R@100MHz 2A 50mR BLM18PG121SN1D", "Inductor_SMD:L_0603_1608Metric", SMD),   # VBUS: carries the whole device current
    "XTAL12": ("C9002", "12MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", SMD),
    # ---- electromechanical, main board
    "USBC": ("C165948", "TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", SMD),
    "NMJ6HCD2": ("C368502", "NMJ6HCD2", FP["NMJ"], THT),
    "PJ611C": ("C309280", "PJ-611C", "bassface:Jack_6.35mm_HOOYA_PJ-611C_Horizontal", THT),
    "XLR": ("C309324", "DIN-327", "bassface:Jack_XLR_HOOYA_DIN-327_Horizontal", THT),
    "POT_LOG": ("C470474", "2x50k log (15A) RK09L12B0A31", FP["POT2"], THT),
    "POT_LIN": ("C470470", "2x100k lin (1B) RK09L1220A1B", FP["POT2"], THT),
    "SW_SLIDE": ("C393937", "SK12D07VG4", "bassface_ee:SW-TH_SK12D07VG4", THT),
    "HDR14": ("C2881827", "2x7 1.27mm RA X1321WR-2x07J-C40D18", "bassface:PinHeader_2x07_P1.27mm_Horizontal_Pad1.05mm", THT),
    # ---- front panel PCB (enclosure phase): toggles, LEDs, socket
    "SKT14": ("C3975133", "2x7 1.27mm socket PM127-2-07-S-4.3", "Connector_PinSocket_1.27mm:PinSocket_2x07_P1.27mm_Vertical_SMD", PANEL),
    "SW_SPDT": ("C496169", "2MS1T1B1M1QES", "bassface_ee:SW-TH_2MS1T1B1M2QES-5", PANEL),
    "SW_DPDT": ("C496170", "2MD1T1B1M1QES", "bassface_ee:SW-TH_2MD1T1B1M2QES-5", PANEL),
    "LED_G": ("C125106", "green LTST-C230KGKT", FP["LEDREV"], PANEL),
    "LED_O": ("C284942", "orange LTST-C230KFKT", FP["LEDREV"], PANEL),
    "LED_R": ("C125107", "red LTST-C230KRKT", FP["LEDREV"], PANEL),
}

# not in the JLCPCB / LCSC order: unpopulated option
NOT_FITTED = {
    "OSC": ("12.288MHz 3.3V 3225 (option, not fitted)", "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm"),
    "33R DNP": ("33R (option, not fitted)", FP["R0603"]),
}


def part(code, value, fp, mpn=None, assembly=SMD):
    info = DB.get(code or "", {})
    return dict(Value=value, Footprint=fp, LCSC=code or "TBD", MPN=info.get("mpn") or mpn or "",
                Manufacturer=info.get("manufacturer") or "", JLC_Library=info.get("library") or "", Assembly=assembly)


def P(key):
    if key in NOT_FITTED:
        value, fp = NOT_FITTED[key]
        return dict(Value=value, Footprint=fp, LCSC="n/a (not fitted)", MPN="n/a (not fitted)", Manufacturer="",
                    JLC_Library="", Assembly=DNP)
    code, value, fp, assembly = TABLE[key]
    return part(code, value, fp, assembly=assembly)
