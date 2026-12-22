export interface Evaluation {
  score: number
  feedback: string
  strengths: string[]
  weaknesses: string[]
  nextQuestion?: string
  difficulty?: 'Easy' | 'Medium' | 'Hard' | string
  difficultyShift?: 'increased' | 'decreased' | 'unchanged'
  /** Factually wrong statements found by the AI evaluator. */
  misconceptions?: string[]
  /** Important concepts the answer omitted. */
  missingConcepts?: string[]
  /** 'llm' = local AI evaluation; 'heuristic_fallback' = keyword heuristic used because the AI was unavailable. */
  evaluationSource?: 'llm' | 'heuristic_fallback' | 'legacy' | string
  raw?: string
}

export interface ChatMessage {
  id: string
  type: 'question' | 'answer' | 'evaluation'
  content: string
  timestamp: number
  difficulty?: string
  evaluation?: Evaluation
}

export interface InterviewSession {
  id: string
  candidateName: string
  role: string
  topic?: string
  difficulty?: string
  currentDifficulty?: string
  previousDifficulty?: string
  difficultyShift?: 'increased' | 'decreased' | 'unchanged'
  startTime: number
  endTime?: number
  messages: ChatMessage[]
  currentEvaluation?: Evaluation
  isLoading: boolean
  error?: string
  results?: InterviewHistory
  resumeFile?: string
  resumeContext?: string
  resumeUsed?: boolean
}

export interface InterviewHistoryMessage {
  question: string
  answer: string | null
  score: number | null
  feedback: string | null
  strengths: string | null
  improvements: string | null
  next_question: string | null
}

export interface InterviewHistory {
  candidate_name: string
  role: string
  topic: string
  difficulty: string
  status: string
  resume_used?: boolean
  messages: InterviewHistoryMessage[]
}

export interface StartInterviewRequest {
  candidate_name: string
  job_role: string
  topic?: string
  difficulty?: 'Easy' | 'Medium' | 'Hard'
  resume_text?: string
}

export interface AnswerRequest {
  interview_id: string
  answer: string
  /** Stable per question, so a retry of the same answer is replayed but the same text for a new question is not. */
  idempotency_key?: string
}

// ---------------------------------------------------------------------------
// Stage 3: coding test
// ---------------------------------------------------------------------------

export interface CodingProblem {
  id: string
  title: string
  coding_topic?: string
  difficulty: string
  language: string
  statement: string
  input?: string
  output?: string
  constraints?: string
  starter: string
  function_name: string
  /** Public examples only; hidden tests are never sent to the browser. */
  test_cases: { input: unknown[]; output: unknown }[]
  hidden_test_count?: number
}

export interface CodingTestResult {
  index: number
  kind: 'example' | 'hidden'
  passed: boolean
  error: string | null
  elapsed_ms: number | null
  input?: unknown
  expected?: unknown
  actual?: unknown
}

export interface CodingResult {
  compiled: boolean | null
  execution_available: boolean
  passed: number
  failed: number
  total: number
  hidden_passed?: number
  hidden_total?: number
  test_results: CodingTestResult[]
  runtime_error: string | null
  compile_error: string | null
  missing_dependency?: string
  coding_score: number | null
  estimated_time_complexity?: string
  reference_time_complexity?: string
  reference_space_complexity?: string
  code_quality?: number
  execution_time_ms?: number | null
  feedback?: string[]
  analysis_method?: string
}

export interface CodeSubmissionResponse {
  submission_id: string
  interview_id: string
  result: CodingResult
  final_assessment: FinalAssessment | null
}

// ---------------------------------------------------------------------------
// Stage 4: final assessment
// ---------------------------------------------------------------------------

export interface StageScore {
  score: number | null
  measured: boolean
  source: string
  detail: string
}

export interface TrainingFocusArea {
  focus: string
  reason: string
  priority: number
  topic_id: string | null
  resources: { title: string; url: string; type?: string }[]
  practice: string[]
  /** Measurable goal for the next attempt (absent in reports generated before targets existed). */
  target?: string | null
}

export interface FinalAssessment {
  candidate_summary?: string
  selected_role?: string
  technical_performance?: number | null
  communication_performance?: number | null
  coding_performance?: number | null
  overall_assessment?: number | null
  questions_answered?: number
  question_breakdown?: {
    question_number: number
    question: string | null
    topic: string | null
    difficulty: string | null
    score: number | null
    evaluation_source: string
  }[]
  misconceptions_detected?: string[]
  difficulty_progression?: string[]
  evaluation_sources?: Record<string, number>
  strengths?: Record<string, string[]>
  weaknesses?: Record<string, string[]>
  skill_gaps?: Record<string, unknown>
  recommendations?: Record<string, string[]>
  stage_scores?: {
    stages: Record<string, StageScore>
    overall_score: number | null
    overall_basis: string[]
    weights?: Record<string, number>
    complete: boolean
  }
  training_plan?: {
    focus_areas: TrainingFocusArea[]
    schedule: { week: number; focus_areas: string[] }[]
    basis: string
    has_gaps: boolean
  }
}
