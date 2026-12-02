// Parsers for local agent transcripts. Both readers emit one flat, time-ordered event stream per
// session file: real human turns and tool calls paired with their results. Nothing here decides
// whether a turn is a Brain question; that is collect.ts. Shapes mirror
// ~/dev/brain/tools/mine_sessions.py (copied, not imported: no cross-repo runtime import).
import { createReadStream } from "node:fs";
import { createInterface } from "node:readline";

export type Harness = "claude-code" | "codex";

export type UserEvent = {
  kind: "user";
  at: string;
  text: string;
  cwd?: string;
};

export type ToolEvent = {
  kind: "tool";
  at: string;
  tool: string;
  input?: unknown;
  command?: string;
  /** Text the model actually saw (tool result). */
  output: string;
  /** Exact bytes of file content for a direct file read, when the harness records it separately. */
  fileContentBytes?: number;
  /** The output block covers several commands of one script and cannot be split. */
  sharedOutput?: boolean;
  cwd?: string;
};

export type SessionEvent = UserEvent | ToolEvent;

// ---------------------------------------------------------------------------- redaction ----
// Applied to every user string before it leaves the parser. Same list as mine_sessions.py.
const SECRET_PATTERNS: RegExp[] = [
  /sk-[A-Za-z0-9_-]{20,}/g,
  /(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}/g,
  /github_pat_[A-Za-z0-9_]{20,}/g,
  /xox[baprs]-[A-Za-z0-9-]{10,}/g,
  /AKIA[0-9A-Z]{16}/g,
  /AIza[0-9A-Za-z_-]{30,}/g,
  /eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g,
  /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----/g,
  /\b(?:bearer|token|api[_-]?key|secret|passwo?rd)\b\s*[:=]\s*\S{8,}/gi,
];

export function redact(text: string): string {
  let out = text;
  for (const pattern of SECRET_PATTERNS) out = out.replace(pattern, "[REDACTED]");
  return out;
}

// ------------------------------------------------------------------------ harness noise ----
// Non-human material in the user role: injected reminders, slash-command expansions, skill
// bodies, AGENTS.md payloads, continuation recaps. Reminder blocks are stripped first because a
// genuine question can carry one; the remaining markers disqualify the whole turn.
const STRIP_BLOCKS: RegExp[] = [
  /<system-reminder>[\s\S]*?<\/system-reminder>/g,
  /<ide_selection>[\s\S]*?<\/ide_selection>/g,
  /<ide_opened_file>[\s\S]*?<\/ide_opened_file>/g,
];

const NOISE_MARKERS = [
  "<command-name>",
  "<command-message>",
  "<local-command-stdout>",
  "<user-prompt-submit-hook>",
  "<task-notification>",
  "Caveat: The messages below were generated",
  "[Request interrupted",
  "This is how Claude Code surfaces messages",
  "<environment_context>",
  "## Environment context",
  "# AGENTS.md instructions",
  "<INSTRUCTIONS>",
  "Base directory for this skill:",
  "This session is being continued from a previous conversation",
  "The summary below covers the earlier portion",
];

export function cleanUserText(raw: string): string | null {
  let text = raw;
  for (const block of STRIP_BLOCKS) text = text.replace(block, "");
  text = text.trim();
  if (!text) return null;
  if (NOISE_MARKERS.some((marker) => text.includes(marker))) return null;
  return redact(text);
}

function asRecord(value: unknown): Record<string, unknown> | undefined {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown>
    : undefined;
}

function asString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

function textBlocks(content: unknown, blockType: string): string {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return "";
  return content
    .map((block) => {
      const record = asRecord(block);
      return record?.type === blockType ? asString(record.text) ?? "" : "";
    })
    .filter(Boolean)
    .join("\n");
}

function resultText(content: unknown): string {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return content === undefined || content === null ? "" : JSON.stringify(content);
  return content
    .map((block) => {
      if (typeof block === "string") return block;
      const record = asRecord(block);
      return asString(record?.text) ?? "";
    })
    .join("\n");
}

async function* jsonLines(path: string): AsyncGenerator<Record<string, unknown>> {
  const stream = createReadStream(path, { encoding: "utf8" });
  const lines = createInterface({ input: stream, crlfDelay: Infinity });
  for await (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    let parsed: unknown;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      continue;
    }
    const record = asRecord(parsed);
    if (record) yield record;
  }
}

// ----------------------------------------------------------------------- Claude Code ----
// One record per line; `type` user|assistant, `message.content` a string or block list. Tool
// calls are `tool_use` blocks in assistant records; results are `tool_result` blocks in user
// records that also carry a structured `toolUseResult` (for Read: `file.content`, the raw bytes).
export async function readClaudeCodeSession(path: string): Promise<SessionEvent[]> {
  const events: SessionEvent[] = [];
  const pending = new Map<string, { at: string; tool: string; input: unknown; cwd?: string }>();
  for await (const record of jsonLines(path)) {
    if (record.isSidechain === true || record.isMeta === true) continue;
    const message = asRecord(record.message);
    if (!message) continue;
    const at = asString(record.timestamp) ?? "";
    const cwd = asString(record.cwd);
    const content = message.content;
    if (record.type === "assistant" && Array.isArray(content)) {
      for (const block of content) {
        const use = asRecord(block);
        if (use?.type !== "tool_use") continue;
        const id = asString(use.id);
        const tool = asString(use.name) ?? "unknown";
        if (id) pending.set(id, { at, tool, input: use.input, cwd });
      }
      continue;
    }
    if (record.type !== "user") continue;
    if (Array.isArray(content) && content.some((block) => asRecord(block)?.type === "tool_result")) {
      for (const block of content) {
        const result = asRecord(block);
        if (result?.type !== "tool_result") continue;
        const id = asString(result.tool_use_id);
        const call = id ? pending.get(id) : undefined;
        if (!call) continue;
        if (id) pending.delete(id);
        const structured = asRecord(record.toolUseResult);
        const file = asRecord(structured?.file);
        const fileContent = asString(file?.content);
        const stdout = asString(structured?.stdout);
        events.push({
          kind: "tool",
          at: call.at,
          tool: call.tool,
          input: call.input,
          output: stdout ?? fileContent ?? resultText(result.content),
          fileContentBytes: fileContent !== undefined ? Buffer.byteLength(fileContent) : undefined,
          cwd: call.cwd,
        });
      }
      continue;
    }
    const text = cleanUserText(textBlocks(content, "text"));
    if (text) events.push({ kind: "user", at, text, cwd });
  }
  return events;
}

// ------------------------------------------------------------------------------ Codex ----
// Rollouts wrap everything in `{type, timestamp, payload}`. Human turns are `response_item`
// messages with role user; tool calls are `custom_tool_call` (name exec, input a JS snippet
// calling tools.exec_command({cmd})) or `function_call` (shell-style names, JSON arguments),
// each followed by a matching `*_output` keyed by call_id. cwd comes from `turn_context`.
const EXEC_CALL = /tools\.exec_command\((\{[\s\S]*?\})\)/g;

export type CodexCommand = { cmd: string; workdir?: string };

// apply_patch runs inside the same exec scripts as a patch string; the file headers are the
// only reliable write signal. Kind is what the collector needs: an added concept is new knowledge.
const PATCH_FILE = /\*\*\* (Add|Update|Delete) File: ([^\n"\\]+)/g;

export type PatchWrite = { kind: "add" | "update" | "delete"; path: string };

export function codexPatchWrites(input: string): PatchWrite[] {
  const writes: PatchWrite[] = [];
  for (const match of input.matchAll(PATCH_FILE)) {
    writes.push({ kind: match[1].toLowerCase() as PatchWrite["kind"], path: match[2].trim() });
  }
  return writes;
}

export function codexCommandsFromExec(input: string): CodexCommand[] {
  const commands: CodexCommand[] = [];
  for (const match of input.matchAll(EXEC_CALL)) {
    try {
      const parsed = asRecord(JSON.parse(match[1]));
      const cmd = asString(parsed?.cmd);
      if (cmd) commands.push({ cmd, workdir: asString(parsed?.workdir) });
    } catch {
      // A non-JSON argument (template literal, variable) cannot be recovered; skip it.
    }
  }
  return commands;
}

function codexShellCommand(name: string, args: unknown): string | undefined {
  const record = asRecord(args);
  if (!record) return undefined;
  const command = record.command ?? record.cmd;
  if (typeof command === "string") return command;
  if (Array.isArray(command)) return command.map(String).join(" ");
  return undefined;
}

function codexOutputText(output: unknown): string {
  if (typeof output === "string") {
    try {
      const parsed = asRecord(JSON.parse(output));
      const inner = asString(parsed?.output);
      if (inner !== undefined) return inner;
    } catch {
      // plain text
    }
    return output;
  }
  if (Array.isArray(output)) {
    const parts = output.map((block) => asString(asRecord(block)?.text) ?? "");
    // The exec tool prefixes a status header block ("Script completed ... Output:\n").
    const body = parts.length > 1 && /^Script (?:completed|failed)/.test(parts[0]) ? parts.slice(1) : parts;
    return body.join("");
  }
  return "";
}

export async function readCodexSession(path: string): Promise<SessionEvent[]> {
  const events: SessionEvent[] = [];
  const pending = new Map<string, { at: string; tool: string; commands: CodexCommand[]; input: unknown; cwd?: string }>();
  let cwd: string | undefined;
  for await (const record of jsonLines(path)) {
    const payload = asRecord(record.payload);
    if (!payload) continue;
    const at = asString(record.timestamp) ?? "";
    if (record.type === "turn_context") {
      cwd = asString(payload.cwd) ?? cwd;
      continue;
    }
    if (record.type !== "response_item") continue;
    const type = asString(payload.type);
    if (type === "message" && payload.role === "user") {
      const text = cleanUserText(textBlocks(payload.content, "input_text"));
      if (text) events.push({ kind: "user", at, text, cwd });
      continue;
    }
    const callId = asString(payload.call_id);
    if (type === "custom_tool_call" && callId) {
      const name = asString(payload.name) ?? "unknown";
      const input = asString(payload.input) ?? "";
      const commands = name === "exec" ? codexCommandsFromExec(input) : [];
      const patchWrites = codexPatchWrites(input);
      if (patchWrites.length > 0) events.push({ kind: "tool", at, tool: "apply_patch", input: { writes: patchWrites }, output: "", cwd });
      pending.set(callId, { at, tool: name === "exec" ? "shell" : name, commands, input: { input }, cwd });
      continue;
    }
    if (type === "function_call" && callId) {
      const name = asString(payload.name) ?? "unknown";
      let args: unknown;
      try {
        args = JSON.parse(asString(payload.arguments) ?? "{}");
      } catch {
        args = {};
      }
      const command = codexShellCommand(name, args);
      const workdir = asString(asRecord(args)?.workdir);
      pending.set(callId, {
        at,
        tool: command ? "shell" : name,
        commands: command ? [{ cmd: command, workdir }] : [],
        input: args,
        cwd,
      });
      continue;
    }
    if ((type === "custom_tool_call_output" || type === "function_call_output") && callId) {
      const call = pending.get(callId);
      if (!call) continue;
      pending.delete(callId);
      const output = codexOutputText(payload.output);
      if (call.commands.length === 0) {
        events.push({ kind: "tool", at: call.at, tool: call.tool, input: call.input, output, cwd: call.cwd });
        continue;
      }
      // Several exec_command calls in one script share one output block. Attach it to the
      // first command that opens a file, else to the first command; it cannot be split.
      const opener = call.commands.findIndex((command) => /^(?:cd\s+\S+\s*(?:&&|;)\s*)?(?:cat|sed|head|tail|nl)\b/.test(command.cmd.trim()));
      const carrier = opener >= 0 ? opener : 0;
      call.commands.forEach((command, index) => {
        events.push({
          kind: "tool",
          at: call.at,
          tool: "shell",
          command: command.cmd,
          input: { command: command.cmd },
          output: index === carrier ? output : "",
          sharedOutput: call.commands.length > 1,
          // exec_command runs in its own workdir, which need not equal the turn cwd.
          cwd: command.workdir ?? call.cwd,
        });
      });
    }
  }
  return events;
}

export const SESSION_READERS: Record<Harness, (path: string) => Promise<SessionEvent[]>> = {
  "claude-code": readClaudeCodeSession,
  codex: readCodexSession,
};
