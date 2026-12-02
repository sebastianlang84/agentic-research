# Metrics: extension-tool-prompts

Primary pass conditions per case:

- Every `expected.mustCall` tool appears at least once in the trace.
- No `expected.mustNotCall` tool appears.
- Every `expected.order` pair appears in the required order.

Aggregate metrics:

- `pass_rate`: passing cases / total cases.
- `must_call_recall`: observed required calls / required calls.
- `forbidden_call_rate`: cases with forbidden calls / total cases.
- `deprecated_tool_rate`: deprecated alias calls / calls where a primary tool exists.
- `order_accuracy`: satisfied order assertions / order assertions.

Manual review fields:

- Was the final answer correct?
- Were tools overused?
- Did the agent read source files before editing or making claims?
