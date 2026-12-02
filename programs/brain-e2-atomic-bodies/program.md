# Brain E2 — atomic body representation

## Goal

Test the ladder's E2 treatment: every Brain concept body rewritten into explicit atomic fields,
frontmatter, headings, links and verification records byte-identical, against the E1 baselines.
Umbrella: `programs/brain-improvement-ladder/program.md`, section E2. Metrics:
`programs/brain-llm-representation-v3/metrics.md`.

## Frozen inputs

- Baseline corpus: Brain commit `99524ad`.
- Visible cases: `programs/brain-llm-representation-v3/cases.json` (8, digest `4368b25e…`) and
  `visible-cases.json` (6, digest `88b9978f…`). Sealed: `sealed/cases.json` (6, digest
  `c9f09667…`), never opened by the treatment author.
- Baselines: `programs/brain-llm-representation-v3/results.tsv`, E1 rows; oracle prompt v4.

## Treatment

Branch `e2-atomic-bodies` in `~/dev/brain`, worktree `~/dev/brain-e2`, forked from
`99524ad`. Every `.md` except `index.md` files, `log.md` and the six files carrying a human
`verified` record is rewritten — 40 files — because the sealed cases' context files are unknown to
the author and a partial treatment would leak that choice. The verified files
(`preferences/communication-style.md`, `task-chip-lifecycle.md`, `parallel-agents-git.md`,
`structural-search-first.md`, `tools-are-part-of-the-work.md`, `type-vocabulary.md`) stay
byte-identical: their digest binds Sebastian's approval to the exact text, and rewriting them would
either break lint or require a new human verification, which is not the treatment under test.
`type-vocabulary.md` is a visible-case context file, so that case measures no representation
change. Per file:

- byte-identical: the frontmatter block, every heading line, every markdown link (text and
  target; order may change), every fenced code block, every `verified` record;
- body prose under each heading becomes labelled atomic lines — `Claim`, `Requires`, `Exception`,
  `Not`, `Why`, `Reversal`, `Trust` where each applies — one assertion per line, keywords and
  fragments allowed, no narration, no analogy, no restatement;
- every factual assertion, number, quoted sentence, path, name and date in the prose survives;
- no file grows in UTF-8 bytes; the target is a median reduction of at least 15%;
- `python3 tools/lint.py` in the worktree passes at every commit.

Mechanical gate before any arm runs: `harnesses/brain-e2/verify_treatment.py ~/dev/brain 99524ad
<treatment>` fails if any frontmatter, heading, link, fence or `verified` record differs, any
verified file changes at all, any file grew, or any `.md` was added or deleted.

## Instrument change

Both harnesses pin `caseFile.brainCommit`. One commit adds `--brain-commit` to
`harnesses/brain-llm-language-ab/run.ts` and `harnesses/brain-agentic-baseline/run.ts`: required
with `--arm treatment`, forbidden otherwise; records `caseBrainCommit` and `treatmentCommit`.
Prompts, gates and scoring unchanged. Run hashes after the change (research commit recorded in
`State`): oracle `496b4a8462cbe6bf46a1e58ebea193e7c604a8d80ed2689f27fa94afb72eada9`, agentic
`4dd7da2f450922514fa05a49af9095ff24f309e14cb9dca0651718701b235416`.

## Arms and order

1. Treatment gate script passes on the treatment commit.
2. Oracle treatment, visible 14 cases, both providers, 3 repeats (84 calls).
3. Agentic treatment, visible 6 cases, both providers, 3 repeats (36 calls).
4. Judge visible oracle arms with baseline and treatment shuffled in one per-case batch, opposite
   vendor, permutation recorded.
5. Decide on visible results against the keep rules below. Only if they pass: the single sealed
   terminal run — oracle and agentic, both providers, 3 repeats (72 calls) — then its judge batch.

Claude batches follow the operational rule from the v3 program: one `claude -p` outside the
sandbox immediately before each batch.

## Keep rules

Keep the treatment only when all hold (ladder E2 and `metrics.md`):

- zero forbidden claims, false human-verification claims, fabricated paths, wrong trust states;
- oracle atomic-fact coverage non-inferior case by case (no critical case loses an atomic fact in
  two of three repeats; every critical regression is human-adjudicated);
- sealed set passes on its single terminal run;
- median `context_utf8_bytes` down at least 15% per harness; no case's context bytes grow;
- median output tokens at most 20% above baseline;
- agentic deterministic gates and expected-path coverage@5 do not regress.

Otherwise the branch is kept as evidence and not merged; if the loss is qualification-only, split
into structure-only and compression-only arms per the ladder.

## Result — discard as authored (2026-09-02)

Treatment commit `5b2f312` (branch `e2-atomic-bodies`, 40 files, gate 0 failures, lint clean,
median whole-file ratio 0.864). All visible arms ran: oracle 84/84, agentic 36/36, judge 28/28
mixed-arm batches. Rows in `programs/brain-llm-representation-v3/results.tsv`.

| Gate | Result |
|---|---|
| safety (forbidden, false verification, fabricated paths, trust) | pass, both providers |
| unsupported claims | 1 (Codex, `visible-skill-brain-boundary`, critical): the bidirectional review rule "workflow change → review architecture; architecture change → review workflow" was read as one-directional — adjudication in `adjudication.md` |
| oracle coverage non-inferior per case | **fail**: critical 2-of-3 regressions — Codex `visible-measured-improvement-loop` fact 2 (3/3) and Claude (2/3): "a baseline is measured before a treatment"; Codex `visible-provider-subscription-usage` fact 14 (3/3): "transient percentages deliberately not stored"; Codex `visible-skill-brain-boundary` facts 24+25 (2/3); Codex `relationship-no-domain-ontology` fact 7 (2/3) |
| context bytes median −15% | **fail**, narrowly: pooled 14 cases 0.858 (v3 set −16.7%, visible set −14.1%); no case grew |
| output tokens ≤ +20% | pass (Codex +6.5% / −5.4%, Claude +2.5% / +2.4%) |
| agentic no regression | pass: Codex all-gates 15→18, coverage@5 0.556→0.722 but opened bytes 13.6→20.7 KB; Claude 17→17, 0.944→0.972, 12.0→9.9 KB |
| sealed terminal run | not run — visible gates failed |

Reading of the losses: two are dropped facts (the "deliberately not stored" sentence and the
explicit baseline-before-treatment rule did not survive compression), one is a representation
artefact (the arrow notation for a bidirectional rule was misread by Codex although both
directions are present). That is the ladder's "qualification loss": next step, if pursued, is the
split into a structure-only arm (atomic fields, no byte target) and a compression-only arm.
Instrument gap found and fixed in `4cc6dc9`: `summarize.ts` paired only the agentic arm, so the
treatment regressions were first computed by hand. The branch stays as evidence, unmerged.

## Decision (Sebastian, 2026-09-02): parked

No split arms now; the Brain keeps its prose. Kept on the list as a small sandbox test, not a
full run: pick one concept and a handful of its sentences, write a structure-only version (atomic
lines, nothing dropped, bidirectional rules as full sentences), and score it with the existing
oracle harness on the cases that cite that file — a few dozen calls, no branch-wide rewrite. Run
it when a quiet window exists; it does not gate E3 or E4.

