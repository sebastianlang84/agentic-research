import { homedir } from "node:os";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import type { RepresentationCaseFile } from "../brain-llm-language-ab/schema.ts";
import {
  answerFromClaudeStdout,
  createSnapshot,
  removeUnexecutedFallbackOpens,
  scoreTrace,
  validateAnswer,
} from "./run.ts";
import { normalizeClaudeTrace, normalizeCodexTrace } from "./trace.ts";
const HOME = homedir();

function sha256(value: string | Buffer): string {
  return createHash("sha256").update(value).digest("hex");
}

function main(): void {
  const [inputArg, outputArg, casesArg, brainArg] = process.argv.slice(2);
  if (!inputArg || !outputArg) {
    throw new Error("Usage: reprocess.ts <raw-runs.jsonl> <output.jsonl> [cases.json] [brain-repo]");
  }
  const inputPath = resolve(inputArg);
  const outputPath = resolve(outputArg);
  if (inputPath === outputPath || existsSync(outputPath)) throw new Error("Output must be a new file");
  const casesPath = resolve(casesArg ?? "programs/brain-llm-representation-v3/visible-cases.json");
  const brainRepo = resolve(brainArg ?? HOME + "/dev/brain");
  const caseFile = JSON.parse(readFileSync(casesPath, "utf8")) as RepresentationCaseFile;
  const cases = new Map(caseFile.answerCases.map((testCase) => [testCase.id, testCase]));
  const inputBytes = readFileSync(inputPath);
  const records = inputBytes.toString("utf8").split("\n").filter(Boolean)
    .map((line) => JSON.parse(line) as Record<string, unknown>);
  const successfulKeys = records.filter((record) => record.status === "success").map((record) => String(record.runKey));
  if (new Set(successfulKeys).size !== successfulKeys.length) throw new Error("Duplicate successful run keys");
  const snapshot = createSnapshot(brainRepo, caseFile.brainCommit);
  try {
    const postprocessorSha256 = sha256(readFileSync(new URL(import.meta.url)));
    const postprocessRunSha256 = sha256(readFileSync(new URL("./run.ts", import.meta.url)));
    const postprocessTraceSha256 = sha256(readFileSync(new URL("./trace.ts", import.meta.url)));
    const output = records.map((record) => {
      if (record.status !== "success") return record;
      if (record.brainCommit !== snapshot.commit) throw new Error(`${String(record.runKey)}: Brain commit mismatch`);
      const testCase = cases.get(String(record.caseId));
      if (!testCase) throw new Error(`${String(record.runKey)}: unknown case`);
      if (!Array.isArray(record.rawTrace)) throw new Error(`${String(record.runKey)}: raw trace missing`);
      const stdout = record.rawTrace.map((event) => JSON.stringify(event)).join("\n");
      const parsed = record.harness === "claude"
        ? normalizeClaudeTrace(stdout, { cwd: HOME + "/dev/brain" })
        : normalizeCodexTrace(stdout, { cwd: HOME + "/dev/brain" });
      const trace = removeUnexecutedFallbackOpens(parsed, snapshot);
      const answer = record.harness === "claude"
        ? answerFromClaudeStdout(stdout, trace)
        : validateAnswer(record.answer);
      const deterministicScore = scoreTrace(testCase, answer, trace, snapshot);
      return {
        ...record,
        answer,
        trace,
        deterministicScore,
        contextBytes: deterministicScore.openedBrainBytes,
        postprocessedAt: new Date().toISOString(),
        postprocessorSha256,
        postprocessRunSha256,
        postprocessTraceSha256,
        sourceRecordSha256: sha256(JSON.stringify(record)),
      };
    });
    writeFileSync(outputPath, `${output.map((record) => JSON.stringify(record)).join("\n")}\n`);
    console.error(JSON.stringify({
      input: inputPath,
      output: outputPath,
      records: records.length,
      successful: successfulKeys.length,
      sourceSha256: sha256(inputBytes),
      postprocessorSha256,
      postprocessRunSha256,
      postprocessTraceSha256,
      brainCommit: snapshot.commit,
      brainTree: snapshot.tree,
    }));
  } finally {
    rmSync(snapshot.root, { recursive: true, force: true });
  }
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
