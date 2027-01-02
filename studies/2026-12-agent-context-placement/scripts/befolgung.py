#!/usr/bin/env python3
"""Mine Claude Code session transcripts on this machine for two measurements.

1. Start cost: tokens of the first model request (input + cache read + cache write) and the
   bytes each SessionStart hook injected, per main session.
2. Compliance per placement: for observable trigger events (a tool call that shows the task a
   skill covers), was that skill loaded (Skill tool, SKILL.md read, or slash command) in an earlier
   message than the event? A load in the same assistant message as the trigger does not count.
3. Requested tasks, detected from the session's first user text only (independent of any skill's
   scripts; at most 3,000 characters, since longer first texts are machine prompts): was the
   covering skill loaded at any time in the session?

--until drops every record after that time and every session that started after it, so a rerun
reproduces a frozen snapshot.

Usage: python3 befolgung.py [--since 2026-11-01] [--until 2026-12-03T01:35:54+01:00] > daten/befolgung.json
Reads ~/.claude/projects/*/*.jsonl (main sessions only, no subagent files). Writes JSON to stdout.
"""
import argparse, glob, json, os, re, statistics, sys
from datetime import datetime, timezone

# trigger: (kind, regex on tool input) -> skill expected; placement of the pointer to the skill
CASES = [
    # name, skill, placement, tool, regex on serialized input
    ("git commit", "git-workflow", "global AGENTS.md names skill (A2)", "Bash", r"\bgit\s+(-C\s+\S+\s+)?commit\b"),
    ("kb add/claim", "using-kb", "global AGENTS.md names skill (A6) + kb hook text", "Bash", r"\bkb\s+(add|claim)\b"),
    ("headless review claude -p", "using-harnesses", "global AGENTS.md names skill (M3)", "Bash", r"claude\s+-p\b|harness_call|claude_call\.py"),
    ("peer debate run", "peer-debate", "global AGENTS.md names skill (M4)", "Bash", r"debate\.py\s+(start|round|new)"),
    ("paper build", "writing-papers", "repo AGENTS.md names skill", "Bash", r"build_paper\.py"),
    ("compose file write", "write-docker-compose", "description only", "WriteEdit", r"(docker-)?compose[^/\"]*\.ya?ml"),
    ("Dockerfile write", "write-dockerfile", "description only", "WriteEdit", r"Dockerfile"),
    ("promptfoo run", "evaluating-with-promptfoo", "description only", "Bash", r"\bpromptfoo\s+eval\b"),
    ("AGENTS.md write", "context-engineering", "description only (W25 names it for fixes)", "WriteEdit", r"(AGENTS|CLAUDE)\.md$"),
    ("SKILL.md write", "skill-creator", "description only (W25 names it for fixes)", "WriteEdit", r"SKILL\.md"),
]


# requested task: regex on the session's first user text (system reminders removed) -> skill
REQUESTS = [
    ("review requested", "using-harnesses", r"gegenles|gegenprüf|second opinion|zweite meinung|adversarial review|(lass|let)\b.{0,40}\bfable\b|\bfable\b.{0,40}(review|prüf|schau|lesen)"),
    ("debate requested", "peer-debate", r"peer.?debate|debattier|ausdiskutier|(zwei|two) (modelle|models).{0,60}(einig|agree|diskut|argue|streit)"),
    ("Dockerfile requested", "write-dockerfile", r"dockerfile"),
    ("compose requested", "write-docker-compose", r"docker.?compose|compose.?(file|datei)"),
    ("skill writing requested", "skill-creator", r"(neue[nsm]?|erstell\w*|schreib\w*|create|write|build|bau\w*)\b.{0,30}\bskills?\b"),
]


MAX_REQUEST_CHARS = 3000


def first_user_text(d):
    """Text of a user record that a person or a calling session wrote, else None."""
    if d.get("type") != "user" or d.get("isMeta"):
        return None
    c = d.get("message", {}).get("content")
    if isinstance(c, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
            return None
        c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    if not isinstance(c, str):
        return None
    c = re.sub(r"<system-reminder>.*?</system-reminder>", " ", c, flags=re.S).strip()
    if not c or c.startswith(("<local-command", "<command-", "Caveat:")):
        return None
    return c


def skill_loaded_events(d):
    """Return skill names loaded by this transcript record."""
    out = []
    if d.get("type") == "assistant":
        for c in d.get("message", {}).get("content", []) or []:
            if not isinstance(c, dict) or c.get("type") != "tool_use":
                continue
            inp = c.get("input", {}) or {}
            if c.get("name") == "Skill":
                out.append(str(inp.get("skill", "")).split(":")[-1])
            s = json.dumps(inp)
            if c.get("name") == "Read":
                out += re.findall(r"skills/([a-z0-9-]+)/SKILL\.md", s)
            elif c.get("name") == "Bash":  # only a command that prints the file, not one naming it
                out += re.findall(r"\b(?:cat|sed|head|less|bat)\b[^|;&]*skills/([a-z0-9-]+)/SKILL\.md", s)
    if d.get("type") == "user":
        msg = d.get("message", {})
        content = msg.get("content")
        text = content if isinstance(content, str) else json.dumps(content)
        for m in re.finditer(r"<command-name>/?([a-z0-9:-]+)</command-name>", text or ""):
            out.append(m.group(1).split(":")[-1])
    return out


def tool_calls(d):
    if d.get("type") != "assistant":
        return []
    res = []
    for c in d.get("message", {}).get("content", []) or []:
        if isinstance(c, dict) and c.get("type") == "tool_use":
            res.append((c.get("name"), c.get("input", {}) or {}))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-01")
    ap.add_argument("--until", default=None)
    a = ap.parse_args()
    since = datetime.fromisoformat(a.since).replace(tzinfo=timezone.utc).timestamp()
    until = datetime.fromisoformat(a.until).timestamp() if a.until else None

    def ts(d):
        t = d.get("timestamp")
        try:
            return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() if t else None
        except ValueError:
            return None
    files = [f for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl"))
             if os.path.getmtime(f) >= since]
    starts, hook_bytes = [], {}
    cases = {c[0]: {"skill": c[1], "placement": c[2], "sessions_with_trigger": 0,
                    "loaded_before_first_trigger": 0, "loaded_any_time": 0} for c in CASES}
    reqs = {r[0]: {"skill": r[1], "sessions": 0, "loaded_any_time": 0, "by_entrypoint": {}} for r in REQUESTS}
    review_patterns = {}
    n_sessions = 0
    entries = {}
    for f in files:
        try:
            lines = open(f, errors="replace")
        except OSError:
            continue
        n_sessions += 1
        loaded, first_usage = {}, None
        first_text, started = None, False
        triggered, loaded_at_trigger = {}, {}
        sess_hooks = {}
        entry = None
        for l in lines:
            if len(l) > 2_000_000:
                continue
            try:
                d = json.loads(l)
            except ValueError:
                continue
            t = ts(d)
            if until and t and t > until:
                break
            if not started and t:
                started = True
            if entry is None and d.get("type") in ("user", "assistant"):
                entry = d.get("entrypoint") or "unknown"
            if d.get("type") == "attachment":
                at = d.get("attachment", {})
                if at.get("hookEvent") == "SessionStart" and at.get("type") == "hook_success":
                    out = at.get("stdout") or ""
                    try:
                        ctx = json.loads(out).get("hookSpecificOutput", {}).get("additionalContext", "")
                    except ValueError:
                        ctx = out
                    key = "brain" if "using-brain" in ctx[:400] else (
                        "environment" if "Session environment" in ctx[:200] else (
                            "kb" if ctx.startswith("kb") else "other"))
                    if ctx:
                        sess_hooks.setdefault(key, len(ctx.encode()))
            if d.get("type") == "assistant" and first_usage is None:
                u = d.get("message", {}).get("usage")
                if u:
                    first_usage = (u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                                   + u.get("cache_creation_input_tokens", 0))
            if first_text is None:
                first_text = first_user_text(d)
            mid = d.get("message", {}).get("id") or d.get("uuid")
            for name, inp in tool_calls(d):
                s = json.dumps(inp)
                for cname, skill, _, tool, rx in CASES:
                    ok_tool = (tool == name) or (tool == "WriteEdit" and name in ("Write", "Edit"))
                    if not ok_tool:
                        continue
                    target = inp.get("file_path", "") if tool == "WriteEdit" else inp.get("command", "")
                    if re.search(rx, str(target)) and cname not in triggered:
                        triggered[cname] = True
                        loaded_at_trigger[cname] = skill in loaded and loaded[skill] != mid
                        if cname == "headless review claude -p":
                            pat = re.search(rx, str(target)).group(0).split()[0]
                            review_patterns[pat] = review_patterns.get(pat, 0) + 1
            for s in skill_loaded_events(d):
                loaded.setdefault(s, mid)
        if not started:
            n_sessions -= 1
            continue
        entries[entry] = entries.get(entry, 0) + 1
        kind = "interactive" if entry in ("cli", "claude-desktop", "claude-vscode") else "headless_or_other"
        debater = "peer-debates" in f  # the two sides of a debate are prompted by the debate script
        for rname, skill, rx in REQUESTS:
            if debater:
                continue
            # a typed request is short; long first texts are machine prompts (review payloads, job stages)
            if first_text and len(first_text) <= MAX_REQUEST_CHARS and re.search(rx, first_text, re.I):
                r = reqs[rname]
                r["sessions"] += 1
                r["loaded_any_time"] += int(skill in loaded)
                b = r["by_entrypoint"].setdefault(kind, [0, 0])
                b[0] += 1
                b[1] += int(skill in loaded)
        if first_usage:
            starts.append(first_usage)
        for k, v in sess_hooks.items():
            hook_bytes.setdefault(k, []).append(v)
        for cname in triggered:
            c = cases[cname]
            c["sessions_with_trigger"] += 1
            c["loaded_before_first_trigger"] += int(loaded_at_trigger[cname])
            c["loaded_any_time"] += int(c["skill"] in loaded)
            b = c.setdefault("by_entrypoint", {}).setdefault(kind, [0, 0])
            b[0] += 1
            b[1] += int(loaded_at_trigger[cname])
    for c in cases.values():
        n = c["sessions_with_trigger"]
        c["rate_before"] = round(c["loaded_before_first_trigger"] / n, 3) if n else None
    q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))] if xs else None
    res = {
        "since": a.since, "main_sessions": n_sessions, "entrypoints": entries,
        "first_request_tokens": {"n": len(starts), "median": statistics.median(starts) if starts else None,
                                 "p10": q(starts, .1), "p90": q(starts, .9)},
        "sessionstart_hook_bytes": {k: {"n": len(v), "median": statistics.median(v)} for k, v in hook_bytes.items()},
        "compliance": cases,
        "requested": reqs,
        "review_trigger_patterns": review_patterns,
    }
    json.dump(res, sys.stdout, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
