# Do AI code review errors recur across drafts of the same task? (2026-12)

Technical report: [`../../reports/2026-12-ai-code-review-errors-recurred-across-drafts-in-a-pilot-study.pdf`](../../reports/2026-12-ai-code-review-errors-recurred-across-drafts-in-a-pilot-study.pdf)
([German](../../reports/2026-12-ai-code-review-errors-recurred-across-drafts-in-a-pilot-study_de.pdf); HTML in `report/`).

GPT-6.3 Astra attempted ten maintenance tasks six times each. Fresh sessions of the same model
reviewed every draft under three procedures: change only (A), with source excerpts (B), and with
each objection of A checked against those excerpts (C). The recurrence analysis is exploratory. One
task accounts for 22 of the 29 false objections, so the numbers describe these cases only.

## Contents

| Path | What it is |
|---|---|
| `cases.csv` | One row per draft and procedure: acceptance, findings, false objections, repair time, tokens, time |
| `objections.csv` | Objections under procedure A, counted by draft, review and judgment; false ones of the weekly chart task also by assumption |
| `matrix.csv` | Data behind Figure 4: what the first review of each draft raised, found or missed |
| `recurrence.csv` | Recurring defects of tasks 1 to 8 and how many drafts had them reported |
| `recount.py` | Recomputes the main numbers from the tables above; standard library only: `python3 recount.py` |
| `recurrence.py`, `make_figures.py` | Produced the tables and figures from the private records; they do not run from this copy |
| `report/` | Report as HTML |

In `cases.csv`, `case` is series pair, test tools (old or new) and task number. `automatic` means
accepted by review and tests, `screened` accepted with no known defect, `new_escapes` defects let
through that A had stopped, `fresh` newly processed input tokens and `wall` seconds.

## Withheld

The application, task texts, drafts, source excerpts, review transcripts and the reasons for each
judgment, because they contain code from a private repository. The tests of the two smaller
experiments build on the same code and are withheld too. The judgments can therefore not be checked
from this copy; the counts derived from them can.
