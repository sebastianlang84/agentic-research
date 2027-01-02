#!/usr/bin/env python3
"""Agreement between two raters' placement labels: raw agreement and Cohen's kappa per axis,
per stratum, with the disagreeing units listed. Bootstrap 95 % interval for raw agreement.

Usage: python3 uebereinstimmung.py daten/stichprobe.json <part> labels-a.json labels-b.json
"""
import json, random, sys
from collections import Counter


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def boot(a, b, reps=2000, seed=1):
    rng, n, xs = random.Random(seed), len(a), []
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        xs.append(sum(a[i] == b[i] for i in idx) / n)
    xs.sort()
    return xs[int(.025 * reps)], xs[int(.975 * reps)]


def main():
    sample, part, fa, fb = sys.argv[1:5]
    units = {u["id"]: u for u in json.load(open(sample))[part]}
    la = {x["id"]: x for x in json.load(open(fa))}
    lb = {x["id"]: x for x in json.load(open(fb))}
    ids = [i for i in units if i in la and i in lb]
    res = {"part": part, "n": len(ids), "raters": [fa, fb], "axes": {}}
    for axis in ("place", "layer"):
        a = [la[i][axis] for i in ids]
        b = [lb[i][axis] for i in ids]
        po, k = kappa(a, b)
        lo, hi = boot(a, b)
        per = {}
        for s in ("global", "repo", "skill"):
            sid = [i for i in ids if units[i]["stratum"] == s]
            per[s] = round(sum(la[i][axis] == lb[i][axis] for i in sid) / len(sid), 3) if sid else None
        res["axes"][axis] = {
            "agreement": round(po, 3), "ci95": [round(lo, 3), round(hi, 3)], "kappa": round(k, 3),
            "per_stratum": per, "dist_a": Counter(a), "dist_b": Counter(b),
            "disagreements": [{"id": i, "a": la[i][axis], "b": lb[i][axis],
                               "text": units[i]["text"][:140]} for i in ids if la[i][axis] != lb[i][axis]],
        }
    both = sum(la[i]["place"] == lb[i]["place"] and la[i]["layer"] == lb[i]["layer"] for i in ids)
    res["both_axes_agreement"] = round(both / len(ids), 3)
    json.dump(res, sys.stdout, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
