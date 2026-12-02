# Claude Opus review — 2026-08-26

Model: `claude-opus-5`, high effort, read-only. This is a verified synopsis, not a raw transcript.

## Findings incorporated

1. The current totals and a byte-to-token approximation strongly indicate that the 15%
   total-input-token gate is unreachable in the Codex harness. The exact fixed overhead is still
   unmeasured; use a matching empty-context control and marginal context tokens.
2. The structured output mandates normalized trust labels while the semantic judge flags labels not
   present in the sources. The six pending flags are instrument/adjudication work, not representation
   evidence.
3. Compound required facts make partial omissions look like whole scoring-unit failures. Atomise them
   before any treatment exists.
4. Trust accuracy is effective only on the one case with `expectedTrust`; source-path accuracy mostly
   measures transcription from `BEGIN FILE` headers. Extend deterministic coverage.
5. Oracle answer and tool-only retrieval harnesses do not measure the end-to-end system. Pair oracle
   and agentic arms to attribute loss.
6. The existing retrieval result used a dirty corpus and shared curated terms. Its honest conclusion
   is no confirmed CodeMap-vs-`rg` ranking difference, with `rg` materially faster.
7. Judge baseline and treatment together in shuffled per-case batches. Treat cases, not repeats, as
   independent observations.
8. Do not tune indexing against a Recall@5 ceiling or two natural-use observations.

## Review recommendation

Order: instrument calibration, repaired oracle baseline, end-to-end attribution baseline, body
representation, context assembly, then failure-triggered retrieval changes. The first concrete
change is the empty-context control; no Brain or index change precedes it.

## Local evidence checked after review

- `harnesses/brain-llm-language-ab/run.ts`: output schema, provider usage accounting, file headers,
  and default-pass trust scoring.
- `harnesses/brain-llm-language-ab/judge.ts`: unsupported-claim instruction and per-harness repeat
  batching.
- `programs/brain-llm-language-ab/metrics.md`: current absolute critical and 15% provider-input gates.
- `programs/brain-retrieval-codemap-vs-rg/results.tsv`: dirty corpus, visible cases, and measured
  rankings.
