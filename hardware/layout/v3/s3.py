#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - PCB attempt 3: small explicit-coordinate surgery helpers (KiCad absolute mm).

  s3.py dump <board> x0 y0 x1 y1 [net-substring]   text list of pads / tracks / vias in a window
Used as a library by the per-fix scripts fix_*.py:  B = s3.Board(in);  B.T(net, layer, pts, w);  B.V(net, x, y);
B.rm(net, x0, y0, x1, y1[, layer]);  B.move(ref, dx, dy);  B.save(out)   (save re-applies project rules + stack-up).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
LAY = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu, 'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
LN = {pcbnew.F_Cu: 'F', pcbnew.B_Cu: 'B', pcbnew.In1_Cu: 'In1', pcbnew.In2_Cu: 'In2'}

def P(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))

class Board:
    def __init__(self, path):
        self.b = pcbnew.LoadBoard(path)
    def net(self, name):
        n = self.b.FindNet(name)
        if n is None:
            if not hasattr(self, '_names'):
                self._names = {p.GetNetname() for fp in self.b.GetFootprints() for p in fp.Pads()}
            c = [k for k in self._names if k.endswith('/' + name)]
            assert len(c) == 1, (name, c)
            n = self.b.FindNet(c[0])
        return n
    def T(self, net, layer, pts, w=0.15):
        n = self.net(net)
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(MM(w)); t.SetLayer(LAY[layer]); t.SetNet(n); self.b.Add(t)
    def V(self, net, x, y, d=0.6, drill=0.3):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(P(x, y)); v.SetWidth(pcbnew.F_Cu, MM(d)) if hasattr(v, 'SetFrontWidth') or True else None
        v.SetDrill(MM(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(self.net(net)); v.SetIsFree(False); self.b.Add(v)
    def items(self, x0, y0, x1, y1, net=None, layer=None, vias=True, tracks=True, touch=False):
        """tracks with BOTH ends in the window (touch=True: any end), vias with centre in it"""
        out = []
        def inw(p): return x0 <= mm(p.x) <= x1 and y0 <= mm(p.y) <= y1
        for t in list(self.b.GetTracks()):
            if net is not None and t.GetNetname() != self.net(net).GetNetname(): continue
            if t.Type() == pcbnew.PCB_VIA_T:
                if vias and inw(t.GetPosition()): out.append(t)
            elif tracks and (layer is None or t.GetLayer() == LAY[layer]):
                a, c = inw(t.GetStart()), inw(t.GetEnd())
                if (a and c) or (touch and (a or c)): out.append(t)
        return out
    def rm(self, net, x0, y0, x1, y1, layer=None, vias=True, tracks=True, touch=False):
        its = self.items(x0, y0, x1, y1, net, layer, vias, tracks, touch)
        for t in its: self.b.Remove(t)
        self.__dict__.setdefault('_dead', []).extend(its)      # keep the wrappers alive: pcbnew crashes when they are collected
        return len(its)
    def move(self, ref, dx, dy):
        fp = self.b.FindFootprintByReference(ref); p = fp.GetPosition(); fp.SetPosition(pcbnew.VECTOR2I(p.x + MM(dx), p.y + MM(dy)))
    def pad(self, ref, num):
        for p in self.b.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == str(num): return (round(mm(p.GetPosition().x), 4), round(mm(p.GetPosition().y), 4))
    def save(self, out):
        pcbnew.SaveBoard(out, self.b)
        import project
        project.main(out[:-10]); project.stackup(out[:-10])
        print('OK saved', out); sys.stdout.flush(); os._exit(0)   # pcbnew segfaults at interpreter exit after Remove()

def dump(path, x0, y0, x1, y1, sub=None):
    b = pcbnew.LoadBoard(path)
    def inw(p): return x0 <= mm(p.x) <= x1 and y0 <= mm(p.y) <= y1
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if inw(p.GetPosition()) and (not sub or sub in p.GetNetname()):
                s = p.GetSize(); bb = p.GetBoundingBox()
                lay = 'TH' if p.HasHole() else ('F' if p.IsOnLayer(pcbnew.F_Cu) else 'B')
                print('PAD %-9s %-2s %-22s %8.3f %8.3f  bb %.2f..%.2f x %.2f..%.2f' % (fp.GetReference() + '.' + p.GetNumber(), lay, p.GetNetname()[-22:], mm(p.GetPosition().x), mm(p.GetPosition().y), mm(bb.GetLeft()), mm(bb.GetRight()), mm(bb.GetTop()), mm(bb.GetBottom())))
    for t in b.GetTracks():
        if sub and sub not in t.GetNetname(): continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if inw(t.GetPosition()): print('VIA %-22s %8.3f %8.3f d%.2f' % (t.GetNetname()[-22:], mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu))))
        elif inw(t.GetStart()) or inw(t.GetEnd()):
            print('TRK %s %-22s %8.3f %8.3f -> %8.3f %8.3f w%.3f' % (LN.get(t.GetLayer(), '?'), t.GetNetname()[-22:], mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())))

if __name__ == '__main__' and sys.argv[1] == 'dump':
    dump(sys.argv[2], *map(float, sys.argv[3:7]), *(sys.argv[7:8]))
