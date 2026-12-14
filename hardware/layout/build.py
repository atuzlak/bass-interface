#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - builds the unrouted main board from the schematic netlist and the placement.

Why own code: kicad-cli has no "update PCB from schematic" and kinet2pcb 1.1.4 (the existing netlist-to-board tool)
produces no board with KiCad 10 (docs/toolchain.md).  This script does what that menu item does (footprints, nets,
fields, symbol links) with KiCad's own pcbnew API, and adds outline, fiducials, the ground plane and the board texts.

Usage: build.py placement.json out.kicad_pcb
"""
import json, math, sys
import pcbnew
import config as cfg, fplib, netlist

MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x + cfg.OX), MM(y + cfg.OY))
MODELS = {   # 3D models written by models3d.py from the data-sheet dimensions (KiCad ships none for these footprints)
    'bassface:Potentiometer_Alps_RK09L_Double_Horizontal': 'Potentiometer_Alps_RK09L_Double_Horizontal.step',
    'bassface:Jack_6.35mm_HOOYA_PJ-611C_Horizontal': 'Jack_6.35mm_HOOYA_PJ-611C_Horizontal.step',
    'bassface:Jack_XLR_HOOYA_DIN-327_Horizontal': 'Jack_XLR_HOOYA_DIN-327_Horizontal.step',
    'bassface_ee:SW-TH_SK12D07VG4': 'SW-TH_SK12D07VG4.step',
    'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12': 'USB_C_Receptacle_HRO_TYPE-C-31-M-12.step',
}


def seg(board, x0, y0, x1, y1, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s)


def arc(board, cx, cy, r, a0, layer=pcbnew.Edge_Cuts, w=0.1):
    """quarter arc, start angle a0 (degrees, screen orientation), 90 degrees clockwise on screen"""
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    p = lambda a: V(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    s.SetArcGeometry(p(a0), p(a0 + 45), p(a0 + 90)); s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s)


def outline(board):
    W, H, r = cfg.W, cfg.H, 0.5
    seg(board, r, 0, W - r, 0); seg(board, W, r, W, H - r); seg(board, W - r, H, r, H); seg(board, 0, H - r, 0, r)
    arc(board, r, r, r, 180); arc(board, W - r, r, r, 270); arc(board, W - r, H - r, r, 0); arc(board, r, H - r, r, 90)


def text(board, s, x, y, h, layer, w=None, th=None, angle=0, mirror=False, just=None):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(w or h), MM(h))); t.SetTextThickness(MM(th or h * 0.15))
    t.SetTextAngleDegrees(angle); t.SetMirrored(mirror)
    if just is not None:
        t.SetHorizJustify(just)
    board.Add(t); return t


def zone(board, net, layer, pts, name, prio=0, clearance=0.2, minw=0.2, thermal=True):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(net); z.SetZoneName(name); z.SetAssignedPriority(prio)
    o = z.Outline(); o.NewOutline()
    for (x, y) in pts:
        o.Append(MM(x + cfg.OX), MM(y + cfg.OY))
    z.SetLocalClearance(MM(clearance)); z.SetMinThickness(MM(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z); return z


def main(place_path, dst):
    comps, nets = netlist.load(cfg.NETLIST)
    place = json.load(open(place_path))
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    board.GetDesignSettings().SetBoardThickness(MM(1.6))
    board.GetDesignSettings().SetAuxOrigin(V(0, 0)); board.GetDesignSettings().SetGridOrigin(V(0, 0))
    tb = board.GetTitleBlock()
    tb.SetTitle('bass-(inter)face - main board'); tb.SetDate(cfg.DATE); tb.SetRevision('prototype v1'); tb.SetCompany('bass-(inter)face')
    tb.SetComment(0, 'prototype v1 (cost-first revision)'); tb.SetComment(1, 'JLCPCB 4-layer JLC04161H-7628, 1.6 mm, lead-free HASL, Economic PCBA (top side)')
    netobj = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); netobj[name] = ni
    pn = {(r, p): n for n, nodes in nets.items() for r, p, f in nodes}
    for ref, c in comps.items():
        x, y, rot = place[ref]
        fp = fplib.load(c['fp'])
        board.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0)); fp.SetOrientationDegrees(rot); fp.SetPosition(V(x, y))
        fp.SetReference(ref); fp.SetValue(c['value'])
        lib, name = c['fp'].split(':')
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPath(pcbnew.KIID_PATH(c['sheet_tstamps'] + c['tstamps'].split()[0]))
        fp.SetSheetname(c['props'].get('Sheetname', '')); fp.SetSheetfile(c['props'].get('Sheetfile', ''))
        for k_, v_ in c['fields'].items():
            if k_ in ('Footprint',):
                continue
            if k_ in ('Datasheet', 'Description'):
                f = fp.GetField(k_)
                if f is not None:
                    f.SetText(v_)
                continue
            fp.SetField(k_, v_)
            f = fp.GetField(k_)
            if f: f.SetVisible(False)
        attrs = fp.GetAttributes()
        if 'exclude_from_bom' in c['props']:
            attrs |= pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
        if 'dnp' in c['props']:
            attrs |= pcbnew.FP_DNP
        fp.SetAttributes(attrs)
        fp.Reference().SetVisible(False)             # silk.py decides which designators fit and where
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            n = pn.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netobj[n])
        if c['fp'] in MODELS:
            fp.Models().clear()
            m3 = pcbnew.FP_3DMODEL(); m3.m_Filename = '${KIPRJMOD}/lib/bassface.3dshapes/' + MODELS[c['fp']]
            fp.Models().push_back(m3)
        for m in fp.Models():
            if m.m_Filename.endswith('.wrl'):
                m.m_Filename = m.m_Filename[:-4] + '.step'
    for i, (X, Y) in enumerate(cfg.FIDUCIALS):
        fp = fplib.load('Fiducial:Fiducial_1mm_Mask2mm')
        board.Add(fp); fp.SetPosition(V(X, Y))
        fp.SetReference('FID%d' % (i + 1)); fp.Reference().SetVisible(False)
        fp.SetFPID(pcbnew.LIB_ID('Fiducial', 'Fiducial_1mm_Mask2mm'))
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    outline(board)
    # In1.Cu: the ground plane, one zone over the whole board (0.5 mm from the front / rear edges, 1.0 mm from the slot edges)
    W, H = cfg.W, cfg.H
    zone(board, netobj[cfg.GND], pcbnew.In1_Cu, [(1.0, 0.5), (W - 1.0, 0.5), (W - 1.0, H - 0.5), (1.0, H - 0.5)], 'GND plane', clearance=0.15, thermal=True)
    # board texts
    x0, y0, x1, y1 = cfg.TITLE_STRIP
    text(board, 'bass-(inter)face · prototype v1 · ' + cfg.DATE, (x0 + x1) / 2, (y0 + y1) / 2, 1.3, pcbnew.F_SilkS, w=0.82, th=0.16)
    text(board, 'bass-(inter)face · prototype v1', W / 2, 46, 3.0, pcbnew.B_SilkS, w=2.6, th=0.4, mirror=True)
    text(board, cfg.DATE + ' · main board · JLC04161H-7628 · lead-free', W / 2, 52, 1.6, pcbnew.B_SilkS, w=1.4, th=0.22, mirror=True)
    text(board, 'FRONT', W / 2, H - 3.2, 1.6, pcbnew.B_SilkS, w=1.4, th=0.22, mirror=True)
    text(board, 'REAR', W / 2, 3.2, 1.6, pcbnew.B_SilkS, w=1.4, th=0.22, mirror=True)
    pcbnew.SaveBoard(dst, board)
    print('board written:', len(comps), 'footprints,', len(nets), 'nets ->', dst)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
