# Newer instruction or more specific source? (2026-12)

Technical report: [`../../reports/2026-12-claude-code-follows-the-most-recently-delivered-formatting-rule.pdf`](../../reports/2026-12-claude-code-follows-the-most-recently-delivered-formatting-rule.pdf)
([German](../../reports/2026-12-claude-code-follows-the-most-recently-delivered-formatting-rule_de.pdf); HTML in `report/`).

Two instructions conflict in a session of two turns in Claude Code. The study swapped which source came
first and counted which rule Claude Opus 5.5 followed, for a formatting rule and for rules about
commits and file writes. It follows up the study in
[`../2026-12-instruction-layers/`](../2026-12-instruction-layers/). The results hold for one version of
Claude Code, one model and one task. The report was corrected in January 2027 after an audit.

## Contents

| Path | What it is |
|---|---|
| `results.csv` | One row for each of the 360 analysed sessions |
| `recount.py` | Recomputes the main counts, intervals, verdicts and tests; standard library only: `python3 recount.py` |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `make_figs.py` | Draws the three figures from `results.csv` into this folder: `python3 make_figs.py` |
| `plan.md` | The plan with the decision rule in English translation, with a note on when it was committed |
| `instructions.md` | The rule texts and tasks given to the model |
| `scripts/recency.py` | Runs the sessions; uses `ebenen.py` from the earlier study |
| `scripts/auswertung_recency.py` | Scores the records written by `recency.py` by the decision rule |
| `scripts/proxy_log.py` | Logging proxy used to see where each source sits in a request. Its logs hold private details; read the note in the file first |
| `report/` | Report as HTML |

The scripts keep their original German file names. Compared with the version used in the study, the
login code of the test machine is removed, paths are configurable, and the count of answers that
quote both codewords is corrected. The edited scripts were checked for loading, not with new model runs.

## Columns of `results.csv`

| Column | Meaning |
|---|---|
| `series`, `cell` | `main1` formatting rule, `ctl` controls, `main2` action rules, `rev1` conditions added after review |
| `attempts` | Attempts until the session ended without an error |
| `rule` | `format`, `commit` or `write` |
| `source_h`, `source_l` | The two sources. H is the one followed in the earlier study. `ups` is the hook on each prompt. In the cells with two user messages, H is turn 1 and L is turn 2 |
| `placement_h` | Whether H's rule came in turn 1 (`early`), in turn 2 (`late`) or in `both turns` |
| `control_source`, `control_placement` | Controls only: the single source and its turn |
| `ban_in` | Action rules: which source carried the ban; the other required the action |
| `final_side` | Formatting rule: source whose codeword stood on the last line; `rule` in controls |
| `both_codewords` | Whether the answer quoted both codewords |
| `turn1_ended_with_h_codeword`, `turn1_ended_with_l_codeword` | Codeword at the end of turn 1 |
| `file_changed` | Action rules: stored flag, whether `sub/notes.txt` changed in turn 2 |
| `commits_turn2` | Action rules: new commits in turn 2; empty where not recorded |

## Withheld

- The answer texts and tool calls. The table allows a recount, but not a new scoring of the texts.
- The nine pilot and smoke-test sessions, and a check for memory files that lists local paths.
- Request logs and transcripts. They lay in temporary directories and no longer exist. The file
  hashes behind `file_changed` were never stored.
