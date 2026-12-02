# Metrics: brain-sqlite-projection

- `structured_exact_set_accuracy`: fraction of structured cases whose complete sorted path set exactly matches ground truth. Required: `1.0`.
- `top1_accuracy`, `recall_at_5`, `mrr_at_5`: retrieval quality from the shared Brain retrieval harness.
- `median_latency_ms`: five-run median for each query and aggregate arm.
- `mean_output_bytes`: retrieval-command output before reduction to paths; a proxy, not final agent context.
- `projection_fidelity`: exact equality for concepts, links, sources, tags, status, generation metadata, and verification metadata. Required: `1.0` for every relation.
- `deterministic_rebuild`: two builds from identical Markdown produce the same logical rows and digest. Required: pass.
- `delete_and_rebuild`: deleting the database and rebuilding restores every accepted query result. Required: pass.
- `stale_detection`: a Markdown mutation makes the projection refuse or report stale results until rebuild. Required: pass.
- `write_authority`: no supported operation writes durable knowledge only to SQLite. Required: pass.

Integrity gates are not averaged. One failure rejects the treatment.
