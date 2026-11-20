"""bass-(inter)face - prototype v1 - PCB attempt 5: SWDIO was re-laid by ../v3/rr.py when +1V1 was joined to C642 (new via 128.70 / 76.10).
The old via 128.55 / 76.18 and its two stubs stayed, 0.17 mm from the new via (DRC warning hole-to-hole).  They are removed here
(exact coordinates); the net stays in one piece (gate DRC of this stage)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
B = s3.Board(sys.argv[1]); b = B.b; mm = pcbnew.ToMM; dead = []
OLD = [((127.98, 71.52), (127.98, 75.61)), ((127.98, 75.61), (128.55, 76.18)), ((128.55, 76.18), (128.38, 76.18))]
def same(p, q): return math.dist(p, q) < 0.02
n = 0
for t in list(b.GetTracks()):
    if not t.GetNetname().endswith('/SWDIO'): continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if same((mm(t.GetPosition().x), mm(t.GetPosition().y)), (128.55, 76.18)): b.Remove(t); dead.append(t); n += 1
    else:
        a, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if any((same(a, p) and same(e, q)) or (same(a, q) and same(e, p)) for p, q in OLD): b.Remove(t); dead.append(t); n += 1
print('NOTE removed', n, 'SWDIO items'); assert n == 4, n
print('OK'); B.save(sys.argv[2])
