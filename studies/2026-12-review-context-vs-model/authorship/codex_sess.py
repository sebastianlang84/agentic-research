import json, os, re, subprocess
S=os.path.dirname(os.path.abspath(__file__))
cases=json.load(open(S+'/cases.json'))
allsrc=sorted({f for v in cases.values() for f in v['src']})
pat='(Update|Add) File: (?:[^\\\\"]*/)?('+'|'.join(re.escape(p) for p in allsrc)+')'
ev=[]
for root in [os.path.expanduser('~/.codex/sessions'),os.path.expanduser('~/.codex-review/sessions')]:
    if not os.path.isdir(root): continue
    r=subprocess.run(['rg','-z','--no-heading','--with-filename','-o','-e','"timestamp":"[^"]+"|'+pat,root],capture_output=True,text=True)
    last={}
    for line in r.stdout.splitlines():
        fn,_,m=line.partition(':')
        if m.startswith('"timestamp"'): last[fn]=m.split('"')[3]; continue
        mm=re.search(pat,m)
        if mm: ev.append((last.get(fn),fn,mm.group(2)))
json.dump(ev,open(S+'/codex_sess_edits.json','w'))
print(len(ev))
