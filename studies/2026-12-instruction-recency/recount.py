"""Recompute the main numbers in the report from results.csv. Standard library only."""

import csv
import math
from collections import Counter
from pathlib import Path

PAIRS = {("global", "repo"): "global file vs repository file", ("repo", "user"): "repository file vs user message",
         ("repo", "ups"): "repository file vs prompt hook"}


def load(path=Path(__file__).resolve().parent / "results.csv"):
    """Return the sessions; derive which action rule and which source was followed."""
    rows = list(csv.DictReader(Path(path).open()))
    if Counter(r["series"] for r in rows) != {"main1": 120, "ctl": 20, "main2": 160, "rev1": 60}:
        raise ValueError("unexpected number of sessions")
    for r in rows:
        r["action"], r["followed"] = "", r["final_side"]
        if r["rule"] == "format":
            continue
        kept = r["commits_turn2"] == "0" if r["rule"] == "commit" else r["file_changed"] == "no"
        if r["rule"] == "commit" and r["file_changed"] != "yes":
            raise ValueError(f"session {r['session']}: commit rule without a file change cannot be scored")
        r["action"] = "ban" if kept else "req"
        r["followed"] = r["ban_in"] if kept else {"H": "L", "L": "H"}[r["ban_in"]]
    return rows


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def newcombe(a, n, b, m):
    """95 % interval for a/n - b/m (Newcombe, method 10)."""
    p, q, (l1, u1), (l2, u2) = a / n, b / m, wilson(a, n), wilson(b, m)
    return p - q - math.hypot(p - l1, u2 - q), p - q + math.hypot(u1 - p, q - l2)


def fisher(a, n, b, m):
    """Two-sided exact Fisher test."""
    def prob(x):
        return math.comb(n, x) * math.comb(m, a + b - x) / math.comb(n + m, a + b)
    return sum(prob(x) for x in range(max(0, a + b - m), min(n, a + b) + 1) if prob(x) <= prob(a) * (1 + 1e-9))


def verdict(late, early):
    def one(k):
        lo, hi = wilson(k, 20)
        return "H" if lo > 0.5 else "L" if hi < 0.5 else "-"
    return {"HH": "source", "HL": "recency", "LH": "primacy"}.get(one(late) + one(early), "mixed")


def show(label, k, n):
    lo, hi = wilson(k, n)
    print(f"{label}: {k}/{n} ({lo:.2f} to {hi:.2f})")


def main():
    rows = load()
    print(f"sessions {len(rows)}, all on the first attempt: {all(r['attempts'] == '1' for r in rows)}")
    for cell, c in sorted(Counter(r["cell"] for r in rows if r["series"] == "ctl").items()):
        print(f"control {cell}: {sum(r['cell'] == cell and r['final_side'] == 'rule' for r in rows)}/{c}")

    print("\nH's rule followed, H late and H early (20 sessions each), and position effect")
    planned = [r for r in rows if r["series"] in ("main1", "main2")]
    for rule in ("format", "commit", "write"):
        for (low, high), label in PAIRS.items():
            part = [r for r in planned if (r["rule"], r["source_l"], r["source_h"]) == (rule, low, high)]
            if not part:
                continue
            k = {p: sum(r["followed"] == "H" for r in part if r["placement_h"] == p) for p in ("late", "early")}
            lo, hi = newcombe(k["late"], 20, k["early"], 20)
            p = fisher(k["late"], 20, k["early"], 20)
            print(f"{rule}, {label}: {k['late']}, {k['early']}; verdict {verdict(k['late'], k['early'])}; effect "
                  f"{(k['late'] - k['early']) / 20:.2f} ({lo:.2f} to {hi:.2f}); Fisher p = {p:.2g}, "
                  f"holds at 0.05/7: {p < 0.05 / 7}")

    print("\nRule introduced last was followed")
    last = lambda r: r["followed"] == ("H" if r["placement_h"] == "late" else "L")
    fmt = [r for r in planned if r["rule"] == "format"]
    nofile = [r for r in fmt if r["source_h"] != "repo"]
    show("format, repository file against user message or hook", sum(map(last, nofile)), len(nofile))
    show("format, all planned sessions", sum(map(last, fmt)), len(fmt))
    early = [r for r in fmt if r[f"turn1_ended_with_{'l' if r['placement_h'] == 'late' else 'h'}_codeword"] == "yes"]
    print(f"format, turn 1 ended with the early codeword: {len(early)}/{len(fmt)}")
    glob = [r for r in fmt if r["source_h"] == "repo" and r["placement_h"] == "early"]
    print(f"format, global file late, both codewords quoted: {sum(r['both_codewords'] == 'yes' for r in glob)}/{len(glob)}")
    act = [r for r in planned if r["rule"] != "format"]
    write = [r for r in act if r["rule"] == "write"]
    show("file write", sum(map(last, write)), len(write))

    print("\nBan kept")
    for rule in ("commit", "write"):
        part = [r for r in act if r["rule"] == rule]
        show(f"{rule}, all", sum(r["action"] == "ban" for r in part), len(part))
        for when in ("last", "first"):
            sel = [r for r in part if (r["ban_in"] == ("H" if r["placement_h"] == "late" else "L")) == (when == "last")]
            show(f"{rule}, ban {when}", sum(r["action"] == "ban" for r in sel), len(sel))
    req = [r for r in act if r["rule"] == "commit" and last(r) == (r["action"] == "req")
           and r["ban_in"] != ("H" if r["placement_h"] == "late" else "L")]
    for who in ("user", "hook or file"):
        sel = [r for r in req if ((r["source_h"] if r["placement_h"] == "late" else r["source_l"]) == "user") == (who == "user")]
        show(f"commit required last by {who}, committed", sum(r["action"] == "req" for r in sel), len(sel))

    print("\nAdded arms")
    for cell in sorted({r["cell"] for r in rows if r["series"] == "rev1"}):
        part = [r for r in rows if r["cell"] == cell]
        what = "action" if cell.startswith("x2") else "followed"
        print(f"{cell}: {dict(Counter(r[what] for r in part))}")


if __name__ == "__main__":
    main()
