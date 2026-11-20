import re,sys
def setm(s, ref, line):
    pat = re.compile(r"^M\('%s',.*$" % ref, re.M)
    if pat.search(s): return pat.sub(lambda m: line, s, count=1)
    i = s.index("# test pads reachable")
    return s[:i] + line + "\n" + s[i:]
