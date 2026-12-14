import sys,re
from kisch import parse,kids,kid
def pads(path):
    t=parse(open(path).read()); out=[]
    for p in kids(t,'pad'):
        at=kid(p,'at'); out.append((str(p[1]),p[2],float(at[1]),float(at[2])))
    return out
if __name__=="__main__":
    for f in sys.argv[1:]:
        ps=pads(f); print(f.split('/')[-1], len(ps)); print('   ',[(n,k[:2],x,y) for n,k,x,y in ps][:40])
