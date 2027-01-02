# Does an AI find more code defects with lessons from earlier runs? (2026-12)

Technical report: [`../../reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects.pdf`](../../reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects.pdf)
([German](../../reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects_de.pdf); HTML in `report/`).

Claude Opus 5.6 condensed 105 earlier findings into 28 lessons and then searched 12 later snapshots
of three applications for defects, once without and once with the lessons. GPT-6.3 Astra judged every
finding without knowing which kind of run had produced it. This is a pilot study with one run per
snapshot and assignment. Each run could report at most five findings, and every run without lessons
reached that limit. The study cannot decide whether lessons help. The report was corrected on
2026-12-31 after an audit; the first version overstated what the judge's count shows. The edition of
January 2027 lists all corrections.

## Contents

| Path | What it is |
|---|---|
| `plan.md` | Plan and decision rule in English translation, with a note on when each part was written |
| `assignments.md` | The assignment for writing the lessons, the 12 general lessons, and how the search assignment was put together |
| `judge-assignment.md` | The assignment for the judge, in English translation and in the German original |
| `results.csv` | One row per run: findings reported, judgments, exclusions, length of the assignment, time, cost and tokens |
| `recount.py` | Recomputes Tables 1 and 2 and the numbers in the text that follow from them; standard library only: `python3 recount.py` |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `make_figures.py` | Draws the three figures from `results.csv` into this folder: `python3 make_figures.py` |
| `report/` | Report as HTML |

In `results.csv`, `lessons` tells the two runs of a snapshot apart. `excluded_date` counts findings
left out because they were true only on the day of the run, not on the date of the snapshot.
`cost_usd` is the list price of the run without the shared notes about the snapshots, which cost $6.44 in
total. `tokens` adds input, output and cached tokens.

Of the three applications, one (`maintenance`) is the public tool
[Nightshift](https://github.com/sebastianlang84/nightshift). The other two are private.

## Withheld

The code of the two private applications, the findings of all runs, the 16 lessons about single
applications, the notes about the snapshots, the reasons for each judgment and the transcripts, because
they describe private code. The judgments can therefore not be checked from this copy; the counts
derived from them can.
