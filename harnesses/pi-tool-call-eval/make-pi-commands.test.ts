import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

const scriptPath = new URL("./make-pi-commands.ts", import.meta.url).pathname;

test("make-pi-commands emits cd-wrapped commands for known repo ids", () => {
  const dir = mkdtempSync(join(tmpdir(), "wasti-make-pi-"));
  const casesPath = join(dir, "cases.json");
  const reposPath = join(dir, "repos.json");
  writeFileSync(casesPath, JSON.stringify({ program: "p", version: 1, cases: [{ id: "c1", repo: "repo1", prompt: "Hello" }] }));
  writeFileSync(reposPath, JSON.stringify({ repos: [{ id: "repo1", path: dir }] }));

  const output = execFileSync(process.execPath, ["--experimental-strip-types", scriptPath, casesPath, join(dir, "trace.json"), reposPath], { encoding: "utf8" });
  assert.match(output, new RegExp(`^\\(cd '${dir.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}' && `));
  assert.match(output, /PI_TOOL_TRACE_CASE_ID='c1'/);
  assert.match(output, /\$'\[case:c1\]\\nHello'/);
});

test("make-pi-commands fails on unknown repo ids", () => {
  const dir = mkdtempSync(join(tmpdir(), "wasti-make-pi-"));
  const casesPath = join(dir, "cases.json");
  const reposPath = join(dir, "repos.json");
  writeFileSync(casesPath, JSON.stringify({ program: "p", version: 1, cases: [{ id: "c1", repo: "missing", prompt: "Hello" }] }));
  writeFileSync(reposPath, JSON.stringify({ repos: [] }));

  const result = spawnSync(process.execPath, ["--experimental-strip-types", scriptPath, casesPath, join(dir, "trace.json"), reposPath], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Missing repo ids/);
});


test("make-pi-commands fails on missing configured repo paths", () => {
  const dir = mkdtempSync(join(tmpdir(), "wasti-make-pi-"));
  const casesPath = join(dir, "cases.json");
  const reposPath = join(dir, "repos.json");
  writeFileSync(casesPath, JSON.stringify({ program: "p", version: 1, cases: [{ id: "c1", repo: "repo1", prompt: "Hello" }] }));
  writeFileSync(reposPath, JSON.stringify({ repos: [{ id: "repo1", path: join(dir, "does-not-exist") }] }));

  const result = spawnSync(process.execPath, ["--experimental-strip-types", scriptPath, casesPath, join(dir, "trace.json"), reposPath], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Configured repo paths do not exist/);
});
