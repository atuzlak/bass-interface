#!/usr/bin/env python3
"""chain.py <board> <net> [<net> ...]: the tracks of a net as ordered vertex chains (review aid), total length, vias"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
for name in sys.argv[2:]:
    segs = []; vias = []; full = None
    for t in b.GetTracks():
        n = t.GetNetname()
        if n == name or n.endswith('/' + name):
            full = n
            if t.Type() == pcbnew.PCB_VIA_T: vias.append((round(mm(t.GetPosition().x), 2), round(mm(t.GetPosition().y), 2)))
            else: segs.append(('F' if t.GetLayer() == pcbnew.F_Cu else 'B', (round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)), (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2)), mm(t.GetWidth())))
    L = sum(math.dist(s[1], s[2]) for s in segs)
    print('## %s: %.1f mm, %d segments, %d vias %s, widths %s' % (full, L, len(segs), len(vias), vias, sorted({round(s[3], 2) for s in segs})))
    left = list(segs)
    while left:
        l, a, c, w = left.pop(0); ch = [a, c]; grew = True
        while grew:
            grew = False
            for s in left:
                if s[0] != l: continue
                for p, q in ((s[1], s[2]), (s[2], s[1])):
                    if math.dist(p, ch[-1]) < 0.02: ch.append(q); left.remove(s); grew = True; break
                    if math.dist(p, ch[0]) < 0.02: ch.insert(0, q); left.remove(s); grew = True; break
                if grew: break
        print('  %s %s' % (l, ' '.join('%.2f,%.2f' % p for p in ch)))
sys.stdout.flush(); os._exit(0)
