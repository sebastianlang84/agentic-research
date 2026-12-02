# Experiment template

Copy this into a new `programs/<program-id>/program.md` and specialize it.

## Goal

What behavior should improve?

## System under test

- Source repo:
- Prompt/context files:
- Model/provider:
- Tools/skills enabled:

## Hypothesis

Changing exactly this lever should improve exactly this metric because ...

## Fixed inputs

- Corpus repos:
- Cases file:
- Harness:
- Baseline commit/version:

## Metrics

Primary:

Secondary:

Guardrails:

## Loop

1. Record baseline.
2. Change one lever.
3. Run fixed cases.
4. Score.
5. Classify fixes/regressions.
6. Log result.
7. Keep/discard.

## Acceptance criteria

Keep only if ...

## Result log format

```text
date	run_id	system_under_test	variant	cases	primary_score	secondary_scores	status	notes
```
