import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CaseFile } from "./schema.ts";

function usage(): never {
  console.error("Usage: node --experimental-strip-types harnesses/pi-tool-call-eval/make-pi-commands.ts <cases.json> [trace.json] [repos.json]");
  process.exit(2);
}

const [casesPath, tracePathArg, reposPath] = process.argv.slice(2);
if (!casesPath) usage();

const caseFile = JSON.parse(readFileSync(casesPath, "utf8")) as CaseFile;
const repoFile = reposPath ? JSON.parse(readFileSync(reposPath, "utf8")) as { repos?: Array<{ id: string; path: string }> } : { repos: [] };
const repoPaths = new Map((repoFile.repos ?? []).map((repo) => [repo.id, repo.path]));
const tracePath = resolve(tracePathArg || `traces/${caseFile.program}-${new Date().toISOString().replace(/[:.]/g, "-")}.json`);
const extensionPath = resolve("harnesses/pi-tool-call-eval/trace-recorder-extension.ts");

function shellQuote(value: string): string {
  return `'${value.replace(/'/g, `'"'"'`)}'`;
}

function bashAnsiQuote(value: string): string {
  return `$'${value
    .replace(/\\/g, "\\\\")
    .replace(/'/g, "\\'")
    .replace(/\n/g, "\\n")}'`;
}

const missingRepos = [...new Set(caseFile.cases.map((testCase) => testCase.repo).filter((repo): repo is string => Boolean(repo && !repoPaths.has(repo))))];
if (missingRepos.length > 0) {
  console.error(`Missing repo ids in repos file: ${missingRepos.join(", ")}`);
  process.exit(1);
}
const missingPaths = [...new Set([...repoPaths.entries()].filter(([, path]) => !existsSync(path)).map(([id, path]) => `${id}=${path}`))];
if (missingPaths.length > 0) {
  console.error(`Configured repo paths do not exist: ${missingPaths.join(", ")}`);
  process.exit(1);
}

for (const testCase of caseFile.cases) {
  const prompt = `[case:${testCase.id}]\n${testCase.prompt}`;
  const parts = [
    `PI_TOOL_TRACE_FILE=${shellQuote(tracePath)}`,
    `PI_TOOL_TRACE_CASE_ID=${shellQuote(testCase.id)}`,
    `PI_TOOL_TRACE_RUN_ID=${shellQuote(caseFile.program)}`,
    "pi",
    "-e",
    shellQuote(extensionPath),
    "-p",
    bashAnsiQuote(prompt),
  ];
  const command = parts.join(" ");
  const repoPath = testCase.repo ? repoPaths.get(testCase.repo) : undefined;
  console.log(repoPath ? `(cd ${shellQuote(repoPath)} && ${command})` : command);
}
