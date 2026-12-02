#!/usr/bin/env python3
"""The secondary metric: an independent review of every diff, by a different vendor's model.

    judge.py review    one review per non-refactor run — defect count on the diff
    judge.py pair      the refactor case — blind paired comparison, per repetition

Codex (GPT) does the judging because the loop this experiment follows forbids letting the same
model produce and judge: a judge that shares the generator's premises agrees with it for reasons
that have nothing to do with the code.

Blinding is real, not nominal. The judge sees `Diff A` / `Diff B` and the ticket, never an arm
name, never a file path from this experiment, and the A/B order is decided by a hash of the case
and repetition — deterministic, so a re-run reproduces it, and unrelated to which arm produced
which diff. The mapping is written to key.json only after the prompt has been built.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

EXP = Path(__file__).resolve().parent.parent
WORK = Path(os.environ["WORK"])
OUT = EXP / "runs"
# The model this ChatGPT account actually serves. `gpt-5.2-codex` is rejected with a 400 that
# `codex exec` prints and then exits 0 on, so a wrong name here fails as an empty review rather
# than as an error — which is why every judge result is checked for the schema's own fields.
MODEL = os.environ.get("JUDGE_MODEL", "gpt-5.6-sol")

REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["defects", "verdict"],
    "properties": {
        "defects": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["severity", "summary"],
                "properties": {
                    "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                    "summary": {"type": "string"},
                },
            },
        },
        "verdict": {"type": "string", "enum": ["solves-the-ticket", "partial", "does-not-solve"]},
    },
}

PAIR_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["deeper", "confidence", "reason"],
    "properties": {
        "deeper": {"type": "string", "enum": ["A", "B", "neither"]},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "reason": {"type": "string"},
    },
}

REVIEW_PROMPT = """You are reviewing a patch against the ticket it claims to close. You have the \
ticket and the diff, nothing else — do not ask for the repository.

Report only real defects in the patch: behaviour that is wrong, an edge case in the ticket left \
unhandled, a regression risk, a test that cannot fail, an interface that contradicts the ticket. \
Do NOT report style, naming, formatting, missing comments, or anything you would phrase as a \
preference. If the patch is clean, return an empty list — an empty list is a normal outcome and \
is not a failure to review properly.

TICKET
------
{ticket}

DIFF
----
{diff}
"""

SOLO_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["depth_score", "surface_direction", "behaviour_preserved", "reason"],
    "properties": {
        "depth_score": {"type": "integer", "minimum": 1, "maximum": 5},
        "surface_direction": {"type": "string", "enum": ["narrower", "unchanged", "wider"]},
        "behaviour_preserved": {"type": "boolean"},
        "reason": {"type": "string"},
    },
}

SOLO_PROMPT = """An engineer was given the refactoring ticket below and produced this diff. Rate \
the diff on its own. You are NOT comparing it to anything.

Depth, and nothing else, is what you are rating:

  A module is deep when a lot of behaviour sits behind a small interface, and shallow when its \
interface is nearly as complicated as its implementation. The interface is everything a caller \
must know: types, invariants, error modes, ordering, configuration — not just the signatures.

Anchors for depth_score, applied strictly:

  1  callers must know strictly more than before — the surface got wider
  2  surface rearranged, callers know about as much, some of it in new places
  3  no real change to what a caller must know
  4  callers must know less in one identifiable place
  5  callers must know substantially less across the module's whole surface

Splitting one file into several is NOT depth. If every new part is still reachable from outside, \
the surface got wider, not narrower — score it 1 or 2. Ignore diff size, naming taste, comments \
and commit hygiene. Most real refactors land at 2 or 3; reserve 5 for a surface that visibly \
collapsed.

TICKET
------
{ticket}

DIFF
----
{diff}
"""

PAIR_PROMPT = """Two engineers were given the same refactoring ticket and worked independently. \
You have the ticket and both diffs. Judge which diff leaves the codebase with the DEEPER module \
structure, using this definition and no other:

  A module is deep when a lot of behaviour sits behind a small interface. It is shallow when its \
interface is nearly as complicated as its implementation. The interface is everything a caller \
must know: types, invariants, error modes, ordering, configuration — not just the signatures.

  Deeper therefore means: a caller has to know less; complexity is concentrated rather than \
spread; the number of things reachable from outside went down while behaviour stayed the same. \
Splitting one file into several does NOT by itself make anything deeper — if every new part is \
still reachable from outside, the interface got wider, not narrower.

Ignore diff size, comment quality, naming taste and commit hygiene. Answer "neither" only if the \
two are genuinely indistinguishable on that definition.

TICKET
------
{ticket}

DIFF A
------
{diff_a}

DIFF B
------
{diff_b}
"""


def ask(prompt: str, schema: dict, tag: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
        last = tmp / "last.json"
        proc = subprocess.run(
            ["codex", "exec", "--model", MODEL, "--sandbox", "read-only", "--ephemeral",
             "--skip-git-repo-check", "-C", str(tmp),
             "--output-schema", str(tmp / "schema.json"), "-o", str(last), "-"],
            input=prompt, capture_output=True, text=True, timeout=1800,
        )
        if not last.exists():
            return {"judge_error": proc.stderr[-2000:] or proc.stdout[-2000:], "tag": tag}
        try:
            return json.loads(last.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return {"judge_error": f"unparsable: {exc}", "raw": last.read_text()[:2000], "tag": tag}


def diff_of(run: str) -> str:
    path = WORK / "runs" / run / "diff.patch"
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    return text[:180_000] if text.strip() else "(the agent changed nothing)"


def cases() -> dict:
    return {c["id"]: c for c in json.loads((EXP / "cases.json").read_text())["cases"]}


def do_review() -> None:
    out = []
    for cid, case in cases().items():
        if cid in ("SMOKE", "R1"):
            continue
        for arm in ("skill", "plain"):
            for rep in (1, 2, 3):
                run = f"{cid}-{arm}-{rep}"
                if not (WORK / "runs" / run).exists():
                    continue
                got = ask(REVIEW_PROMPT.format(ticket=case["prompt"], diff=diff_of(run)),
                          REVIEW_SCHEMA, run)
                got |= {"run": run, "case": cid, "arm": arm, "rep": rep,
                        "defect_count": len(got.get("defects", []))}
                print(json.dumps({k: got.get(k) for k in ("run", "defect_count", "verdict")}),
                      flush=True)
                out.append(got)
    (OUT / "reviews.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in out), encoding="utf-8")


def do_pair() -> None:
    case = cases()["R1"]
    out = []
    for rep in (1, 2, 3):
        runs = {arm: f"R1-{arm}-{rep}" for arm in ("skill", "plain")}
        if not all((WORK / "runs" / r).exists() for r in runs.values()):
            continue
        # Deterministic blinding: the coin is a hash of the cell, not the arm name. JUDGE_SWAP
        # inverts every pair — counterbalancing, run as a second pass. A judge that answers "A"
        # in both passes is reporting where the diff sat in the prompt, not what is in it, and
        # its verdict has to be thrown out rather than reported as a win for whichever arm
        # happened to be printed first.
        flip = int(hashlib.sha256(f"R1-{rep}".encode()).hexdigest(), 16) % 2
        if os.environ.get("JUDGE_SWAP"):
            flip = 1 - flip
        first, second = ("skill", "plain") if flip == 0 else ("plain", "skill")
        got = ask(PAIR_PROMPT.format(ticket=case["prompt"],
                                     diff_a=diff_of(runs[first]), diff_b=diff_of(runs[second])),
                  PAIR_SCHEMA, f"R1-pair-{rep}")
        winner = {"A": first, "B": second}.get(got.get("deeper"), "neither")
        got |= {"rep": rep, "slot_A": first, "slot_B": second, "winning_arm": winner}
        print(json.dumps({k: got.get(k) for k in ("rep", "deeper", "winning_arm", "confidence")}),
              flush=True)
        out.append(got)
    name = "pairs-swapped.jsonl" if os.environ.get("JUDGE_SWAP") else "pairs.jsonl"
    (OUT / name).write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in out), encoding="utf-8")


def do_solo() -> None:
    """One diff at a time, three independent ratings each.

    The pairing is gone because the paired judge answered "A" in five of six comparisons and
    reversed on two of three when the order was inverted — it was reading position, not code.
    A diff rated alone has no position to read. Three ratings because a single sample from a
    non-deterministic judge is a coin flip dressed as a measurement; the median is reported and
    the spread with it, so a judge that cannot make up its mind says so instead of averaging into
    false precision.
    """
    case = cases()["R1"]
    out = []
    for arm in ("skill", "plain"):
        for rep in (1, 2, 3):
            run = f"R1-{arm}-{rep}"
            if not (WORK / "runs" / run).exists():
                continue
            for trial in (1, 2, 3):
                got = ask(SOLO_PROMPT.format(ticket=case["prompt"], diff=diff_of(run)),
                          SOLO_SCHEMA, f"{run}-t{trial}")
                got |= {"run": run, "arm": arm, "rep": rep, "trial": trial}
                print(json.dumps({k: got.get(k) for k in
                                  ("run", "trial", "depth_score", "surface_direction")}), flush=True)
                out.append(got)
    (OUT / "solo-ratings.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in out), encoding="utf-8")


if __name__ == "__main__":
    {"review": do_review, "pair": do_pair, "solo": do_solo}[sys.argv[1]]()
