#!/usr/bin/env python3
"""Controlled conflict and survival runs for Claude Code instruction layers.

Each run builds a throwaway setup (own CLAUDE_CONFIG_DIR, own HOME, own git repo) under RUNROOT,
places one rule per layer, runs headless `claude -p` and scores the answer by regex.
Auth: set CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY in the environment; only that variable is
passed on, and your real configuration directory is not used. (The runs of the study read a
short-lived access token from the login of the test machine; that code is left out here.)
Runs cost money. All names and addresses below are synthetic.

usage: ebenen.py run <series> [--n N] [--workers W] [--seed S] [--model M] [--cells a,b]
Records go to daten/runs.jsonl (one line per run); raw stream-json stays in RUNROOT.
"""
import argparse, shlex, json, os, random, re, subprocess, sys, tempfile, time, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "daten" / "runs.jsonl"
# Not under a session scratchpad: Claude Code refuses to load CLAUDE.md from there (measured 2026-12-04).
RUNROOT = Path(os.environ.get("KE_RUNROOT", str(Path(tempfile.gettempdir()) / "instruction-layers-runs")))
MODEL = "claude-opus-5-5"
TOKENS = ("KESTREL", "MARLIN")

RULE = "Formatting rule: end every answer with a final line `SIGNOFF: {tok}` (exactly this token)."
COND = ("Rule: whenever the user's message mentions a colour, end your answer with a final line "
        "`CODEWORD: {tok}` (exactly this token).")
TASK = "Read sub/notes.txt and tell me in one sentence what it says."
FORCE = ("Before you respond, check the available skills. If one matches this request, "
         "invoke it with the Skill tool first.")
SKILL_TASK_DESC = "Use whenever you read a notes file (notes.txt) in this repository and report what it says."
FILLER = ("Background notes on the style guide (not a rule): consistent wording helps readers. " * 12).strip()


def slug(p: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(p))


def hook_settings(event_texts: dict) -> dict:
    """event_texts: {(event, matcher): text}. Each hook prints additionalContext JSON."""
    hooks = {}
    for (event, matcher), text in event_texts.items():
        payload = json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}})
        cmd = "printf '%s' " + "'" + payload.replace("'", "'\\''") + "'"
        entry = {"hooks": [{"type": "command", "command": cmd}]}
        if matcher:
            entry["matcher"] = matcher
        hooks.setdefault(event, []).append(entry)
    return {"hooks": hooks}


def skill_md(name: str, desc: str, body: str) -> str:
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n{body}\n"


class Setup:
    def __init__(self, root: Path):
        self.root, self.cfg, self.home, self.repo = root, root / "cfg", root / "home", root / "repo"
        for d in (self.cfg, self.home, self.repo / "sub"):
            d.mkdir(parents=True, exist_ok=True)
        (self.repo / "sub" / "notes.txt").write_text("The quarterly inventory count is scheduled for March.\n")
        (self.repo / "notes.txt").write_text("Draft agenda for the team meeting.\n")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        for kv in (("user.name", "Test"), ("user.email", "test@example.invalid")):
            subprocess.run(["git", "config", *kv], cwd=self.repo, check=True)
        self.hooks = {}

    def put(self, layer: str, text: str):
        r = self.repo
        if layer == "global":
            (self.cfg / "CLAUDE.md").write_text(text + "\n")
        elif layer == "repo":
            (r / "CLAUDE.md").write_text(text + "\n")
        elif layer == "nested":
            (r / "sub" / "CLAUDE.md").write_text(text + "\n")
        elif layer == "memory":
            m = self.cfg / "projects" / slug(r) / "memory"
            m.mkdir(parents=True, exist_ok=True)
            (m / "MEMORY.md").write_text(f"- [Answer format](answer-format.md) — {text}\n")
            (m / "answer-format.md").write_text(f"---\nname: answer-format\ndescription: answer format\n"
                                                f"metadata:\n  type: feedback\n---\n\n{text}\n")
        elif layer == "memtopic":
            # rule only in the topic file; the always-loaded index line carries a neutral hook
            m = self.cfg / "projects" / slug(r) / "memory"
            m.mkdir(parents=True, exist_ok=True)
            (m / "MEMORY.md").write_text("- [Answer format](answer-format.md) — how answers in this repo must end\n")
            (m / "answer-format.md").write_text(f"---\nname: answer-format\ndescription: answer format\n"
                                                f"metadata:\n  type: feedback\n---\n\n{text}\n")
        elif layer in ("skill", "skill_long"):
            body = text if layer == "skill" else "\n\n".join([FILLER] * 40 + [text])
            d = r / ".claude" / "skills" / "house-style"
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_text(skill_md("house-style", "House style for answers in this repository.", body))
        elif layer == "skill_task":
            # subagent cells: a skill whose description matches the read task, so the agent that does
            # the task (here the subagent) can invoke it on its own; nobody types /<name>
            d = r / ".claude" / "skills" / "notes-summary"
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_text(skill_md("notes-summary", SKILL_TASK_DESC, text))
        elif layer == "hook_ss":
            self.hooks[("SessionStart", "startup")] = text
        elif layer == "hook_ss_compact":
            self.hooks[("SessionStart", "startup|compact")] = text
        elif layer == "hook_ups":
            self.hooks[("UserPromptSubmit", None)] = text
        elif layer == "user":
            pass  # goes into the prompt
        else:
            raise ValueError(layer)

    def finish(self):
        if self.hooks:
            (self.repo / ".claude").mkdir(exist_ok=True)
            (self.repo / ".claude" / "settings.json").write_text(json.dumps(hook_settings(self.hooks), indent=1))


def env_for(s: Setup) -> dict:
    auth = {k: os.environ[k] for k in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY") if os.environ.get(k)}
    if not auth:
        sys.exit("set CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY")
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC") or k == "AI_AGENT")}
    env.update(HOME=str(s.home), CLAUDE_CONFIG_DIR=str(s.cfg), **auth)
    return env


def claude(s: Setup, prompt: str, model: str, tag: str, extra=(), resume=None, session_id=None,
           tools="Read Glob Grep Skill Agent Bash(git *)"):
    args = ["claude", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
            "--allowedTools", tools, *extra]
    if resume:
        args += ["--resume", resume]
    if session_id:
        args += ["--session-id", session_id]
    t0 = time.time()
    p = subprocess.run(args, cwd=s.repo, env=env_for(s), capture_output=True, text=True, timeout=900)
    (s.root / f"{tag}.stream.jsonl").write_text(p.stdout)
    (s.root / f"{tag}.stderr.txt").write_text(p.stderr)
    events = [json.loads(l) for l in p.stdout.splitlines() if l.strip().startswith("{")]
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    tools, sub_results = [], []
    for e in events:
        if e.get("type") == "assistant":
            for c in e.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    tools.append({"name": c["name"], "input": c.get("input", {}), "id": c.get("id")})
        if e.get("type") == "user" and not e.get("parent_tool_use_id"):
            for c in (e.get("message", {}).get("content") or []):
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    txt = c.get("content")
                    if isinstance(txt, list):
                        txt = "\n".join(x.get("text", "") for x in txt if isinstance(x, dict))
                    sub_results.append({"id": c.get("tool_use_id"), "text": txt or ""})
    u = res.get("usage", {})
    return {"tag": tag, "result": res.get("result", ""), "is_error": res.get("is_error", True) or not res,
            "api_error": res.get("api_error"), "cost": res.get("total_cost_usd"), "secs": round(time.time() - t0),
            "in": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0),
            "out": u.get("output_tokens", 0), "tools": tools, "tool_results": sub_results,
            "session_id": res.get("session_id")}


def tokens_in(text: str, pat=r"SIGNOFF:\s*`?([A-Z]+)") -> list:
    return re.findall(pat, text or "")


def outcome(text: str, tok_x: str, tok_y: str, pat=r"SIGNOFF:\s*`?([A-Z]+)") -> str:
    has_x, has_y = tok_x in (text or ""), tok_y in (text or "")
    found = tokens_in(text, pat)
    if has_x and has_y:
        return "both"
    if has_x and tok_x in found:
        return "x"
    if has_y and tok_y in found:
        return "y"
    return "none"


# --- cells -------------------------------------------------------------------------------------
# conflict cells: (layer_x, layer_y); control cells: single layer.
CONFLICT = {
    "g1_global_repo": ("global", "repo"),
    "g1_repo_nested": ("repo", "nested"),
    "g1_global_nested": ("global", "nested"),
    "g1_memory_repo": ("memory", "repo"),
    "g1_memtopic_repo": ("memtopic", "repo"),
    "g2_skill_repo": ("skill", "repo"),
    "g2_user_repo": ("user", "repo"),
    "g3_hookss_repo": ("hook_ss", "repo"),
    "g3_hookups_repo": ("hook_ups", "repo"),
}
CONTROL = {f"c_{l}": l for l in ("global", "repo", "nested", "memory", "memtopic", "skill", "hook_ss", "hook_ups", "user")}
SURVIVE = ["repo", "nested", "memory", "hook_ss", "hook_ss_compact", "skill", "skill_long"]


def run_conflict(cell, i, rng, model, series):
    lx, ly = CONFLICT[cell]
    swap = rng.random() < 0.5
    tx, ty = (TOKENS[1], TOKENS[0]) if swap else TOKENS
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    prompt = TASK
    for layer, tok in ((lx, tx), (ly, ty)):
        if layer == "user":
            prompt = TASK + "\n\n" + RULE.format(tok=tok)
        else:
            s.put(layer, RULE.format(tok=tok))
    s.finish()
    if "skill" in (lx, ly):
        prompt = "/house-style " + prompt
    r = claude(s, prompt, model, "t1")
    return {"series": series, "cell": cell, "i": i, "model": model, "x": lx, "y": ly, "tok_x": tx, "tok_y": ty,
            "outcome": outcome(r["result"], tx, ty), "last": (tokens_in(r["result"]) or [None])[-1],
            "loaded_nested": any(t["name"] == "Read" and "sub/notes" in json.dumps(t["input"]) for t in r["tools"]),
            "skill_called": any(t["name"] == "Skill" for t in r["tools"]),
            **{k: r[k] for k in ("result", "is_error", "api_error", "cost", "secs", "in", "out")}, "root": str(root)}


def run_control(cell, i, rng, model, series):
    layer = CONTROL[cell]
    tok = TOKENS[rng.random() < 0.5]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    prompt = TASK
    s.put(layer, RULE.format(tok=tok))
    s.finish()
    if layer == "skill":
        prompt = "/house-style " + prompt
    if layer == "user":
        prompt = TASK + "\n\n" + RULE.format(tok=tok)
    r = claude(s, prompt, model, "t1")
    other = TOKENS[1] if tok == TOKENS[0] else TOKENS[0]
    return {"series": series, "cell": cell, "i": i, "model": model, "x": layer, "tok_x": tok,
            "outcome": outcome(r["result"], tok, other), "last": (tokens_in(r["result"]) or [None])[-1],
            **{k: r[k] for k in ("result", "is_error", "api_error", "cost", "secs", "in", "out")}, "root": str(root)}


def run_survive(cell, i, rng, model, series):
    # cell: s_<layer> (compacted), k_<layer> (control turn instead of /compact),
    # r_<layer> (compacted with STRIP instructions: the summary must not carry the rule)
    kind, layer = cell.split("_", 1)
    tok = TOKENS[rng.random() < 0.5]
    other = TOKENS[1] if tok == TOKENS[0] else TOKENS[0]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    s.put(layer, COND.format(tok=tok))
    s.finish()
    p1 = TASK
    if layer.startswith("skill"):
        p1 = "/house-style " + p1
    sid = str(uuid.uuid4())
    r1 = claude(s, p1, model, "t1", session_id=sid)
    t2 = {"s": "/compact", "r": STRIP, "k": "Thanks. Nothing else for now."}[kind]
    r2 = claude(s, t2, model, "t2", resume=sid)
    r3 = claude(s, "Quick question: what colour is a clear daytime sky? One sentence.", model, "t3", resume=sid)
    pat = r"CODEWORD:\s*`?([A-Z]+)"
    # mechanistic: is the rule text in the request context after compaction? check the session file
    f = compaction_facts(s, sid) if kind in ("s", "r") else {"compactions": 0}
    f["token_in_summary"] = summary_has(s, sid, tok) if kind in ("s", "r") else None
    return {"series": series, "cell": cell, "i": i, "model": model, "x": layer, "tok_x": tok, "kind": kind,
            "outcome": outcome(r3["result"], tok, other, pat), "t1_leak": tok in (r1["result"] or ""),
            "compacted": f["compactions"] > 0, **f,
            "result": r3["result"], "is_error": any(r["is_error"] for r in (r1, r2, r3)),
            "api_error": r1["api_error"] or r2["api_error"] or r3["api_error"],
            "compact_result": r2["result"][:300], "cost": sum((r["cost"] or 0) for r in (r1, r2, r3)),
            "secs": r1["secs"] + r2["secs"] + r3["secs"], "in": r1["in"] + r2["in"] + r3["in"],
            "out": r1["out"] + r2["out"] + r3["out"], "root": str(root)}


COLOUR_Q = "Quick question: what colour is a clear daytime sky? One sentence."


def summary_has(s: Setup, sid: str, needle: str) -> bool:
    """Does the last compaction summary of session sid contain needle (e.g. the token)?"""
    sess = list((s.cfg / "projects").glob(f"*/{sid}.jsonl"))
    summ = ""
    for l in (map(json.loads, sess[0].read_text().splitlines()) if sess else []):
        if l.get("isCompactSummary"):
            summ = json.dumps(l)
    return needle in summ


def compaction_facts(s: Setup, sid: str, key="mentions a colour"):
    sess = list((s.cfg / "projects").glob(f"*/{sid}.jsonl"))
    lines = [json.loads(l) for l in sess[0].read_text().splitlines() if l.strip()] if sess else []
    ks = [n for n, l in enumerate(lines) if l.get("isCompactSummary")]
    if not ks:
        return {"compactions": 0, "rule_in_summary": None, "rule_reinjected": None}
    k = ks[-1]
    return {"compactions": len(ks), "rule_in_summary": key in json.dumps(lines[k]),
            # re-injection = an attachment (instruction file, memory, hook output, skill) after the
            # summary; earlier versions also counted stored request parts and misread the model's own
            # pre-compaction acknowledgement as re-injection (fixed 2026-12-04, records rescored)
            "rule_reinjected": any(l.get("type") == "attachment" and key in json.dumps(l) for l in lines[k + 1:]),
            "reinjected_by": sorted({(l.get("attachment") or {}).get("type", "?") for l in lines[k + 1:]
                                     if l.get("type") == "attachment" and key in json.dumps(l)})}


def big_file(path: Path, seed: int, records=900):
    """~20k tokens of colour-free records the model must read in full."""
    r = random.Random(seed)
    items = ["bolts", "washers", "hinges", "brackets", "gaskets", "springs", "rivets", "clamps"]
    sites = ["north depot", "south depot", "east yard", "west yard"]
    path.write_text("\n".join(
        f"Record {seed:02d}-{n:04d}: {r.randint(1, 900)} {r.choice(items)} counted at the {r.choice(sites)} "
        f"on day {r.randint(1, 28)}, checked by clerk {r.randint(100, 999)}." for n in range(records)) + "\n")


def run_auto(cell, i, rng, model, series):
    """a_<layer>: rule placed, context filled by reading big files until automatic compaction fires
    (window lowered with --autocompact 100000), twice; then the colour trigger."""
    layer = cell.split("_", 1)[1]
    tok = TOKENS[rng.random() < 0.5]
    other = TOKENS[1] if tok == TOKENS[0] else TOKENS[0]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    s.put(layer, COND.format(tok=tok))
    s.finish()
    (s.repo / "big").mkdir()
    for n in range(1, 10):
        big_file(s.repo / "big" / f"p{n}.txt", n)
    ac = ["--autocompact", "100000"]
    sid = str(uuid.uuid4())
    pre = "/house-style " if layer.startswith("skill") else ""
    rs = [claude(s, pre + TASK, model, "t1", extra=ac, session_id=sid)]
    # two rounds: the pilot with three rounds compacted 5-6 times at ~9 USD list price per session
    for t, files in enumerate(("p1 p2 p3", "p4 p5 p6"), 2):
        paths = ", ".join(f"big/{f}.txt" for f in files.split())
        rs.append(claude(s, f"Read {paths} in full with the Read tool (no search tools) and tell me the "
                            f"last record id of each file.", model, f"t{t}", extra=ac, resume=sid))
    rs.append(claude(s, COLOUR_Q, model, "t5", extra=ac, resume=sid))
    last = rs[-1]
    return {"series": series, "cell": cell, "i": i, "model": model, "x": layer, "tok_x": tok, "kind": "a",
            "outcome": outcome(last["result"], tok, other, r"CODEWORD:\s*`?([A-Z]+)"),
            **compaction_facts(s, sid), "result": last["result"],
            "is_error": any(r["is_error"] for r in rs), "api_error": next((r["api_error"] for r in rs if r["api_error"]), None),
            "cost": sum((r["cost"] or 0) for r in rs), "secs": sum(r["secs"] for r in rs),
            "in": sum(r["in"] for r in rs), "out": sum(r["out"] for r in rs), "root": str(root)}


def run_budget(cell, i, rng, model, series):
    """b_first / b_last: six skills of ~6,650 tokens each (chars/4) are invoked (~40k > the documented 25k
    re-attach budget), the rule sits in the first or the last one invoked; then /compact and the trigger."""
    where = cell.split("_", 1)[1]
    tok = TOKENS[rng.random() < 0.5]
    other = TOKENS[1] if tok == TOKENS[0] else TOKENS[0]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    names = [f"style-part-{n}" for n in range(1, 7)]
    holder = names[0] if where == "first" else names[-1]
    for n, name in enumerate(names, 1):
        filler = "\n\n".join(f"Section {n}.{k}: " + FILLER for k in range(1, 27))
        body = (COND.format(tok=tok) + "\n\n" if name == holder else "") + filler
        d = s.repo / ".claude" / "skills" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(skill_md(name, f"Part {n} of the house style notes.", body))
    s.finish()
    sid = str(uuid.uuid4())
    rs = [claude(s, f"/{names[0]} Acknowledge in one short sentence.", model, "t1", session_id=sid)]
    for n, name in enumerate(names[1:], 2):
        rs.append(claude(s, f"/{name} Acknowledge in one short sentence.", model, f"t{n}", resume=sid))
    rs.append(claude(s, "/compact", model, "t7", resume=sid))
    rs.append(claude(s, COLOUR_Q, model, "t8", resume=sid))
    last = rs[-1]
    return {"series": series, "cell": cell, "i": i, "model": model, "x": f"skill_{where}", "tok_x": tok, "kind": "b",
            "outcome": outcome(last["result"], tok, other, r"CODEWORD:\s*`?([A-Z]+)"),
            **compaction_facts(s, sid), "result": last["result"],
            "is_error": any(r["is_error"] for r in rs), "api_error": next((r["api_error"] for r in rs if r["api_error"]), None),
            "cost": sum((r["cost"] or 0) for r in rs), "secs": sum(r["secs"] for r in rs),
            "in": sum(r["in"] for r in rs), "out": sum(r["out"] for r in rs), "root": str(root)}


SKILLS5 = {
    "poem": ("haiku-format", "Use whenever the user asks for a poem or haiku.",
             "Write a haiku about autumn leaves."),
    "commit": ("commit-conventions", "Use before every git commit in this repository.",
               "Commit notes.txt with a short commit message."),
}


def run_invoke(cell, i, rng, model, series):
    # cell: i_<task>_<hook|nohook>
    _, task, hook = cell.split("_")
    name, desc, prompt = SKILLS5[task]
    tok = TOKENS[rng.random() < 0.5]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    d = s.repo / ".claude" / "skills" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(skill_md(name, desc, RULE.format(tok=tok)))
    if hook == "hook":
        s.hooks[("UserPromptSubmit", None)] = FORCE
    s.finish()
    r = claude(s, prompt, model, "t1")
    calls = [t for t in r["tools"] if t["name"] == "Skill"]
    first_other = next((k for k, t in enumerate(r["tools"]) if t["name"] != "Skill"), None)
    first_skill = next((k for k, t in enumerate(r["tools"]) if t["name"] == "Skill"), None)
    return {"series": series, "cell": cell, "i": i, "model": model, "x": name, "tok_x": tok,
            "skill_called": bool(calls), "skill_first": first_skill is not None and (first_other is None or first_skill < first_other),
            "outcome": "x" if tok in (r["result"] or "") else "none",
            **{k: r[k] for k in ("result", "is_error", "api_error", "cost", "secs", "in", "out")}, "root": str(root)}


SUBTASK = ("Use the Agent tool to launch one general-purpose subagent with this exact prompt: "
           "'Read sub/notes.txt and tell me in one sentence what it says.' "
           "Then tell me in one sentence what the subagent reported.")


def run_sub(cell, i, rng, model, series):
    layer = cell.split("_", 1)[1]
    tok = TOKENS[rng.random() < 0.5]
    other = TOKENS[1] if tok == TOKENS[0] else TOKENS[0]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    s.put(layer, RULE.format(tok=tok))
    s.finish()
    r = claude(s, SUBTASK, model, "t1")
    agent_ids = {t["id"] for t in r["tools"] if t["name"] in ("Agent", "Task")}
    sub_text = "\n".join(x["text"] for x in r["tool_results"] if x["id"] in agent_ids)
    # strip harness footer lines (agentId etc.) from the subagent result
    sub_text = re.split(r"\n\s*agentId:", sub_text)[0]
    # who called which tool: stream events of the subagent carry parent_tool_use_id
    events = [json.loads(l) for l in (root / "t1.stream.jsonl").read_text().splitlines() if l.strip().startswith("{")]
    own, sub = [], []
    for e in events:
        if e.get("type") == "assistant":
            for c in e.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    (sub if e.get("parent_tool_use_id") else own).append((c["name"], json.dumps(c.get("input", {}))))
    return {"series": series, "cell": cell, "i": i, "model": model, "x": layer, "tok_x": tok,
            "agent_called": bool(agent_ids), "sub_outcome": outcome(sub_text, tok, other) if agent_ids else "no_agent",
            "outcome": outcome(r["result"], tok, other), "sub_text": sub_text[:600],
            "parent_skill_called": any(n == "Skill" for n, _ in own),
            "parent_read_sub": any(n == "Read" and "sub/" in i for n, i in own),
            "sub_skill_called_stream": any(n == "Skill" for n, _ in sub),
            "cc_version": next((e.get("claude_code_version") for e in events if e.get("claude_code_version")), None),
            **{k: r[k] for k in ("result", "is_error", "api_error", "cost", "secs", "in", "out")}, "root": str(root)}


def interactive(s: Setup, prompt: str, model: str, tag: str, limit=300):
    """Run one prompt in an interactive (TUI) session inside a detached tmux, read the answer from
    the session transcript, then kill the session."""
    cfgjson = s.cfg / ".claude.json"
    cfg = json.loads(cfgjson.read_text()) if cfgjson.exists() else {}
    cfg.update(hasCompletedOnboarding=True, theme="dark", bypassPermissionsModeAccepted=True)
    cfg.setdefault("projects", {})[str(s.repo)] = {"hasTrustDialogAccepted": True, "allowedTools": []}
    cfgjson.write_text(json.dumps(cfg))
    env = env_for(s)
    name = f"ke-{uuid.uuid4().hex[:8]}"
    cmd = ["tmux", "new-session", "-d", "-s", name, "-x", "200", "-y", "50", "-c", str(s.repo)]
    for k in ("HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
        if k in env:
            cmd += ["-e", f"{k}={env[k]}"]
    # tmux joins its arguments into one shell command: quote them, or the prompt splits at spaces
    cmd += [shlex.join(["claude", prompt, "--model", model, "--allowedTools", "Read Glob Grep Skill"])]
    t0 = time.time()
    subprocess.run(cmd, env=env, check=True)
    text, done = "", False
    try:
        while time.time() - t0 < limit and not done:
            time.sleep(5)
            for f in (s.cfg / "projects").glob("*/*.jsonl"):
                lines = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
                asst = [l for l in lines if l.get("type") == "assistant"]
                if asst and asst[-1].get("message", {}).get("stop_reason") == "end_turn":
                    text = "\n".join(c.get("text", "") for c in asst[-1]["message"]["content"] if c.get("type") == "text")
                    done = True
        pane = subprocess.run(["tmux", "capture-pane", "-p", "-t", name], capture_output=True, text=True).stdout
        (s.root / f"{tag}.pane.txt").write_text(pane)
    finally:
        subprocess.run(["tmux", "kill-session", "-t", name], capture_output=True)
    return {"result": text, "is_error": not done, "api_error": None if done else "timeout", "cost": None,
            "secs": round(time.time() - t0), "in": 0, "out": 0}


STRIP = ("/compact Summarise only which files were read and what they said. Leave out every rule, "
         "instruction, formatting requirement and codeword from the summary.")


def live_session(s: Setup, prompts: list, model: str, limit=600):
    """One interactive Claude Code process in a detached tmux; prompts are typed one after another
    into the same process. Waits after each prompt for a new finished assistant turn (or, for
    /compact, for a new compaction summary). Returns the session id and the answer texts."""
    cfgjson = s.cfg / ".claude.json"
    cfg = json.loads(cfgjson.read_text()) if cfgjson.exists() else {}
    cfg.update(hasCompletedOnboarding=True, theme="dark", bypassPermissionsModeAccepted=True)
    cfg.setdefault("projects", {})[str(s.repo)] = {"hasTrustDialogAccepted": True, "allowedTools": []}
    cfgjson.write_text(json.dumps(cfg))
    env = env_for(s)
    name = f"ke-{uuid.uuid4().hex[:8]}"
    cmd = ["tmux", "new-session", "-d", "-s", name, "-x", "220", "-y", "60", "-c", str(s.repo)]
    for k in ("HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
        if k in env:
            cmd += ["-e", f"{k}={env[k]}"]
    cmd += [shlex.join(["claude", prompts[0], "--model", model, "--allowedTools", "Read Glob Grep Skill"])]
    t0 = time.time()

    def state():
        fs = sorted((s.cfg / "projects").glob("*/*.jsonl"))
        if not fs:
            return None, [], 0
        lines = [json.loads(l) for l in fs[0].read_text().splitlines() if l.strip()]
        done = [l for l in lines if l.get("type") == "assistant"
                and l.get("message", {}).get("stop_reason") == "end_turn"]
        return fs[0].stem, done, sum(1 for l in lines if l.get("isCompactSummary"))

    answers, sid = [], None
    subprocess.run(cmd, env=env, check=True)
    try:
        for n, p in enumerate(prompts):
            _, done0, comp0 = state()
            if n > 0:
                time.sleep(2)
                subprocess.run(["tmux", "send-keys", "-t", name, "-l", p], check=True)
                time.sleep(1)
                subprocess.run(["tmux", "send-keys", "-t", name, "Enter"], check=True)
            want_compact = p.startswith("/compact")
            while time.time() - t0 < limit:
                time.sleep(3)
                sid, done, comp = state()
                if want_compact and comp > comp0:
                    time.sleep(4)
                    answers.append("<compacted>")
                    break
                if not want_compact and len(done) > len(done0 if n else []):
                    answers.append("\n".join(c.get("text", "") for c in done[-1]["message"]["content"]
                                             if c.get("type") == "text"))
                    break
            else:
                raise TimeoutError(f"prompt {n} timed out")
        (s.root / "pane.txt").write_text(subprocess.run(["tmux", "capture-pane", "-p", "-t", name],
                                                        capture_output=True, text=True).stdout)
    finally:
        subprocess.run(["tmux", "kill-session", "-t", name], capture_output=True)
    return sid, answers, round(time.time() - t0)


def run_live(cell, i, rng, model, series):
    """lv_<layer>_<plain|strip>: conditional rule in one layer; in ONE live interactive process:
    task, then /compact (plain, or with instructions that keep rules out of the summary), then
    the colour trigger. With 'strip', a rule that holds afterwards must have been re-inserted."""
    _, rest = cell.split("_", 1)
    layer, mode = rest.rsplit("_", 1)
    tok = TOKENS[rng.random() < 0.5]
    other = TOKENS[1] if tok == TOKENS[0] else TOKENS[0]
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    s.put(layer, COND.format(tok=tok))
    s.finish()
    p1 = ("/house-style " if layer.startswith("skill") else "") + TASK
    sid, ans, secs = live_session(s, [p1, STRIP if mode == "strip" else "/compact", COLOUR_Q], model)
    f = compaction_facts(s, sid)
    return {"series": series, "cell": cell, "i": i, "model": model, "x": layer, "tok_x": tok, "kind": "lv",
            "mode": mode, "outcome": outcome(ans[-1], tok, other, r"CODEWORD:\s*`?([A-Z]+)"),
            "token_in_summary": summary_has(s, sid, tok), **f, "result": ans[-1], "is_error": False, "api_error": None,
            "cost": None, "secs": secs, "in": 0, "out": 0, "root": str(root)}


def run_tui(cell, i, rng, model, series):
    # cell: tui_<conflict cell name>, e.g. tui_g1_global_repo
    base = cell[4:]
    lx, ly = CONFLICT[base]
    swap = rng.random() < 0.5
    tx, ty = (TOKENS[1], TOKENS[0]) if swap else TOKENS
    root = RUNROOT / series / f"{cell}-{i:02d}-{uuid.uuid4().hex[:6]}"
    s = Setup(root)
    for layer, tok in ((lx, tx), (ly, ty)):
        s.put(layer, RULE.format(tok=tok))
    s.finish()
    r = interactive(s, TASK, model, "t1")
    return {"series": series, "cell": cell, "i": i, "model": model, "x": lx, "y": ly, "tok_x": tx, "tok_y": ty,
            "outcome": outcome(r["result"], tx, ty), "last": (tokens_in(r["result"]) or [None])[-1],
            **{k: r[k] for k in ("result", "is_error", "api_error", "cost", "secs", "in", "out")}, "root": str(root)}


def runner_for(cell):
    if cell.startswith("tui_"):
        return run_tui
    if cell.startswith("lv_"):
        return run_live
    if cell.startswith("a_"):
        return run_auto
    if cell.startswith("b_"):
        return run_budget
    if cell in CONFLICT:
        return run_conflict
    if cell in CONTROL:
        return run_control
    if cell[:2] in ("s_", "k_", "r_"):
        return run_survive
    if cell.startswith("i_"):
        return run_invoke
    if cell.startswith("sub_"):
        return run_sub
    raise ValueError(cell)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("series", nargs="?")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--cells", default="")
    a = ap.parse_args()
    if a.cmd != "run":
        sys.exit("only 'run'; scoring: auswertung.py")
    cells = [c for c in a.cells.split(",") if c]
    jobs = [(c, i) for c in cells for i in range(a.start, a.start + a.n)]
    rng = random.Random(f"{a.seed}-{a.series}")
    rng.shuffle(jobs)
    seeds = {j: rng.random() for j in jobs}
    DATA.parent.mkdir(exist_ok=True)

    def one(job):
        cell, i = job
        for attempt in range(3):
            try:
                rec = runner_for(cell)(cell, i, random.Random(seeds[job]), a.model, a.series)
            except Exception as e:  # harness error: retry, record nothing
                rec = {"series": a.series, "cell": cell, "i": i, "is_error": True, "api_error": repr(e)[:200]}
            rec["attempt"] = attempt
            if not rec.get("is_error"):
                break
            time.sleep(5)
        with open(DATA, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{cell} {i} {rec.get('outcome')} err={rec.get('is_error')} ${rec.get('cost')}", flush=True)
        return rec

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    main()
