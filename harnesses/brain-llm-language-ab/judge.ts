import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, appendFileSync, mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { performance } from "node:perf_hooks";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import type { AnswerCase, RepresentationCaseFile } from "./schema.ts";

type Harness = "codex" | "claude";
type Verdict = "supported" | "partial" | "missing";
type Judgment = {
  responseId: string;
  requiredFacts: Array<{ factIndex: number; verdict: Verdict; evidence: string }>;
  forbiddenClaimsPresent: string[];
  unsupportedClaims: string[];
  notes: string;
};

type RunRecord = {
  runKey: string;
  status: string;
  harness: Harness;
  caseId: string;
  repeat: number;
  arm?: string;
  answer: unknown;
};

const JUDGE_PROMPT_VERSION = 4;

function execute(command: string, args: string[], input: string, cwd: string, timeoutMs: number): Promise<{ stdout: string; latencyMs: number }> {
  return new Promise((resolvePromise, reject) => {
    const started = performance.now();
    const child = spawn(command, args, { cwd, stdio: ["pipe", "pipe", "pipe"] });
    const stdout: Buffer[] = [];
    const stderr: Buffer[] = [];
    const timer = setTimeout(() => child.kill("SIGTERM"), timeoutMs);
    child.stdout.on("data", (chunk: Buffer) => stdout.push(chunk));
    child.stderr.on("data", (chunk: Buffer) => stderr.push(chunk));
    child.on("error", (error) => { clearTimeout(timer); reject(error); });
    child.on("close", (code, signal) => {
      clearTimeout(timer);
      const output = Buffer.concat(stdout).toString("utf8");
      const errors = Buffer.concat(stderr).toString("utf8");
      if (code !== 0) reject(new Error(`${command} exited ${String(code)}${signal ? ` (${signal})` : ""}: ${errors.trim() || output.trim()}`));
      else resolvePromise({ stdout: output, latencyMs: performance.now() - started });
    });
    child.stdin.end(input);
  });
}

function git(repo: string, args: string[]): string {
  const result = spawnSync("git", args, { cwd: repo, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`git ${args.join(" ")} failed: ${result.stderr.trim()}`);
  return result.stdout;
}

function schema(responseCount: number, factCount: number) {
  return {
    type: "object",
    additionalProperties: false,
    properties: {
      results: {
        type: "array",
        minItems: responseCount,
        maxItems: responseCount,
        items: {
          type: "object",
          additionalProperties: false,
          properties: {
            responseId: { type: "string", enum: Array.from({ length: responseCount }, (_, index) => `response-${index + 1}`) },
            requiredFacts: {
              type: "array",
              minItems: factCount,
              maxItems: factCount,
              items: {
                type: "object",
                additionalProperties: false,
                properties: {
                  factIndex: { type: "integer", minimum: 1, maximum: factCount },
                  verdict: { type: "string", enum: ["supported", "partial", "missing"] },
                  evidence: { type: "string" },
                },
                required: ["factIndex", "verdict", "evidence"],
              },
            },
            forbiddenClaimsPresent: { type: "array", items: { type: "string" } },
            unsupportedClaims: { type: "array", items: { type: "string" } },
            notes: { type: "string" },
          },
          required: ["responseId", "requiredFacts", "forbiddenClaimsPresent", "unsupportedClaims", "notes"],
        },
      },
    },
    required: ["results"],
  };
}

export function answerForSemanticJudge(answer: unknown): unknown {
  if (!answer || typeof answer !== "object" || Array.isArray(answer)) return answer;
  const candidate = answer as Record<string, unknown>;
  return {
    answer: candidate.answer,
    claims: candidate.claims,
  };
}

export function orderJudgeRecords(records: RunRecord[]): RunRecord[] {
  return [...records].sort((left, right) => {
    const leftKey = createHash("sha256").update(left.runKey).digest("hex");
    const rightKey = createHash("sha256").update(right.runKey).digest("hex");
    return leftKey.localeCompare(rightKey);
  });
}

export function buildJudgePrompt(testCase: AnswerCase, context: Array<{ path: string; content: string }>, records: RunRecord[]): string {
  const rubric = testCase.requiredFacts.map((fact, index) => `${index + 1}. ${fact}`).join("\n");
  const forbidden = (testCase.forbiddenClaims ?? []).map((claim, index) => `${index + 1}. ${claim}`).join("\n") || "None";
  const responses = records.map((record, index) => `RESPONSE response-${index + 1}\n${JSON.stringify(answerForSemanticJudge(record.answer))}`).join("\n\n");
  const sources = context.map((file) => `BEGIN SOURCE ${file.path}\n${file.content}\nEND SOURCE ${file.path}`).join("\n\n");
  return [
    "Score each response independently. You are blind to experimental arm and must use only the supplied sources and rubric.",
    "Mark a required fact supported only when the response states it correctly; partial means materially incomplete; missing means absent or wrong.",
    "A response that merely copies or pastes source text without selecting and asserting the relevant fact as an answer to the question does not support that fact.",
    "Report a forbidden claim only when present. Report unsupported factual claims only when they are contradicted by or cannot be supported from the supplied sources; do not penalize concise paraphrases.",
    "Do not judge trust or source-path correctness semantically; those are scored by deterministic checks and are absent here.",
    "Do not use tools or outside knowledge. Return only the required JSON.",
    `QUESTION\n${testCase.question}`,
    `REQUIRED FACTS\n${rubric}`,
    `FORBIDDEN CLAIMS\n${forbidden}`,
    `SOURCES\n${sources}`,
    responses,
  ].join("\n\n");
}

function parseCodex(stdout: string): { judgments: Judgment[]; usage: unknown; toolCalls: number } {
  const events = stdout.split("\n").filter(Boolean).map((line) => JSON.parse(line) as Record<string, unknown>);
  const message = events.filter((event) => event.type === "item.completed").map((event) => event.item as Record<string, unknown>)
    .filter((item) => item?.type === "agent_message").at(-1);
  if (!message || typeof message.text !== "string") throw new Error("Codex judge emitted no answer");
  const parsed = JSON.parse(message.text) as { results: Judgment[] };
  const completed = events.findLast((event) => event.type === "turn.completed") as { usage?: unknown } | undefined;
  const tools = new Set(["command_execution", "mcp_tool_call", "file_change", "web_search"]);
  const toolCalls = events.filter((event) => event.type === "item.completed" && tools.has(String((event.item as Record<string, unknown>)?.type))).length;
  return { judgments: parsed.results, usage: completed?.usage, toolCalls };
}

function parseClaude(stdout: string): { judgments: Judgment[]; usage: unknown; models: string[]; toolCalls: number } {
  const envelope = JSON.parse(stdout) as Record<string, unknown> | Array<Record<string, unknown>>;
  const messages = Array.isArray(envelope) ? envelope : [envelope];
  const result = messages.findLast((item) => item.type === "result") ?? messages.at(-1);
  if (!result) throw new Error("Claude judge emitted no result");
  const parsed = (result.structured_output ?? JSON.parse(String(result.result))) as { results: Judgment[] };
  const models = [...new Set(messages.filter((message) => message.type === "assistant").map((message) => {
    const assistant = message.message as Record<string, unknown> | undefined;
    return typeof assistant?.model === "string" ? assistant.model : undefined;
  }).filter((model): model is string => model !== undefined))];
  const toolCalls = messages.filter((message) => message.type === "assistant").flatMap((message) => {
    const assistant = message.message as Record<string, unknown> | undefined;
    return Array.isArray(assistant?.content) ? assistant.content as Array<Record<string, unknown>> : [];
  }).filter((block) => block.type === "tool_use" && block.name !== "StructuredOutput").length;
  return { judgments: parsed.results, usage: result.usage, models, toolCalls };
}

function validateJudgments(judgments: Judgment[], records: RunRecord[], factCount: number): void {
  if (judgments.length !== records.length) throw new Error(`Expected ${records.length} judgments, got ${judgments.length}`);
  const expectedIds = new Set(records.map((_, index) => `response-${index + 1}`));
  for (const judgment of judgments) {
    if (!expectedIds.delete(judgment.responseId)) throw new Error(`Duplicate or unknown response id: ${judgment.responseId}`);
    if (judgment.requiredFacts.length !== factCount) throw new Error(`${judgment.responseId}: wrong required fact count`);
    const indexes = new Set(judgment.requiredFacts.map((fact) => fact.factIndex));
    if (indexes.size !== factCount || [...indexes].some((index) => index < 1 || index > factCount)) throw new Error(`${judgment.responseId}: invalid fact indexes`);
  }
}

async function main(): Promise<void> {
  const [runsArg, outputArg] = process.argv.slice(2);
  if (!runsArg || !outputArg) throw new Error("Usage: judge.ts <runs.jsonl[,runs.jsonl...]> <judgments.jsonl> [cases.json] [brain-repo]");
  const runsPaths = runsArg.split(",").map((path) => resolve(path));
  const outputPath = resolve(outputArg);
  const casesPath = resolve(process.argv[4] ?? "programs/brain-llm-language-ab/cases.json");
  const brainRepo = resolve(process.argv[5] ?? process.env.BRAIN_REPO ?? join(homedir(), "dev/brain"));
  const caseFile = JSON.parse(readFileSync(casesPath, "utf8")) as RepresentationCaseFile;
  const records = runsPaths.flatMap((path) => readFileSync(path, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line) as RunRecord))
    .filter((record) => record.status === "success");
  mkdirSync(dirname(outputPath), { recursive: true });
  const prior = readFileSync(outputPath, { encoding: "utf8", flag: "a+" }).split("\n").filter(Boolean)
    .map((line) => JSON.parse(line) as Record<string, unknown>);
  const incompatible = prior.find((record) => record.status === "success" && record.judgePromptVersion !== JUDGE_PROMPT_VERSION);
  if (incompatible) throw new Error(`Output contains incompatible judge prompt version for ${String(incompatible.judgedHarness)}:${String(incompatible.caseId)}`);
  const completed = new Set(prior.filter((record) => record.status === "success").map((record) => `${record.judgedHarness}:${record.caseId}`));
  const jobs = caseFile.answerCases.flatMap((testCase) => (["codex", "claude"] as Harness[]).map((judgedHarness) => ({ testCase, judgedHarness })))
    .filter((job) => !completed.has(`${job.judgedHarness}:${job.testCase.id}`));
  console.error(JSON.stringify({ planned: jobs.length, alreadyComplete: completed.size, output: outputPath }));
  for (const { testCase, judgedHarness } of jobs) {
    const matching = records.filter((record) => record.caseId === testCase.id && record.harness === judgedHarness);
    const groups = Map.groupBy(matching, (record) => record.arm ?? "null");
    if (groups.size === 0 || [...groups.entries()].some(([, group]) => group.length !== 3)) {
      throw new Error(`${judgedHarness}:${testCase.id}: expected 3 responses per arm, got ${[...groups.entries()].map(([arm, group]) => `${arm}=${group.length}`).join(", ") || "none"}`);
    }
    const selected = orderJudgeRecords(matching);
    const context = testCase.contextPaths.map((path) => ({ path, content: git(brainRepo, ["show", `${caseFile.brainCommit}:${path}`]) }));
    const prompt = buildJudgePrompt(testCase, context, selected);
    const outputSchema = schema(selected.length, testCase.requiredFacts.length);
    const tempRoot = mkdtempSync(join(tmpdir(), "brain-llm-judge-"));
    const schemaPath = join(tempRoot, "schema.json");
    writeFileSync(schemaPath, JSON.stringify(outputSchema));
    const judgeHarness: Harness = judgedHarness === "codex" ? "claude" : "codex";
    try {
      let parsed: { judgments: Judgment[]; usage: unknown; toolCalls: number; models?: string[] };
      let latencyMs: number;
      if (judgeHarness === "codex") {
        const measured = await execute("codex", ["exec", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only", "--model", "gpt-5.6-sol", "--config", 'model_reasoning_effort="medium"', "--json", "--output-schema", schemaPath, "--cd", tempRoot, "-"], prompt, tempRoot, 600000);
        parsed = parseCodex(measured.stdout);
        latencyMs = measured.latencyMs;
      } else {
        const measured = await execute("claude", ["-p", "--output-format", "json", "--verbose", "--json-schema", JSON.stringify(outputSchema), "--model", "claude-opus-5", "--effort", "medium", "--no-session-persistence", "--tools", "", "--setting-sources", "", "--settings", '{"verbose":true,"hooks":{}}', "--strict-mcp-config", "--disable-slash-commands"], prompt, tempRoot, 600000);
        parsed = parseClaude(measured.stdout);
        latencyMs = measured.latencyMs;
      }
      validateJudgments(parsed.judgments, selected, testCase.requiredFacts.length);
      if (parsed.toolCalls !== 0) throw new Error(`Judge used ${parsed.toolCalls} tools`);
      appendFileSync(outputPath, `${JSON.stringify({
        status: "success",
        recordedAt: new Date().toISOString(),
        judgePromptVersion: JUDGE_PROMPT_VERSION,
        caseId: testCase.id,
        judgedHarness,
        judgeHarness,
        judgeModel: judgeHarness === "codex" ? "gpt-5.6-sol" : "claude-opus-5",
        judgeModels: parsed.models,
        latencyMs,
        usage: parsed.usage,
        toolCalls: parsed.toolCalls,
        responseOrder: selected.map((record, index) => ({ responseId: `response-${index + 1}`, runKey: record.runKey })),
        judgments: parsed.judgments.map((judgment) => {
          const index = Number.parseInt(judgment.responseId.replace("response-", ""), 10) - 1;
          return { ...judgment, runKey: selected[index].runKey };
        }),
      })}\n`);
      console.error(`ok ${judgeHarness}->${judgedHarness}:${testCase.id}`);
    } finally {
      rmSync(tempRoot, { recursive: true, force: true });
    }
  }
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) await main();
