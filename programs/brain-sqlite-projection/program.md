# Brain SQLite projection

## Goal

Determine whether a rebuildable SQLite read projection adds reliable structured queries or better retrieval to the Markdown Brain without creating a second source of truth.

## Scope boundary

This program freezes evaluation before any SQLite implementation. Markdown remains the only write authority. The treatment may parse and index the Brain, but it may not own knowledge, trust state, provenance, or edits.

## Baseline arms

- Root/subtree indexes remain the human and agent routing layer.
- Natural-question CodeMap, curated-keyword CodeMap, and curated-keyword `rg` use the existing retrieval harness.
- Structured baseline scans current Markdown on every query and returns exact path sets.

## Frozen evaluation

- The 20 existing CodeMap-vs-rg cases are immutable visible regressions, bound by SHA-256.
- Twenty new evaluation questions were written before SQLite code and live in `retrieval-cases.json`.
- Twelve structured cases cover types, status, trust, tags, provenance, links, open questions, authorship, and staleness metadata.
- Projection integrity gates are declared in `cases.json`; they cannot be traded against retrieval quality.

The evaluation file is separated by protocol, not access control. An implementation agent can technically read it, so this is fixed evaluation rather than adversarially secret testing.

## Metrics

Retrieval uses Top-1, Recall@5, MRR@5, median latency, and emitted bytes. Structured queries use exact-set accuracy and latency. Integrity is pass/fail.

## Keep/discard rule

Keep the SQLite projection only when all integrity gates pass, structured exact-set accuracy is 100%, retrieval Recall@5 does not regress against the strongest current arm, and any ranking, latency, or context improvement is large enough to justify another generated artifact. Delete the projection if it merely reproduces current retrieval with more operational complexity.

Embedding search is not part of the first treatment. It requires a separate frozen experiment after the structured/FTS projection is decided.

## Run baseline

```bash
npm run score:brain-sqlite-baseline
```

## Result: discard

The 2026-08-25 treatment fully passed six of seven integrity gates and all twelve structured
exact-set cases. The delete-and-rebuild run reproduced structured results but did not rerun
retrieval, so that gate remains unproven. On the fixed evaluation set, SQLite FTS5 held Recall@5
at 100% but reduced MRR@5 from
`rg`'s 0.975 to 0.967 and took 54.6 ms median instead of 9.8 ms. Structured CLI queries took
54.2 ms instead of the direct Markdown baseline's 2.8 ms. The generated database and Brain-side
experimental CLI were removed. The complete measured output remains in
`results/2026-08/2026-08-25-brain-sqlite-treatment.json`.
