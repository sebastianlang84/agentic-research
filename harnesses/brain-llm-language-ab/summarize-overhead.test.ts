import assert from "node:assert/strict";
import test from "node:test";
import { summarizeOverhead } from "./summarize-overhead.ts";

const baseline = [
  { runKey: "baseline:codex:case-a:1", status: "success", harness: "codex", caseId: "case-a", repeat: 1, brainCommit: "abc", caseSetSha256: "cases", harnessVersion: "codex-v1", requestedModel: "gpt", promptVersion: 2, contextBytes: 400, usage: { inputTokens: 1_100 } },
  { runKey: "baseline:codex:case-a:2", status: "success", harness: "codex", caseId: "case-a", repeat: 2, brainCommit: "abc", caseSetSha256: "cases", harnessVersion: "codex-v1", requestedModel: "gpt", promptVersion: 2, contextBytes: 400, usage: { inputTokens: 1_100 } },
  { runKey: "baseline:codex:case-a:3", status: "success", harness: "codex", caseId: "case-a", repeat: 3, brainCommit: "abc", caseSetSha256: "cases", harnessVersion: "codex-v1", requestedModel: "gpt", promptVersion: 2, contextBytes: 400, usage: { inputTokens: 1_100 } },
];

const empty = [
  { runKey: "empty:baseline:codex:case-a:1", status: "success", harness: "codex", caseId: "case-a", repeat: 1, brainCommit: "abc", caseSetSha256: "cases", harnessVersion: "codex-v1", requestedModel: "gpt", promptVersion: 2, contextMode: "empty", contextBytes: 0, usage: { inputTokens: 1_000 } },
];

test("summarizeOverhead measures marginal context cost against matching empty control", () => {
  const summary = summarizeOverhead(baseline, empty);
  assert.equal(summary.pairs.length, 1);
  assert.deepEqual(summary.pairs[0], {
    harness: "codex",
    caseId: "case-a",
    harnessVersion: "codex-v1",
    requestedModel: "gpt",
    baselineRepeats: 3,
    emptyRepeats: 1,
    medianBaselineInputTokens: 1_100,
    medianEmptyInputTokens: 1_000,
    marginalContextTokens: 100,
    baselineContextBytes: 400,
    marginalShareOfBaseline: 100 / 1_100,
    measurementStatus: "nonnegative",
    fifteenPercentTotalReductionReachableByDeletingAllContext: false,
  });
});

test("summarizeOverhead rejects mismatched provider versions", () => {
  const mismatched = [{ ...empty[0], harnessVersion: "codex-v2" }];
  assert.throws(() => summarizeOverhead(baseline, mismatched), /harness version mismatch/);
});

test("summarizeOverhead rejects missing controls", () => {
  assert.throws(() => summarizeOverhead(baseline, []), /missing empty control/);
});

test("summarizeOverhead preserves negative marginals as instability evidence", () => {
  const noisy = [{ ...empty[0], usage: { inputTokens: 1_200 } }];
  const summary = summarizeOverhead(baseline, noisy);
  assert.equal(summary.pairs[0].marginalContextTokens, -100);
  assert.equal(summary.pairs[0].measurementStatus, "negative-provider-marginal");
  assert.equal(summary.harnesses.codex?.negativeMarginalCases, 1);
});
