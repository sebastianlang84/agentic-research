#!/usr/bin/env python3
"""Draw a stratified random sample of real instruction units from this machine's context files.

Unit: one list item, or one paragraph sentence group, of a normative text block (headings, code
fences, tables and frontmatter are skipped). Strata: global AGENTS.md, project AGENTS.md files,
skill bodies (SKILL.md without frontmatter). Fixed seed; two disjoint draws (dev, holdout).

Usage: python3 stichprobe.py > daten/stichprobe.json
"""
import glob, json, os, random, re, sys

H = os.path.expanduser("~")
SOURCES = {
    "global": [f"{H}/.agents/AGENTS.md"],
    "repo": sorted(glob.glob(f"{H}/dev/*/AGENTS.md")),
    "skill": sorted(glob.glob(f"{H}/.agents/skills/*/SKILL.md")),
}
PER_STRATUM = 15
import os as _o
SEED_OVERRIDE = _o.environ.get("SEED")
SEED = 20261203


def units(path):
    txt = open(path, errors="replace").read()
    if txt.startswith("---"):
        txt = txt.split("---", 2)[2]
    out, buf, fence = [], [], False
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence or s.startswith("|") or s.startswith("#"):
            if buf:
                out.append(" ".join(buf)); buf = []
            continue
        if re.match(r"^([-*]|\d+\.)\s", s):
            if buf:
                out.append(" ".join(buf))
            buf = [re.sub(r"^([-*]|\d+\.)\s+", "", s)]
        elif not s:
            if buf:
                out.append(" ".join(buf)); buf = []
        else:
            buf.append(s)
    if buf:
        out.append(" ".join(buf))
    # keep units that read as instructions or facts of some length
    return [u for u in out if 40 <= len(u) <= 700]


def main():
    rng = random.Random(int(SEED_OVERRIDE) if SEED_OVERRIDE else SEED)
    pool, sample = {}, {"dev": [], "holdout": []}
    for stratum, paths in SOURCES.items():
        items = [(p, u) for p in paths if os.path.exists(p) for u in units(p)]
        pool[stratum] = len(items)
        pick = rng.sample(items, 2 * PER_STRATUM)
        for i, (p, u) in enumerate(pick):
            part = "dev" if i < PER_STRATUM else "holdout"
            rel = p.replace(H, "~")
            sample[part].append({"stratum": stratum, "file": rel, "text": u})
    for part in sample:
        rng.shuffle(sample[part])
        for i, it in enumerate(sample[part], 1):
            it["id"] = f"{part[0]}{i:02d}"
    json.dump({"seed": SEED, "pool_sizes": pool, **sample}, sys.stdout, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
