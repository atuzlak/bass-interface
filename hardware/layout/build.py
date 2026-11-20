#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - builds the unrouted board from the schematic netlist and out/pcb/placement.json.

Why own code: `kinet2pcb` 1.1.4 (the existing netlist-to-board tool) produces no board with KiCad 10, and kicad-cli has
no "update PCB from schematic".  This script only does what that menu item does (footprints, nets, fields) plus the
outline and the placement; it uses KiCad's own pcbnew API for everything.
"""
import json, math, sys
import pcbnew
import config as cfg, fplib, netlist

MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))


def line(board, x0, y0, x1, y1, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s); return s


def circle(board, x, y, d, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(V(x, y)); s.SetEnd(V(x + d / 2, y)); s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s); return s


def outline(board):
    mx0, my0, mx1, my1 = cfg.main_rect_k()
    (ex0, ey0, ex1, ey1), (cx0, cy0, cx1, cy1) = cfg.front_rects_k()
    hw = cfg.BRIDGE_W / 2
    bx = [X + cfg.OX for X in cfg.BRIDGES_X]
    pts = [(mx0, my0), (mx1, my0), (mx1, my1)]
    for x in sorted(bx, reverse=True):          # main front edge, right to left, with the bridge necks down to the front board
        pts += [(x + hw, my1), (x + hw, ey0)]
        nxt = [b for b in bx if b < x]
        pts += [(ex1, ey0), (ex1, ey1), (cx1, ey1), (cx1, cy1), (cx0, cy1), (cx0, ey1), (ex0, ey1), (ex0, ey0)] if False else []
        pts += [('F', x)]
    # simpler and exact: build the polygon explicitly
    pts = [(mx0, my0), (mx1, my0), (mx1, my1)]
    xs = sorted(bx, reverse=True)
    # right part of main front edge to the first bridge
    pts += [(xs[0] + hw, my1), (xs[0] + hw, ey0), (ex1, ey0), (ex1, ey1), (cx1, ey1), (cx1, cy1), (cx0, cy1), (cx0, ey1), (ex0, ey1), (ex0, ey0),
            (xs[-1] - hw, ey0), (xs[-1] - hw, my1), (mx0, my1)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        line(board, a[0], a[1], b[0], b[1])
    # slots between the bridges (closed rectangles inside the outline)
    for i in range(len(xs) - 1):
        a, b = xs[i + 1] + hw, xs[i] - hw
        for p, q in (((a, my1), (b, my1)), ((b, my1), (b, ey0)), ((b, ey0), (a, ey0)), ((a, ey0), (a, my1))):
            line(board, p[0], p[1], q[0], q[1])
    # mouse bites: 0.5 mm holes, two rows per bridge, 0.25 mm inside each board edge; the middle bridge keeps a 1.3 mm web for the ground strand
    for x in bx:
        offs = [-1.6, -0.8, 0.0, 0.8, 1.6] if abs(x - cfg.OX - cfg.GND_BRIDGE) > 0.01 else [-1.75, -0.95, 0.95, 1.75]
        for o in offs:
            circle(board, x + o, my1 - 0.25, 0.5)
            circle(board, x + o, ey0 + 0.25, 0.5)
    for (X, Y) in cfg.MOUNT_HOLES:
        circle(board, *cfg.mk(X, Y), cfg.MOUNT_D)
    # rule areas (no tracks, no vias) around the mounting holes and over the slots / mouse-bite rows between the two sections:
    # the Specctra export for the autorouter knows neither inner cut-outs nor Edge.Cuts holes
    def keepout(pts, name):
        z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
        z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls); z.SetZoneName(name)
        o = z.Outline(); o.NewOutline()
        for (x, y) in pts:
            o.Append(MM(x), MM(y))
        board.Add(z)
    for (X, Y) in cfg.MOUNT_HOLES:
        x, y = cfg.mk(X, Y); r_ = cfg.MOUNT_D / 2 + 0.3
        keepout([(x + r_ * math.cos(k * math.pi / 8), y + r_ * math.sin(k * math.pi / 8)) for k in range(16)], 'mounting hole')
    keepout([(mx0, my1 - 0.35), (mx1, my1 - 0.35), (mx1, ey0 + 0.35), (mx0, ey0 + 0.35)], 'slots and break-off bridges')


def main():
    comps, nets = netlist.load(cfg.NETLIST)
    import os
    mp = cfg.OUT + '/v2/step_models.json'
    global MODELS
    MODELS = json.load(open(mp)) if os.path.exists(mp) else {}
    place = json.load(open(sys.argv[1] if len(sys.argv) > 1 else cfg.OUT + '/placement.json'))
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    bds = board.GetDesignSettings()
    bds.SetBoardThickness(MM(1.6))
    tb = board.GetTitleBlock()
    tb.SetTitle('bass-(inter)face - PCB (main board + front board)'); tb.SetDate('2026-11-19'); tb.SetRevision('prototype v1')
    tb.SetCompany('bass-(inter)face'); tb.SetComment(0, 'prototype v1'); tb.SetComment(1, 'JLCPCB 4-layer JLC04161H-7628, 1.6 mm, ENIG')
    netobj = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); netobj[name] = ni
    pn = {}
    for n, nodes in nets.items():
        for r, p, f in nodes:
            pn[(r, p)] = n
    for ref, c in comps.items():
        x, y, rot, side = place[ref]
        fp = fplib.load(c['fp'])
        board.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        if side == 'B':
            fp.Flip(pcbnew.VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(V(x, y))
        fp.SetReference(ref); fp.SetValue(c['value'])
        lib, name = c['fp'].split(':')
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPath(pcbnew.KIID_PATH(c['sheet_tstamps'] + c['tstamps'].split()[0]))
        fp.SetSheetname(c['props'].get('Sheetname', '')); fp.SetSheetfile(c['props'].get('Sheetfile', ''))
        for k in ('LCSC', 'MPN', 'Manufacturer', 'JLC_Library', 'Board'):
            if c['fields'].get(k):
                fp.SetField(k, c['fields'][k])
                f = fp.GetField(k)
                if f: f.SetVisible(False)
        if 'exclude_from_bom' in c['props']:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        small = ref[0] in 'RCQDL' and len(list(fp.Pads())) <= 3 and 'CP_Elec' not in c['fp']
        if small:
            fp.Reference().SetVisible(False)
        else:
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); fp.Reference().SetTextThickness(MM(0.15))
        for pad in fp.Pads():
            n = pn.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netobj[n])
        # 3D models: panel parts get the models that stepapply.py wrote in footprint coordinates (zero offset / rotation)
        if c['fp'] in MODELS and 'file' in MODELS[c['fp']]:
            fp.Models().clear()
            m3 = pcbnew.FP_3DMODEL(); m3.m_Filename = '${KIPRJMOD}/lib/bassface.3dshapes/' + MODELS[c['fp']]['file']
            fp.Models().push_back(m3)
        # other 3D models: use the STEP files of the project library
        for m in fp.Models():
            if m.m_Filename.endswith('.wrl') and 'bassface_ee' in m.m_Filename:
                m.m_Filename = m.m_Filename[:-4] + '.step'
    for i, (X, Y) in enumerate(cfg.FIDUCIALS):
        for side in 'FB':
            fp = fplib.load('Fiducial:Fiducial_1mm_Mask2mm')
            board.Add(fp)
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            if side == 'B':
                fp.Flip(pcbnew.VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetPosition(V(*cfg.mk(X, Y)))
            fp.SetReference('FID%d' % (i + 1 + (3 if side == 'B' else 0))); fp.Reference().SetVisible(False)
            fp.SetFPID(pcbnew.LIB_ID('Fiducial', 'Fiducial_1mm_Mask2mm'))
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    outline(board)
    dst = sys.argv[2] if len(sys.argv) > 2 else cfg.OUT + '/v2/unrouted.kicad_pcb'      # never the main board file
    pcbnew.SaveBoard(dst, board)
    print('board written:', len(comps), 'footprints,', len(nets), 'nets')


if __name__ == '__main__':
    main()
