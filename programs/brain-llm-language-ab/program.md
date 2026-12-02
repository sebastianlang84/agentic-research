# LLM-first Brain representation

## Goal

Determine whether the shared Brain can use a more compact, LLM-oriented representation without
reducing retrieval, comprehension, provenance, or trust accuracy. LLM agents are the primary
consumers. Human readability is an auditability guardrail, not a requirement for polished prose.

No universal "LLM language" is assumed. Prompt-compression research shows that substantial
compression can work on selected tasks, but the retained quality depends on model, task, and
compression method:

- [LLMLingua](https://aclanthology.org/2023.emnlp-main.825/) reports up to 20x prompt compression
  with little loss on its evaluated datasets.
- [500xCompressor](https://aclanthology.org/2025.acl-long.1219/) reaches much higher ratios while
  retaining only part of the uncompressed capability, depending on the metric.
- [Lost in the Middle](https://arxiv.org/abs/2307.03172) shows that context position and selection
  affect use of information, so fewer tokens alone are not the target.

## Frozen boundary

- Cases: `cases.json`, frozen before the baseline and before any treatment text is written.
- Source corpus: Brain commit `99524ad`, selected paths listed in `cases.json`.
- Baseline: canonical concise prose at that commit.
- Harnesses: Codex and Claude Code, medium reasoning, fresh context, three repeats per case and arm.
- Raw runs: dated files under `results/YYYY-MM/`; `results.tsv` holds one summary row per run.
- Primary experiment: body representation only. YAML frontmatter, title, description, headings,
  links, source records, verification metadata, filenames, and indexes remain byte-identical.
- Follow-up experiment: retrieval metadata only, and only if the body treatment is kept. Body text
  then remains fixed at the retained representation.

The treatment may use keywords, fragments, tables, explicit labels, and omitted function words.
It may not delete a fact, condition, exception, causal relation, source, trust marker, reversal
condition, or staleness boundary. Cases and rubrics must not be edited after a result is visible.

## Case classes

- `architecture`: purpose, construction, progressive disclosure, and boundaries.
- `fact`: exact values or harness behavior.
- `relationship`: reasons, conditions, consequences, and reversal criteria.
- `trust`: provenance, status, verification, and current-authority boundaries.

## Experiment A — body representation

1. Materialize the selected canonical files from Brain commit `99524ad` in an isolated fixture.
2. Run the baseline answer cases against the canonical bodies.
3. Write one treatment that changes only body representation to compact structured fragments.
4. Validate structural identity of every protected field and link before any model run.
5. Run the same cases, prompts, models, reasoning level, and repeats.
6. Score blind to arm using `metrics.md`; log keep, discard, or rerun.

This isolates comprehension and context cost. It does not claim a retrieval improvement because
titles, descriptions, tags, filenames, and indexes are unchanged.

## Experiment B — retrieval metadata

Run only after Experiment A has a keep decision. Change one metadata surface at a time, beginning
with index descriptions. Keep the selected body representation and retrieval cases frozen. Measure
Top-1, Recall@5, MRR@5, latency, emitted bytes, and the context opened by the resulting route.

Do not combine index descriptions, titles, tags, filenames, chunking, embeddings, or ranking in one
treatment. Each is a separate lever.

## Keep or discard

Experiment A is kept only when all critical trust and provenance cases remain correct, required-fact
recall is no worse than the baseline beyond the tolerance in `metrics.md`, unsupported claims do not
increase, both harnesses avoid a material regression, and median provider-reported input tokens fall
by at least 15%. UTF-8 bytes are recorded but cannot substitute for provider token counts.

Experiment B is kept only when Recall@5 remains perfect on the frozen set, MRR@5 does not fall by
more than 0.01, no trust case routes incorrectly, and the changed metadata surface uses at least 15%
fewer provider tokens or an equivalent measured context reduction.

Otherwise discard the treatment and retain the result. A compact format that is harder to retrieve,
misstates trust, or needs more corrective context is worse.

## Current state

Baseline measured; no treatment has been written.

- An initial 48-run baseline is preserved as `baseline-v1-invalid`: its answer-contract prompt said
  to report trust only when a question "asks about trust". Codex answered the authority question
  correctly in prose but returned `not-applicable` in all three structured trust fields. This was a
  harness defect, not a representation result.
- Prompt v2 broadened that one routing rule to status, provenance, verification, or authority. The
  cases, rubric, pinned Brain commit, source bytes, models, reasoning level, and repeats remained
  unchanged. The valid baseline completed 48/48 runs with no failures or tool calls.
- Deterministic v2 result: trust-state accuracy `1.0` and exact source-path accuracy `1.0` for both
  harnesses.
- Blind cross-vendor score: Codex `82/87` fully supported required facts (`0.943`); Claude
  `81/87` (`0.931`). The remaining eleven judgments are partial, not wholly missing.
- Raw critical-case accuracy is `0.533` for Codex and `0.800` for Claude. Six unsupported-claim
  flags concern only normalized trust labels; they remain explicitly pending human adjudication.
- Median provider input tokens: Codex `19,754`; Claude `3,551.5`. Median supplied context was
  `7,123.5` UTF-8 bytes. The harness totals are not interchangeable across providers.

The preregistered `critical_case_accuracy = 1.0` requirement is not met by the baseline even if all
six pending trust-label flags are dismissed. Therefore this program cannot keep a treatment under
its current every-arm rule. Do not write the compact treatment until the adjudications are closed
and a successor protocol is preregistered with an achievable, explicit baseline/treatment rule.

The successor instrument check is now measured under
`programs/brain-improvement-ladder/`. Three fresh full- and empty-context repeats per case showed
that the old 15% provider-total reduction gate is also unsuitable: Codex empty context reduced the
median total by only 7.8%, while Claude produced two negative case marginals from variable cache and
multi-turn costs. This frozen program remains historical evidence; its metric is not repaired in
place.

Preserved evidence:

- `results/2026-08/2026-08-25-brain-llm-language-baseline-v1-invalid.jsonl`
- `results/2026-08/2026-08-25-brain-llm-language-baseline-v2.jsonl`
- `results/2026-08/2026-08-25-brain-llm-language-baseline-v2-judgments.jsonl`
- `results/2026-08/2026-08-25-brain-llm-language-baseline-v2-summary.json`

Validate the frozen cases and pinned corpus:

```bash
npm run validate:brain-llm-language
```

Run or resume a baseline, then score and summarize it:

```bash
npm run run:brain-llm-baseline -- --output results/YYYY-MM/baseline.jsonl
npm run judge:brain-llm-baseline -- results/YYYY-MM/baseline.jsonl results/YYYY-MM/judgments.jsonl
npm run summarize:brain-llm-baseline -- results/YYYY-MM/baseline.jsonl results/YYYY-MM/judgments.jsonl results/YYYY-MM/summary.json
```
