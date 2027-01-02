"""Draw the four figures from recurrence.json and matrix.csv."""

import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
INK, MUTED, ACCENT, RULE, PAPER = "#2d3142", "#4f5d75", "#bf4520", "#d7dbe0", "#f5f5f5"
W = 760


def t(x, y, s, size=14, weight=400, fill=INK, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def box(x, y, w, h, stroke=MUTED, fill="#fff", dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{d}/>'


def arrow(d, colour=MUTED, name="arrow"):
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="1.8" marker-end="url(#{name})"/>'


def page(name, h, title, desc, body):
    slug = name.removesuffix(".html")
    marks = "".join(
        f'<marker id="{slug}-{m}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M0 0L10 5L0 10z" fill="{c}"/></marker>' for m, c in (("arrow", MUTED), ("hot", ACCENT)))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" role="img" aria-labelledby="{slug}-title {slug}-desc" '
           f'style="font-family:Geist,Arial,sans-serif"><title id="{slug}-title">{title}</title><desc id="{slug}-desc">{desc}</desc>'
           f'<defs>{marks}</defs><rect width="{W}" height="{h}" rx="10" fill="{PAPER}"/>'
           + body.replace("url(#", f"url(#{slug}-") + "</svg>")
    (HERE / name).write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title><body>\n{svg}\n</body></html>\n')


def idea():
    b = arrow("M232 112H280") + arrow("M480 112H528", ACCENT, "hot")
    b += box(24, 72, 208, 80) + t(128, 104, "Data service", 15, 600, anchor="middle")
    b += t(128, 128, "removes unfinished weeks", 13, fill=MUTED, anchor="middle")
    b += box(264, 24, 232, 152, MUTED, "none", "5 4") + t(380, 48, "All the reviewer saw", 13, 600, MUTED, "middle")
    b += box(280, 72, 200, 80) + t(380, 104, "Changed program", 15, 600, anchor="middle")
    b += t(380, 128, "shows weekly values", 13, fill=MUTED, anchor="middle")
    b += box(528, 72, 208, 80, ACCENT) + t(632, 100, "False objection", 15, 600, ACCENT, "middle")
    b += t(632, 124, "“an unfinished week", 13, fill=MUTED, anchor="middle") + t(632, 140, "could be shown”", 13, fill=MUTED, anchor="middle")
    page("fig1-missing-fact.html", 200, "How a missing fact becomes a false objection",
         "The reviewer sees only the changed program, not the data service that already removes unfinished weeks.", b)


def method():
    b = arrow("M200 60H244V28H288") + arrow("M200 88H288") + arrow("M200 116H244V148H288")
    b += arrow("M520 88H560") + arrow("M648 132V196")
    b += box(24, 44, 176, 88) + t(112, 82, "10 tasks", 15, 600, anchor="middle") + t(112, 106, "6 drafts of each", 13, fill=MUTED, anchor="middle")
    for y, name, sub in ((8, "A  Change only", ""), (68, "B  Excerpts + instructions", ""), (128, "C  A + check of objections", "")):
        b += box(288, y, 232, 40) + t(304, y + 25, name[0], 14, 600, ACCENT) + t(328, y + 25, name[3:], 14, 600)
    b += f'<path d="M520 28H540V148H520" fill="none" stroke="{MUTED}" stroke-width="1.8"/>'
    b += box(560, 44, 176, 88) + t(648, 82, "One repair", 15, 600, anchor="middle") + t(648, 106, "if rejected", 13, fill=MUTED, anchor="middle")
    b += box(288, 196, 448, 44, ACCENT) + t(512, 223, "Afterwards: every objection checked against the code", 14, 600, ACCENT, "middle")
    page("fig2-method.html", 256, "How the drafts were reviewed and judged",
         "Sixty drafts each went through three review procedures, one possible repair and a later check of every objection.", b)


TASKS = {1: "Weekly chart", 2: "Memory limit", 3: "Marking old values", 4: "Automatic format check", 5: "Timeouts while fetching",
         6: "Finding a program", 7: "Alert when stuck", 8: "Retry after disconnect", 9: "Counting sentences", 10: "Flagging an assumption"}


def concentration(data):
    b = t(24, 32, "Task", 14, 600) + t(236, 32, "Objections under procedure A", 14, 600)
    b += f'<rect x="500" y="21" width="12" height="12" fill="{ACCENT}"/>' + t(518, 32, "false", 13)
    b += f'<rect x="576" y="21" width="12" height="12" fill="#a9b3c4"/>' + t(594, 32, "correct", 13)
    b += f'<path d="M24 44H736" stroke="{RULE}"/>'
    scale = 9.2
    for k in range(1, 11):
        y = 36 + 26 * k
        o = data["objections"][str(k)]
        b += t(24, y + 4, TASKS[k], 14, 600 if k == 1 else 400)
        x = 236
        if o["false"]:
            b += f'<rect x="{x}" y="{y - 9}" width="{o["false"] * scale:.1f}" height="16" fill="{ACCENT}"/>'
            x += o["false"] * scale
        if o["valid"]:
            b += f'<rect x="{x:.1f}" y="{y - 9}" width="{o["valid"] * scale:.1f}" height="16" fill="#a9b3c4"/>'
            x += o["valid"] * scale
        b += t(round(x + 8, 1), y + 4, f'{o["false"]} / {o["valid"]}', 13, 600, ACCENT if k == 1 else MUTED)
    page("fig3-concentration.html", 316, "False and correct objections by task",
         "22 of 29 false objections concern the weekly chart task.", b)


ITEMS = [
    (None, "Drafts with this false assumption"),
    ("false-alarm-unfinished-week", "An unfinished week could be shown"),
    (None, "Drafts where this real defect was found"),
    ("missing-memory-guard", "Unconfirmed memory limit accepted"),
    ("body-timeout", "Timeout while reading an answer"),
    ("url", "Video ID mistaken for an error code"),
    ("port-4290", "Port number mistaken for an error code"),
    ("node-interpreter", "Required helper program not found"),
    ("restart", "Second alert suppressed after restart"),
    ("proxy-timeout", "Timeout behind a proxy misread"),
    ("relative-node", "Helper lost after folder change"),
    ("subsecond-history", "No alert if all runs were very short"),
    ("tunnel", "Extra retry while connecting"),
]


def recurrence():
    rows = defaultdict(list)
    for r in csv.DictReader((HERE / "matrix.csv").open()):
        rows[r["item"], r["policy"]].append(((r["sequence"], r["test_system"] == "new"), r["state"]))
    b = t(344, 32, "A: change only", 14, 600) + t(552, 32, "B: excerpts + instruction", 14, 600)
    y = 32
    for key, label in ITEMS:
        if key is None:
            y += 32
            b += f'<path d="M24 {y - 20}H736" stroke="{RULE}"/>' + t(24, y, label, 13, 600, MUTED)
            continue
        y += 26
        alarm = key.startswith("false")
        b += t(24, y, label, 14)
        for p, x0 in (("A", 352), ("B", 560)):
            states = [s for _, s in sorted(rows[key, p])]
            n = 0
            for j, s in enumerate(states):
                on = s in ("raised", "found")
                n += on
                if s == "absent":
                    continue
                c = ACCENT if alarm else MUTED
                b += f'<circle cx="{x0 + 20 * j}" cy="{y - 5}" r="7" stroke="{c}" stroke-width="1.5" fill="{c if on else "#fff"}"/>'
            total = sum(s != "absent" for s in states)
            b += t(x0 + 128, y, f"{n}/{total}", 13, 600, ACCENT if alarm else INK)
    page("fig4-recurrence.html", y + 20, "A false assumption and missed defects recur",
         "One dot per draft; a filled dot means the first review made the assumption or found the defect.", b)


if __name__ == "__main__":
    idea()
    method()
    concentration(json.loads((HERE / "recurrence.json").read_text()))
    recurrence()
