#!/usr/bin/env python3
"""kb PreToolUse hint: follow-through split by whether the session had used kb add/claim before."""
import os, re, glob, datetime
files=[f for f in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')) if os.path.getmtime(f)>=datetime.datetime(2026,11,1).timestamp()]
t={'prior':[0,0],'noprior':[0,0]}; rep=[]
for f in files:
    w=[]; kb=[]; i=0
    for l in open(f,errors='replace'):
        i+=1
        if len(l)>2_000_000: continue
        if 'kb warning (not blocking)' in l and '"hookEvent":"PreToolUse"' in l: w.append(i)
        if '"tool_use"' in l and '"name":"Bash"' in l and re.search(r'\bkb\s+(add|claim)\b', l): kb.append(i)
    if not w: continue
    k='prior' if any(c<w[0] for c in kb) else 'noprior'
    t[k][0]+=1; after=[c for c in kb if c>w[0]]; t[k][1]+=bool(after)
    rep.append(len(w) if not after else sum(1 for x in w if x<after[0]))
print(t); rep.sort(); print('warnings before first compliance (or all, if never): median', rep[len(rep)//2], 'max', rep[-1], 'sessions with >=3:', sum(r>=3 for r in rep), 'of', len(rep))
