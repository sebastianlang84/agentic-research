"""Recompute the numbers in the report from results.csv. Standard library only."""

import csv
import sys
from pathlib import Path
from statistics import mean, stdev

OUTCOMES = ("confirmed", "no_effect", "false", "excluded_date", "duplicate")


def load(path):
    """Return the runs as {snapshot: {"no": row, "yes": row}} and refuse incomplete data."""
    pairs = {}
    for r in csv.DictReader(Path(path).open()):
        pair = pairs.setdefault(r["snapshot"], {})
        if r["lessons"] not in ("no", "yes") or r["lessons"] in pair:
            raise ValueError(f"{r['snapshot']}: unexpected or repeated run, lessons={r['lessons']}")
        if int(r["submitted"]) != sum(int(r[k]) for k in OUTCOMES):
            raise ValueError(f"{r['snapshot']}, lessons={r['lessons']}: outcomes do not add up")
        pair[r["lessons"]] = r
    for snapshot, pair in pairs.items():
        if len(pair) != 2 or pair["no"]["application"] != pair["yes"]["application"]:
            raise ValueError(f"{snapshot}: needs one run without and one with lessons for the same application")
    if len(pairs) != 12:
        raise ValueError(f"{len(pairs)} snapshots instead of 12")
    return pairs


def compare(pairs, label, no=None, yes=None):
    """Print the paired comparison; no and yes correct the confirmed findings per snapshot and kind of run."""
    n = {s: int(p["no"]["confirmed"]) + (no or {}).get(s, 0) for s, p in pairs.items()}
    y = {s: int(p["yes"]["confirmed"]) + (yes or {}).get(s, 0) for s, p in pairs.items()}
    d = [y[s] - n[s] for s in pairs]
    m, sd = mean(d), stdev(d)
    half = 2.201 * sd / len(d) ** 0.5  # t quantile, 11 degrees of freedom
    print(f"{label}: per run without {mean(n.values()):.2f}, with {mean(y.values()):.2f}; difference {m:.2f}, sd {sd:.2f}, "
          f"95% {m - half:.2f} to {m + half:.2f}; detectable with 46 snapshots {2.8 * sd / 46 ** 0.5:.2f}; "
          f"fewer / equal / more {sum(x < 0 for x in d)} / {sum(x == 0 for x in d)} / {sum(x > 0 for x in d)}")
    return d


# Findings that count differently in Table 2, per snapshot. All but one come from runs without lessons.
ADAPTER = {"S3": -1, "S5": -1, "S6": -1}
UNUSED = {"S3": -1, "S5": -3, "S6": -1}
MIXED = {"S2": -1, "S3": -2, "S5": -4, "S6": -1}


def main():
    pairs = load(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results.csv")
    for a in ("no", "yes"):
        rs = [p[a] for p in pairs.values()]
        words = [int(r["assignment_words"]) for r in rs]
        print(f"lessons={a}: runs {len(rs)}, " + ", ".join(f"{k} {sum(int(r[k]) for r in rs)}" for k in ("submitted", *OUTCOMES)))
        print(f"  confirmed per run {mean(int(r['confirmed']) for r in rs):.2f}, cost per run {mean(float(r['cost_usd']) for r in rs):.2f}, "
              f"seconds per run {mean(int(r['seconds']) for r in rs):.0f}, million tokens per run {mean(int(r['tokens']) for r in rs) / 1e6:.2f}, words {min(words)}-{max(words)}")
    d = compare(pairs, "as counted by the judge")
    for app in dict.fromkeys(p["no"]["application"] for p in pairs.values()):
        ds = [x for x, p in zip(d, pairs.values()) if p["no"]["application"] == app]
        print(f"  {app}: total difference {sum(ds)} in {len(ds)} snapshots")
    compare(pairs, "without the debatable finding in S12", {"S12": -1})
    compare(pairs, "without the three findings on the unused adapter", ADAPTER)
    compare(pairs, "without all five findings on unused components", UNUSED)
    compare(pairs, "without these five and the debatable one", {**UNUSED, "S12": -1})
    compare(pairs, "without these five and four partly affected", MIXED, {"S4": -1})
    compare(pairs, "with the findings excluded because of the date", {"S12": 1}, {"S11": 1, "S12": 1})


if __name__ == "__main__":
    main()
