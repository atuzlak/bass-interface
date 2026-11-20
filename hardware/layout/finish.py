#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - planes, split power plane (kicad-splitplane), silkscreen, mechanical export.

  finish.py gnd      add the In1.Cu ground plane (one zone, one net, both board sections) and the silkscreen
  finish.py split    run kicad-splitplane on In2.Cu, write hardware/splitplane_report.md, take over its board
  finish.py fill     refill all zones and save
"""
import json, os, shutil, subprocess, sys
import pcbnew
import config as cfg, plan

MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))


def add_zone(board, net, layer, pts, name, prio=0, clearance=0.2, minw=0.2):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(board.FindNet(net)); z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for (x, y) in pts:
        o.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(clearance)); z.SetMinThickness(MM(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(prio)
    board.Add(z)
    return z


def text(board, s, x, y, h, layer=pcbnew.F_SilkS, rot=0, thick=None, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h))); t.SetTextThickness(MM(thick or h * 0.15))
    t.SetTextAngleDegrees(rot); t.SetMirrored(mirror)
    board.Add(t)
    return t


def gnd(src, dst):
    board = pcbnew.LoadBoard(src)
    # (the board holds no copper zones at this stage, only the rule areas of build.py; removing zones through the API crashes)
    for d in list(board.GetDrawings()):
        if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            board.Remove(d)
    mx0, my0, mx1, my1 = cfg.main_rect_k()
    fr = cfg.front_rects_k()
    y_end = fr[1][3]
    # one rectangle over both sections and the bridges: KiCad clips the fill to the board outline
    add_zone(board, 'GND', pcbnew.In1_Cu, [(mx0 - 1, my0 - 1), (mx1 + 1, my0 - 1), (mx1 + 1, y_end + 1), (mx0 - 1, y_end + 1)], 'GND plane (In1.Cu, uninterrupted)')
    # OPA1622: its exposed pad is VHP_N, not ground.  A VHP_N copper island on the bottom layer under the part takes the thermal vias
    u = board.FindFootprintByReference('U401')
    if u:
        ux, uy = pcbnew.ToMM(u.GetPosition().x), pcbnew.ToMM(u.GetPosition().y)
        z = add_zone(board, '/headphone/VHP_N', pcbnew.B_Cu, [(ux - 2.4, uy - 2.4), (ux + 2.4, uy - 2.4), (ux + 2.4, uy + 2.4), (ux - 2.4, uy + 2.4)], 'VHP_N island under U401', prio=1, clearance=0.2)
    # silkscreen: product, version, date
    label = 'bass-(inter)face · prototype v1'
    x, y = cfg.mk(*plan.SILK_MAIN)
    text(board, label, x, y, 1.5, thick=0.22)
    text(board, plan.DATE + '  main board', x, y + 1.9, 1.2, thick=0.18)
    x, y = cfg.fk(*plan.SILK_FRONT)
    text(board, label + ' · ' + plan.DATE + ' · front board', x, y, 1.0, layer=pcbnew.B_SilkS, thick=0.15, mirror=True)
    for fp in board.GetFootprints():
        if fp.GetReference() in plan.TP_LABELS:
            p = fp.GetPosition()
            text(board, plan.TP_LABELS[fp.GetReference()], pcbnew.ToMM(p.x), pcbnew.ToMM(p.y) + 1.9, 0.8, thick=0.12)
            fp.Reference().SetVisible(False)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(dst, board)
    import project
    project.main(dst[:-10]); project.stackup(dst[:-10])
    print('ground plane and silkscreen added')


def split(src, dst, report, extra=()):
    """kicad-splitplane on In2.Cu of src -> dst (+ report file, first line EXIT_CODE).  Never touches the main board file."""
    exe = cfg.ROOT + '/.venv/bin/kicad-splitplane'
    for stale in (dst, dst.replace('.kicad_pcb', '.png')):
        if os.path.exists(stale):
            os.remove(stale)
    rel = lambda p: os.path.relpath(p, cfg.ROOT)
    lst = subprocess.run([exe, src, '--list-nets'], capture_output=True, text=True)
    cmd = [exe, src, '--layer', 'In2.Cu', '--nets'] + plan.SPLIT_NETS + ['--out', dst] + plan.SPLIT_OPTIONS + list(extra)
    r = subprocess.run(cmd, capture_output=True, text=True)
    rep = 'EXIT_CODE: %d\n\n# kicad-splitplane report - bass-(inter)face · prototype v1 · %s\n\n' % (r.returncode, plan.DATE)
    rep += '## 1. Supply nets found (`kicad-splitplane %s --list-nets`)\n\n```\n' % rel(src) + lst.stdout + lst.stderr + '```\n\n'
    rep += '## 2. Split of In2.Cu\n\nCommand: `' + ' '.join(rel(c) if c.startswith(cfg.ROOT) else c for c in cmd) + '`\n\n```\n' + r.stdout + r.stderr + '```\n'
    open(report, 'w').write(rep)
    print((r.stdout + r.stderr)[-2500:])
    print('exit code', r.returncode)
    if os.path.exists(dst):
        import project
        project.main(dst[:-10]); project.stackup(dst[:-10])
    return r.returncode


def fill(src, dst):
    board = pcbnew.LoadBoard(src)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(dst, board)
    import project
    project.main(dst[:-10]); project.stackup(dst[:-10])


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'gnd': gnd(sys.argv[2], sys.argv[3])
    elif a == 'split': sys.exit(split(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]))
    elif a == 'fill': fill(sys.argv[2], sys.argv[3])
