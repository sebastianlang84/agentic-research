#!/usr/bin/env python3
"""Build fig3-subagents.html (instructions followed by subagents, per layer) from results.csv.

Same layout as the first, hand-built version of the figure; the global, subdirectory and skill rows
were added with the subx series (2026-12-05).
"""
import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = [("sub_global", "global file"), ("sub_repo", "repository file"), ("sub_nested", "subdirectory file"),
        ("sub_memory", "memory index"), ("sub_memtopic", "memory topic file"),
        ("sub_skill_task", "skill (subagent invoked it)"), ("sub_hook_ss", "session-start hook")]
INK, MUTED, ALERT = "#2d3142", "#4f5d75", "#bf4520"
SANS = 'font-family="Geist, Helvetica, Arial, sans-serif"'
MONO = "font-family=\"'Geist Mono', ui-monospace, monospace\""

by = defaultdict(list)
for r in csv.DictReader((HERE / "results.csv").open()):
    by[r["cell"]].append(r)

x0, x1, top, step = 330, 690, 50, 28
W = lambda k: (x1 - x0) * k / 10
h = top + step * len(ROWS) + 60
b = [f'<rect width="800" height="{h}" fill="#ffffff"/>',
     f'<text x="24" y="30" {SANS} font-size="14" font-weight="600" fill="{INK}" text-anchor="start">'
     f'Subagent followed the instruction (stored scores)</text>']
grid_bottom = top + step * len(ROWS) - 10
for k, op in ((10, 0.08), (5, 0.08), (0, 0.25)):
    b.append(f'<line x1="{x0 + W(k):.1f}" y1="{top - 10}" x2="{x0 + W(k):.1f}" y2="{grid_bottom}" stroke="{INK}" '
             f'stroke-opacity="{op}" stroke-width="1"/>')
for n, (cell, label) in enumerate(ROWS):
    rs = by[cell]
    assert len(rs) == 10, (cell, len(rs))
    k = sum(r["subagent_score"] == "followed" for r in rs)
    y = top + step * n
    col = INK if k else ALERT
    b.append(f'<text x="318" y="{y + 14}" {SANS} font-size="14" font-weight="600" fill="{col}" text-anchor="end">{label}</text>')
    if k:
        b.append(f'<rect x="{x0}" y="{y}" width="{W(k):.1f}" height="18" fill="{INK}"/>')
    b.append(f'<text x="{x0 + W(k) + 8:.1f}" y="{y + 14}" {MONO} font-size="13" font-weight="500" fill="{MUTED if k else ALERT}" '
             f'text-anchor="start">{k}/10</text>')
for k in (0, 5, 10):
    b.append(f'<text x="{x0 + W(k):.1f}" y="{grid_bottom + 20}" {MONO} font-size="13" font-weight="400" fill="{MUTED}" '
             f'text-anchor="middle">{k}</text>')
b.append(f'<text x="{x0 + W(5):.1f}" y="{grid_bottom + 42}" {MONO} font-size="12" font-weight="500" fill="{MUTED}" '
         f'text-anchor="middle">RUNS OUT OF 10</text>')

title = "Instructions followed by subagents, per layer"
desc = ("By the stored scores, subagents followed the instruction from every file, memory and skill layer in ten of ten runs "
        "and the session-start hook instruction in none.")
svg = (f'<svg viewBox="0 0 800 {h}" xmlns="http://www.w3.org/2000/svg" role="img" '
       f'aria-labelledby="fig3-subagents-title fig3-subagents-desc"><title id="fig3-subagents-title">{title}</title>'
       f'<desc id="fig3-subagents-desc">{desc}</desc>{"".join(b)}</svg>')
(HERE / "fig3-subagents.html").write_text(
    '<!DOCTYPE html>\n<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, '
    f'initial-scale=1.0"><title>{title}</title><style>body{{margin:0;background:#f5f5f5;padding:2rem}} '
    '.diagram-container{width:100%;overflow-x:auto} svg{width:100%;min-width:800px;display:block} '
    '@media print { svg{min-width:0} }</style></head><body><div class="diagram-container">\n'
    f'{svg}\n</div></body></html>\n')
print("fig3-subagents.html", {c: sum(r["subagent_score"] == "followed" for r in by[c]) for c, _ in ROWS})
