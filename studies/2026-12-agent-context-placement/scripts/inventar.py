#!/usr/bin/env python3
"""Inventory of this machine's agent context by placement: size, load mode, and hygiene counts.

Size in bytes; tokens estimated as bytes/4 (assumption, stated in the paper).
Hygiene: skills naming another skill; machine-specific strings in skill files and in committed
project AGENTS.md files; whether each holding repository has a git remote.

Usage: python3 inventar.py > daten/inventar.json
"""
import getpass, glob, json, os, re, socket, subprocess, sys

H = os.path.expanduser("~")
# Public version: home folder, user and host name are read from the machine; the study used fixed strings,
# among them the owner's first name and one more folder. Add such names through the variable MACHINE_WORDS.
EXTRA = [w for w in os.environ.get("MACHINE_WORDS", "").split(",") if w]
MACHINE = re.compile("|".join([re.escape(H), r"~/(dev|\.agents|\.claude|\.codex|\.cache|\.local)", r"192\.168\."]
                              + [re.escape(w) for w in [getpass.getuser(), socket.gethostname(), *EXTRA]]))


def git(path, *args):
    try:
        return subprocess.run(["git", "-C", path, *args], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except Exception:
        return ""


def frontmatter(txt):
    if txt.startswith("---"):
        parts = txt.split("---", 2)
        return parts[1], parts[2]
    return "", txt


def main():
    skills = {}
    names = [os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{H}/.agents/skills/*/SKILL.md")]
    for p in sorted(glob.glob(f"{H}/.agents/skills/*/SKILL.md")):
        name = os.path.basename(os.path.dirname(p))
        real = os.path.realpath(os.path.dirname(p))
        txt = open(p, errors="replace").read()
        fm, body = frontmatter(txt)
        refs = sum(os.path.getsize(f) for f in glob.glob(f"{real}/**/*", recursive=True)
                   if os.path.isfile(f) and f != os.path.realpath(p) and f.endswith((".md",)))
        named = sorted({n for n in names if n != name and re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", body)})
        tracked = git(real, "ls-files")
        mach_lines = 0
        for f in tracked.splitlines():
            fp = os.path.join(real, f)
            if fp.startswith(real) and os.path.isfile(fp) and fp.endswith((".md", ".py", ".sh", ".json", ".toml", ".yaml", ".yml")):
                try:
                    mach_lines += sum(1 for l in open(fp, errors="replace") if MACHINE.search(l))
                except OSError:
                    pass
        skills[name] = {
            "frontmatter_bytes": len(fm.encode()), "body_bytes": len(body.encode()),
            "reference_md_bytes": refs, "names_other_skills": named,
            "machine_lines_in_skill_md": sum(1 for l in body.splitlines() if MACHINE.search(l)),
            "machine_lines_tracked": mach_lines,
            "home_repo_remote": bool(git(real, "remote")),
            "linked_from_app_repo": os.path.islink(os.path.dirname(p)),
        }
    agents = {}
    for p in [f"{H}/.agents/AGENTS.md"] + sorted(glob.glob(f"{H}/dev/*/AGENTS.md")):
        d = os.path.dirname(p)
        txt = open(p, errors="replace").read()
        agents[p.replace(H, "~")] = {
            "bytes": len(txt.encode()), "lines": txt.count("\n"),
            "machine_lines": sum(1 for l in txt.splitlines() if MACHINE.search(l)),
            "tracked": bool(git(d, "ls-files", "AGENTS.md")),
            "remote": bool(git(d, "remote")),
        }
    fm_total = sum(s["frontmatter_bytes"] for s in skills.values())
    res = {
        "token_estimate": "bytes/4",
        "always_loaded": {
            "global_agents_md_bytes": agents["~/.agents/AGENTS.md"]["bytes"],
            "skill_listing_frontmatter_bytes": fm_total,
            "n_skills": len(skills),
        },
        "on_demand": {
            "skill_body_bytes_total": sum(s["body_bytes"] for s in skills.values()),
            "skill_body_bytes_median": sorted(s["body_bytes"] for s in skills.values())[len(skills) // 2],
            "reference_md_bytes_total": sum(s["reference_md_bytes"] for s in skills.values()),
        },
        "hygiene": {
            "skills_naming_other_skills": sum(1 for s in skills.values() if s["names_other_skills"]),
            "skill_to_skill_edges": sum(len(s["names_other_skills"]) for s in skills.values()),
            "skills_with_machine_lines_in_skill_md": sum(1 for s in skills.values() if s["machine_lines_in_skill_md"]),
            "skills_with_machine_lines_tracked": sum(1 for s in skills.values() if s["machine_lines_tracked"]),
            "skills_in_repo_with_remote": sum(1 for s in skills.values() if s["home_repo_remote"]),
            "project_agents_md_with_remote_and_machine_lines": sorted(
                k for k, v in agents.items() if v["tracked"] and v["remote"] and v["machine_lines"]),
        },
        "skills": skills, "agents_md": agents,
    }
    json.dump(res, sys.stdout, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
