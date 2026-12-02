// Stage 3 coding round: shapes returned by the backend under /api/coding.
// Every score, test result and evaluation here is computed on the server; the UI only displays them.

// Open-ended: the backend may add languages (e.g. mongodb); known ids are listed for editor hints.
export type CodingLanguageId = 'python' | 'javascript' | 'typescript' | 'java' | 'cpp' | 'c' | 'sql' | (string & {})

export interface CodingLanguageStatus {
  id: CodingLanguageId
  name: string
  monaco: string
  version: string | null
  available: boolean
  reason: string | null
  provider: string | null
  isolation: string | null
}

export interface CodingConfig {
  problem_count: number
  duration_minutes: number
  max_runs_per_problem: number
  scoring_weights: Record<string, number>
  runs_per_minute: number
  submits_per_minute: number
  submit_is_final: boolean
}

export type CodingSessionStatus = 'active' | 'completed' | 'expired' | 'abandoned'
export type CodingProblemStatus = 'active' | 'submitted' | 'skipped'

export interface CodingSessionProblemSummary {
  position: number
  problem_id: string
  title: string | null
  difficulty: string
  status: CodingProblemStatus
  language: string | null
  score: number | null
}

export interface CodingSessionView {
  session_id: string
  interview_id: string
  role_id: string
  role_name: string | null
  /** Whether Stage 1 (resume analysis) was part of this interview; drives the stage tracker. */
  resume_used?: boolean
  status: CodingSessionStatus
  level: string
  level_reason: string | null
  config: Partial<CodingConfig> & Record<string, unknown>
  current_position: number
  started_at: string
  deadline_at: string
  server_time: string
  completed_at: string | null
  problems: CodingSessionProblemSummary[]
  total_problems: number
  summary_available: boolean
}

export interface StartSessionResponse {
  session_token: string
  session: CodingSessionView
}

export interface CodingExample {
  input: unknown
  expected: unknown
  explanation?: string | null
}

export interface CodingSignature {
  function?: string
  params?: { name: string; type?: string }[]
  returns?: string
}

export interface CodingProblemLanguage {
  id: CodingLanguageId
  name: string
  monaco: string
  version: string | null
  starter_code: string
  function_name: string | null
}

export interface CodingDraft {
  language: CodingLanguageId | null
  code: string | null
  saved_at: string | null
}

export type TestStatus = 'passed' | 'wrong_answer' | 'runtime_error' | 'timeout' | 'memory_limit' | 'not_run' | string

export interface VisibleTestResult {
  index: number
  visibility: 'example'
  status: TestStatus
  passed: boolean
  input?: unknown
  expected?: unknown
  actual?: unknown
  error?: string | null
  message?: string | null
}

export interface HiddenTestResult {
  index: number
  visibility: 'hidden'
  status: TestStatus
  passed: boolean
  error?: string | null
}

export type TestResult = VisibleTestResult | HiddenTestResult

export interface ExecutionReport {
  status: string
  message: string | null
  provider: string | null
  isolation: string | null
  passed: number | null
  total: number | null
  visible_passed: number | null
  visible_total: number | null
  hidden_passed: number | null
  hidden_total: number | null
  wall_ms: number | null
  cpu_ms: number | null
  peak_memory_kb: number | null
  stdout?: string | null
  compile: { ok: boolean | null; output: string | null }
  tests: TestResult[]
}

export interface ComplexityBreakdown {
  status: string | null
  estimated_time: string | null
  expected_time: string | null
  expected_space: string | null
  method: string | null
  notes: string[]
}

export interface QualityBreakdown {
  score_10: number | null
  issues: string[]
  method?: string | null
}

export interface EvaluationFeedback {
  strengths: string[]
  weaknesses: string[]
  suggestions: string[]
  optimal_approach: string | null
  common_mistakes_for_this_problem: string[]
  evidence_note: string | null
}

export interface CodingEvaluation {
  score: number
  correctness_score: number | null
  efficiency_score: number | null
  quality_score: number | null
  breakdown: {
    weights?: Record<string, number>
    tests?: {
      passed: number | null
      total: number | null
      hidden_passed?: number | null
      hidden_total?: number | null
      timeouts?: number
      memory_limit?: number
      runtime_errors?: number
      wrong_answers?: number
    }
    complexity?: ComplexityBreakdown
    quality?: QualityBreakdown
    execution?: Record<string, unknown>
  } | null
  feedback: EvaluationFeedback | null
}

export interface SubmissionView {
  submission_id: string
  kind: 'run' | 'submit'
  language: string
  status: string
  created_at: string
  execution: ExecutionReport | null
  evaluation: CodingEvaluation | null
}

export interface CodingProblemView {
  problem_id: string
  title: string
  kind: 'function' | 'sql'
  difficulty: string
  interview_level: string | null
  estimated_minutes: number | null
  primary_topic: string | null
  topics: string[]
  statement: string
  description: string | null
  input_format: string | null
  output_format: string | null
  constraints: string | null
  time_limit_ms: number | null
  memory_limit_mb: number | null
  signature: CodingSignature | null
  sql_schema: unknown
  examples: CodingExample[]
  hidden_test_count: number
  attribution: unknown
  position: number
  status: CodingProblemStatus
  languages: CodingProblemLanguage[]
  draft: CodingDraft
  selection_reason: string[] | string | null
  adaptive_reason: string | null
  runs_used: number
  max_runs: number | null
  result?: SubmissionView
  optimal_approach?: string | null
  common_mistakes?: string[] | null
}

export interface NextInfo {
  completed: boolean
  position: number | null
  adaptive_reason?: string | null
  reason?: string | null
}

export interface RunResponse {
  submission_id: string
  execution: ExecutionReport
}

export interface SubmitResponse {
  submission_id: string
  execution: ExecutionReport
  evaluation: CodingEvaluation
  next: NextInfo
  optimal_approach: string | null
}

export interface SubmissionListItem {
  submission_id: string
  problem_id: string
  kind: 'run' | 'submit'
  language: string
  status: string
  created_at: string
  passed: number | null
  total: number | null
  score: number | null
}

export interface CodingSummaryProblem {
  position: number
  problem_id: string
  title: string | null
  difficulty: string
  primary_topic: string | null
  topics: string[]
  status: CodingProblemStatus
  language: string | null
  score: number
  tests_passed: number | null
  tests_total: number | null
  hidden_passed: number | null
  hidden_total: number | null
  execution_status: string | null
  complexity: string | null
  estimated_minutes: number | null
}

export interface CodingSummary {
  coding_score: number | null
  problems_attempted: number
  problems_completed: number
  problems_fully_solved: number
  test_success_rate: number | null
  language_proficiency: Record<string, { problems: number; average_score: number }>
  skill_performance: Record<string, { score: number; problems: number; topic_id?: string }>
  weak_areas: string[]
  strong_areas: string[]
  /** Topics only covered by skipped problems: no evidence, so neither weak nor strong. */
  not_assessed_areas?: string[]
  complexity_understanding: { assessed: number; met_expected: number; rate: number | null; note?: string } | null
  code_quality: { average_score_10: number | null; method?: string; note?: string } | null
  time_management: {
    minutes_per_problem: number[]
    total_minutes: number | null
    estimated_minutes: number | null
    time_limit_minutes: number | null
    ended_by: string | null
  } | null
  recommended_practice: { problem_id: string; title: string; difficulty: string; topics: string[] }[]
  problems: CodingSummaryProblem[]
  level: { start: string | null; reason: string | null } | null
}

export interface CodingResults {
  status: CodingSessionStatus
  summary: CodingSummary
}

export interface StoredCodingSession {
  session_id: string
  token: string
}
