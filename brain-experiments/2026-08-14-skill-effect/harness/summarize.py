#!/usr/bin/env python3
"""Collect every score.json into results.jsonl and print the grid.

Every run is listed, including the ones that crashed or timed out — a run that produced nothing is
a result about the arm it was in, not a gap to be quietly dropped.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

EXP = Path(__file__).resolve().parent.parent
WORK = Path(os.environ["WORK"])


def is_cell(name: str) -> bool:
    """A grid cell, as opposed to a validation run or an abandoned attempt.

    `SMOKE-*` are the attester's own validation runs — base tree and reference-fix tree, proving
    the scorer can both fail and pass. `ATTEMPT-*` are runs that died on infrastructure rather
    than on the task, kept in results.jsonl because a discarded run should be visible, but out of
    the aggregate because they say nothing about the arm they were in.
    """
    return not (name.startswith("SMOKE") or name.startswith("ATTEMPT"))


def main() -> None:
    rows = []
    for run in sorted((WORK / "runs").iterdir()):
        if run.name.startswith("SMOKE"):
            continue
        if (run / "score.json").exists():
            row = json.loads((run / "score.json").read_text())
        elif (run / "meta.json").exists():
            row = json.loads((run / "meta.json").read_text())
            row |= {"primary_pass": None, "guardrail_pass": None, "unscored": True}
        else:
            row = {"case": run.name, "arm": "?", "rep": 0, "no_meta": True,
                   "primary_pass": None, "guardrail_pass": None}
        rows.append(row | {"run_dir": run.name})

    # The diffs are the evidence a reader needs to disagree with the scoring, so they travel with
    # the numbers. The full event transcripts stay in the scratch workspace — too large to commit,
    # and nothing in the metric depends on them.
    out = EXP / "runs" / "results.jsonl"
    out.parent.mkdir(exist_ok=True)
    diffs = out.parent / "diffs"
    diffs.mkdir(exist_ok=True)
    for run in sorted((WORK / "runs").iterdir()):
        patch = run / "diff.patch"
        if patch.exists() and not run.name.startswith("SMOKE"):
            shutil.copyfile(patch, diffs / f"{run.name}.patch")
    with out.open("w", encoding="utf-8") as fh:
        for row in sorted(rows, key=lambda r: (r.get("case", ""), r.get("arm", ""), r.get("rep", 0))):
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    print(f"{'case':5} {'arm':6} {'rep':>3}  {'primary':8} {'guard':6} {'turns':>5} {'usd':>7} {'sec':>5}")
    for row in sorted(rows, key=lambda r: (r.get("case", ""), r.get("arm", ""), r.get("rep", 0))):
        cost = row.get("total_cost_usd")
        print(f"{row.get('case','?'):5} {row.get('arm','?'):6} {row.get('rep',0):>3}  "
              f"{str(row.get('primary_pass')):8} {str(row.get('guardrail_pass')):6} "
              f"{str(row.get('num_turns','')):>5} {(f'{cost:.2f}' if cost else ''):>7} "
              f"{str(row.get('wall_seconds','')):>5}")

    print()
    cells = [r for r in rows if is_cell(r.get("run_dir", ""))]
    cases = {c["id"]: c for c in json.loads((EXP / "cases.json").read_text())["cases"]}
    for cid in cases:
        for arm in ("skill", "plain"):
            sel = [r for r in cells if r.get("case") == cid and r.get("arm") == arm]
            if not sel:
                continue
            prim = [r["primary_pass"] for r in sel if r.get("primary_pass") is not None]
            guard = [r["guardrail_pass"] for r in sel if r.get("guardrail_pass") is not None]
            cost = [r["total_cost_usd"] for r in sel if r.get("total_cost_usd")]
            print(f"{cid} {arm:6} primary {sum(prim)}/{len(sel)}  guardrail {sum(guard)}/{len(sel)}"
                  f"  mean_usd {sum(cost)/len(cost):.2f}" if cost else
                  f"{cid} {arm:6} primary {sum(prim)}/{len(sel)}  guardrail {sum(guard)}/{len(sel)}")
    total = sum(r.get("total_cost_usd") or 0 for r in rows)
    print(f"\ntotal cost: ${total:.2f} over {len(rows)} runs")


if __name__ == "__main__":
    main()
