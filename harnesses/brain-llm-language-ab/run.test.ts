import assert from "node:assert/strict";
import test from "node:test";
import {
  PROMPT_VERSION,
  buildPrompt,
  parseClaudeOutput,
  parseCodexOutput,
  runKey,
  sanitizeRunError,
  scoreDeterministic,
} from "./run.ts";
import type { AnswerCase } from "./schema.ts";

const answerCase: AnswerCase = {
  id: "trust-case",
  class: "trust",
  question: "What is authoritative?",
  contextPaths: ["preferences/example.md"],
  requiredFacts: ["This rubric must not enter the generating prompt."],
  forbiddenClaims: ["This forbidden claim must not enter the generating prompt."],
  expectedTrust: "draft-unverified",
  critical: true,
};

test("buildPrompt supplies only the question, labelled context, and answer contract", () => {
  const prompt = buildPrompt(answerCase, [{ path: "preferences/example.md", content: "# Example\n\nDraft." }]);
  assert.equal(PROMPT_VERSION, 4);
  assert.match(prompt, /What is authoritative\?/);
  assert.match(prompt, /BEGIN FILE preferences\/example\.md/);
  assert.match(prompt, /# Example/);
  assert.match(prompt, /least trusted state that the CONTEXT files themselves declare/);
  assert.match(prompt, /not-applicable only when no CONTEXT file declares either/);
  assert.match(prompt, /normalized classification only in trustState/);
  assert.match(prompt, /do not repeat or paraphrase it in answer or claims/);
  assert.match(prompt, /may state the source's own status or verification metadata/);
  assert.doesNotMatch(prompt, /draft-unverified|stable-unverified|human-verified/);
  assert.doesNotMatch(prompt, /rubric must not enter/);
  assert.doesNotMatch(prompt, /forbidden claim must not enter/);
});

test("buildPrompt preserves the question and contract with an empty context", () => {
  const prompt = buildPrompt(answerCase, []);
  assert.match(prompt, /What is authoritative\?/);
  assert.match(prompt, /CONTEXT\n\n$/);
  assert.doesNotMatch(prompt, /BEGIN FILE/);
});

test("parseCodexOutput extracts the final structured answer and provider usage", () => {
  const stdout = [
    JSON.stringify({ type: "thread.started", thread_id: "redacted" }),
    JSON.stringify({ type: "item.completed", item: { id: "1", type: "agent_message", text: '{"answer":"A","claims":["A"],"sourcePaths":["a.md"],"trustState":null}' } }),
    JSON.stringify({ type: "turn.completed", usage: { input_tokens: 101, cached_input_tokens: 5, output_tokens: 17 } }),
  ].join("\n");
  const parsed = parseCodexOutput(stdout, "");
  assert.equal(parsed.answer.answer, "A");
  assert.deepEqual(parsed.usage, {
    inputTokens: 101,
    cachedInputTokens: 5,
    cacheWriteInputTokens: null,
    outputTokens: 17,
    reasoningOutputTokens: null,
  });
  assert.deepEqual(parsed.eventTypes, ["thread.started", "item.completed", "turn.completed"]);
  assert.equal(parsed.toolCalls, 0);
});

test("parseClaudeOutput extracts structured output, usage, model, and tool calls", () => {
  const stdout = JSON.stringify({
    type: "result",
    subtype: "success",
    result: "fallback",
    structured_output: { answer: "A", claims: ["A"], sourcePaths: ["a.md"], trustState: null },
    usage: { input_tokens: 88, cache_read_input_tokens: 3, output_tokens: 12 },
    modelUsage: { "claude-opus-test": { inputTokens: 88, outputTokens: 12 } },
    num_turns: 1,
  });
  const parsed = parseClaudeOutput(stdout);
  assert.equal(parsed.answer.answer, "A");
  assert.equal(parsed.model, "claude-opus-test");
  assert.deepEqual(parsed.usage, {
    inputTokens: 91,
    cachedInputTokens: 3,
    cacheWriteInputTokens: 0,
    outputTokens: 12,
  });
  assert.equal(parsed.toolCalls, 0);
});

test("parseClaudeOutput handles verbose arrays and takes the final assistant model", () => {
  const stdout = JSON.stringify([
    { type: "assistant", message: { model: "claude-haiku-helper", content: [{ type: "text", text: "prelude" }] } },
    { type: "assistant", message: { model: "claude-opus-answer", content: [{ type: "tool_use", name: "StructuredOutput" }] } },
    {
      type: "result",
      subtype: "success",
      structured_output: { answer: "A", claims: ["A"], sourcePaths: ["a.md"], trustState: null },
      usage: { input_tokens: 2, cache_creation_input_tokens: 80, cache_read_input_tokens: 5, output_tokens: 12 },
      modelUsage: { "claude-haiku-helper": {}, "claude-opus-answer": {} },
    },
  ]);
  const parsed = parseClaudeOutput(stdout);
  assert.equal(parsed.model, "claude-opus-answer");
  assert.deepEqual(parsed.models, ["claude-haiku-helper", "claude-opus-answer"]);
  assert.equal(parsed.usage.inputTokens, 87);
  assert.equal(parsed.toolCalls, 0);
});

test("deterministic scoring requires exact expected paths and trust state", () => {
  assert.deepEqual(scoreDeterministic(answerCase, {
    answer: "A",
    claims: ["A"],
    sourcePaths: ["preferences/example.md"],
    trustState: "draft-unverified",
  }), {
    trustStateCorrect: true,
    sourcePathPrecision: 1,
    sourcePathRecall: 1,
    sourcePathsExact: true,
  });
});

test("runKey is stable and distinguishes repeats and harnesses", () => {
  assert.equal(runKey("baseline", "codex", "case-a", 2), "baseline:codex:case-a:2");
  assert.notEqual(runKey("baseline", "codex", "case-a", 2), runKey("baseline", "claude", "case-a", 2));
  assert.equal(runKey("baseline", "codex", "case-a", 2, "empty"), "empty:baseline:codex:case-a:2");
});

test("sanitizeRunError removes provider output and transient identifiers", () => {
  const error = new Error('claude exited 1: {"session_id":"secret-session","request_id":"secret-request"}');
  assert.equal(sanitizeRunError(error), "claude exited 1: provider output redacted");
  assert.equal(sanitizeRunError(new Error("Structured answer is missing answer")), "Structured answer is missing answer");
});
