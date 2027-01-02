"""Find commit calls and file edits for all cases in ONE pass over the local Claude session logs.

Replaces find_commit.py (one pass per case) and all_edits.py (another pass). Reads dates.txt, writes
commits.json, claude_edits.json and cases.json into the folder of this script.
"""
import json, os, re, subprocess
from datetime import datetime
F4=os.environ['FAELLE']
S=os.path.dirname(os.path.abspath(__file__))
P=os.path.expanduser('~/.claude/projects')
dates={l.split()[0]:l.split()[2] for l in open(S+'/dates.txt')}
cases={}; subj={}
for c in sorted(os.listdir(F4)):
    if not c.startswith('v-'): continue
    subj[c]=open(f'{F4}/{c}/auftrag.md').read().split('\n')[2][:50]
    files=re.findall(r'^diff --git a/(\S+) b/', open(f'{F4}/{c}/change.diff').read(), re.M)
    q=json.load(open(f'{F4}/{c}/quelle.json'))
    src=[f for f in files if f.endswith('.py') and '/tests/' not in f and not f.split('/')[-1].startswith('test_')]
    cases[c]=dict(repo=q['repo'],T=datetime.fromisoformat(dates[c]).isoformat(),files=files,src=src)
esc=lambda s: re.escape(s).replace('\\ ',' ')
allsrc=sorted({f for v in cases.values() for f in v['src']})
edit='"name":"(?:Edit|Write|MultiEdit)","input":\\{"file_path":"[^"]*/(?:'+'|'.join(esc(p) for p in allsrc)+')"'
with open(S+'/patterns.txt','w') as fh:
    fh.write('\n'.join([esc(s) for s in subj.values()]+[edit])+'\n')
cands={c:set() for c in cases}; commits={c:[] for c in cases}; ev=[]
r=subprocess.Popen(['rg','-a','--threads','1','--no-heading','--with-filename','--no-line-number','-f',S+'/patterns.txt',
                    '--glob','*.jsonl','--glob','!*-dev-research*','.'],cwd=P,stdout=subprocess.PIPE,text=True,errors='replace')
for line in r.stdout:
    fn,_,js=line.partition(':')
    hit=[c for c,s in subj.items() if s in js]
    for c in hit: cands[c].add(fn)
    if '"tool_use"' not in js: continue
    try: o=json.loads(js)
    except Exception: continue
    if o.get('type')!='assistant': continue
    m=o.get('message',{})
    for it in m.get('content',[]) or []:
        if not (isinstance(it,dict) and it.get('type')=='tool_use'): continue
        cmd=json.dumps(it.get('input',{}))
        if 'git commit' in cmd:
            for c in hit:
                if subj[c] in cmd.replace('\\n','\n'):
                    commits[c].append(dict(file=fn,ts=o.get('timestamp'),model=m.get('model'),sid=o.get('sessionId'),side=o.get('isSidechain'),cwd=o.get('cwd')))
        if it.get('name') in ('Edit','Write','MultiEdit'):
            ev.append((o.get('timestamp'),fn,it['input'].get('file_path'),m.get('model'),o.get('isSidechain')))
if r.wait()>1: raise SystemExit('rg failed')
json.dump({c:dict(subj=subj[c],files=cases[c]['files'],ncand=len(cands[c]),commits=commits[c]) for c in cases},open(S+'/commits.json','w'),indent=1)
json.dump(ev,open(S+'/claude_edits.json','w'))
json.dump(cases,open(S+'/cases.json','w'),indent=1)
print(len(ev),'edit events,',sum(map(len,commits.values())),'commit calls')
