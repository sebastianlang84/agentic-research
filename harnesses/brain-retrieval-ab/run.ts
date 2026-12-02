import { createHash } from "node:crypto";
import { readFileSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { performance } from "node:perf_hooks";
import { spawnSync } from "node:child_process";
import type {
  BrainRetrievalCase,
  BrainRetrievalCaseFile,
  RankingScore,
  RetrievalClass,
  ToolRun,
} from "./schema.ts";

type RgCandidate = {
  path: string;
  terms: Set<string>;
  occurrences: number;
};

function usage(): never {
  console.error("Usage: node --experimental-strip-types harnesses/brain-retrieval-ab/run.ts <cases.json> [corpus-root] [repeats]");
  process.exit(2);
}

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
}

function mean(values: number[]): number {
  return values.length === 0 ? 0 : values.reduce((sum, value) => sum + value, 0) / values.length;
}

function run(command: string, args: string[], cwd: string): { stdout: string; latencyMs: number } {
  const started = performance.now();
  const result = spawnSync(command, args, { cwd, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  const latencyMs = performance.now() - started;
  if (result.error) throw result.error;
  if (result.status !== 0 && !(command === "rg" && result.status === 1)) {
    throw new Error(`${command} exited ${result.status}: ${result.stderr.trim()}`);
  }
  return { stdout: result.stdout, latencyMs };
}

function distinctPaths(paths: string[], limit: number): string[] {
  return [...new Set(paths)].slice(0, limit);
}

export function scoreRanking(paths: string[], expectedPaths: string[], k: number): RankingScore {
  const topK = paths.slice(0, k);
  const ranks = Object.fromEntries(expectedPaths.map((path) => {
    const index = topK.indexOf(path);
    return [path, index === -1 ? null : index + 1];
  }));
  const foundRanks = Object.values(ranks).filter((rank): rank is number => rank !== null);
  return {
    ranks,
    recallAtK: expectedPaths.length === 0 ? 1 : foundRanks.length / expectedPaths.length,
    reciprocalRankAtK: foundRanks.length === 0 ? 0 : 1 / Math.min(...foundRanks),
    top1: foundRanks.includes(1) ? 1 : 0,
  };
}

export function rankRgCandidates(
  candidates: Map<string, RgCandidate>,
  termDocumentFrequency: Map<string, number>,
  limit: number,
): string[] {
  return [...candidates.values()]
    .sort((a, b) => {
      const coverage = b.terms.size - a.terms.size;
      if (coverage !== 0) return coverage;
      const aIdf = [...a.terms].reduce((sum, term) => sum + 1 / (termDocumentFrequency.get(term) ?? 1), 0);
      const bIdf = [...b.terms].reduce((sum, term) => sum + 1 / (termDocumentFrequency.get(term) ?? 1), 0);
      if (aIdf !== bIdf) return bIdf - aIdf;
      if (a.occurrences !== b.occurrences) return b.occurrences - a.occurrences;
      return a.path.localeCompare(b.path);
    })
    .slice(0, limit)
    .map((candidate) => candidate.path);
}

function runCodemap(query: string, corpusRoot: string, candidateLimit: number, k: number): ToolRun {
  const measured = run("codemap", ["search", query, "--repo", corpusRoot, "--limit", String(candidateLimit), "--json"], corpusRoot);
  const parsed = JSON.parse(measured.stdout) as { results?: Array<{ path: string }> };
  return {
    paths: distinctPaths((parsed.results ?? []).map((result) => result.path), k),
    latencyMs: measured.latencyMs,
    outputBytes: Buffer.byteLength(measured.stdout),
  };
}

function countOccurrences(text: string, term: string): number {
  let count = 0;
  let offset = 0;
  while ((offset = text.indexOf(term, offset)) !== -1) {
    count += 1;
    offset += term.length;
  }
  return count;
}

function runRg(testCase: BrainRetrievalCase, corpusRoot: string, candidateLimit: number, k: number): ToolRun {
  const args = ["--json", "--ignore-case", "--fixed-strings", "--glob", "*.md"];
  for (const term of testCase.rgTerms) args.push("--regexp", term);
  args.push(".");
  const measured = run("rg", args, corpusRoot);
  const candidates = new Map<string, RgCandidate>();
  const termDocumentFrequency = new Map(testCase.rgTerms.map((term) => [term.toLocaleLowerCase(), 0]));
  for (const line of measured.stdout.split("\n")) {
    if (!line) continue;
    const event = JSON.parse(line) as {
      type: string;
      data?: { path?: { text?: string }; lines?: { text?: string } };
    };
    if (event.type !== "match") continue;
    const rawPath = event.data?.path?.text;
    const rawLine = event.data?.lines?.text;
    if (!rawPath || !rawLine) continue;
    const path = rawPath.replace(/^\.\//, "");
    const text = rawLine.toLocaleLowerCase();
    const candidate = candidates.get(path) ?? { path, terms: new Set<string>(), occurrences: 0 };
    for (const rawTerm of testCase.rgTerms) {
      const term = rawTerm.toLocaleLowerCase();
      const occurrences = countOccurrences(text, term);
      if (occurrences > 0) {
        candidate.terms.add(term);
        candidate.occurrences += occurrences;
      }
    }
    candidates.set(path, candidate);
  }
  for (const candidate of candidates.values()) {
    for (const term of candidate.terms) termDocumentFrequency.set(term, (termDocumentFrequency.get(term) ?? 0) + 1);
  }
  return {
    paths: rankRgCandidates(candidates, termDocumentFrequency, candidateLimit).slice(0, k),
    latencyMs: measured.latencyMs,
    outputBytes: Buffer.byteLength(measured.stdout),
  };
}

function validate(caseFile: BrainRetrievalCaseFile, corpusRoot: string): void {
  if (caseFile.status !== "frozen-before-first-run") throw new Error("Case file is not frozen");
  if (caseFile.k < 1 || caseFile.candidateLimit < caseFile.k) throw new Error("Invalid k or candidateLimit");
  const ids = new Set<string>();
  for (const testCase of caseFile.cases) {
    if (ids.has(testCase.id)) throw new Error(`Duplicate case id: ${testCase.id}`);
    ids.add(testCase.id);
    if (testCase.expectedPaths.length === 0) throw new Error(`${testCase.id}: expectedPaths is empty`);
    if (testCase.rgTerms.length === 0) throw new Error(`${testCase.id}: rgTerms is empty`);
    for (const path of testCase.expectedPaths) {
      if (!statSync(resolve(corpusRoot, path)).isFile()) throw new Error(`${testCase.id}: missing expected path ${path}`);
    }
  }
}

function aggregate(rows: Array<{ class: RetrievalClass; score: RankingScore; latencyMs: number; outputBytes: number }>) {
  const summarize = (selected: typeof rows) => ({
    cases: selected.length,
    top1Accuracy: mean(selected.map((row) => row.score.top1)),
    recallAtK: mean(selected.map((row) => row.score.recallAtK)),
    mrrAtK: mean(selected.map((row) => row.score.reciprocalRankAtK)),
    medianLatencyMs: median(selected.map((row) => row.latencyMs)),
    meanOutputBytes: mean(selected.map((row) => row.outputBytes)),
  });
  return {
    overall: summarize(rows),
    byClass: Object.fromEntries((["exact", "semantic", "relationship", "architecture"] as RetrievalClass[])
      .map((kind) => [kind, summarize(rows.filter((row) => row.class === kind))])),
  };
}

function gitState(corpusRoot: string): { head: string; dirty: boolean } {
  const head = run("git", ["rev-parse", "HEAD"], corpusRoot).stdout.trim();
  const dirty = run("git", ["status", "--porcelain"], corpusRoot).stdout.trim().length > 0;
  return { head, dirty };
}

function main(): void {
  const [casesArg, corpusArg, repeatsArg] = process.argv.slice(2);
  if (!casesArg) usage();
  const casesPath = resolve(casesArg);
  const corpusRoot = resolve(corpusArg ?? process.env.BRAIN_REPO ?? resolve(homedir(), "dev/brain"));
  const repeats = Number.parseInt(repeatsArg ?? "5", 10);
  if (!Number.isInteger(repeats) || repeats < 1) throw new Error("repeats must be a positive integer");
  const rawCases = readFileSync(casesPath, "utf8");
  const caseFile = JSON.parse(rawCases) as BrainRetrievalCaseFile;
  validate(caseFile, corpusRoot);

  const rows = caseFile.cases.map((testCase) => {
    const codemapRuns = Array.from({ length: repeats }, () => runCodemap(testCase.question, corpusRoot, caseFile.candidateLimit, caseFile.k));
    const codemapCuratedRuns = Array.from({ length: repeats }, () => runCodemap(testCase.rgTerms.join(" "), corpusRoot, caseFile.candidateLimit, caseFile.k));
    const rgRuns = Array.from({ length: repeats }, () => runRg(testCase, corpusRoot, caseFile.candidateLimit, caseFile.k));
    const codemap = codemapRuns[0];
    const codemapCurated = codemapCuratedRuns[0];
    const rg = rgRuns[0];
    return {
      id: testCase.id,
      class: testCase.class,
      question: testCase.question,
      expectedPaths: testCase.expectedPaths,
      rgTerms: testCase.rgTerms,
      codemap: {
        paths: codemap.paths,
        score: scoreRanking(codemap.paths, testCase.expectedPaths, caseFile.k),
        latencyMs: median(codemapRuns.map((item) => item.latencyMs)),
        outputBytes: median(codemapRuns.map((item) => item.outputBytes)),
      },
      codemapCurated: {
        paths: codemapCurated.paths,
        score: scoreRanking(codemapCurated.paths, testCase.expectedPaths, caseFile.k),
        latencyMs: median(codemapCuratedRuns.map((item) => item.latencyMs)),
        outputBytes: median(codemapCuratedRuns.map((item) => item.outputBytes)),
      },
      rg: {
        paths: rg.paths,
        score: scoreRanking(rg.paths, testCase.expectedPaths, caseFile.k),
        latencyMs: median(rgRuns.map((item) => item.latencyMs)),
        outputBytes: median(rgRuns.map((item) => item.outputBytes)),
      },
    };
  });

  console.log(JSON.stringify({
    program: caseFile.program,
    version: caseFile.version,
    frozenAt: caseFile.frozenAt,
    caseSetSha256: createHash("sha256").update(rawCases).digest("hex"),
    corpusRoot,
    corpusGit: gitState(corpusRoot),
    k: caseFile.k,
    candidateLimit: caseFile.candidateLimit,
    repeats,
    arms: {
      codemap: aggregate(rows.map((row) => ({ class: row.class, score: row.codemap.score, latencyMs: row.codemap.latencyMs, outputBytes: row.codemap.outputBytes }))),
      codemapCurated: aggregate(rows.map((row) => ({ class: row.class, score: row.codemapCurated.score, latencyMs: row.codemapCurated.latencyMs, outputBytes: row.codemapCurated.outputBytes }))),
      rgCurated: aggregate(rows.map((row) => ({ class: row.class, score: row.rg.score, latencyMs: row.rg.latencyMs, outputBytes: row.rg.outputBytes }))),
    },
    cases: rows,
  }, null, 2));
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
