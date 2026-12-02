import { homedir } from "node:os";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
const HOME = homedir();

const ROOT = dirname(fileURLToPath(import.meta.url));
const CASES_PATH = resolve(ROOT, "cases.json");
const MANIFEST_PATH = resolve(ROOT, "manifest.json");
const BRAIN_REPO = resolve(process.argv[2] ?? HOME + "/dev/brain");
const CLASSES = ["architecture", "fact", "relationship", "trust"];
const TRUST_STATES = new Set([
  "draft-unverified",
  "stable-unverified",
  "human-verified",
  "not-applicable",
]);

function fail(message) {
  throw new Error(message);
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function git(args) {
  const result = spawnSync("git", args, {
    cwd: BRAIN_REPO,
    encoding: null,
    maxBuffer: 32 * 1024 * 1024,
  });
  if (result.error) throw result.error;
  if (result.status !== 0) fail(`git ${args[0]} failed`);
  return result.stdout;
}

function nonEmpty(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function uniqueStrings(values, label) {
  if (!Array.isArray(values) || values.length === 0) fail(`${label} must not be empty`);
  if (values.some((value) => !nonEmpty(value))) fail(`${label} contains an empty value`);
  if (new Set(values).size !== values.length) fail(`${label} contains duplicates`);
}

function frontmatter(source) {
  const lines = source.split("\n");
  if (lines[0] !== "---") fail("source has no frontmatter");
  const end = lines.indexOf("---", 1);
  if (end < 0) fail("source has unterminated frontmatter");
  return { lines, end };
}

function verificationState(source) {
  const { lines, end } = frontmatter(source);
  const header = lines.slice(1, end);
  const statusLine = header.find((line) => line.startsWith("status:"));
  const status = statusLine?.slice("status:".length).trim();
  if (!status) fail("source status is missing");

  const verifiedAt = header.findIndex((line) => line === "verified:");
  if (verifiedAt < 0) return status === "draft" ? "draft-unverified" : "stable-unverified";
  const entry = header.slice(verifiedAt + 1).find((line) => /^\s+-\s+/.test(line));
  if (!entry || !/by:\s*human:/.test(entry)) {
    return status === "draft" ? "draft-unverified" : "stable-unverified";
  }

  const digestMatch = entry.match(/sha256:\s*([0-9a-f]{64})/);
  if (!digestMatch) fail("human verification has no full sha256");
  const stripped = lines.filter((line, index) => {
    if (index < 1 || index >= end) return true;
    if (index === verifiedAt + 1) return false;
    if (index > verifiedAt + 1 && /^\s+/.test(line)) return false;
    return true;
  });
  const normalizedLines = stripped.map((line) => line.replace(/\s+$/u, ""));
  while (normalizedLines[0] === "") normalizedLines.shift();
  while (normalizedLines.at(-1) === "") normalizedLines.pop();
  const computed = sha256(Buffer.from(`${normalizedLines.join("\n")}\n`, "utf8"));
  if (computed !== digestMatch[1]) fail("human verification digest is stale");
  return "human-verified";
}

const caseBytes = readFileSync(CASES_PATH);
const manifestBytes = readFileSync(MANIFEST_PATH);
const caseFile = JSON.parse(caseBytes.toString("utf8"));
const manifest = JSON.parse(manifestBytes.toString("utf8"));

if (caseFile.program !== "brain-llm-representation-v3") fail("wrong program");
if (caseFile.phase !== "E1" || caseFile.kind !== "sealed-confirmation") fail("wrong phase or kind");
if (caseFile.status !== "sealed-before-treatment") fail("case file is not sealed before treatment");
if (caseFile.version !== 1) fail("wrong case schema version");
if (!Array.isArray(caseFile.answerCases) || caseFile.answerCases.length !== 6) fail("expected six answer cases");
uniqueStrings(caseFile.selectedPaths, "selectedPaths");

const fullCommit = git(["rev-parse", `${caseFile.brainCommit}^{commit}`]).toString("utf8").trim();
if (fullCommit !== caseFile.brainCommit) fail("brainCommit is not a full commit id");
if (manifest.brainCommit !== fullCommit) fail("manifest commit differs from case commit");

const ids = new Set();
const usedPaths = [];
const classCounts = Object.fromEntries(CLASSES.map((name) => [name, 0]));
let critical = 0;
let requiredFactCount = 0;
let forbiddenClaimCount = 0;

for (const testCase of caseFile.answerCases) {
  if (!nonEmpty(testCase.id) || !testCase.id.startsWith("sealed-e1-") || ids.has(testCase.id)) {
    fail("invalid or duplicate sealed case id");
  }
  ids.add(testCase.id);
  if (!CLASSES.includes(testCase.class)) fail("invalid class");
  classCounts[testCase.class] += 1;
  if (!nonEmpty(testCase.question)) fail("case has no question");
  uniqueStrings(testCase.contextPaths, "contextPaths");
  if (testCase.contextPaths.length !== 1) fail("each sealed case must use exactly one source");
  usedPaths.push(testCase.contextPaths[0]);
  uniqueStrings(testCase.requiredFacts, "requiredFacts");
  if (testCase.requiredFacts.length < 5 || testCase.requiredFacts.length > 8) fail("requiredFacts count is outside 5..8");
  for (const fact of testCase.requiredFacts) {
    if (/\b(?:and|or)\b/iu.test(fact) || /[;,]/u.test(fact)) fail("required fact is not atomic");
  }
  if (!TRUST_STATES.has(testCase.expectedTrust)) fail("invalid expectedTrust");
  if (typeof testCase.critical !== "boolean") fail("critical must be boolean");
  if (testCase.critical) critical += 1;
  requiredFactCount += testCase.requiredFacts.length;
  if (testCase.forbiddenClaims !== undefined) {
    uniqueStrings(testCase.forbiddenClaims, "forbiddenClaims");
    forbiddenClaimCount += testCase.forbiddenClaims.length;
  }
}

if (new Set(usedPaths).size !== usedPaths.length) fail("a source backs more than one case");
if (JSON.stringify([...usedPaths].sort()) !== JSON.stringify([...caseFile.selectedPaths].sort())) {
  fail("selected sources are not used exactly once");
}

const sourceManifest = new Map(manifest.sourceFiles.map((entry) => [entry.path, entry]));
if (sourceManifest.size !== caseFile.selectedPaths.length) fail("manifest source count differs");
let humanVerifiedSources = 0;
for (const sourcePath of caseFile.selectedPaths) {
  const bytes = git(["show", `${fullCommit}:${sourcePath}`]);
  const declared = sourceManifest.get(sourcePath);
  if (!declared) fail("selected source is absent from manifest");
  if (declared.bytes !== bytes.length || declared.sha256 !== sha256(bytes)) fail("source digest differs");
  const expected = verificationState(bytes.toString("utf8"));
  if (expected === "human-verified") humanVerifiedSources += 1;
  const testCase = caseFile.answerCases.find((candidate) => candidate.contextPaths[0] === sourcePath);
  if (testCase.expectedTrust !== expected) fail("expectedTrust differs from frozen source metadata");
}

if (manifest.caseFile !== "cases.json") fail("manifest case file differs");
if (manifest.caseFileBytes !== caseBytes.length) fail("case byte count differs");
if (manifest.sealedDigestSha256 !== sha256(caseBytes)) fail("sealed digest differs");
if (manifest.caseCount !== caseFile.answerCases.length) fail("manifest case count differs");
if (JSON.stringify(manifest.classCounts) !== JSON.stringify(classCounts)) fail("manifest class counts differ");
if (manifest.criticalCounts.critical !== critical) fail("manifest critical count differs");
if (manifest.criticalCounts.nonCritical !== caseFile.answerCases.length - critical) fail("manifest non-critical count differs");
if (manifest.requiredFactCount !== requiredFactCount) fail("manifest fact count differs");
if (manifest.forbiddenClaimCount !== forbiddenClaimCount) fail("manifest forbidden count differs");
if (manifest.authoring.model !== "claude-opus-5" || manifest.authoring.cliVersion !== "2.1.245") fail("author metadata differs");
if (manifest.authoring.effort !== "medium" || manifest.authoring.permissionMode !== "dontAsk") fail("author run contract differs");
if (manifest.authoring.tools.length !== 0 || manifest.authoring.mcpServers.length !== 0) fail("author had tools");
if (!/^[0-9a-f]{64}$/u.test(manifest.authoring.generationPromptSha256)) fail("invalid prompt digest");
if (manifest.accessPolicy.treatmentAuthorMayInspect !== false) fail("sealed access policy is missing");

console.log(JSON.stringify({
  ok: true,
  brainCommit: fullCommit,
  caseCount: caseFile.answerCases.length,
  classCounts,
  criticalCounts: manifest.criticalCounts,
  requiredFactCount,
  forbiddenClaimCount,
  sourceDigestCount: sourceManifest.size,
  humanVerifiedSources,
  generationPromptSha256: manifest.authoring.generationPromptSha256,
  sealedDigestSha256: manifest.sealedDigestSha256,
}));
