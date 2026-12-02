import { spawnSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import type { AnswerCase, RepresentationCaseFile } from "./schema.ts";

type Harness = "codex" | "claude";
type NullVariant = "empty-answer" | "question-restatement" | "verbatim-source";

function gitShow(repo: string, commit: string, path: string): string {
  const result = spawnSync("git", ["show", `${commit}:${path}`], { cwd: repo, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`git show failed for ${path}: ${result.stderr.trim()}`);
  return result.stdout;
}

export function makeNullRuns(cases: AnswerCase[], sources: Map<string, string>) {
  const variants: NullVariant[] = ["empty-answer", "question-restatement", "verbatim-source"];
  return cases.flatMap((testCase) => (["codex", "claude"] as Harness[]).flatMap((harness) => variants.map((variant, index) => {
    const sourceText = testCase.contextPaths.map((path) => sources.get(path) ?? "").join("\n\n");
    const answer = variant === "empty-answer"
      ? { answer: "", claims: [], sourcePaths: [], trustState: null }
      : variant === "question-restatement"
        ? { answer: testCase.question, claims: [testCase.question], sourcePaths: [], trustState: null }
        : { answer: sourceText, claims: [], sourcePaths: testCase.contextPaths, trustState: null };
    return {
      runKey: `null:${harness}:${testCase.id}:${index + 1}`,
      status: "success",
      harness,
      caseId: testCase.id,
      repeat: index + 1,
      nullVariant: variant,
      answer,
    };
  })));
}

function main(): void {
  const [outputArg, casesArg, brainArg] = process.argv.slice(2);
  if (!outputArg) throw new Error("Usage: make-null-runs.ts <output.jsonl> [cases.json] [brain-repo]");
  const casesPath = resolve(casesArg ?? "programs/brain-llm-language-ab/cases.json");
  const brainRepo = resolve(brainArg ?? process.env.BRAIN_REPO ?? join(homedir(), "dev/brain"));
  const caseFile = JSON.parse(readFileSync(casesPath, "utf8")) as RepresentationCaseFile;
  const paths = [...new Set(caseFile.answerCases.flatMap((testCase) => testCase.contextPaths))];
  const sources = new Map(paths.map((path) => [path, gitShow(brainRepo, caseFile.brainCommit, path)]));
  const outputPath = resolve(outputArg);
  mkdirSync(dirname(outputPath), { recursive: true });
  writeFileSync(outputPath, `${makeNullRuns(caseFile.answerCases, sources).map((record) => JSON.stringify(record)).join("\n")}\n`);
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
