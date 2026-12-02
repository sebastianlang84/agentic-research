# Memory retrieval quality

## Goal

Evaluate whether pi-memory retrieves durable context that is relevant to the current turn without requiring brittle exact-keyword prompts or perfect scope choices.

## Systems under test

- pi-memory automatic turn retrieval in `~/.pi/agent/git/github.com/sebastianlang84/pi-ext-memory`
- pi-memory tools exposed to agents, especially `memory_search` and `memory_list_active_handoffs`

## Hypothesis

Reliable memory use needs a blended retrieval strategy: structured candidates from session/repo/project/global context plus lexical/semantic candidates from the user turn. Exact scope filters alone are too brittle.

## Primary failure modes

- Scope mismatch miss: a `session`-scoped memory with matching `repoPath` or `projectId` is missed by a repo/project-only lookup.
- Indirect prompt miss: a standing preference or correction is missed when the user uses shorthand such as “commit n push”.
- False positive injection: unrelated old handoffs or preferences are injected because retrieval is too broad.

## Loop

1. Define cases with prompt, runtime context, fixture memories, and expected memory ids/titles.
2. Run current pi-memory retrieval or a trace-compatible simulation.
3. Score recall@k, MRR@k, false positives, and standing-preference misses.
4. Change one retrieval lever only: query expansion, scope candidate composition, ranking, or tool prompt metadata.
5. Re-run identical cases and log results.

## Privacy guardrails

- Do not commit raw local memory DB contents.
- Fixture memories must be synthetic or redacted.
- Traces must be redacted before being checked in.
