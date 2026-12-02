# Memory tool prompt accuracy

## Goal

Improve pi-memory prompt metadata and turn injection so agents retrieve and write durable memory only when appropriate.

## Target behaviors

- Use `memory_search` when prior durable decisions, preferences, project history, or workflow context materially affect the answer.
- Avoid `memory_search` for purely local file/code questions.
- Use `memory_save` for durable facts/preferences/decisions/progress snapshots.
- Use `memory_save_todo` for persistent actionable work.
- Use `memory_save_handoff` only for genuine context-loss or agent-transfer scenarios.

## Guardrails

- No low-information scratch memories.
- No handoff for ordinary progress notes.
- Current user instruction overrides older memory.

## Loop

Run the fixed cases, score trigger precision/recall and write-type accuracy, change one prompt lever, rerun, and log in `results.tsv`.
