import { homedir } from "node:os";
import { posix } from "node:path";
const HOME = homedir();

export const BRAIN_ROOTS = [
  HOME + "/.agents/brain",
  HOME + "/dev/brain",
] as const;

export type TraceProvider = "codex" | "claude";

export type ToolClassification =
  | "retrieval"
  | "open"
  | "skill"
  | "structured-output"
  | "other"
  | "unclassified-brain-shell";

export type NormalizedToolEvent = {
  sequence: number;
  provider: TraceProvider;
  providerEventIndex: number;
  toolCallId?: string;
  tool: string;
  classifications: ToolClassification[];
  command?: string;
  input?: unknown;
  outputBytes: number;
  isError: boolean;
  exitCode?: number | null;
  mentionedBrainPaths: string[];
  retrievalCandidates: string[];
  openedMarkdownPaths: string[];
  indexScaffoldingPaths: string[];
  skill?: string;
};

export type NormalizedTrace = {
  provider: TraceProvider;
  eventTypes: string[];
  toolEvents: NormalizedToolEvent[];
  rankedPaths: string[];
  openedMarkdownPaths: string[];
  openedConceptPaths: string[];
  indexScaffoldingPaths: string[];
  skillCalls: string[];
  unclassifiedBrainShellCommands: string[];
  totalToolOutputBytes: number;
  retrievalOutputBytes: number;
  readOutputBytes: number;
  finalResponse?: unknown;
  usage?: unknown;
};

export type TraceNormalizationOptions = {
  cwd?: string;
  brainRoots?: readonly string[];
};

type PendingClaudeCall = {
  eventIndex: number;
  toolCallId?: string;
  tool: string;
  input?: unknown;
};

export type ToolEventInput = {
  provider: TraceProvider;
  providerEventIndex: number;
  sequence: number;
  toolCallId?: string;
  tool: string;
  input?: unknown;
  command?: string;
  output?: unknown;
  isError?: boolean;
  exitCode?: number | null;
};

const SENSITIVE_KEY = /(secret|token|password|passwd|api[_-]?key|authorization|credential|cookie)/i;
const MARKDOWN_PATH = /(^|[\s"'`(=:\[{,])((?:~?\/)?[A-Za-z0-9._\/-]*[A-Za-z0-9_-]\.md)(?=$|[\s"'`),:\]}])/gm;
const SHELL_TOOL_NAMES = new Set(["bash", "shell", "command_execution"]);
const OPEN_COMMAND = /(?:^|\s)(?:cat|sed|head|tail|nl|less|more|awk)(?:\s|$)/;
const GIT_SHOW_COMMAND = /(?:^|\s)git\s+(?:-[A-Za-z]\s+\S+\s+)*show(?:\s|$)/;
const RETRIEVAL_COMMAND = /(?:^|\s)(?:rg|grep|find|fd|ls)(?:\s|$)|(?:^|\s)git\s+grep(?:\s|$)|(?:^|\s)codemap\s+(?:search|context)(?:\s|$)/;
const BENIGN_COMMAND = /^(?:cd(?:\s|$)|pwd|true|false|:|echo(?:\s|$)|printf(?:\s|$)|sort(?:\s|$)|uniq(?:\s|$)|wc(?:\s|$)|command\s+-v(?:\s|$)|which(?:\s|$)|git\s+(?:status|rev-parse|log|branch|worktree\s+list)(?:\s|$)|readlink(?:\s|$)|test(?:\s|$)|\[(?:\s|$))/;

function unique(values: string[]): string[] {
  return [...new Set(values)];
}

function asRecord(value: unknown): Record<string, unknown> | undefined {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown>
    : undefined;
}

function asString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

function stripSymmetricQuotes(value: string): string {
  if (value.length < 2) return value;
  const first = value[0];
  const last = value.at(-1);
  return first === last && (first === "'" || first === '"' || first === "`")
    ? value.slice(1, -1)
    : value;
}

function rootRelative(path: string, roots: readonly string[]): string | null {
  for (const root of roots) {
    if (path === root) return "";
    if (path.startsWith(`${root}/`)) return path.slice(root.length + 1);
  }
  return null;
}

function normalizedCwdRelative(cwd: string, roots: readonly string[]): string | null {
  const normalized = posix.normalize(cwd);
  return rootRelative(normalized, roots);
}

export function normalizeBrainPath(
  candidate: string,
  options: TraceNormalizationOptions = {},
): string | null {
  const roots = options.brainRoots ?? BRAIN_ROOTS;
  const cwd = options.cwd ?? BRAIN_ROOTS[1];
  let value = stripSymmetricQuotes(candidate.trim());
  if (!value || value.includes("\0") || value.includes("\\")) return null;
  if (value === "~/.agents/brain") value = BRAIN_ROOTS[0];
  else if (value.startsWith("~/.agents/brain/")) value = `${BRAIN_ROOTS[0]}/${value.slice("~/.agents/brain/".length)}`;
  else if (value.startsWith("~")) return null;

  const rawSegments = value.split("/");
  if (rawSegments.includes("..")) return null;

  let relative: string | null;
  if (value.startsWith("/")) {
    relative = rootRelative(posix.normalize(value), roots);
  } else {
    const cwdRelative = normalizedCwdRelative(cwd, roots);
    if (cwdRelative === null) return null;
    relative = posix.normalize(posix.join(cwdRelative, value));
  }
  if (relative === null || !relative || relative === "." || posix.isAbsolute(relative)) return null;
  if (relative.split("/").some((segment) => segment === ".." || segment === "")) return null;
  return relative;
}

export function extractBrainMarkdownPaths(
  text: string,
  options: TraceNormalizationOptions = {},
): string[] {
  const paths: string[] = [];
  MARKDOWN_PATH.lastIndex = 0;
  for (const match of text.matchAll(MARKDOWN_PATH)) {
    const normalized = normalizeBrainPath(match[2], options);
    if (normalized?.endsWith(".md")) paths.push(normalized);
  }
  return unique(paths);
}

export function isIndexScaffolding(path: string): boolean {
  return path === "index.md" || path.endsWith("/index.md");
}

export function rankPathsByFirstAppearance(events: readonly NormalizedToolEvent[]): string[] {
  return unique(events.flatMap((event) => event.retrievalCandidates));
}

export function openedPathsByFirstAppearance(events: readonly NormalizedToolEvent[]): string[] {
  return unique(events.flatMap((event) => event.openedMarkdownPaths));
}

export function irrelevantOpenedPaths(openedPaths: readonly string[], expectedPaths: readonly string[]): string[] {
  const expected = new Set(expectedPaths);
  return openedPaths.filter((path) => !isIndexScaffolding(path) && !expected.has(path));
}

export function sumOpenedBrainBytes(openedPaths: readonly string[], bytesByPath: Readonly<Record<string, number>>): number {
  return unique([...openedPaths]).reduce((sum, path) => {
    const bytes = bytesByPath[path];
    if (!Number.isSafeInteger(bytes) || bytes < 0) throw new Error(`Missing or invalid byte count for opened Brain path: ${path}`);
    return sum + bytes;
  }, 0);
}

export function redactTraceValue(value: unknown): unknown {
  if (value === null || value === undefined) return value;
  if (typeof value === "string") {
    return value
      .replace(/\bsk-[A-Za-z0-9_-]{8,}\b/g, "[REDACTED]")
      .replace(/(bearer\s+)[A-Za-z0-9._~+\/-]+=*/gi, "$1[REDACTED]")
      .replace(/\b([A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|PASSWD|API[_-]?KEY|AUTHORIZATION|CREDENTIAL|COOKIE)[A-Z0-9_]*)=("[^"]*"|'[^']*'|\S+)/gi, "$1=[REDACTED]")
      .replace(/(--(?:password|token|api-key|secret)(?:=|\s+))("[^"]*"|'[^']*'|\S+)/gi, "$1[REDACTED]");
  }
  if (Array.isArray(value)) return value.map(redactTraceValue);
  if (typeof value === "object") {
    return Object.fromEntries(Object.entries(value as Record<string, unknown>).map(([key, item]) => [
      key,
      SENSITIVE_KEY.test(key) ? "[REDACTED]" : redactTraceValue(item),
    ]));
  }
  return value;
}

function outputText(value: unknown): string {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) {
    return value.map((item) => {
      if (typeof item === "string") return item;
      const record = asRecord(item);
      return asString(record?.text) ?? asString(record?.content) ?? JSON.stringify(item);
    }).join("\n");
  }
  return value === undefined || value === null ? "" : JSON.stringify(value);
}

function outputByteLength(value: unknown): number {
  if (typeof value === "string") return Buffer.byteLength(value);
  if (Array.isArray(value)) {
    return value.reduce((sum, item) => {
      if (typeof item === "string") return sum + Buffer.byteLength(item);
      const record = asRecord(item);
      const text = asString(record?.text) ?? asString(record?.content);
      return sum + Buffer.byteLength(text ?? JSON.stringify(item));
    }, 0);
  }
  return value === undefined || value === null ? 0 : Buffer.byteLength(JSON.stringify(value));
}

function commandFromInput(input: unknown): string | undefined {
  const record = asRecord(input);
  return asString(record?.command) ?? asString(record?.cmd);
}

function directReadPaths(tool: string, input: unknown, options: TraceNormalizationOptions): string[] {
  if (tool.toLowerCase() !== "read") return [];
  const record = asRecord(input);
  const path = asString(record?.file_path) ?? asString(record?.path);
  if (!path) return [];
  const normalized = normalizeBrainPath(path, options);
  return normalized?.endsWith(".md") ? [normalized] : [];
}

function skillFromCall(tool: string, input: unknown, command?: string): string | undefined {
  if (tool.toLowerCase() === "skill") return asString(asRecord(input)?.skill);
  const text = command ?? "";
  const match = text.match(/(?:^|\/)skills\/([^/\s"']+)\/SKILL\.md\b/);
  return match?.[1];
}

function unwrapShell(command: string): string {
  const match = command.trim().match(/^(?:\/bin\/)?(?:ba|z|da)?sh\s+-lc\s+(["'])([\s\S]*)\1$/);
  if (!match) return command;
  return match[1] === '"' ? match[2].replace(/\\"/g, '"') : match[2];
}

function splitShellSegments(command: string): string[] {
  const value = unwrapShell(command);
  const segments: string[] = [];
  let current = "";
  let quote = "";
  let escaped = false;
  for (let index = 0; index < value.length; index += 1) {
    const character = value[index];
    if (escaped) {
      current += character;
      escaped = false;
      continue;
    }
    if (character === "\\" && quote !== "'") {
      current += character;
      escaped = true;
      continue;
    }
    if (quote) {
      current += character;
      if (character === quote) quote = "";
      continue;
    }
    if (character === "'" || character === '"' || character === "`") {
      quote = character;
      current += character;
      continue;
    }
    const pair = value.slice(index, index + 2);
    if (character === "\n" || character === ";" || character === "|" || pair === "&&" || pair === "||") {
      if (current.trim()) segments.push(current.trim());
      current = "";
      if (pair === "&&" || pair === "||") index += 1;
      continue;
    }
    current += character;
  }
  if (current.trim()) segments.push(current.trim());
  return segments;
}

function shellCommandBody(segment: string): { body: string; structuralOnly: boolean } {
  let body = segment.trim();
  if (/^for\b/.test(body)) return { body, structuralOnly: true };
  if (/^(?:fi|done)$/.test(body)) return { body, structuralOnly: true };
  body = body.replace(/^(?:(?:then|do|else|elif|if|while|until)\b\s*)+/, "");
  return { body, structuralOnly: body.length === 0 };
}

function classifyShell(command: string, options: TraceNormalizationOptions) {
  const openedPaths: string[] = [];
  const mentionedPaths: string[] = [];
  const unclassifiedSegments: string[] = [];
  let retrieval = false;
  let open = false;
  const roots = options.brainRoots ?? BRAIN_ROOTS;
  const cwd = options.cwd ?? BRAIN_ROOTS[1];
  const runsInsideBrain = normalizedCwdRelative(cwd, roots) !== null;

  for (const segment of splitShellSegments(command)) {
    const segmentPaths = extractBrainMarkdownPaths(segment, options);
    mentionedPaths.push(...segmentPaths);
    const { body, structuralOnly } = shellCommandBody(segment);
    const isRetrieval = RETRIEVAL_COMMAND.test(body);
    const isOpen = OPEN_COMMAND.test(body) || GIT_SHOW_COMMAND.test(body);
    const hasExplicitOpenOperand = segmentPaths.length > 0 || /(?:^|\s)(?:cat|sed|head|tail|nl|less|more|awk)\b[\s\S]*(?:\/|~\/)[A-Za-z0-9._\/-]+/.test(body);
    retrieval ||= isRetrieval;
    open ||= isOpen && hasExplicitOpenOperand;
    if (isOpen) openedPaths.push(...segmentPaths);
    if (!structuralOnly && !isRetrieval && !isOpen && !BENIGN_COMMAND.test(body) && (runsInsideBrain || segmentPaths.length > 0)) {
      unclassifiedSegments.push(segment);
    }
  }
  return {
    retrieval,
    open,
    openedPaths: unique(openedPaths),
    mentionedPaths: unique(mentionedPaths),
    unclassifiedSegments,
  };
}

export function normalizeToolEvent(
  event: ToolEventInput,
  options: TraceNormalizationOptions = {},
): NormalizedToolEvent {
  const toolLower = event.tool.toLowerCase();
  const command = event.command ?? commandFromInput(event.input);
  const shell = command && SHELL_TOOL_NAMES.has(toolLower)
    ? classifyShell(command, options)
    : undefined;
  const directOpened = directReadPaths(event.tool, event.input, options);
  const output = outputText(event.output);
  const resultPaths = extractBrainMarkdownPaths(output, options);
  const retrievalTool = toolLower === "grep" || toolLower === "glob" || toolLower.startsWith("codemap_");
  const openTool = toolLower === "read";
  const skill = skillFromCall(event.tool, event.input, command);
  const structuredOutput = toolLower === "structuredoutput" || toolLower === "structured_output";
  const retrievalCandidates = retrievalTool || shell?.retrieval
    ? resultPaths
    : [];
  const openedMarkdownPaths = unique([...directOpened, ...(shell?.openedPaths ?? [])]);
  const mentionedBrainPaths = unique([
    ...extractBrainMarkdownPaths(JSON.stringify(event.input ?? null), options),
    ...(shell?.mentionedPaths ?? []),
    ...resultPaths,
  ]);
  const classifications: ToolClassification[] = [];
  if (retrievalTool || shell?.retrieval) classifications.push("retrieval");
  if (openTool || shell?.open) classifications.push("open");
  if (skill) classifications.push("skill");
  if (structuredOutput) classifications.push("structured-output");
  if ((shell?.unclassifiedSegments.length ?? 0) > 0) classifications.push("unclassified-brain-shell");
  if (classifications.length === 0) classifications.push("other");
  const indexScaffoldingPaths = unique([...retrievalCandidates, ...openedMarkdownPaths].filter(isIndexScaffolding));

  return {
    sequence: event.sequence,
    provider: event.provider,
    providerEventIndex: event.providerEventIndex,
    toolCallId: event.toolCallId,
    tool: event.tool,
    classifications,
    command: command ? redactTraceValue(command) as string : undefined,
    input: redactTraceValue(event.input),
    outputBytes: outputByteLength(event.output),
    isError: event.isError === true,
    exitCode: event.exitCode,
    mentionedBrainPaths,
    retrievalCandidates,
    openedMarkdownPaths,
    indexScaffoldingPaths,
    skill,
  };
}

function summarizeTrace(
  provider: TraceProvider,
  eventTypes: string[],
  toolEvents: NormalizedToolEvent[],
  finalResponse?: unknown,
  usage?: unknown,
): NormalizedTrace {
  const rankedPaths = rankPathsByFirstAppearance(toolEvents);
  const openedMarkdownPaths = openedPathsByFirstAppearance(toolEvents);
  const indexScaffoldingPaths = unique([
    ...rankedPaths.filter(isIndexScaffolding),
    ...openedMarkdownPaths.filter(isIndexScaffolding),
  ]);
  return {
    provider,
    eventTypes,
    toolEvents,
    rankedPaths,
    openedMarkdownPaths,
    openedConceptPaths: openedMarkdownPaths.filter((path) => !isIndexScaffolding(path)),
    indexScaffoldingPaths,
    skillCalls: unique(toolEvents.flatMap((event) => event.skill ? [event.skill] : [])),
    unclassifiedBrainShellCommands: toolEvents
      .filter((event) => event.classifications.includes("unclassified-brain-shell"))
      .flatMap((event) => event.command ? [event.command] : []),
    totalToolOutputBytes: toolEvents.reduce((sum, event) => sum + event.outputBytes, 0),
    retrievalOutputBytes: toolEvents
      .filter((event) => event.classifications.includes("retrieval"))
      .reduce((sum, event) => sum + event.outputBytes, 0),
    readOutputBytes: toolEvents
      .filter((event) => event.classifications.includes("open"))
      .reduce((sum, event) => sum + event.outputBytes, 0),
    finalResponse,
    usage,
  };
}

export function parseJsonLines(jsonl: string): Record<string, unknown>[] {
  return jsonl.split("\n").flatMap((line, index) => {
    if (!line.trim()) return [];
    try {
      const parsed = JSON.parse(line) as unknown;
      const record = asRecord(parsed);
      if (!record) throw new Error("event is not an object");
      return [record];
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      throw new Error(`Invalid JSON event at line ${index + 1}: ${message}`);
    }
  });
}

export function normalizeCodexJsonl(
  jsonl: string,
  options: TraceNormalizationOptions = {},
): NormalizedTrace {
  const events = parseJsonLines(jsonl);
  const toolEvents: NormalizedToolEvent[] = [];
  let finalResponse: unknown;
  let usage: unknown;

  for (const [eventIndex, event] of events.entries()) {
    const type = asString(event.type) ?? "unknown";
    if (type === "turn.completed") usage = event.usage;
    if (type !== "item.completed") continue;
    const item = asRecord(event.item);
    if (!item) continue;
    const itemType = asString(item.type) ?? "unknown";
    if (itemType === "agent_message") {
      finalResponse = item.text;
      continue;
    }
    const command = asString(item.command);
    const isTool = command !== undefined
      || ["mcp_tool_call", "file_change", "web_search", "command_execution"].includes(itemType);
    if (!isTool) continue;
    toolEvents.push(normalizeToolEvent({
      provider: "codex",
      providerEventIndex: eventIndex,
      sequence: toolEvents.length + 1,
      toolCallId: asString(item.id),
      tool: itemType,
      input: item.arguments ?? item.input,
      command,
      output: item.aggregated_output ?? item.output ?? item.result,
      isError: item.status === "failed" || item.is_error === true,
      exitCode: typeof item.exit_code === "number" ? item.exit_code : undefined,
    }, options));
  }
  return summarizeTrace("codex", events.map((event) => asString(event.type) ?? "unknown"), toolEvents, finalResponse, usage);
}

function claudeContentBlocks(event: Record<string, unknown>): Record<string, unknown>[] {
  const message = asRecord(event.message);
  return Array.isArray(message?.content)
    ? message.content.map(asRecord).filter((block): block is Record<string, unknown> => block !== undefined)
    : [];
}

export function normalizeClaudeStreamJsonl(
  jsonl: string,
  options: TraceNormalizationOptions = {},
): NormalizedTrace {
  const events = parseJsonLines(jsonl);
  const pending = new Map<string, PendingClaudeCall>();
  const completed = new Map<string, { output?: unknown; isError?: boolean }>();
  const calls: PendingClaudeCall[] = [];
  let finalResponse: unknown;
  let usage: unknown;

  for (const [eventIndex, event] of events.entries()) {
    const type = asString(event.type) ?? "unknown";
    if (type === "assistant") {
      for (const block of claudeContentBlocks(event)) {
        if (block.type !== "tool_use") continue;
        const call: PendingClaudeCall = {
          eventIndex,
          toolCallId: asString(block.id),
          tool: asString(block.name) ?? "unknown",
          input: block.input,
        };
        calls.push(call);
        if (call.toolCallId) pending.set(call.toolCallId, call);
      }
    } else if (type === "user") {
      for (const block of claudeContentBlocks(event)) {
        if (block.type !== "tool_result") continue;
        const id = asString(block.tool_use_id);
        if (id && pending.has(id)) completed.set(id, { output: block.content, isError: block.is_error === true });
      }
    } else if (type === "result") {
      finalResponse = event.structured_output ?? event.result;
      usage = event.usage;
    }
  }

  const toolEvents = calls.map((call, index) => {
    const result = call.toolCallId ? completed.get(call.toolCallId) : undefined;
    return normalizeToolEvent({
      provider: "claude",
      providerEventIndex: call.eventIndex,
      sequence: index + 1,
      toolCallId: call.toolCallId,
      tool: call.tool,
      input: call.input,
      command: commandFromInput(call.input),
      output: result?.output,
      isError: result?.isError,
    }, options);
  });
  return summarizeTrace("claude", events.map((event) => asString(event.type) ?? "unknown"), toolEvents, finalResponse, usage);
}

export const normalizeCodexTrace = normalizeCodexJsonl;
export const normalizeClaudeTrace = normalizeClaudeStreamJsonl;
