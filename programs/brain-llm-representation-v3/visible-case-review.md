# Visible E1 case review

## Frozen inputs

- Brain commit: `99524ad4a8eb8c67976f31aa23652e822072c6fd`
- Author: `codex/gpt-5.6-sol`
- Reviewer: `claude-code/claude-opus-5`
- Claude Code: `2.1.245`
- Review effort: `high`
- Pre-review case SHA-256: `79f17ded5d0b5d76b29d8a5a17c1b819acc1d621a46fc996b8bc03a3f23ccf47`
- Final case SHA-256: `88b9978f1019e1ce83e53741632d0f315077ba95ad96703ac022994de2c8d508`

The single preregistered review round checked every referenced file at the pinned commit for
atomicity, explicit support, duplication, scope, question leakage, trust, criticality, retrieval
paths, and literal `rg` terms. The reviewer could read sources and run read-only Git commands but
could not edit the instrument.

## Confirmed findings and closure

1. Compound required facts occurred in all six cases. They were split into independently judgeable
   claims; no new source claim was introduced.
2. The Claude interactive status-line surface was documented, not observed locally. The question
   now says `recorded`, and the fact names the documented contract.
3. The Graphiti question disclosed that the verdict was `defer`. The question now asks for the
   verdict without naming it.
4. One verification `rg` term did not literally occur because of Markdown backticks. It now uses
   the exact surviving phrase from the pinned file.

The non-blocking ambiguity around a `defective metric` was also removed. The broad measured-loop
retrieval term was replaced with a discriminating literal phrase. No second semantic review was
run: the agreed one-round reviewer found the defects, and the author applied only source-preserving
mechanical splits and the named corrections.

## Gates

- `validate.ts`: 6 answer cases, 6 retrieval cases, all selected paths present at the pinned commit
- Repository tests: 37/37 passed after correction
- Baseline did not exist when the final digest was frozen
