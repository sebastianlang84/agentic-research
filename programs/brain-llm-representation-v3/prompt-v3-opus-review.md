# Opus review: prompt-v3 trust contract

Date: 2026-08-26. Model: `claude-opus-5`, high effort, read-only.

## Confirmed findings

- Do not publish the normalized label ladder in the generating prompt; it can reward label echoing
  and recreate the v2 artifact.
- Aggregate trust over all supplied `CONTEXT` files, not model-selected `sourcePaths`, so trust and
  path accuracy remain independent.
- Give `not-applicable` a positive metadata-absence meaning; do not make an unverified state the
  fallback when evidence is missing.
- Increment the prompt version and use a new output path; mixed prompt versions must not resume into
  one file.
- Add a regression assertion that the prompt names no normalized trust labels, then smoke both
  providers before the full rerun.

The adopted sentence is:

> Report the least trusted state that the CONTEXT files themselves declare through status or
> verification metadata, and use not-applicable only when no CONTEXT file declares either.

## Deferred findings

- A golden full-prompt hash would make harmless formatting changes expensive; prompt version, frozen
  case digest, anti-leak assertions, and persisted prompt hashes already expose drift.
- Empty-context trust scoring is not used by the oracle summary. Repair it only before a future
  summary combines empty and full context arms.
- Broader multi-file state combinations need dedicated cases before they enter the corpus; the
  current eight cases each supply one draft file.

## Verification outcome

Prompt v3 passed the two-provider smoke and 48/48 full runs with exact deterministic trust and paths,
zero tools, and no provider failures. Four prose repetitions of normalized trust labels remain
pending in `adjudication-prompt-v3.md`.
