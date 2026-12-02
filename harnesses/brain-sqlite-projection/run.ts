import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, relative, resolve, sep } from "node:path";
import { pathToFileURL } from "node:url";
import { performance } from "node:perf_hooks";
import type { ParsedConcept, ProjectionCaseFile, StructuredCase } from "./schema.ts";

function usage(): never {
  console.error("Usage: node --experimental-strip-types harnesses/brain-sqlite-projection/run.ts <cases.json> [corpus-root]");
  process.exit(2);
}

function sha256(text: string): string {
  return createHash("sha256").update(text).digest("hex");
}

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
}

function listMarkdownFiles(root: string): string[] {
  const result: string[] = [];
  const walk = (dir: string) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      if (entry.name === ".git" || entry.name === ".work" || entry.name.startsWith(".claude")) continue;
      const path = resolve(dir, entry.name);
      if (entry.isDirectory()) walk(path);
      else if (entry.isFile() && entry.name.endsWith(".md")) result.push(path);
    }
  };
  walk(root);
  return result.sort();
}

function unquote(value: string): string {
  const trimmed = value.trim();
  if ((trimmed.startsWith('"') && trimmed.endsWith('"')) || (trimmed.startsWith("'") && trimmed.endsWith("'"))) {
    return trimmed.slice(1, -1);
  }
  return trimmed;
}

function scalar(frontmatter: string, key: string): string | undefined {
  const match = frontmatter.match(new RegExp(`^${key}:\\s*(.+)$`, "m"));
  return match ? unquote(match[1]) : undefined;
}

function normalizeLink(root: string, sourcePath: string, rawTarget: string): string | undefined {
  const target = rawTarget.split("#", 1)[0].split("?", 1)[0];
  if (!target || target.startsWith("/") || /^[a-z][a-z0-9+.-]*:/i.test(target)) return undefined;
  const absolute = resolve(dirname(resolve(root, sourcePath)), target);
  const rel = relative(root, absolute);
  if (rel.startsWith(`..${sep}`) || rel === "..") return undefined;
  return rel.split(sep).join("/");
}

export function loadConcepts(root: string): ParsedConcept[] {
  const concepts: ParsedConcept[] = [];
  for (const absolutePath of listMarkdownFiles(root)) {
    const text = readFileSync(absolutePath, "utf8");
    if (!text.startsWith("---\n")) continue;
    const end = text.indexOf("\n---\n", 4);
    if (end === -1) continue;
    const frontmatter = text.slice(4, end);
    const body = text.slice(end + 5);
    const type = scalar(frontmatter, "type");
    if (!type) continue;
    const path = relative(root, absolutePath).split(sep).join("/");
    const tagMatch = frontmatter.match(/^tags:\s*\[(.*)\]\s*$/m);
    const tags = tagMatch ? tagMatch[1].split(",").map((item) => unquote(item)).filter(Boolean) : [];
    const resources = [...frontmatter.matchAll(/^\s+resource:\s*(.+)$/gm)].map((match) => unquote(match[1]));
    const links = [...body.matchAll(/\[[^\]]+\]\(([^)]+)\)/g)]
      .map((match) => normalizeLink(root, path, match[1]))
      .filter((item): item is string => Boolean(item));
    const generatedMatch = frontmatter.match(/^generated:\s*\{by:\s*([^,}]+)/m);
    concepts.push({
      path,
      type,
      status: scalar(frontmatter, "status"),
      generatedBy: generatedMatch?.[1].trim(),
      staleAfter: scalar(frontmatter, "stale_after"),
      tags,
      resources,
      links,
      humanVerified: /^\s+-\s*\{by:\s*human:/m.test(frontmatter),
      hasOpenQuestions: /^## Open questions$/m.test(body),
    });
  }
  return concepts.sort((a, b) => a.path.localeCompare(b.path));
}

export function executeStructuredCase(concepts: ParsedConcept[], testCase: StructuredCase): string[] {
  const params = testCase.params ?? {};
  const selected = concepts.filter((concept) => {
    switch (testCase.kind) {
      case "field-filter":
        return Object.entries(params).every(([key, expected]) => {
          if (key === "humanVerified") return concept.humanVerified === expected;
          if (key === "generatedByPrefix") return concept.generatedBy?.startsWith(String(expected)) ?? false;
          return concept[key as "type" | "status" | "staleAfter"] === expected;
        });
      case "tag":
        return concept.tags.includes(String(params.tag));
      case "cites-resource":
        return concept.resources.includes(String(params.resource));
      case "links-to":
        return concept.links.includes(String(params.path));
      case "has-open-questions":
        return concept.hasOpenQuestions;
      case "has-stale-after":
        return concept.staleAfter !== undefined;
    }
  });
  return selected.map((concept) => concept.path).sort();
}

function arraysEqual(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index]);
}

function runRetrieval(runnerPath: string, casesPath: string, corpusRoot: string, repeats: number) {
  const result = spawnSync(process.execPath, ["--experimental-strip-types", runnerPath, casesPath, corpusRoot, String(repeats)], {
    encoding: "utf8",
    maxBuffer: 128 * 1024 * 1024,
  });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`retrieval runner exited ${result.status}: ${result.stderr.trim()}`);
  return JSON.parse(result.stdout);
}

function gitState(root: string): { head: string; dirty: boolean } {
  const command = (args: string[]) => {
    const result = spawnSync("git", args, { cwd: root, encoding: "utf8" });
    if (result.status !== 0) throw new Error(result.stderr.trim());
    return result.stdout.trim();
  };
  return { head: command(["rev-parse", "HEAD"]), dirty: command(["status", "--porcelain"]).length > 0 };
}

function brainLint(root: string) {
  const started = performance.now();
  const result = spawnSync("python3", ["tools/lint.py"], { cwd: root, encoding: "utf8" });
  return {
    pass: result.status === 0,
    exitCode: result.status,
    latencyMs: performance.now() - started,
    output: `${result.stdout}${result.stderr}`.trim(),
  };
}

function main(): void {
  const [casesArg, corpusArg] = process.argv.slice(2);
  if (!casesArg) usage();
  const masterPath = resolve(casesArg);
  const corpusRoot = resolve(corpusArg ?? process.env.BRAIN_REPO ?? resolve(homedir(), "dev/brain"));
  const rawMaster = readFileSync(masterPath, "utf8");
  const caseFile = JSON.parse(rawMaster) as ProjectionCaseFile;
  if (caseFile.status !== "frozen-before-implementation") throw new Error("Case file is not frozen before implementation");
  if (!Number.isInteger(caseFile.repeats) || caseFile.repeats < 1) throw new Error("repeats must be positive");
  const regressionPath = resolve(dirname(masterPath), caseFile.regressionCaseFile);
  const evaluationPath = resolve(dirname(masterPath), caseFile.evaluationCaseFile);
  const rawRegression = readFileSync(regressionPath, "utf8");
  const rawEvaluation = readFileSync(evaluationPath, "utf8");
  if (sha256(rawRegression) !== caseFile.regressionCaseSha256) throw new Error("Regression case file hash changed");
  if (sha256(rawEvaluation) !== caseFile.evaluationCaseSha256) throw new Error("Evaluation case file hash changed");
  for (const expected of [regressionPath, evaluationPath]) if (!statSync(expected).isFile()) throw new Error(`Missing case file: ${expected}`);

  const structuredIds = new Set<string>();
  const corpusConceptPaths = new Set(loadConcepts(corpusRoot).map((concept) => concept.path));
  for (const testCase of caseFile.structuredCases) {
    if (structuredIds.has(testCase.id)) throw new Error(`Duplicate structured case id: ${testCase.id}`);
    structuredIds.add(testCase.id);
    for (const path of testCase.expectedPaths) {
      if (!corpusConceptPaths.has(path)) throw new Error(`${testCase.id}: expected path is not a concept: ${path}`);
    }
  }
  if (new Set(caseFile.integrityGates.map((gate) => gate.id)).size !== caseFile.integrityGates.length) {
    throw new Error("Duplicate integrity gate id");
  }

  const structuredRows = caseFile.structuredCases.map((testCase) => {
    const runs = Array.from({ length: caseFile.repeats }, () => {
      const started = performance.now();
      const paths = executeStructuredCase(loadConcepts(corpusRoot), testCase);
      return { paths, latencyMs: performance.now() - started };
    });
    const expectedPaths = [...testCase.expectedPaths].sort();
    return {
      id: testCase.id,
      kind: testCase.kind,
      expectedPaths,
      actualPaths: runs[0].paths,
      pass: arraysEqual(runs[0].paths, expectedPaths),
      medianLatencyMs: median(runs.map((run) => run.latencyMs)),
    };
  });

  const retrievalRunner = resolve(dirname(new URL(import.meta.url).pathname), "../brain-retrieval-ab/run.ts");
  console.log(JSON.stringify({
    program: caseFile.program,
    version: caseFile.version,
    frozenAt: caseFile.frozenAt,
    masterCaseSha256: sha256(rawMaster),
    regressionCaseSha256: sha256(rawRegression),
    evaluationCaseSha256: sha256(rawEvaluation),
    corpusRoot,
    corpusGit: gitState(corpusRoot),
    baseline: {
      brainLint: brainLint(corpusRoot),
      concepts: loadConcepts(corpusRoot).length,
      retrievalRegression: runRetrieval(retrievalRunner, regressionPath, corpusRoot, caseFile.repeats),
      retrievalEvaluation: runRetrieval(retrievalRunner, evaluationPath, corpusRoot, caseFile.repeats),
      structured: {
        cases: structuredRows.length,
        exactSetAccuracy: structuredRows.filter((row) => row.pass).length / structuredRows.length,
        medianLatencyMs: median(structuredRows.map((row) => row.medianLatencyMs)),
        rows: structuredRows,
      },
    },
    treatmentIntegrityGates: caseFile.integrityGates.map((gate) => ({ ...gate, status: "pending-projection" })),
  }, null, 2));
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
