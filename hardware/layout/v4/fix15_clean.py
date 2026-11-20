"""bass-(inter)face - prototype v1 - PCB attempt 4: clean-up that does not change any connection.
 1. the dangling track ends the DRC reports (0.05 ... 0.7 mm leftovers of the rip-up tool) are removed; run it again on its own
    result until the DRC reports none (a removed piece can expose the next piece of the same dead end).  BUF_OUT is left alone:
    its open end at 68.2/103.8 is the end of the driven guard trace round the Hi-Z input node, not a leftover;
 2. the footprint fields are copied from the schematic (kicad-cli netlist, kicadxml): the 199 parity warnings were only that -
    the board had been built from the netlist without 'Description' / 'Datasheet' (and a few without 'MPN').
    Fields are hidden, nothing is drawn.
fix15_clean.py <in> <out> <drc json of <in> at warning level> <netlist.xml>"""
import sys, os, json, re
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../v3')
import s3, pcbnew
B = s3.Board(sys.argv[1]); b = B.b; mm = pcbnew.ToMM
d = json.load(open(sys.argv[3]))
dead = []; n = 0
for x in d['violations']:
    if x['type'] != 'track_dangling' or '[BUF_OUT]' in x['items'][0]['description']: continue
    u = x['items'][0]['uuid']
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() == u:
            print('NOTE dangling', t.GetNetname(), b.GetLayerName(t.GetLayer()), '%.3f/%.3f -> %.3f/%.3f' % (mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)), 'len %.3f' % mm(t.GetLength()))
            b.Remove(t); dead.append(t); n += 1
print('NOTE removed', n, 'dangling track pieces')
m = 0; new = 0
for c in ET.parse(sys.argv[4]).getroot().find('components').findall('comp'):
    fp = b.FindFootprintByReference(c.get('ref'))
    if fp is None: print('WARN no footprint', c.get('ref')); continue
    for f in c.find('fields').findall('field'):
        name, val = f.get('name'), f.text or ''
        if name in ('Footprint', 'Reference', 'Value'): continue
        if not fp.HasField(name):
            fp.SetField(name, val); fp.GetField(name).SetVisible(False); new += 1
        elif fp.GetField(name).GetText() != val:
            fp.GetField(name).SetText(val); fp.GetField(name).SetVisible(False); m += 1
print('NOTE fields copied from the schematic:', m, 'changed,', new, 'added')
print('OK'); B.save(sys.argv[2])
