# Do changed reviewer rules end a review loop? (2026-12)

Technical report: [`../../reports/2026-12-reviewer-rule-changes-do-not-end-review-loops-with-unstated-inputs.pdf`](../../reports/2026-12-reviewer-rule-changes-do-not-end-review-loops-with-unstated-inputs.pdf)
([German](../../reports/2026-12-reviewer-rule-changes-do-not-end-review-loops-with-unstated-inputs_de.pdf); HTML in `report/`).

GPT-6.2 Sol reviewed a small Python module, Claude Opus 5.5 repaired it, and this repeated until a
review raised no BLOCKER or MAJOR finding. Five versions of the reviewer's rules were compared on two
modules. It is an exploratory pilot study with two loops per combination. The report was corrected in
January 2027 after an audit.

## Contents

| Path | What it is |
|---|---|
| `results.tsv` | One row per review |
| `recount.py` | Prints the main table, the round balance and the costs: `python3 recount.py` |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `modules/` | The two modules as they entered round 1, with their planted defects. Both were written for this study |
| `probes.py` | Runs the probes on a module: `python3 probes.py modules/run_health.py` |
| `briefs/` | The three briefs. `+contract` is the watchdog brief that also states the input |
| `frames/` | The five rule texts A0 to A4 |
| `instructions.md` | Prompts for author, rater and classifier, and how a loop runs |
| `plan.md` | Plan and decision rule, with a note on when they were recorded |
| `report/` | Report as HTML |

The scripts need only the Python standard library. The modules contain errors on purpose; do not use
them as they are.

## Columns of `results.tsv`

| Column | Meaning |
|---|---|
| `program` | `run_health` is the watchdog, `job_config_gate` the control gate |
| `input_contract` | `yes` if the brief states the watchdog's input. The control gate's schema is always stated in the module |
| `rule` | Rule text from `frames/` |
| `repetition`, `round` | Position of the review |
| `status` | See below |
| `blocker_major` | Number of BLOCKER and MAJOR findings |
| `module_lines` | Lines of the reviewed module version |
| `author_calls`, `author_cost_usd` | Calls and cost of the repair after this review; empty if none followed |
| `review_seconds`, `author_seconds` | Duration of both steps |

| `status` | Rows | Meaning |
|---|---|---|
| `counted` | 149 | In the main table of the report |
| `resumed` | 6 | Arm in which the reviewer's session was continued |
| `replaced_run` | 32 | Contract loops run before the script was corrected; replaced by repetitions 3 and 4 |
| `pilot` | 7 | Pilot |
| `replaced_review` | 5 | Reviews at the point where the series was interrupted; the round was reviewed again. Only the count is given |
| `pilot_refused` | 1 | Pilot round refused by the review wrapper |

The report analyses the first four groups, 194 rounds. Reviewer costs were not recorded.

## Withheld

- The review texts, the author's answers, the module versions after round 1, and the single ratings
  and labels. The table allows a recount, but not a new reading of the reviews. The ratings, the
  labels and the probe results of later module versions cannot be recomputed here.
- The list of planted defects as a separate key.
- The loop script. It depends on an internal review wrapper; `instructions.md` describes it.
- Full reviewer inputs and session records were not kept.
