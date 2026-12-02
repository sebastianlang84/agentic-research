import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";

type Harness = "codex" | "claude";

type OverheadRun = {
  runKey: string;
  status: string;
  harness: Harness;
  caseId: string;
  repeat: number;
  brainCommit: string;
  caseSetSha256: string;
  harnessVersion: string;
  requestedModel: string;
  promptVersion: number;
  contextMode?: "full" | "empty";
  contextBytes: number;
  usage: { inputTokens: number | null };
};

type OverheadPair = {
  harness: Harness;
  caseId: string;
  harnessVersion: string;
  requestedModel: string;
  baselineRepeats: number;
  emptyRepeats: number;
  medianBaselineInputTokens: number;
  medianEmptyInputTokens: number;
  marginalContextTokens: number;
  baselineContextBytes: number;
  marginalShareOfBaseline: number;
  measurementStatus: "nonnegative" | "negative-provider-marginal";
  fifteenPercentTotalReductionReachableByDeletingAllContext: boolean;
};

function median(values: number[]): number {
  if (values.length === 0) throw new Error("median requires at least one value");
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
}

function inputTokens(run: OverheadRun): number {
  const value = run.usage.inputTokens;
  if (value === null || !Number.isFinite(value)) throw new Error(`${run.runKey}: missing input tokens`);
  return value;
}

function sameValue(runs: OverheadRun[], field: keyof OverheadRun, label: string): unknown {
  const values = new Set(runs.map((run) => run[field]));
  if (values.size !== 1) throw new Error(`${label} mismatch: ${[...values].join(", ")}`);
  return [...values][0];
}

export function summarizeOverhead(baselineInput: OverheadRun[], emptyInput: OverheadRun[]) {
  const baseline = baselineInput.filter((run) => run.status === "success" && run.contextMode !== "empty");
  const empty = emptyInput.filter((run) => run.status === "success" && run.contextMode === "empty");
  if (baseline.length === 0) throw new Error("no successful baseline runs");

  sameValue(baseline, "brainCommit", "baseline brain commit");
  sameValue(baseline, "caseSetSha256", "baseline case set");
  const groups = new Map<string, OverheadRun[]>();
  for (const run of baseline) {
    const key = `${run.harness}:${run.caseId}`;
    groups.set(key, [...(groups.get(key) ?? []), run]);
  }

  const pairs: OverheadPair[] = [...groups.entries()].map(([key, fullRuns]) => {
    const [harness, caseId] = key.split(":") as [Harness, string];
    const emptyRuns = empty.filter((run) => run.harness === harness && run.caseId === caseId);
    if (emptyRuns.length === 0) throw new Error(`${key}: missing empty control`);
    const combined = [...fullRuns, ...emptyRuns];
    const harnessVersion = String(sameValue(combined, "harnessVersion", `${key} harness version`));
    const requestedModel = String(sameValue(combined, "requestedModel", `${key} requested model`));
    sameValue(combined, "brainCommit", `${key} brain commit`);
    sameValue(combined, "caseSetSha256", `${key} case set`);
    sameValue(combined, "promptVersion", `${key} prompt version`);
    const medianBaselineInputTokens = median(fullRuns.map(inputTokens));
    const medianEmptyInputTokens = median(emptyRuns.map(inputTokens));
    const marginalContextTokens = medianBaselineInputTokens - medianEmptyInputTokens;
    const baselineContextBytes = median(fullRuns.map((run) => run.contextBytes));
    const marginalShareOfBaseline = marginalContextTokens / medianBaselineInputTokens;
    return {
      harness,
      caseId,
      harnessVersion,
      requestedModel,
      baselineRepeats: fullRuns.length,
      emptyRepeats: emptyRuns.length,
      medianBaselineInputTokens,
      medianEmptyInputTokens,
      marginalContextTokens,
      baselineContextBytes,
      marginalShareOfBaseline,
      measurementStatus: marginalContextTokens < 0 ? "negative-provider-marginal" : "nonnegative",
      fifteenPercentTotalReductionReachableByDeletingAllContext: marginalShareOfBaseline >= 0.15,
    };
  }).sort((a, b) => a.harness.localeCompare(b.harness) || a.caseId.localeCompare(b.caseId));

  const harnesses = Object.fromEntries((["codex", "claude"] as Harness[]).map((harness) => {
    const selected = pairs.filter((pair) => pair.harness === harness);
    if (selected.length === 0) return [harness, null];
    return [harness, {
      cases: selected.length,
      medianBaselineInputTokens: median(selected.map((pair) => pair.medianBaselineInputTokens)),
      medianEmptyInputTokens: median(selected.map((pair) => pair.medianEmptyInputTokens)),
      medianMarginalContextTokens: median(selected.map((pair) => pair.marginalContextTokens)),
      medianMarginalShareOfBaseline: median(selected.map((pair) => pair.marginalShareOfBaseline)),
      observedMedianTotalReductionWithEmptyContext: 1 - median(selected.map((pair) => pair.medianEmptyInputTokens))
        / median(selected.map((pair) => pair.medianBaselineInputTokens)),
      negativeMarginalCases: selected.filter((pair) => pair.measurementStatus === "negative-provider-marginal").length,
      casesWhereFifteenPercentIsReachable: selected.filter((pair) => pair.fifteenPercentTotalReductionReachableByDeletingAllContext).length,
    }];
  }));

  return {
    method: "median full-context input tokens across baseline repeats minus matching empty-context input tokens",
    baselineBrainCommit: String(sameValue(baseline, "brainCommit", "baseline brain commit")),
    caseSetSha256: String(sameValue(baseline, "caseSetSha256", "baseline case set")),
    pairs,
    harnesses,
  };
}

function readJsonl(path: string): OverheadRun[] {
  return readFileSync(path, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line) as OverheadRun);
}

function main(): void {
  const [baselineArg, emptyArg, outputArg] = process.argv.slice(2);
  if (!baselineArg || !emptyArg || !outputArg) {
    throw new Error("Usage: summarize-overhead.ts <baseline-runs.jsonl> <empty-context-runs.jsonl> <summary.json>");
  }
  const summary = summarizeOverhead(readJsonl(resolve(baselineArg)), readJsonl(resolve(emptyArg)));
  const outputPath = resolve(outputArg);
  mkdirSync(dirname(outputPath), { recursive: true });
  writeFileSync(outputPath, `${JSON.stringify(summary, null, 2)}\n`);
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
