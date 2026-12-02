export type RepresentationClass = "architecture" | "fact" | "relationship" | "trust";

export type AnswerCase = {
  id: string;
  class: RepresentationClass;
  question: string;
  contextPaths: string[];
  requiredFacts: string[];
  forbiddenClaims?: string[];
  expectedTrust?: string;
  critical: boolean;
};

export type RetrievalCase = {
  id: string;
  class: RepresentationClass;
  question: string;
  expectedPaths: string[];
  rgTerms: string[];
};

export type RepresentationCaseFile = {
  program: "brain-llm-language-ab" | "brain-llm-representation-v3";
  version: number;
  frozenAt: string;
  status: "frozen-before-baseline" | "sealed-before-treatment";
  brainCommit: string;
  selectedPaths: string[];
  answerCases: AnswerCase[];
  retrievalCases: RetrievalCase[];
};

export function isRunnableCaseStatus(value: unknown): value is RepresentationCaseFile["status"] {
  return value === "frozen-before-baseline" || value === "sealed-before-treatment";
}
