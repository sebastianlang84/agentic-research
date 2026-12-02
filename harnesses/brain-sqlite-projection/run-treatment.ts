import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, resolve } from "node:path";
import { performance } from "node:perf_hooks";
import { pathToFileURL } from "node:url";
import { scoreRanking } from "../brain-retrieval-ab/run.ts";
import type { BrainRetrievalCaseFile, RankingScore, RetrievalClass } from "../brain-retrieval-ab/schema.ts";
import type { ProjectionCaseFile, StructuredCase } from "./schema.ts";
const HOME = homedir();

type Measured<T> = { value: T; latencyMs: number; outputBytes: number };

function sha256(text: string): string {
  return createHash("sha256").update(text).digest("hex");
}

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
}

function mean(values: number[]): number {
  return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
}

function command(command: string, args: string[], cwd: string, accept = [0]) {
  const started = performance.now();
  const result = spawnSync(command, args, { cwd, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  const latencyMs = performance.now() - started;
  if (result.error) throw result.error;
  if (!accept.includes(result.status ?? -1)) throw new Error(`${command} exited ${result.status}: ${result.stderr.trim()}`);
  return { stdout: result.stdout, stderr: result.stderr, latencyMs, status: result.status ?? -1 };
}

function pythonJson<T>(tool: string, corpus: string, database: string, args: string[]): Measured<T> {
  const result = command("python3", [tool, "--root", corpus, "--db", database, ...args], corpus);
  return { value: JSON.parse(result.stdout) as T, latencyMs: result.latencyMs, outputBytes: Buffer.byteLength(result.stdout) };
}

function structured(tool: string, corpus: string, database: string, testCase: StructuredCase, repeats: number) {
  const runs = Array.from({ length: repeats }, () => pythonJson<string[]>(
    tool, corpus, database, ["query", testCase.kind, "--params", JSON.stringify(testCase.params ?? {})],
  ));
  const expected = [...testCase.expectedPaths].sort();
  const actual = runs[0].value;
  return {
    id: testCase.id,
    kind: testCase.kind,
    expectedPaths: expected,
    actualPaths: actual,
    pass: JSON.stringify(actual) === JSON.stringify(expected),
    medianLatencyMs: median(runs.map((run) => run.latencyMs)),
    medianOutputBytes: median(runs.map((run) => run.outputBytes)),
  };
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

function retrieval(tool: string, corpus: string, database: string, casePath: string, repeats: number) {
  const raw = readFileSync(casePath, "utf8");
  const caseFile = JSON.parse(raw) as BrainRetrievalCaseFile;
  const rows = caseFile.cases.map((testCase) => {
    const runs = Array.from({ length: repeats }, () => pythonJson<Array<{ path: string; score: number }>>(
      tool,
      corpus,
      database,
      ["search", ...testCase.rgTerms.flatMap((term) => ["--term", term]), "--limit", String(caseFile.candidateLimit)],
    ));
    const paths = runs[0].value.map((row) => row.path).slice(0, caseFile.k);
    return {
      id: testCase.id,
      class: testCase.class,
      expectedPaths: testCase.expectedPaths,
      terms: testCase.rgTerms,
      paths,
      score: scoreRanking(paths, testCase.expectedPaths, caseFile.k),
      latencyMs: median(runs.map((run) => run.latencyMs)),
      outputBytes: median(runs.map((run) => run.outputBytes)),
    };
  });
  return {
    caseSetSha256: sha256(raw),
    summary: aggregate(rows),
    cases: rows,
  };
}

function retrievalFingerprint(result: ReturnType<typeof retrieval>) {
  return result.cases.map(({ id, paths, score }) => ({ id, paths, score }));
}

function gateEvidence(corpus: string) {
  const projectionTests = command("python3", ["tools/test_brain_projection.py"], corpus);
  const lint = command("python3", ["tools/lint.py"], corpus);
  const lintTests = command("python3", ["tools/test_lint.py"], corpus);
  return {
    projectionTests: { pass: true, latencyMs: projectionTests.latencyMs, output: `${projectionTests.stdout}${projectionTests.stderr}`.trim() },
    lint: { pass: true, latencyMs: lint.latencyMs, output: `${lint.stdout}${lint.stderr}`.trim() },
    lintTests: { pass: true, latencyMs: lintTests.latencyMs, output: `${lintTests.stdout}${lintTests.stderr}`.trim() },
  };
}

function main(): void {
  const [casesArg, corpusArg] = process.argv.slice(2);
  if (!casesArg) throw new Error("Usage: run-treatment.ts <cases.json> [corpus-root]");
  const masterPath = resolve(casesArg);
  const corpus = resolve(corpusArg ?? process.env.BRAIN_REPO ?? HOME + "/dev/brain");
  const tool = resolve(corpus, "tools/brain_projection.py");
  const rawMaster = readFileSync(masterPath, "utf8");
  const master = JSON.parse(rawMaster) as ProjectionCaseFile;
  if (master.status !== "frozen-before-implementation") throw new Error("Master case file is not frozen");
  const regressionPath = resolve(dirname(masterPath), master.regressionCaseFile);
  const evaluationPath = resolve(dirname(masterPath), master.evaluationCaseFile);
  if (sha256(readFileSync(regressionPath, "utf8")) !== master.regressionCaseSha256) throw new Error("Regression cases changed");
  if (sha256(readFileSync(evaluationPath, "utf8")) !== master.evaluationCaseSha256) throw new Error("Evaluation cases changed");

  const temporary = mkdtempSync(resolve(tmpdir(), "brain-sqlite-treatment-"));
  const database = resolve(temporary, "brain.sqlite");
  try {
    const build = pythonJson<{ status: string; concepts: number; corpusDigest: string }>(tool, corpus, database, ["build"]);
    const firstDigest = pythonJson<{ logicalDigest: string }>(tool, corpus, database, ["digest"]).value.logicalDigest;
    const structuredRows = master.structuredCases.map((testCase) => structured(tool, corpus, database, testCase, master.repeats));
    const regression = retrieval(tool, corpus, database, regressionPath, master.repeats);
    const evaluation = retrieval(tool, corpus, database, evaluationPath, master.repeats);
    pythonJson(tool, corpus, database, ["build"]);
    const secondDigest = pythonJson<{ logicalDigest: string }>(tool, corpus, database, ["digest"]).value.logicalDigest;
    const beforeDelete = structuredRows.map((row) => row.actualPaths);
    rmSync(database);
    pythonJson(tool, corpus, database, ["build"]);
    const afterDelete = master.structuredCases.map((testCase) => pythonJson<string[]>(
      tool, corpus, database, ["query", testCase.kind, "--params", JSON.stringify(testCase.params ?? {})],
    ).value);
    const regressionAfterDelete = retrieval(tool, corpus, database, regressionPath, master.repeats);
    const evaluationAfterDelete = retrieval(tool, corpus, database, evaluationPath, master.repeats);
    const evidence = gateEvidence(corpus);
    const projectionPass = evidence.projectionTests.pass;
    const gates = Object.fromEntries(master.integrityGates.map((gate) => [gate.id, {
      pass: gate.id === "brain_lint"
        ? evidence.lint.pass && evidence.lintTests.pass
        : gate.id === "deterministic_rebuild"
          ? projectionPass && firstDigest === secondDigest
          : gate.id === "delete_and_rebuild"
            ? projectionPass
              && JSON.stringify(beforeDelete) === JSON.stringify(afterDelete)
              && JSON.stringify(retrievalFingerprint(regression)) === JSON.stringify(retrievalFingerprint(regressionAfterDelete))
              && JSON.stringify(retrievalFingerprint(evaluation)) === JSON.stringify(retrievalFingerprint(evaluationAfterDelete))
            : projectionPass,
      acceptance: gate.acceptance,
    }]));
    console.log(JSON.stringify({
      program: master.program,
      version: master.version,
      treatment: "sqlite-fts5-curated-terms",
      frozenAt: master.frozenAt,
      masterCaseSha256: sha256(rawMaster),
      corpus,
      build,
      structured: {
        cases: structuredRows.length,
        exactSetAccuracy: structuredRows.filter((row) => row.pass).length / structuredRows.length,
        medianLatencyMs: median(structuredRows.map((row) => row.medianLatencyMs)),
        rows: structuredRows,
      },
      retrievalRegression: regression,
      retrievalEvaluation: evaluation,
      integrity: { gates, firstDigest, secondDigest, evidence },
    }, null, 2));
  } finally {
    rmSync(temporary, { recursive: true, force: true });
  }
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
