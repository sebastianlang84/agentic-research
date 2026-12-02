import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { executeStructuredCase, loadConcepts } from "./run.ts";

test("loads structured Brain fields and answers frozen query shapes", () => {
  const root = mkdtempSync(join(tmpdir(), "brain-projection-"));
  mkdirSync(join(root, "decisions"));
  writeFileSync(join(root, "decisions", "a.md"), `---
type: Decision
title: A
description: A decision.
tags: [brain, retrieval]
generated: {by: codex/test, at: 2026-08-25T00:00:00+02:00}
sources:
  - id: source
    resource: /source/a
    title: Source A
verified:
  - {by: human:wasti, at: 2026-08-25T00:00:00+02:00, sha256: abc}
status: draft
---

# A

[B](b.md)

## Open questions

- One?
`);
  writeFileSync(join(root, "decisions", "b.md"), `---
type: Decision
title: B
description: Another decision.
tags: [brain]
generated: {by: claude/test, at: 2026-08-25T00:00:00+02:00}
stale_after: 2026-09-01T00:00:00+02:00
status: stable
---

# B
`);
  const concepts = loadConcepts(root);
  assert.equal(concepts.length, 2);
  assert.deepEqual(executeStructuredCase(concepts, {
    id: "tag",
    kind: "tag",
    params: { tag: "retrieval" },
    expectedPaths: [],
  }), ["decisions/a.md"]);
  assert.deepEqual(executeStructuredCase(concepts, {
    id: "links",
    kind: "links-to",
    params: { path: "decisions/b.md" },
    expectedPaths: [],
  }), ["decisions/a.md"]);
  assert.deepEqual(executeStructuredCase(concepts, {
    id: "verified",
    kind: "field-filter",
    params: { humanVerified: true },
    expectedPaths: [],
  }), ["decisions/a.md"]);
  assert.deepEqual(executeStructuredCase(concepts, {
    id: "stale",
    kind: "has-stale-after",
    expectedPaths: [],
  }), ["decisions/b.md"]);
});
