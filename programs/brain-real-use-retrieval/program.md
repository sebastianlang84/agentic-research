# Brain retrieval from real work

## Goal

Collect 25 consecutive, naturally occurring questions whose answer depends on existing Brain
knowledge. Use them to decide whether the current index plus `rg` routing needs another retrieval
lever. Do not write synthetic questions to fill the quota.

## Collection boundary

Include a question when the Brain already contains one or more concepts needed for the answer.
Exclude requests that primarily create new knowledge, contain secrets, or cannot be preserved
safely. Record the redacted question, expected concept paths, concept files actually opened,
retrieval route, opened Brain bytes, miss class and explicit user feedback.

Cases remain `collecting-before-freeze` until 25 qualifying observations exist. No retrieval change
may be tuned against the partial collection. At 25, freeze the file digest and establish the
current workflow's baseline before implementing one lever.

## Miss classes

- `routing`: the relevant subtree or concept was not found;
- `ranking`: the concept was found but ranked below irrelevant material;
- `language`: corpus/query language prevented retrieval;
- `missing-knowledge`: the expected answer was not actually in the Brain;
- `stale-source`: the concept routed correctly but its authority was outdated;
- `context-cost`: the answer required opening materially unnecessary Brain content;
- `trust`: retrieved draft material was treated as confirmed authority.

## Decision rule

After 25 cases, leave retrieval unchanged unless at least three independent cases share one
actionable miss class or measured context cost breaches a budget fixed before treatment. If a
failure cluster exists, preregister one lever, preserve the 25 cases, run the baseline and treatment,
then keep or discard. Silence and unreviewed answers are not human confirmation.

## Privacy

Store no transcript path, user identifier, secret, private account data or unrelated task content.
The observation is the minimum query-and-routing record needed for retrieval evaluation.

## Collection mechanism (2026-09-02)

A nightly systemd user timer (04:30) runs `harnesses/brain-real-use-retrieval/collect.ts` over the
last seven days of local transcripts and appends pending candidates; acceptance stays human.
