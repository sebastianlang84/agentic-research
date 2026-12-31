"""Draw the three figures; the result figure reads results.csv."""

from pathlib import Path

from recount import load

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
    b = arrow("M216 80H272") + arrow("M488 80H544", ACCENT, "hot")
    b += box(24, 40, 192, 80) + t(120, 72, "Earlier runs", 15, 600, anchor="middle")
    b += t(120, 96, "findings and outcomes", 13, fill=MUTED, anchor="middle")
    b += box(272, 40, 216, 80, ACCENT) + t(380, 72, "Lessons", 15, 600, ACCENT, "middle")
    b += t(380, 96, "where to look, what to check", 13, fill=MUTED, anchor="middle")
    b += box(544, 40, 192, 80) + t(640, 72, "Assignment", 15, 600, anchor="middle")
    b += t(640, 96, "for a later run", 13, fill=MUTED, anchor="middle")
    b += f'<path d="M24 144H736" stroke="{RULE}"/>' + t(24, 172, "Shortened example", 13, 600, MUTED)
    b += t(24, 196, "“When a limit was raised, search for the old value in configuration files and", 14)
    b += t(24, 216, "documents, and report every place that still has it.”", 14)
    page("fig1-idea.html", 236, "How lessons from earlier runs reach a later run",
         "Findings and outcomes of earlier runs are condensed into lessons, which are written into the assignment of a later run.", b)


def method():
    b = arrow("M192 88H216V48H256") + arrow("M192 112H216V152H256")
    b += arrow("M480 48H520V88H560") + arrow("M480 152H520V112H560")
    b += box(24, 60, 168, 80) + t(108, 92, "12 snapshots", 15, 600, anchor="middle") + t(108, 116, "of three applications", 13, fill=MUTED, anchor="middle")
    b += box(256, 16, 224, 64) + t(368, 44, "Run without lessons", 15, 600, anchor="middle") + t(368, 64, "up to 5 findings", 13, fill=MUTED, anchor="middle")
    b += box(256, 120, 224, 64, ACCENT) + t(368, 148, "Run with lessons", 15, 600, ACCENT, "middle") + t(368, 168, "up to 5 findings", 13, fill=MUTED, anchor="middle")
    b += box(560, 60, 176, 80) + t(648, 92, "Judge", 15, 600, anchor="middle") + t(648, 116, "does not see the group", 13, fill=MUTED, anchor="middle")
    page("fig2-method.html", 200, "How the runs were compared",
         "Each of twelve snapshots was searched once without and once with lessons; a judge checked every finding without seeing the group.", b)


GROUPS = {"maintenance": "Code maintenance tool", "news": "News service", "data": "Data service"}


def result():
    pairs = load(HERE / "results.csv")
    b = t(280, 32, "Without lessons", 14, 600) + t(520, 32, "With lessons", 14, 600)
    y, last = 32, None
    for pair in pairs.values():
        no, yes = pair["no"], pair["yes"]
        if no["application"] != last:
            last = no["application"]
            y += 12
            b += f'<path d="M24 {y}H736" stroke="{RULE}"/>' + t(24, y + 24, GROUPS[last], 13, 600, MUTED)
        y += 24
        fewer = int(yes["confirmed"]) < int(no["confirmed"])
        b += t(208, y, no["snapshot"], 14)
        for r, x0 in ((no, 288), (yes, 528)):
            hot = fewer and r is yes
            c = ACCENT if hot else MUTED
            confirmed, excluded = int(r["confirmed"]), int(r["excluded_date"])
            for j in range(5):
                b += f'<circle cx="{x0 + 24 * j}" cy="{y - 5}" r="7" stroke="{c}" stroke-width="1.5" fill="{c if j < confirmed else "#fff"}"/>'
                if confirmed <= j < confirmed + excluded:
                    b += f'<path d="M{x0 + 24 * j - 5} {y}l10 -10" stroke="{c}" stroke-width="1.5"/>'
            b += t(x0 + 128, y, r["confirmed"], 14, 600, ACCENT if hot else INK)
    page("fig3-result.html", y + 20, "Confirmed findings per snapshot without and with lessons",
         "Without lessons eleven of twelve runs reached the limit of five confirmed findings; with lessons four snapshots had fewer and none had more.", b)


if __name__ == "__main__":
    idea()
    method()
    result()
