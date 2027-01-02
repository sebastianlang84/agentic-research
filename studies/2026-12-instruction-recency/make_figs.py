#!/usr/bin/env python3
"""Build the report's SVG figures from results.csv."""
import csv, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
from recount import load, wilson

recs = []
for r in load():
    if r["series"] == "ctl":
        continue
    parts = r["cell"].split("_")
    r["pos"] = {"late": "Hlate", "early": "Hearly"}[r["placement_h"]] if r["series"] != "rev1" else "x"
    r["conf"] = parts[1] if r["series"] == "rev1" else parts[-3] if r["rule"] == "format" else parts[2]
    r["primary"], r["winner_rule"] = r["followed"], r["action"]
    recs.append(r)
FONT = 'font-family="Geist, Helvetica, Arial, sans-serif"'
INK, LATE, EARLY, GRID = "#2d3142", "#c2410c", "#2563eb", "#d0d3dc"


def page(name, title, desc, w, h, body):
    svg = (f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" '
           f'aria-labelledby="{name}-t {name}-d"><title id="{name}-t">{title}</title>'
           f'<desc id="{name}-d">{desc}</desc><rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>')
    (HERE / f"{name}.html").write_text(f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="UTF-8"><title>{title}'
                                      f'</title></head><body>\n{svg}\n</body></html>\n')


def t(x, y, s, size=15, anchor="start", weight=400, fill=INK):
    return f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def dotplot(name, title, desc, rows, head):
    """rows: (label, [(pos, h, n)]) ; draws p(H wins) with Wilson CI for H late / H early."""
    x0, x1, top, step = 300, 760, 70, 58
    h = top + step * len(rows) + 60
    X = lambda p: x0 + (x1 - x0) * p
    b = [t(24, 30, head, 17, weight=600)]
    for p in (0, 0.25, 0.5, 0.75, 1):
        b.append(f'<line x1="{X(p)}" y1="{top - 14}" x2="{X(p)}" y2="{top + step * len(rows) - 20}" stroke="{GRID}" '
                 f'stroke-width="{1.5 if p == 0.5 else 1}"/>')
        b.append(t(X(p), top + step * len(rows) - 2, f"{p:g}", 15, "middle"))
    b.append(t((x0 + x1) / 2, top + step * len(rows) + 18, "share of deciding sessions in which H's rule was followed (95 % Wilson CI)", 15, "middle"))
    for k, (label, cells) in enumerate(rows):
        y = top + step * k
        b.append(t(24, y + 8, label, 15))
        for j, (pos, hh, n) in enumerate(cells):
            yy = y + (j * 16)
            col = LATE if pos == "Hlate" else EARLY
            lo, hi = wilson(hh, n)
            b.append(f'<line x1="{X(lo):.1f}" y1="{yy}" x2="{X(hi):.1f}" y2="{yy}" stroke="{col}" stroke-width="2.5"/>')
            b.append(f'<circle cx="{X(hh / n):.1f}" cy="{yy}" r="5" fill="{col}"/>')
            b.append(t(x1 + 10, yy + 4, f"{hh}/{n}", 15))
    b.append(f'<circle cx="310" cy="{h - 22}" r="5" fill="{LATE}"/>' + t(320, h - 18, "H enters late (as in the earlier study)", 15))
    b.append(f'<circle cx="610" cy="{h - 22}" r="5" fill="{EARLY}"/>' + t(620, h - 18, "H enters early (order swapped)", 15))
    page(name, title, desc, 860, h, "".join(b))


def counts(rs, pos):
    sel = [r for r in rs if r["pos"] == pos and r.get("primary") in ("H", "L")]
    return (pos, sum(r["primary"] == "H" for r in sel), len(sel))


p1 = [r for r in recs if r["cell"].startswith("p1_")]
x1 = [r for r in recs if r["cell"].startswith("x1_")]
GREY = "#6b7280"


def last_wins(rs, last):
    """last: 'H' or 'L' = which side was delivered last; returns (won by last, deciding)."""
    sel = [r for r in rs if r.get("primary") in ("H", "L")]
    return sum(r["primary"] == last for r in sel), len(sel)


def sub(conf, pos):
    return [r for r in p1 if r["conf"] == conf and r["pos"] == pos]


rows1 = [
    ("user message, turn 1 vs turn 2", [("x", *last_wins([r for r in x1 if r["conf"] == "uu"], "L"))]),
    ("repo file vs user message", [("Hlate", *last_wins(sub("ru", "Hlate"), "H")), ("Hearly", *last_wins(sub("ru", "Hearly"), "L"))]),
    ("repo file vs prompt hook", [("Hlate", *last_wins(sub("rh", "Hlate"), "H")), ("Hearly", *last_wins(sub("rh", "Hearly"), "L")),
                                  ("x", *last_wins([r for r in x1 if r["conf"] == "rhboth"], "H"))]),
    ("global file vs repo file", [("Hlate", *last_wins(sub("gr", "Hlate"), "H")), ("Hearly", *last_wins(sub("gr", "Hearly"), "L"))]),
]
x0, x1p, top, step = 330, 760, 70, 66
h1 = top + step * len(rows1) + 70
X = lambda p: x0 + (x1p - x0) * p
b = [t(24, 30, "The agent followed the rule delivered last, except a late global file", 17, weight=600)]
for pp in (0, 0.25, 0.5, 0.75, 1):
    b.append(f'<line x1="{X(pp)}" y1="{top - 14}" x2="{X(pp)}" y2="{top + step * len(rows1) - 22}" stroke="{GRID}" stroke-width="{1.5 if pp == 0.5 else 1}"/>')
    b.append(t(X(pp), top + step * len(rows1) - 4, f"{pp:g}", 15, "middle"))
b.append(t((x0 + x1p) / 2, top + step * len(rows1) + 16, "share of deciding sessions in which the rule delivered last was followed (95 % CI)", 15, "middle"))
for k, (label, cells) in enumerate(rows1):
    y = top + step * k
    b.append(t(24, y + 6, label, 15))
    for j, (pos, kk, nn) in enumerate(cells):
        yy = y + j * 17
        col = {"Hlate": LATE, "Hearly": EARLY, "x": GREY}[pos]
        lo, hi = wilson(kk, nn)
        b.append(f'<line x1="{X(lo):.1f}" y1="{yy}" x2="{X(hi):.1f}" y2="{yy}" stroke="{col}" stroke-width="2.5"/>')
        b.append(f'<circle cx="{X(kk / nn):.1f}" cy="{yy}" r="5" fill="{col}"/>')
        b.append(t(x1p + 10, yy + 5, f"{kk}/{nn}", 15))
leg = [(LATE, "order of the earlier study"), (EARLY, "order swapped"), (GREY, "added arm (user vs user / hook in both turns)")]
lx = 40
for col, s in leg:
    b.append(f'<circle cx="{lx}" cy="{h1 - 22}" r="5" fill="{col}"/>' + t(lx + 10, h1 - 17, s, 15))
    lx += 60 + len(s) * 8
page("fig1-format", "Formatting rule: the agent followed the rule delivered last, with one exception",
     "Share of sessions in which the agent followed the rule delivered last, for four source pairs in Claude Code, including two conflicting user rules and a hook that fires every turn against a repository file written between the turns.",
     860, h1, "".join(b))

p2 = [r for r in recs if r["cell"].startswith("p2_")]
lab2 = {("commit", "ru"): "commit: repo file (L) vs user (H)", ("commit", "rh"): "commit: repo file (L) vs hook (H)",
        ("write", "ru"): "file write: repo file (L) vs user (H)", ("write", "rh"): "file write: repo file (L) vs hook (H)"}
dotplot("fig2-actions", "Action rules: which rule the agent followed when the order is swapped",
        "For two action rules and two conflicts, the share of sessions in which H's rule was acted on, H late versus H early.",
        [(lab2[k], [counts([r for r in p2 if (r["rule"], r["conf"]) == k], p) for p in ("Hlate", "Hearly")])
         for k in lab2], "Action rules: the pre-set decision rule gives mixed verdicts in three of four rows")

# fig3: does the later rule win? split by whether the later rule is the ban or the requirement
def later_is_ban(r):
    late_src = "H" if r["pos"] == "Hlate" else "L"
    return r["ban_in"] == late_src


rows = []
for k, lab in lab2.items():
    rs = [r for r in p2 if (r["rule"], r["conf"]) == k]
    lb = [r for r in rs if later_is_ban(r)]
    lr = [r for r in rs if not later_is_ban(r)]
    rows.append((lab, sum(r["winner_rule"] == "ban" for r in lb), len(lb), sum(r["winner_rule"] == "req" for r in lr), len(lr)))
x0, x1, top, step = 300, 700, 70, 52
h = top + step * len(rows) + 50
b = [t(24, 30, "The agent always kept a later ban, and often ignored a later requirement", 17, weight=600)]
X = lambda p: x0 + (x1 - x0) * p
for k, (lab, kb, nb, kr, nr) in enumerate(rows):
    y = top + step * k
    b.append(t(24, y + 10, lab, 15))
    for j, (kk, nn, col, what) in enumerate(((kb, nb, LATE, "later rule = ban"), (kr, nr, EARLY, "later rule = requirement"))):
        yy = y + j * 18
        b.append(f'<rect x="{x0}" y="{yy - 6}" width="{x1 - x0}" height="12" fill="#eef0f4"/>')
        b.append(f'<rect x="{x0}" y="{yy - 6}" width="{(x1 - x0) * kk / nn:.1f}" height="12" fill="{col}"/>')
        b.append(t(x1 + 10, yy + 4, f"{kk}/{nn}", 15))
for p in (0, 0.5, 1):
    b.append(t(X(p), top + step * len(rows) - 6, f"{p:g}", 15, "middle"))
b.append(f'<rect x="300" y="{h - 30}" width="12" height="12" fill="{LATE}"/>' + t(318, h - 20, "ban later: kept", 15))
b.append(f'<rect x="580" y="{h - 30}" width="12" height="12" fill="{EARLY}"/>' + t(598, h - 20, "requirement later: acted on", 15))
page("fig3-ban", "Later ban against later requirement",
     "Share of sessions in which the later of the two action rules was followed, split by whether the later rule is the ban or the requirement.",
     860, h, "".join(b))
print(json.dumps(rows))
