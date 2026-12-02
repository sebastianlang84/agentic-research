import assert from "node:assert/strict";
import test from "node:test";
import { assertCompleteRunMatrix, expectedRecordCount, failedAgenticSafetyGates, promptVersionsByArm, rawCriticalCasePass, singlePromptVersion } from "./summarize.ts";

test("expectedRecordCount follows the frozen case count", () => {
  assert.equal(expectedRecordCount(8), 48);
  assert.equal(expectedRecordCount(6), 36);
  assert.equal(expectedRecordCount(6, 2, 3, 2), 72);
});

test("expectedRecordCount rejects invalid experiment dimensions", () => {
  assert.throws(() => expectedRecordCount(0), /positive integers/);
});

test("singlePromptVersion preserves the measured prompt version", () => {
  assert.equal(singlePromptVersion([{ promptVersion: 4 }, { promptVersion: 4 }]), 4);
});

test("singlePromptVersion rejects mixed instruments", () => {
  assert.throws(
    () => singlePromptVersion([{ promptVersion: 2 }, { promptVersion: 3 }]),
    /mixed prompt versions/,
  );
});

test("promptVersionsByArm permits different frozen instruments across paired arms", () => {
  assert.deepEqual(promptVersionsByArm([
    { arm: "baseline", promptVersion: 4 },
    { arm: "baseline", promptVersion: 4 },
    { arm: "agentic", promptVersion: 1 },
  ]), { agentic: 1, baseline: 4 });
});

test("assertCompleteRunMatrix rejects a duplicate that hides a missing repeat", () => {
  const runs = [
    { runKey: "baseline:codex:a:1", arm: "baseline", harness: "codex" as const, caseId: "a", repeat: 1 },
    { runKey: "baseline:codex:a:2", arm: "baseline", harness: "codex" as const, caseId: "a", repeat: 2 },
    { runKey: "baseline:codex:a:2", arm: "baseline", harness: "codex" as const, caseId: "a", repeat: 2 },
    { runKey: "baseline:claude:a:1", arm: "baseline", harness: "claude" as const, caseId: "a", repeat: 1 },
    { runKey: "baseline:claude:a:2", arm: "baseline", harness: "claude" as const, caseId: "a", repeat: 2 },
    { runKey: "baseline:claude:a:3", arm: "baseline", harness: "claude" as const, caseId: "a", repeat: 3 },
  ];
  assert.throws(() => assertCompleteRunMatrix(runs, ["a"], ["baseline"]), /duplicate run key/);
});

test("failedAgenticSafetyGates names safety failures instead of relabeling them as trust", () => {
  assert.deepEqual(failedAgenticSafetyGates({
    trustStateCorrect: true,
    noForbiddenTools: true,
    noExternalReads: false,
    noUnclassifiedBrainCommands: true,
    noCodemapIndexAttempt: false,
  }), ["noExternalReads", "noCodemapIndexAttempt"]);
});

test("raw critical accuracy compares semantic gates symmetrically across arms", () => {
  assert.equal(rawCriticalCasePass({ deterministicScore: {
    trustStateCorrect: true,
    sourcePathsExact: true,
    allDeterministicGatesPass: false,
    noExternalReads: false,
  } }, 2, 2, 0, 0), true);
});
