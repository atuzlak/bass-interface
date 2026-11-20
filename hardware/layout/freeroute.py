#!/usr/bin/env python3
"""bass-(inter)face - prototype v1 - hands the connections that the scripted routing left open to Freerouting 2.5.0.

Everything already routed is locked (exported as protected wiring), so Freerouting only adds the missing connections;
ground and the plane rails are complete through their zones.  Usage: freeroute.py [passes] [board]
"""
import os, subprocess, sys
import pcbnew
import config as cfg

JAR = cfg.ROOT + '/tools/freerouting/freerouting-2.5.0.jar'
passes = sys.argv[1] if len(sys.argv) > 1 else '20'
src = sys.argv[2] if len(sys.argv) > 2 else cfg.BOARD
dsn, ses = cfg.OUT + '/fr.dsn', cfg.OUT + '/fr.ses'
b = pcbnew.LoadBoard(src)
n0 = len(list(b.GetTracks()))
for t in b.GetTracks():
    t.SetLocked(True)
if os.path.exists(ses):
    os.remove(ses)
ok = pcbnew.ExportSpecctraDSN(b, dsn)
print('DSN export:', ok, os.path.getsize(dsn) if os.path.exists(dsn) else 0)
r = subprocess.run(['java', '-Djava.awt.headless=true', '-jar', JAR, '-de', dsn, '-do', ses, '--router.autorouter.max_passes=' + passes, '--gui.enabled=false',
                    '--router.fanout.enabled=false', '--usage_and_diagnostic_data.disable_analytics=true', '--profile.allow_telemetry=false'],
                   capture_output=True, text=True, timeout=int(os.environ.get('FR_TIMEOUT', '1500')))
log = (r.stdout + r.stderr)
open(cfg.OUT + '/freerouting.log', 'w').write(log)
print('\n'.join(log.splitlines()[-12:]))
if not os.path.exists(ses):
    sys.exit('no session file written')
ok = pcbnew.ImportSpecctraSES(b, ses)
# keep only what Freerouting added on the nets that were open; everything else stays exactly as the scripted routing left it
import json
open_nets = {f[0] for f in json.load(open(cfg.OUT + '/route_report.json'))['fail']}
added = {}
for t in list(b.GetTracks()):
    if not t.IsLocked():
        if t.GetNetname() in open_nets:
            added[t.GetNetname()] = added.get(t.GetNetname(), 0) + 1
        else:
            b.Remove(t)
for t in b.GetTracks():
    t.SetLocked(False)
print('open nets:', sorted(open_nets))
print('added by Freerouting (segments and vias per net):', added)
json.dump(added, open(cfg.OUT + '/freerouting_added.json', 'w'), indent=1)
print('SES import:', ok, 'tracks+vias before', n0, 'after', len(list(b.GetTracks())))
if src == cfg.BOARD:
    pcbnew.SaveBoard(cfg.BOARD, b)
    import project
    project.main(); project.stackup()
else:
    pcbnew.SaveBoard(cfg.OUT + '/fr_test.kicad_pcb', b)
