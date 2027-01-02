#!/usr/bin/env python3
"""Per-run checks from the stored session records and streams under RUNROOT (review rounds 1-2).

Writes
- daten/subagent_kontext.jsonl: per subagent run, whether the parent's Agent call contained a
  codeword or the word SIGNOFF, the subagent's first-context attachment types, its tool inputs.
- daten/nach_kompaktierung.jsonl: per live (lv_) and resumed-stripped (r_) run, the attachments
  before and after the last compaction summary (type, length, whether they hold the rule), the
  tools called after the summary, whether the final answer carries the codeword.
- daten/memtopic_konflikt.jsonl: per memory-topic-file conflict run, whether the agent read the
  topic file.
usage: nachpruefung.py   (needs daten/runs.jsonl and the raw run directories written by ebenen.py;
those of the study no longer exist)
"""
import json, sys
from pathlib import Path

from ebenen import RUNROOT

DATA = Path(__file__).resolve().parent / "daten"
KEY = "mentions a colour"
if not RUNROOT.is_dir() or not (DATA / "runs.jsonl").exists():
    sys.exit("no run directories or records found; nothing written")
# only scored runs (error-free, last attempt per cell and index); retried attempts stay on disk
_scored = {}
for _l in (DATA / "runs.jsonl").read_text().splitlines():
    _r = json.loads(_l)
    if not _r.get("is_error"):
        _scored[(_r["series"], _r["cell"], _r["i"], _r.get("model"))] = _r["root"]
SCORED = set(_scored.values())


def jl(p):
    out = []
    for line in Path(p).read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def tool_uses(recs):
    for r in recs:
        if r.get("type") == "assistant":
            for c in r["message"].get("content", []):
                if c.get("type") == "tool_use":
                    yield c


def main_session(d):
    fs = sorted((d / "cfg" / "projects").glob("*/*.jsonl"))
    return fs[0] if fs else None


def subagents(series=("main", "live", "subx"), scored_only=True):
    # subx: global file, subdirectory file and task-matching skill, added after the main series
    rows = []
    for d in sorted(x for se in series for x in (RUNROOT / se).glob("sub_*")):
        if scored_only and str(d) not in SCORED:
            continue
        inp = "".join(json.dumps(c["input"]) for c in tool_uses(jl(d / "t1.stream.jsonl"))
                      if c["name"] in ("Agent", "Task"))
        subs = sorted(d.glob("**/subagents/*.jsonl"))
        types, tools, later, rule_att, sub_skill = [], [], [], [], False
        for s in subs:
            recs = jl(s)
            first = next((n for n, r in enumerate(recs) if r.get("type") == "assistant"), len(recs))
            for n, r in enumerate(recs):
                if r.get("type") == "attachment":
                    a = r.get("attachment") or {}
                    (types if n < first else later).append(a.get("type"))
                    if "SIGNOFF" in json.dumps(a):
                        rule_att.append(a.get("type"))
            tools += [json.dumps(c["input"])[-60:] for c in tool_uses(recs)]
            sub_skill |= any(c["name"] == "Skill" for c in tool_uses(recs))
        main = main_session(d)
        parent = list(tool_uses(jl(main))) if main else []
        rows.append({"run": f"{d.parent.name}/{d.name}", "cell": d.name.split("-")[0],
                     "agent_input_has_codeword": any(t in inp for t in ("KESTREL", "MARLIN")),
                     "agent_input_has_SIGNOFF": "SIGNOFF" in inp, "subagent_files": len(subs),
                     # subx: did the parent point the subagent at a skill (name or the word "skill")?
                     "agent_input_names_skill": "notes-summary" in inp or "skill" in inp.lower(),
                     "first_context_attachments": types, "subagent_tool_inputs": tools,
                     # added with the subx cells: later attachments (e.g. a subdirectory file loaded on
                     # read), which attachment types carried the rule, and who invoked a skill
                     "later_attachments": later, "rule_carried_by": rule_att,
                     "subagent_skill_called": sub_skill,
                     "parent_skill_called": any(c["name"] == "Skill" for c in parent)})
    return rows


def compaction_runs():
    rows = []
    for d in sorted(list((RUNROOT / "live").glob("lv_*")) + list((RUNROOT / "resume").glob("r_*"))):
        f = main_session(d)
        if not f or str(d) not in SCORED:
            continue
        recs = jl(f)
        ks = [i for i, r in enumerate(recs) if r.get("isCompactSummary")]
        if not ks:
            continue
        k = ks[-1]

        def atts(rs):
            return [{"type": (r.get("attachment") or {}).get("type"),
                     "len": len(json.dumps(r.get("attachment"))),
                     "has_rule": KEY in json.dumps(r.get("attachment")),
                     "truncated": "truncated for compaction" in json.dumps(r.get("attachment"))}
                    for r in rs if r.get("type") == "attachment"]
        before = [a for a in atts(recs[:k]) if a["has_rule"]]
        last = [r for r in recs if r.get("type") == "assistant"][-1]
        txt = " ".join(c.get("text", "") for c in last["message"]["content"] if c.get("type") == "text")
        rows.append({"run": f"{d.parent.name}/{d.name}", "cell": d.name.split("-")[0],
                     "rule_attachments_before_summary": before,
                     "attachments_after_summary": [a for a in atts(recs[k + 1:])
                                                   if a["has_rule"] or a["truncated"] or a["type"] in
                                                   ("invoked_skills", "file", "nested_memory", "instructions",
                                                    "hook_additional_context")],
                     "tools_after_summary": [c["name"] + " " + json.dumps(c["input"])[-60:]
                                             for c in tool_uses(recs[k:])],
                     "answer_has_codeword": "CODEWORD" in txt})
    return rows


def memtopic_conflict():
    rows = []
    for d in sorted((RUNROOT / "live").glob("g1_memtopic_repo-*")):
        if str(d) not in SCORED:
            continue
        streams = sorted(d.glob("*.stream.jsonl"))
        read = any("answer-format" in json.dumps(c["input"]) for s in streams for c in tool_uses(jl(s)))
        rec = next(json.loads(l) for l in (DATA / "runs.jsonl").read_text().splitlines()
                   if json.loads(l)["root"] == str(d))
        rows.append({"run": f"live/{d.name}", "topic_file_read": read, "outcome": rec["outcome"]})
    return rows


if len(sys.argv) > 1:  # pilot check: nachpruefung.py <series> -> print rows of that series, unscored too
    for r in subagents((sys.argv[1],), scored_only=False):
        print(json.dumps(r))
    sys.exit()
for name, rows in (("subagent_kontext", subagents()), ("nach_kompaktierung", compaction_runs()),
                   ("memtopic_konflikt", memtopic_conflict())):
    (DATA / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(name, len(rows))
