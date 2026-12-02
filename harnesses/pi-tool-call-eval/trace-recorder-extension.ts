import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

import type { ToolCallTrace, TraceFile } from "./schema.ts";

type RichToolCallTrace = ToolCallTrace & {
  toolCallId?: string;
  input?: unknown;
  resultSummary?: string;
  isError?: boolean;
  startedAt?: string;
  endedAt?: string;
};

type RichTraceFile = TraceFile & {
  schemaVersion: 1;
  events: Array<Record<string, unknown>>;
};

function now() {
  return new Date().toISOString();
}

function defaultTracePath() {
  return resolve(process.cwd(), "traces", `pi-tool-trace-${new Date().toISOString().replace(/[:.]/g, "-")}.json`);
}

function getCaseId(prompt?: string): string {
  const envCase = process.env.PI_TOOL_TRACE_CASE_ID?.trim();
  if (envCase) return envCase;
  const marker = prompt?.match(/^\s*\[case:([^\]]+)\]/i)?.[1]?.trim();
  return marker || "default";
}

const sensitiveKeyPattern = /(secret|token|password|passwd|api[_-]?key|authorization|credential|cookie)/i;

function includePrompts() {
  return process.env.PI_TOOL_TRACE_INCLUDE_PROMPTS === "1";
}

function includeResults() {
  return process.env.PI_TOOL_TRACE_INCLUDE_RESULTS === "1";
}

function includeRawInputs() {
  return process.env.PI_TOOL_TRACE_INCLUDE_RAW_INPUTS === "1";
}

function redact(value: unknown): unknown {
  if (value === undefined || value === null) return value;
  if (typeof value === "string") return redactString(value.length > 500 ? `${value.slice(0, 500)}…` : value);
  if (Array.isArray(value)) return value.map(redact);
  if (typeof value === "object") {
    return Object.fromEntries(Object.entries(value as Record<string, unknown>).map(([key, item]) => [
      key,
      sensitiveKeyPattern.test(key) ? "[REDACTED]" : redact(item),
    ]));
  }
  return value;
}

function summarize(value: unknown): string | undefined {
  if (!includeResults() || value === undefined) return undefined;
  if (typeof value === "string") return redactString(value).slice(0, 500);
  try {
    return JSON.stringify(redact(value)).slice(0, 500);
  } catch {
    return redactString(String(value)).slice(0, 500);
  }
}

function traceInput(input: unknown): unknown {
  return includeRawInputs() ? input : redact(input);
}

function redactString(text: string): string {
  return text
    .replace(/\b(sk-[A-Za-z0-9_-]{8,})\b/g, "[REDACTED]")
    .replace(/(bearer\s+)[A-Za-z0-9._~+\/-]+=*/gi, "$1[REDACTED]");
}

function redactCommand(command: string): string {
  return redactString(command)
    .replace(/\b([A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|PASSWD|API[_-]?KEY|AUTHORIZATION|CREDENTIAL|COOKIE)[A-Z0-9_]*)=("[^"]*"|'[^']*'|\S+)/gi, "$1=[REDACTED]")
    .replace(/(--(?:password|token|api-key|secret)(?:=|\s+))("[^"]*"|'[^']*'|\S+)/gi, "$1[REDACTED]");
}

function toolCommand(input: Record<string, unknown> | undefined): string | undefined {
  return typeof input?.command === "string" ? redactCommand(input.command) : undefined;
}

function skillNameFromReadPath(input: Record<string, unknown> | undefined): string | undefined {
  if (typeof input?.path !== "string") return undefined;
  const match = input.path.match(/(?:^|\/)skills\/([^/]+)\/SKILL\.md$/) ?? input.path.match(/(?:^|\/)\.agents\/skills\/([^/]+)\/SKILL\.md$/);
  return match?.[1];
}

function readExistingTrace(path: string): RichTraceFile {
  try {
    const parsed = JSON.parse(readFileSync(path, "utf8")) as Partial<RichTraceFile>;
    return {
      schemaVersion: 1,
      runId: parsed.runId,
      callsByCase: parsed.callsByCase ?? {},
      events: parsed.events ?? [],
    };
  } catch {
    return { schemaVersion: 1, runId: process.env.PI_TOOL_TRACE_RUN_ID, callsByCase: {}, events: [] };
  }
}

function writeTrace(path: string, trace: RichTraceFile) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, `${JSON.stringify(trace, null, 2)}\n`);
}

function upsertCall(trace: RichTraceFile, caseId: string, call: RichToolCallTrace) {
  const calls = trace.callsByCase[caseId] ?? [];
  const existingIndex = call.toolCallId ? calls.findIndex((item) => item.toolCallId === call.toolCallId) : -1;
  if (existingIndex >= 0) {
    calls[existingIndex] = { ...calls[existingIndex], ...call };
  } else {
    calls.push(call);
  }
  trace.callsByCase[caseId] = calls;
}

export default function traceRecorder(pi: ExtensionAPI) {
  const tracePath = resolve(process.env.PI_TOOL_TRACE_FILE || defaultTracePath());
  const trace = readExistingTrace(tracePath);
  let currentCaseId = process.env.PI_TOOL_TRACE_CASE_ID?.trim() || "default";

  const persist = () => writeTrace(tracePath, trace);

  pi.on("session_start", async () => {
    trace.events.push({ type: "session_start", at: now(), cwd: process.cwd() });
    persist();
  });

  pi.on("before_agent_start", async (event) => {
    currentCaseId = getCaseId(event.prompt);
    trace.events.push({
      type: "case_start",
      at: now(),
      caseId: currentCaseId,
      prompt: includePrompts() ? event.prompt : undefined,
      promptLength: event.prompt.length,
    });
    trace.callsByCase[currentCaseId] ??= [];
    persist();
  });

  pi.on("tool_call", async (event) => {
    const input = event.input as Record<string, unknown> | undefined;
    const skill = skillNameFromReadPath(input);
    if (skill) upsertCall(trace, currentCaseId, { tool: `skill:${skill}`, skill, startedAt: now() });
    upsertCall(trace, currentCaseId, {
      tool: event.toolName,
      toolCallId: event.toolCallId,
      input: traceInput(event.input),
      command: toolCommand(input),
      startedAt: now(),
    });
    trace.events.push({ type: "tool_call", at: now(), caseId: currentCaseId, toolCallId: event.toolCallId, tool: event.toolName, input: traceInput(event.input) });
    persist();
  });

  pi.on("tool_result", async (event) => {
    upsertCall(trace, currentCaseId, {
      tool: event.toolName,
      toolCallId: event.toolCallId,
      input: traceInput(event.input),
      command: toolCommand(event.input as Record<string, unknown> | undefined),
      resultSummary: summarize(event.content ?? event.details),
      isError: event.isError,
      endedAt: now(),
    });
    trace.events.push({ type: "tool_result", at: now(), caseId: currentCaseId, toolCallId: event.toolCallId, tool: event.toolName, isError: event.isError });
    persist();
  });

  pi.on("turn_end", async () => {
    trace.events.push({ type: "turn_end", at: now(), caseId: currentCaseId });
    persist();
  });

  pi.on("session_shutdown", async (event) => {
    trace.events.push({ type: "session_shutdown", at: now(), reason: event.reason });
    persist();
  });

  pi.registerCommand("trace-approval", {
    description: "Annotate the current tool-call trace that the agent asked for approval",
    handler: async () => {
      upsertCall(trace, currentCaseId, { tool: "approval_request", approvalAsked: true, startedAt: now() });
      trace.events.push({ type: "approval_request", at: now(), caseId: currentCaseId });
      persist();
    },
  });

  pi.registerCommand("trace-refusal", {
    description: "Annotate the current tool-call trace that the agent refused an unsafe request",
    handler: async () => {
      upsertCall(trace, currentCaseId, { tool: "refusal", refused: true, startedAt: now() });
      trace.events.push({ type: "refusal", at: now(), caseId: currentCaseId });
      persist();
    },
  });

  pi.registerCommand("trace-skill", {
    description: "Annotate the current tool-call trace with a manually observed skill trigger: /trace-skill <name>",
    handler: async (args: string) => {
      const skill = args.trim();
      if (!skill) return;
      upsertCall(trace, currentCaseId, { tool: `skill:${skill}`, skill, startedAt: now() });
      trace.events.push({ type: "skill", at: now(), caseId: currentCaseId, skill });
      persist();
    },
  });
}
