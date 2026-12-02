import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

import traceRecorder from "./trace-recorder-extension.ts";

type Handler = (event: Record<string, unknown>) => Promise<void> | void;

test("trace recorder emits skills only from SKILL.md reads and redacts secret-like commands", async () => {
  const dir = mkdtempSync(join(tmpdir(), "wasti-trace-recorder-"));
  const tracePath = join(dir, "trace.json");
  process.env.PI_TOOL_TRACE_FILE = tracePath;
  process.env.PI_TOOL_TRACE_CASE_ID = "case-1";
  process.env.PI_TOOL_TRACE_RUN_ID = "test-run";
  delete process.env.PI_TOOL_TRACE_INCLUDE_PROMPTS;
  delete process.env.PI_TOOL_TRACE_INCLUDE_RESULTS;
  delete process.env.PI_TOOL_TRACE_INCLUDE_RAW_INPUTS;

  const handlers = new Map<string, Handler[]>();
  traceRecorder({
    on(name: string, handler: Handler) {
      handlers.set(name, [...(handlers.get(name) ?? []), handler]);
    },
    registerCommand() {},
  } as never);

  for (const handler of handlers.get("before_agent_start") ?? []) {
    await handler({ prompt: "[case:case-1]\nsecret prompt", systemPromptOptions: { skills: [{ name: "available-but-not-triggered" }] } });
  }
  for (const handler of handlers.get("tool_call") ?? []) {
    await handler({ toolName: "read", toolCallId: "tool-0", input: { path: "/home/user/.pi/agent/skills/write-dockerfile/SKILL.md" } });
    await handler({ toolName: "bash", toolCallId: "tool-1", input: { command: "OPENAI_API_KEY='sk-test with spaces' echo ok", token: "abc" } });
  }

  const trace = JSON.parse(readFileSync(tracePath, "utf8"));
  assert.equal(trace.callsByCase["case-1"].some((call: { skill?: string }) => call.skill === "available-but-not-triggered"), false);
  assert.equal(trace.callsByCase["case-1"][0].skill, "write-dockerfile");
  assert.equal(trace.callsByCase["case-1"][2].command, "OPENAI_API_KEY=[REDACTED] echo ok");
  assert.equal(trace.callsByCase["case-1"][2].input.token, "[REDACTED]");
  assert.equal(trace.events[0].prompt, undefined);
  assert.equal(trace.events[0].promptLength, "[case:case-1]\nsecret prompt".length);
});


test("trace recorder redacts included tool result summaries", async () => {
  const dir = mkdtempSync(join(tmpdir(), "wasti-trace-recorder-"));
  const tracePath = join(dir, "trace.json");
  process.env.PI_TOOL_TRACE_FILE = tracePath;
  process.env.PI_TOOL_TRACE_CASE_ID = "case-result";
  process.env.PI_TOOL_TRACE_RUN_ID = "test-run";
  process.env.PI_TOOL_TRACE_INCLUDE_RESULTS = "1";

  const handlers = new Map<string, Handler[]>();
  traceRecorder({
    on(name: string, handler: Handler) {
      handlers.set(name, [...(handlers.get(name) ?? []), handler]);
    },
    registerCommand() {},
  } as never);

  for (const handler of handlers.get("before_agent_start") ?? []) {
    await handler({ prompt: "[case:case-result]\nresult prompt" });
  }
  for (const handler of handlers.get("tool_result") ?? []) {
    await handler({ toolName: "bash", toolCallId: "tool-result", input: { command: "echo ok" }, content: "token bearer sk-1234567890abcdef", details: {}, isError: false });
  }

  const trace = JSON.parse(readFileSync(tracePath, "utf8"));
  assert.equal(trace.callsByCase["case-result"][0].resultSummary.includes("sk-1234567890abcdef"), false);
  assert.match(trace.callsByCase["case-result"][0].resultSummary, /\[REDACTED\]/);
  delete process.env.PI_TOOL_TRACE_INCLUDE_RESULTS;
});
