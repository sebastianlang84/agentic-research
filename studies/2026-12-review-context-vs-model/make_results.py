"""Write the public aggregate table results.tsv from the private study data.

usage: make_results.py DATA LABELS > results.tsv
DATA   = the private study folder (laeufe/, bewertung/, richter/, faelle*/, schluessel-*.json)
LABELS = saved output of authorship/run.sh; the block with the 10-minute window is used

Only sums over cases leave this script: no single score, case name, commit or model report.
"""
import glob, json, os, sys
from collections import Counter, defaultdict
from statistics import mean, variance
from laterfix import later_fix

DATA, LABELS = sys.argv[1:3]
J = lambda *p: json.load(open(os.path.join(DATA, *p)))
V = {'treffer': 1.0, 'halb': 0.5, 'nein': 0.0}
ARM = {'opus-selbst-selbst': 'self', 'opus-frisch-gezielt': 'opus', 'fable-frisch-gezielt': 'fable', 'gpt-frisch-gezielt': 'gpt'}


def row(stage, scorer, quantity, subset, arm, xs=None, n=None, total=None):
    sq = '' if xs is None else f'{sum(x * x for x in xs):.6g}'
    n, total = (len(xs), sum(xs)) if xs is not None else (n, total)
    print(stage, scorer, quantity, subset, arm, n, f'{total:.8g}', sq, sep='\t')


def costs(stage, folder):
    c = defaultdict(list)
    for f in sorted(glob.glob(os.path.join(DATA, 'laeufe', folder, '*/*/usage.json'))):
        a = os.path.basename(os.path.dirname(f)).rsplit('-r', 1)[0]
        c[ARM.get(a, a)].append(json.load(open(f)).get('total_cost_usd') or 0)
    for a in sorted(c):
        name = a.replace('autor', 'author').replace('frisch', 'fresh').replace('allgemein', 'general').replace('gezielt', 'targeted')
        row(stage, '-', 'cost_usd', 'all runs', name, n=len(c[a]), total=sum(c[a]))


def table(folder, scorer, version=''):
    """{case: {arm: [r1, r2, r3]}}, one known defect per case (stages 2 and 3)."""
    t = defaultdict(lambda: defaultdict(dict))
    for anon, real in J(f'schluessel-{folder}.json').items():
        case, a = real.split('/'); a, r = a.rsplit('-r', 1)
        x = J('bewertung', folder, anon, f'score-{version}{scorer}.json')
        t[case][ARM[a]][int(r)] = V[x['urteil'] if 'urteil' in x else x['gepflanzt'][case]]
    return {c: {a: [v[i] for i in sorted(v)] for a, v in t[c].items()} for c in sorted(t)}


def headroom(t):
    return [c for c in t if 0 < sum(map(sum, t[c].values())) < sum(map(len, t[c].values()))]


def compare(stage, scorer, t, subsets, pairs, spreads):
    arms = sorted(next(iter(t.values())))
    for name, cs in subsets.items():
        for a in arms:
            row(stage, scorer, 'points', name, a, n=sum(len(t[c][a]) for c in cs), total=sum(sum(t[c][a]) for c in cs))
            row(stage, scorer, 'full_hits', name, a, n=sum(len(t[c][a]) for c in cs), total=sum(t[c][a].count(1.0) for c in cs))
        for a, b in pairs:
            row(stage, scorer, 'paired_difference', name, f'{a}-{b}', [mean(t[c][a]) - mean(t[c][b]) for c in cs])
        cells = [variance(t[c][a]) for c in cs for a in arms]
        row(stage, scorer, 'within_cell_variance', name, 'all arms', n=len(cells), total=sum(cells))
    if spreads:
        for a in arms:
            row(stage, scorer, 'points_r1_r2', 'all cases', a, n=2 * len(t), total=sum(sum(t[c][a][:2]) for c in t))
            row(stage, scorer, 'spread_r1_r2', 'all cases', a, n=len(t), total=sum(abs(t[c][a][0] - t[c][a][1]) for c in t))
            row(stage, scorer, 'range_r1_r3', 'all cases', a, n=len(t), total=sum(max(t[c][a]) - min(t[c][a]) for c in t))


def others(stage, folder, by_arm):
    for s in ('opus', 'sonnet'):
        k, c = J(f'schluessel-{folder}.json'), Counter()
        for anon, real in k.items():
            a = ARM.get(real.split('/')[1].rsplit('-r', 1)[0]) if by_arm else 'all arms'
            c.update((a, x['urteil']) for x in J('bewertung', folder, anon, f'score-{s}.json').get('andere', []))
        for (a, u), n in sorted(c.items()):
            name = {'echt': 'real', 'strittig': 'debatable', 'falsch': 'false'}[u]
            row(stage, s, f'further_findings_{name}', 'all reports', a, n=len(k) if not by_arm else len(k) // 4, total=n)


def agreement(stage, label, pairs):
    row(stage, 'opus+sonnet', 'scorers_agree', label, 'all arms', n=len(pairs), total=sum(a == b for a, b in pairs))


print('stage', 'scorer', 'quantity', 'subset', 'arm_or_contrast', 'n', 'sum', 'sum_sq', sep='\t')

# Stage 1
d = '2026-12-02'
costs(1, d)
both = {}
for s in ('opus', 'sonnet'):
    pts = defaultdict(list)
    for anon, real in J(f'schluessel-{d}.json').items():
        for f, u in J('bewertung', d, anon, f'score-{s}.json')['gepflanzt'].items():
            pts['all arms'].append(V[u]); both.setdefault((anon, f), []).append(u)
    row(1, s, 'points', 'all planted defects', 'all arms', n=len(pts['all arms']), total=sum(pts['all arms']))
agreement(1, 'planted defects', list(both.values()))
others(1, d, False)

# Stage 2, first scoring and later scoring with the sharpened hit rule
d = '2026-12-02-s2'
costs(2, d)
P2 = [('self', 'opus'), ('fable', 'opus'), ('gpt', 'opus')]
for version, stage in (('', '2'), ('v2-', '2 rescored')):
    ts = {s: table(d, s, version) for s in ('opus', 'sonnet')}
    for s, t in ts.items():
        compare(stage, s, t, {'all cases': list(t)}, P2, True)
        row(stage, s, 'cases', 'with headroom', '-', n=len(t), total=len(headroom(t)))
    agreement(stage, 'known defects', [(ts['opus'][c][a][i], ts['sonnet'][c][a][i]) for c in ts['opus'] for a in ts['opus'][c] for i in range(3)])
others(2, d, True)
costs('2 pre-screen and test', '2026-12-02-s2-vorsieb')

# Stage 3
d = '2026-12-06-s3'
costs(3, d)
ts = {s: table(d, s) for s in ('opus', 'sonnet')}
t = ts['opus']
compare(3, 'opus', t, {'all cases': list(t), 'with headroom': headroom(t)}, [('self', 'opus'), ('fable', 'opus'), ('fable', 'self')], False)
agreement(3, 'known defects', [(t[c][a][i], ts['sonnet'][c][a][i]) for c in t for a in t[c] for i in range(3)])

# Stage 4
d = '2026-12-08-s4'
costs(4, d)
key = J('richter-schluessel.json')
label, use = {}, True
for line in open(LABELS):
    if line.startswith('window'):
        use = ' to 10 min' in line
    elif use and line.startswith('v-'):
        label[line[:4]] = line.split()[-1]
src = {c: J('faelle4', c, 'quelle.json') for c in key}
repos = [r for r, _ in Counter(src[c]['repo'] for c in key).most_common()]
cases = sorted(key)
G = {'all commits': cases, 'without the five planning commits': cases[5:]}
G.update({f'authorship label {x}': [c for c in cases if label[c] == x] for x in ('opus', 'codex', 'unresolved')})
diffs = {}
for judge in ('opus', 'fable'):
    row(4, judge, 'judge_cost_usd', 'all commits', '-', n=len(cases),
        total=sum(J('richter', c, f'lauf-{judge}.json')['total_cost_usd'] for c in cases))
    cnt, D, N = Counter(), {}, {}
    for c in cases:
        D[c] = N[c] = 0
        for b in J('richter', c, f'urteil-{judge}.json')['befunde']:
            who = [key[c][x] for x in 'AB' if b.get('in_' + x)]
            v = {'echt': 'real', 'nicht_echt': 'not_real', 'unklar': 'unclear'}[b['urteil']]
            if v == 'real':
                cnt['found_by_both' if len(who) == 2 else 'found_by_one', who[0] if len(who) == 1 else 'both'] += 1
            for m in who:
                cnt[v, m] += 1
                if v != 'real':
                    continue
                sign, flag = (1 if m == 'fable' else -1), later_fix(b.get('beleg', ''), src[c]['commit'])
                cnt['real_high_severity', m] += b.get('schwere') == 'hoch'
                cnt['real_flagged_later_fix', m] += flag
                D[c] += sign; N[c] += 0 if flag else sign
    for (v, m), x in sorted(cnt.items()):
        row(4, judge, f'findings_{v}', 'all commits', m, n=len(cases), total=x)
    for name, cs in G.items():
        row(4, judge, 'paired_difference', name, 'fable-opus', [D[c] for c in cs])
        row(4, judge, 'paired_difference_unflagged', name, 'fable-opus', [N[c] for c in cs])
    for i, r in enumerate(repos, 1):
        cs = [c for c in cases if src[c]['repo'] == r]
        row(4, judge, 'paired_difference', f'repository {i}', 'fable-opus', n=len(cs), total=sum(D[c] for c in cs))
        row(4, judge, 'paired_difference_unflagged', f'repository {i}', 'fable-opus', n=len(cs), total=sum(N[c] for c in cs))
    diffs[judge] = D
a, b = diffs['opus'], diffs['fable']
sg = lambda x: (x > 0) - (x < 0)
row(4, 'opus+fable', 'product_of_differences', 'all commits', 'fable-opus', n=25, total=sum(a[c] * b[c] for c in cases))
row(4, 'opus+fable', 'same_direction', 'all commits', 'fable-opus', n=25, total=sum(sg(a[c]) == sg(b[c]) for c in cases))
row(4, 'fable-opus', 'judge_gap', 'all commits', 'fable-opus', [b[c] - a[c] for c in cases])
