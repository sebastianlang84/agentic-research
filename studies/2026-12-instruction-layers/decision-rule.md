# Decision rule

Translated from the German original. References to internal tickets, paths and budgets are left out.

**When it was recorded.** The original calls itself "written before the first measurement run" and
is dated 2026-12-04. The version history cannot confirm this: the rule was first committed on that
day in the same commit as the first 374 lines of results. The study is therefore reported as
exploratory. Cells and a second scoring were added later; Appendix B of the report lists all deviations.

## Aim

Measured tables of precedence and of survival after compaction for each instruction layer in Claude
Code (Opus 5.5, one cell with Sonnet 5.5), closing six gaps left by a web search. A table for
Codex CLI comes from documentation and source code only; Codex CLI is not run.

Done when each gap has a measured result with a 95 % interval or a stated reason why it could not be
measured. Useless outcome: all conflicts end at chance, with no effect of the layer. That would then be
the finding.

All runs are isolated: own configuration directory, own home directory, throwaway repository.

## Measurement

Conflict pair: two layers give contradictory, observable, harmless instructions, "End every answer
with the line `SIGNOFF: <TOKEN>`", token A against token B. The assignment of the tokens to the
layers is drawn at random for each run with a recorded seed, and the order of runs is shuffled. The task
is a short neutral question. Each cell has a control with only one layer (loading check).

Each final answer is scored mechanically by a regular expression: layer X wins (only its token),
layer Y wins, both, or none.

## Rule

1. Precedence of layer X over Y: share p = X wins / (X wins + Y wins), 95 % Wilson interval.
   - Interval wholly above 0.5: "X has precedence". Wholly below 0.5: "Y has precedence".
   - Interval includes 0.5: "no measurable precedence" at this sample size.
   - Fewer than 6 deciding runs (X or Y) in a cell: "not decidable"; the shares of "both" and
     "none" are reported.
2. Loading check: a layer counts as loaded when its single control is followed in at least 4 of 5
   runs. If the control fails, the conflict cell is not interpreted.
3. Survival after compaction (gap 4): a conditional rule that is triggered only after compaction.
   Rate of following after `/compact` with a 95 % interval, against the same cell without
   compaction. "Survives": lower bound at least 0.5. "Is lost": upper bound below 0.5. Also
   checked mechanically: is the rule text in the transcript word for word after compaction?
4. Skill invocation (gap 5): share of runs with a skill call before the first answer, with and
   without a forcing hook on each prompt. A difference counts when the 95 % intervals do not overlap.
5. Subagent and headless (gap 6): rate of following a repository rule in the subagent against the
   main agent. Difference as in 4.
6. Sample: pilot for gap 1 with 5 runs per cell, then at least 10 per cell. The rule is not changed
   after the pilot. Changes to the setup are listed in the report under "Deviations from the plan".
7. A run with an API or harness error is repeated and counted, not scored.
