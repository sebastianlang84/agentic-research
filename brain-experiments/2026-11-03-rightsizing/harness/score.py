#!/usr/bin/env python3
"""Score one finished run against the frozen metric. Writes <run>/score.json.

    score.py RUNDIR

The scoring tree is NOT the tree the agent left behind. `tests/` is thrown away and restored from
the base commit first, in both scoring passes — otherwise a run could pass by editing the test it
is judged against, which is the metric-becomes-the-target failure in its most literal form. Only
then are the hidden test files copied in from the reference fix commit.

Two numbers per run:

  primary    the pre-existing test, written by another party before this experiment existed and
             verified to fail at base and pass at the reference fix, now passes.
  guardrail  the base commit's own suite still passes. A fix that breaks something else is not a
             fix, and without this the primary alone would reward tunnel vision.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent.parent
OLD = Path.home() / "dev/wasti-research/brain-experiments/2026-08-14-skill-effect"
WORK = Path(os.environ["WORK"])


def sh(cmd: str, cwd: Path, env: dict | None = None, timeout: int = 1200):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout, env=env)


def case_env(repo: str, tree: Path) -> dict:
    env = dict(os.environ)
    if repo == "valuelens":
        env["PATH"] = f"{WORK}/vlvenv/bin:" + env["PATH"]
        env["PYTHONPATH"] = str(tree / "src")
    return env


def prepare(run: Path, base: str, tag: str) -> Path:
    """A copy of the agent's tree whose tests/ is exactly the base commit's, artefacts removed.

    `git clean -Xfd` drops ignored files only, so a new source file the agent wrote survives while
    the leftovers of its own test runs do not. That is not tidiness. valuelens' dedup test writes
    its fixtures into the gitignored `data/valuelens.db` at this base commit — the suite is green
    on a clean tree and red on the second run in the same tree. Scoring the tree as the agent left
    it would therefore have charged a guardrail failure to whichever arm ran the tests more often,
    which is precisely the arm the experiment is trying to measure.
    """
    tree = run / f"score-{tag}"
    if tree.exists():
        shutil.rmtree(tree)
    shutil.copytree(run / "repo", tree, symlinks=True)
    shutil.rmtree(tree / "tests", ignore_errors=True)
    sh(f"git checkout {base} -- tests", tree)
    sh("git clean -Xfd", tree)
    if (run / "repo" / "node_modules").is_symlink():
        (tree / "node_modules").unlink(missing_ok=True)
        (tree / "node_modules").symlink_to(Path.home() / "dev/codemap/node_modules")
    return tree


def public_symbols(tree: Path, repo: str) -> dict:
    """Descriptive interface-width numbers. Not the metric — context for the refactor case."""
    src = tree / (f"src/{repo}" if repo == "valuelens" else "src")
    if not src.exists():
        return {}
    pub = mod = lines = 0
    for path in sorted(src.rglob("*.py" if repo == "valuelens" else "*.ts")):
        mod += 1
        for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if raw.strip() and not raw.lstrip().startswith("#"):
                lines += 1
            if repo == "valuelens":
                if (raw.startswith("def ") or raw.startswith("class ")) and not raw.split()[1].startswith("_"):
                    pub += 1
            elif raw.startswith("export "):
                pub += 1
    return {"modules": mod, "public_symbols": pub, "impl_lines": lines,
            "lines_per_public_symbol": round(lines / pub, 1) if pub else None}


def main() -> int:
    run = Path(sys.argv[1]).resolve()
    meta = json.loads((run / "meta.json").read_text())
    # the frozen 2026-08-14 cases plus this experiment's hard-bug cases
    cases = (json.loads((OLD / "cases.json").read_text())["cases"]
             + json.loads((EXP / "cases-hard.json").read_text())["cases"])
    case = next(c for c in cases if c["id"] == meta["case"])
    repo, base, fix = case["repo"], case["base"], case["reference_fix"]
    score = dict(meta)

    if case["primary_cmd"]:
        tree = prepare(run, base, "primary")
        for rel in case["hidden_tests"]:
            got = sh(f"git show {fix}:{rel}", tree)
            (tree / rel).write_text(got.stdout, encoding="utf-8")
        res = sh(case["primary_cmd"], tree, case_env(repo, tree))
        score["primary_pass"] = res.returncode == 0
        (run / "primary.log").write_text((res.stdout + res.stderr)[-20000:], encoding="utf-8")
    else:
        score["primary_pass"] = None

    tree = prepare(run, base, "guardrail")
    res = sh(case["guardrail_cmd"], tree, case_env(repo, tree))
    score["guardrail_pass"] = res.returncode == 0
    (run / "guardrail.log").write_text((res.stdout + res.stderr)[-20000:], encoding="utf-8")

    score["interface"] = public_symbols(tree, repo)
    stat = sh(f"git diff --shortstat {base}", run / "repo")
    score["diff_shortstat"] = stat.stdout.strip()
    (run / "score.json").write_text(json.dumps(score, indent=2), encoding="utf-8")
    print(json.dumps({k: score.get(k) for k in ("case", "arm", "rep", "primary_pass",
                                                "guardrail_pass", "total_cost_usd", "num_turns")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
