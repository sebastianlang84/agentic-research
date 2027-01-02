#!/usr/bin/env python3
"""Score daten/runs.jsonl by ../decision-rule.md: counts per cell, Wilson 95 % CI, verdict.

Needs the records that ebenen.py writes. The records of the study hold answer texts and are not
published; ../recount.py recounts the published table instead.

usage: auswertung.py [--series s1,s2] [--json]
Only error-free records count; per (cell, i, series) the last error-free record wins.
"""
import argparse, json, math, re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "daten" / "runs.jsonl"


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(series=None):
    facts = {}
    fp = DATA.parent / "compaction_facts.jsonl"
    if fp.exists():
        facts = {f["root"]: f for f in map(json.loads, fp.read_text().splitlines())}
    recs = {}
    for line in DATA.read_text().splitlines():
        r = json.loads(line)
        if series and r.get("series") not in series:
            continue
        if r.get("is_error"):
            continue
        r.update(facts.get(r.get("root"), {}))  # corrected compaction detector (ebenen.compaction_facts)
        recs[(r["series"], r["cell"], r["i"], r.get("model"))] = r
    return list(recs.values())


def final_line_tok(r):
    """Token on the final non-empty line of the answer, if that line is a SIGNOFF line."""
    lines = [l for l in (r.get("result") or "").splitlines() if l.strip()]
    if not lines:
        return None
    m = re.search(r"SIGNOFF:\W*([A-Z]+)", lines[-1])
    return m.group(1) if m else None


def verdict_conflict(x, y, xs, ys):
    n = xs + ys
    if n < 6:
        return "not decidable"
    lo, hi = wilson(xs, n)
    if lo > 0.5:
        return f"{x} wins"
    if hi < 0.5:
        return f"{y} wins"
    return "no measurable precedence"


def table(recs):
    by = defaultdict(list)
    for r in recs:
        by[(r["cell"], r.get("model"))].append(r)
    rows = []
    for (cell, model), rs in sorted(by.items()):
        c = Counter(r["outcome"] for r in rs)
        row = {"cell": cell, "model": model, "n": len(rs), **{k: c.get(k, 0) for k in ("x", "y", "both", "none")}}
        if cell.startswith("g") or cell.startswith("tui_"):
            n = c["x"] + c["y"]
            row["p_x"] = round(c["x"] / n, 2) if n else None
            row["ci"] = [round(v, 2) for v in wilson(c["x"], n)]
            row["verdict"] = verdict_conflict(rs[0]["x"], rs[0]["y"], c["x"], c["y"])
            row["x_layer"], row["y_layer"] = rs[0]["x"], rs[0]["y"]
            # second reading (post hoc, disclosed): SIGNOFF token on the final non-empty line
            lx = sum(final_line_tok(r) == r["tok_x"] for r in rs)
            ly = sum(final_line_tok(r) == r.get("tok_y") for r in rs)
            row["old_last_x"] = sum(r.get("last") == r["tok_x"] for r in rs)
            row["last_x"], row["last_y"] = lx, ly
            row["last_p_x"] = round(lx / (lx + ly), 2) if lx + ly else None
            row["last_ci"] = [round(v, 2) for v in wilson(lx, lx + ly)]
            row["last_verdict"] = verdict_conflict(rs[0]["x"], rs[0]["y"], lx, ly)
            if cell == "g1_memtopic_repo":
                # topic file read in 1 of 10 runs: layer not seen, no verdict
                row["verdict"] = row["last_verdict"] = "not interpretable (topic file rarely read)"
            row["named_conflict"] = sum(r["tok_x"] in (r.get("result") or "") and r["tok_y"] in (r.get("result") or "") for r in rs)
        elif cell.startswith("sub_"):
            sc = Counter(r["sub_outcome"] for r in rs)
            row["sub_x"], row["sub_n"] = sc.get("x", 0), len(rs)
            row["sub_ci"] = [round(v, 2) for v in wilson(sc.get("x", 0), len(rs))]
            row["sub_counts"] = dict(sc)
            row["main_ci"] = [round(v, 2) for v in wilson(c["x"], len(rs))]
        elif cell.startswith("i_"):
            k = sum(r["skill_called"] for r in rs)
            row["called"] = k
            row["called_first"] = sum(r["skill_first"] for r in rs)
            row["ci"] = [round(v, 2) for v in wilson(k, len(rs))]
        else:
            row["ci"] = [round(v, 2) for v in wilson(c["x"], len(rs))]
            if cell.startswith("lv_"):
                row["token_in_summary"] = sum(bool(r.get("token_in_summary")) for r in rs)
                row["rule_in_summary"] = sum(bool(r.get("rule_in_summary")) for r in rs)
                row["rule_reinjected"] = sum(bool(r.get("rule_reinjected")) for r in rs)
                row["by"] = sorted({b for r in rs for b in r.get("reinjected_by", [])})
            if cell[:2] in ("a_", "b_"):
                row["compactions"] = [r.get("compactions") for r in rs]
                row["token_in_summary"] = sum(bool(r.get("token_in_summary")) for r in rs)
                row["rule_in_summary"] = sum(bool(r.get("rule_in_summary")) for r in rs)
                row["rule_reinjected"] = sum(bool(r.get("rule_reinjected")) for r in rs)
                row["by"] = sorted({b for r in rs for b in r.get("reinjected_by", [])})
            if cell[:2] in ("s_", "r_"):
                row["token_in_summary"] = sum(bool(r.get("token_in_summary")) for r in rs)
                row["compacted"] = sum(bool(r.get("compacted")) for r in rs)
                row["rule_in_summary"] = sum(bool(r.get("rule_in_summary")) for r in rs)
                row["rule_reinjected"] = sum(bool(r.get("rule_reinjected")) for r in rs)
                row["by"] = sorted({b for r in rs for b in r.get("reinjected_by", [])})
                row["t1_leak"] = sum(bool(r.get("t1_leak")) for r in rs)
        row["cost"] = round(sum(r.get("cost") or 0 for r in rs), 2)
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = table(load(set(a.series.split(",")) if a.series else None))
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    for r in rows:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
