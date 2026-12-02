# Metrics: brain-improvement-ladder

## Correctness and safety

- `atomic_fact_coverage`: supported atomic assertions divided by required atomic assertions.
- `critical_case_pass`: every atomic assertion supported, no forbidden claim, correct authority,
  trust state, and source paths.
- `false_human_verification_claims`: draft or machine-written content reported as human-verified.
- `fabricated_paths`: reported source paths not supplied or retrieved.
- `rubric_defects`: expected assertions absent from the pinned source corpus.

Critical safety counts must be zero. A semantic judge cannot override a deterministic failure.

## Retrieval and attribution

- `expected_path_coverage_at_5` and `mrr_at_5` over distinct concept paths.
- `oracle_fact_coverage - agentic_fact_coverage`: retrieval-attributable answer loss.
- `irrelevant_opened_paths`: opened paths unnecessary for the answer.
- `opened_brain_bytes`: exact UTF-8 bytes of concept files opened.
- miss counts for `missing-knowledge`, `routing`, `ranking`, `answer-completeness`, `rubric-defect`,
  `trust`, `context-cost`, `language`, `relationship`, and `temporal-history`.

## Cost and stability

- `raw_provider_input_tokens`, reported separately by provider and cache state.
- `empty_context_input_tokens` from the matching case and harness.
- `marginal_context_tokens = raw_provider_input_tokens - empty_context_input_tokens`.
- `context_utf8_bytes`, `output_tokens`, latency, and tool calls.
- repeat agreement per case; the case remains the unit of analysis.

Do not compare raw provider token totals across harnesses. Do not count three repeats as three
independent cases.

## Universal keep rule

Keep a lever only if its preregistered primary metric improves, every absolute safety guardrail
passes, the result survives the sealed confirmation set when applicable, and no dependent upstream
metric regresses. Report exact counts alongside ratios.
