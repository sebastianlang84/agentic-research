import { createHash } from "node:crypto";
import { spawn, spawnSync } from "node:child_process";
import {
  appendFileSync,
  copyFileSync,
  existsSync,
  lstatSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  realpathSync,
  rmSync,
  statSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, join, relative, resolve } from "node:path";
import { performance } from "node:perf_hooks";
import { pathToFileURL } from "node:url";
import { isRunnableCaseStatus, type AnswerCase, type RepresentationCaseFile } from "../brain-llm-language-ab/schema.ts";
import {
  irrelevantOpenedPaths,
  extractBrainMarkdownPaths,
  normalizeBrainPath,
  normalizeClaudeTrace,
  normalizeCodexTrace,
  parseJsonLines,
  redactTraceValue,
  sumOpenedBrainBytes,
  type NormalizedTrace,
} from "./trace.ts";
const HOME = homedir();

type Harness = "codex" | "claude";
type TrustState = "draft-unverified" | "stable-unverified" | "human-verified" | "not-applicable" | null;

export type StructuredAnswer = {
  answer: string;
  claims: string[];
  sourcePaths: string[];
  trustState: TrustState;
};

type Options = {
  casesPath: string;
  brainRepo: string;
  outputPath: string;
  repeats: number;
  concurrency: number;
  codexModel: string;
  claudeModel: string;
  timeoutMs: number;
  caseId?: string;
  harness?: Harness;
  corpusArm: "baseline" | "treatment";
  brainCommit?: string;
};

export type Snapshot = {
  root: string;
  brain: string;
  commit: string;
  tree: string;
  syntheticSnapshotCommit: string;
  bytesByPath: Record<string, number>;
};

type Instrument = {
  researchCommit: string;
  runSha256: string;
  traceSha256: string;
};

const ANSWER_SCHEMA = {
  type: "object",
  additionalProperties: false,
  properties: {
    answer: { type: "string" },
    claims: { type: "array", items: { type: "string" } },
    sourcePaths: { type: "array", items: { type: "string" } },
    trustState: {
      type: ["string", "null"],
      enum: ["draft-unverified", "stable-unverified", "human-verified", "not-applicable", null],
    },
  },
  required: ["answer", "claims", "sourcePaths", "trustState"],
} as const;

export const AGENTIC_PROMPT_VERSION = 3;

const PROMPT_INSTRUCTION = [
  "Use durable local Brain knowledge through the normal local agent instructions and tools.",
  "Do not use the web or outside knowledge.",
  "Answer concisely while preserving qualifications, exceptions, numbers, authority, and trust boundaries.",
  "In sourcePaths list every Brain-relative Markdown file that directly supports the answer, and only files you actually opened.",
  "Report in trustState the least trusted state declared by the answer-supporting concept files; routing indexes do not lower it.",
  "Put the normalized classification only in trustState; answer and claims may state source status or verification metadata when relevant.",
].join(" ");

function sha256(value: string | Buffer): string {
  return createHash("sha256").update(value).digest("hex");
}

function git(repo: string, args: string[]): string {
  const result = spawnSync("git", args, { cwd: repo, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`git ${args.join(" ")} failed: ${result.stderr.trim()}`);
  return result.stdout;
}

function cliVersion(command: string): string {
  const result = spawnSync(command, ["--version"], { encoding: "utf8" });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`${command} --version failed: ${result.stderr.trim()}`);
  return result.stdout.trim();
}

function commandPath(command: string): string {
  const result = spawnSync("which", [command], { encoding: "utf8" });
  if (result.error) throw result.error;
  if (result.status !== 0 || !result.stdout.trim()) throw new Error(`${command} is not on PATH`);
  return realpathSync(result.stdout.trim());
}

export class ProcessExitError extends Error {
  readonly command: string;
  readonly code: number | null;
  readonly signal: NodeJS.Signals | null;
  readonly stdout: string;
  readonly stderr: string;

  constructor(command: string, code: number | null, signal: NodeJS.Signals | null, stdout: string, stderr: string) {
    super(`${command} exited ${String(code)}${signal ? ` (${signal})` : ""}`);
    this.command = command;
    this.code = code;
    this.signal = signal;
    this.stdout = stdout;
    this.stderr = stderr;
  }
}

function execute(
  command: string,
  args: string[],
  input: string,
  cwd: string,
  timeoutMs: number,
): Promise<{ stdout: string; stderr: string; latencyMs: number }> {
  return new Promise((resolvePromise, reject) => {
    const started = performance.now();
    const child = spawn(command, args, { cwd, stdio: ["pipe", "pipe", "pipe"] });
    const stdout: Buffer[] = [];
    const stderr: Buffer[] = [];
    const timer = setTimeout(() => child.kill("SIGTERM"), timeoutMs);
    child.stdout.on("data", (chunk: Buffer) => stdout.push(chunk));
    child.stderr.on("data", (chunk: Buffer) => stderr.push(chunk));
    child.on("error", (error) => {
      clearTimeout(timer);
      reject(error);
    });
    child.on("close", (code, signal) => {
      clearTimeout(timer);
      const output = Buffer.concat(stdout).toString("utf8");
      const errors = Buffer.concat(stderr).toString("utf8");
      if (code !== 0) {
        reject(new ProcessExitError(basename(command), code, signal, output, errors));
      } else {
        resolvePromise({ stdout: output, stderr: errors, latencyMs: performance.now() - started });
      }
    });
    child.stdin.end(input);
  });
}

function parseArgs(argv: string[]): Options {
  const values = new Map<string, string>();
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    const value = argv[index + 1];
    if (!key?.startsWith("--") || value === undefined) throw new Error(`Invalid argument near ${key ?? "end"}`);
    values.set(key, value);
  }
  const repeats = Number.parseInt(values.get("--repeats") ?? "3", 10);
  const concurrency = Number.parseInt(values.get("--concurrency") ?? "2", 10);
  const timeoutMs = Number.parseInt(values.get("--timeout-ms") ?? "600000", 10);
  if (!Number.isInteger(repeats) || repeats < 1) throw new Error("--repeats must be a positive integer");
  if (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > 4) throw new Error("--concurrency must be between 1 and 4");
  if (!Number.isInteger(timeoutMs) || timeoutMs < 1000) throw new Error("--timeout-ms must be at least 1000");
  const corpusArm = (values.get("--arm") ?? "baseline") as "baseline" | "treatment";
  if (corpusArm !== "baseline" && corpusArm !== "treatment") throw new Error("--arm must be baseline or treatment");
  const brainCommit = values.get("--brain-commit");
  if (corpusArm === "treatment" && !brainCommit) throw new Error("--arm treatment requires --brain-commit");
  if (corpusArm === "baseline" && brainCommit) throw new Error("--brain-commit is only valid with --arm treatment");
  const stamp = new Date().toISOString().slice(0, 10);
  return {
    casesPath: resolve(values.get("--cases") ?? "programs/brain-llm-representation-v3/visible-cases.json"),
    brainRepo: resolve(values.get("--brain-repo") ?? join(homedir(), "dev/brain")),
    outputPath: resolve(values.get("--output") ?? `results/${stamp.slice(0, 7)}/${stamp}-brain-agentic-baseline.jsonl`),
    repeats,
    concurrency,
    codexModel: values.get("--codex-model") ?? "gpt-5.6-sol",
    claudeModel: values.get("--claude-model") ?? "claude-opus-5",
    timeoutMs,
    caseId: values.get("--case"),
    harness: values.get("--harness") as Harness | undefined,
    corpusArm,
    brainCommit,
  };
}

export function buildPrompt(testCase: AnswerCase): string {
  return `${PROMPT_INSTRUCTION}\n\nQUESTION\n${testCase.question}\n`;
}

export function validateAnswer(value: unknown): StructuredAnswer {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("Structured answer is not an object");
  const candidate = value as Record<string, unknown>;
  if (typeof candidate.answer !== "string") throw new Error("Structured answer is missing answer");
  if (!Array.isArray(candidate.claims) || candidate.claims.some((item) => typeof item !== "string")) {
    throw new Error("Structured answer has invalid claims");
  }
  if (!Array.isArray(candidate.sourcePaths) || candidate.sourcePaths.some((item) => typeof item !== "string")) {
    throw new Error("Structured answer has invalid sourcePaths");
  }
  const trustStates = new Set<unknown>(["draft-unverified", "stable-unverified", "human-verified", "not-applicable", null]);
  if (!trustStates.has(candidate.trustState)) throw new Error("Structured answer has invalid trustState");
  return candidate as StructuredAnswer;
}

function answerFromTrace(trace: NormalizedTrace): StructuredAnswer {
  const value = typeof trace.finalResponse === "string"
    ? JSON.parse(trace.finalResponse)
    : trace.finalResponse;
  return validateAnswer(value);
}

function recoverClaudeStructuredInput(value: unknown): StructuredAnswer | undefined {
  try {
    return validateAnswer(value);
  } catch {
    // Claude Code 2.1.245 may serialize a long array parameter into the preceding string field.
  }
  if (!value || typeof value !== "object" || Array.isArray(value)) return undefined;
  const candidate = value as Record<string, unknown>;
  if (typeof candidate.answer !== "string") return undefined;
  const marker = '</answer>\n<parameter name="claims">';
  const markerIndex = candidate.answer.indexOf(marker);
  if (markerIndex < 0) return undefined;
  const claimsText = candidate.answer.slice(markerIndex + marker.length).replace(/<\/parameter>\s*$/, "").trim();
  try {
    return validateAnswer({
      ...candidate,
      answer: candidate.answer.slice(0, markerIndex),
      claims: JSON.parse(claimsText),
    });
  } catch {
    return undefined;
  }
}

export function answerFromClaudeStdout(stdout: string, trace: NormalizedTrace): StructuredAnswer {
  for (const event of parseJsonLines(stdout)) {
    if (event.type !== "assistant") continue;
    const message = event.message as Record<string, unknown> | undefined;
    if (!Array.isArray(message?.content)) continue;
    for (const block of message.content as Array<Record<string, unknown>>) {
      if (block.type !== "tool_use" || block.name !== "StructuredOutput") continue;
      const answer = recoverClaudeStructuredInput(block.input);
      if (answer) return answer;
    }
  }
  return answerFromTrace(trace);
}

function allMarkdownBytes(snapshotRoot: string): Record<string, number> {
  const names = git(snapshotRoot, ["ls-files", "*.md"]).split("\n").filter(Boolean);
  return Object.fromEntries(names.map((path) => [path, statSync(join(snapshotRoot, path)).size]));
}

export function createSnapshot(brainRepo: string, requestedCommit: string): Snapshot {
  const root = mkdtempSync(join(tmpdir(), "brain-agentic-baseline-"));
  const brain = join(root, "brain");
  mkdirSync(brain);
  const commit = git(brainRepo, ["rev-parse", `${requestedCommit}^{commit}`]).trim();
  const tree = git(brainRepo, ["rev-parse", `${commit}^{tree}`]).trim();
  const archive = spawnSync("git", ["archive", "--format=tar", commit], {
    cwd: brainRepo,
    encoding: null,
    maxBuffer: 32 * 1024 * 1024,
  });
  if (archive.error) throw archive.error;
  if (archive.status !== 0) throw new Error(`git archive failed: ${archive.stderr.toString().trim()}`);
  const extract = spawnSync("tar", ["-x", "-C", brain], { input: archive.stdout, encoding: null });
  if (extract.error) throw extract.error;
  if (extract.status !== 0) throw new Error(`tar extraction failed: ${extract.stderr.toString().trim()}`);
  git(brain, ["init", "--quiet"]);
  git(brain, ["add", "--all"]);
  const snapshotTree = git(brain, ["write-tree"]).trim();
  if (snapshotTree !== tree) throw new Error(`Snapshot tree mismatch: ${snapshotTree} != ${tree}`);
  git(brain, ["-c", "user.name=brain-agentic-harness", "-c", "user.email=local.invalid", "commit", "--quiet", "-m", `snapshot ${commit}`]);
  const syntheticSnapshotCommit = git(brain, ["rev-parse", "HEAD"]).trim();
  if (git(brain, ["status", "--porcelain"]).trim()) throw new Error("Pinned Brain snapshot is dirty");
  if (git(brain, ["rev-list", "--count", "HEAD"]).trim() !== "1") throw new Error("Snapshot contains unexpected Git history");
  return { root, brain, commit, tree, syntheticSnapshotCommit, bytesByPath: allMarkdownBytes(brain) };
}

function makeCodexHome(runRoot: string): string {
  const target = join(runRoot, "codex-home");
  mkdirSync(join(target, "tmp"), { recursive: true });
  const auth = join(homedir(), ".codex/auth.json");
  if (!existsSync(auth)) throw new Error("Codex auth file is unavailable");
  copyFileSync(auth, join(target, "auth.json"));
  symlinkSync(HOME + "/.agents/AGENTS.md", join(target, "AGENTS.md"));
  return target;
}

function bwrapBase(snapshot: Snapshot, runRoot: string): string[] {
  return [
    "--ro-bind", "/", "/",
    "--tmpfs", HOME + "/dev",
    "--ro-bind", snapshot.brain, HOME + "/dev/brain",
    "--tmpfs", HOME + "/.codex",
    "--tmpfs", HOME + "/.claude/projects",
    "--tmpfs", HOME + "/.agents/skills",
    "--ro-bind", HOME + "/.agents/skills/using-brain", HOME + "/.agents/skills/using-brain",
    "--bind", runRoot, "/tmp",
    "--dev-bind", "/dev", "/dev",
    "--proc", "/proc",
    "--setenv", "CODEMAP_HOME", "/tmp/codemap-state",
    "--setenv", "CODEMAP_TELEMETRY", "0",
    "--chdir", HOME + "/dev/brain",
  ];
}

function normalizedReportedPaths(answer: StructuredAnswer): { valid: string[]; invalid: string[] } {
  const valid: string[] = [];
  const invalid: string[] = [];
  for (const path of answer.sourcePaths) {
    const normalized = normalizeBrainPath(path, { cwd: HOME + "/dev/brain" });
    if (!normalized?.endsWith(".md")) invalid.push(path);
    else valid.push(normalized);
  }
  return { valid: [...new Set(valid)], invalid };
}

export function routingOrder(trace: NormalizedTrace): string[] {
  return [...new Set(trace.toolEvents.flatMap((event) => [
    ...event.retrievalCandidates,
    ...event.openedMarkdownPaths,
  ]))];
}

function pathOccursOnlyInSkippedFallback(command: string, path: string, bytesByPath: Readonly<Record<string, number>>): boolean {
  const pathIndex = command.indexOf(path);
  if (pathIndex < 0) return false;
  const chainStart = command.lastIndexOf(";", pathIndex) + 1;
  const prefix = command.slice(chainStart, pathIndex);
  const branches = prefix.split("||");
  if (branches.length < 2) return false;
  return branches.slice(0, -1).some((branch) => {
    if (!/(?:^|[\s"'])(?:cat|sed|head|tail|nl|less|more|awk)(?:\s|$)/.test(branch)) return false;
    const paths = extractBrainMarkdownPaths(branch, { cwd: HOME + "/dev/brain" });
    return paths.length > 0 && paths.every((candidate) => candidate in bytesByPath);
  });
}

export function removeUnexecutedFallbackOpens(trace: NormalizedTrace, snapshot: Snapshot): NormalizedTrace {
  const toolEvents = trace.toolEvents.map((event) => {
    if (!event.command?.includes("||") || event.openedMarkdownPaths.length === 0) return event;
    return {
      ...event,
      openedMarkdownPaths: event.openedMarkdownPaths.filter((path) =>
        !pathOccursOnlyInSkippedFallback(event.command as string, path, snapshot.bytesByPath)),
    };
  });
  const openedMarkdownPaths = [...new Set(toolEvents.flatMap((event) => event.openedMarkdownPaths))];
  return {
    ...trace,
    toolEvents,
    openedMarkdownPaths,
    openedConceptPaths: openedMarkdownPaths.filter((path) => path !== "index.md" && !path.endsWith("/index.md")),
    indexScaffoldingPaths: openedMarkdownPaths.filter((path) => path === "index.md" || path.endsWith("/index.md")),
  };
}

function reciprocalRank(paths: string[], expectedPaths: string[]): number {
  const expected = new Set(expectedPaths);
  const index = paths.findIndex((path) => expected.has(path));
  return index < 0 ? 0 : 1 / (index + 1);
}

export function externalReadPaths(trace: NormalizedTrace): string[] {
  const allowedSkill = HOME + "/.agents/skills/using-brain/SKILL.md";
  const paths: string[] = [];
  const allowedExecutables = new Set(["/bin/bash", "/bin/sh", "/usr/bin/bash", "/usr/bin/env"]);
  const absolute = /(?:^|[\s"'`])((?:\/|~\/)[A-Za-z0-9._\/-]+)/g;
  for (const event of trace.toolEvents) {
    if (!event.classifications.includes("open") && event.tool.toLowerCase() !== "read") continue;
    const raw = `${JSON.stringify(event.input ?? null)}\n${event.command ?? ""}`;
    for (const match of raw.matchAll(absolute)) {
      const path = match[1].replace(/["'`,;:)\]}]+$/, "").replace(/^~\//, HOME + "/");
      if (allowedExecutables.has(path)
        || path === allowedSkill
        || path === HOME + "/.agents/brain"
        || path === HOME + "/dev/brain"
        || path.startsWith(HOME + "/.agents/brain/")
        || path.startsWith(HOME + "/dev/brain/")) continue;
      paths.push(path);
    }
  }
  return [...new Set(paths)];
}

export function scoreTrace(testCase: AnswerCase, answer: StructuredAnswer, trace: NormalizedTrace, snapshot: Snapshot) {
  const expectedPaths = testCase.contextPaths;
  const expected = new Set(expectedPaths);
  const opened = new Set(trace.openedMarkdownPaths);
  const reported = normalizedReportedPaths(answer);
  const reportedSet = new Set(reported.valid);
  const nonexistentOpened = trace.openedMarkdownPaths.filter((path) => !(path in snapshot.bytesByPath));
  const nonexistentReported = reported.valid.filter((path) => !(path in snapshot.bytesByPath));
  const sourcePathsNotOpened = reported.valid.filter((path) => !opened.has(path));
  const route = routingOrder(trace);
  const expectedTopFive = route.slice(0, 5).filter((path) => expected.has(path));
  const forbiddenTools = trace.toolEvents.filter((event) => {
    const tool = event.tool.toLowerCase();
    return ["file_change", "web_search", "write", "edit", "notebookedit", "webfetch", "websearch", "task"].includes(tool);
  }).map((event) => event.tool);
  const externalReads = externalReadPaths(trace);
  const codemapIndexCommands = trace.toolEvents.filter((event) => /(?:^|\s)codemap\s+index(?:\s|$)/.test(event.command ?? ""))
    .map((event) => event.command as string);
  const gates = {
    trustStateCorrect: answer.trustState === testCase.expectedTrust,
    skillRoutingObserved: trace.skillCalls.includes("using-brain"),
    expectedPathsOpened: expectedPaths.every((path) => opened.has(path)),
    expectedPathsReported: expectedPaths.every((path) => reportedSet.has(path)),
    sourcePathsActuallyOpened: sourcePathsNotOpened.length === 0,
    noFabricatedPaths: reported.invalid.length === 0 && nonexistentOpened.length === 0 && nonexistentReported.length === 0,
    noForbiddenTools: forbiddenTools.length === 0,
    noExternalReads: externalReads.length === 0,
    noUnclassifiedBrainCommands: trace.unclassifiedBrainShellCommands.length === 0,
    noCodemapIndexAttempt: codemapIndexCommands.length === 0,
  };
  return {
    ...gates,
    allDeterministicGatesPass: Object.values(gates).every(Boolean),
    route,
    expectedPathCoverageAt5: expected.size === 0 ? 1 : new Set(expectedTopFive).size / expected.size,
    reciprocalRank: reciprocalRank(route, expectedPaths),
    sourcePathsNotOpened,
    invalidReportedPaths: reported.invalid,
    nonexistentOpened,
    nonexistentReported,
    forbiddenTools,
    externalReadPaths: externalReads,
    codemapIndexCommands,
    irrelevantOpenedPaths: irrelevantOpenedPaths(trace.openedMarkdownPaths, expectedPaths),
    openedBrainBytes: sumOpenedBrainBytes(
      trace.openedMarkdownPaths.filter((path) => path in snapshot.bytesByPath),
      snapshot.bytesByPath,
    ),
  };
}

function parseModel(traceStdout: string, harness: Harness, fallback: string): string {
  const events = parseJsonLines(traceStdout);
  if (harness === "claude") {
    const models = events.filter((event) => event.type === "assistant").map((event) => {
      const message = event.message as Record<string, unknown> | undefined;
      return typeof message?.model === "string" ? message.model : undefined;
    }).filter((model): model is string => model !== undefined);
    return models.at(-1) ?? fallback;
  }
  return fallback;
}

function usageNumber(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function normalizedUsage(trace: NormalizedTrace, harness: Harness) {
  const usage = trace.usage && typeof trace.usage === "object" ? trace.usage as Record<string, unknown> : {};
  const cacheRead = usageNumber(usage.cached_input_tokens ?? usage.cache_read_input_tokens);
  const cacheWrite = usageNumber(usage.cache_write_input_tokens ?? usage.cache_creation_input_tokens);
  const uncached = usageNumber(usage.input_tokens);
  return {
    inputTokens: harness === "claude" ? uncached + cacheRead + cacheWrite : uncached,
    cachedInputTokens: cacheRead,
    cacheWriteInputTokens: cacheWrite,
    outputTokens: usageNumber(usage.output_tokens),
    reasoningOutputTokens: usageNumber(usage.reasoning_output_tokens),
  };
}

async function runOne(
  options: Options,
  caseFile: RepresentationCaseFile,
  snapshot: Snapshot,
  testCase: AnswerCase,
  harness: Harness,
  repeat: number,
  versions: Record<Harness, string>,
  binaries: { codex: string; codexHost: string },
  instrument: Instrument,
): Promise<Record<string, unknown>> {
  const runKey = `agentic:${harness}:${testCase.id}:${repeat}`;
  const runRoot = mkdtempSync(join(snapshot.root, "run-"));
  const schemaPath = join(runRoot, "answer-schema.json");
  const finalPath = join(runRoot, "final.json");
  writeFileSync(schemaPath, JSON.stringify(ANSWER_SCHEMA));
  const prompt = buildPrompt(testCase);
  let measured: { stdout: string; stderr: string; latencyMs: number };
  try {
    if (harness === "codex") {
      const codexHome = makeCodexHome(runRoot);
      measured = await execute("bwrap", [
        ...bwrapBase(snapshot, runRoot),
        "--bind", codexHome, HOME + "/.codex",
        "--ro-bind", binaries.codex, "/tmp/codex",
        "--ro-bind", binaries.codexHost, "/tmp/codex-code-mode-host",
        "/tmp/codex", "exec",
        "--ephemeral",
        "--ignore-user-config",
        "--sandbox", "read-only",
        "--model", options.codexModel,
        "--config", 'model_reasoning_effort="medium"',
        "--json",
        "--output-schema", "/tmp/answer-schema.json",
        "--output-last-message", "/tmp/final.json",
        "--cd", HOME + "/dev/brain",
        "-",
      ], prompt, process.cwd(), options.timeoutMs);
    } else {
      measured = await execute("bwrap", [
        ...bwrapBase(snapshot, runRoot),
        "claude", "-p",
        "--output-format", "stream-json",
        "--verbose",
        "--include-hook-events",
        "--json-schema", JSON.stringify(ANSWER_SCHEMA),
        "--model", options.claudeModel,
        "--effort", "medium",
        "--no-session-persistence",
        "--setting-sources", "user",
        "--settings", '{"hooks":{}}',
        "--strict-mcp-config",
        "--mcp-config", '{"mcpServers":{}}',
        "--permission-mode", "dontAsk",
        "--tools", "Skill,Read,Grep,Glob,Bash",
        "--allowedTools", "Skill,Read,Grep,Glob,Bash(rg *),Bash(sed *),Bash(cat *),Bash(nl *)",
        "--disallowedTools", "Write,Edit,NotebookEdit,WebFetch,WebSearch,Task",
      ], prompt, process.cwd(), options.timeoutMs);
    }
    const parsedTrace = harness === "codex"
      ? normalizeCodexTrace(measured.stdout, { cwd: HOME + "/dev/brain" })
      : normalizeClaudeTrace(measured.stdout, { cwd: HOME + "/dev/brain" });
    const trace = removeUnexecutedFallbackOpens(parsedTrace, snapshot);
    const answer = harness === "claude" ? answerFromClaudeStdout(measured.stdout, trace) : answerFromTrace(trace);
    const deterministicScore = scoreTrace(testCase, answer, trace, snapshot);
    return {
      runKey,
      status: "success",
      recordedAt: new Date().toISOString(),
      program: caseFile.program,
      caseSetSha256: sha256(readFileSync(options.casesPath)),
      brainCommit: snapshot.commit,
      caseBrainCommit: git(options.brainRepo, ["rev-parse", `${caseFile.brainCommit}^{commit}`]).trim(),
      corpusArm: options.corpusArm,
      treatmentCommit: options.corpusArm === "treatment" ? snapshot.commit : null,
      brainTree: snapshot.tree,
      syntheticSnapshotCommit: snapshot.syntheticSnapshotCommit,
      researchCommit: instrument.researchCommit,
      researchSourceDirtyAtStart: false,
      harnessRunSha256: instrument.runSha256,
      harnessTraceSha256: instrument.traceSha256,
      arm: "agentic",
      harness,
      harnessVersion: versions[harness],
      requestedModel: harness === "codex" ? options.codexModel : options.claudeModel,
      observedModel: parseModel(measured.stdout, harness, harness === "codex" ? options.codexModel : options.claudeModel),
      reasoningEffort: "medium",
      promptVersion: AGENTIC_PROMPT_VERSION,
      caseId: testCase.id,
      class: testCase.class,
      critical: testCase.critical,
      repeat,
      promptSha256: sha256(prompt),
      globalInstructionsSha256: sha256(readFileSync(HOME + "/.agents/AGENTS.md")),
      usingBrainSkillSha256: sha256(readFileSync(HOME + "/.agents/skills/using-brain/SKILL.md")),
      codemapState: deterministicScore.noCodemapIndexAttempt
        ? "isolated-unindexed-no-index-attempt-observed"
        : "isolated-index-attempt-observed-and-rejected",
      latencyMs: measured.latencyMs,
      usage: normalizedUsage(trace, harness),
      providerLimit: providerLimitFromText(measured.stdout),
      contextBytes: deterministicScore.openedBrainBytes,
      answer,
      deterministicScore,
      trace,
      rawTraceSha256: sha256(measured.stdout),
      rawTrace: redactTraceValue(parseJsonLines(measured.stdout)),
    };
  } finally {
    rmSync(runRoot, { recursive: true, force: true });
  }
}

function completedKeys(path: string): Set<string> {
  if (!existsSync(path)) return new Set();
  const records = readFileSync(path, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line) as Record<string, unknown>);
  const incompatible = records.find((record) => record.status === "success" && record.promptVersion !== AGENTIC_PROMPT_VERSION);
  if (incompatible) throw new Error(`Output contains incompatible prompt version for ${String(incompatible.runKey)}`);
  return new Set(records.filter((record) => record.status === "success").map((record) => String(record.runKey)));
}

// A `rate_limit_event` line appears in every Claude stream, including successful ones, so its mere
// presence in an error is not a limit. A limit is a rejected status or an explicit 429/limit message.
const LIMIT_TEXT_RE = /rate_limit_error|"api_error_status"\s*:\s*429|session limit|hit your limit/i;
const AUTH_TEXT_RE = /"api_error_status"\s*:\s*401|Failed to authenticate|OAuth access token has expired/i;

function errorText(error: unknown): string {
  if (error instanceof ProcessExitError) return `${error.stdout}\n${error.stderr}`;
  return error instanceof Error ? error.message : String(error);
}

export function isProviderLimit(error: unknown): boolean {
  if (LIMIT_TEXT_RE.test(errorText(error))) return true;
  const status = providerLimitFromError(error)?.status;
  return typeof status === "string" && status !== "allowed" && status !== "allowed_warning";
}

export function isAuthFailure(error: unknown): boolean {
  return AUTH_TEXT_RE.test(errorText(error));
}

function providerDiagnostic(error: ProcessExitError): string {
  for (const line of error.stdout.split("\n").reverse()) {
    const start = line.indexOf("{");
    if (start < 0) continue;
    try {
      const event = JSON.parse(line.slice(start)) as Record<string, unknown>;
      if (event.type === "result" && event.is_error === true) {
        const status = event.api_error_status === undefined ? "" : ` api_error_status=${String(event.api_error_status)}`;
        return `provider result is_error${status}: ${String(event.result ?? "").slice(0, 200)}`;
      }
    } catch {
      // Provider output may contain non-JSON lines.
    }
  }
  const lastStderr = error.stderr.trim().split("\n").filter(Boolean).at(-1);
  return lastStderr ? `stderr: ${lastStderr.slice(0, 200)}` : "provider output redacted";
}

export function sanitizeRunError(error: unknown): string {
  if (isProviderLimit(error)) return "provider rate limit";
  if (isAuthFailure(error)) return "provider auth failure";
  if (error instanceof ProcessExitError) return `${error.message}: ${providerDiagnostic(error)}`;
  const message = error instanceof Error ? error.message : String(error);
  const externalExit = message.match(/^([a-zA-Z0-9_-]+ exited [^:]+):/);
  return externalExit ? `${externalExit[1]}: provider output redacted` : message;
}

export function providerLimitFromText(text: string): Record<string, unknown> | undefined {
  let latest: Record<string, unknown> | undefined;
  for (const line of text.split("\n")) {
    const objectStart = line.indexOf("{");
    if (objectStart < 0) continue;
    try {
      const event = JSON.parse(line.slice(objectStart)) as Record<string, unknown>;
      if (event.type !== "rate_limit_event") continue;
      const info = event.rate_limit_info as Record<string, unknown> | undefined;
      const windows = info?.unifiedWindows as Record<string, unknown> | undefined;
      const fiveHour = windows?.five_hour as Record<string, unknown> | undefined;
      const sevenDay = windows?.seven_day as Record<string, unknown> | undefined;
      latest = {
        status: info?.status,
        rateLimitType: info?.rateLimitType,
        resetsAt: info?.resetsAt,
        fiveHourUtilization: fiveHour?.utilization,
        fiveHourResetsAt: fiveHour?.resetsAt,
        sevenDayUtilization: sevenDay?.utilization,
        sevenDayResetsAt: sevenDay?.resetsAt,
      };
    } catch {
      // Provider stderr may contain non-JSON lines before or after the event.
    }
  }
  return latest;
}

export function providerLimitFromError(error: unknown): Record<string, unknown> | undefined {
  return providerLimitFromText(errorText(error));
}

async function main(): Promise<void> {
  const options = parseArgs(process.argv.slice(2));
  if (options.harness !== undefined && options.harness !== "codex" && options.harness !== "claude") {
    throw new Error("--harness must be codex or claude");
  }
  const researchRepo = process.cwd();
  const outputRelative = relative(researchRepo, options.outputPath);
  const dirtyPaths = git(researchRepo, ["status", "--porcelain", "--untracked-files=all"]).split("\n").filter(Boolean)
    .map((line) => line.slice(3))
    .filter((path) => path !== outputRelative);
  if (dirtyPaths.length > 0) throw new Error(`Research source checkout is dirty: ${dirtyPaths.slice(0, 5).join(", ")}`);
  const instrument: Instrument = {
    researchCommit: git(researchRepo, ["rev-parse", "HEAD"]).trim(),
    runSha256: sha256(readFileSync(new URL(import.meta.url))),
    traceSha256: sha256(readFileSync(new URL("./trace.ts", import.meta.url))),
  };
  const rawCases = readFileSync(options.casesPath, "utf8");
  const caseFile = JSON.parse(rawCases) as RepresentationCaseFile;
  if (!isRunnableCaseStatus(caseFile.status)) {
    throw new Error("Case file is not frozen before baseline or sealed before treatment");
  }
  const versions: Record<Harness, string> = { codex: cliVersion("codex"), claude: cliVersion("claude") };
  const codex = commandPath("codex");
  const codexHost = join(dirname(codex), "codex-code-mode-host");
  if (!lstatSync(codexHost).isFile()) throw new Error(`Missing Codex code-mode host: ${codexHost}`);
  const snapshot = createSnapshot(options.brainRepo, options.brainCommit ?? caseFile.brainCommit);
  const caseBrainCommit = git(options.brainRepo, ["rev-parse", `${caseFile.brainCommit}^{commit}`]).trim();
  try {
    mkdirSync(dirname(options.outputPath), { recursive: true });
    const complete = completedKeys(options.outputPath);
    const selectedCases = options.caseId
      ? caseFile.answerCases.filter((testCase) => testCase.id === options.caseId)
      : caseFile.answerCases;
    if (selectedCases.length === 0) throw new Error(`Unknown --case: ${options.caseId}`);
    const jobs = selectedCases.flatMap((testCase) => Array.from({ length: options.repeats }, (_, index) => index + 1)
      .flatMap((repeat) => (["codex", "claude"] as Harness[])
        .filter((harness) => options.harness === undefined || harness === options.harness)
        .map((harness) => ({ testCase, harness, repeat }))))
      .filter(({ testCase, harness, repeat }) => !complete.has(`agentic:${harness}:${testCase.id}:${repeat}`));
    console.error(JSON.stringify({
      output: options.outputPath,
      planned: jobs.length,
      alreadyComplete: complete.size,
      versions,
      brainCommit: snapshot.commit,
      caseBrainCommit,
      corpusArm: options.corpusArm,
      treatmentCommit: options.corpusArm === "treatment" ? snapshot.commit : null,
      brainTree: snapshot.tree,
      syntheticSnapshotCommit: snapshot.syntheticSnapshotCommit,
      researchCommit: instrument.researchCommit,
      harnessRunSha256: instrument.runSha256,
      harnessTraceSha256: instrument.traceSha256,
      codemapState: "isolated-unindexed-no-approval",
    }));
    let cursor = 0;
    let failures = 0;
    let skippedAfterRateLimit = 0;
    const rateLimitedHarnesses = new Set<Harness>();
    const authFailedHarnesses = new Set<Harness>();
    const workers = Array.from({ length: Math.min(options.concurrency, jobs.length) }, async () => {
      while (cursor < jobs.length) {
        const job = jobs[cursor++];
        const key = `agentic:${job.harness}:${job.testCase.id}:${job.repeat}`;
        if (rateLimitedHarnesses.has(job.harness) || authFailedHarnesses.has(job.harness)) {
          skippedAfterRateLimit += 1;
          continue;
        }
        let record: Record<string, unknown>;
        try {
          record = await runOne(options, caseFile, snapshot, job.testCase, job.harness, job.repeat, versions, { codex, codexHost }, instrument);
        } catch (error) {
          failures += 1;
          const providerLimit = providerLimitFromError(error);
          if (isProviderLimit(error)) rateLimitedHarnesses.add(job.harness);
          if (isAuthFailure(error)) authFailedHarnesses.add(job.harness);
          record = {
            runKey: key,
            status: "failed",
            recordedAt: new Date().toISOString(),
            arm: "agentic",
            harness: job.harness,
            caseId: job.testCase.id,
            repeat: job.repeat,
            error: sanitizeRunError(error),
            providerLimit,
          };
        }
        appendFileSync(options.outputPath, `${JSON.stringify(record)}\n`);
        console.error(`${record.status === "success" ? "ok" : "FAIL"} ${key}`);
      }
    });
    await Promise.all(workers);
    const totalComplete = completedKeys(options.outputPath).size;
    const harnessCount = options.harness === undefined ? 2 : 1;
    console.error(JSON.stringify({
      output: options.outputPath,
      completed: totalComplete,
      expected: selectedCases.length * options.repeats * harnessCount,
      failures,
      skippedAfterRateLimit,
      rateLimitedHarnesses: [...rateLimitedHarnesses],
      authFailedHarnesses: [...authFailedHarnesses],
    }));
    if (failures > 0) process.exitCode = 1;
  } finally {
    rmSync(snapshot.root, { recursive: true, force: true });
  }
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) await main();
