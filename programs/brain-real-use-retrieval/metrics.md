# Metrics: brain-real-use-retrieval

- `expected_path_coverage`: expected concept paths opened divided by all expected concept paths.
- `irrelevant_opened_paths`: Brain concept files opened that were unnecessary for the answer.
- `brain_context_bytes`: exact bytes of opened Brain concept files; indexes and skill instructions
  are reported separately if later included.
- `miss_class_count`: qualifying observations per predefined miss class.
- `explicit_user_acceptance`: count of answers followed by explicit acceptance or an accepted next
  action. No correction is recorded as `none`, not acceptance.

Latency is omitted during collection unless a retrieval action has a clean measured duration. Do
not invent it from the wall time of a compound shell call.
