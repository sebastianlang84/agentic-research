#!/usr/bin/env python3
"""Recompute the main numbers of the report from loading-counts.csv and rating-counts.csv.

Usage: python3 recount.py
"""
import csv, math, os, random
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = lambda n: list(csv.DictReader(open(os.path.join(HERE, n), encoding="utf-8")))


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return f"{k} of {n} ({100 * k / n:.1f} %, Wilson interval {c - h:.2f}-{c + h:.2f})"


def kappa(a, b):
    n, ca, cb = len(a), Counter(a), Counter(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def boot(same, reps=2000):
    rng, n = random.Random(1), len(same)
    xs = sorted(sum(same[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return f"{xs[int(.025 * reps)]:.2f}-{xs[int(.975 * reps)]:.2f}"


print("SKILL LOADED BEFORE A ROUTINE ACTION")
L = {r.pop("action"): {k: int(v or 0) for k, v in r.items()} for r in rows("loading-counts.csv")}
add = lambda c, ks=tuple(L): sum(L[k][c] for k in ks)
for k in L:
    print(f"  {k}: {wilson(L[k]['loaded'], L[k]['cases'])}")
print("  all four:", wilson(add("loaded"), add("cases")))
print("  named by a rule (commit, ticket):", wilson(add("loaded", ("commit", "ticket")), add("cases", ("commit", "ticket"))))
print("  the other two:", wilson(add("loaded", ("skill_file", "instruction_file")), add("cases", ("skill_file", "instruction_file"))))
print("  steps: first edition {} of {}; transcripts left {} of {}; real actions counted once {} of {}; without the study's own session {} of {}".format(
    *(add(c) for c in ("first_edition_loaded", "first_edition_cases", "surviving_loaded", "surviving_cases",
                       "distinct_loaded", "distinct_actions", "loaded", "cases"))))
lost = add("first_edition_cases") - add("surviving_cases")
print(f"  if all {lost} lost cases had been loads: {wilson(add('first_edition_loaded') + lost, add('first_edition_cases'))}")
t = L["ticket"]
print(f"  ticket, first match not an action: {t['first_match_help'] + t['first_match_other_text']} of {t['surviving_cases']}; "
      f"command help read first: {t['help_read_before_action']} of {t['cases']}")

print("\nPLACEMENT BY TWO RATERS")
R = defaultdict(lambda: defaultdict(list))
for r in rows("rating-counts.csv"):
    R[r["sample"], r["condition"]][r["aspect"]] += [r] * int(r["units"])
own = {"global": "GLOBAL", "project": "REPO", "skill": "SKILL"}
equal = lambda P: sum(r["opus"] == r["sonnet"] for r in P)
kap = lambda P: kappa([r["opus"] for r in P], [r["sonnet"] for r in P])
for key, T in R.items():
    P = T["place"]
    print(f"  {', '.join(key)}: same place {equal(P)} of {len(P)} ({boot([r['opus'] == r['sonnet'] for r in P])}), kappa {kap(P):.2f}; "
          f"same layer {equal(T['layer'])}; unsure {sum(r['opus'] == 'yes' for r in T['unsure'])} / {sum(r['sonnet'] == 'yes' for r in T['unsure'])}")
    if key[0] != "test3":
        continue
    for q in ("P1", "P2", "P3", "P4", "P5"):
        s = [r["same_place"] == "yes" for r in T["question"] if q in (r["opus"], r["sonnet"])]
        print(f"    {q}: same place {sum(s)} of {len(s)}" + ("  (not measured: fewer than 3 units)" if len(s) < 3 else "  below 2/3" if sum(s) / len(s) < 2 / 3 else ""))
    agreed = [r for r in P if r["opus"] == r["sonnet"]]
    moved = Counter(f"{r['source']} -> {r['opus']}" for r in agreed if r["opus"] != own[r["source"]])
    print(f"    agreed units assigned to another place: {sum(moved.values())} of {len(agreed)} {dict(moved)}")
    N = [r for r in P if r["source"] != "global"]
    print(f"    without the 15 global-file units: {equal(N)} of {len(N)}, kappa {kap(N):.2f}")
