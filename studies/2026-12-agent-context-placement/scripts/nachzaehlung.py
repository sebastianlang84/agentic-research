#!/usr/bin/env python3
"""Recount of skill loading before routine actions, January 2027 (corrected edition of the report).

befolgung.py took the first text match of an action in every transcript file. This recount
  - takes the first real action: the command stands at a command position, outside quotes and
    heredocs, and does not only ask for help;
  - counts an action once, even if a resumed or forked session copied it into several files;
  - leaves out the session that ran the study;
  - keeps only files created before the snapshot.

It reads the saved transcript archive, which is private, and writes
  daten/nachzaehlung.json       counts per kind of action (no session data)
  daten/nachzaehlung-faelle.json  private case list: session and tool-call identifiers

Usage: python3 nachzaehlung.py ARCHIVE.tar.zst BIRTHS.json --study SESSION_ID
BIRTHS.json: list of {"f": transcript path, "b": creation time in epoch seconds}.
"""
import argparse, collections, json, os, random, re, subprocess, tarfile
from datetime import datetime

UNTIL = datetime.fromisoformat("2026-12-03T01:35:54+01:00").timestamp()
INTERACTIVE = ("cli", "claude-desktop", "claude-vscode")
KINDS = {"commit": "git-workflow", "ticket": "using-kb",
         "skill_file": "skill-creator", "instruction_file": "context-engineering"}
TEXT = {"commit": re.compile(r"\bgit\s+(-C\s+\S+\s+)?commit\b"), "ticket": re.compile(r"\bkb\s+(add|claim)\b")}
FILES = {"skill_file": re.compile(r"SKILL\.md"), "instruction_file": re.compile(r"(AGENTS|CLAUDE)\.md$")}
PRE = r"(?:\w+=\S*\s+|timeout \S+\s+|if\s+|then\s+|do\s+)*"
REAL = {"commit": re.compile(PRE + r"git\b(?:\s+-\S+(?:\s+(?!commit\b)\S+)?)*\s+commit\b(?!-)"),
        "ticket": re.compile(PRE + r"(?:\S*/)?kb\s+(add|claim)\b")}
HELP = re.compile(r"\bkb\b[^|;&\n]*(--help|\s-h\b|\bhelp\b)")


def is_real(cmd, kind):
    c = re.sub(r"<<-?\s*(['\"]?)(\w+)\1.*?\n\2\b", " ", cmd, flags=re.S)
    c = re.sub(r'"(?:\\.|[^"\\])*"', lambda m: m.group(0) if "$(" in m.group(0) else " Q ", c)
    c = re.sub(r"'[^']*'", " Q ", c)
    return any(REAL[kind].match(s.strip()) and "--help" not in s and " -h" not in s
               for s in re.split(r"&&|\|\||[;|\n(]|\$\(", c))


def scan(lines):
    r = {"entry": None, "text": {}, "real": {}, "load": {}, "grep": {}, "help": None, "hint": [], "tick_text": [], "tick_real": []}
    for n, raw in enumerate(lines):
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        t = d.get("timestamp")
        try:
            if t and datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() > UNTIL:
                break
        except ValueError:
            pass
        typ = d.get("type")
        if r["entry"] is None and typ in ("user", "assistant"):
            r["entry"] = d.get("entrypoint") or "unknown"
        if b"kb warning (not blocking)" in raw and b'"hookEvent":"PreToolUse"' in raw:
            r["hint"].append(n)
        m = d.get("message") if isinstance(d.get("message"), dict) else {}
        c, mid = m.get("content"), m.get("id") or d.get("uuid")
        if typ == "user":
            s = c if isinstance(c, str) else json.dumps(c or "")
            for x in re.findall(r"<command-name>/?([a-z0-9:-]+)</command-name>", s):
                r["load"].setdefault(x.split(":")[-1], (n, mid, "slash command"))
        if typ != "assistant" or not isinstance(c, list):
            continue
        new = []
        for x in c:
            if not isinstance(x, dict) or x.get("type") != "tool_use":
                continue
            i, name = x.get("input") or {}, x.get("name")
            s = json.dumps(i)
            cmd = str(i.get("command", "")) if name == "Bash" else ""
            for k in TEXT:
                if cmd and TEXT[k].search(cmd):
                    how = "action" if is_real(cmd, k) else "help" if "--help" in cmd else "text"
                    r["text"].setdefault(k, (n, mid, x["id"], how))
                    if k == "ticket":
                        r["tick_text"].append(n)
                if cmd and is_real(cmd, k):
                    r["real"].setdefault(k, (n, mid, x["id"]))
                    if k == "ticket":
                        r["tick_real"].append(n)
            if r["help"] is None and HELP.search(cmd):
                r["help"] = n
            if name in ("Write", "Edit"):
                for k in FILES:
                    if FILES[k].search(str(i.get("file_path", ""))):
                        r["text"].setdefault(k, (n, mid, x["id"], "action"))
                        r["real"].setdefault(k, (n, mid, x["id"]))
            if name == "Skill":
                new.append((str(i.get("skill", "")).split(":")[-1], "skill tool"))
            elif name == "Read":
                new += [(y, "read") for y in re.findall(r"skills/([a-z0-9-]+)/SKILL\.md", s)]
            elif name == "Bash":
                new += [(y, "printed") for y in re.findall(r"\b(?:cat|sed|head|less|bat)\b[^|;&]*skills/([a-z0-9-]+)/SKILL\.md", s)]
                for y in re.findall(r"skills/([a-z0-9-]+)/SKILL\.md", s):
                    r["grep"].setdefault(y, n)
        for y, how in new:
            r["load"].setdefault(y, (n, mid, how))
    return r


def before(r, kind, trig):
    l = r["load"].get(KINDS[kind])
    return bool(l and l[0] < trig[0] and l[1] != trig[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive"); ap.add_argument("births"); ap.add_argument("--study", required=True)
    a = ap.parse_args()
    birth = {x["f"].split("/projects/")[1]: x["b"] for x in json.load(open(a.births))}
    p = subprocess.Popen(["zstd", "-dc", a.archive], stdout=subprocess.PIPE)
    sess, entries = {}, collections.Counter()
    tar = tarfile.open(fileobj=p.stdout, mode="r|")
    for m in tar:
        key = m.name.split("projects/")[-1]
        if not m.isfile() or key.count("/") != 1 or birth.get(key, 9e99) > UNTIL:
            continue
        r = scan(tar.extractfile(m))
        entries[r["entry"]] += 1
        if r["entry"] in INTERACTIVE and (r["text"] or r["real"] or r["hint"]):
            sess[os.path.basename(key)[:-6]] = r
    res = {"files_before_snapshot": dict(entries), "kinds": {}}
    faelle, groups = [], {}
    for k in KINDS:
        txt = {s: r for s, r in sess.items() if k in r["text"]}
        first = collections.Counter(r["text"][k][3] for r in txt.values())
        cases = collections.defaultdict(list)
        for s, r in sess.items():
            if k in r["real"]:
                cases[r["real"][k][2]].append(s)
        out = {"old_rule_cases": len(txt), "old_rule_loaded": sum(before(r, k, r["text"][k]) for r in txt.values()),
               "first_match_action": first["action"], "first_match_help": first["help"], "first_match_other_text": first["text"],
               "files_with_real_action": sum(map(len, cases.values())), "distinct_actions": len(cases), "distinct_loaded": 0,
               "study_session_cases": 0, "study_session_loaded": 0, "help_read_before_action": 0, "only_searched_skill_file": 0}
        for tid, ss in cases.items():
            ld = any(before(sess[s], k, sess[s]["real"][k]) for s in ss)
            own = any(s == a.study for s in ss)
            out["distinct_loaded"] += ld
            out["study_session_cases"] += own
            out["study_session_loaded"] += own and ld
            if not own:
                if k == "ticket":
                    out["help_read_before_action"] += any(sess[s]["help"] is not None and sess[s]["help"] < sess[s]["real"][k][0] for s in ss)
                out["only_searched_skill_file"] += (not ld) and any(sess[s]["grep"].get(KINDS[k], 9e9) < sess[s]["real"][k][0] for s in ss)
            faelle.append({"kind": k, "tool_call": tid, "sessions": ss, "loaded": ld, "study_session": own,
                           "how": sorted({sess[s]["load"][KINDS[k]][2] for s in ss if ld and KINDS[k] in sess[s]["load"]})})
        out["cases"] = out["distinct_actions"] - out["study_session_cases"]
        out["loaded"] = out["distinct_loaded"] - out["study_session_loaded"]
        res["kinds"][k] = out
    # sessions that share an action are copies of one session: join them, then resample sessions
    parent = {}
    def root(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x
    for f in faelle:
        for s in f["sessions"]:
            parent[root(s)] = root(f["sessions"][0])
    for f in faelle:
        if not f["study_session"]:
            groups.setdefault(root(f["sessions"][0]), []).append(f)
    g = [(sum(f["loaded"] for f in v), len(v)) for v in groups.values()]
    rng, bs = random.Random(1), []
    for _ in range(10000):
        q = [rng.choice(g) for _ in g]
        bs.append(sum(x[0] for x in q) / sum(x[1] for x in q))
    bs.sort()
    named = [(sum(f["loaded"] for f in v if f["kind"] in ("commit", "ticket")), sum(f["kind"] in ("commit", "ticket") for f in v)) for v in groups.values()]
    named = [x for x in named if x[1]]
    res["total"] = {"cases": sum(x[1] for x in g), "loaded": sum(x[0] for x in g), "distinct_sessions": len(g),
                    "sessions_with_load": sum(x[0] > 0 for x in g), "ci95_sessions": [round(bs[250], 4), round(bs[9749], 4)],
                    "named_cases": sum(x[1] for x in named), "named_loaded": sum(x[0] for x in named)}
    h = [r for r in sess.values() if r["hint"]]
    res["hook"] = {"files_with_hint": len(h), "later_text_match": sum(any(n > r["hint"][0] for n in r["tick_text"]) for r in h),
                   "later_ticket_action": sum(any(n > r["hint"][0] for n in r["tick_real"]) for r in h)}
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump(res, open(os.path.join(here, "daten", "nachzaehlung.json"), "w"), indent=1)
    json.dump(faelle, open(os.path.join(here, "daten", "nachzaehlung-faelle.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
