"""Post-hoc sensitivity checks for stage 4 (2026-12-08, extended 2026-12-10, made portable 2027-01-02).

usage: stage4-sensitivity.py DATA LABELS PROXY [LOGS]
DATA   = the private study folder (richter/, faelle4/, richter-schluessel.json)
LABELS = saved output of authorship/run.sh; the block with the 10-minute window is used
PROXY  = text file with the cases that had a Codex session within 24 hours (the earlier proxy)
LOGS   = folder with the judge session logs; without it the judge audit (c) is skipped

(a) Real findings without the later-fix flag of laterfix.py (a text heuristic, not checked against Git).
(b) Authorship subsets, conditional on LABELS: 'opus', 'codex' or 'unresolved'.
(c) Judge-isolation audit over the 50 judge session logs.
Prints counts only.
"""
import json, os, re, math, sys, statistics as st
from laterfix import later_fix
DATA, LABELS, PROXY = sys.argv[1:4]
LOGS = sys.argv[4] if len(sys.argv) > 4 else None
R = os.path.join(DATA, 'richter')
F4 = os.path.join(DATA, 'faelle4')
KEY = json.load(open(os.path.join(DATA, 'richter-schluessel.json')))
CODEX_NEAR = set(open(PROXY).read().split())
AUTHOR, use = {}, True
for line in open(LABELS):
    if line.startswith('window'):
        use = ' to 10 min' in line
    elif use and line.startswith('v-'):
        AUTHOR[line[:4]] = line.split()[-1]


def tcdf(t, df):
    """Student-t CDF by Simpson integration of the density (no scipy on this machine)."""
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    a, n = 0.0, 4000
    h = (abs(t) - a) / n
    s = f(a) + f(abs(t)) + sum((4 if i % 2 else 2) * f(a + i * h) for i in range(1, n))
    v = 0.5 + s * h / 3
    return v if t >= 0 else 1 - v


def tcrit(df):
    lo, hi = 0.0, 20.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tcdf(mid, df) < 0.975 else (lo, mid)
    return (lo + hi) / 2


def summary(label, d):
    n = len(d); mu = st.mean(d); sd = st.stdev(d); se = sd / math.sqrt(n)
    t = mu / se if se else float('inf'); h = tcrit(n - 1) * se
    p = 2 * (1 - tcdf(abs(t), n - 1)) if se else 0.0
    print(f'  {label}: n={n} mean={mu:.2f} sd={sd:.2f} t={t:.2f} p={p:.4f} 95% CI {mu - h:.2f}..{mu + h:.2f}')


for judge in ('opus', 'fable'):
    print(f'judge {judge}')
    per = {}
    for case in sorted(os.listdir(R)):
        own = json.load(open(os.path.join(F4, case, 'quelle.json')))['commit']
        v = json.load(open(os.path.join(R, case, f'urteil-{judge}.json')))
        c = {m: [0, 0] for m in ('opus', 'fable')}
        for b in v['befunde']:
            if b['urteil'] != 'echt':
                continue
            fx = later_fix(b.get('beleg', ''), own)
            for side in 'AB':
                if b.get('in_' + side):
                    m = KEY[case][side]; c[m][0] += 1; c[m][1] += 0 if fx else 1
        per[case] = c
    for m in ('fable', 'opus'):
        r = sum(per[k][m][0] for k in per); nf = sum(per[k][m][1] for k in per)
        print(f'  {m}: real {r}, of which flagged as possibly citing a later fix {r - nf}')

    def diff(cases, i=0):
        return [per[k]['fable'][i] - per[k]['opus'][i] for k in cases]

    def ratio(cases):
        f = sum(per[k]['fable'][0] for k in cases); o = sum(per[k]['opus'][0] for k in cases)
        return f'Fable {f} / Opus {o} real = {f / o:.2f}'
    allc = sorted(per)
    groups = {
        'all 25': allc,
        '20 without nearby Codex session (proxy)': [k for k in allc if k not in CODEX_NEAR],
        '5 with nearby Codex session (proxy)': sorted(CODEX_NEAR),
        'labelled Opus': [k for k in allc if AUTHOR[k] == 'opus'],
        'labelled Codex': [k for k in allc if AUTHOR[k] == 'codex'],
        'unresolved': [k for k in allc if AUTHOR[k] == 'unresolved'],
        'not labelled Codex (Opus + unresolved)': [k for k in allc if AUTHOR[k] != 'codex'],
    }
    for g, cs in groups.items():
        print(f' {g}: {ratio(cs)}')
        summary('Fable - Opus, all real', diff(cs))
        summary('Fable - Opus, real without later-fix flag', diff(cs, 1))

print()
# (c) Judge-isolation audit
if not LOGS:
    sys.exit('judge audit skipped: no LOGS folder given')
names = {}; bad = []; wildread = []; listing = 0; denials = 0; wide = 0; nsess = 0
for case in sorted(os.listdir(R)):
    for judge in ('opus', 'fable'):
        meta = json.load(open(os.path.join(R, case, f'lauf-{judge}.json')))
        denials += len(meta.get('permission_denials', [])); nsess += 1
        other = 'fable' if judge == 'opus' else 'opus'
        for line in open(os.path.join(LOGS, meta['session_id'] + '.jsonl')):
            o = json.loads(line)
            if o.get('type') != 'assistant':
                continue
            for it in o['message'].get('content', []):
                if not (isinstance(it, dict) and it.get('type') == 'tool_use'):
                    continue
                n = it['name']; s = json.dumps(it['input'], ensure_ascii=False)
                names[n] = names.get(n, 0) + 1
                cases_named = set(re.findall(r'(?:richter|faelle4)/(v-\d\d)', s))
                if 'richter-schluessel' in s or '/laeufe' in s or f'urteil-{other}' in s or cases_named - {case}:
                    bad.append((case, judge, n))
                for seg in re.split(r'[;&|\n]+', it['input'].get('command', '') if n == 'Bash' else ''):
                    if '*' in seg and re.search(r'richter|review', seg) and '<<' not in seg:
                        verb = seg.split()[0] if seg.split() else ''
                        if verb in ('ls', 'wc'):
                            listing += 1
                        else:
                            wildread.append((case, judge, seg.strip()[:80]))
                    if re.search(r'urteil-' + other, seg):
                        bad.append((case, judge, n))
                if (n in ('Grep', 'Glob') and not re.search(r'market-digest|valuelens|(richter|faelle4)/' + case, s)) or \
                   (n == 'Bash' and re.search(r'\b(rg|grep -r|find)\b[^|;&]*dev/research(/review)?/?["\s]', s)):
                    wide += 1
print(f'judge audit: {nsess} sessions; tool calls {names}; permission denials {denials}')
print(f'  calls naming the key, a review folder, the other judge\'s verdict or another case: {len(bad)}')
print(f'  wildcard calls on the judge folder by ls or wc (names and sizes only): {listing}')
print(f'  wildcard calls on the judge folder by any other command: {len(wildread)} {wildread[:5]}')
print(f'  searches over the research folder or outside the repositories and the own case: {wide}')
