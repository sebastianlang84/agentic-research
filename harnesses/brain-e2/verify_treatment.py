#!/usr/bin/env python3
"""E2 treatment gate: the treatment commit may change only body prose.

    verify_treatment.py <brain-repo> <base-commit> <treatment-commit> [--json]

For every .md file present in both commits it requires byte-identical frontmatter, heading lines,
markdown links (text and target, as a multiset), fenced code blocks and `verified` records, and no
growth in UTF-8 bytes. Files carrying a human `verified` record must be byte-identical as a whole.
Added or deleted .md files fail. Exit 0 only when every file passes. Stdlib only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

LINK_RE = re.compile(r"\[[^\]\n]*\]\([^)\s]+\)")
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")


def git(repo: str, *args: str) -> bytes:
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True).stdout


def md_files(repo: str, commit: str) -> set[str]:
    return {p for p in git(repo, "ls-tree", "-r", "--name-only", commit).decode().split("\n") if p.endswith(".md")}


def parts(text: str) -> dict[str, object]:
    lines = text.split("\n")
    fm_end = -1
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                fm_end = i
                break
    frontmatter = "\n".join(lines[: fm_end + 1]) if fm_end >= 0 else ""
    body = lines[fm_end + 1 :]
    headings: list[str] = []
    links: list[str] = []
    fences: list[str] = []
    fenced = False
    current: list[str] = []
    for line in body:
        if FENCE_RE.match(line):
            current.append(line)
            if fenced:
                fences.append("\n".join(current))
                current = []
            fenced = not fenced
            continue
        if fenced:
            current.append(line)
            continue
        if line.startswith("#"):
            headings.append(line)
        links.extend(LINK_RE.findall(line))
    # Links are compared as a multiset: a rewrite may move a reference between lines, but every
    # link must survive with identical text and target, and none may be added.
    return {"frontmatter": frontmatter, "headings": headings, "links": sorted(links), "fences": fences, "verified": "\nverified:" in frontmatter}


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    repo, base, treat = sys.argv[1:4]
    as_json = "--json" in sys.argv
    base_files, treat_files = md_files(repo, base), md_files(repo, treat)
    report: list[dict[str, object]] = []
    failures = 0
    for path in sorted(base_files ^ treat_files):
        report.append({"path": path, "ok": False, "reason": "added or deleted"})
        failures += 1
    for path in sorted(base_files & treat_files):
        b_raw, t_raw = git(repo, "show", f"{base}:{path}"), git(repo, "show", f"{treat}:{path}")
        b, t = parts(b_raw.decode("utf-8")), parts(t_raw.decode("utf-8"))
        reasons = []
        if b["verified"] and b_raw != t_raw:
            reasons.append("verified file changed")
        for key in ("frontmatter", "headings", "links", "fences"):
            if b[key] != t[key]:
                reasons.append(f"{key} differ")
        if len(t_raw) > len(b_raw):
            reasons.append("grew")
        report.append({"path": path, "ok": not reasons, "reason": "; ".join(reasons), "baseBytes": len(b_raw), "treatBytes": len(t_raw), "changed": b_raw != t_raw})
        failures += bool(reasons)
    changed = [r for r in report if r.get("changed")]
    ratios = sorted(r["treatBytes"] / r["baseBytes"] for r in changed if r.get("baseBytes"))
    summary = {"files": len(report), "changed": len(changed), "failures": failures, "medianChangedRatio": ratios[len(ratios) // 2] if ratios else None}
    if as_json:
        print(json.dumps({"summary": summary, "files": report}, indent=2))
    else:
        for r in report:
            if not r["ok"] or r.get("changed"):
                print(f"{'ok ' if r['ok'] else 'FAIL'} {r['path']} {r.get('baseBytes','')}->{r.get('treatBytes','')} {r['reason']}")
        print(json.dumps(summary))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
