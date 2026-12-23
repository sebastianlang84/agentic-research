"""Recompute the report's main numbers from the published tables alone.

Reads cases.csv (one row per draft and procedure), objections.csv (objections under procedure A by
draft, review and judgment) and matrix.csv (one row per draft, item and procedure). Needs only the Python standard library.
Run: python3 recount.py [folder with cases.csv]
"""

import csv
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def num(row, key):
    return float(row[key] or 0)


def main():
    cases = rows((Path(sys.argv[1]) if len(sys.argv) > 1 else HERE) / "cases.csv")
    weekly = [r for r in cases if r["case"].endswith("-01")]
    rest = [r for r in cases if r not in weekly]

    print("Table 1 (A / B / C)")
    lines = (
        ("false objections", lambda r: num(r, "false")),
        ("correct findings, first review", lambda r: num(r, "initial_hits")),
        ("repairs", lambda r: num(r, "repair_s") > 0),
        ("accepted automatically", lambda r: num(r, "automatic")),
        ("accepted, no known defect", lambda r: num(r, "screened")),
        ("accepted, unresolved", lambda r: num(r, "automatic") and num(r, "open") > 0),
        ("drafts with an extra defect let through", lambda r: num(r, "new_escapes") > 0),
        ("total seconds", lambda r: num(r, "wall")),
    )
    for name, value in lines:
        print(f"  {name}: " + " / ".join(f"{sum(value(r) for r in cases if r['policy'] == p):.0f}" for p in "ABC"))
    print("  total seconds without the weekly chart: "
          + " / ".join(f"{sum(num(r, 'wall') for r in rest if r['policy'] == p):.0f}" for p in "ABC"))

    print("  (The report adds 162 s to B and C, 146 s without the weekly chart, for choosing the excerpts once.)")

    for title, table in (("all tasks", cases), ("without the weekly chart", rest)):
        spent = defaultdict(list)
        for r in table:
            if r["policy"] == "A" and num(r, "repair_s") > 0:
                spent[r["original_effect"]].append(num(r, "repair_s"))
        total = sum(map(sum, spent.values()))
        print(f"Repairs under A, {title}: " + ", ".join(
            f"{k} {len(v)} ({sum(v):.1f} s, {100 * sum(v) / total:.1f} %)" for k, v in sorted(spent.items())))

    objections = rows(HERE / "objections.csv")
    count = lambda **want: sum(int(r["count"]) for r in objections if all(r[k] == v for k, v in want.items()))
    print("Objections under A: " + ", ".join(f"{j} {count(judgment=j)}" for j in ("valid", "false", "open")))
    print(f"False objections in the weekly chart task: {count(task='1', judgment='false')}")
    for family in sorted({r["family"] for r in objections} - {""}):
        print(f"  {family}: {count(family=family)}, in first reviews {count(family=family, review='first')}")
    drafts = {(r["sequence"], r["test_system"]) for r in objections
              if r["review"] == "first" and r["family"].startswith("unfinished-week")}
    print(f"  drafts whose first review assumed an unfinished week: {len(drafts)} of 6")

    matrix = rows(HERE / "matrix.csv")
    raised = {p: sum(r["state"] == "raised" for r in matrix if r["policy"] == p) for p in "ABC"}
    print(f"Weekly chart drafts whose first review assumed an unfinished week: {raised}")
    found, chances = defaultdict(int), defaultdict(int)
    for r in matrix:
        if r["state"] in ("found", "missed"):
            key = r["policy"], r["task"], r["item"]
            chances[key] += 1
            found[key] += r["state"] == "found"
    for p in "ABC":
        mine = [k for k in chances if k[0] == p]
        print(f"Recurring defects under {p}: {len(mine)}, never reported in a first review: "
              f"{sum(not found[k] for k in mine)}")

    mine = [k for k in chances if k[0] == "A"]
    slots = [k for k in mine for _ in range(chances[k])]
    hits, empty = sum(found[k] for k in mine), sum(not found[k] for k in mine)
    rng, draws = random.Random(1), 200_000
    as_many = sum(len(mine) - len(set(rng.sample(slots, hits))) >= empty for _ in range(draws))
    print(f"Chance check: {hits} reports in {len(slots)} chances; {as_many} of {draws} random "
          f"scatterings left {empty} or more defects unreported")
    tasks = {k[1] for k in mine}
    inside = {t: ([k for k in slots if k[1] == t], sum(found[k] for k in mine if k[1] == t)) for t in tasks}
    as_many = sum(len(mine) - len({x for s, n in inside.values() for x in rng.sample(s, n)}) >= empty
                  for _ in range(draws))
    print(f"With the reports of each task kept inside the task: {as_many} of {draws}")


if __name__ == "__main__":
    main()
