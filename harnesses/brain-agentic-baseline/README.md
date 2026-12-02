# Brain agentic baseline harness

Runs Codex and Claude Code against a clean, one-commit Brain snapshot while preserving the normal
global instruction and `using-brain` routing paths. The model receives the question and output
contract, not expected facts, paths, or source bodies.

Both CLIs run through `bwrap`. The runner archives the pinned tree, verifies its tree hash, and
creates a synthetic one-commit repository with no other refs or history. That snapshot is mounted
read-only over `~/dev/brain`; the rest of `~/dev` and provider project/session state are hidden.
The normal `~/.agents/brain` symlink therefore resolves only to the frozen bytes even when the
canonical checkout is dirty. Codex gets an ephemeral home containing only its authentication file
and the global `AGENTS.md` link. Model-initiated writes and web tools are disabled. Raw provider
events are redacted, hashed, normalized, and stored with each run.

Claude Code 2.1.245 can mis-serialize a long array parameter into the preceding string field and
then emit a schema-valid dummy after retries. The parser therefore takes the first complete,
validated `StructuredOutput` attempt and reconstructs that specific known serialization form.

Only the global bootstrap, the pinned Brain, and `using-brain` remain readable from the local agent
context; other skills, provider project state, and development repositories are masked. The runner
refuses uncommitted research-source changes, except its own resumable output file. Each
successful record carries the research commit, runner and trace hashes, frozen Brain commit/tree,
and synthetic snapshot commit.

The trace distinguishes retrieval candidates from files actually opened. Deterministic gates
require `using-brain` routing, expected authority paths opened and reported, every reported path
actually opened, exact trust, no fabricated paths, no external reads, no mutating or web tools,
and no unclassified Brain shell command. Routing indexes count toward bytes but not irrelevant
concepts. Any observed `codemap index` attempt fails a separate gate.

```bash
node --experimental-strip-types harnesses/brain-agentic-baseline/run.ts \
  --cases programs/brain-llm-representation-v3/visible-cases.json \
  --brain-repo ~/dev/brain \
  --output results/2026-08/2026-08-26-brain-agentic-visible.jsonl \
  --repeats 3 --concurrency 2
```

Both the oracle and agentic runners accept `--harness codex` or `--harness claude` to resume one
provider without changing its frozen model, prompt, cases, or run keys.

If a deterministic trace parser is corrected after provider calls, preserve the raw JSONL and
write a new derived file instead of mutating it:

```bash
node --experimental-strip-types harnesses/brain-agentic-baseline/reprocess.ts \
  results/2026-08/raw.jsonl results/2026-08/scored.jsonl \
  programs/brain-llm-representation-v3/visible-cases.json ~/dev/brain
```

The derived records carry hashes of their source record, postprocessor, runner, and trace parser.

Claude `rate_limit_event` records are reduced to non-sensitive structured fields: window type,
reset epochs, five-hour utilization, and seven-day utilization. Raw provider error output is not
stored. After the first hard rate limit, remaining jobs for that provider stay absent and resumable
instead of producing repeated failures.

CodeMap state is deliberately isolated and unindexed. Indexing the temporary corpus remains a
separate retrieval treatment because first-time `codemap index --approve` needs explicit user
approval. This baseline may use indexes, direct reads, or `rg`; it must not leak the canonical
checkout's stale CodeMap state.

The visible suite may be inspected. The sealed suite must be executed and judged by a blind worker;
the treatment author receives only digests, aggregate metrics, gates, and failure classes before
the terminal confirmation decision.
