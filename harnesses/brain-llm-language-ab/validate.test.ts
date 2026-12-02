import assert from "node:assert/strict";
import test from "node:test";
import { isRunnableCaseStatus } from "./schema.ts";
import { validateCaseFile } from "./validate.ts";
import type { RepresentationCaseFile } from "./schema.ts";

function validCaseFile(): RepresentationCaseFile {
  return {
    program: "brain-llm-language-ab",
    version: 1,
    frozenAt: "2026-08-25T23:21:25+02:00",
    status: "frozen-before-baseline",
    brainCommit: "abc123",
    selectedPaths: ["concept.md"],
    answerCases: [{
      id: "answer",
      class: "trust",
      question: "What is trusted?",
      contextPaths: ["concept.md"],
      requiredFacts: ["The trust state."],
      critical: true,
    }],
    retrievalCases: [{
      id: "retrieve",
      class: "trust",
      question: "Where is trust defined?",
      expectedPaths: ["concept.md"],
      rgTerms: ["trust"],
    }],
  };
}

test("accepts a frozen representation case file", () => {
  assert.doesNotThrow(() => validateCaseFile(validCaseFile()));
});

test("rejects a case that points outside the selected corpus", () => {
  const cases = validCaseFile();
  cases.answerCases[0].contextPaths = ["missing.md"];
  assert.throws(() => validateCaseFile(cases), /not selected/);
});

test("rejects duplicate ids across answer and retrieval cases", () => {
  const cases = validCaseFile();
  cases.retrievalCases[0].id = "answer";
  assert.throws(() => validateCaseFile(cases), /duplicate case id/);
});

test("v3 requires deterministic trust expectations on every answer case", () => {
  const cases = validCaseFile();
  cases.program = "brain-llm-representation-v3";
  assert.throws(() => validateCaseFile(cases), /expectedTrust is required/);
  cases.answerCases[0].expectedTrust = "draft-unverified";
  assert.doesNotThrow(() => validateCaseFile(cases));
});

test("runners accept frozen visible and sealed terminal case states only", () => {
  assert.equal(isRunnableCaseStatus("frozen-before-baseline"), true);
  assert.equal(isRunnableCaseStatus("sealed-before-treatment"), true);
  assert.equal(isRunnableCaseStatus("draft"), false);
});
