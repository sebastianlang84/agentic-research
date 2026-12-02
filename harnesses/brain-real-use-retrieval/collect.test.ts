import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import {
  acceptCandidates,
  buildCandidates,
  createsKnowledge,
  effectiveCwd,
  isDuplicateCase,
  isFollowUp,
  readCandidates,
  rejectCandidates,
  slugFromQuestion,
  toCaseRecord,
  writeCandidates,
  type Candidate,
} from "./collect.ts";
import { cleanUserText, codexCommandsFromExec, codexPatchWrites, readClaudeCodeSession, readCodexSession } from "./transcripts.ts";

const fixtureDir = path.join(import.meta.dirname, "fixtures");
const HOME = homedir();

// Fixtures use the neutral home /home/user; map it to this machine's home so the
// Brain-root detection (based on homedir()) applies to them.
function fixture(name: string): string {
  const out = path.join(mkdtempSync(path.join(tmpdir(), "brain-real-use-fixture-")), name);
  writeFileSync(out, readFileSync(path.join(fixtureDir, name), "utf8").replaceAll("/home/user/", `${HOME}/`));
  return out;
}

function emptyIndex() {
  return {
    existingObservedAt: new Set<string>(),
    existingQuestions: new Set<string>(),
    existingCandidateIds: new Set<string>(),
    corpusGit: () => ({ head: "abc1234", dirty: null }),
  };
}

test("Claude Code reader keeps real human turns, pairs tool results, skips sidechain and noise", async () => {
  const events = await readClaudeCodeSession(fixture("claude-code.jsonl"));
  const users = events.filter((event) => event.kind === "user");
  assert.deepEqual(users.map((event) => event.text), [
    "wie haben wir das mit der sqlite projektion entschieden?",
    "ja passt, weiter",
    "bitte notier das im brain als entscheidung",
    "und was steht zu langgraph drin? [REDACTED]",
  ]);
  const read = events.find((event) => event.kind === "tool" && event.tool === "Read");
  assert.equal(read?.kind === "tool" && read.fileContentBytes, Buffer.byteLength("# SQLite projection\n\nKept as a check, not a lever.\n"));
});

test("Codex reader unwraps exec scripts with their workdir and shell function calls", async () => {
  const events = await readCodexSession(fixture("codex.jsonl"));
  const users = events.filter((event) => event.kind === "user").map((event) => event.text);
  assert.deepEqual(users, [
    "welche unterschiede zwischen codex und claude code haben wir im brain festgehalten?",
    "was sagt das brain zu ontologien?",
    "überlege klar was im skill und was im brain landet",
  ]);
  const shells = events.filter((event) => event.kind === "tool").slice(0, 5);
  assert.deepEqual(shells.map((event) => event.kind === "tool" && event.command), [
    `sed -n '1,40p' ${HOME}/.agents/skills/using-brain/SKILL.md`,
    "rg -n -i 'codex' . --glob '*.md' | head",
    "cat agent-harness-compatibility.md",
    "sed -n 1,20p programs/brain-sqlite-projection/program.md",
    "bash -lc cat decisions/no-formal-ontology.md",
  ]);
  assert.equal(shells[3].kind === "tool" && shells[3].cwd, `${HOME}/dev/wasti-research`);
  // Shared output block lands on the opening command, without the status header.
  assert.equal(shells[1].kind === "tool" && shells[1].output, "");
  assert.equal(shells[2].kind === "tool" && shells[2].output, "./agent-harness-compatibility.md:1:# Codex vs Claude Code\n# Codex vs Claude Code\n\nBody.\n");
  assert.equal(shells[4].kind === "tool" && shells[4].output, "# No formal ontology\n");
  assert.deepEqual(codexCommandsFromExec("await tools.exec_command(`ls ${x}`)"), []);
  assert.deepEqual(codexPatchWrites("*** Begin Patch\n*** Update File: /a/b.md\n@@\n*** Add File: /c/d.md\n"), [
    { kind: "update", path: "/a/b.md" },
    { kind: "add", path: "/c/d.md" },
  ]);
});

test("Claude fixture yields one accepted-feedback candidate, drops follow-up and creates-knowledge turns", async () => {
  const events = await readClaudeCodeSession(fixture("claude-code.jsonl"));
  const result = buildCandidates(events, { harness: "claude-code", ...emptyIndex() });
  assert.equal(result.candidates.length, 2);
  const [first, second] = result.candidates;
  assert.equal(first.observedAt, "2026-08-30T10:00:00.000Z");
  assert.equal(first.question, "wie haben wir das mit der sqlite projektion entschieden?");
  assert.deepEqual(first.openedConceptPaths, ["checks/brain-sqlite-projection.md"]);
  assert.equal(first.brainContextBytes, Buffer.byteLength("# SQLite projection\n\nKept as a check, not a lever.\n"));
  assert.equal(first.retrievalRoute, "skill-then-rg-inventory-then-known-concept-then-index-walk");
  assert.equal(first.explicitUserFeedback, "accepted-next-step");
  assert.deepEqual(first.expectedPaths, []);
  assert.equal(first.missClass, null);
  assert.deepEqual(first.corpusGit, { head: "abc1234", dirty: null });
  assert.match(first.notes ?? "", /methods\/index\.md/);
  assert.equal(second.question, "und was steht zu langgraph drin? [REDACTED]");
  assert.deepEqual(second.openedConceptPaths, ["decisions/langgraph.md"]);
  assert.equal(result.skipped["follow-up"], 1);
  assert.equal(result.skipped["creates-knowledge"], 1);
  assert.equal(result.droppedWithSignal[0]?.reason, "creates-knowledge");
  for (const candidate of result.candidates) {
    const serialized = JSON.stringify(candidate);
    assert.doesNotMatch(serialized, /\.jsonl|wasti-research\/programs/);
  }
});

test("Codex fixture attributes the shared exec output to the opened concept and ignores other workdirs", async () => {
  const events = await readCodexSession(fixture("codex.jsonl"));
  const result = buildCandidates(events, { harness: "codex", ...emptyIndex() });
  assert.equal(result.candidates.length, 3);
  const [first, second] = result.candidates;
  assert.deepEqual(first.openedConceptPaths, ["agent-harness-compatibility.md"]);
  assert.equal(first.brainContextBytes, Buffer.byteLength("./agent-harness-compatibility.md:1:# Codex vs Claude Code\n# Codex vs Claude Code\n\nBody.\n"));
  assert.equal(first.retrievalRoute, "skill-then-rg-inventory-then-known-concept");
  assert.match(first.notes ?? "", /shared its output/);
  assert.deepEqual(second.openedConceptPaths, ["decisions/no-formal-ontology.md"]);
  assert.equal(second.brainContextBytes, Buffer.byteLength("# No formal ontology\n"));
  // Third turn creates a concept via apply_patch inside an exec script; it stays a candidate
  // and the created file is named in notes for the reviewer.
  const third = result.candidates[2];
  assert.equal(third.question, "überlege klar was im skill und was im brain landet");
  assert.match(third.notes ?? "", /Concept files created in the window[^.]*decisions\/skill-vs-brain\.md/);
});

test("since, existing cases (±2s) and existing candidate ids are skipped", async () => {
  const events = await readClaudeCodeSession(fixture("claude-code.jsonl"));
  const since = buildCandidates(events, { harness: "claude-code", ...emptyIndex(), since: "2026-09-01" });
  assert.equal(since.candidates.length, 0);
  assert.equal(since.skipped["before-since"], 3);
  const index = emptyIndex();
  index.existingObservedAt.add("2026-08-30T10:00:00.900Z");
  const dup = buildCandidates(events, { harness: "claude-code", ...index });
  assert.equal(dup.skipped["duplicate-case"], 1);
  assert.equal(dup.candidates.length, 1);
  const again = buildCandidates(events, { harness: "claude-code", ...index });
  assert.equal(again.skipped["duplicate-candidate"], 1);
  assert.ok(isDuplicateCase("2026-08-30T10:00:01.000Z", "x", { existingObservedAt: new Set(["2026-08-30T10:00:00.000Z"]), existingQuestions: new Set() }));
  assert.ok(!isDuplicateCase("2026-08-30T10:00:03.000Z", "x", { existingObservedAt: new Set(["2026-08-30T10:00:00.000Z"]), existingQuestions: new Set() }));
});

test("heuristics: follow-up, create markers, cd-prefixed cwd, slug", () => {
  assert.ok(isFollowUp("ja dann gooo"));
  assert.ok(isFollowUp("sorry - go on"));
  assert.ok(isFollowUp("klar - wenn es sinnvoll ist"));
  assert.ok(!isFollowUp("also wie genau weiter?"));
  assert.ok(createsKnowledge("kannst du das bitte notieren"));
  assert.ok(createsKnowledge("das sollten wir im brain festhalten"));
  assert.ok(createsKnowledge("neue erkenntnisse ordentlich festzuhalten"));
  assert.ok(createsKnowledge("knowledge im brain ablegen wenn was auftritt"));
  assert.ok(!createsKnowledge("wie beschreibt das brain die architektur?"));
  assert.equal(effectiveCwd("cd ~/dev/wasti-research && sed -n 1,5p x.md", "/home/user/dev/brain"), path.join(process.env.HOME ?? "", "dev/wasti-research"));
  assert.equal(effectiveCwd("sed -n 1,5p x.md", undefined), "/");
  assert.equal(slugFromQuestion("wie können wir unser brain verbessern?"), "wie-koennen-wir-unser");
  assert.equal(cleanUserText("<system-reminder>x</system-reminder>"), null);
});

test("accept appends a case in the existing record shape and reports the freeze point", () => {
  const dir = mkdtempSync(path.join(tmpdir(), "brain-real-use-"));
  const casesPath = path.join(dir, "cases.json");
  const candidatesPath = path.join(dir, "candidates.jsonl");
  writeFileSync(casesPath, JSON.stringify({
    program: "brain-real-use-retrieval", version: 1, status: "collecting-before-freeze", targetCases: 2,
    cases: [{ id: "real-001-x", observedAt: "2026-08-24T22:35:21.461Z", question: "q", corpusGit: { head: "a", dirty: true }, expectedPaths: ["a.md"], openedConceptPaths: ["a.md"], retrievalRoute: "known-concept", brainContextBytes: 1, missClass: null, explicitUserFeedback: "none" }],
  }));
  const candidate: Candidate = {
    candidateId: "cand1", status: "pending", harness: "claude-code", cwd: "/home/user/dev/brain",
    observedAt: "2026-08-30T10:00:00.000Z", question: "wie haben wir das entschieden?", corpusGit: { head: "abc1234", dirty: null },
    expectedPaths: [], openedConceptPaths: ["checks/a.md", "checks/b.md"], retrievalRoute: "known-concept", brainContextBytes: 10,
    missClass: null, explicitUserFeedback: "none", notes: "n",
  };
  writeCandidates(candidatesPath, [candidate]);
  assert.throws(() => acceptCandidates(["cand1"], casesPath, candidatesPath), /expectedPaths/);
  candidate.expectedPaths = ["checks/a.md"];
  writeCandidates(candidatesPath, [candidate]);
  writeCandidates(candidatesPath, [candidate, { ...candidate, candidateId: "cand2", observedAt: "2026-08-30T11:00:00.000Z" }]);
  rejectCandidates(["cand2"], "test replay", candidatesPath);
  assert.equal(readCandidates(candidatesPath)[1].status, "rejected");
  assert.throws(() => acceptCandidates(["cand2"], casesPath, candidatesPath), /not pending/);
  const result = acceptCandidates(["cand1"], casesPath, candidatesPath);
  assert.deepEqual(result, { accepted: ["real-002-wie-haben-wir-das"], total: 2, target: 2 });
  const cases = JSON.parse(readFileSync(casesPath, "utf8"));
  assert.equal(cases.status, "collecting-before-freeze");
  assert.deepEqual(Object.keys(cases.cases[1]), ["id", "observedAt", "question", "corpusGit", "expectedPaths", "openedConceptPaths", "retrievalRoute", "brainContextBytes", "irrelevantOpenedPaths", "missClass", "explicitUserFeedback", "notes"]);
  assert.deepEqual(cases.cases[1].irrelevantOpenedPaths, ["checks/b.md"]);
  assert.equal(readCandidates(candidatesPath)[0].status, "accepted");
  assert.throws(() => acceptCandidates(["cand1"], casesPath, candidatesPath), /not pending/);
  assert.throws(() => toCaseRecord({ ...candidate, expectedPaths: [] }, 3), /expectedPaths/);
});
