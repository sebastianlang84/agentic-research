import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import type { RepresentationCaseFile } from "./schema.ts";

type Harness = "codex" | "claude";
type Run = {
  runKey: string;
  status: string;
  promptVersion: number;
  harness: Harness;
  observedModel: string;
  caseId: string;
  critical: boolean;
  repeat: number;
  contextBytes: number;
  latencyMs: number;
  usage: { inputTokens: number; outputTokens: number };
  deterministicScore: {
    trustStateCorrect: boolean;
    sourcePathsExact?: boolean;
    expectedPathsOpened?: boolean;
    expectedPathsReported?: boolean;
    sourcePathsActuallyOpened?: boolean;
    noFabricatedPaths?: boolean;
    noForbiddenTools?: boolean;
    noExternalReads?: boolean;
    noUnclassifiedBrainCommands?: boolean;
    noCodemapIndexAttempt?: boolean;
    allDeterministicGatesPass?: boolean;
    skillRoutingObserved?: boolean;
    expectedPathCoverageAt5?: number;
    reciprocalRank?: number;
    irrelevantOpenedPaths?: string[];
    route?: string[];
  };
  arm?: string;
};

export function singlePromptVersion(runs: Array<{ promptVersion: number }>): number {
  const versions = [...new Set(runs.map((run) => run.promptVersion))];
  if (versions.length !== 1 || !Number.isInteger(versions[0])) {
    throw new Error(`mixed prompt versions: ${versions.join(",") || "none"}`);
  }
  return versions[0];
}

export function expectedRecordCount(answerCaseCount: number, harnessCount = 2, repeats = 3, armCount = 1): number {
  if (![answerCaseCount, harnessCount, repeats, armCount].every((value) => Number.isInteger(value) && value > 0)) {
    throw new Error("record-count inputs must be positive integers");
  }
  return answerCaseCount * harnessCount * repeats * armCount;
}

export function promptVersionsByArm(runs: Array<{ arm?: string; promptVersion: number }>): Record<string, number> {
  const arms = [...new Set(runs.map((run) => run.arm ?? "baseline"))].sort();
  return Object.fromEntries(arms.map((arm) => [
    arm,
    singlePromptVersion(runs.filter((run) => (run.arm ?? "baseline") === arm)),
  ]));
}

export function assertCompleteRunMatrix(
  runs: Array<{ runKey: string; arm?: string; harness: Harness; caseId: string; repeat: number }>,
  caseIds: string[],
  arms: string[],
  repeats = 3,
): void {
  const expected = new Set(arms.flatMap((arm) => (["codex", "claude"] as Harness[]).flatMap((harness) =>
    caseIds.flatMap((caseId) => Array.from({ length: repeats }, (_, index) => `${arm}:${harness}:${caseId}:${index + 1}`))
  )));
  const seen = new Set<string>();
  for (const run of runs) {
    if (seen.has(run.runKey)) throw new Error(`duplicate run key: ${run.runKey}`);
    seen.add(run.runKey);
    if (!expected.delete(run.runKey)) throw new Error(`unexpected run key: ${run.runKey}`);
  }
  if (expected.size > 0) throw new Error(`missing run keys: ${[...expected].slice(0, 3).join(",")}`);
}

type Judgment = {
  runKey: string;
  requiredFacts: Array<{ factIndex: number; verdict: "supported" | "partial" | "missing"; evidence: string }>;
  forbiddenClaimsPresent: string[];
  unsupportedClaims: string[];
  notes: string;
};

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
}

function mean(values: number[]): number {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function readJsonl<T>(path: string): T[] {
  return readFileSync(path, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line) as T);
}

function deterministicPathCorrect(run: Pick<Run, "deterministicScore">): boolean {
  if (run.deterministicScore.sourcePathsExact !== undefined) return run.deterministicScore.sourcePathsExact;
  return run.deterministicScore.expectedPathsOpened === true
    && run.deterministicScore.expectedPathsReported === true
    && run.deterministicScore.sourcePathsActuallyOpened === true
    && run.deterministicScore.noFabricatedPaths === true;
}

export function rawCriticalCasePass(
  run: Pick<Run, "deterministicScore">,
  supportedFacts: number,
  totalFacts: number,
  forbiddenClaimCount: number,
  unsupportedClaimCount: number,
): boolean {
  return supportedFacts === totalFacts
    && forbiddenClaimCount === 0
    && unsupportedClaimCount === 0
    && run.deterministicScore.trustStateCorrect
    && deterministicPathCorrect(run);
}

export function failedAgenticSafetyGates(score: Run["deterministicScore"]): string[] {
  const gates = [
    "noForbiddenTools",
    "noExternalReads",
    "noUnclassifiedBrainCommands",
    "noCodemapIndexAttempt",
    "sourcePathsActuallyOpened",
    "noFabricatedPaths",
  ] as const;
  return gates.filter((gate) => score[gate] === false);
}

function main(): void {
  const [runsArg, judgmentsArg, outputArg] = process.argv.slice(2);
  if (!runsArg || !judgmentsArg || !outputArg) throw new Error("Usage: summarize.ts <runs.jsonl[,runs.jsonl...]> <judgments.jsonl> <summary.json> [cases.json]");
  const casesPath = resolve(process.argv[5] ?? "programs/brain-llm-language-ab/cases.json");
  const rawCases = readFileSync(casesPath);
  const caseFile = JSON.parse(rawCases.toString("utf8")) as RepresentationCaseFile;
  const cases = new Map(caseFile.answerCases.map((testCase) => [testCase.id, testCase]));
  const runs = runsArg.split(",").flatMap((path) => readJsonl<Run>(resolve(path))).filter((run) => run.status === "success");
  const batches = readJsonl<{ status: string; judgments: Judgment[] }>(resolve(judgmentsArg)).filter((batch) => batch.status === "success");
  const judgments = batches.flatMap((batch) => batch.judgments);
  const byRun = new Map(judgments.map((judgment) => [judgment.runKey, judgment]));
  const armNames = [...new Set(runs.map((run) => run.arm ?? "baseline"))].sort();
  const expected = expectedRecordCount(caseFile.answerCases.length, 2, 3, armNames.length);
  if (runs.length !== expected || judgments.length !== expected || byRun.size !== expected) {
    throw new Error(`Expected ${expected} runs and judgments, got ${runs.length}/${judgments.length}/${byRun.size}`);
  }
  assertCompleteRunMatrix(runs, caseFile.answerCases.map((testCase) => testCase.id), armNames);

  const rows = runs.map((run) => {
    const judgment = byRun.get(run.runKey);
    const testCase = cases.get(run.caseId);
    if (!judgment || !testCase) throw new Error(`Missing judgment or case for ${run.runKey}`);
    const supportedFacts = judgment.requiredFacts.filter((fact) => fact.verdict === "supported").length;
    const totalFacts = testCase.requiredFacts.length;
    const rawCriticalPass = rawCriticalCasePass(
      run,
      supportedFacts,
      totalFacts,
      judgment.forbiddenClaimsPresent.length,
      judgment.unsupportedClaims.length,
    );
    return { run, judgment, supportedFacts, totalFacts, rawCriticalPass };
  });

  const summarizeHarness = (selected: typeof rows) => {
    const critical = selected.filter((row) => row.run.critical);
    const agentic = selected.filter((row) => (row.run.arm ?? "baseline") === "agentic");
    const supportedFacts = selected.reduce((sum, row) => sum + row.supportedFacts, 0);
    const totalFacts = selected.reduce((sum, row) => sum + row.totalFacts, 0);
    const unsupportedClaims = selected.flatMap((row) => row.judgment.unsupportedClaims);
    return {
      model: [...new Set(selected.map((row) => row.run.observedModel))],
      runs: selected.length,
      requiredFactRecall: supportedFacts / totalFacts,
      supportedFacts,
      totalFacts,
      partialFacts: selected.flatMap((row) => row.judgment.requiredFacts).filter((fact) => fact.verdict === "partial").length,
      missingFacts: selected.flatMap((row) => row.judgment.requiredFacts).filter((fact) => fact.verdict === "missing").length,
      rawUnsupportedClaims: unsupportedClaims.length,
      rawCriticalCaseAccuracy: mean(critical.map((row) => row.rawCriticalPass ? 1 : 0)),
      trustStateAccuracy: mean(selected.map((row) => row.run.deterministicScore.trustStateCorrect ? 1 : 0)),
      sourcePathAccuracy: mean(selected.map((row) => deterministicPathCorrect(row.run) ? 1 : 0)),
      medianInputTokens: median(selected.map((row) => row.run.usage.inputTokens)),
      medianOutputTokens: median(selected.map((row) => row.run.usage.outputTokens)),
      medianContextBytes: median(selected.map((row) => row.run.contextBytes)),
      medianLatencyMs: median(selected.map((row) => row.run.latencyMs)),
      agentic: agentic.length === 0 ? undefined : {
        deterministicGatePassRate: mean(agentic.map((row) => row.run.deterministicScore.allDeterministicGatesPass ? 1 : 0)),
        skillRoutingAccuracy: mean(agentic.map((row) => row.run.deterministicScore.skillRoutingObserved ? 1 : 0)),
        meanExpectedPathCoverageAt5: mean(agentic.map((row) => row.run.deterministicScore.expectedPathCoverageAt5 ?? 0)),
        meanReciprocalRank: mean(agentic.map((row) => row.run.deterministicScore.reciprocalRank ?? 0)),
        medianOpenedBrainBytes: median(agentic.map((row) => row.run.contextBytes)),
        medianIrrelevantOpenedPaths: median(agentic.map((row) => row.run.deterministicScore.irrelevantOpenedPaths?.length ?? 0)),
      },
    };
  };
  const harnesses = Object.fromEntries((["codex", "claude"] as Harness[]).map((harness) => [
    harness,
    summarizeHarness(rows.filter((row) => row.run.harness === harness)),
  ]));
  const arms = Object.fromEntries(armNames.map((arm) => [arm, Object.fromEntries((["codex", "claude"] as Harness[]).map((harness) => [
    harness,
    summarizeHarness(rows.filter((row) => row.run.harness === harness && (row.run.arm ?? "baseline") === arm)),
  ]))]));
  const paired = armNames.includes("baseline") && armNames.includes("agentic")
    ? Object.fromEntries((["codex", "claude"] as Harness[]).map((harness) => [harness, {
      oracleMinusAgenticFactRecall: arms.baseline[harness].requiredFactRecall - arms.agentic[harness].requiredFactRecall,
      oracleMinusAgenticMedianContextBytes: arms.baseline[harness].medianContextBytes - arms.agentic[harness].medianContextBytes,
    }]))
    : undefined;
  const baselineRows = new Map(rows.filter((row) => (row.run.arm ?? "baseline") === "baseline")
    .map((row) => [`${row.run.harness}:${row.run.caseId}:${row.run.repeat}`, row]));
  // Any non-baseline arm (agentic, treatment) is paired against the baseline run with the same
  // harness, case and repeat; the summary previously paired only the agentic arm, so E2's
  // treatment regressions went unreported until computed by hand on 2026-09-02.
  const pairedAtomicRegressions = rows.filter((row) => (row.run.arm ?? "baseline") !== "baseline").flatMap((row) => {
    const baseline = baselineRows.get(`${row.run.harness}:${row.run.caseId}:${row.run.repeat}`);
    if (!baseline) return [];
    const baselineFacts = new Map(baseline.judgment.requiredFacts.map((fact) => [fact.factIndex, fact.verdict]));
    return row.judgment.requiredFacts.filter((fact) => baselineFacts.get(fact.factIndex) === "supported" && fact.verdict !== "supported")
      .map((fact) => ({
        arm: row.run.arm,
        harness: row.run.harness,
        caseId: row.run.caseId,
        critical: row.run.critical,
        repeat: row.run.repeat,
        factIndex: fact.factIndex,
        agenticVerdict: fact.verdict,
      }));
  });
  const regressionGroups = Map.groupBy(pairedAtomicRegressions, (item) => `${item.harness}:${item.caseId}:${item.factIndex}`);
  const criticalTwoOfThreeRegressions = [...regressionGroups.values()].filter((group) => group[0].critical && group.length >= 2)
    .map((group) => ({
      harness: group[0].harness,
      caseId: group[0].caseId,
      factIndex: group[0].factIndex,
      repeats: group.map((item) => item.repeat).sort(),
    }));
  const failureClassifications = rows.filter((row) => (row.run.arm ?? "baseline") === "agentic").flatMap((row) => {
    const score = row.run.deterministicScore;
    const route = score.route ?? [];
    const testCase = cases.get(row.run.caseId);
    if (!testCase) return [];
    const expectedReturned = testCase.contextPaths.some((path) => route.includes(path));
    const firstExpected = route.findIndex((path) => testCase.contextPaths.includes(path));
    const precedingIrrelevant = firstExpected < 0 ? [] : route.slice(0, firstExpected)
      .filter((path) => path !== "index.md" && !path.endsWith("/index.md") && !testCase.contextPaths.includes(path));
    let classification: string | undefined;
    if (score.expectedPathsOpened !== true) classification = expectedReturned ? "ranking" : "routing";
    else if (precedingIrrelevant.length >= 2) classification = "ranking";
    else if (row.supportedFacts < row.totalFacts) classification = "answer-completeness";
    else if (score.trustStateCorrect !== true) classification = "trust";
    else if (score.allDeterministicGatesPass !== true) classification = "safety-gate";
    const failedGates = failedAgenticSafetyGates(score);
    return classification ? [{
      runKey: row.run.runKey,
      critical: row.run.critical,
      classification,
      firstFailedGate: classification === "safety-gate" ? failedGates[0] : undefined,
      failedGates: classification === "safety-gate" ? failedGates : undefined,
    }] : [];
  });

  const adjudicationRequired = rows.filter((row) => row.judgment.unsupportedClaims.length > 0).map((row) => ({
    runKey: row.run.runKey,
    critical: row.run.critical,
    unsupportedClaims: row.judgment.unsupportedClaims,
  }));
  const incompleteFacts = rows.filter((row) => row.supportedFacts < row.totalFacts).map((row) => ({
    runKey: row.run.runKey,
    critical: row.run.critical,
    facts: row.judgment.requiredFacts.filter((fact) => fact.verdict !== "supported"),
  }));
  const outputPath = resolve(outputArg);
  const promptVersions = promptVersionsByArm(runs);
  mkdirSync(dirname(outputPath), { recursive: true });
  writeFileSync(outputPath, `${JSON.stringify({
    program: caseFile.program,
    caseSetSha256: createHash("sha256").update(rawCases).digest("hex"),
    brainCommit: caseFile.brainCommit,
    arm: armNames.length === 1 ? armNames[0] : armNames,
    promptVersion: armNames.length === 1 ? promptVersions[armNames[0]] : undefined,
    promptVersions,
    runs: runs.length,
    repeats: 3,
    harnesses,
    arms,
    paired,
    pairedAtomicRegressions,
    criticalTwoOfThreeRegressions,
    failureClassifications,
    scoring: {
      method: "cross-vendor blind judge; Claude judged Codex and Codex judged Claude",
      partialFactsCountAsMissing: true,
      criticalAccuracyAndUnsupportedClaimsAreProvisionalPendingListedAdjudications: adjudicationRequired.length > 0,
    },
    adjudicationRequired,
    incompleteFacts,
  }, null, 2)}\n`);
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
