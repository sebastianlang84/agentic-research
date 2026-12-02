export type RetrievalClass = "exact" | "semantic" | "relationship" | "architecture";

export type BrainRetrievalCase = {
  id: string;
  class: RetrievalClass;
  question: string;
  expectedPaths: string[];
  rgTerms: string[];
};

export type BrainRetrievalCaseFile = {
  program: "brain-retrieval-codemap-vs-rg";
  version: number;
  frozenAt: string;
  status: "frozen-before-first-run";
  k: number;
  candidateLimit: number;
  cases: BrainRetrievalCase[];
};

export type ToolRun = {
  paths: string[];
  latencyMs: number;
  outputBytes: number;
};

export type RankingScore = {
  ranks: Record<string, number | null>;
  recallAtK: number;
  reciprocalRankAtK: number;
  top1: number;
};
