"""Recount where objections and misses recur across the six drafts of each task.

Reads the locked judgments of the paired study (private) and cases.csv (in the repository).
Writes recurrence.csv (one row per task and recurring defect), matrix.csv (one row per draft of
the weekly-chart task and per draft with a recurring defect) and recurrence.json (totals).
"""

import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Claude Opus 5.6 read all 22 false objections of the weekly-chart task and sorted them by premise.
# Keys are the first characters of the claim ids.
FAMILIES = {
    "unfinished-week": "bea6f 09ff7 f6654 10be4 3421f b65d5 5a200 46a6e 38c59 db3a5 90dd8 42022 83e64 dd65e",
    "unfinished-week-via-missing-date": "7c4ef d7b97 bcfbc 61588 8bfc3",
    "two-values-from-different-weeks": "a8bd0 b2871 293be",
}
FAMILY = {k: name for name, keys in FAMILIES.items() for k in keys.split()}

HERE = Path(__file__).resolve().parent
PAIRED = HERE.parent / "paired"
sys.path.insert(0, str(PAIRED))
from compare_result import compare  # noqa: E402
from compare_run import paths, read  # noqa: E402


def main():
    objections = Counter()
    listed, weekly_premise, followup = Counter(), defaultdict(bool), Counter()
    first_false = defaultdict(lambda: Counter())
    present, flagged = defaultdict(set), defaultdict(set)
    drafts_defect, drafts_hit = set(), Counter()
    weekly, matrix, cells = [], [], {}
    for n in range(1, 61):
        rep, task, arm, _, folder = paths(n)
        rows = compare(folder)
        masked, ruled = read(folder / "masked.json"), read(folder / "rulings.json")
        record = read(folder / "inspection.json")
        seen = set()
        for i, r in enumerate(record["policies"]["A"]["rounds"]):
            seen |= set(r["claims"])
            for k in r["claims"]:
                label = ruled["claims"][k]["label"]
                family = FAMILY[k[:5]] if task == 1 and label == "false" else ""
                listed[task, rep, arm, "follow-up" if i else "first", label, family] += 1
                if not i and family.startswith("unfinished-week"):
                    weekly_premise[n] = True
                if i:
                    for d in ruled["claims"][k]["detects"]:
                        followup[task, d] += 1
        for k in seen:
            objections[task, ruled["claims"][k]["label"]] += 1
        for p in "ABC":
            first = rows[p]["initial"]
            if first["false"]:
                first_false[p][task] += 1
            for d in first["defects"]:
                present[task, d].add(n)
            for d in first["hits"]:
                flagged[p, task, d].add(n)
            drafts_hit[p] += bool(first["hits"])
        cells[n] = (task, rep, arm, {p: rows[p]["initial"] for p in "ABC"})
        if task == 1:
            weekly.append(dict(draft=f"{rep}-{arm}", **{p: dict(
                known_defect_before=bool(rows[p]["initial"]["defects"]), repaired=len(record["policies"][p]["rounds"]) > 1,
                new_defect_after_repair=bool(rows[p]["introduced"]), automatic=rows[p]["automatic"],
                supported=rows[p]["accepted"]) for p in "ABC"}))
        if rows["A"]["initial"]["defects"]:
            drafts_defect.add(n)

    recurring = [k for k, v in sorted(present.items()) if len(v) >= 4]
    with (HERE / "recurrence.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task", "defect", "drafts_with_defect", "flagged_A", "flagged_B", "flagged_C", "follow_up_A"])
        for t, d in recurring:
            if t <= 8:
                w.writerow([t, d, len(present[t, d])] + [len(flagged[p, t, d]) for p in "ABC"] + [followup[t, d]])

    with (HERE / "objections.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task", "sequence", "test_system", "review", "judgment", "family", "count"])
        w.writerows([*k, c] for k, c in sorted(listed.items()))

    for n, (task, rep, arm, first) in cells.items():
        keys = [d for t, d in recurring if t == task and t <= 8]
        for item in (["false-alarm-unfinished-week"] if task == 1 else keys):
            for p in "ABC":
                if task == 1:
                    # Under B and C no first review of this task holds any false objection.
                    if p != "A" and first[p]["false"]:
                        raise SystemExit(f"sort the false objections of draft {n} under {p} first")
                    state = "raised" if p == "A" and weekly_premise[n] else "quiet"
                elif item not in first[p]["defects"]:
                    state = "absent"
                else:
                    state = "found" if item in first[p]["hits"] else "missed"
                matrix.append([task, item, rep, arm, p, state])
    with (HERE / "matrix.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task", "item", "sequence", "test_system", "policy", "state"])
        w.writerows(sorted(matrix))

    # Null model: the same number of first-review hits scattered at random over the same chances.
    slots = [j for j, k in enumerate(k for k in recurring if k[0] <= 8) for _ in present[k]]
    hits = sum(len(flagged["A", *k]) for k in recurring if k[0] <= 8)
    empty = sum(not flagged["A", *k] for k in recurring if k[0] <= 8)
    rng = random.Random(1)
    draws = 200_000
    as_many = sum(len(set(slots)) - len(set(rng.sample(slots, hits))) >= empty for _ in range(draws))
    # Stricter null model: keep the number of hits in each task and scatter them only inside it.
    by_task, per_task = defaultdict(list), Counter()
    for k in recurring:
        if k[0] <= 8:
            by_task[k[0]] += [k] * len(present[k])
            per_task[k[0]] += len(flagged["A", *k])
    names = sum(k[0] <= 8 for k in recurring)
    within = sum(names - len({x for t, s in by_task.items() for x in rng.sample(s, per_task[t])}) >= empty
                 for _ in range(draws))

    cases = [r for r in csv.DictReader((PAIRED / "cases.csv").open()) if r["policy"] == "A"]
    effects = defaultdict(lambda: [0, 0.0])
    without = defaultdict(lambda: [0, 0.0])
    for r in cases:
        if float(r["repair_s"] or 0) > 0:
            for table in (effects,) if r["case"].endswith("-01") else (effects, without):
                table[r["original_effect"]][0] += 1
                table[r["original_effect"]][1] += float(r["repair_s"])
    main_tasks = [k for k in recurring if k[0] <= 8]
    out = dict(
        objections={f"{t}": {l: objections[t, l] for l in ("valid", "false", "open")} for t in range(1, 11)},
        objection_totals={l: sum(v for (_, x), v in objections.items() if x == l) for l in ("valid", "false", "open")},
        drafts_with_false_first_objection={p: dict(sorted(c.items())) for p, c in first_false.items()},
        repair_rounds_A=effects,
        repair_rounds_A_without_task_1=without,
        recurring_tasks_1_to_8=len(main_tasks),
        never_flagged_tasks_1_to_8={p: sum(not flagged[p, *k] for k in main_tasks) for p in "ABC"},
        recurring_all=len(recurring),
        never_flagged_all={p: sum(not flagged[p, *k] for k in recurring) for p in "ABC"},
        drafts_with_known_defect=len(drafts_defect),
        drafts_with_hit=dict(drafts_hit),
        weekly_task=weekly,
        chance=dict(first_review_hits_A=hits, chances=len(slots), defects_without_hit=empty,
                    share_of_random_draws_with_as_many=as_many / draws, draws=draws,
                    share_keeping_hits_per_task=within / draws),
    )
    (HERE / "recurrence.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
