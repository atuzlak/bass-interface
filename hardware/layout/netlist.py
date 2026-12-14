import re, json, sys
def parse(s):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', s)
    st=[[]]
    for t in tok:
        if t=='(': st.append([])
        elif t==')':
            x=st.pop(); st[-1].append(x)
        else:
            st[-1].append(t[1:-1].replace('\\"','"') if t.startswith('"') else t)
    return st[0][0]
def find(n,k): return [x for x in n if isinstance(x,list) and x and x[0]==k]
def load(path):
    t=parse(open(path).read())
    comps={}
    for c in find(find(t,'components')[0],'comp'):
        ref=find(c,'ref')[0][1]
        d={'ref':ref,'value':find(c,'value')[0][1],'fp':find(c,'footprint')[0][1] if find(c,'footprint') else ''}
        flds={}
        for f in (find(find(c,'fields')[0],'field') if find(c,'fields') else []):
            flds[find(f,'name')[0][1]]=f[2] if len(f)>2 else ''
        d['fields']=flds
        sp=find(c,'sheetpath')[0]
        d['sheet']=find(sp,'names')[0][1]; d['sheet_tstamps']=find(sp,'tstamps')[0][1]
        d['tstamps']=find(c,'tstamps')[0][1]
        d['props']={p[1][1]:(p[2][1] if len(p)>2 and len(p[2])>1 else '') for p in find(c,'property')}
        comps[ref]=d
    nets={}
    for n in find(find(t,'nets')[0],'net'):
        name=find(n,'name')[0][1]
        nets[name]=[(find(x,'ref')[0][1],find(x,'pin')[0][1],(find(x,'pinfunction') or [[0,'']])[0][1]) for x in find(n,'node')]
    return comps,nets
