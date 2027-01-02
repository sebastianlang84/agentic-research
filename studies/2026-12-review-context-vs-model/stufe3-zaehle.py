"""Count fix commits whose removed source lines blame to one Opus-5.5 intro commit."""
import subprocess, sys, re, json, collections
TRAILER = "Co-Authored-By: Claude Opus 5.5"
# Fundweg "review": fix within 2 h, or subject names a review round (only a first split; per-case check decides)
REVIEW = re.compile(r"(?i)review|fable|befund|runde|round|nachpr")
SKIP = re.compile(r"(^|/)(tests?|docs?|data)/|\.(md|json|jsonl|csv|txt|lock|html|svg|yml|yaml|toml)$|test_")
def g(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, errors="replace").stdout
def main(repo, since="2026-09-01"):
    body = {}
    for blk in g(repo, "log", "--all", f"--since={since}", "--format=%H%x00%ct%x00%B%x01").split("\x01"):
        p = blk.strip().split("\x00")
        if len(p) == 3: body[p[0]] = (int(p[1]), p[2])
    fixes = [h for h, (t, b) in body.items() if re.match(r"(?i)fix(\(|:|\s|es\b|ed\b)", b.strip())]
    res = []
    for f in fixes:
        if len(g(repo, "rev-list", "--parents", "-n1", f).split()) != 2: continue  # skip merges/roots
        diff = g(repo, "diff", "-U0", f + "^", f)
        cur = None; spans = collections.defaultdict(list)
        for line in diff.splitlines():
            if line.startswith("--- a/"): cur = line[6:]
            elif line.startswith("--- "): cur = None
            elif line.startswith("@@") and cur and not SKIP.search(cur):
                m = re.match(r"@@ -(\d+)(?:,(\d+))?", line)
                s, n = int(m.group(1)), int(m.group(2) or 1)
                if n: spans[cur].append((s, n))
                elif s > 0: spans[cur].append((s, 1))  # pure addition: blame the anchor line
        owners = collections.Counter()
        for path, ss in spans.items():
            args = []
            for s, n in ss: args += ["-L", f"{s},{s+n-1}"]
            out = g(repo, "blame", "--porcelain", *args, f + "^", "--", path)
            for l in out.splitlines():
                m = re.match(r"^([0-9a-f]{40}) \d+ \d+", l)
                if m: owners[m.group(1)] += 1
        if not owners: continue
        intro, k = owners.most_common(1)[0]
        tot = sum(owners.values())
        if intro not in body: continue  # older than window
        it, ib = body[intro]
        if TRAILER not in ib or re.match(r"(?i)merge", ib.strip()): continue
        if k / tot < 0.6: continue
        gap_h = (body[f][0] - it) / 3600
        if gap_h < 0 or gap_h > 24 * 21: continue
        res.append(dict(fix=f[:9], intro=intro[:9], share=round(k / tot, 2), lines=tot, gap_h=round(gap_h, 1),
                        fix_opus=TRAILER in body[f][1], subj=body[f][1].splitlines()[0][:80],
                        review=bool(REVIEW.search(body[f][1].splitlines()[0])) or gap_h < 2))
    return res
if __name__ == "__main__":
    r = main(sys.argv[1])
    json.dump(r, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    uniq = len({x["intro"] for x in r})
    print(sys.argv[1], "pairs", len(r), "distinct_intro", uniq, "small(<=30 lines)", sum(x["lines"] <= 30 for x in r))
