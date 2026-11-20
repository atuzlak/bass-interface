#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - silkfix.py <in> <drc-warnings.json> <out>: reference designators that the DRC reports as lying
on a pad or on other silkscreen are hidden on the silkscreen (they stay in the footprint and in the assembly data).
Footprint outlines (connector bodies over the board edge, outline over a neighbour's pad) are library graphics: left as they are,
the board house clips silkscreen on pads and at the edge."""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
refs = set()
for v in json.load(open(sys.argv[2]))['violations']:
    if v['type'] in ('silk_overlap', 'silk_over_copper', 'silk_edge_clearance'):
        for i in v['items']:
            m = re.match(r'Reference field of (\S+)', i['description'])
            if m: refs.add(m.group(1))
n = 0
for r in sorted(refs):
    fp = b.FindFootprintByReference(r)
    if fp is not None and fp.Reference().IsVisible(): fp.Reference().SetVisible(False); n += 1
pcbnew.SaveBoard(sys.argv[3], b)
import project
project.main(sys.argv[3][:-10]); project.stackup(sys.argv[3][:-10])
print('OK hidden references', n, sorted(refs)); sys.stdout.flush(); os._exit(0)
