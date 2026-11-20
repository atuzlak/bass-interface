import sys, pcbnew, config as cfg
b=pcbnew.LoadBoard(sys.argv[1])
for a in sys.argv[2:]:
    ref,_,pin=a.partition('.')
    fp=b.FindFootprintByReference(ref)
    bb=fp.GetBoundingBox(False)
    mm=pcbnew.ToMM
    if not pin:
        print(ref,'pos X%.1f Y%.1f rot%d bbox X%.1f..%.1f Y%.1f..%.1f'%(mm(fp.GetPosition().x)-cfg.OX,cfg.OY-mm(fp.GetPosition().y),fp.GetOrientationDegrees(),mm(bb.GetLeft())-cfg.OX,mm(bb.GetRight())-cfg.OX,cfg.OY-mm(bb.GetBottom()),cfg.OY-mm(bb.GetTop())))
    for p in fp.Pads():
        if pin and (pin=='*' or p.GetNumber()==pin):
            print(' ',ref,p.GetNumber(),p.GetNetname(),'X%.2f Y%.2f'%(mm(p.GetPosition().x)-cfg.OX,cfg.OY-mm(p.GetPosition().y)))
