EXIT_CODE: 0

# kicad-splitplane report - bass-(inter)face · prototype v1 · 2026-11-20

## 1. Supply nets found (`kicad-splitplane hardware/bass-interface.kicad_pcb --list-nets`)

```
net                   vias/THT   SMD
+3V3                        20    37
+5V                         16    27
-10V                        16    25
+10V                        17    22
MUTE_PWR_C                   9     8
/power/VBUS                  2     7
/supervisor/D_PWR            2     5
```

## 2. Split of In2.Cu

Command: `.venv/bin/kicad-splitplane hardware/bass-interface.kicad_pcb --layer In2.Cu --nets +5V +3V3 +3V3A +10V -10V +5V_F +10V_F -10V_F --out out/pcb/v5/verify.kicad_pcb --res 0.3 --gap 0.3 --min-neck 0.4 --edge 1.2`

```
89 seeds on In2.Cu: +5V=16, +3V3=20, +3V3A=5, +10V=17, -10V=16, +5V_F=6, +10V_F=3, -10V_F=6
routing order: +3V3 -> +3V3A -> +5V_F -> +10V_F -> +5V -> +10V -> -10V -> -10V_F
OK: one connected zone per net, no thin necks
removed 8 existing zone(s) of these nets on In2.Cu
wrote out/pcb/v5/verify.kicad_pcb
wrote out/pcb/v5/verify.png
wrote out/pcb/v5/verify.kicad_pro (net colours as in the preview)
wrote out/pcb/v5/verify.kicad_prl (net colours as in the preview)
  routing order 1/24
                                        
```

## 3. How the In2.Cu zones of the delivered board were made

The run above is kicad-splitplane on the delivered file `hardware/bass-interface.kicad_pcb` (final copper, zones filled and saved).
Its output `out/pcb/v5/verify.kicad_pcb` has the same eight In2.Cu zone outlines as the delivered board
(vertex count / outline area per net: +10V 119 / 5115.13 mm2, +10V_F 60 / 708.75 mm2, +3V3 64 / 672.98 mm2, +3V3A 62 / 214.31 mm2, +5V 60 / 2113.61 mm2, +5V_F 28 / 248.73 mm2, -10V 69 / 1788.49 mm2, -10V_F 69 / 692.98 mm2).
The zones in the delivered board were written by the same command on the last copper stage (`out/pcb/v5/s8.kicad_pcb`, identical
tracks, vias and pads), then filled and saved by `hardware/layout/v5/fillsave.py`.  A rule area on In2.Cu ("no zone fill") over the
strip between the two sections removes the supply copper from the three break-off bridges when the zones are filled; the tool does
not know this area, the filled result is checked by the DRC (0 open connections, every zone one piece).

Command: `.venv/bin/kicad-splitplane out/pcb/v5/s8.kicad_pcb --layer In2.Cu --nets +5V +3V3 +3V3A +10V -10V +5V_F +10V_F -10V_F --out out/pcb/v5/sp.kicad_pcb --res 0.3 --gap 0.3 --min-neck 0.4 --edge 1.2`

```
89 seeds on In2.Cu: +5V=16, +3V3=20, +3V3A=5, +10V=17, -10V=16, +5V_F=6, +10V_F=3, -10V_F=6
routing order: +3V3 -> +3V3A -> +5V_F -> +10V_F -> +5V -> +10V -> -10V -> -10V_F
OK: one connected zone per net, no thin necks
removed 8 existing zone(s) of these nets on In2.Cu
wrote out/pcb/v5/sp.kicad_pcb
wrote out/pcb/v5/sp.png
wrote out/pcb/v5/sp.kicad_pro (net colours as in the preview)
wrote out/pcb/v5/sp.kicad_prl (net colours as in the preview)
  routing order 1/24
                                        
```
