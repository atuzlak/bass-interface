EXIT_CODE: 0

# kicad-splitplane report - bass-(inter)face · prototype v1 · 2026-11-20

## 1. Supply nets found (`kicad-splitplane out/pcb/v3/sB.kicad_pcb --list-nets`)

```
net                   vias/THT   SMD
+3V3                        20    37
+5V                         16    27
-10V                        15    25
+10V                        17    22
MUTE_PWR_C                   9     8
/power/VBUS                  2     7
/supervisor/D_PWR            2     5
```

## 2. Split of In2.Cu

Command: `.venv/bin/kicad-splitplane ../../out/pcb/v3/sB.kicad_pcb --layer In2.Cu --nets +5V +3V3 +3V3A +10V -10V +5V_F +10V_F -10V_F --out ../../out/pcb/v3/sB_split.kicad_pcb --res 0.3 --gap 0.3 --min-neck 0.4 --edge 1.2`

```
88 seeds on In2.Cu: +5V=16, +3V3=20, +3V3A=5, +10V=17, -10V=15, +5V_F=6, +10V_F=3, -10V_F=6
routing order: +3V3 -> +3V3A -> +5V_F -> +10V_F -> +5V -> +10V -> -10V -> -10V_F
OK: one connected zone per net, no thin necks
removed 8 existing zone(s) of these nets on In2.Cu
wrote ../../out/pcb/v3/sB_split.kicad_pcb
wrote ../../out/pcb/v3/sB_split.png
wrote ../../out/pcb/v3/sB_split.kicad_pro (net colours as in the preview)
wrote ../../out/pcb/v3/sB_split.kicad_prl (net colours as in the preview)
  routing order 1/24
                                        
```
