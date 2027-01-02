#!/usr/bin/env python3
"""Recompute the main numbers of both reports from results.tsv (standard library only).

usage: python3 recount.py [results.tsv]
Intervals are two-sided 95% t intervals over paired case or commit differences and, like the
p-values, assume independent pairs.
"""
import csv, math, os, sys
from statistics import NormalDist

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.tsv')
T = {(r['stage'], r['scorer'], r['quantity'], r['subset'], r['arm_or_contrast']):
     (int(r['n']), float(r['sum']), float(r['sum_sq'] or 'nan')) for r in csv.DictReader(open(path), delimiter='\t')}


def total(stage, quantity, subset=None, arm=None, scorer=None):
    return sum(v[1] for k, v in T.items() if k[0] == stage and k[2] == quantity
               and subset in (None, k[3]) and arm in (None, k[4]) and scorer in (None, k[1]))


def t_cdf(t, df):
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    n, h = 4000, t / 4000
    return 0.5 + h / 3 * (f(0) + f(t) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, n)))


def t_crit(df):
    lo, hi = 0.0, 20.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < 0.975 else (lo, mid)
    return lo


def stats(n, s, q):
    """mean, SD, interval and p from n, sum and sum of squares"""
    m = s / n; sd = math.sqrt((q - s * s / n) / (n - 1)); se = sd / math.sqrt(n); h = t_crit(n - 1) * se
    return m, sd, m - h, m + h, 2 * (1 - t_cdf(abs(m) / se, n - 1))


def show(name, v):
    m, sd, lo, hi, p = stats(*v)
    print(f'  {name:<66} n={v[0]:<3} mean {m:+.2f}  SD {sd:.2f}  95% {lo:+.2f} to {hi:+.2f}  p={p:.5f}')
    return p


def differences(stage, scorer, quantity='paired_difference'):
    return {k: show(f'{k[4]}, {k[3]}', v) for k, v in T.items()
            if k[:3] == (stage, scorer, quantity) and not k[3].startswith('repository')}


print('STAGE 1  planted defects')
for s in ('opus', 'sonnet'):
    print(f"  scorer {s}: {total('1', 'points', scorer=s):.0f} of 80 points; further findings debatable "
          f"{total('1', 'further_findings_debatable', scorer=s):.0f}, false {total('1', 'further_findings_false', scorer=s):.0f}")

for stage in ('2', '2 rescored'):
    print(f'STAGE {stage}  natural defects, 12 runs per arm')
    for s in ('opus', 'sonnet'):
        print(f'  scorer {s}: ' + ', '.join(f"{a} {total(stage, 'points', arm=a, scorer=s):g}"
              f" ({total(stage, 'full_hits', arm=a, scorer=s):g} full)" for a in ('self', 'fable', 'opus', 'gpt')))
    print(f"  scorers agree on {total(stage, 'scorers_agree'):.0f} of 48")
    differences(stage, 'opus')

print('STAGE 2  nine variants of the rule: |difference from fresh Opus| > spread')
for s in ('opus', 'sonnet'):
    for arm in ('self', 'fable', 'gpt'):
        hints = 0
        for points, runs, spread in (('points_r1_r2', 8, 'spread_r1_r2'), ('points', 12, 'range_r1_r3'), ('points', 12, 'spread_r1_r2')):
            gap = abs(total('2', points, arm=arm, scorer=s) - total('2', points, arm='opus', scorer=s)) / runs
            own, ref = (total('2', spread, arm=a, scorer=s) / 4 for a in (arm, 'opus'))
            hints += sum(gap > x + 1e-9 for x in (max(own, ref), own, total('2', spread, scorer=s) / 16))
        print(f'  scorer {s}: {arm} against fresh opus counts as a hint in {hints} of 9')

print('STAGE 2  cases for a 0.2-point difference, normal approximation, alpha 0.05, power 0.8')
z = NormalDist().inv_cdf(0.975) + NormalDist().inv_cdf(0.8)
sd = stats(*T['2', 'opus', 'paired_difference', 'all cases', 'self-opus'])[1]
print(f'  self-opus: SD {sd:.2f} gives {(z * sd / 0.2) ** 2:.0f}; the hypothetical SD 0.32 gives {(z * 0.32 / 0.2) ** 2:.0f}')

print('STAGE 3  natural defects, three runs per case and arm')
print(f"  scorers agree on {total('3', 'scorers_agree'):.0f} of 189")
for sub, runs in (('all cases', 63), ('with headroom', 33)):
    n, v, _ = T['3', 'opus', 'within_cell_variance', sub, 'all arms']
    print(f'  {sub}: ' + ', '.join(f"{a} {total('3', 'points', sub, a):g}" for a in ('self', 'opus', 'fable'))
          + f' of {runs}; pooled within-cell SD {math.sqrt(v / n):.2f}')
differences('3', 'opus')

print('STAGE 4  25 commits, two judges')
main = {}
for j in ('opus', 'fable'):
    print(f' judge {j}')
    for a in ('fable', 'opus'):
        real, no, un = (total('4', f'findings_{q}', arm=a, scorer=j) for q in ('real', 'not_real', 'unclear'))
        print(f"  {a}: {real:.0f} real of {real + no + un:.0f} ({real / (real + no + un):.0%}), {no:.0f} not real, {un:.0f} unclear; "
              f"{total('4', 'findings_real_flagged_later_fix', arm=a, scorer=j):.0f} of the real ones flagged as possibly citing a later fix")
    p = differences('4', j)
    main[j] = p['4', j, 'paired_difference', 'all commits', 'fable-opus']
    print('  without flagged findings:')
    differences('4', j, 'paired_difference_unflagged')
    for r in ('repository 1', 'repository 2'):
        print(f"  {r}: n={T['4', j, 'paired_difference', r, 'fable-opus'][0]}, sum {total('4', 'paired_difference', r, scorer=j):+.0f}, "
              f"without flagged findings {total('4', 'paired_difference_unflagged', r, scorer=j):+.0f}")
lo, hi = sorted(main.values())
print(f'  Holm-adjusted p for the two judges: {2 * lo:.5f} and {max(2 * lo, hi):.5f}')
(n, a, aa), (_, b, bb) = (T['4', j, 'paired_difference', 'all commits', 'fable-opus'] for j in ('opus', 'fable'))
ab = total('4', 'product_of_differences')
print(f"  judges: correlation {(ab - a * b / n) / math.sqrt((aa - a * a / n) * (bb - b * b / n)):.2f}, same direction in {total('4', 'same_direction'):.0f} of 25")
show('gap between the judges', T['4', 'fable-opus', 'judge_gap', 'all commits', 'fable-opus'])

print('COST  recorded list price, USD')
runs = [total(s, 'cost_usd') for s in '1234']
print('  review runs, stages 1 to 4: ' + ', '.join(f'{x:.2f}' for x in runs) + f"; stage-4 judging {total('4', 'judge_cost_usd'):.2f}; "
      f"together {sum(runs) + total('4', 'judge_cost_usd'):.2f}; pre-screen and test {total('2 pre-screen and test', 'cost_usd'):.2f}")
for s, arms in (('2', ('self', 'opus', 'fable')), ('3', ('self', 'opus', 'fable')), ('4', ('opus', 'fable'))):
    print(f'  stage {s} per run: ' + ', '.join(f"{a} {T[s, '-', 'cost_usd', 'all runs', a][1] / T[s, '-', 'cost_usd', 'all runs', a][0]:.2f}" for a in arms))
