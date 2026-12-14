#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - writes the JLCPCB 4-layer design rules and the net classes into the KiCad project
file, the custom rules file (.kicad_dru) and the JLC04161H-7628 stack-up into a board file.

Usage: project.py [board.kicad_pcb]      (project file and rules: always hardware/bass-interface.*)
"""
import json, sys
import config as cfg

PRO = cfg.HW + '/bass-interface.kicad_pro'
# JLCPCB multilayer capabilities (jlcpcb.com/capabilities/pcb-capabilities, as recorded on 2026-11-18 in the premium-v1 layout notes):
# track / space 0.09 mm, via 0.2 mm drill / 0.45 mm pad (0.3 / 0.6 without surcharge), annular ring 0.13 mm, hole-to-hole 0.25 mm (vias),
# copper to routed edge 0.2 mm, legend 0.15 mm line / 1.0 mm height (0.8 mm legible).  The values below keep margin where it costs nothing.
RULES = {
    "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.6, "min_via_annular_width": 0.13,
    "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3,
    "min_connection": 0.0, "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.15,
    "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "min_resolved_spokes": 1, "solder_mask_to_copper_clearance": 0.0,
    "use_height_for_length_calcs": True, "max_error": 0.005, "allow_blind_buried_vias": False, "allow_microvias": False,
}


def nc(name, clearance, track, via_d=0.6, via_drill=0.3, dpw=0.25, dpg=0.15):
    col = "rgba(0, 0, 0, 0.000)"
    return {"name": name, "clearance": clearance, "track_width": track, "via_diameter": via_d, "via_drill": via_drill,
            "diff_pair_width": dpw, "diff_pair_gap": dpg, "diff_pair_via_gap": 0.25, "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "bus_width": 12, "wire_width": 6, "line_style": 0, "pcb_color": col, "schematic_color": col,
            "priority": 2147483647 if name == "Default" else 0, "tuning_profile": ""}


POWER = ['/power/VBUS', '/power/VBUS_F', '/power/+5V_IN', '+5V', '/power/BOOST_SW', '/power/VBOOST', '/power/PUMP_X', '/power/VPUMP_N',
         'VRAW_P', 'VRAW_N', '/headphone/VHP_P', '/headphone/VHP_N', '/headphone/VHP_PM', '/headphone/VHP_NM',
         '/headphone/HP_L', '/headphone/HP_R', '/headphone/HPA_OL', '/headphone/HPA_OR', '+3V3', '+3V3A', '+5VA', '+8V2', '-7V8',
         '+5V_L', '+8V2_B', '-7V8_B', '-7V8_C', '+5VA_M', '+3V3_AD']
HIZ = ['/input/IN_TIP', '/input/IN_A', '/input/IN_HIZ']
USB = ['USB_DP', 'USB_DM', '/usb_audio/MCU_DP', '/usb_audio/MCU_DM']
AUDIO = ['BUF_OUT', 'BASS', '/input/PAD_OUT', '/input/GAIN_INV', '/input/GAIN_M', '/input/GAIN_C', 'PAD_SW', 'MIX_L', 'MIX_R', 'VOL_L', 'VOL_R',
         '/mix_monitor/MIX_WL', '/mix_monitor/MIX_WR', '/mix_monitor/VOL_WL', '/mix_monitor/VOL_WR', 'DAC_L', 'DAC_R', 'HPG_L', 'HPG_R',
         'HPG_SW_L', 'HPG_SW_R', '/mix_monitor/HPGC_L', '/mix_monitor/HPGC_R', '/outputs/LINE_L', '/outputs/LINE_R', '/outputs/LINE_L_RING',
         '/outputs/LINE_R_RING', '/outputs/DI_X', '/outputs/DI_Y', '/outputs/DI_HX', '/outputs/DI_CX', '/outputs/DI_HOT', '/outputs/DI_COLD',
         '/outputs/DI_PIN1', '/usb_audio/DAC_OL', '/usb_audio/DAC_OR', '/usb_audio/ADC1_L', '/usb_audio/ADC1_R', '/usb_audio/ADC2_L',
         '/usb_audio/ADC2_R', '/usb_audio/AD1_N', '/usb_audio/AD2_N', '/usb_audio/AD3_N', '/usb_audio/AD4_N',
         '/headphone/HPA_NL', '/headphone/HPA_NR', '/headphone/HPA_FL', '/headphone/HPA_FR', 'M_ABS', 'M_N1', 'M_N2', 'M_O1']
CLASSES = [nc("Default", 0.15, 0.2), nc("Power", 0.15, 0.5), nc("USB90", 0.15, 0.25, dpw=0.25, dpg=0.15), nc("HiZ", 0.15, 0.25),
           nc("Audio", 0.15, 0.25)]
PATTERNS = [("Power", p) for p in POWER] + [("HiZ", p) for p in HIZ] + [("USB90", p) for p in USB] + [("Audio", p) for p in AUDIO]
CLASS_OF = {p: c for c, p in PATTERNS}
WIDTH = {"Default": 0.2, "Power": 0.5, "USB90": 0.25, "HiZ": 0.25, "Audio": 0.25}

DRU = '''(version 1)
# bass-(inter)face - prototype v1 - custom rules on top of the board setup (JLCPCB 4-layer capabilities, JLC04161H-7628)
(rule "JLC via: 0.3 mm drill / 0.6 mm pad is the only via used"
  (condition "A.Type == 'Via'")
  (constraint hole_size (min 0.3mm))
  (constraint via_diameter (min 0.6mm)))
(rule "plated through-hole pads: annular ring for hand soldering"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
  (constraint annular_width (min 0.15mm)))
(rule "USB 90 ohm pair: 0.25 mm / 0.15 mm gap on F.Cu over In1.Cu (JLCPCB impedance calculator, JLC04161H-7628)"
  (condition "A.NetClass == 'USB90'")
  (constraint track_width (min 0.2mm) (opt 0.25mm) (max 0.3mm)))
(rule "In1.Cu is the ground plane: no tracks"
  (layer "In1.Cu")
  (condition "A.Type == 'Track'")
  (constraint track_width (min 10mm)))
(rule "In2.Cu is the split power plane: no tracks"
  (layer "In2.Cu")
  (condition "A.Type == 'Track'")
  (constraint track_width (min 10mm)))
'''

STACKUP = '''(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01524) (material "JLCPCB solder mask") (epsilon_r 3.8) (loss_tangent 0))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628 RC49% (JLC04161H-7628)") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR-4 core") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628 RC49% (JLC04161H-7628)") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01524) (material "JLCPCB solder mask") (epsilon_r 3.8) (loss_tangent 0))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "HAL lead-free")
			(dielectric_constraints yes)
		)'''


def main():
    d = json.load(open(PRO))
    ds = d.setdefault("board", {}).setdefault("design_settings", {})
    ds["rules"] = RULES
    ds["drc_exclusions"] = []
    ds["track_widths"] = [0.0, 0.15, 0.2, 0.25, 0.4, 0.5, 0.8]
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}]
    ds["diff_pair_dimensions"] = [{"gap": 0.0, "via_gap": 0.0, "width": 0.0}, {"gap": 0.15, "via_gap": 0.25, "width": 0.25}]
    d["net_settings"] = {"classes": CLASSES, "meta": {"version": 5}, "net_colors": {}, "netclass_assignments": {},
                         "netclass_patterns": [{"netclass": c, "pattern": p} for c, p in PATTERNS]}
    json.dump(d, open(PRO, "w"), indent=2)
    open(cfg.HW + '/bass-interface.kicad_dru', 'w').write(DRU)


def stackup(path):
    s = open(path).read()
    if '(stackup' in s:
        return
    i = s.index('(setup')
    j = s.index('\n', i)
    open(path, 'w').write(s[:j + 1] + '\t\t' + STACKUP + '\n' + s[j + 1:])


if __name__ == '__main__':
    main()
    if len(sys.argv) > 1:
        stackup(sys.argv[1])
