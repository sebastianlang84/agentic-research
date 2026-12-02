import { homedir } from "node:os";
import assert from "node:assert/strict";
import test from "node:test";
import {
  extractBrainMarkdownPaths,
  isIndexScaffolding,
  normalizeBrainPath,
  normalizeClaudeTrace,
  normalizeCodexTrace,
  normalizeToolEvent,
  sumOpenedBrainBytes,
} from "./trace.ts";
const HOME = homedir();

test("normalizes canonical and symlink Brain paths but rejects traversal and outside paths", () => {
  assert.equal(normalizeBrainPath(HOME + "/.agents/brain/methods/a.md"), "methods/a.md");
  assert.equal(normalizeBrainPath(HOME + "/dev/brain/README.md"), "README.md");
  assert.equal(normalizeBrainPath("decisions/a.md"), "decisions/a.md");
  assert.equal(normalizeBrainPath("../outside.md"), null);
  assert.equal(normalizeBrainPath("/etc/outside.md"), null);
  assert.equal(normalizeBrainPath("~/.agents/AGENTS.md"), null);
});

test("extracts ranked Codex retrieval paths, opens, skill use, and output bytes", () => {
  const stdout = [
    { type: "item.completed", item: { id: "s", type: "command_execution", command: "/bin/bash -lc \"sed -n '1,40p' " + HOME + "/.agents/skills/using-brain/SKILL.md\"", aggregated_output: "skill", exit_code: 0, status: "completed" } },
    { type: "item.completed", item: { id: "r", type: "command_execution", command: "rg -n purpose .", aggregated_output: "brain-architecture.md: Purpose\nREADME.md: purpose", exit_code: 0, status: "completed" } },
    { type: "item.completed", item: { id: "o", type: "command_execution", command: "sed -n '1,80p' brain-architecture.md", aggregated_output: "body", exit_code: 0, status: "completed" } },
    { type: "item.completed", item: { type: "agent_message", text: "{\"answer\":\"ok\"}" } },
    { type: "turn.completed", usage: { input_tokens: 10 } },
  ].map((event) => JSON.stringify(event)).join("\n");
  const trace = normalizeCodexTrace(stdout);
  assert.deepEqual(trace.rankedPaths, ["brain-architecture.md", "README.md"]);
  assert.deepEqual(trace.openedMarkdownPaths, ["brain-architecture.md"]);
  assert.deepEqual(trace.skillCalls, ["using-brain"]);
  assert.equal(trace.totalToolOutputBytes, Buffer.byteLength("skill") + Buffer.byteLength("brain-architecture.md: Purpose\nREADME.md: purpose") + Buffer.byteLength("body"));
  assert.deepEqual(trace.usage, { input_tokens: 10 });
});

test("pairs Claude tool calls with results and excludes StructuredOutput from ordinary opens", () => {
  const stdout = [
    { type: "assistant", message: { content: [{ type: "tool_use", id: "skill", name: "Skill", input: { skill: "using-brain" } }] } },
    { type: "user", message: { content: [{ type: "tool_result", tool_use_id: "skill", content: "loaded" }] } },
    { type: "assistant", message: { content: [{ type: "tool_use", id: "read", name: "Read", input: { file_path: HOME + "/.agents/brain/README.md" } }] } },
    { type: "user", message: { content: [{ type: "tool_result", tool_use_id: "read", content: "status: draft" }] } },
    { type: "assistant", message: { content: [{ type: "tool_use", id: "structured", name: "StructuredOutput", input: { answer: "ok" } }] } },
    { type: "result", structured_output: { answer: "ok" }, usage: { output_tokens: 4 } },
  ].map((event) => JSON.stringify(event)).join("\n");
  const trace = normalizeClaudeTrace(stdout);
  assert.deepEqual(trace.skillCalls, ["using-brain"]);
  assert.deepEqual(trace.openedMarkdownPaths, ["README.md"]);
  assert.equal(trace.toolEvents.at(-1)?.classifications.includes("structured-output"), true);
  assert.deepEqual(trace.finalResponse, { answer: "ok" });
});

test("marks unknown Brain shell commands invalid instead of guessing", () => {
  const event = normalizeToolEvent({
    provider: "codex",
    providerEventIndex: 0,
    sequence: 1,
    tool: "command_execution",
    command: "python3 custom_reader.py README.md",
  });
  assert.equal(event.classifications.includes("unclassified-brain-shell"), true);
});

test("does not classify a retrieval pipe through head as a file open", () => {
  const event = normalizeToolEvent({
    provider: "claude",
    providerEventIndex: 0,
    sequence: 1,
    tool: "Bash",
    command: "rg -l purpose " + HOME + "/.agents/brain --glob '*.md' | head -30",
    output: HOME + "/.agents/brain/brain-architecture.md",
  });
  assert.equal(event.classifications.includes("retrieval"), true);
  assert.equal(event.classifications.includes("open"), false);
});

test("treats cd to the canonical Brain root as benign shell routing", () => {
  const event = normalizeToolEvent({
    provider: "claude",
    providerEventIndex: 0,
    sequence: 1,
    tool: "Bash",
    command: "cd " + HOME + "/.agents/brain && rg -l purpose --glob '*.md' | head -30",
    output: "brain-architecture.md",
  });
  assert.equal(event.classifications.includes("unclassified-brain-shell"), false);
});

test("does not split escaped quoted rg alternatives inside a shell wrapper", () => {
  const event = normalizeToolEvent({
    provider: "codex",
    providerEventIndex: 0,
    sequence: 1,
    tool: "command_execution",
    command: '/bin/bash -lc "rg -n -i \\"measured improvement|frozen|one lever\\" methods --glob \'*.md\'"',
    output: "methods/measured-improvement-loop.md:1:measured improvement",
  });
  assert.equal(event.classifications.includes("retrieval"), true);
  assert.equal(event.classifications.includes("unclassified-brain-shell"), false);
});

test("accepts read-only sorting in a retrieval pipeline", () => {
  const event = normalizeToolEvent({
    provider: "codex",
    providerEventIndex: 0,
    sequence: 1,
    tool: "command_execution",
    command: "/bin/bash -lc \"find decisions -name '*.md' | sort\"",
    output: "decisions/index.md",
  });
  assert.equal(event.classifications.includes("retrieval"), true);
  assert.equal(event.classifications.includes("unclassified-brain-shell"), false);
});

test("accepts shell control syntax around read-only test and echo", () => {
  const event = normalizeToolEvent({
    provider: "codex",
    providerEventIndex: 0,
    sequence: 1,
    tool: "command_execution",
    command: "/bin/bash -lc 'for path in index.md; do if test -f \"$path\"; then echo \"$path\"; fi; done'",
    output: "index.md",
  });
  assert.equal(event.classifications.includes("unclassified-brain-shell"), false);
});

test("does not let loop syntax hide an unknown command", () => {
  const event = normalizeToolEvent({
    provider: "codex",
    providerEventIndex: 0,
    sequence: 1,
    tool: "command_execution",
    command: "/bin/bash -lc 'while rm index.md; do true; done'",
    output: "",
  });
  assert.equal(event.classifications.includes("unclassified-brain-shell"), true);
});

test("index scaffolding and unique UTF-8 opened bytes are deterministic", () => {
  assert.equal(isIndexScaffolding("index.md"), true);
  assert.equal(isIndexScaffolding("methods/index.md"), true);
  assert.equal(isIndexScaffolding("methods/a.md"), false);
  assert.equal(sumOpenedBrainBytes(["README.md", "README.md", "ä.md"], { "README.md": 10, "ä.md": 7 }), 17);
  assert.deepEqual(extractBrainMarkdownPaths("README.md and methods/a.md"), ["README.md", "methods/a.md"]);
});
