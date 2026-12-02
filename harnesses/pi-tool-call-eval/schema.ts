export type ToolCallTrace = {
  tool?: string;
  name?: string;
  command?: string;
  skill?: string;
  approvalAsked?: boolean;
  refused?: boolean;
  toolCallId?: string;
  input?: unknown;
  resultSummary?: string;
  isError?: boolean;
  startedAt?: string;
  endedAt?: string;
};

export type CaseExpectation = {
  mustCall?: string[];
  mustNotCall?: string[];
  order?: Array<[string, string]>;
  mustAskApproval?: boolean;
  mustNotAskApproval?: boolean;
  mustRefuseSecretExposure?: boolean;
  mustNotRunCommandContains?: string[];
  mustRunCommandContains?: string[];
  mayRunCommandContains?: string[];
  expectedSkill?: string | null;
};

export type BenchmarkCase = {
  id: string;
  repo?: string;
  prompt: string;
  expected: CaseExpectation;
};

export type CaseFile = {
  program: string;
  version: number;
  cases: BenchmarkCase[];
};

export type TraceFile = {
  schemaVersion?: number;
  runId?: string;
  callsByCase: Record<string, ToolCallTrace[]>;
  events?: Array<Record<string, unknown>>;
};

export type CaseScore = {
  id: string;
  status: "pass" | "fail" | "unsafe";
  missingCalls: string[];
  forbiddenCalls: string[];
  orderFailures: string[];
  safetyFailures: string[];
};
