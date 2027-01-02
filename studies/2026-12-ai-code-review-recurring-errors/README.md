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
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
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

## Corrected edition, January 2027

Run `python3 recount.py` here to recompute the main counts, repair shares and random allocation check. To check the concentration of changes, sum `added` and `lost` in the B rows of `cases.csv` ending in task 09 or 10. For the restricted recurrence count, omit the four B-only rows of `recurrence.csv` and count zeros in `flagged_A`. The origin column records which reviews mentioned each defect and whether an independent probe also revealed a persistent miss. The count of 39 gains on defect types mentioned only by B requires withheld cross-review matches across all tasks.

* `plan.md` and `review-comparison.md` document the testing plan and the comparison rules. Read [the timeline](timeline.md) for what was recorded when. The public plan omits a private revision and a private link; both documents omit the date of the commission.
* `compare_review.py` contains the added review instructions and objection checks. `compare_check.py` contains controls. They are source documentation only. They import private workflow modules and cannot run here.
* `policies.csv` breaks down costs and outcomes by procedure, phase and subgroup. These groups overlap. `systems.csv` gives the testing comparison in Appendix C. Use the rows marked all and divide wall time by retained changes.
* `adjudicators.csv` joins to `cases.csv` by position. The coordinator made the initial judgments on 35 drafts. Sessions that inherited its conversation judged the other 25. Seven earlier records had subsequent checks by those sessions. Their objection labels and matches did not change in those checks. No independent reference was available.
* B added both excerpts and instructions. The list includes defects known only through B, so the counts do not measure an improvement in detection. Problems include unrelated test limit changes.

Additional processing and audit scripts depend on internal records and paths. The detailed adjudication rules and outcome notes name private sources. The smaller experiments’ result files, identifiers and test data are also withheld. This export excludes all of those materials, including partially redacted versions, and all individual decisions, prompts containing tasks and raw logs.
