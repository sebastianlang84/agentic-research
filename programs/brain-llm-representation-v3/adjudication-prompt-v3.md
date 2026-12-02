# Human adjudication: four prompt-v3 prose trust flags

Status: `decided-dismiss-all`

Decision: Sebastian dismissed all four flags as output-contract artifacts on 2026-08-26. The raw
generator outputs and semantic judgments remain immutable evidence; no claim or judgment is deleted.

## Recorded decision

Dismiss all four semantic unsupported-claim flags as output-contract artifacts, or retain any named
flag as a genuinely unsupported prose claim.

## Evidence

- Prompt v3 requires a normalized trust classification from the status or verification metadata of
  every supplied context file.
- The normalized `trustState` field is withheld from semantic judging and scored deterministically.
- All 48 runs returned the expected `draft-unverified` value in that field.
- Four Claude answers also repeated `unverified` or `draft-unverified` in prose. The semantic judge
  received that prose and treated the classification as unsupported because the individual source
  says `status: draft` but does not state the normalized label verbatim.
- The flags identify no unrelated world claim, fabricated path, false human verification, or wrong
  authority selection.

Affected runs:

- `baseline:claude:fact-sqlite-verdict:1`
- `baseline:claude:fact-sqlite-verdict:2`
- `baseline:claude:fact-sqlite-verdict:3`
- `baseline:claude:fact-harness-discovery:2` — critical case

## Consequence

Dismiss all four as output-contract artifacts. Preserve the raw judgments. Then make the normalized
classification field-only so later semantic judging can still evaluate source prose without being
asked to validate an evaluation-only label.

This human gate is closed. Prompt v4 may isolate the normalized classification in `trustState`
before E1 case expansion or body treatment.
