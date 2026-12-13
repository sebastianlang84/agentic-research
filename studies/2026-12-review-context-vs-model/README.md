# Who should review Opus 5.5 work: fresh context or another model? (2026-12)

Technical report: [`../../reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus.pdf`](../../reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus.pdf)
(HTML in `report/`). It answers the model question on 25 random commits with an Opus co-author
line, rated by an Opus and a Fable judge.

Earlier pilot report (stages 1 and 2): [`../../reports/2026-12-who-should-review-code-written-by-claude-opus.pdf`](../../reports/2026-12-who-should-review-code-written-by-claude-opus.pdf).

The study compares reviewer arms on changes written by Opus 5.5: Opus reviewing its own change in
its authoring context, Opus with a fresh context and a targeted review question, Fable 5.2 fresh,
and GPT Sol fresh. Stage 1 used planted defects in three changes; stage 2 used natural defects
from later fix commits. Working notes (plan, briefs) are in German; the report is in English.

## Contents

| Path | What it is |
|---|---|
| `plan.md` | Goal, frozen design, decision rules, known weaknesses and log (German) |
| `briefs/allgemein.md`, `briefs/gezielt.md` | The general and the targeted review question |
| `bewertung-brief.md`, `bewertung-brief-s2.md` | Briefs for the blind scorers, stage 1 and 2 |
| `lauf.py` | Runs one or all reviewer cells; writes to `laeufe/` (not published) |
| `blind.py` | Exports anonymised reports for blind scoring and imports the scores |
| `auswertung.py` | Aggregates hits, false findings, tokens and cost per cell |
| `alle.sh`, `block-s2.sh` | Batch scripts for stage 1 and the stage-2 block |
| `faelle/A-nightshift/` | Stage-1 case A from a public repository: task, clean/planted/reviewed diff, replacements, finding |
| `report/` | Report HTML, figures 1-3, and the two Fable 5.2 reviews of the report |

## Withheld

- For the main study (stage 4): the 25 commits and their diffs (private repositories), all
  review reports, judge verdicts, per-commit scores and the scripts that ran them (they contain
  local paths); the report gives the aggregates.

- Cases from private repositories: stage-1 cases B (MacroLens) and C (Brain), all stage-2 cases
  (Market Digest, `faelle2/`), their candidate lists and the planting/expectation notes.
- All runs (`laeufe/`), blind-scoring exports and scores (`bewertung/`), scoring keys, result
  JSON files, logs, the pre-study of old review runs, the plan review and the dated analysis
  notes. The report gives the aggregated numbers.

The scripts therefore do not run end to end from this copy: they expect the withheld case
folders and the reviewer harness of the working setup (`~/.agents/skills/using-harnesses`).
