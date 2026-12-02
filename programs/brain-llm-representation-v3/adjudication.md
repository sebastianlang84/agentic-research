# Human adjudication: six v2 normalized trust-label flags

Status: `decided`

## Decision

Sebastian dismissed all six flags as a harness-contract artifact on 2026-08-26. Preserve the raw
v2 judgments and the v3 contract repair; none of the six counts as a semantic unsupported claim.

## Decision requested

Dismiss all six v2 unsupported-claim flags as a harness-contract artifact, or retain any named flag
as a semantic unsupported claim.

## Evidence

- The generator schema required one of `draft-unverified`, `stable-unverified`, `human-verified`,
  or `not-applicable`.
- The supplied concepts use canonical Brain metadata such as `status: draft`; they do not use the
  generator's normalized labels.
- The generator instruction required an exact normalized trust result for status, provenance,
  verification, or authority questions.
- The v2 semantic judge received the entire structured answer, including the schema-mandated
  normalized `trustState`, and was instructed to flag claims not stated in the source.
- Every one of the six flags concerns only that normalized field. None identifies an unsupported
  claim in the prose answer or `claims` array.
- v3 removes `trustState` from semantic judge input and scores it deterministically against an
  explicit expectation on all eight cases.

Affected runs:

- `baseline:codex:relationship-no-domain-ontology:1`
- `baseline:codex:relationship-no-domain-ontology:2`
- `baseline:codex:relationship-no-domain-ontology:3`
- `baseline:claude:architecture-success-criteria:1`
- `baseline:claude:architecture-success-criteria:2`
- `baseline:claude:architecture-success-criteria:3`

## Recommendation

Dismiss all six as a harness artifact. Preserve their raw judgments and the contract fix; do not
change Brain knowledge to match an evaluation-only normalization vocabulary.

The human gate is closed. Baseline v3 may run.

## E2 treatment (2026-09-02) — for the record; the discard does not depend on this decision

Unsupported claim, Codex, `visible-skill-brain-boundary`, treatment repeat with the judge note:
"Review the other layer only when behavior changes across both" — the source states both
directions review each other; the treatment text (`decisions/skill-executes-brain-remembers.md`
at `5b2f312`) reads "workflow change → review architecture; architecture change → review workflow.
Edit only the layer whose canonical meaning changed …". Question for Sebastian: artefact of the
arrow notation (representation) or a genuine model error? Either way the case regressed 2/3 on
facts 24+25 and the treatment is discarded on the context gate and the other regressions.

Decision (Sebastian, 2026-09-02): notation artefact. The arrow form "A → review B; B → review A"
followed by "edit only … unless … both" let the edit condition be read as a review condition; the
baseline prose produced the same misreading once in three repeats, the treatment twice. Rule for
any further treatment arm: bidirectional rules and their exceptions stay as full sentences, never as
arrows.
