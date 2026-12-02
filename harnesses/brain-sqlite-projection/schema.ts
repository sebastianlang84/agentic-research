export type StructuredQueryKind =
  | "field-filter"
  | "tag"
  | "cites-resource"
  | "links-to"
  | "has-open-questions"
  | "has-stale-after";

export type StructuredCase = {
  id: string;
  kind: StructuredQueryKind;
  params?: Record<string, string | boolean>;
  expectedPaths: string[];
};

export type IntegrityGate = {
  id: string;
  requirement: string;
  acceptance: string;
};

export type ProjectionCaseFile = {
  program: "brain-sqlite-projection";
  version: number;
  frozenAt: string;
  status: "frozen-before-implementation";
  k: number;
  repeats: number;
  regressionCaseFile: string;
  regressionCaseSha256: string;
  evaluationCaseFile: string;
  evaluationCaseSha256: string;
  structuredCases: StructuredCase[];
  integrityGates: IntegrityGate[];
};

export type ParsedConcept = {
  path: string;
  type?: string;
  status?: string;
  generatedBy?: string;
  staleAfter?: string;
  tags: string[];
  resources: string[];
  links: string[];
  humanVerified: boolean;
  hasOpenQuestions: boolean;
};
