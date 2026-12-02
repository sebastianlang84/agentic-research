export type MemoryKind = "fact" | "preference" | "decision" | "episode" | "artifact_ref" | "todo" | "progress_snapshot" | "handoff";
export type MemoryScope = "global" | "project" | "repo" | "session";

export type RuntimeContext = {
  cwd?: string;
  projectId?: string;
  repoPath?: string;
  sessionId?: string;
};

export type FixtureMemory = {
  id: string;
  kind: MemoryKind;
  scope: MemoryScope;
  title: string;
  summary: string;
  sessionId?: string;
  projectId?: string;
  repoPath?: string;
  tags?: string[];
};

export type RetrievalExpectation = {
  mustRetrieveIds: string[];
  maxRank: number;
  mustNotRetrieveIds?: string[];
  mustNotMissBecauseOfScope?: boolean;
};

export type RetrievalCase = {
  id: string;
  prompt: string;
  context: RuntimeContext;
  fixtureMemories: FixtureMemory[];
  expected: RetrievalExpectation;
};

export type RetrievalCaseFile = {
  program: string;
  version: number;
  cases: RetrievalCase[];
};

export type RetrievedMemory = FixtureMemory & {
  score: number;
  reasons: string[];
};

export type RetrievalCaseScore = {
  id: string;
  status: "pass" | "fail";
  retrievedIds: string[];
  missingIds: string[];
  forbiddenIds: string[];
  ranks: Record<string, number | null>;
  recallAtK: number;
  mrrAtK: number;
  scopeMismatchMiss: boolean;
  standingPreferenceMiss: boolean;
};
