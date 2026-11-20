EXIT_CODE: 1

# kicad-splitplane report - bass-(inter)face · prototype v1 · 2026-11-20

## 1. Supply nets found (`kicad-splitplane out/pcb/v2/H_fx3.kicad_pcb --list-nets`)

```
net                   vias/THT   SMD
+3V3                        21    37
+5V                         16    27
-10V                        15    25
+10V                        17    22
MUTE_PWR_C                   5     8
/power/VBUS                  2     7
/supervisor/D_PWR            2     5
```

## 2. Split of In2.Cu

Command: `.venv/bin/kicad-splitplane ../../out/pcb/v2/H_fx3.kicad_pcb --layer In2.Cu --nets +5V +3V3 +3V3A +10V -10V +5V_F +10V_F -10V_F --out ../../out/pcb/v2/H_fin2.kicad_pcb --res 0.3 --gap 0.3 --min-neck 0.4 --edge 1.2`

```
90 seeds on In2.Cu: +5V=16, +3V3=21, +3V3A=5, +10V=17, -10V=15, +5V_F=7, +10V_F=3, -10V_F=6
routing order: +3V3 -> +3V3A -> +5V_F -> +10V_F -> +5V -> +10V -> -10V -> -10V_F
  ! +10V: has a neck narrower than 0.4 mm
  ! +5V_F: has a neck narrower than 0.4 mm
removed 8 existing zone(s) of these nets on In2.Cu
wrote ../../out/pcb/v2/H_fin2.kicad_pcb
wrote ../../out/pcb/v2/H_fin2.png
wrote ../../out/pcb/v2/H_fin2.kicad_pro (net colours as in the preview)
wrote ../../out/pcb/v2/H_fin2.kicad_prl (net colours as in the preview)
  routing order 1/24
                                        
```
