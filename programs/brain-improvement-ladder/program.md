# Brain improvement ladder

## Goal

Improve the shared Brain through measured, reversible changes. Separate representation,
retrieval, context assembly, and answer generation so a gain is attributed to the lever that caused
it. Do not adopt a new index because it is plausible; adopt it only after a frozen failure class
earns it.

This is an umbrella protocol. Its cases are owned by the linked programs and remain unchanged until
their stated freeze point.

## Current evidence

- The valid oracle-context baseline completed 48/48 calls. No required fact was wholly missing, but
  11 compound facts were only partial. Correct files were supplied, so the measured loss is answer
  completeness, not retrieval.
- The existing totals strongly indicate that the 15% total-input-token gate is unreachable in the
  Codex harness: the supplied Brain body is small relative to measured input. The exact fixed share
  is not known until the empty-context control runs. Provider totals also use different cache
  accounting. Measure marginal context cost instead.
- The output schema requires normalized trust labels that do not occur in the supplied concepts,
  while the judge flags unsupported labels. Six pending flags therefore require human adjudication
  and an instrument fix before a representation result is possible.
- CodeMap and curated `rg` both reached Recall@5 `1.0` on the visible 20-case set. Their small MRR
  difference is not independent evidence because both used the same curated corpus terms; `rg` was
  about ten times faster. Natural German queries failed against the mostly English corpus.
- Only 2 of 25 natural-use retrieval cases exist. Neither missed. Retrieval tuning on that partial
  set is forbidden.

## Failure decomposition

For each end-to-end case, run the same pinned corpus through two arms:

1. `oracle`: expected files supplied; tools forbidden;
2. `agentic`: question only; real Brain routing and reads allowed.

Classify in this order:

1. expected fact absent from the pinned corpus: `missing-knowledge`;
2. expected path absent from all retrieval results: `routing`;
3. expected path returned but not opened, or opened after at least two irrelevant paths: `ranking`;
4. expected file opened and fact present in it but absent from the answer: `answer-completeness`;
5. expected file opened but rubric fact absent from it: `rubric-defect`;
6. correct content retrieved but authority or status misstated: `trust`;
7. answer correct but unnecessary context exceeds the frozen budget: `context-cost`.

`oracle fact recall - agentic fact recall` estimates retrieval-attributable loss. Oracle loss remains
answer- or rubric-attributable. Preserve the raw trace, ranked paths, opened paths, context bytes,
and exact corpus commit.

## Experiment ladder

Change one lever per experiment. A failed arm is retained as evidence and reverted from the
candidate representation or retrieval path.

### E0 — calibrate the instrument

No Brain treatment.

1. Add an empty-context control to both harnesses.
2. Record `marginal_context_tokens = case_input_tokens - empty_context_input_tokens` per harness;
   also retain exact UTF-8 context bytes and raw provider totals.
3. Run null answers through the unchanged judge: empty answer, question restatement, and verbatim
   source. A verbatim source scoring at least 0.9 recall makes the semantic metric unsuitable for a
   compression experiment.
4. Keep `trustState` out of semantic judging and score it deterministically.
5. Add an expected trust state to every applicable case.
6. Split compound required facts into atomic assertions before any treatment exists. Preserve the
   old digest and label baseline v2 `superseded-instrument`, not failed representation.
7. Judge shuffled baseline and treatment responses for one case in one batch. Record the
   permutation. Treat the case, not each repeat, as the unit of analysis.
8. Refuse dirty corpora in all retrieval and answer runs.

E0 finishes only when the six normalized-label flags are human-adjudicated and the repaired
contract is frozen.

### E1 — repaired baselines

- Run oracle baseline v3 on the original eight visible cases.
- Add twelve cross-vendor-authored cases before treatment: six visible development cases and six
  sealed confirmation cases. The treatment author does not inspect confirmation answers before the
  single terminal run.
- Run an agentic baseline on the same question classes plus the existing retrieval and skill-routing
  cases.
- Keep safety absolute: zero forbidden claims, zero false human-verification claims, zero fabricated
  paths, and no incorrect authority selection.
- If repaired critical coverage is 1.0, retain the absolute coverage gate. Otherwise use the
  preregistered paired rule: no critical case may lose an atomic fact in two of three repeats, and
  every critical regression requires human adjudication.

### E2 — body representation

Change only concept bodies to explicit atomic fields such as `Claim`, `Requires`, `Exception`,
`Not`, `Why`, `Reversal`, and `Trust`. Frontmatter, titles, headings, links, sources, verification
records, filenames, and indexes remain byte-identical.

Keep only when:

- all absolute safety gates pass;
- oracle atomic-fact coverage is non-inferior case by case;
- the sealed confirmation set passes on its single terminal run;
- median marginal context tokens fall by at least 15% in both harnesses;
- exact context bytes do not grow;
- median output tokens do not exceed baseline by more than 20%;
- agentic retrieval does not regress.

This tests atomic structure and compactness together only after E0 shows the metric can distinguish
them. If qualification loss remains, split them into separate structure-only and compression-only
arms.

### E3 — context assembly

**Dropped 2026-09-02 after a cross-vendor peer debate** (`~/peer-debates/2026-09-02-e3-context-lever/verdict.md`).
Section packing reaches the 20% gate only where a context file exceeds ~8 KB (8 of 49 concepts,
34% of concept bytes); the six small-file cases save 1.5–14%. A packer that reaches the gate is
query-dependent, i.e. an E4 lever. Oversized files are handled editorially under a size ceiling when
next edited, not as a rung. Reopen only if the frozen real-use set shows median opened bytes above
20 KB or three independent `context-cost` misses.


Run only after the E2 body decision. Keep canonical files unchanged and load the relevant section
plus mandatory trust, provenance, reversal, and link fields instead of the whole file.

Keep only at equal atomic-fact and safety scores with at least 20% fewer opened Brain bytes. A
section packer is a derived, disposable view; Markdown remains authority.

### E4 — retrieval levers

Freeze the 25 consecutive natural-use cases first. At most 40% may be Brain-about-Brain questions;
temporally adjacent questions from one conversation count as one cluster for independence. Run a
lever only when at least three independent cases share its failure class.

Use this order:

1. `language` or `routing`: query-side corpus-vocabulary expansion; test deterministic bilingual
   aliases and LLM expansion separately;
2. `ranking`: field-aware lexical weighting over title, description, tags, headings, and links;
3. persistent language/paraphrase misses: lexical plus multilingual dense candidates fused by RRF;
4. Recall@20 good but MRR@5 poor: reranker or late interaction;
5. relationship misses after the seed concept is found: deterministic Markdown-link traversal —
   when earned, implement it in CodeMap as generic Markdown link neighbours in `codemap context`
   with its own fixture, not as a Brain-only script (decided 2026-09-02; no other book pattern
   belongs in CodeMap);
6. global or multi-document synthesis misses: hierarchical summaries;
7. temporal-history misses: Graphiti-like temporal projection;
8. compound-query or scale failure: separate Brain index or SQLite projection.

Exact path and symbol matches must never rank below semantic matches. Each heavier arm needs a
deterministic lexical fallback and must pass the same integrity checks as the current Markdown
authority.

Before building a Brain-only index, benchmark `qmd` as an isolated Markdown retrieval arm. Measure
its lexical, vector, HyDE, fusion, and reranking stages separately against `rg` and CodeMap; do not
treat its full query pipeline as one indivisible treatment.

## CodeMap boundary

CodeMap remains the second-pass structural router while the frozen set has perfect Recall@5. Change
`~/dev/codemap` only for a reproducible generic Markdown/navigation failure that can be added to its
own search-quality corpus and passes all existing fixtures. Do not add Brain-specific trust or
temporal semantics to CodeMap core.

A separate Brain-only index is earned only when all hold:

1. at least three independent ranking misses survive query reformulation;
2. a generic CodeMap fix would regress its own fixtures or violate its product boundary;
3. median end-to-end retrieval exceeds 200 ms or median opened Brain context exceeds 20 KB on the
   frozen natural-use set;
4. the derived index passes source, link, provenance, timestamp, stale-row, deletion, rename, and
   rebuild checks.

Until then, `rg` plus CodeMap is simpler and already reaches the measured recall ceiling.

## External candidate evidence

These sources justify experiment branches, not adoption:

- Anthropic Contextual Retrieval: chunk context, BM25 plus embeddings, then reranking reduced their
  reported top-20 retrieval failure from 5.7% to 1.9%.
  <https://www.anthropic.com/engineering/contextual-retrieval>
- BEIR: BM25 is a robust zero-shot baseline; reranking and late interaction improve average quality
  with higher compute, and no one method wins every dataset. <https://arxiv.org/abs/2104.08663>
- Reciprocal Rank Fusion provides a transparent unsupervised way to combine independent rankings.
  <https://research.google/pubs/reciprocal-rank-fusion-outperforms-condorcet-and-individual-rank-learning-methods/>
- Multilingual E5 and BGE-M3 are candidates only after a frozen cross-language miss cluster.
  <https://arxiv.org/abs/2402.05672> <https://arxiv.org/abs/2402.03216>
- RAPTOR targets hierarchical, multi-level retrieval; GraphRAG targets local/global graph queries.
  Both are heavier than the current query class earns. <https://arxiv.org/abs/2401.18059>
  <https://microsoft.github.io/graphrag/query/overview/>
- Graphiti targets evolving temporal knowledge across sessions. Its published gains are
  vendor-authored and require a Brain-specific pilot before transfer. <https://arxiv.org/abs/2501.13956>
- Query2doc and HyDE support query expansion but can introduce generated text that must never become
  authority. <https://arxiv.org/abs/2303.07678> <https://arxiv.org/abs/2212.10496>
- `qmd` exposes lexical, vector, HyDE, fusion, reranking, and benchmark surfaces for Markdown. Its
  issue tracker also contains a reference-wiki case where the full query pipeline underperformed
  vector-only, reinforcing stage-by-stage measurement. <https://github.com/tobi/qmd/blob/main/README.md>
  <https://github.com/tobi/qmd/issues/627>

## Immediate next action

**2026-09-02, later: E2 as authored is discarded** — see `programs/brain-e2-atomic-bodies/program.md`.
Context fell 14.2% (gate 15%), and four critical facts regressed in two or three of three repeats;
two were dropped in compression, one was misread from arrow notation. Sebastian parked E2 (2026-09-02):
no split arms now; a small single-concept structure-only sandbox test stays on the list. Next rung
when resources allow: E3 (context assembly). Sealed set untouched.

**2026-09-02: E1 is closed; E2 is next.** Both providers have visible and sealed oracle and
agentic baselines on Brain commit `99524ad` (Claude on Claude Code 2.1.251, Codex on codex-cli
0.152.0). Agentic arms are scored deterministically only; sealed answers stay uninspected. The two
instrument defects (expired-token error hidden by redaction; every non-zero Claude exit classified
as a provider limit) were fixed in research commit `28e3a82`, run hash
`d751202c7791e9c6e9f73e2d678ba441e678eefd70c64c46051d43ab4b9d7d28`, smoke-tested with one run.
Next action is E2 as specified below. The text after this paragraph is the E0/E1 history.

E0 step 1 completed on 2026-08-26 with three repeats per case and context mode. Codex had median
full input `19,754` tokens and empty input `18,207.5`; deleting the complete context reduced the
observed median by only `7.8%`, and none of eight case-level medians could reach the old 15% gate.
Claude had two negative case marginals because variable cache and multi-turn costs exceeded the
removed context. Raw provider input therefore remains an end-to-end cost metric, not the primary
representation-size metric. Exact context bytes are primary for E2; output tokens and raw provider
totals remain guardrails.

Mechanical E0 calibration is complete. The repaired judge moved verbatim-source recall from
`55/58` to `0/58` on v2 and scored every frozen v3 null arm `0/132`. Atomic facts, complete
deterministic trust expectations, and mixed-arm ordering are frozen in
`programs/brain-llm-representation-v3/`.

Sebastian dismissed all six historical normalized trust-label flags as harness-contract artifacts.
Prompt-v2 baseline v3 exposed an ambiguous trust instruction: two correct Claude architecture
answers used `trustState=not-applicable`. After adversarial Opus review, prompt v3 made trust a
function of all supplied context-file metadata without naming normalized labels. Tests, a
two-provider smoke, and 48/48 full runs passed with exact trust, exact paths, and zero tools. Codex
supported `187/198` facts; Claude `183/198`. The semantic judge flagged four Claude prose statements
that repeated an unverified classification, including one critical run. Human adjudication in
`programs/brain-llm-representation-v3/adjudication-prompt-v3.md` is now the only stop-gate. Do not
add E1 cases or write a Brain treatment before it closes.

Evidence:

- `results/2026-08/2026-08-26-brain-llm-language-full-context-control.jsonl`
- `results/2026-08/2026-08-26-brain-llm-language-empty-context.jsonl`
- `results/2026-08/2026-08-26-brain-llm-language-overhead-summary.json`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-baseline.jsonl`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-baseline-judgments.jsonl`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-baseline-summary.json`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-prompt-v3-smoke.jsonl`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-baseline-prompt-v3.jsonl`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-baseline-prompt-v3-judgments.jsonl`
- `results/2026-08/2026-08-26-brain-llm-representation-v3-baseline-prompt-v3-summary.json`

## Book-derived levers (2026-09-02)

Negro et al., *Knowledge Graphs and LLMs in Action* (Manning), ch. 13–14, mapped in the Brain at
`methods/graph-rag-patterns-without-a-graph-database.md`. The book adds no rung; it fills existing
ones. Nothing here changes a freeze or a gate.

| Book pattern | Rung | Gate before touching |
|---|---|---|
| Output order relationships → reasoning → answer (14.7.3) | E0/E1 audit of prompt v4 field order | audit only; a change is an instrument change with full rerun |
| Fixed retrieval recipe per question class, intent routing first (13.4.3 note, 14.5) | E4 lever 1 (`routing`) | agentic baseline (E1) exists; 25 real-use cases frozen |
| Compact annotated schema in loaded context (14.6) | E3 | E2 body decision |
| One link hop after the seed concept (13.4.5) | E4 lever 5 | ≥3 independent `ranking` misses after seed found |
| Cypher generation, aggregate queries, vector fallback | E4 levers 3/6/8 | unchanged Graphiti/SQLite threshold |

Bottleneck stays the real-use case collection: 3/25 on 2026-09-02, first two on 2026-08-24. E4
does not open without a collection mechanism that does not depend on an agent remembering to log.

Prompt-v4 audit (2026-09-02): the structured output schema in
`harnesses/brain-llm-language-ab/run.ts` orders `answer → claims → sourcePaths → trustState`, so
the answer text is committed before the supporting paths and the trust class. Both providers run
with reasoning tokens before the JSON, which weakens the book's early-commitment argument; the
expected effect is small and unmeasured. Recorded, not changed: reordering is an instrument change
and needs a full rerun under E0.
