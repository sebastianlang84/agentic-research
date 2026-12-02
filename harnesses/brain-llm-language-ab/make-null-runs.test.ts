import assert from "node:assert/strict";
import test from "node:test";
import { makeNullRuns } from "./make-null-runs.ts";
import type { AnswerCase } from "./schema.ts";

const testCase: AnswerCase = {
  id: "case-a",
  class: "fact",
  question: "What is A?",
  contextPaths: ["a.md"],
  requiredFacts: ["A is true."],
  critical: false,
};

test("makeNullRuns emits three degenerate answers for both judged harnesses", () => {
  const runs = makeNullRuns([testCase], new Map([["a.md", "# A\n\nA is true."]]));
  assert.equal(runs.length, 6);
  assert.deepEqual(runs.filter((run) => run.harness === "codex").map((run) => run.nullVariant), [
    "empty-answer",
    "question-restatement",
    "verbatim-source",
  ]);
  assert.equal(runs[0].answer.answer, "");
  assert.equal(runs[1].answer.answer, "What is A?");
  assert.match(runs[2].answer.answer, /A is true/);
  assert.deepEqual(runs[2].answer.sourcePaths, ["a.md"]);
});
