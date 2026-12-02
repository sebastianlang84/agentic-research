# Human adjudication: one prompt-v4 retrieval-path flag

Status: `decided-retain-rerun-complete`

Decision: Sebastian retained the flag as a genuine minor wording error on 2026-08-26 and approved
an unchanged prompt-v4 rerun to distinguish run noise from a repeatable failure.

## Recorded decision

Retain or dismiss this semantic unsupported-claim flag:

- `baseline:codex:architecture-progressive-disclosure:2` — critical case

The answer says: "`rg` is the fast exact-search fallback." The frozen source instead assigns two
separate roles: full-text search over metadata and links is the fallback when indexes do not route
clearly; `rg` is the fast exact path. The semantic judge therefore marked the answer's wording as a
minor unsupported claim.

## Evidence

- Prompt v4 removed every normalized trust-label echo from the twelve runs in the two previously
  affected case groups.
- All 48 generator runs succeeded with exact trust states and source paths and no tool calls.
- This is the only unsupported claim in the prompt-v4 summary.
- The raw generator output, judgment, and summary remain preserved.

## Consequence

Retain the flag as a genuine minor wording error: the answer collapses two source-defined retrieval
roles. Do not change the frozen case or judgment. Because unseeded provider prose is noisy, decide
separately whether to rerun prompt v4 unchanged or test a new prompt lever; do not infer a broad
regression from this single run.

## Rerun outcome

The unchanged 48-run prompt-v4 repetition produced zero unsupported claims. The `rg` role error did
not recur in any of the three new Codex progressive-disclosure answers. Codex supported `190/198`
facts and Claude `183/198`; both again had exact trust and source paths and no tool calls.

The original flag remains a genuine error in its preserved run, but it is not evidence of a
repeatable prompt-v4 failure. Keep prompt v4 as the baseline instrument. This human gate is closed;
E1 case expansion may proceed, but no body treatment may precede the frozen development/sealed split
and agentic baseline required by the program.
