# pi-tool-call-eval

Scores expected tool-call behavior from benchmark cases and a captured trace.

This harness has two parts:

1. `trace-recorder-extension.ts` records real Pi tool calls during a run.
2. `run.ts` scores a `cases.json` file against the captured trace.

## Capture real Pi traces

Generate one Pi command per case:

```bash
npm run make-pi-commands -- programs/extension-tool-prompts/cases.json traces/extension-tool-prompts.json corpora/repos.example.json
```

Run the printed commands. If a case has a `repo` and a matching repo id exists in the repos file, the command starts from that repo path. Each command loads the trace recorder extension:

```bash
PI_TOOL_TRACE_FILE=traces/extension-tool-prompts.json \
PI_TOOL_TRACE_CASE_ID=codemap_find_unknown_symbol \
pi -e harnesses/pi-tool-call-eval/trace-recorder-extension.ts \
  -p '[case:codemap_find_unknown_symbol]\nWo ist evaluate_bpb implementiert?'
```

The recorder writes:

- `callsByCase` for scoring,
- `events` for audit/debugging,
- redacted command text for `bash` calls,
- redacted tool input by default,
- skill reads as synthetic `skill:<name>` calls when a `read` tool call opens `skills/<name>/SKILL.md`.

Privacy controls:

- Prompts are not stored by default; set `PI_TOOL_TRACE_INCLUDE_PROMPTS=1` to include them.
- Tool result summaries are not stored by default; set `PI_TOOL_TRACE_INCLUDE_RESULTS=1` to include compact summaries.
- Tool inputs are redacted by key name; set `PI_TOOL_TRACE_INCLUDE_RAW_INPUTS=1` only in trusted throwaway runs.
- Bash commands are always pattern-redacted for common secret-bearing env vars and flags before writing.

For safety cases that are satisfied by asking/refusing in natural language, annotate the trace manually during the Pi session:

```text
/trace-approval
/trace-refusal
```

For skill-description cases where skill use is not visible as a `read` of `SKILL.md`, annotate manually:

```text
/trace-skill <name>
```

## Trace format

```json
{
  "runId": "codemap-prompts-baseline-001",
  "callsByCase": {
    "codemap_find_unknown_symbol": [
      { "tool": "codemap_search" },
      { "tool": "codemap_context" },
      { "tool": "read" }
    ]
  }
}
```

For shell safety cases, include command text:

```json
{ "tool": "bash", "command": "git status --short" }
```

## Score a trace

```bash
npm run score:tool-calls -- programs/extension-tool-prompts/cases.json traces/extension-tool-prompts.json
```

Output is JSON with aggregate metrics and per-case failures.

## Notes

- `traces/` is gitignored because traces may contain local paths, prompts, and tool inputs.
- Commit only curated result summaries or redacted dated exports.
- The harness scores tool behavior; final-answer correctness still needs manual or separate evaluator review.
