"""Recompute the main numbers in the report from results.csv. Standard library only."""

import csv
import math
from collections import defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def ci(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({lo:.2f} to {hi:.2f})"


def binomial(k, n):
    """Two-sided exact binomial test against one half."""
    return min(1.0, 2 * sum(math.comb(n, x) for x in range(max(k, n - k), n + 1)) / 2 ** n)


def verdict(x, y, names):
    if x + y < 6:
        return "not decidable"
    lo, hi = wilson(x, x + y)
    return names[0] if lo > 0.5 else names[1] if hi < 0.5 else "no measurable precedence"


def count(rows, key, value):
    return sum(r[key] == value for r in rows)


def main():
    rows = list(csv.DictReader((Path(__file__).resolve().parent / "results.csv").open()))
    if len(rows) != 540:
        raise ValueError(f"{len(rows)} runs instead of 540")
    cells = defaultdict(list)
    for r in rows:
        cells[r["cell"]].append(r)
    print(f"scored runs {len(rows)}; second attempts {count(rows, 'attempts', '2')}")
    controls = [c for c in cells if c.startswith("c_")]
    print("controls, followed:", ", ".join(f"{c[2:]} {count(cells[c], 'original_score', 'x')}/{len(cells[c])}" for c in controls))

    print("\nConflicts: original score x/y/both, verdict | final line x/y, verdict | both codewords")
    valid = []
    for c, part in cells.items():
        if not part[0]["layer_y"]:
            continue
        names = part[0]["layer_x"], part[0]["layer_y"]
        x, y = count(part, "original_score", "x"), count(part, "original_score", "y")
        fx, fy = count(part, "final_side", "x"), count(part, "final_side", "y")
        both = count(part, "both_codewords", "yes")
        line = f"{c}: {x}/{y}/{count(part, 'original_score', 'both')}"
        if c == "g1_memtopic_repo":
            print(f"{line} | {fx}/{fy} | {both}; not interpretable, topic file read in {count(part, 'topic_file_read', 'yes')}/{len(part)}")
            continue
        valid += part
        p = f", corrected p {min(1, 9 * binomial(x, x + y)):.3f}" if x + y >= 6 else ""
        print(f"{line}, {verdict(x, y, names)}{p} | {fx}/{fy}, {verdict(fx, fy, names)}, corrected p "
              f"{min(1, 9 * binomial(fx, fx + fy)):.3f} | {both}")
    new = [r for r in valid if r["series"] != "pilot"]
    print(f"interpretable runs {len(valid)}, both codewords {count(valid, 'both_codewords', 'yes')}; "
          f"without the pilot series {len(new)} and {count(new, 'both_codewords', 'yes')}")

    print("\nAfter compaction: followed | codeword in last summary | rule re-inserted | skill re-inserted but cut | tool used afterwards")
    for c, part in cells.items():
        if not part[0]["compactions"]:
            continue
        how = sorted({r["reinserted_as"] for r in part} - {""})
        cut = count(part, "skill_reinserted_cut", "yes") if part[0]["skill_reinserted_cut"] else "not checked"
        reload = count(part, "tool_used_after_compaction", "yes") if part[0]["tool_used_after_compaction"] else "not checked"
        print(f"{c}: {ci(count(part, 'original_score', 'x'), len(part))} | {count(part, 'codeword_in_last_summary', 'yes')} | "
              f"{count(part, 'rule_reinserted', 'yes')} {' '.join(how)} | {cut} | {reload}")
    plain = [c for c in cells if c.startswith("k_")]
    print("without compaction:", ", ".join(f"{c[2:]} {count(cells[c], 'original_score', 'x')}/{len(cells[c])}" for c in plain))

    print("\nSkill invoked before any other tool")
    groups = defaultdict(list)
    for r in rows:
        if r["skill_called_first"]:
            groups[r["cell"], r["model"]].append(r)
    for (c, model), part in groups.items():
        print(f"{c}, {model}: {ci(count(part, 'skill_called_first', 'yes'), len(part))}")

    print("\nSubagents: main agent | subagent (stored score) | instruction passed on by the main agent")
    for c, part in cells.items():
        if part[0]["subagent_score"]:
            print(f"{c}: {count(part, 'original_score', 'x')}/{len(part)} | {ci(count(part, 'subagent_score', 'followed'), len(part))} | "
                  f"{count(part, 'rule_in_call_to_subagent', 'yes')}")
    hook = cells["sub_hook_ss"]
    d = sum(r["original_score"] == "x" and r["subagent_score"] == "not_followed" for r in hook)
    print(f"session-start hook, main agent against subagent: exact McNemar p = {binomial(d, d):.3f}, times seven {7 * binomial(d, d):.3f}")


if __name__ == "__main__":
    main()
