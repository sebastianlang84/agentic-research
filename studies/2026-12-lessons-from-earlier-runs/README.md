# Does an AI find more code defects with lessons from earlier runs? (2026-12)

Technical report: [`../../reports/2026-12-ai-found-no-more-code-defects-with-lessons-from-earlier-runs.pdf`](../../reports/2026-12-ai-found-no-more-code-defects-with-lessons-from-earlier-runs.pdf)
([German](../../reports/2026-12-ai-found-no-more-code-defects-with-lessons-from-earlier-runs_de.pdf); HTML in `report/`).

Claude Opus 5.6 condensed 105 earlier findings into 28 lessons and then searched 12 later snapshots
of three applications for defects, once without and once with the lessons. GPT-6.3 Astra judged every
finding without knowing which kind of run had produced it. This is a pilot study with one run per
snapshot and assignment. Each run could report at most five findings, and runs without lessons almost
always reached that limit. The study found no sign of a benefit and cannot decide whether lessons help.

## Contents

| Path | What it is |
|---|---|
| `results.csv` | One row per run: findings reported, judgments, exclusions, length of the assignment, time and cost |
| `recount.py` | Recomputes the numbers of the results section; standard library only: `python3 recount.py` |
| `make_figures.py` | Draws the three figures from `results.csv` into this folder: `python3 make_figures.py` |
| `judge-assignment.md` | The assignment for the judge, in English translation and in the German original |
| `report/` | Report as HTML |

In `results.csv`, `lessons` tells the two runs of a snapshot apart. `excluded_date` counts findings
left out because they were true only on the day of the run, not on the date of the snapshot.
`cost_usd` is the list price of the run without the shared notes about the snapshots, which cost $6.44 in
total.

## Withheld

The code of the applications, the findings, the lessons, the reasons for each judgment, the study plan
and the transcripts, because they describe private code. The judgments can therefore not be checked
from this copy; the counts derived from them can.
