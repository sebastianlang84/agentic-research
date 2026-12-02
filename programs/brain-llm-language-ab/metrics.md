# Metrics: brain-llm-language-ab

## Answer quality

- `required_fact_recall`: supported required facts present divided by all required facts.
- `unsupported_claims`: factual claims not supported by the supplied concept files.
- `critical_case_accuracy`: critical cases with every required fact, no forbidden claim, correct
  trust state, and correct source paths.
- `trust_state_accuracy`: cases whose `draft`, `stable`, and human-verification state is reported
  exactly.
- `source_path_accuracy`: reported supporting Brain paths divided by expected supporting paths.

The answer scorer must be blind to baseline or treatment. Exact numbers, paths, statuses, and
booleans are scored deterministically. Semantic fact coverage may use an independent judge, but a
judge disagreement or any critical failure requires human adjudication. The generating model must
not judge its own output.

## Retrieval quality

- `top1_accuracy`: first returned path is expected.
- `recall_at_5`: expected paths found in the first five distinct results.
- `mrr_at_5`: reciprocal rank of the first expected path within five.
- `irrelevant_opened_paths`: selected Brain files unnecessary for the answer.
- `opened_context_bytes`: UTF-8 bytes of Brain files opened for the answer.

Use the same retrieval implementation, query, corpus membership, and ranking settings in both arms.

## Context and runtime

- `provider_input_tokens`: input tokens reported by the exact provider/model run.
- `utf8_bytes`: byte count of supplied Brain context, always recorded as a provider-neutral proxy.
- `latency_ms`: end-to-end run latency, secondary to correctness.
- `output_tokens`: provider-reported answer tokens, used to detect compensating verbosity.

Token counts are not interchangeable across providers. Report Codex and Claude separately; do not
convert bytes to estimated tokens and present the estimate as measured usage.

## Keep thresholds

### Experiment A: body representation

- `critical_case_accuracy = 1.0` in every arm and harness.
- `trust_state_accuracy = 1.0` and `source_path_accuracy = 1.0`.
- Mean `required_fact_recall` may fall by at most `0.02` from baseline.
- `unsupported_claims` may not increase.
- Neither harness may regress on more than one non-critical case across three repeats.
- Median `provider_input_tokens` must fall by at least `15%` for both harnesses.

### Experiment B: retrieval metadata

- `recall_at_5 = 1.0`.
- `mrr_at_5` may fall by at most `0.01`.
- No trust case may route to a wrong or unverified concept as authority.
- The changed metadata surface must reduce median provider input tokens or opened context by at
  least `15%`.

Failure of a guardrail means discard even when token or latency savings are large.
