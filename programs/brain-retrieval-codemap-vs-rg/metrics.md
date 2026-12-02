# Metrics: brain-retrieval-codemap-vs-rg

- `top1_accuracy`: fraction of questions whose first distinct file is an expected concept.
- `recall_at_5`: fraction of expected concept paths present among the first five distinct files.
- `mrr_at_5`: mean reciprocal rank of the first expected path within five results.
- `median_latency_ms`: median process runtime over five repetitions per question.
- `mean_output_bytes`: mean bytes emitted by the retrieval command before the harness reduces it to ranked paths.

Quality is primary. Latency and output bytes break ties and expose the cost of retrieval. Output bytes are only a proxy for agent context: CodeMap emits snippets, while the `rg` arm emits all matching lines as JSON for deterministic ranking.
