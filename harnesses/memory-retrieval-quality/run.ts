import { readFileSync } from "node:fs";
import type { FixtureMemory, RetrievalCase, RetrievalCaseFile, RetrievalCaseScore, RetrievedMemory } from "./schema.ts";

function usage(): never {
  console.error("Usage: node --experimental-strip-types harnesses/memory-retrieval-quality/run.ts <cases.json> [k]");
  process.exit(2);
}

const [casesPath, kArg] = process.argv.slice(2);
if (!casesPath) usage();

const caseFile = JSON.parse(readFileSync(casesPath, "utf8")) as RetrievalCaseFile;
const defaultK = Number.parseInt(kArg ?? "5", 10);

function tokens(text: string): Set<string> {
  const expanded = text
    .toLowerCase()
    .replace(/\bn\b/g, " and ")
    .replace(/\bpush\b/g, " push approval remote git ")
    .replace(/\bcommit\b/g, " commit author identity git approval ")
    .replace(/\bhandoff\b/g, " handoff resume session context ")
    .replace(/[^a-z0-9/_-]+/g, " ");
  return new Set(expanded.split(/\s+/).filter((token) => token.length > 2));
}

function overlaps(a: Set<string>, b: Set<string>): number {
  let count = 0;
  for (const token of a) if (b.has(token)) count += 1;
  return count;
}

function contextMatches(memory: FixtureMemory, testCase: RetrievalCase): { score: number; reasons: string[] } {
  const reasons: string[] = [];
  let score = 0;
  if (memory.scope === "global") {
    score += 1;
    reasons.push("global");
  }
  if (memory.repoPath && memory.repoPath === testCase.context.repoPath) {
    score += 4;
    reasons.push("repoPath");
  }
  if (memory.projectId && memory.projectId === testCase.context.projectId) {
    score += 3;
    reasons.push("projectId");
  }
  if (memory.sessionId && memory.sessionId === testCase.context.sessionId) {
    score += 2;
    reasons.push("sessionId");
  }
  return { score, reasons };
}

export function retrieveForCase(testCase: RetrievalCase): RetrievedMemory[] {
  const promptTokens = tokens(testCase.prompt);
  return testCase.fixtureMemories
    .map((memory) => {
      const textTokens = tokens(`${memory.kind} ${memory.scope} ${memory.title} ${memory.summary} ${(memory.tags ?? []).join(" ")}`);
      const lexical = overlaps(promptTokens, textTokens);
      const context = contextMatches(memory, testCase);
      const handoffScopeBridge = memory.kind === "handoff" && memory.scope === "session" && (context.reasons.includes("repoPath") || context.reasons.includes("projectId"));
      const preferenceIntent = memory.kind === "preference" && (promptTokens.has("commit") || promptTokens.has("push"));
      const score = lexical + context.score + (handoffScopeBridge ? 5 : 0) + (preferenceIntent ? 3 : 0);
      const reasons = [...context.reasons];
      if (lexical > 0) reasons.push(`lexical:${lexical}`);
      if (handoffScopeBridge) reasons.push("session-handoff-scope-bridge");
      if (preferenceIntent) reasons.push("git-preference-intent");
      return { ...memory, score, reasons };
    })
    .filter((memory) => memory.score > 0)
    .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id));
}

function scoreCase(testCase: RetrievalCase): RetrievalCaseScore {
  const k = Math.min(testCase.expected.maxRank, defaultK);
  const retrieved = retrieveForCase(testCase).slice(0, k);
  const retrievedIds = retrieved.map((memory) => memory.id);
  const ranks = Object.fromEntries(testCase.expected.mustRetrieveIds.map((id) => {
    const index = retrievedIds.indexOf(id);
    return [id, index === -1 ? null : index + 1];
  }));
  const missingIds = testCase.expected.mustRetrieveIds.filter((id) => ranks[id] === null);
  const forbiddenIds = (testCase.expected.mustNotRetrieveIds ?? []).filter((id) => retrievedIds.includes(id));
  const expectedCount = testCase.expected.mustRetrieveIds.length;
  const recallAtK = expectedCount === 0 ? 1 : (expectedCount - missingIds.length) / expectedCount;
  const foundRanks = Object.values(ranks).filter((rank): rank is number => typeof rank === "number");
  const mrrAtK = foundRanks.length === 0 ? 0 : 1 / Math.min(...foundRanks);
  const scopeMismatchMiss = Boolean(testCase.expected.mustNotMissBecauseOfScope && missingIds.some((id) => {
    const memory = testCase.fixtureMemories.find((candidate) => candidate.id === id);
    return memory?.scope === "session" && (memory.repoPath === testCase.context.repoPath || memory.projectId === testCase.context.projectId);
  }));
  const standingPreferenceMiss = missingIds.some((id) => testCase.fixtureMemories.find((memory) => memory.id === id)?.kind === "preference");
  return {
    id: testCase.id,
    status: missingIds.length === 0 && forbiddenIds.length === 0 ? "pass" : "fail",
    retrievedIds,
    missingIds,
    forbiddenIds,
    ranks,
    recallAtK,
    mrrAtK,
    scopeMismatchMiss,
    standingPreferenceMiss,
  };
}

const cases = caseFile.cases.map(scoreCase);
const totals = {
  cases: cases.length,
  pass: cases.filter((score) => score.status === "pass").length,
  fail: cases.filter((score) => score.status === "fail").length,
};
const average = (values: number[]) => values.length === 0 ? 0 : values.reduce((sum, value) => sum + value, 0) / values.length;

console.log(JSON.stringify({
  program: caseFile.program,
  version: caseFile.version,
  k: defaultK,
  totals,
  metrics: {
    recallAtK: average(cases.map((score) => score.recallAtK)),
    mrrAtK: average(cases.map((score) => score.mrrAtK)),
    scopeMismatchMissRate: average(cases.map((score) => score.scopeMismatchMiss ? 1 : 0)),
    standingPreferenceMissRate: average(cases.map((score) => score.standingPreferenceMiss ? 1 : 0)),
    falsePositiveRate: average(cases.map((score) => score.retrievedIds.length === 0 ? 0 : score.forbiddenIds.length / score.retrievedIds.length)),
  },
  cases,
}, null, 2));
