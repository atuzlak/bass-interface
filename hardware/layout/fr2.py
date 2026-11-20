#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - Freerouting 2.5.0 headless run (PCB attempt 2).

fr2.py <in.kicad_pcb (routed so far, WITHOUT zones)> <base.kicad_pcb (same copper, with zones)> <out.kicad_pcb> [max_passes] [timeout_s]
 - verifies/forces telemetry OFF in ~/.config/freerouting/freerouting.json before the run (risk T9)
 - tracks already on the board are exported as fixed wiring (locked)
 - nets in config.FR_EXCLUDE (ground, plane rails, script-routed critical nets) are removed from the DSN network, so the
   autorouter never touches them; their pads and copper stay as obstacles
 - never writes the main board file
"""
import json, os, re, subprocess, sys, time
import pcbnew
import config as cfg

JAR = cfg.ROOT + '/tools/freerouting/freerouting-2.5.0.jar'
CFG = os.path.expanduser('~/.config/freerouting/freerouting.json')


def telemetry_off():
    j = json.load(open(CFG)) if os.path.exists(CFG) else {}
    j.setdefault('profile', {})['allow_telemetry'] = False
    j['profile']['allow_contact'] = False
    j.setdefault('usage_and_diagnostic_data', {})['disable_analytics'] = True
    j.setdefault('gui', {})['enabled'] = False
    j.setdefault('api_server', {})['enabled'] = False
    j.setdefault('router', {}).setdefault('fanout', {})['enabled'] = False
    os.makedirs(os.path.dirname(CFG), exist_ok=True)
    json.dump(j, open(CFG, 'w'), indent=2)
    j = json.load(open(CFG))
    assert j['profile']['allow_telemetry'] is False and j['usage_and_diagnostic_data']['disable_analytics'] is True
    print('freerouting.json: allow_telemetry=false, disable_analytics=true verified', flush=True)


def strip_nets(dsn, excl):
    s = open(dsn).read()
    i = s.index('(network')
    head, net = s[:i], s[i:]
    j = net.index('(wiring') if '(wiring' in net else len(net)
    net, tail = net[:j], net[j:]
    out, k, removed = [], 0, 0
    for m in re.finditer(r'\(net ("[^"]*"|[^\s()]+)\s*\(pins[^)]*\)\s*\)', net):
        name = m.group(1).strip('"')
        if name in excl:
            out.append(net[k:m.start()]); k = m.end(); removed += 1
    out.append(net[k:])
    net = ''.join(out)
    def fix_class(m):
        body = m.group(0)
        for n in excl:
            body = re.sub(r'(?<=[\s])("%s"|%s)(?=[\s)])' % (re.escape(n), re.escape(n)), '', body)
        return body
    net = re.sub(r'\(class [^()]*', fix_class, net)
    # planes in the structure section
    head = re.sub(r'\(plane [^\n]*\n(?:[^\n]*\n)*?\s*\)\)\n', '', head) if False else head
    open(dsn, 'w').write(head + net + tail)
    return removed


def wires_to_keepouts(dsn, excl, grow=150.0):
    """copper of the excluded nets (supply stubs and plane vias) cannot stay in the wiring section once the net is gone from
    the network: it is rewritten as keep-out polygons on its layer, grown by the clearance."""
    import math
    lines = open(dsn).read().split('\n')
    out, keep = [], []
    def name(l):
        m = re.search(r'\(net ("[^"]*"|[^\s()]+)\)', l)
        return m.group(1).strip('"') if m else None
    def octa(x, y, r):
        return ' '.join('%.1f %.1f' % (x + r * math.cos(math.pi / 8 + k * math.pi / 4) / math.cos(math.pi / 8), y + r * math.sin(math.pi / 8 + k * math.pi / 4) / math.cos(math.pi / 8)) for k in range(8))
    for l in lines:
        st = l.strip()
        if st.startswith('(wire (path') and name(l) in excl:
            m = re.match(r'\(wire \(path (\S+) (\S+)\s+(.*?)\)\(net', st)
            layer, w, pts = m.group(1), float(m.group(2)), [float(v) for v in m.group(3).split()]
            for i in range(0, len(pts) - 2, 2):
                x0, y0, x1, y1 = pts[i:i + 4]
                h = w / 2 + grow
                d = math.hypot(x1 - x0, y1 - y0)
                if d < 1:
                    keep.append('    (keepout "" (polygon %s 0  %s))' % (layer, octa(x0, y0, h))); continue
                ux, uy = (x1 - x0) / d, (y1 - y0) / d
                px, py = -uy, ux
                c = [(x0 - ux * h + px * h, y0 - uy * h + py * h), (x1 + ux * h + px * h, y1 + uy * h + py * h),
                     (x1 + ux * h - px * h, y1 + uy * h - py * h), (x0 - ux * h - px * h, y0 - uy * h - py * h)]
                keep.append('    (keepout "" (polygon %s 0  %s))' % (layer, ' '.join('%.1f %.1f' % p for p in c)))
        elif st.startswith('(via ') and '(net' in st and name(l) in excl:
            m = re.match(r'\(via "?Via\[0-3\]_(\d+):(\d+)_um"?\s+(\S+) (\S+)', st)
            d, x, y = float(m.group(1)), float(m.group(3)), float(m.group(4))
            keep.append('    (keepout "" (polygon signal 0  %s))' % octa(x, y, d / 2 + grow))
        else:
            out.append(l)
    i = next(k for k, l in enumerate(out) if l.strip().startswith('(via ') and '(net' not in l)
    out[i:i] = keep
    open(dsn, 'w').write('\n'.join(out))
    return len(keep)


def split_into_clusters(b, excl):
    """ground and the supply rails are complete through their planes, which Freerouting does not credit.  On the copy that is
    exported, every island of such a net (pad + stub + via) becomes a net of its own ("+3V3#12"): complete as it is, with its
    real copper and clearances, and nothing for the autorouter to do."""
    by = {}
    for t in b.GetTracks():
        if t.GetNetname() in excl:
            by.setdefault(t.GetNetname(), []).append(t)
    pads = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() in excl:
                pads.setdefault(p.GetNetname(), []).append(p)
    count = 0
    for net in excl:
        items = by.get(net, []) + pads.get(net, [])
        if not items:
            continue
        parent = list(range(len(items)))
        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]; i = parent[i]
            return i
        pts = []          # (point, item index, layerset test)
        for i, it in enumerate(items):
            if isinstance(it, pcbnew.PAD):
                continue
            if it.Type() == pcbnew.PCB_VIA_T:
                pts.append((it.GetPosition(), i, None))
            else:
                pts.append((it.GetStart(), i, it.GetLayer())); pts.append((it.GetEnd(), i, it.GetLayer()))
        import numpy as np
        bbs = np.array([[bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()] for bb in (it.GetBoundingBox() for it in items)], dtype=np.int64)
        for (pt, i, lay) in pts:
            cand = np.nonzero((bbs[:, 0] <= pt.x) & (bbs[:, 2] >= pt.x) & (bbs[:, 1] <= pt.y) & (bbs[:, 3] >= pt.y))[0]
            for j in cand:
                j = int(j); o = items[j]
                if j == i or find(i) == find(j):
                    continue
                if isinstance(o, pcbnew.PAD):
                    ok = (lay is None or o.IsOnLayer(lay)) and o.HitTest(pt)
                elif o.Type() == pcbnew.PCB_VIA_T:
                    ok = o.HitTest(pt)
                else:
                    ok = (lay is None or o.GetLayer() == lay) and o.HitTest(pt)
                if ok:
                    parent[find(i)] = find(j)
        # pads of one footprint that touch (thermal pad segments) belong together
        groups = {}
        for i in range(len(items)):
            groups.setdefault(find(i), []).append(i)
        for k, idx in enumerate(groups.values()):
            ni = pcbnew.NETINFO_ITEM(b, '%s#%d' % (net, k)); b.Add(ni)
            for i in idx:
                items[i].SetNet(ni)
            count += 1
    return count


def add_planes(dsn):
    """Freerouting treats a power layer without a plane as a signal layer and would route on In1.Cu / In2.Cu.  Both inner
    layers get a plane in the DSN (one island net each), so they stay closed for tracks."""
    t = open(dsn).read()
    names = re.findall(r'\(net ("?(?:GND|\+10V|\+5V|\+3V3)#\d+"?)', t)
    g = next(n for n in names if n.strip('"').startswith('GND#'))
    p = next(n for n in names if not n.strip('"').startswith('GND#'))
    rect = '38000 -15000  156000 -15000  156000 -150000  38000 -150000  38000 -15000'
    ins = '    (plane %s (polygon In1.Cu 0  %s))\n    (plane %s (polygon In2.Cu 0  %s))\n' % (g, rect, p, rect)
    i = t.index('    (via ')
    open(dsn, 'w').write(t[:i] + ins + t[i:])
    return g, p


def finish_import(src, base, dst, ses, excl):
    """session -> board with zones.  The import replaces all tracks; the session does not know the island nets, so the supply
    and ground stubs and vias are copied back from the export source board."""
    if not os.path.exists(ses):
        sys.exit('no session file')
    b = pcbnew.LoadBoard(base)
    n0 = len(list(b.GetTracks()))
    ok = pcbnew.ImportSpecctraSES(b, ses)
    n1 = len(list(b.GetTracks()))
    s_ = pcbnew.LoadBoard(src)
    rj = src[:-10] + '_route.json'
    import plan
    locked = set(json.load(open(rj)).get('locked_nets', plan.USB_NETS + [c[0] for c in plan.CRIT_NETS[:3]])) if os.path.exists(rj) else set()
    drop = [t for t in b.GetTracks() if t.GetNetname() in locked]
    for t in drop:                      # nets that were complete before the autorouter ran come back exactly as the script drew them
        b.Remove(t)
    keep = set(excl) | locked | {'BUF_OUT'} | set(json.load(open(rj)).get('stub_nets', []) if os.path.exists(rj) else [])      # BUF_OUT: guard trace pieces; stub nets: the escape stubs
    k = 0
    for t in s_.GetTracks():
        if t.GetNetname() not in keep:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            v = pcbnew.PCB_VIA(b); v.SetPosition(t.GetPosition()); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetDrill(t.GetDrill()); v.SetWidth(pcbnew.F_Cu, t.GetWidth(pcbnew.F_Cu)); v.SetNet(b.FindNet(t.GetNetname())); b.Add(v)
        else:
            n = pcbnew.PCB_TRACK(b); n.SetStart(t.GetStart()); n.SetEnd(t.GetEnd()); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer())
            n.SetNet(b.FindNet(t.GetNetname())); b.Add(n)
        k += 1
    print('SES import', ok, 'items', n0, '->', n1, '+ supply/ground copper restored:', k, flush=True)
    pcbnew.SaveBoard(dst, b)
    import project
    project.main(dst[:-10]); project.stackup(dst[:-10])


def main():
    src, base, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    passes = sys.argv[4] if len(sys.argv) > 4 else '100'
    timeout = int(sys.argv[5]) if len(sys.argv) > 5 else 3600
    assert os.path.abspath(dst) != os.path.abspath(cfg.BOARD)
    telemetry_off()
    b = pcbnew.LoadBoard(src)
    excl = set(cfg.FR_EXCLUDE)
    keep = []
    # copper of excluded nets cannot be exported with a net that is not in the network: take it off, put it back afterwards
    for t in list(b.GetTracks()):
        t.SetLocked(True)
    planes = False
    assert all(z.GetIsRuleArea() for z in b.Zones()), 'export board must not contain copper zones'
    print('export board loaded', flush=True)
    if not planes:
        print('supply / ground islands exported as separate complete nets:', split_into_clusters(b, excl), flush=True)
    stem = dst[:-10]
    dsn, ses = stem + '.dsn', stem + '.ses'
    for f in (dsn, ses):
        if os.path.exists(f) and os.environ.get('FR_IMPORT_ONLY') != '1': os.remove(f)
    print('DSN export', pcbnew.ExportSpecctraDSN(b, dsn), flush=True)
    if not planes:
        pass
    if False:
        print('nets removed from DSN network:', strip_nets(dsn, excl), 'keep-outs written for their copper:', wires_to_keepouts(dsn, excl), flush=True)
    print('planes added to the DSN for', add_planes(dsn), flush=True)
    if os.environ.get('FR_IMPORT_ONLY') == '1':
        return finish_import(src, base, dst, ses, excl)
    t0 = time.time()
    try:
        r = subprocess.run(['java', '-Djava.awt.headless=true', '-jar', JAR, '-de', dsn, '-do', ses, '-mp', passes, '-mt', '1', '--gui.enabled=false',
                            '--router.fanout.enabled=false', '--usage_and_diagnostic_data.disable_analytics=true',
                            '--profile.allow_telemetry=false', '--api_server.enabled=false'],
                           stdout=open(stem + '.frlog', 'w'), stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        print('timeout', flush=True)
    print('freerouting %.0f s' % (time.time() - t0), flush=True)
    telemetry_off()
    finish_import(src, base, dst, ses, excl)


if __name__ == '__main__':
    main()
