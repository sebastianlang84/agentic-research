# Who should review code from Opus 5.5 sessions? (December 2026, main report corrected January 2027)

Two technical reports belong to this study. Both are in English with a German translation. The main report
was corrected in January 2027 after an audit. The pilot report is still the edition of December 2026 and has not
been revised.

| Report | Stages | Question |
|---|---|---|
| [Who Should Review Code Written by Claude Opus](../../reports/2026-12-who-should-review-code-written-by-claude-opus.pdf) ([German](../../reports/2026-12-who-should-review-code-written-by-claude-opus_de.pdf)) | 1, 2 | Pilot: self-review, fresh Opus, fresh Fable 5.2 and fresh GPT Sol on known defects |
| [Model Judges Rate More of Claude Fable's Review Findings Real Than Claude Opus's](../../reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus.pdf) ([German](../../reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus_de.pdf)) | 3, 4 | Fresh Opus against fresh Fable on 25 commits with an Opus co-author line, rated by two model judges |

The working files (plans, briefs, comments in scripts) are in German.

## Recompute the main numbers

```
python3 recount.py
```

It needs Python 3 and no packages. It reads `results.tsv` and prints hits, mean differences, standard
deviations, 95% intervals, p-values, verdict counts and costs of stages 1 to 4. This checks the
arithmetic from the published sums. It cannot check the hit scores and verdicts behind the sums,
because those are withheld. The table also holds the later scoring of stage 2. Where it
differs from the pilot PDF, the appendices of the main report give the current account of stages 1 and 2.

`results.tsv` has one line per analysis, with these columns:

| Column | Meaning |
|---|---|
| `stage` | 1 to 4; `2 rescored` is the later scoring of stage 2 with a sharpened hit rule |
| `scorer` | the model that scored or judged |
| `quantity`, `subset`, `arm_or_contrast` | what was summed, over which cases, for which reviewer or difference |
| `n` | number of cases, commits or runs |
| `sum`, `sum_sq` | sum and sum of squares; for a difference, over the per-case differences |

## When the rules were written

None of this is a preregistration. The plans state at the top what the repository history proves.

- **Stages 1 and 2:** the concrete stage-2 rule was committed together with the results. A draft from
  before all runs has only its basic idea. All readings of that rule are exploratory.
- **Stage 3:** plan, gates, tests and the consequence for the house rule were committed before the first run.
- **Stage 4:** the design replaced the stage-3 plan. The judge brief was committed before the 20 commits
  of the full test were reviewed. No record shows that the statistical test was chosen before the runs.
  The later-fix flag, the authorship labels and the judge audit came after the first review of the report.

## Contents

| Path | What it is |
|---|---|
| `results.tsv`, `recount.py` | Aggregated results and the script that recomputes the reported numbers |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `plan-draft-section-c.md` | First draft of the idea, 25 November 2026 (excerpt) |
| `plan.md` | Plan, rules, known weaknesses and log of stages 1 and 2 |
| `plan-stufe3.md`, `plan-stufe3-changes.md` | Plan of stage 3 as committed before its runs, and what changed afterwards up to stage 4 |
| `briefs/allgemein.md`, `briefs/gezielt.md` | General and targeted review question |
| `aufbereitung-brief.md` | Instructions for preparing the stage-3 cases |
| `bewertung-brief.md`, `bewertung-brief-s2.md`, `bewertung-brief-v2.md`, `bewertung-brief-s3.md` | Instructions to the scorers |
| `richter-brief-v.md` | Instructions to the two judges of stage 4 |
| `lauf.py`, `alle.sh`, `block-s2.sh`, `block-s3.sh`, `voll-v.sh` | Start the reviewer runs of the stages |
| `blind.py`, `bewerte-s3.sh`, `vortest-v.py` | Export reports under random labels, start scoring, count verdicts |
| `neutral.py` | Removes phrases that reveal the arm; added on 8 December 2026, after the first scoring of stage 3 |
| `auswertung.py`, `neubewertung-v2.py`, `stufe3-zaehle.py`, `block1-auswertung.py`, `s3-fn-auswertung.py` | Counts and estimates of stages 1 to 3 |
| `make_results.py`, `laterfix.py` | Build `results.tsv` from the private data |
| `stage4-sensitivity.py`, `authorship/` | Later checks of stage 4: later-fix flag, authorship labels, judge audit |
| `faelle/A-nightshift/` | Stage-1 case A, from a public repository: task, diffs, replacements, finding |
| `report/` | HTML of the main report in English and German; HTML of the pilot report in English, its figures 1 to 3 and two model reviews of it, all as of December 2026 |

## What is missing, and why

- **Cases:** stage-1 cases B and C, all cases of stages 2 and 3 and the 25 commits of stage 4 come from
  private repositories. Their code, diffs, tasks, commit ids and case notes stay private.
- **Single results:** review reports, single scores and verdicts, keys and session logs quote that code.
  Only sums are published. The private material is kept.
- **Draw of the 25 commits:** the ordered pool and the selection code were not kept. The draw cannot be repeated.
- **Cost script and a batch script of stage 3** and the internal reviews of the reports are left out.
- **Paths:** local paths were shortened, and session ids were moved out of `lauf.py`.

All scripts except `recount.py` and `sample_size.py` are therefore here for reading. They expect the withheld folders and the
local reviewer harness (`~/.agents/skills/using-harnesses`).

## Licences

Scripts are MIT. Plans, briefs, the table and the reports are CC BY 4.0.
