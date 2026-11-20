"""Silkscreen texts: the date line of the main board overlapped the title line (moved 0.8 mm towards the front edge); the line on
the rear face of the front board ran over the upper pin rows of RV302 / RV303 (shortened to product · version · date, 0.9 mm,
moved to the left half of the top edge)."""
import sys, s3, pcbnew
B = s3.Board(sys.argv[1]); n = 0
for d in B.b.GetDrawings():
    if d.GetClass() != 'PCB_TEXT': continue
    t = d.GetText()
    if t.endswith('main board'):
        p = d.GetPosition(); d.SetPosition(pcbnew.VECTOR2I(p.x, p.y + pcbnew.FromMM(0.8))); n += 1
    elif t.endswith('front board'):
        d.SetText(t.replace(' · front board', ''))
        d.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.9), pcbnew.FromMM(0.9))); d.SetTextThickness(pcbnew.FromMM(0.14))
        d.SetPosition(s3.P(66.0, 124.4)); n += 1
print('OK texts changed', n); B.save(sys.argv[2])
