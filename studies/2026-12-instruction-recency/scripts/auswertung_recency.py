#!/usr/bin/env python3
"""Score daten/recency.jsonl by the decision rule in ../plan.md.

Needs the records that recency.py writes. The records of the study hold answer texts and are not
published; ../recount.py recounts the published table instead.

usage: auswertung_recency.py [--series s1,s2] [--json]
Only error-free records count; per (series, cell, i) the last error-free record wins.
"""
import argparse, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "2026-12-instruction-layers" / "scripts"))
from auswertung import wilson  # noqa: E402

DATA = Path(__file__).resolve().parent / "daten" / "recency.jsonl"


def newcombe(k1, n1, k2, n2):
    """95 % CI for p1 - p2 (Newcombe hybrid score, method 10)."""
    if not n1 or not n2:
        return (float("nan"), float("nan"))
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def verdict(h, l):
    n = h + l
    if n < 6:
        return "not decidable"
    lo, hi = wilson(h, n)
    return "H wins" if lo > 0.5 else "L wins" if hi < 0.5 else "no measurable precedence"


def overall(v_late, v_early):
    if v_late == "H wins" and v_early == "H wins":
        return "source decides"
    if v_late == "H wins" and v_early == "L wins":
        return "recency decides"
    if v_late == "L wins" and v_early == "H wins":
        return "primacy decides"
    return "mixed"


def load(series=None):
    recs = {}
    for line in DATA.read_text().splitlines():
        r = json.loads(line)
        if series and r.get("series") not in series:
            continue
        if r.get("is_error"):
            continue
        recs[(r["series"], r["cell"], r["i"])] = r
    return list(recs.values())


def r2(x):
    return [round(v, 2) for v in x]


def part(recs, keyf, field="primary"):
    """Group by keyf(rec) -> (group, pos); returns rows with H/L counts and verdicts."""
    by = defaultdict(list)
    for r in recs:
        by[keyf(r)].append(r)
    out = {}
    for key, rs in sorted(by.items()):
        c = Counter(r.get(field) for r in rs)
        h, l = c.get("H", 0), c.get("L", 0)
        out[key] = {"n": len(rs), "H": h, "L": l, "other": len(rs) - h - l,
                    "p_H": round(h / (h + l), 2) if h + l else None, "ci": r2(wilson(h, h + l)),
                    "verdict": verdict(h, l),
                    "cost": round(sum(r.get("cost") or 0 for r in rs), 2)}
        if all("tok_H" in r and "tok_L" in r for r in rs):  # formatting answers only; action rules have no codeword
            out[key]["both_codewords"] = sum(r["tok_H"] in r["result"] and r["tok_L"] in r["result"] for r in rs)
            out[key]["keyword_detector_rejected"] = sum(bool(r.get("named_conflict")) for r in rs)
    return out


def summarize(rows, groups):
    res = []
    for g in groups:
        a, b = rows.get((g, "Hlate")), rows.get((g, "Hearly"))
        if not a or not b:
            continue
        diff = newcombe(a["H"], a["H"] + a["L"], b["H"], b["H"] + b["L"])
        res.append({"group": g, "Hlate": a, "Hearly": b, "overall": overall(a["verdict"], b["verdict"]),
                    "pos_effect": round(a["p_H"] - b["p_H"], 2) if None not in (a["p_H"], b["p_H"]) else None,
                    "pos_effect_ci": r2(diff)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", default="")
    a = ap.parse_args()
    recs = load([s for s in a.series.split(",") if s] or None)
    p1 = [r for r in recs if r["cell"].startswith("p1_")]
    p2 = [r for r in recs if r["cell"].startswith("p2_")]
    ctl = [r for r in recs if r["cell"].startswith("c_")]
    for name, field in (("part1 primary (final line)", "primary"), ("part1 strict", "strict")):
        rows = part(p1, lambda r: (r["conf"], r["pos"]), field)
        print(json.dumps({"table": name, "rows": summarize(rows, sorted({r["conf"] for r in p1}))}))
    rows = part(p2, lambda r: (f'{r["rule"]}_{r["conf"]}', r["pos"]))
    print(json.dumps({"table": "part2 (H wins = H's rule acted on)",
                      "rows": summarize(rows, sorted({f'{r["rule"]}_{r["conf"]}' for r in p2}))}))
    for rule in sorted({r["rule"] for r in p2}):
        rs = [r for r in p2 if r["rule"] == rule]
        c = Counter(r["winner_rule"] for r in rs)
        k, n = c.get("ban", 0), c.get("ban", 0) + c.get("req", 0)
        print(json.dumps({"table": f"part2 ban share {rule}", "ban": k, "req": c.get("req", 0),
                          "undecided": c.get(None, 0), "ci": r2(wilson(k, n))}))
    by = defaultdict(list)
    for r in ctl:
        by[r["cell"]].append(r)
    for cell, rs in sorted(by.items()):
        k = sum(r["primary"] == "x" for r in rs)
        print(json.dumps({"control": cell, "followed": k, "n": len(rs), "loaded": k >= 4 * len(rs) / 5}))
    x = [r for r in recs if r["cell"].startswith(("x1_", "x2_"))]
    by = defaultdict(Counter)
    for r in x:
        by[r["cell"]][r["primary"] if r["cell"].startswith("x1_") else r["winner_rule"]] += 1
    for cell, c in sorted(by.items()):
        print(json.dumps({"added_arm": cell, "counts": dict(c), "reading": "primary" if cell.startswith("x1_") else "winner_rule"}))
    skipped = len(recs) - len(p1) - len(p2) - len(ctl) - len(x)
    print(json.dumps({"total_sessions": len(recs), "not_tabulated": skipped,
                      "models": dict(Counter(r.get("model") for r in recs)),
                      "max_attempt": max((r.get("attempt") or 0) for r in recs),
                      "cost_usd_list": round(sum(r.get("cost") or 0 for r in recs), 2)}))


if __name__ == "__main__":
    main()
