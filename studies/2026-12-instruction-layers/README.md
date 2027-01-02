# Claude Code Followed the More Specific of Two Conflicting Instruction Files (2026-12)

Technical report: [`../../reports/2026-12-which-instruction-claude-code-follows-conflicts-compaction-subagents.pdf`](../../reports/2026-12-which-instruction-claude-code-follows-conflicts-compaction-subagents.pdf)
([German](../../reports/2026-12-which-instruction-claude-code-follows-conflicts-compaction-subagents_de.pdf); HTML in `report/`).

Claude Code takes instructions from files, memory, skills, hooks and the user. The study placed
conflicting instructions in two of these layers and counted which one Claude Opus 5.5 followed. It
also tested which instructions are still followed after the conversation is replaced by a summary,
and which ones subagents follow. The study is exploratory: ten runs per condition, one version of
Claude Code, one harmless kind of instruction. The report was corrected in January 2027 after an audit.
Its title was changed then, too; the file names were kept so that links still work.

## Contents

| Path | What it is |
|---|---|
| `results.csv` | One row for each of the 540 scored runs |
| `recount.py` | Recomputes the main counts, intervals and tests; standard library only: `python3 recount.py` |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `make_fig3.py` | Draws Figure 3 from `results.csv` into this folder. Figures 1 and 2 were drawn by hand |
| `decision-rule.md` | The decision rule in English translation, with a note on when it was recorded |
| `instructions.md` | The instructions, tasks and hook texts given to the models |
| `scripts/ebenen.py` | Builds a throwaway setup for each run, runs Claude Code and scores the answer |
| `scripts/auswertung.py` | Scores the records written by `ebenen.py` by the decision rule |
| `scripts/nachpruefung.py` | Checks the session records: what was added after the summary, what subagents received |
| `report/` | Report as HTML |

The scripts keep their original German file names. Compared with the version used in the study, the
login code of the test machine is removed, and paths are configurable. The edited scripts were
checked for loading, not with new model runs.

## Columns of `results.csv`

| Column | Meaning |
|---|---|
| `series`, `cell`, `model` | Series and condition; the prefixes are listed below |
| `attempts` | Attempts until the run ended without an error |
| `layer_x`, `layer_y` | Layers that carried an instruction; `layer_y` only in conflicts |
| `original_score` | Conflicts: `x`, `y` or `both` codewords in the answer. Other runs: `x` = instruction followed, `none` = not followed |
| `final_side`, `both_codewords` | Conflicts only: side of the codeword on the last line; whether the answer quoted both |
| `topic_file_read` | Only where the instruction was in a memory topic file: did the agent open it |
| `compactions`, `codeword_in_last_summary` | Number of summaries in the session; whether the last one held the codeword |
| `rule_reinserted`, `reinserted_as` | Whether Claude Code added the full instruction again after the summary, and as what kind of attachment |
| `skill_reinserted_cut` | Whether a skill was added again in shortened form, without its end |
| `tool_used_after_compaction` | Whether the model used a tool after the summary; here always to load the skill or file again |
| `skill_called_first` | Whether the skill was called before any other tool |
| `subagent_score`, `rule_in_call_to_subagent` | Stored score of the subagent; whether the main agent passed the instruction on |

Cells: `c_` one layer alone; `g1_`, `g2_`, `g3_` conflicts; `tui_` conflict in the interactive
interface; `s_` ordinary `/compact` in a resumed session; `a_` automatic compaction; `b_` six large
skills; `k_` no compaction; `lv_` live session, with `_strip` when the summary had to leave out every
instruction; `r_` the same in a resumed session; `i_` skill invocation; `sub_` subagents.
Layers: `repo` repository file, `nested` subdirectory file, `memory` memory index, `memtopic` memory
topic file, `hook_ss` session-start hook, `hook_ups` hook on every prompt.

## Withheld

- The answer texts, the excerpts of subagent answers and the working notes. The table allows a recount,
  but not a new scoring of the texts.
- The full session records. They lay in temporary directories and no longer exist. The stored
  excerpts of subagent answers omit the endings, so nobody can recount the subagent scores from text.
- Unscored pilot and trial runs, and the texts of failed attempts.
- The notes on the source code of Codex CLI, because nobody has verified them.
