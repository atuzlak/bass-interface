import sys, netlist, config as cfg
comps,nets=netlist.load(cfg.NETLIST)
pn={}
for n,nodes in nets.items():
    for r,p,f in nodes: pn.setdefault(r,[]).append((p,n,f))
for r in sys.argv[1:]:
    c=comps[r]
    print(r,c['value'],c['fp'].split(':')[1][:28],'|',' '.join('%s=%s'%(p,n.split('/')[-1]) for p,n,f in sorted(pn.get(r,[]),key=lambda t:(len(t[0]),t[0])) if not n.startswith('unconnected')))
