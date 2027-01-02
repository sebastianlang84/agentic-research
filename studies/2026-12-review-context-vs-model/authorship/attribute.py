"""Count, per commit, the distinct normalised added source lines found in Claude edits and in Codex patches.

usage: attribute.py HOURS_BEFORE MINUTES_AFTER [MINUTES_AFTER ...]   (window around the author timestamp)
Writes counts-<minutes>.jsonl per window; every session log is read only once for all windows.
The model names are collected per case (until 2027-01-02 one dictionary was shared by all cases)."""
import json, os, re, subprocess, sys
from datetime import datetime, timedelta
cases=json.load(open('cases.json')); CE=json.load(open('claude_edits.json')); XE=json.load(open('codex_sess_edits.json'))
def t(s): return datetime.fromisoformat(s.replace('Z','+00:00'))
COM=json.load(open('commits.json'))
F4=os.environ['FAELLE']
H=float(sys.argv[1])
P=os.path.expanduser('~/.claude/projects')
def norm(s): return re.sub(r'\s+',' ',s.strip())
def added(c):
    d=open(f'{F4}/{c}/change.diff').read(); cur=None; L=set()
    src=set(cases[c]['src'])
    for line in d.split('\n'):
        m=re.match(r'^diff --git a/(\S+) b/',line)
        if m: cur=m.group(1); continue
        if cur in src and line.startswith('+') and not line.startswith('+++'):
            s=norm(line[1:])
            if len(s)>=25 and not s.startswith('#'): L.add(s)
    return L
# claude edit contents, cached per session file
clcache={}
def claude_lines(fn,lo,hi,src,MOD):
    out=set()
    fp=os.path.join(P,fn)
    if fn not in clcache:
        ev=[]
        with open(fp,errors='replace') as fh:
            for line in fh:
                if '"tool_use"' not in line or not re.search(r'"name":"(Edit|Write|MultiEdit|Bash)"',line): continue
                try: o=json.loads(line)
                except Exception: continue
                for it in o.get('message',{}).get('content',[]) or []:
                    if isinstance(it,dict) and it.get('type')=='tool_use' and it.get('name')=='Bash':
                        cmd=it['input'].get('command','') or ''
                        if re.search(r"<<|python3? -c|sed -i|perl -|tee ",cmd) and not re.search(r'git (diff|show|log)',cmd):
                            ev.append((o.get('timestamp'),'BASH:'+cmd[:2000],o['message'].get('model'),cmd))
                    if isinstance(it,dict) and it.get('type')=='tool_use' and it.get('name') in ('Edit','Write','MultiEdit'):
                        i=it['input']; txt=i.get('new_string','') or i.get('content','') or ''
                        for e in i.get('edits',[]) or []: txt+='\n'+e.get('new_string','')
                        ev.append((o.get('timestamp'),i.get('file_path',''),o['message'].get('model'),txt))
        clcache[fn]=ev
    for ts,p,model,txt in clcache[fn]:
        if ts and lo<=t(ts)<=hi and (any(p.endswith('/'+f) for f in src) or (p.startswith('BASH:') and any(f.split('/')[-1] in p for f in src))):
            for x in txt.split('\n'): out.add(norm(x)); MOD.setdefault(norm(x),set()).add(model)
    return out
cxcache={}
def codex_lines(fn,lo,hi):
    if fn not in cxcache:
        raw=subprocess.run(['zstdcat',fn],capture_output=True,text=True,errors='replace').stdout if fn.endswith('.zst') else open(fn,errors='replace').read()
        ev=[]
        for line in raw.split('\n'):
            if 'Begin Patch' not in line: continue
            try: o=json.loads(line)
            except Exception: continue
            p=o.get('payload',{}); s=p.get('input') or p.get('arguments') or ''
            if not isinstance(s,str): s=json.dumps(s)
            for _ in range(3):
                s=s.replace('\\\\n','\n').replace('\\n','\n').replace('\\"','"').replace('\\\\','\\')
            ev.append((o.get('timestamp'),[x[1:] for x in s.split('\n') if x.startswith('+')]))
        cxcache[fn]=ev
    out=set()
    for ts,ls in cxcache[fn]:
        if ts and lo<=t(ts)<=hi: out.update(norm(x) for x in ls)
    return out
for a_min in sys.argv[2:]:
    AFTER=float(a_min); res={}; OUT=open(f"counts-{a_min}.jsonl","w")
    for c,v in cases.items():
        MOD={}
        T=t(v['T']); lo=T-timedelta(hours=H); hi=T+timedelta(minutes=AFTER)
        L=added(c)
        clf={fn for ts,fn,p,m,s in CE if ts and lo<=t(ts)<=hi and any(p.endswith('/'+f) for f in v['src'])}
        import glob as G
        for x in COM.get(c,{}).get('commits',[]):
            f=x['file']; clf.add(f); base=os.path.join(P,f.split('/subagents/')[0].removesuffix('.jsonl'))
            clf|={os.path.relpath(g,P) for g in G.glob(base+'/subagents/*.jsonl')}
        cxf={fn for ts,fn,p in XE if ts and lo<=t(ts)<=hi and any(p.endswith(f) for f in v['src'])}
        CL=set(); CX=set()
        for fn in clf: CL|=claude_lines(fn,lo,hi,v['src'],MOD)
        for fn in cxf: CX|=codex_lines(fn,lo,hi)
        a=len(L&CL-CX); b=len(L&CX-CL); both=len(L&CL&CX); none=len(L-CL-CX)
        res[c+'_models']=sorted({m for l in (L&CL) for m in MOD.get(l,()) if m})
        res[c]=dict(n=len(L),claude_only=a,codex_only=b,both=both,none=none,nclf=len(clf),ncxf=len(cxf))
        print(json.dumps(dict(case=c,**res[c],models=res[c+'_models'])), file=OUT)
    OUT.close()
