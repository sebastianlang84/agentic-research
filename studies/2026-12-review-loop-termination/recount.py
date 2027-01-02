"""Recomputes the main numbers of the report from results.tsv. Standard library only.
usage: python3 recount.py"""
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

RULES = ["A0-baseline", "A1-scoped", "A2-count", "A3-saturation", "A4-combined"]
SETTINGS = [("job_config_gate", "no", "Control gate"), ("run_health", "no", "Watchdog, input open"),
            ("run_health", "yes", "Watchdog, contract stated")]
LIMIT = 8

with open(Path(__file__).with_name("results.tsv"), newline="") as fh:
    rows = list(csv.DictReader(fh, delimiter="\t"))
loops = defaultdict(list)  # (program, contract, rule, status, repetition) -> findings per round
for r in rows:
    if r["status"] in ("counted", "resumed", "replaced_run"):
        loops[r["program"], r["input_contract"], r["rule"], r["status"], r["repetition"]].append(
            (int(r["round"]), int(r["blocker_major"])))
loops = {k: [n for _, n in sorted(v)] for k, v in loops.items()}


def pick(program, contract, rule, status="counted"):
    return [v for k, v in sorted(loops.items()) if k[:4] == (program, contract, rule, status)]


def end(loop):
    return str(len(loop)) if loop[-1] == 0 else f">{len(loop)}"


print("Round in which each loop ended (0 BLOCKER, 0 MAJOR); in brackets: findings summed over its rounds")
for program, contract, label in SETTINGS:
    for rule in RULES:
        found = pick(program, contract, rule)
        cells = ", ".join(f"{end(v)} ({sum(v)})" for v in found) or "not run"
        print(f"  {label:26} {rule:14} {cells}")
print("  Resumed-reviewer baseline (limit 3):", pick("run_health", "no", "A0-baseline", "resumed"))
for rule in RULES[:2]:
    print(f"  Replaced runs, contract stated, {rule}:", ", ".join(map(end, pick("run_health", "yes", rule, "replaced_run"))))

print("\nRound balance")
status = Counter(r["status"] for r in rows)
main = sum(r["status"] == "counted" and r["input_contract"] == "no" for r in rows)
print(f"  main comparison {main}, contract stated {status['counted'] - main}, resumed {status['resumed']}, "
      f"replaced runs {status['replaced_run']}, pilot {status['pilot']}")
print("  analysed rounds:", sum(status[s] for s in ("counted", "resumed", "replaced_run", "pilot")))
print(f"  not included: {status['replaced_review']} replaced reviews, {status['pilot_refused']} refused pilot round")
for old in (r for r in rows if r["status"] == "replaced_review"):
    new = next(r for r in rows if r["status"] == "counted" and all(
        r[k] == old[k] for k in ("program", "input_contract", "rule", "repetition", "round")))
    print(f"    {old['rule']} repetition {old['repetition']} round {old['round']}: "
          f"{old['blocker_major']} findings, then {new['blocker_major']}")

print("\nAuthor cost outside the pilot")
steps = [r for r in rows if r["author_cost_usd"] and r["status"] != "pilot"]
cost = lambda rs: sum(float(r["author_cost_usd"]) for r in rs)
mid = lambda values: int(median(values) + 0.5)  # halves are rounded up, as in the report
print(f"  {len(steps)} author steps, {sum(int(r['author_calls']) for r in steps)} calls, ${cost(steps):.2f}; "
      f"watchdog ${cost([r for r in steps if r['program'] == 'run_health']):.2f}")
print("  Watchdog per round: reviews, median review s, mean author $, median author s")
for n in range(1, LIMIT + 1):
    reviews = [r for r in rows if r["program"] == "run_health" and r["round"] == str(n)
               and r["status"] in ("counted", "resumed", "replaced_run")]
    done = [r for r in reviews if r["author_cost_usd"]]
    tail = f"{mean(float(r['author_cost_usd']) for r in done):.2f}  {mid(int(r['author_seconds']) for r in done)}" if done else "-"
    print(f"    {n}  {len(reviews):2}  {mid(int(r['review_seconds']) for r in reviews)}  {tail}")
