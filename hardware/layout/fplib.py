"""bass-(inter)face - prototype v1 - footprint geometry cache for the layout scripts (reads the KiCad libraries with pcbnew)."""
import json, os, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
KFP = '/usr/share/kicad/footprints'
LOCAL = {'bassface': HW + '/lib/bassface.pretty', 'bassface_ee': HW + '/lib/bassface_ee.pretty'}
mm = pcbnew.ToMM

def lib_path(lib):
    return LOCAL.get(lib, f'{KFP}/{lib}.pretty')

def load(fpid):
    lib, name = fpid.split(':')
    fp = pcbnew.FootprintLoad(lib_path(lib), name)
    if fp is None:
        raise RuntimeError('footprint not found: ' + fpid)
    return fp

_cache = {}
def geom(fpid):
    """courtyard bbox (x0,y0,x1,y1) and pads [(num, x, y, w, h, drill, kind)] at rotation 0, origin = footprint origin"""
    if fpid in _cache:
        return _cache[fpid]
    fp = load(fpid)
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        bb = cy.BBox()
    else:
        bb = fp.GetBoundingBox(False)
    pads = []
    for p in fp.Pads():
        kind = {pcbnew.PAD_ATTRIB_PTH: 'th', pcbnew.PAD_ATTRIB_NPTH: 'npth'}.get(p.GetAttribute(), 'smd')
        s = p.GetSize(pcbnew.F_Cu)
        pads.append((p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y), mm(s.x), mm(s.y), mm(p.GetDrillSize().x), kind,
                     p.GetOrientationDegrees()))
    g = dict(bbox=(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), pads=pads)
    _cache[fpid] = g
    return g
