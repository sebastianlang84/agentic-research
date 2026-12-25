"""Recompute the numbers in the report from results.csv. Standard library only."""

import csv
import sys
from pathlib import Path
from statistics import mean, stdev

OUTCOMES = ("valid", "no_effect", "false", "excluded_date", "duplicate")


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


def compare(pairs, label, correction=None):
    """Print the paired comparison; correction changes the valid findings without lessons."""
    no = {s: int(p["no"]["valid"]) + (correction or {}).get(s, 0) for s, p in pairs.items()}
    d = [int(p["yes"]["valid"]) - no[s] for s, p in pairs.items()]
    m, s = mean(d), stdev(d)
    half = 2.201 * s / len(d) ** 0.5  # t quantile, 11 degrees of freedom
    print(f"{label}: valid per run without {mean(no.values()):.2f}; paired difference {m:.2f}, sd {s:.2f}, "
          f"95% {m - half:.2f} to {m + half:.2f}; detectable with 46 snapshots {2.8 * s / 46 ** 0.5:.2f}; "
          f"fewer / equal / more {sum(x < 0 for x in d)} / {sum(x == 0 for x in d)} / {sum(x > 0 for x in d)}")


def main():
    pairs = load(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results.csv")
    for a in ("no", "yes"):
        rs = [p[a] for p in pairs.values()]
        words = [int(r["assignment_words"]) for r in rs]
        print(f"lessons={a}: runs {len(rs)}, " + ", ".join(f"{k} {sum(int(r[k]) for r in rs)}" for k in ("submitted", *OUTCOMES)))
        print(f"  valid per run {mean(int(r['valid']) for r in rs):.2f}, cost per run {mean(float(r['cost_usd']) for r in rs):.2f}, "
              f"seconds per run {mean(int(r['seconds']) for r in rs):.0f}, words {min(words)}-{max(words)}")
    compare(pairs, "main")
    compare(pairs, "debatable finding in S12 counted as without effect", {"S12": -1})


if __name__ == "__main__":
    main()
