# Does an AI find more code defects with lessons from earlier runs? (2026-12)

Technical report: [`../../reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects.pdf`](../../reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects.pdf)
([German](../../reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects_de.pdf); HTML in `report/`).

Claude Opus 5.6 condensed 105 earlier findings into 28 lessons and then searched 12 later snapshots
of three applications for defects, once without and once with the lessons. GPT-6.3 Astra judged every
finding without knowing which kind of run had produced it. This is a pilot study with one run per
snapshot and assignment. Each run could report at most five findings, and every run without lessons
reached that limit. The study cannot decide whether lessons help. The report was corrected on
2026-12-31 after an audit; the first version overstated what the judge's count shows.

## Contents

| Path | What it is |
|---|---|
| `results.csv` | One row per run: findings reported, judgments, exclusions, length of the assignment, time and cost |
| `recount.py` | Recomputes the findings, the cost and duration per run and Table 2; standard library only: `python3 recount.py` |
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
