import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import type { RepresentationCaseFile } from "./schema.ts";

function nonEmpty(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

function requireUniqueNonEmpty(values: string[], label: string): void {
  if (!Array.isArray(values) || values.length === 0) throw new Error(`${label} must not be empty`);
  if (values.some((value) => !nonEmpty(value))) throw new Error(`${label} contains an empty value`);
  if (new Set(values).size !== values.length) throw new Error(`${label} contains duplicates`);
}

export function validateCaseFile(caseFile: RepresentationCaseFile): void {
  if (caseFile.program !== "brain-llm-language-ab" && caseFile.program !== "brain-llm-representation-v3") throw new Error("Unexpected program id");
  if (caseFile.status !== "frozen-before-baseline") throw new Error("Case file is not frozen before baseline");
  if (!nonEmpty(caseFile.brainCommit)) throw new Error("brainCommit is required");
  requireUniqueNonEmpty(caseFile.selectedPaths, "selectedPaths");
  if (!Array.isArray(caseFile.answerCases) || caseFile.answerCases.length === 0) throw new Error("answerCases must not be empty");
  if (!Array.isArray(caseFile.retrievalCases) || caseFile.retrievalCases.length === 0) throw new Error("retrievalCases must not be empty");

  const selected = new Set(caseFile.selectedPaths);
  const ids = new Set<string>();
  for (const testCase of [...caseFile.answerCases, ...caseFile.retrievalCases]) {
    if (!nonEmpty(testCase.id) || ids.has(testCase.id)) throw new Error(`Invalid or duplicate case id: ${testCase.id}`);
    ids.add(testCase.id);
    if (!nonEmpty(testCase.question)) throw new Error(`${testCase.id}: question is required`);
  }

  for (const testCase of caseFile.answerCases) {
    requireUniqueNonEmpty(testCase.contextPaths, `${testCase.id}.contextPaths`);
    requireUniqueNonEmpty(testCase.requiredFacts, `${testCase.id}.requiredFacts`);
    for (const path of testCase.contextPaths) {
      if (!selected.has(path)) throw new Error(`${testCase.id}: context path is not selected: ${path}`);
    }
    if (caseFile.program === "brain-llm-representation-v3" && !nonEmpty(testCase.expectedTrust)) {
      throw new Error(`${testCase.id}: expectedTrust is required in v3`);
    }
  }

  for (const testCase of caseFile.retrievalCases) {
    requireUniqueNonEmpty(testCase.expectedPaths, `${testCase.id}.expectedPaths`);
    requireUniqueNonEmpty(testCase.rgTerms, `${testCase.id}.rgTerms`);
    for (const path of testCase.expectedPaths) {
      if (!selected.has(path)) throw new Error(`${testCase.id}: expected path is not selected: ${path}`);
    }
  }
}

function git(repo: string, args: string[]): Buffer {
  const result = spawnSync("git", args, { cwd: repo, encoding: null, maxBuffer: 32 * 1024 * 1024 });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`git ${args.join(" ")} failed: ${result.stderr.toString().trim()}`);
  return result.stdout;
}

function main(): void {
  const casesArg = process.argv[2];
  if (!casesArg) throw new Error("Usage: validate.ts <cases.json> [brain-repo]");
  const casesPath = resolve(casesArg);
  const brainRepo = resolve(process.argv[3] ?? process.env.BRAIN_REPO ?? resolve(homedir(), "dev/brain"));
  const raw = readFileSync(casesPath);
  const caseFile = JSON.parse(raw.toString("utf8")) as RepresentationCaseFile;
  validateCaseFile(caseFile);
  git(brainRepo, ["cat-file", "-e", `${caseFile.brainCommit}^{commit}`]);

  const files = caseFile.selectedPaths.map((path) => {
    const content = git(brainRepo, ["show", `${caseFile.brainCommit}:${path}`]);
    return { path, bytes: content.length, sha256: createHash("sha256").update(content).digest("hex") };
  });

  console.log(JSON.stringify({
    program: caseFile.program,
    version: caseFile.version,
    status: caseFile.status,
    frozenAt: caseFile.frozenAt,
    caseSetSha256: createHash("sha256").update(raw).digest("hex"),
    brainCommit: git(brainRepo, ["rev-parse", caseFile.brainCommit]).toString("utf8").trim(),
    answerCases: caseFile.answerCases.length,
    retrievalCases: caseFile.retrievalCases.length,
    selectedCorpusBytes: files.reduce((sum, file) => sum + file.bytes, 0),
    files,
  }, null, 2));
}

const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) main();
