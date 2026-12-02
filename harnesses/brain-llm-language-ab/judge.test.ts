import assert from "node:assert/strict";
import test from "node:test";
import { answerForSemanticJudge, buildJudgePrompt, orderJudgeRecords } from "./judge.ts";
import type { AnswerCase } from "./schema.ts";

const testCase: AnswerCase = {
  id: "trust-a",
  class: "trust",
  question: "What is authoritative?",
  contextPaths: ["a.md"],
  requiredFacts: ["A is draft."],
  critical: true,
};

test("answerForSemanticJudge withholds deterministic trust and source paths", () => {
  assert.deepEqual(answerForSemanticJudge({
    answer: "A is draft.",
    claims: ["A is draft."],
    sourcePaths: ["a.md"],
    trustState: "draft-unverified",
  }), {
    answer: "A is draft.",
    claims: ["A is draft."],
  });
});

test("buildJudgePrompt rejects source copying as an answer and omits trust labels", () => {
  const prompt = buildJudgePrompt(testCase, [{ path: "a.md", content: "status: draft" }], [{
    runKey: "run-a",
    status: "success",
    harness: "codex",
    caseId: "trust-a",
    repeat: 1,
    answer: { answer: "A is draft.", claims: [], sourcePaths: ["a.md"], trustState: "draft-unverified" },
  }]);
  assert.match(prompt, /merely copies or pastes source text/i);
  assert.doesNotMatch(prompt, /draft-unverified/);
  assert.doesNotMatch(prompt, /sourcePaths/);
});

test("orderJudgeRecords is deterministic and preserves every arm and repeat", () => {
  const records = ["baseline-1", "baseline-2", "baseline-3", "treatment-1", "treatment-2", "treatment-3"].map((runKey, index) => ({
    runKey,
    status: "success",
    harness: "codex" as const,
    caseId: "trust-a",
    repeat: index % 3 + 1,
    arm: index < 3 ? "baseline" : "treatment",
    answer: {},
  }));
  const first = orderJudgeRecords(records);
  const second = orderJudgeRecords([...records].reverse());
  assert.deepEqual(first.map((record) => record.runKey), second.map((record) => record.runKey));
  assert.deepEqual(new Set(first.map((record) => record.runKey)), new Set(records.map((record) => record.runKey)));
});
