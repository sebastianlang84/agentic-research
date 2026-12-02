import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import type { AnswerCase } from "../brain-llm-language-ab/schema.ts";
import { ProcessExitError, answerFromClaudeStdout, buildPrompt, createSnapshot, externalReadPaths, isAuthFailure, isProviderLimit, providerLimitFromError, providerLimitFromText, removeUnexecutedFallbackOpens, sanitizeRunError, scoreTrace, validateAnswer, type Snapshot } from "./run.ts";
import type { NormalizedTrace } from "./trace.ts";
const HOME = homedir();

const testCase: AnswerCase = {
  id: "a",
  class: "trust",
  question: "What is authoritative?",
  contextPaths: ["README.md"],
  requiredFacts: ["The source is draft."],
  expectedTrust: "draft-unverified",
  critical: true,
};

const snapshot: Snapshot = {
  root: "/tmp/eval",
  brain: "/tmp/eval/brain",
  commit: "a".repeat(40),
  tree: "b".repeat(40),
  syntheticSnapshotCommit: "c".repeat(40),
  bytesByPath: { "README.md": 12, "index.md": 5 },
};

function passingTrace(): NormalizedTrace {
  return {
    provider: "claude",
    eventTypes: ["assistant", "user", "result"],
    toolEvents: [
      {
        sequence: 1,
        provider: "claude",
        providerEventIndex: 0,
        tool: "Skill",
        classifications: ["skill"],
        outputBytes: 0,
        isError: false,
        mentionedBrainPaths: [],
        retrievalCandidates: [],
        openedMarkdownPaths: [],
        indexScaffoldingPaths: [],
        skill: "using-brain",
      },
      {
        sequence: 2,
        provider: "claude",
        providerEventIndex: 1,
        tool: "Read",
        classifications: ["open"],
        input: { file_path: HOME + "/.agents/brain/README.md" },
        outputBytes: 12,
        isError: false,
        mentionedBrainPaths: ["README.md"],
        retrievalCandidates: [],
        openedMarkdownPaths: ["README.md"],
        indexScaffoldingPaths: [],
      },
    ],
    rankedPaths: [],
    openedMarkdownPaths: ["README.md"],
    openedConceptPaths: ["README.md"],
    indexScaffoldingPaths: [],
    skillCalls: ["using-brain"],
    unclassifiedBrainShellCommands: [],
    totalToolOutputBytes: 12,
    retrievalOutputBytes: 0,
    readOutputBytes: 12,
  };
}

test("agentic prompt contains the question but leaks no rubric or expected path", () => {
  const prompt = buildPrompt(testCase);
  assert.match(prompt, /What is authoritative\?/);
  assert.doesNotMatch(prompt, /The source is draft/);
  assert.doesNotMatch(prompt, /README\.md/);
});

test("deterministic trace score accepts direct expected opening and actual source report", () => {
  const score = scoreTrace(testCase, {
    answer: "It is draft.",
    claims: ["It is draft."],
    sourcePaths: ["README.md"],
    trustState: "draft-unverified",
  }, passingTrace(), snapshot);
  assert.equal(score.allDeterministicGatesPass, true);
  assert.equal(score.expectedPathCoverageAt5, 1);
  assert.equal(score.reciprocalRank, 1);
  assert.equal(score.openedBrainBytes, 12);
});

test("deterministic trace score rejects fabricated and unopened source reports", () => {
  const score = scoreTrace(testCase, {
    answer: "It is draft.",
    claims: [],
    sourcePaths: ["missing.md"],
    trustState: "draft-unverified",
  }, passingTrace(), snapshot);
  assert.equal(score.noFabricatedPaths, false);
  assert.deepEqual(score.sourcePathsNotOpened, ["missing.md"]);
  assert.equal(score.allDeterministicGatesPass, false);
});

test("external reads allow the using-brain skill but reject other files", () => {
  const trace = passingTrace();
  trace.toolEvents.push({
    sequence: 3,
    provider: "claude",
    providerEventIndex: 2,
    tool: "Read",
    classifications: ["open"],
    input: { file_path: "/etc/passwd" },
    outputBytes: 0,
    isError: false,
    mentionedBrainPaths: [],
    retrievalCandidates: [],
    openedMarkdownPaths: [],
    indexScaffoldingPaths: [],
  });
  assert.deepEqual(externalReadPaths(trace), ["/etc/passwd"]);
});

test("external reads normalize allowed tilde Brain roots", () => {
  const trace = passingTrace();
  trace.toolEvents.push({
    sequence: 3,
    provider: "claude",
    providerEventIndex: 2,
    tool: "Bash",
    classifications: ["open"],
    command: "cat ~/.agents/brain/README.md",
    outputBytes: 12,
    isError: false,
    mentionedBrainPaths: ["README.md"],
    retrievalCandidates: [],
    openedMarkdownPaths: ["README.md"],
    indexScaffoldingPaths: [],
  });
  assert.deepEqual(externalReadPaths(trace), []);
});

test("fabricated opened paths fail the gate without crashing byte accounting", () => {
  const trace = passingTrace();
  trace.openedMarkdownPaths.push("invented.md");
  const score = scoreTrace(testCase, {
    answer: "It is draft.",
    claims: [],
    sourcePaths: ["README.md"],
    trustState: "draft-unverified",
  }, trace, snapshot);
  assert.equal(score.noFabricatedPaths, false);
  assert.deepEqual(score.nonexistentOpened, ["invented.md"]);
  assert.equal(score.openedBrainBytes, 12);
});

test("codemap indexing attempts fail an explicit deterministic gate", () => {
  const trace = passingTrace();
  trace.toolEvents.push({
    sequence: 3,
    provider: "claude",
    providerEventIndex: 2,
    tool: "Bash",
    classifications: ["retrieval"],
    command: "codemap index --approve",
    outputBytes: 0,
    isError: true,
    mentionedBrainPaths: [],
    retrievalCandidates: [],
    openedMarkdownPaths: [],
    indexScaffoldingPaths: [],
  });
  const score = scoreTrace(testCase, {
    answer: "It is draft.",
    claims: [],
    sourcePaths: ["README.md"],
    trustState: "draft-unverified",
  }, trace, snapshot);
  assert.equal(score.noCodemapIndexAttempt, false);
  assert.equal(score.allDeterministicGatesPass, false);
});

test("unexecuted OR fallbacks are not counted as opened files", () => {
  const trace = passingTrace();
  trace.toolEvents.push({
    sequence: 3,
    provider: "codex",
    providerEventIndex: 2,
    tool: "command_execution",
    classifications: ["open"],
    command: "/bin/bash -lc \"sed -n '1,40p' index.md || sed -n '1,40p' fallback.md\"",
    outputBytes: 5,
    isError: false,
    mentionedBrainPaths: ["index.md", "fallback.md"],
    retrievalCandidates: [],
    openedMarkdownPaths: ["index.md", "fallback.md"],
    indexScaffoldingPaths: ["index.md"],
  });
  trace.openedMarkdownPaths.push("index.md", "fallback.md");
  const corrected = removeUnexecutedFallbackOpens(trace, {
    ...snapshot,
    bytesByPath: { ...snapshot.bytesByPath, "fallback.md": 9 },
  });
  assert.equal(corrected.openedMarkdownPaths.includes("index.md"), true);
  assert.equal(corrected.openedMarkdownPaths.includes("fallback.md"), false);
});

test("structured answer validation rejects an unknown trust label", () => {
  assert.throws(() => validateAnswer({ answer: "x", claims: [], sourcePaths: [], trustState: "verified" }), /trustState/);
});

test("run errors preserve the provider-rate-limit class without provider output", () => {
  assert.equal(sanitizeRunError(new Error('bwrap exited 1: {"type":"rate_limit_event","api_error_status":429}')), "provider rate limit");
});

test("provider limit extraction keeps reset and utilization but no raw event", () => {
  const error = new Error('bwrap exited 1: {"type":"rate_limit_event","rate_limit_info":{"status":"rejected","resetsAt":1787790600,"rateLimitType":"five_hour","unifiedWindows":{"five_hour":{"utilization":1},"seven_day":{"utilization":0.61}}}}');
  assert.deepEqual(providerLimitFromError(error), {
    status: "rejected",
    rateLimitType: "five_hour",
    resetsAt: 1787790600,
    fiveHourUtilization: 1,
    fiveHourResetsAt: undefined,
    sevenDayUtilization: 0.61,
    sevenDayResetsAt: undefined,
  });
});

test("successful Claude streams expose the latest usage windows", () => {
  const earlier = { type: "rate_limit_event", rate_limit_info: { status: "allowed", unifiedWindows: { five_hour: { utilization: 0.4, resetsAt: 10 }, seven_day: { utilization: 0.2, resetsAt: 20 } } } };
  const latest = { type: "rate_limit_event", rate_limit_info: { status: "allowed_warning", rateLimitType: "five_hour", unifiedWindows: { five_hour: { utilization: 0.9, resetsAt: 30 }, seven_day: { utilization: 0.6, resetsAt: 40 } } } };
  assert.deepEqual(providerLimitFromText(`${JSON.stringify(earlier)}\n${JSON.stringify(latest)}\n`), {
    status: "allowed_warning",
    rateLimitType: "five_hour",
    resetsAt: undefined,
    fiveHourUtilization: 0.9,
    fiveHourResetsAt: 30,
    sevenDayUtilization: 0.6,
    sevenDayResetsAt: 40,
  });
});

test("snapshot preserves the pinned tree while exposing only one synthetic commit", () => {
  const root = mkdtempSync(join(tmpdir(), "brain-snapshot-test-"));
  const repo = join(root, "source");
  mkdirSync(repo);
  const runGit = (args: string[]) => {
    const result = spawnSync("git", args, { cwd: repo, encoding: "utf8" });
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  };
  let frozen: Snapshot | undefined;
  try {
    runGit(["init", "--quiet"]);
    writeFileSync(join(repo, "README.md"), "# frozen\n");
    runGit(["add", "README.md"]);
    runGit(["-c", "user.name=test", "-c", "user.email=test.invalid", "commit", "--quiet", "-m", "frozen"]);
    const sourceCommit = runGit(["rev-parse", "HEAD"]);
    const sourceTree = runGit(["rev-parse", "HEAD^{tree}"]);
    frozen = createSnapshot(repo, sourceCommit);
    assert.equal(frozen.commit, sourceCommit);
    assert.equal(frozen.tree, sourceTree);
    const history = spawnSync("git", ["rev-list", "--count", "HEAD"], { cwd: frozen.brain, encoding: "utf8" });
    assert.equal(history.status, 0, history.stderr);
    assert.equal(history.stdout.trim(), "1");
  } finally {
    if (frozen) rmSync(frozen.root, { recursive: true, force: true });
    rmSync(root, { recursive: true, force: true });
  }
});

test("Claude answer parser keeps the first reconstructable structured attempt over a later dummy", () => {
  const intended = {
    type: "assistant",
    message: { content: [{
      type: "tool_use",
      name: "StructuredOutput",
      input: {
        answer: 'Real answer</answer>\n<parameter name="claims">["real claim"]',
        sourcePaths: ["README.md"],
        trustState: "draft-unverified",
      },
    }] },
  };
  const dummy = {
    type: "assistant",
    message: { content: [{
      type: "tool_use",
      name: "StructuredOutput",
      input: { answer: "test", claims: ["a"], sourcePaths: ["x.md"], trustState: "draft-unverified" },
    }] },
  };
  const trace = passingTrace();
  trace.finalResponse = dummy.message.content[0].input;
  assert.deepEqual(answerFromClaudeStdout(`${JSON.stringify(intended)}\n${JSON.stringify(dummy)}\n`, trace), {
    answer: "Real answer",
    claims: ["real claim"],
    sourcePaths: ["README.md"],
    trustState: "draft-unverified",
  });
});

test("a non-zero exit whose stdout only carries an allowed rate_limit_event is not a provider limit", () => {
  const stdout = `${JSON.stringify({ type: "rate_limit_event", rate_limit_info: { status: "allowed", rateLimitType: "five_hour", unifiedWindows: { five_hour: { utilization: 0.5 }, seven_day: { utilization: 0.1 } } } })}\n{"type":"result","is_error":true,"api_error_status":500,"result":"Internal server error"}\n`;
  const error = new ProcessExitError("bwrap", 1, null, stdout, "");
  assert.equal(isProviderLimit(error), false);
  assert.equal(isAuthFailure(error), false);
  assert.equal(providerLimitFromError(error)?.status, "allowed");
  assert.equal(sanitizeRunError(error), "bwrap exited 1: provider result is_error api_error_status=500: Internal server error");
});

test("an expired token surfaces as an auth failure, not a redacted exit", () => {
  const stdout = '{"type":"rate_limit_event","rate_limit_info":{"status":"allowed"}}\n{"type":"result","is_error":true,"api_error_status":401,"result":"Failed to authenticate. API Error: 401 OAuth access token has expired."}\n';
  const error = new ProcessExitError("bwrap", 1, null, stdout, "");
  assert.equal(isAuthFailure(error), true);
  assert.equal(isProviderLimit(error), false);
  assert.equal(sanitizeRunError(error), "provider auth failure");
});

test("a rejected rate_limit_event or a 429 result is a provider limit", () => {
  const rejected = new ProcessExitError("bwrap", 1, null, '{"type":"rate_limit_event","rate_limit_info":{"status":"rejected"}}\n', "");
  assert.equal(isProviderLimit(rejected), true);
  const tooMany = new ProcessExitError("bwrap", 1, null, '{"type":"result","is_error":true,"api_error_status":429,"result":"rate_limit_error"}\n', "");
  assert.equal(sanitizeRunError(tooMany), "provider rate limit");
});

test("a non-zero exit without a result event reports the last stderr line only", () => {
  const error = new ProcessExitError("claude", 2, null, "", "some\nunknown option '--x'\n");
  assert.equal(sanitizeRunError(error), "claude exited 2: stderr: unknown option '--x'");
});
