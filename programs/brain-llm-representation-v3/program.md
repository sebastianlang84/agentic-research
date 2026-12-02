# Brain LLM representation v3

## Goal

Establish a valid oracle-context baseline before testing any compact Brain representation. This
successor preserves the v2 questions, source corpus, and generator contract while repairing the
measurement instrument.

## Frozen boundary

- Brain commit: `99524ad`.
- Eight visible development questions and the same selected concept files as v2.
- Required facts are split into atomic assertions before any treatment text exists.
- Every answer case has an explicit deterministic trust expectation.
- Semantic judging receives only `answer` and `claims`; deterministic scoring owns trust and paths.
- Empty answers, question restatements, and verbatim source copies are fixed null controls.
- Generator: Codex and Claude Code, medium effort, three repeats per case.
- Judge: opposite vendor, medium effort. A later treatment must be judged with baseline and
  treatment shuffled in the same per-case batch.

The original v2 digest remains immutable and is labelled `superseded-instrument`, not a failed
representation.

## Calibration gates

- Empty answer required-fact recall: `0`.
- Question-restatement required-fact recall: `0`.
- Verbatim-source required-fact recall: below `0.9` for each judge and combined.
- Trust is deterministic on all eight cases.
- No provider-total token reduction gate. Exact context bytes are the primary representation-size
  metric; raw provider input and output tokens remain end-to-end guardrails.

## Baseline gate

- 48/48 successful generator runs with no tool calls.
- Zero forbidden claims, false human-verification claims, fabricated paths, and wrong trust states.
- Semantic results report exact atomic-fact counts per case; the case is the unit of analysis.
- Any semantic critical failure or unsupported claim requires human adjudication.

No body treatment may be written until calibration passes and the six v2 normalized-label flags
are human-adjudicated.

## Current state

Cases frozen at digest `4368b25e9d1dcc9dbbdf1220e464e9d8e80c1b96c13f61ee6be4dc580c297ee6`.
The repaired judge passed the old v2 null controls at `0/58` and the frozen v3 controls at `0/132`
supported facts for every degenerate variant. Empty, question-restatement, and verbatim-source arms
all scored zero under both judges. Mixed-arm deterministic ordering is implemented and tested.

Sebastian dismissed the six historical normalized trust-label flags as a harness-contract artifact
on 2026-08-26. The human gate in `adjudication.md` is closed.

Prompt-v2 baseline then completed 48/48 valid runs after one resumed Claude provider failure. Codex
supported `187/198` atomic facts (`0.944444`), Claude `186/198` (`0.939394`); both had zero
unsupported claims, zero tool calls, and exact source paths. Codex trust-state accuracy was `1.0`.
Claude was `22/24`: two correct progressive-disclosure answers returned `not-applicable` although
the supplied concept is draft and unverified. The prompt's question-or-context wording admits that
question-focused reading, so that run is preserved as instrument evidence.

An adversarial Opus review rejected an explicit label ladder because it would leak expected labels,
leave mixed states undefined, and couple trust to model-selected paths. Prompt v3 instead asks for
the least trusted state declared by all supplied `CONTEXT` files and reserves `not-applicable` for
files without status or verification metadata. A two-provider smoke and the full 48-run rerun then
reached exact trust and paths with zero tools or provider failures. Codex supported `187/198` facts
(`0.944444`); Claude supported `183/198` (`0.924242`). The semantic judge flagged four Claude prose
statements that repeated the normalized unverified classification; one belongs to a critical case.
They are isolated with their later human decision in `adjudication-prompt-v3.md`.

Sebastian dismissed all four prompt-v3 prose trust flags as output-contract artifacts on 2026-08-26;
the raw judgments remain unchanged. Prompt v4 then isolated normalized classification in
`trustState` and prohibited repeating or paraphrasing it in prose. A targeted four-run smoke and the
full 48-run baseline removed the former artifact class while preserving exact trust, paths, and zero
tools. Codex supported `184/198` facts (`0.929293`); Claude supported `183/198` (`0.924242`). One
Codex answer called `rg` the fallback although the source distinguishes full-text fallback from the
fast exact `rg` path. Sebastian retained that minor error in `adjudication-prompt-v4.md` and approved
an unchanged rerun.

The second 48-run prompt-v4 sample again passed exact trust, paths, and zero-tool gates. The `rg`
error did not recur and neither harness produced an unsupported claim. Codex supported `190/198`
facts (`0.959596`); Claude again supported `183/198` (`0.924242`). The preserved original flag is a
real error in one run but not evidence of a repeatable prompt-v4 weakness. Prompt v4 is retained as
the baseline instrument. E1 may now add its preregistered cross-vendor development and sealed cases;
no body treatment may precede that frozen split and the agentic baseline.

E1 added six visible Codex-authored cases and six sealed Opus-authored cases before any body
treatment. Opus rejected the first visible draft on atomicity, observation scope, question leakage,
and one nonexistent literal retrieval term. The named defects were corrected once and the visible
set was frozen at SHA-256
`88b9978f1019e1ce83e53741632d0f315077ba95ad96703ac022994de2c8d508`. The sealed set remains blind
to the treatment author and is frozen at SHA-256
`c9f0966736067c368bba088576afcfd0b9d3a755f7b0895dff872197a8abca13`.

The visible oracle baseline completed 36/36 generator calls. The agentic harness now mounts an
exact-tree, synthetic one-commit copy of the same Brain commit over the canonical path, hides other
development repositories and provider session state, preserves real global instruction and skill
discovery, and records normalized plus redacted raw tool traces. CodeMap uses an isolated unindexed
state; any index attempt is measured and rejected. An early full run was aborted after trace-parser
defects were discovered; it remains instrument evidence and does not enter the comparison. A later
smoke exposed Claude Code 2.1.245 replacing repeated malformed long-array output attempts with a
schema-valid dummy. The harness now preserves the first complete reconstructable attempt instead.
The replacement two-provider smoke passed every deterministic gate. A subsequent full attempt was
excluded after revealing two more instrument defects: shell-wrapper escaping falsely classified
quoted retrieval alternatives, and unrelated local skills remained readable. Claude then reached
its five-hour subscription limit; the raw partial run preserves all three observations. Instrument
v3 masks every skill except `using-brain`, fixes shell parsing, and supports provider-specific
resume without substituting a different model.

E1 baselines closed on 2026-09-02. Codex had recorded visible and sealed oracle and agentic arms on
2026-08-27. Claude Code had moved from 2.1.245 to 2.1.251, so its five-run 2.1.245 partial was
kept as evidence and the visible agentic arm was rerun in full on 2.1.251 (18/18, 17 all-gates);
sealed oracle (18/18, exact trust and paths, zero tools) and sealed agentic (18/18 distinct, 12
all-gates, six `sourcePathsActuallyOpened` failures concentrated in two cases) followed. Sealed
answers were not inspected. All agentic arms are unjudged; `results.tsv` carries the deterministic
gates. Two instrument findings, recorded and not fixed because `harnessRunSha256` is part of the
frozen baseline: an expired CLI OAuth token inside the read-only sandbox surfaced only as
`bwrap exited 1: provider output redacted`, and every non-zero Claude exit is classified as a
provider limit because `execute()` appends stdout — which always carries a `rate_limit_event` —
to the error text, so `providerLimitFromError` stops the whole harness without checking `status`.
Completion required repeated invocations; each stop was at `status: allowed`.

Both defects were fixed on 2026-09-02 in research commit `28e3a82` without touching prompts,
gates, or scoring: `execute()` now raises `ProcessExitError` with stdout and stderr kept off the
message, a limit requires a rejected `rate_limit_event` status or an explicit 429/limit message, a
401 is an `auth failure` that stops the harness, and any other non-zero exit records the provider's
`is_error` result line or last stderr line truncated. The new `harnessRunSha256` is
`d751202c7791e9c6e9f73e2d678ba441e678eefd70c64c46051d43ab4b9d7d28`; a one-run Claude smoke on
`visible-skill-brain-boundary` passed every gate under it. E1 baselines stay under the earlier
hashes; the change affects only failure records, so E2 arms may use the fixed instrument.
Operational rule: the CLI OAuth token expires within about an hour and cannot refresh inside the
read-only sandbox, so run one `claude -p` outside the sandbox immediately before each Claude batch.

Before the final wording was fixed, a four-run smoke and a 17-run partial batch used a less explicit
draft. They were stopped after read-only review found that the instruction could still permit a
paraphrased normalized label. Their raw files carry `aborted-pre-review`; they are excluded from the
prompt-v4 summary.
