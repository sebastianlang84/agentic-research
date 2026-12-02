# Metrics: memory-retrieval-quality

- `recall_at_k`: fraction of expected memory ids retrieved within rank `k`.
- `mrr_at_k`: reciprocal rank of the first expected memory within rank `k`.
- `scope_mismatch_miss_rate`: fraction of cases where a memory with matching repo/project metadata is missed because its stored scope differs from the query scope.
- `standing_preference_miss_rate`: fraction of durable preferences/corrections expected for a turn but absent from retrieved context.
- `false_positive_rate`: fraction of retrieved memories that are unrelated to the case intent or runtime context.

A case fails if any `mustRetrieveIds` item is absent within `maxRank`.
