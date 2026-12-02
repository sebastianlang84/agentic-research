import { createHash } from "node:crypto";
import { spawn, spawnSync } from "node:child_process";
import {
  appendFileSync,
  existsSync,
  mkdtempSync,
  mkdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { performance } from "node:perf_hooks";
import { pathToFileURL } from "node:url";
import { isRunnableCaseStatus, type AnswerCase, type RepresentationCaseFile } from "./schema.ts";

type Arm = "baseline" | "treatment";
type Harness = "codex" | "claude";
export type ContextMode = "full" | "empty";

export type StructuredAnswer = {
  answer: string;
  claims: string[];
  sourcePaths: string[];
  trustState: "draft-unverified" | "stable-unverified" | "human-verified" | "not-applicable" | null;
};

type Usage = {
  inputTokens: number | null;
  cachedInputTokens: number | null;
  cacheWriteInputTokens?: number | null;
  outputTokens: number | null;
  reasoningOutputTokens?: number | null;
};

type ParsedOutput = {
  answer: StructuredAnswer;
  usage: Usage;
  model?: string;
  models?: string[];
  toolCalls: number;
  eventTypes?: string[];
};

type ContextFile = { path: string; content: string };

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

export const PROMPT_VERSION = 4;

const SYSTEM_INSTRUCTION = [
  "Answer only from the supplied Brain files.",
  "Do not use tools or outside knowledge.",
  "Be concise but preserve qualifications, exceptions, numbers, and trust boundaries.",
  "List every supporting supplied file path in sourcePaths, and no unsupported path.",
  "Report the least trusted state that the CONTEXT files themselves declare through status or verification metadata, and use not-applicable only when no CONTEXT file declares either.",
  "Put the normalized classification only in trustState; do not repeat or paraphrase it in answer or claims. When trust is relevant to the question, answer and claims may state the source's own status or verification metadata.",
].join(" ");

function sha256(value: string | Buffer): string {
  return createHash("sha256").update(value).digest("hex");
}

function asNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function validateAnswer(value: unknown): StructuredAnswer {
  if (!value || typeof value !== "object") throw new Error("Structured answer is not an object");
  const candidate = value as Record<string, unknown>;
  if (typeof candidate.answer !== "string") throw new Error("Structured answer is missing answer");
  if (!Array.isArray(candidate.claims) || candidate.claims.some((item) => typeof item !== "string")) {
    throw new Error("Structured answer has invalid claims");
  }
  if (!Array.isArray(candidate.sourcePaths) || candidate.sourcePaths.some((item) => typeof item !== "string")) {
    throw new Error("Structured answer has invalid sourcePaths");
  }
  const trustStates = new Set(["draft-unverified", "stable-unverified", "human-verified", "not-applicable", null]);
  if (!trustStates.has(candidate.trustState as string | null)) throw new Error("Structured answer has invalid trustState");
  return candidate as StructuredAnswer;
}

function parseJsonAnswer(value: unknown): StructuredAnswer {
  if (typeof value === "string") return validateAnswer(JSON.parse(value));
  return validateAnswer(value);
}

export function buildPrompt(testCase: AnswerCase, files: ContextFile[]): string {
  const context = files.map(({ path, content }) => [
    `BEGIN FILE ${path}`,
    content,
    `END FILE ${path}`,
  ].join("\n")).join("\n\n");
  return `${SYSTEM_INSTRUCTION}\n\nQUESTION\n${testCase.question}\n\nCONTEXT\n${context}\n`;
}

export function parseCodexOutput(stdout: string, lastMessage: string): ParsedOutput {
  const events = stdout.split("\n").filter(Boolean).map((line) => JSON.parse(line) as Record<string, unknown>);
  const eventTypes = events.map((event) => String(event.type ?? "unknown"));
  const messages = events.filter((event) => event.type === "item.completed")
    .map((event) => event.item as Record<string, unknown> | undefined)
    .filter((item) => item?.type === "agent_message" && typeof item.text === "string");
  const answerText = lastMessage.trim() || String(messages.at(-1)?.text ?? "");
  if (!answerText) throw new Error("Codex emitted no final answer");
  const completed = events.findLast((event) => event.type === "turn.completed") as
    | { usage?: Record<string, unknown> }
    | undefined;
  const usage = completed?.usage ?? {};
  const toolItemTypes = new Set(["command_execution", "mcp_tool_call", "file_change", "web_search"]);
  const toolCalls = events.filter((event) => {
    if (event.type !== "item.completed") return false;
    const item = event.item as Record<string, unknown> | undefined;
    return toolItemTypes.has(String(item?.type ?? ""));
  }).length;
  return {
    answer: parseJsonAnswer(answerText),
    usage: {
      inputTokens: asNumber(usage.input_tokens),
      cachedInputTokens: asNumber(usage.cached_input_tokens),
      cacheWriteInputTokens: asNumber(usage.cache_write_input_tokens),
      outputTokens: asNumber(usage.output_tokens),
      reasoningOutputTokens: asNumber(usage.reasoning_output_tokens),
    },
    toolCalls,
    eventTypes,
  };
}

export function parseClaudeOutput(stdout: string): ParsedOutput {
  const envelope = JSON.parse(stdout) as Record<string, unknown> | Array<Record<string, unknown>>;
  const messages = Array.isArray(envelope) ? envelope : [envelope];
  const result = messages.findLast((item) => item.type === "result") ?? messages.at(-1);
  if (!result) throw new Error("Claude emitted no result");
  if (result.is_error === true || result.subtype === "error") throw new Error(`Claude failed: ${String(result.result ?? result.subtype)}`);
  const usage = (result.usage ?? {}) as Record<string, unknown>;
  const modelUsage = (result.modelUsage ?? {}) as Record<string, unknown>;
  const assistantModels = messages.filter((message) => message.type === "assistant").map((message) => {
    const assistant = message.message as Record<string, unknown> | undefined;
    return typeof assistant?.model === "string" ? assistant.model : undefined;
  }).filter((model): model is string => model !== undefined);
  const models = [...new Set([...assistantModels, ...Object.keys(modelUsage)])];
  const model = assistantModels.at(-1) ?? Object.keys(modelUsage).at(-1);
  const modelTokens = (model ? modelUsage[model] : {}) as Record<string, unknown>;
  const uncachedInput = asNumber(usage.input_tokens ?? modelTokens.inputTokens) ?? 0;
  const cacheReadInput = asNumber(usage.cache_read_input_tokens ?? modelTokens.cacheReadInputTokens) ?? 0;
  const cacheWriteInput = asNumber(usage.cache_creation_input_tokens ?? modelTokens.cacheCreationInputTokens) ?? 0;
  const toolCalls = messages.filter((message) => message.type === "assistant").flatMap((message) => {
    const assistant = message.message as Record<string, unknown> | undefined;
    return Array.isArray(assistant?.content) ? assistant.content as Array<Record<string, unknown>> : [];
  }).filter((block) => block.type === "tool_use" && block.name !== "StructuredOutput").length;
  return {
    answer: parseJsonAnswer(result.structured_output ?? result.result),
    usage: {
      inputTokens: uncachedInput + cacheReadInput + cacheWriteInput,
      cachedInputTokens: cacheReadInput,
      cacheWriteInputTokens: cacheWriteInput,
      outputTokens: asNumber(usage.output_tokens ?? modelTokens.outputTokens),
    },
    model,
    models,
    toolCalls,
  };
}

export function scoreDeterministic(testCase: AnswerCase, answer: StructuredAnswer) {
  const expected = new Set(testCase.contextPaths);
  const reported = new Set(answer.sourcePaths);
  const intersection = [...reported].filter((path) => expected.has(path)).length;
  return {
    trustStateCorrect: testCase.expectedTrust === undefined || answer.trustState === testCase.expectedTrust,
    sourcePathPrecision: reported.size === 0 ? (expected.size === 0 ? 1 : 0) : intersection / reported.size,
    sourcePathRecall: expected.size === 0 ? 1 : intersection / expected.size,
    sourcePathsExact: expected.size === reported.size && intersection === expected.size,
  };
}

export function runKey(arm: Arm, harness: Harness, caseId: string, repeat: number, contextMode: ContextMode = "full"): string {
  const key = `${arm}:${harness}:${caseId}:${repeat}`;
  return contextMode === "full" ? key : `empty:${key}`;
}

export function sanitizeRunError(error: unknown): string {
  const message = error instanceof Error ? error.message : String(error);
  const externalExit = message.match(/^([a-zA-Z0-9_-]+ exited [^:]+):/);
  return externalExit ? `${externalExit[1]}: provider output redacted` : message;
}

function git(repo: string, args: string[]): Buffer {
  const result = spawnSync("git", args, { cwd: repo, encoding: null, maxBuffer: 32 * 1024 * 1024 });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`git ${args.join(" ")} failed: ${result.stderr.toString().trim()}`);
  return result.stdout;
}

function cliVersion(command: string): string {
  const result = spawnSync(command, ["--version"], { encoding: "utf8" });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`${command} --version failed: ${result.stderr.trim()}`);
  return result.stdout.trim();
}

function execute(command: string, args: string[], input: string, cwd: string, timeoutMs: number): Promise<{ stdout: string; stderr: string; latencyMs: number }> {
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
        reject(new Error(`${command} exited ${String(code)}${signal ? ` (${signal})` : ""}: ${errors.trim() || output.trim()}`));
      } else {
        resolvePromise({ stdout: output, stderr: errors, latencyMs: performance.now() - started });
      }
    });
    child.stdin.end(input);
  });
}

type Options = {
  arm: Arm;
  casesPath: string;
  brainRepo: string;
  outputPath: string;
  repeats: number;
  concurrency: number;
  codexModel: string;
  claudeModel: string;
  timeoutMs: number;
  contextMode: ContextMode;
  caseId?: string;
  harness?: Harness;
  brainCommit?: string;
};

function parseArgs(argv: string[]): Options {
  const values = new Map<string, string>();
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    const value = argv[index + 1];
    if (!key?.startsWith("--") || value === undefined) throw new Error(`Invalid argument near ${key ?? "end"}`);
    values.set(key, value);
  }
  const arm = (values.get("--arm") ?? "baseline") as Arm;
  if (arm !== "baseline" && arm !== "treatment") throw new Error("--arm must be baseline or treatment");
  const repeats = Number.parseInt(values.get("--repeats") ?? "3", 10);
  const concurrency = Number.parseInt(values.get("--concurrency") ?? "2", 10);
  const timeoutMs = Number.parseInt(values.get("--timeout-ms") ?? "600000", 10);
  const contextMode = (values.get("--context-mode") ?? "full") as ContextMode;
  if (!Number.isInteger(repeats) || repeats < 1) throw new Error("--repeats must be a positive integer");
  if (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > 4) throw new Error("--concurrency must be between 1 and 4");
  if (!Number.isInteger(timeoutMs) || timeoutMs < 1000) throw new Error("--timeout-ms must be at least 1000");
  if (contextMode !== "full" && contextMode !== "empty") throw new Error("--context-mode must be full or empty");
  const brainCommit = values.get("--brain-commit");
  if (arm === "treatment" && !brainCommit) throw new Error("--arm treatment requires --brain-commit");
  if (arm === "baseline" && brainCommit) throw new Error("--brain-commit is only valid with --arm treatment");
  const stamp = new Date().toISOString().slice(0, 10);
  const month = stamp.slice(0, 7);
  const contextSuffix = contextMode === "empty" ? "-empty-context" : "";
  return {
    arm,
    casesPath: resolve(values.get("--cases") ?? "programs/brain-llm-language-ab/cases.json"),
    brainRepo: resolve(values.get("--brain-repo") ?? process.env.BRAIN_REPO ?? join(homedir(), "dev/brain")),
    outputPath: resolve(values.get("--output") ?? `results/${month}/${stamp}-brain-llm-language-${arm}${contextSuffix}.jsonl`),
    repeats,
    concurrency,
    codexModel: values.get("--codex-model") ?? "gpt-5.6-sol",
    claudeModel: values.get("--claude-model") ?? "claude-opus-5",
    timeoutMs,
    contextMode,
    caseId: values.get("--case"),
    harness: values.get("--harness") as Harness | undefined,
    brainCommit,
  };
}

function completedKeys(path: string): Set<string> {
  if (!existsSync(path)) return new Set();
  const records = readFileSync(path, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line) as Record<string, unknown>)
    .filter((record) => record.status === "success");
  const wrongPrompt = records.find((record) => record.promptVersion !== PROMPT_VERSION);
  if (wrongPrompt) throw new Error(`Output contains incompatible prompt version for ${String(wrongPrompt.runKey)}`);
  const keys = records.map((record) => String(record.runKey));
  return new Set(keys);
}

async function runOne(
  options: Options,
  caseFile: RepresentationCaseFile,
  testCase: AnswerCase,
  harness: Harness,
  repeat: number,
  versions: Record<Harness, string>,
): Promise<Record<string, unknown>> {
  const key = runKey(options.arm, harness, testCase.id, repeat, options.contextMode);
  const files = options.contextMode === "empty" ? [] : testCase.contextPaths.map((path) => ({
    path,
    content: git(options.brainRepo, ["show", `${options.brainCommit ?? caseFile.brainCommit}:${path}`]).toString("utf8"),
  }));
  const prompt = buildPrompt(testCase, files);
  const contextBytes = files.reduce((sum, file) => sum + Buffer.byteLength(file.content), 0);
  const tempRoot = mkdtempSync(join(tmpdir(), "brain-llm-language-"));
  const schemaPath = join(tempRoot, "answer-schema.json");
  const lastMessagePath = join(tempRoot, "last-message.json");
  writeFileSync(schemaPath, JSON.stringify(ANSWER_SCHEMA));
  try {
    let parsed: ParsedOutput;
    let measured: { stdout: string; stderr: string; latencyMs: number };
    let requestedModel: string;
    if (harness === "codex") {
      requestedModel = options.codexModel;
      measured = await execute("codex", [
        "exec",
        "--skip-git-repo-check",
        "--ephemeral",
        "--ignore-user-config",
        "--sandbox", "read-only",
        "--model", requestedModel,
        "--config", 'model_reasoning_effort="medium"',
        "--json",
        "--output-schema", schemaPath,
        "--output-last-message", lastMessagePath,
        "--cd", tempRoot,
        "-",
      ], prompt, tempRoot, options.timeoutMs);
      const lastMessage = existsSync(lastMessagePath) ? readFileSync(lastMessagePath, "utf8") : "";
      parsed = parseCodexOutput(measured.stdout, lastMessage);
    } else {
      requestedModel = options.claudeModel;
      measured = await execute("claude", [
        "-p",
        "--output-format", "json",
        "--verbose",
        "--json-schema", JSON.stringify(ANSWER_SCHEMA),
        "--model", requestedModel,
        "--effort", "medium",
        "--no-session-persistence",
        "--tools", "",
        "--setting-sources", "",
        "--settings", '{"verbose":true,"hooks":{}}',
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--system-prompt", SYSTEM_INSTRUCTION,
      ], prompt, tempRoot, options.timeoutMs);
      parsed = parseClaudeOutput(measured.stdout);
    }
    if (parsed.toolCalls > 0) throw new Error(`${harness} used ${parsed.toolCalls} tool calls`);
    return {
      runKey: key,
      status: "success",
      recordedAt: new Date().toISOString(),
      program: caseFile.program,
      caseSetSha256: sha256(readFileSync(options.casesPath)),
      brainCommit: git(options.brainRepo, ["rev-parse", options.brainCommit ?? caseFile.brainCommit]).toString("utf8").trim(),
      caseBrainCommit: git(options.brainRepo, ["rev-parse", caseFile.brainCommit]).toString("utf8").trim(),
      treatmentCommit: options.brainCommit ? git(options.brainRepo, ["rev-parse", options.brainCommit]).toString("utf8").trim() : null,
      arm: options.arm,
      contextMode: options.contextMode,
      harness,
      harnessVersion: versions[harness],
      requestedModel,
      observedModel: parsed.model ?? requestedModel,
      providerModels: parsed.models,
      reasoningEffort: "medium",
      promptVersion: PROMPT_VERSION,
      caseId: testCase.id,
      class: testCase.class,
      critical: testCase.critical,
      repeat,
      promptSha256: sha256(prompt),
      contextSha256: sha256(files.map((file) => `${file.path}\0${file.content}`).join("\0")),
      contextPaths: testCase.contextPaths,
      contextBytes,
      promptBytes: Buffer.byteLength(prompt),
      latencyMs: measured.latencyMs,
      usage: parsed.usage,
      answer: parsed.answer,
      deterministicScore: scoreDeterministic(testCase, parsed.answer),
      toolCalls: parsed.toolCalls,
      providerEventTypes: parsed.eventTypes,
    };
  } finally {
    rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function main(): Promise<void> {
  const options = parseArgs(process.argv.slice(2));
  if (options.harness !== undefined && options.harness !== "codex" && options.harness !== "claude") {
    throw new Error("--harness must be codex or claude");
  }
  const rawCases = readFileSync(options.casesPath, "utf8");
  const caseFile = JSON.parse(rawCases) as RepresentationCaseFile;
  if (!isRunnableCaseStatus(caseFile.status)) {
    throw new Error("Case file is not frozen before baseline or sealed before treatment");
  }
  git(options.brainRepo, ["cat-file", "-e", `${caseFile.brainCommit}^{commit}`]);
  if (options.brainCommit) git(options.brainRepo, ["cat-file", "-e", `${options.brainCommit}^{commit}`]);
  const versions: Record<Harness, string> = { codex: cliVersion("codex"), claude: cliVersion("claude") };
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
    .filter(({ testCase, harness, repeat }) => !complete.has(runKey(options.arm, harness, testCase.id, repeat, options.contextMode)));
  console.error(JSON.stringify({ output: options.outputPath, contextMode: options.contextMode, planned: jobs.length, alreadyComplete: complete.size, versions }));
  let cursor = 0;
  let failures = 0;
  const workers = Array.from({ length: Math.min(options.concurrency, jobs.length) }, async () => {
    while (cursor < jobs.length) {
      const job = jobs[cursor++];
      const key = runKey(options.arm, job.harness, job.testCase.id, job.repeat, options.contextMode);
      let record: Record<string, unknown>;
      try {
        record = await runOne(options, caseFile, job.testCase, job.harness, job.repeat, versions);
      } catch (error) {
        failures += 1;
        record = {
          runKey: key,
          status: "failed",
          recordedAt: new Date().toISOString(),
          arm: options.arm,
          contextMode: options.contextMode,
          harness: job.harness,
          caseId: job.testCase.id,
          repeat: job.repeat,
          error: sanitizeRunError(error),
        };
      }
      appendFileSync(options.outputPath, `${JSON.stringify(record)}\n`);
      console.error(`${record.status === "success" ? "ok" : "FAIL"} ${key}`);
    }
  });
  await Promise.all(workers);
  const totalComplete = completedKeys(options.outputPath).size;
  const harnessCount = options.harness === undefined ? 2 : 1;
  console.error(JSON.stringify({ output: options.outputPath, completed: totalComplete, expected: selectedCases.length * options.repeats * harnessCount, failures }));
  if (failures > 0) process.exitCode = 1;
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) await main();
