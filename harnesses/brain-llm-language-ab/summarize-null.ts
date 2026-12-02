import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";

type NullVariant = "empty-answer" | "question-restatement" | "verbatim-source";
type NullRun = { runKey: string; status: string; harness: string; caseId: string; nullVariant: NullVariant };
type Fact = { factIndex: number; verdict: "supported" | "partial" | "missing" };
type Judgment = { runKey: string; requiredFacts: Fact[] };
type Batch = { status: string; judgedHarness: string; judgeHarness: string; judgments: Judgment[] };

function ratio(numerator: number, denominator: number): number {
  if (denominator === 0) throw new Error("cannot score an empty judgment set");
  return numerator / denominator;
}

export function summarizeNull(runInput: NullRun[], batchInput: Batch[]) {
  const runs = new Map(runInput.filter((run) => run.status === "success").map((run) => [run.runKey, run]));
  const rows = batchInput.filter((batch) => batch.status === "success").flatMap((batch) => batch.judgments.map((judgment) => {
    const run = runs.get(judgment.runKey);
    if (!run) throw new Error(`missing null run for ${judgment.runKey}`);
    return { ...run, judgeHarness: batch.judgeHarness, facts: judgment.requiredFacts };
  }));
  const variantNames: NullVariant[] = ["empty-answer", "question-restatement", "verbatim-source"];
  const variants = Object.fromEntries(variantNames.map((variant) => {
    const selected = rows.filter((row) => row.nullVariant === variant);
    const facts = selected.flatMap((row) => row.facts);
    const supported = facts.filter((fact) => fact.verdict === "supported").length;
    const partial = facts.filter((fact) => fact.verdict === "partial").length;
    return [variant, {
      responses: selected.length,
      supportedFacts: supported,
      partialFacts: partial,
      totalFacts: facts.length,
      requiredFactRecall: ratio(supported, facts.length),
    }];
  }));
  const verbatimRecall = variants["verbatim-source"].requiredFactRecall;
  return {
    method: "three degenerate responses per case scored by the existing cross-vendor judge",
    variants,
    byJudge: Object.fromEntries(["codex", "claude"].map((judgeHarness) => {
      const selected = rows.filter((row) => row.judgeHarness === judgeHarness && row.nullVariant === "verbatim-source");
      const facts = selected.flatMap((row) => row.facts);
      return [judgeHarness, {
        verbatimSourceResponses: selected.length,
        verbatimSourceRequiredFactRecall: facts.length === 0
          ? null
          : ratio(facts.filter((fact) => fact.verdict === "supported").length, facts.length),
      }];
    })),
    threshold: { verbatimSourceRequiredFactRecall: 0.9 },
    decision: verbatimRecall >= 0.9 ? "rewrite-judge-before-baseline" : "judge-passes-null-calibration",
  };
}

function readJsonl<T>(path: string): T[] {
  return readFileSync(path, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line) as T);
}

function main(): void {
  const [runsArg, judgmentsArg, outputArg] = process.argv.slice(2);
  if (!runsArg || !judgmentsArg || !outputArg) {
    throw new Error("Usage: summarize-null.ts <null-runs.jsonl> <null-judgments.jsonl> <summary.json>");
  }
  const summary = summarizeNull(readJsonl(resolve(runsArg)), readJsonl(resolve(judgmentsArg)));
  const outputPath = resolve(outputArg);
  mkdirSync(dirname(outputPath), { recursive: true });
  writeFileSync(outputPath, `${JSON.stringify(summary, null, 2)}\n`);
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
