# Where an AI agent's rules belong (2026-12)

Technical report: [`../../reports/2026-12-agent-context-placement-skills-rarely-loaded-before-routine-actions.pdf`](../../reports/2026-12-agent-context-placement-skills-rarely-loaded-before-routine-actions.pdf)
([German](../../reports/2026-12-agent-context-placement-skills-rarely-loaded-before-routine-actions_de.pdf); HTML in `report/`).

The study counted how often Claude Code loaded the matching skill before routine actions in one
developer's real sessions: before 9 of 159. It also built a procedure of five questions that decides where
an instruction belongs, and measured how well two models agree when they apply it. It is a pilot study of
one setup, and the procedure missed its own decision rule. The report was corrected in January 2027 after
an audit.

## Contents

| Path | What it is |
|---|---|
| `loading-counts.csv` | Loading counts per kind of action, from the first edition to the corrected result |
| `rating-counts.csv` | How often the two raters gave which pair of answers, for 45 units in each of four rounds |
| `recount.py` | Recomputes the main numbers from the two tables; standard library only: `python3 recount.py` |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `decision-rule.md` | Goal and decision rule in English translation, with a note on when they were written |
| `guideline-v1.md` to `guideline-v3.md` | The rated guideline versions, verbatim. v3 cites outdated counts (2 of 91, 9 of 78); the corrected ones are 2 of 76 and 5 of 65 |
| `rater-instructions.md` | The instructions to the raters |
| `scripts/` | The study scripts, see below |
| `report/` | Report as HTML |

## Columns of `loading-counts.csv`

Each pair of columns is one step of the correction. Only interactive sessions count.

| Column | Meaning |
|---|---|
| `action` | `commit`, `ticket` (file or claim one), `skill_file` (edit), `instruction_file` (edit) |
| `first_edition_cases`, `first_edition_loaded` | Cases and loads in the first edition |
| `surviving_cases`, `surviving_loaded` | The same rule on the transcripts that still existed in January 2027 |
| `first_match_action`, `first_match_help`, `first_match_other_text` | What the first text match was: a real action, a help call, or quoted text |
| `distinct_actions`, `distinct_loaded` | First real action per session, copies of a session counted once |
| `study_session_cases`, `study_session_loaded` | Of these, from the session that ran the study |
| `cases`, `loaded` | Corrected result without that session |
| `help_read_before_action` | Tickets only: cases in which the agent had called up the command's help before |

## Columns of `rating-counts.csv`

Each of the four aspects is counted on its own, so the 45 units of a round appear once under every aspect.

| Column | Meaning |
|---|---|
| `sample`, `condition`, `guideline` | `dev`, `holdout` or `test3`; file shown or text only; guideline version |
| `aspect` | What was rated: `place`, `layer` (portable or machine-specific), deciding `question`, or `unsure` flag |
| `source` | For `place` only, where the units come from: `global` file, `project` file or `skill` |
| `opus`, `sonnet` | The answer of Claude Opus 5.5 and of Claude Sonnet 5.5 |
| `same_place` | For `place` and `question`: whether the raters chose the same place |
| `units` | Number of units with this combination |

## Scripts

They keep their German file names and need the private transcripts or instruction files of a machine.

| Script | Task |
|---|---|
| `befolgung.py` | Skill loading, first edition |
| `nachzaehlung.py` | Recount for the corrected edition |
| `hook_hinweis.py` | What followed a hook message at commits, first edition |
| `inventar.py` | Size and machine-specific lines of skills and instruction files |
| `stichprobe.py`, `stichprobe_test3.py` | Draw the samples |
| `uebereinstimmung.py` | Agreement of two raters |

In `inventar.py` and `stichprobe.py`, personal names and one private folder are removed, so they would not
give exactly the study's counts on the original machine. The edited scripts were checked for loading, not
with new runs.

## Withheld

- The session transcripts. They are private conversations. Only counts per kind of action are public, so
  the interval that resamples whole sessions (2–10 %) cannot be recomputed here. `recount.py` prints a
  Wilson interval instead, which treats the cases as independent.
- The counts of the two other arms, the hook and the headless sessions stand only in the report. Most
  headless transcripts no longer exist.
- The texts of the 135 units and the raters' notes. They quote private instruction files.
- The single ratings. Only the counts above are public. Two kinds of results can therefore not be recomputed
  here. One is every comparison between the two conditions of `test3`: each rater kept 38 of 45 places, and all
  four ratings agree on 34 of 45 units. The other is which units were rated machine-specific.
- The order of the units. The interval for the same place on `test3` with the file shown starts at 0.78 in the
  report. `recount.py` prints 0.80, because the order of the units changes the random draw.
- The inventory per skill and the debate transcript. They name private paths and projects.
