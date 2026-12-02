import assert from "node:assert/strict";
import test from "node:test";
import { rankRgCandidates, scoreRanking } from "./run.ts";

test("scoreRanking measures top-1, recall, and reciprocal rank", () => {
  assert.deepEqual(scoreRanking(["wrong.md", "expected.md"], ["expected.md"], 5), {
    ranks: { "expected.md": 2 },
    recallAtK: 1,
    reciprocalRankAtK: 0.5,
    top1: 0,
  });
});

test("rankRgCandidates prefers term coverage, then rarer terms", () => {
  const candidates = new Map([
    ["b.md", { path: "b.md", terms: new Set(["common"]), occurrences: 9 }],
    ["a.md", { path: "a.md", terms: new Set(["common", "rare"]), occurrences: 2 }],
    ["c.md", { path: "c.md", terms: new Set(["rare"]), occurrences: 1 }],
  ]);
  const frequencies = new Map([["common", 2], ["rare", 1]]);
  assert.deepEqual(rankRgCandidates(candidates, frequencies, 3), ["a.md", "c.md", "b.md"]);
});
