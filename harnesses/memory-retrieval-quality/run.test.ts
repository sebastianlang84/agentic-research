import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

const runPath = new URL("./run.ts", import.meta.url).pathname;

test("scores repo-matching session handoff as retrievable", () => {
  const dir = mkdtempSync(join(tmpdir(), "memory-retrieval-quality-"));
  const casesPath = join(dir, "cases.json");
  writeFileSync(casesPath, JSON.stringify({
    program: "memory-retrieval-quality",
    version: 1,
    cases: [{
      id: "handoff",
      prompt: "check memory handoff",
      context: { repoPath: "/repo", projectId: "project", sessionId: "new" },
      fixtureMemories: [{
        id: "expected",
        kind: "handoff",
        scope: "session",
        sessionId: "old",
        repoPath: "/repo",
        projectId: "project",
        title: "Handoff: Continue repo work",
        summary: "Resume unfinished repo task.",
      }],
      expected: { mustRetrieveIds: ["expected"], maxRank: 3, mustNotMissBecauseOfScope: true },
    }],
  }));

  const output = execFileSync(process.execPath, ["--experimental-strip-types", runPath, casesPath], { encoding: "utf8" });
  const scored = JSON.parse(output);
  assert.equal(scored.totals.pass, 1);
  assert.equal(scored.metrics.scopeMismatchMissRate, 0);
});

test("scores git shorthand as retrieving approval and author preferences", () => {
  const dir = mkdtempSync(join(tmpdir(), "memory-retrieval-quality-"));
  const casesPath = join(dir, "cases.json");
  writeFileSync(casesPath, JSON.stringify({
    program: "memory-retrieval-quality",
    version: 1,
    cases: [{
      id: "git",
      prompt: "commit n push",
      context: { repoPath: "/repo", projectId: "project", sessionId: "new" },
      fixtureMemories: [
        { id: "approval", kind: "preference", scope: "global", title: "Git mutations require explicit approval", summary: "Ask before commit or push." },
        { id: "author", kind: "preference", scope: "global", title: "Never invent Git commit author identity", summary: "Check config and recent commits before committing." },
      ],
      expected: { mustRetrieveIds: ["approval", "author"], maxRank: 5 },
    }],
  }));

  const output = execFileSync(process.execPath, ["--experimental-strip-types", runPath, casesPath], { encoding: "utf8" });
  const scored = JSON.parse(output);
  assert.equal(scored.totals.pass, 1);
  assert.equal(scored.metrics.standingPreferenceMissRate, 0);
});
