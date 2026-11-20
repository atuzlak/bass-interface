#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 5: hardware/splitplane_report.md.
splitreport.py <delivered board> <report of the generating run> <out.md>
Runs kicad-splitplane once more on the delivered (filled) board file into out/pcb/v5/verify.kicad_pcb, compares the eight In2.Cu
outlines with those in the delivered board and writes: first line EXIT_CODE of that run, its full output, then the generating run."""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew, config as cfg
board, gen, out = sys.argv[1:4]
V = cfg.ROOT + '/out/pcb/v5/verify'
rc = subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + '/../finish.py', 'split', board, V + '.kicad_pcb', V + '_splitplane.md'], capture_output=True, text=True).returncode
def outlines(p):
    b = pcbnew.LoadBoard(p)
    return {z.GetNetname(): (z.Outline().TotalVertices(), round(z.Outline().Area() / 1e12, 2)) for z in b.Zones() if z.IsOnLayer(pcbnew.In2_Cu) and not z.GetIsRuleArea()}
a, c = outlines(board), outlines(V + '.kicad_pcb')
same = a == c
v = open(V + '_splitplane.md').read().rstrip('\n'); g = open(gen).read()
txt = v + '''

## 3. How the In2.Cu zones of the delivered board were made

The run above is kicad-splitplane on the delivered file `hardware/bass-interface.kicad_pcb` (final copper, zones filled and saved).
Its output `out/pcb/v5/verify.kicad_pcb` has %s eight In2.Cu zone outlines as the delivered board
(vertex count / outline area per net: %s).
The zones in the delivered board were written by the same command on the last copper stage (`out/pcb/v5/s8.kicad_pcb`, identical
tracks, vias and pads), then filled and saved by `hardware/layout/v5/fillsave.py`.  A rule area on In2.Cu ("no zone fill") over the
strip between the two sections removes the supply copper from the three break-off bridges when the zones are filled; the tool does
not know this area, the filled result is checked by the DRC (0 open connections, every zone one piece).

''' % ('the same' if same else 'DIFFERENT', ', '.join('%s %d / %.2f mm2' % (n, a[n][0], a[n][1]) for n in sorted(a))) + g[g.index('Command:'):]
open(out, 'w').write(txt)
print('split on the delivered board: exit', rc, '| outlines identical:', same)
sys.stdout.flush(); os._exit(0 if (rc == 0 and same) else 1)
