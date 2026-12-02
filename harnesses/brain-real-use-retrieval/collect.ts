// Proposes real-use Brain retrieval cases from local transcripts and appends human-accepted ones
// to programs/brain-real-use-retrieval/cases.json. Detection signal: a Brain concept file was
// opened (Read, or cat/sed/head/tail in a shell) in the turn of a user message or the turn after,
// or the using-brain skill was invoked. Every candidate goes to candidates.jsonl first; only
// `--accept <ids>` writes cases.json, and nothing here ever freezes the program.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import path from "node:path";
import {
  extractBrainMarkdownPaths,
  isIndexScaffolding,
  normalizeBrainPath,
  normalizeToolEvent,
  type NormalizedToolEvent,
} from "../brain-agentic-baseline/trace.ts";
import { SESSION_READERS, type Harness, type PatchWrite, type SessionEvent, type ToolEvent, type UserEvent } from "./transcripts.ts";

export type CorpusGit = { head: string; dirty: boolean | null } | null;

export type Candidate = {
  candidateId: string;
  status: "pending" | "accepted" | "rejected";
  harness: Harness;
  /** Working directory of the session; review aid only, dropped on accept. */
  cwd?: string;
  observedAt: string;
  question: string;
  corpusGit: CorpusGit;
  expectedPaths: string[];
  openedConceptPaths: string[];
  retrievalRoute: string;
  brainContextBytes: number;
  missClass: null;
  explicitUserFeedback: "none" | "accepted-next-step";
  notes?: string;
  slug?: string;
};

export type CaseRecord = {
  id: string;
  observedAt: string;
  question: string;
  corpusGit: CorpusGit;
  expectedPaths: string[];
  openedConceptPaths: string[];
  retrievalRoute: string;
  brainContextBytes: number;
  irrelevantOpenedPaths?: string[];
  missClass: string | null;
  explicitUserFeedback: string;
  notes?: string;
};

export type CasesFile = {
  program: string;
  version: number;
  status: string;
  targetCases: number;
  cases: CaseRecord[];
};

export type SkipReason =
  | "no-brain-signal"
  | "long-turn"
  | "short-turn"
  | "creates-knowledge"
  | "before-since"
  | "duplicate-case"
  | "duplicate-candidate"
  | "follow-up";

export type TurnAnalysis = {
  user: UserEvent;
  opens: { paths: string[]; bytes: number; mixed: boolean }[];
  retrievals: number;
  skill: boolean;
  writes: string[];
  /** Concept files newly created in the turn: the strongest new-knowledge signal. */
  addedConcepts: string[];
  firstWriteBeforeConceptRead: boolean;
  steps: string[];
};

const ROOT_NON_CONCEPT = /^(?:AGENTS|CLAUDE|README)\.md$/;

export function isConceptPath(relative: string): boolean {
  return relative.endsWith(".md") && !isIndexScaffolding(relative) && !ROOT_NON_CONCEPT.test(relative);
}

const BRAIN_ROOT_MENTION = /(?:\/home\/[^/\s]+\/(?:dev\/brain|\.agents\/brain)|~\/\.agents\/brain)\b/;
const WRITE_TOOLS = new Set(["write", "edit", "multiedit", "notebookedit", "apply_patch"]);
const SHELL_WRITE = /(?:^|\s)(?:tee|mv|cp|touch|apply_patch)(?:\s|$)|>>?\s*(?:\/|~\/)/;
// A question that mainly asks for new knowledge to be recorded. Word-boundary German/English
// stems; a hit skips the turn as "creates-knowledge".
const CREATE_MARKERS = /(?<![\wäöü])(?:schreib\w*|notier\w*|speicher\w*|merk dir|halt(?:e)? (?:das |es )?fest|fest(?:zu)?halt\w*|ableg\w*|dokumentier\w*|trag(?:e|s)? (?:das |es )?(?:ins|in den|in die|im) brain|ins brain|in den brain|record (?:this|that|it)|write (?:this|that|it) (?:down|into|to)|add (?:this|that|it) to the brain|save (?:this|that|it))(?![\wäöü])/i;
const ACCEPT_MARKERS = /^(?:ja|jo|jap|jep|yes|yep|ok|okay|klar|gerne|gern|sicher|passt|gut|super|perfekt|genau|stimmt|mach|mach das|mach so|weiter|go|danke|merci|thanks|👍|✅)(?:[\s,.!:-]|$)/i;
const MAX_QUESTION_CHARS = 1500;
const MIN_QUESTION_CHARS = 8;

function unique(values: string[]): string[] {
  return [...new Set(values)];
}

function asRecord(value: unknown): Record<string, unknown> | undefined {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown>
    : undefined;
}

export function normalizeQuestion(text: string): string {
  return text.toLowerCase().split(/\s+/).join(" ").trim();
}

export function candidateId(harness: Harness, observedAt: string, question: string): string {
  return createHash("sha256").update(`${harness}\n${observedAt}\n${normalizeQuestion(question)}`).digest("hex").slice(0, 12);
}

// ------------------------------------------------------------------------------ turns ----
export function groupTurns(events: SessionEvent[]): { user: UserEvent; tools: ToolEvent[] }[] {
  const turns: { user: UserEvent; tools: ToolEvent[] }[] = [];
  for (const event of events) {
    if (event.kind === "user") turns.push({ user: event, tools: [] });
    else if (turns.length > 0) turns.at(-1)!.tools.push(event);
  }
  return turns;
}

type BrainWrite = { path: string; kind: "add" | "update" | "unknown" };

function brainWritePaths(event: ToolEvent, normalized: NormalizedToolEvent, cwd: string): BrainWrite[] {
  const tool = event.tool.toLowerCase();
  const options = { cwd };
  const record = asRecord(event.input);
  if (Array.isArray(record?.writes)) {
    return (record.writes as PatchWrite[]).flatMap((write) => {
      const relative = normalizeBrainPath(write.path, options);
      return relative && write.kind !== "delete" ? [{ path: relative, kind: write.kind }] : [];
    });
  }
  if (WRITE_TOOLS.has(tool)) {
    const filePath = typeof record?.file_path === "string" ? record.file_path : undefined;
    if (filePath) {
      const relative = normalizeBrainPath(filePath, options);
      return relative ? [{ path: relative, kind: tool === "write" ? "add" : "update" }] : [];
    }
    return extractBrainMarkdownPaths(JSON.stringify(event.input ?? ""), options).map((path) => ({ path, kind: "unknown" as const }));
  }
  const command = normalized.command ?? "";
  if (command && SHELL_WRITE.test(command)) return extractBrainMarkdownPaths(command, options).map((path) => ({ path, kind: "unknown" as const }));
  return [];
}

function targetsBrain(event: ToolEvent, normalized: NormalizedToolEvent): boolean {
  if (normalized.retrievalCandidates.length > 0) return true;
  const text = `${normalized.command ?? ""} ${JSON.stringify(event.input ?? "")}`;
  if (BRAIN_ROOT_MENTION.test(text)) return true;
  return event.cwd !== undefined && normalizeBrainPath(`${event.cwd}/x.md`, {}) !== null;
}

// `cd /abs && sed -n ... rel.md` resolves rel.md against /abs, not the session cwd.
export function effectiveCwd(command: string | undefined, cwd: string | undefined): string {
  const match = command?.match(/^\s*cd\s+(["']?)((?:\/|~\/)[^\s"']+)\1\s*(?:&&|;)/);
  if (!match) return cwd ?? "/";
  const target = match[2];
  return target.startsWith("~/") ? path.join(homedir(), target.slice(2)) : target;
}

export function analyzeTurn(user: UserEvent, tools: ToolEvent[]): TurnAnalysis {
  const analysis: TurnAnalysis = {
    user,
    opens: [],
    retrievals: 0,
    skill: false,
    writes: [],
    addedConcepts: [],
    firstWriteBeforeConceptRead: false,
    steps: [],
  };
  let conceptRead = false;
  const step = (name: string) => {
    if (!analysis.steps.includes(name)) analysis.steps.push(name);
  };
  tools.forEach((event, index) => {
    const rawCommand = event.command ?? (typeof asRecord(event.input)?.command === "string" ? String(asRecord(event.input)?.command) : undefined);
    const cwd = effectiveCwd(rawCommand, event.cwd);
    const normalized = normalizeToolEvent({
      provider: "claude",
      providerEventIndex: index,
      sequence: index,
      tool: event.tool,
      input: event.input,
      command: event.command,
      output: event.output,
    }, { cwd });
    if (normalized.skill === "using-brain") {
      analysis.skill = true;
      step("skill");
    }
    const writes = brainWritePaths(event, normalized, cwd);
    if (writes.length > 0) {
      analysis.writes.push(...writes.map((write) => write.path));
      analysis.addedConcepts.push(...writes.filter((write) => write.kind === "add" && isConceptPath(write.path)).map((write) => write.path));
      if (!conceptRead) analysis.firstWriteBeforeConceptRead = true;
    }
    const isOpen = normalized.classifications.includes("open");
    const isRetrieval = normalized.classifications.includes("retrieval");
    if (isRetrieval && targetsBrain(event, normalized)) {
      analysis.retrievals += 1;
      step("rg-inventory");
    }
    const opened = normalized.openedMarkdownPaths.filter((candidate) => !/^\.work\//.test(candidate));
    if (isOpen && opened.length > 0) {
      const bytes = event.fileContentBytes ?? Buffer.byteLength(event.output);
      analysis.opens.push({ paths: opened, bytes, mixed: event.sharedOutput === true || isRetrieval || (normalized.command ?? "").split(/&&|\|\||;|\n/).length > 1 });
      if (opened.every(isIndexScaffolding)) step("index-walk");
      else {
        conceptRead = true;
        step("known-concept");
      }
    }
  });
  analysis.writes = unique(analysis.writes);
  analysis.addedConcepts = unique(analysis.addedConcepts);
  return analysis;
}

function hasBrainSignal(analysis: TurnAnalysis): boolean {
  return analysis.skill || analysis.opens.some((open) => open.paths.some((p) => !isIndexScaffolding(p)));
}

export function isAcceptance(text: string): boolean {
  return text.length <= 80 && ACCEPT_MARKERS.test(text.trim());
}

// A short go-ahead ("ja dann go", "sorry - go on") is not a question; the reads it triggers
// answer the previous user turn.
export function isFollowUp(text: string): boolean {
  const trimmed = text.trim();
  return isAcceptance(trimmed) || (trimmed.length <= 25 && !trimmed.includes("?"));
}

export function createsKnowledge(question: string): boolean {
  // Markers only. Write order proved unreliable: an agent finishing earlier work before it reads
  // looks like write-before-read, and real-003 read six concepts and then stored a new method.
  // Writes and created concepts are listed in notes for the reviewer instead.
  return CREATE_MARKERS.test(question);
}

// Case observedAt values were logged by hand from the same transcripts and can differ from the
// record timestamp by milliseconds, so a case within two seconds counts as the same observation.
export function isDuplicateCase(observedAt: string, question: string, options: Pick<BuildOptions, "existingObservedAt" | "existingQuestions">): boolean {
  if (options.existingQuestions.has(normalizeQuestion(question))) return true;
  const at = Date.parse(observedAt);
  for (const existing of options.existingObservedAt) {
    if (Math.abs(Date.parse(existing) - at) <= 2000) return true;
  }
  return false;
}

export function routeLabel(window: TurnAnalysis[]): string {
  const steps: string[] = [];
  for (const turn of window) for (const name of turn.steps) if (!steps.includes(name)) steps.push(name);
  return steps.length > 0 ? steps.join("-then-") : "none";
}

// ------------------------------------------------------------------------------ git ----
export function corpusGitAt(brainRepo: string, observedAt: string): CorpusGit {
  try {
    const head = execFileSync("git", ["-C", brainRepo, "log", "-1", "--format=%h", `--until=${observedAt}`], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    return head ? { head, dirty: null } : null;
  } catch {
    return null;
  }
}

// -------------------------------------------------------------------------- candidates ----
export type BuildOptions = {
  harness: Harness;
  since?: string;
  existingObservedAt: Set<string>;
  existingQuestions: Set<string>;
  existingCandidateIds: Set<string>;
  corpusGit?: (observedAt: string) => CorpusGit;
};

export type BuildResult = {
  candidates: Candidate[];
  skipped: Record<SkipReason, number>;
  /** Turns with a Brain signal that a heuristic dropped; shown with --verbose so the reviewer can veto the heuristic. */
  droppedWithSignal: { reason: SkipReason; observedAt: string; question: string }[];
};

export function buildCandidates(events: SessionEvent[], options: BuildOptions): BuildResult {
  const turns = groupTurns(events).map((turn) => analyzeTurn(turn.user, turn.tools));
  const skipped: Record<SkipReason, number> = {
    "no-brain-signal": 0,
    "long-turn": 0,
    "short-turn": 0,
    "creates-knowledge": 0,
    "before-since": 0,
    "duplicate-case": 0,
    "duplicate-candidate": 0,
    "follow-up": 0,
  };
  const candidates: Candidate[] = [];
  const droppedWithSignal: BuildResult["droppedWithSignal"] = [];
  let current: TurnAnalysis | undefined;
  const skip = (reason: SkipReason) => {
    skipped[reason] += 1;
    if (current && (reason === "creates-knowledge" || reason === "long-turn")) {
      droppedWithSignal.push({ reason, observedAt: current.user.at, question: current.user.text.slice(0, 160) });
    }
  };
  turns.forEach((turn, index) => {
    current = turn;
    const next = turns[index + 1];
    const question = turn.user.text;
    if (index > 0 && isFollowUp(question)) return skip("follow-up");
    // The turn after counts when it is a follow-up or has no signal of its own; otherwise its
    // reads belong to it.
    const window = next && (isFollowUp(next.user.text) || !hasBrainSignal(next)) ? [turn, next] : [turn];
    if (!window.some(hasBrainSignal)) return skip("no-brain-signal");
    if (question.length > MAX_QUESTION_CHARS) return skip("long-turn");
    if (question.length < MIN_QUESTION_CHARS) return skip("short-turn");
    if (options.since && turn.user.at.slice(0, 10) < options.since) return skip("before-since");
    if (isDuplicateCase(turn.user.at, question, options)) return skip("duplicate-case");
    if (createsKnowledge(question)) return skip("creates-knowledge");
    const id = candidateId(options.harness, turn.user.at, question);
    if (options.existingCandidateIds.has(id)) return skip("duplicate-candidate");

    const conceptPaths: string[] = [];
    const indexPaths: string[] = [];
    let conceptBytes = 0;
    let indexBytes = 0;
    let mixed = false;
    for (const open of window.flatMap((t) => t.opens)) {
      const concepts = open.paths.filter((p) => !isIndexScaffolding(p));
      if (concepts.length > 0) {
        conceptPaths.push(...concepts);
        conceptBytes += open.bytes;
      } else {
        indexBytes += open.bytes;
      }
      indexPaths.push(...open.paths.filter(isIndexScaffolding));
      mixed ||= open.mixed && concepts.length > 0;
    }
    const notes: string[] = [];
    if (indexPaths.length > 0) notes.push(`Index files opened, not counted in brainContextBytes: ${unique(indexPaths).join(", ")} (${indexBytes} bytes).`);
    if (mixed) notes.push("At least one shell open shared its output with other commands; brainContextBytes counts that whole output.");
    if (window.length === 2 && window[1].opens.length > 0) notes.push("Includes reads from the following turn.");
    if (window.some((t) => t.writes.length > 0)) notes.push(`Brain files written in the window: ${unique(window.flatMap((t) => t.writes)).join(", ")}.`);
    const added = unique(window.flatMap((t) => t.addedConcepts));
    if (added.length > 0) notes.push(`Concept files created in the window (check whether the question asked for them): ${added.join(", ")}.`);
    notes.push("corpusGit.head reconstructed from git log --until observedAt; dirty state not recoverable.");
    candidates.push({
      candidateId: id,
      status: "pending",
      harness: options.harness,
      cwd: turn.user.cwd,
      observedAt: turn.user.at,
      question,
      corpusGit: options.corpusGit ? options.corpusGit(turn.user.at) : null,
      expectedPaths: [],
      openedConceptPaths: unique(conceptPaths),
      retrievalRoute: routeLabel(window),
      brainContextBytes: conceptBytes,
      missClass: null,
      explicitUserFeedback: next && isAcceptance(next.user.text) ? "accepted-next-step" : "none",
      notes: notes.join(" "),
    });
    options.existingCandidateIds.add(id);
  });
  return { candidates, skipped, droppedWithSignal };
}

// ------------------------------------------------------------------------------ files ----
export function readCases(casesPath: string): CasesFile {
  return JSON.parse(readFileSync(casesPath, "utf8")) as CasesFile;
}

export function readCandidates(candidatesPath: string): Candidate[] {
  if (!existsSync(candidatesPath)) return [];
  return readFileSync(candidatesPath, "utf8")
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => JSON.parse(line) as Candidate);
}

export function writeCandidates(candidatesPath: string, candidates: Candidate[]): void {
  writeFileSync(candidatesPath, candidates.map((candidate) => JSON.stringify(candidate)).join("\n") + (candidates.length ? "\n" : ""));
}

export function slugFromQuestion(question: string): string {
  const folded = question.toLowerCase()
    .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss")
    .replace(/[^a-z0-9\s-]/g, " ");
  const words = folded.split(/\s+/).filter((word) => word.length >= 3).slice(0, 4);
  return (words.join("-") || "question").slice(0, 40).replace(/-+$/, "");
}

export function nextCaseNumber(cases: CaseRecord[]): number {
  const numbers = cases.map((record) => Number(/^real-(\d+)-/.exec(record.id)?.[1] ?? 0));
  return Math.max(0, ...numbers) + 1;
}

export function toCaseRecord(candidate: Candidate, number: number): CaseRecord {
  if (candidate.expectedPaths.length === 0) throw new Error(`Candidate ${candidate.candidateId} has no expectedPaths; fill them in candidates.jsonl before accepting.`);
  const expected = new Set(candidate.expectedPaths);
  const irrelevant = candidate.openedConceptPaths.filter((p) => !isIndexScaffolding(p) && !expected.has(p));
  const record: CaseRecord = {
    id: `real-${String(number).padStart(3, "0")}-${candidate.slug ?? slugFromQuestion(candidate.question)}`,
    observedAt: candidate.observedAt,
    question: candidate.question,
    corpusGit: candidate.corpusGit,
    expectedPaths: candidate.expectedPaths,
    openedConceptPaths: candidate.openedConceptPaths,
    retrievalRoute: candidate.retrievalRoute,
    brainContextBytes: candidate.brainContextBytes,
    ...(irrelevant.length > 0 ? { irrelevantOpenedPaths: irrelevant } : {}),
    missClass: candidate.missClass,
    explicitUserFeedback: candidate.explicitUserFeedback,
    ...(candidate.notes ? { notes: candidate.notes } : {}),
  };
  return record;
}

export function rejectCandidates(ids: string[], reason: string, candidatesPath: string): string[] {
  const candidates = readCandidates(candidatesPath);
  const byId = new Map(candidates.map((candidate) => [candidate.candidateId, candidate]));
  for (const id of ids) {
    const candidate = byId.get(id);
    if (!candidate) throw new Error(`Unknown candidate id ${id}`);
    if (candidate.status !== "pending") throw new Error(`Candidate ${id} is ${candidate.status}, not pending`);
    candidate.status = "rejected";
    candidate.notes = `Rejected: ${reason}. ${candidate.notes ?? ""}`.trim();
  }
  writeCandidates(candidatesPath, candidates);
  return ids;
}

export function acceptCandidates(ids: string[], casesPath: string, candidatesPath: string): { accepted: string[]; total: number; target: number } {
  const cases = readCases(casesPath);
  if (cases.status !== "collecting-before-freeze") throw new Error(`cases.json status is "${cases.status}"; only collecting-before-freeze accepts new cases.`);
  const candidates = readCandidates(candidatesPath);
  const byId = new Map(candidates.map((candidate) => [candidate.candidateId, candidate]));
  const accepted: string[] = [];
  let number = nextCaseNumber(cases.cases);
  for (const id of ids) {
    const candidate = byId.get(id);
    if (!candidate) throw new Error(`Unknown candidate id ${id}`);
    if (candidate.status !== "pending") throw new Error(`Candidate ${id} is ${candidate.status}, not pending`);
    if (cases.cases.some((record) => record.observedAt === candidate.observedAt)) throw new Error(`Candidate ${id} duplicates an existing case observedAt`);
    const record = toCaseRecord(candidate, number);
    cases.cases.push(record);
    candidate.status = "accepted";
    accepted.push(record.id);
    number += 1;
  }
  writeFileSync(casesPath, `${JSON.stringify(cases, null, 2)}\n`);
  writeCandidates(candidatesPath, candidates);
  return { accepted, total: cases.cases.length, target: cases.targetCases };
}

// A question that recurs verbatim across sessions is a replayed test prompt, not natural use.
// Keep the earliest so the reviewer can still see it; count the rest as duplicate-candidate.
export function collapseRepeats(candidates: Candidate[], skipped: Record<SkipReason, number>): Candidate[] {
  const counts = new Map<string, number>();
  for (const candidate of candidates) {
    const key = normalizeQuestion(candidate.question);
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  const seen = new Set<string>();
  const kept: Candidate[] = [];
  for (const candidate of candidates) {
    const key = normalizeQuestion(candidate.question);
    if (seen.has(key)) {
      skipped["duplicate-candidate"] += 1;
      continue;
    }
    seen.add(key);
    const count = counts.get(key) ?? 1;
    if (count > 1) candidate.notes = `Same question observed ${count} times in the scan window; likely a replayed test prompt, not natural use. ${candidate.notes ?? ""}`.trim();
    kept.push(candidate);
  }
  return kept;
}

// -------------------------------------------------------------------------------- scan ----
export function listTranscripts(root: string, sinceDate?: string): string[] {
  if (!existsSync(root)) return [];
  const sinceMs = sinceDate ? Date.parse(`${sinceDate}T00:00:00Z`) : undefined;
  const files: string[] = [];
  const walk = (dir: string) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.isFile() && entry.name.endsWith(".jsonl")) {
        if (sinceMs !== undefined && statSync(full).mtimeMs < sinceMs) continue;
        files.push(full);
      }
    }
  };
  walk(root);
  return files.sort();
}

export type ScanOptions = {
  claudeRoot: string;
  codexRoot: string;
  brainRepo: string;
  since?: string;
  casesPath: string;
  candidatesPath: string;
};

export async function scan(options: ScanOptions): Promise<{ candidates: Candidate[]; skipped: Record<SkipReason, number>; files: number; droppedWithSignal: BuildResult["droppedWithSignal"] }> {
  const cases = readCases(options.casesPath);
  const existing = readCandidates(options.candidatesPath);
  const build: Omit<BuildOptions, "harness"> = {
    since: options.since,
    existingObservedAt: new Set(cases.cases.map((record) => record.observedAt)),
    // Candidate questions count too, whatever their status: a rejected test prompt must not
    // return as a new id on the next run, and a collapsed repeat must stay collapsed.
    existingQuestions: new Set([...cases.cases, ...existing].map((record) => normalizeQuestion(record.question))),
    existingCandidateIds: new Set(existing.map((candidate) => candidate.candidateId)),
    corpusGit: (observedAt) => corpusGitAt(options.brainRepo, observedAt),
  };
  const candidates: Candidate[] = [];
  const droppedWithSignal: BuildResult["droppedWithSignal"] = [];
  const skipped: Record<SkipReason, number> = {
    "no-brain-signal": 0, "long-turn": 0, "short-turn": 0, "creates-knowledge": 0, "before-since": 0, "duplicate-case": 0, "duplicate-candidate": 0, "follow-up": 0,
  };
  let files = 0;
  const corpora: [Harness, string][] = [["claude-code", options.claudeRoot], ["codex", options.codexRoot]];
  for (const [harness, root] of corpora) {
    for (const file of listTranscripts(root, options.since)) {
      files += 1;
      const events = await SESSION_READERS[harness](file);
      const result = buildCandidates(events, { ...build, harness });
      candidates.push(...result.candidates);
      droppedWithSignal.push(...result.droppedWithSignal);
      for (const [reason, count] of Object.entries(result.skipped)) skipped[reason as SkipReason] += count;
    }
  }
  candidates.sort((a, b) => a.observedAt.localeCompare(b.observedAt));
  return { candidates: collapseRepeats(candidates, skipped), skipped, files, droppedWithSignal };
}

// --------------------------------------------------------------------------------- cli ----
function parseArgs(argv: string[]): Record<string, string | boolean> {
  const args: Record<string, string | boolean> = {};
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (!arg.startsWith("--")) continue;
    const key = arg.slice(2);
    const next = argv[index + 1];
    if (next !== undefined && !next.startsWith("--")) {
      args[key] = next;
      index += 1;
    } else {
      args[key] = true;
    }
  }
  return args;
}

function summarize(candidate: Candidate): string {
  const question = candidate.question.replace(/\s+/g, " ");
  const short = question.length > 110 ? `${question.slice(0, 110)}…` : question;
  return [
    `${candidate.candidateId}  ${candidate.observedAt}  ${candidate.harness}  ${candidate.retrievalRoute}  ${candidate.brainContextBytes}B  feedback=${candidate.explicitUserFeedback}`,
    `  Q: ${short}`,
    `  opened: ${candidate.openedConceptPaths.join(", ") || "-"}`,
  ].join("\n");
}

async function main(): Promise<number> {
  const args = parseArgs(process.argv.slice(2));
  const programDir = path.resolve(import.meta.dirname, "../../programs/brain-real-use-retrieval");
  const casesPath = String(args.cases ?? path.join(programDir, "cases.json"));
  const candidatesPath = String(args.candidates ?? path.join(programDir, "candidates.jsonl"));

  if (typeof args.reject === "string") {
    const ids = args.reject.split(",").map((id) => id.trim()).filter(Boolean);
    const reason = typeof args.reason === "string" ? args.reason : "not a naturally occurring Brain-dependent question";
    rejectCandidates(ids, reason, candidatesPath);
    console.log(`rejected ${ids.length}: ${ids.join(", ")}`);
    return 0;
  }
  if (typeof args.accept === "string") {
    const ids = args.accept.split(",").map((id) => id.trim()).filter(Boolean);
    const result = acceptCandidates(ids, casesPath, candidatesPath);
    console.log(`accepted ${result.accepted.length}: ${result.accepted.join(", ")}`);
    console.log(`cases: ${result.total}/${result.target}`);
    if (result.total >= result.target) console.log("Freeze point reached. Freeze manually per program.md; this tool never changes status.");
    return 0;
  }

  const home = homedir();
  const result = await scan({
    claudeRoot: String(args["claude-root"] ?? path.join(home, ".claude", "projects")),
    codexRoot: String(args["codex-root"] ?? path.join(home, ".codex", "sessions")),
    brainRepo: String(args["brain-repo"] ?? path.join(home, "dev", "brain")),
    since: typeof args.since === "string" ? args.since : undefined,
    casesPath,
    candidatesPath,
  });
  const dryRun = args["dry-run"] === true;
  for (const candidate of result.candidates) console.log(summarize(candidate));
  console.log(`transcripts scanned: ${result.files} · new candidates: ${result.candidates.length}`);
  console.log(`skipped: ${Object.entries(result.skipped).map(([reason, count]) => `${reason}=${count}`).join(" ")}`);
  if (args.verbose === true) {
    for (const dropped of result.droppedWithSignal) console.log(`dropped (${dropped.reason}) ${dropped.observedAt}: ${dropped.question.replace(/\s+/g, " ")}`);
  }
  if (dryRun) {
    console.log("dry run: candidates.jsonl unchanged");
    return 0;
  }
  const existing = readCandidates(candidatesPath);
  writeCandidates(candidatesPath, [...existing, ...result.candidates]);
  console.log(`-> ${candidatesPath} (${existing.length + result.candidates.length} total)`);
  const cases = readCases(casesPath);
  if (cases.cases.length >= cases.targetCases) console.log("Freeze point reached. Freeze manually per program.md; this tool never changes status.");
  return 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(import.meta.filename)) {
  main().then((code) => process.exit(code), (error) => {
    console.error(error instanceof Error ? error.message : error);
    process.exit(1);
  });
}
