"""bass-(inter)face - prototype v1 - PCB attempt 4: one board file per section for the STEP export (enclosure phase).
sections.py <final board> <out main.kicad_pcb> <out front.kicad_pcb>
The delivered board is one panel: main board + front board, joined by three break-off bridges.  For the enclosure model the
two sections are needed separately (the front board stands upright behind the front panel).  Each copy keeps the footprints of
its section and gets the section's own closed outline (config.py: main rectangle / front board with its two ears) instead of
the panel outline with bridges and mouse bites; holes inside the section (mounting holes) are kept.  Copper is not touched
(it is not exported)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import pcbnew, config as cfg, s3
mm, MM = pcbnew.ToMM, pcbnew.FromMM
SPLIT_Y = (cfg.OY - cfg.MY0 + cfg.FOY - cfg.FZ1) / 2          # middle of the 5 mm gap between the sections (KiCad y)
def make(src, dst, which):
    b = pcbnew.LoadBoard(src); dead = []
    mine = (lambda y: y < SPLIT_Y) if which == 'main' else (lambda y: y > SPLIT_Y)
    for fp in list(b.GetFootprints()):
        if not mine(mm(fp.GetPosition().y)): b.Remove(fp); dead.append(fp)
    x0, y0, x1, y1 = cfg.main_rect_k()
    for d in list(b.GetDrawings()):
        bb = d.GetBoundingBox(); cy = mm(bb.GetCenter().y); cx = mm(bb.GetCenter().x)
        if d.GetLayer() == pcbnew.Edge_Cuts:
            inner = d.GetShape() == pcbnew.SHAPE_T_CIRCLE and mine(cy) and (y0 + 1 < cy < y1 - 1 if which == 'main' else False)
            if not inner: b.Remove(d); dead.append(d)
        elif not mine(cy): b.Remove(d); dead.append(d)
    if which == 'main':
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    else:
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = cfg.front_rects_k()
        pts = [(ax0, ay0), (ax1, ay0), (ax1, ay1), (bx1, ay1), (bx1, by1), (bx0, by1), (bx0, ay1), (ax0, ay1)]
    for a, c in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(s3.P(*a)); s.SetEnd(s3.P(*c)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
    pcbnew.SaveBoard(dst, b)
    import project
    project.main(dst[:-10]); project.stackup(dst[:-10])
    print('OK', which, len(list(b.GetFootprints())), 'footprints', dst); sys.stdout.flush()
    return dead
keep = [make(sys.argv[1], sys.argv[2], 'main'), make(sys.argv[1], sys.argv[3], 'front')]
os._exit(0)
