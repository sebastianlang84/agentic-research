import assert from "node:assert/strict";
import test from "node:test";
import { summarizeNull } from "./summarize-null.ts";

test("summarizeNull reports recall by degenerate variant and flags verbatim copying", () => {
  const runs = [
    { runKey: "null:codex:a:1", status: "success", harness: "codex", caseId: "a", nullVariant: "empty-answer" },
    { runKey: "null:codex:a:2", status: "success", harness: "codex", caseId: "a", nullVariant: "question-restatement" },
    { runKey: "null:codex:a:3", status: "success", harness: "codex", caseId: "a", nullVariant: "verbatim-source" },
  ];
  const batches = [{
    status: "success",
    judgedHarness: "codex",
    judgeHarness: "claude",
    judgments: [
      { runKey: "null:codex:a:1", requiredFacts: [{ factIndex: 1, verdict: "missing" }] },
      { runKey: "null:codex:a:2", requiredFacts: [{ factIndex: 1, verdict: "missing" }] },
      { runKey: "null:codex:a:3", requiredFacts: [{ factIndex: 1, verdict: "supported" }] },
    ],
  }];
  const summary = summarizeNull(runs, batches);
  assert.equal(summary.variants["empty-answer"].requiredFactRecall, 0);
  assert.equal(summary.variants["verbatim-source"].requiredFactRecall, 1);
  assert.equal(summary.decision, "rewrite-judge-before-baseline");
});
