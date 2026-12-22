import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import type { CodingProblemView, CodingResults, CodingSessionView, ExecutionReport, SubmitResponse } from '../../../types/coding'

// Monaco does not run in jsdom: a textarea stands in for the editor.
vi.mock('../../../components/coding/CodeEditor', () => ({
  default: ({ value, onChange, readOnly, ariaLabel }: { value: string; onChange: (v: string) => void; readOnly?: boolean; ariaLabel: string }) => (
    <textarea aria-label={ariaLabel} value={value} readOnly={readOnly} onChange={(e) => onChange(e.target.value)} />
  ),
}))

vi.mock('../../../context/InterviewContext', () => ({
  useInterviewContext: () => ({ session: null }),
}))

vi.mock('../../../services/codingService', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../../services/codingService')>()
  return {
    ...actual,
    codingService: {
      getLanguages: vi.fn(),
      getConfig: vi.fn(),
      startSession: vi.fn(),
      getSession: vi.fn(),
      getProblem: vi.fn(),
      saveDraft: vi.fn(),
      run: vi.fn(),
      submit: vi.fn(),
      skip: vi.fn(),
      listSubmissions: vi.fn(),
      complete: vi.fn(),
      getResults: vi.fn(),
    },
  }
})

import CodingPage from '../index'
import { codingService, CodingApiError } from '../../../services/codingService'

const svc = vi.mocked(codingService)
const INTERVIEW = 'int-1'
const CREDS = { session_id: 'sess-1', token: 'tok-1' }

function makeSession(overrides: Partial<CodingSessionView> = {}): CodingSessionView {
  const server = new Date()
  return {
    session_id: 'sess-1',
    interview_id: INTERVIEW,
    role_id: 'backend',
    role_name: 'Backend Engineer',
    status: 'active',
    level: 'intermediate',
    level_reason: 'Stage 2 score was 72/100.',
    config: { problem_count: 3, duration_minutes: 45 },
    current_position: 0,
    started_at: server.toISOString(),
    deadline_at: new Date(server.getTime() + 30 * 60_000).toISOString(),
    server_time: server.toISOString(),
    completed_at: null,
    problems: [{ position: 0, problem_id: 'two_sum', title: 'Two Sum', difficulty: 'easy', status: 'active', language: null, score: null }],
    total_problems: 3,
    summary_available: false,
    ...overrides,
  }
}

function makeProblem(overrides: Partial<CodingProblemView> = {}): CodingProblemView {
  return {
    problem_id: 'two_sum',
    title: 'Two Sum',
    kind: 'function',
    difficulty: 'easy',
    interview_level: 'beginner',
    estimated_minutes: 15,
    primary_topic: 'Hash maps',
    topics: ['Hash maps', 'Arrays'],
    statement: 'Return the indices of the two numbers in `nums` that add up to `target`.',
    description: null,
    input_format: 'nums: list of integers; target: integer',
    output_format: 'list of two indices',
    constraints: '2 <= len(nums) <= 10^4',
    time_limit_ms: 2000,
    memory_limit_mb: 256,
    signature: { function: 'two_sum', params: [{ name: 'nums', type: 'int[]' }, { name: 'target', type: 'int' }], returns: 'int[]' },
    sql_schema: null,
    examples: [
      { input: [[2, 7, 11, 15], 9], expected: [0, 1], explanation: 'nums[0] + nums[1] equals 9.' },
      { input: [[3, 3], 6], expected: [0, 1], explanation: null },
    ],
    hidden_test_count: 4,
    attribution: null,
    position: 0,
    status: 'active',
    languages: [
      { id: 'python', name: 'Python', monaco: 'python', version: '3.12', starter_code: 'def two_sum(nums, target):\n    pass\n', function_name: 'two_sum' },
      { id: 'javascript', name: 'JavaScript', monaco: 'javascript', version: '20', starter_code: 'function twoSum(nums, target) {\n}\n', function_name: 'twoSum' },
    ],
    draft: { language: null, code: null, saved_at: null },
    selection_reason: ['Hash maps are core for the Backend Engineer role.'],
    adaptive_reason: 'First problem at the starting level (intermediate).',
    runs_used: 0,
    max_runs: 30,
    ...overrides,
  }
}

const runExecution: ExecutionReport = {
  status: 'completed',
  message: null,
  provider: 'local',
  isolation: 'process',
  passed: 1,
  total: 2,
  visible_passed: 1,
  visible_total: 2,
  hidden_passed: null,
  hidden_total: null,
  wall_ms: 41,
  cpu_ms: 30,
  peak_memory_kb: 9120,
  stdout: 'debug line',
  compile: { ok: true, output: null },
  tests: [
    { index: 0, visibility: 'example', status: 'passed', passed: true, input: [[2, 7, 11, 15], 9], expected: [0, 1], actual: [0, 1] },
    { index: 1, visibility: 'example', status: 'wrong_answer', passed: false, input: [[3, 3], 6], expected: [0, 1], actual: [1, 1] },
  ],
}

const submitResponse: SubmitResponse = {
  submission_id: 'sub-9',
  execution: {
    ...runExecution,
    stdout: null,
    passed: 5,
    total: 6,
    visible_passed: 2,
    visible_total: 2,
    hidden_passed: 3,
    hidden_total: 4,
    tests: [
      { index: 0, visibility: 'example', status: 'passed', passed: true, input: [[2, 7, 11, 15], 9], expected: [0, 1], actual: [0, 1] },
      { index: 1, visibility: 'example', status: 'passed', passed: true, input: [[3, 3], 6], expected: [0, 1], actual: [0, 1] },
      // A hidden test must never expose its input, even if a field slipped through.
      { index: 2, visibility: 'hidden', status: 'passed', passed: true, ...({ input: 'SECRET_HIDDEN_INPUT' } as object) },
      { index: 3, visibility: 'hidden', status: 'timeout', passed: false, error: 'timeout' },
    ],
  },
  evaluation: {
    score: 81.5,
    correctness_score: 58.3,
    efficiency_score: null,
    quality_score: 12,
    breakdown: {
      weights: { correctness: 70, efficiency: 15, quality: 15 },
      complexity: { status: 'not_assessed', estimated_time: null, expected_time: 'O(n)', expected_space: 'O(n)', method: null, notes: [] },
      quality: { score_10: 8, issues: ['Function is long.'], method: 'deterministic checks' },
    },
    feedback: {
      strengths: ['All example tests pass.'],
      weaknesses: ['One hidden test timed out.'],
      suggestions: ['Use a hash map for O(n) lookups.'],
      optimal_approach: 'Single pass with a hash map from value to index.',
      common_mistakes_for_this_problem: ['Using the same element twice.'],
      evidence_note: 'Complexity and quality are automated estimates, not a human review.',
    },
  },
  next: { completed: false, position: 1, adaptive_reason: 'Moving up to medium after a strong result.' },
  optimal_approach: 'Single pass with a hash map from value to index.',
}

const results: CodingResults = {
  status: 'completed',
  summary: {
    coding_score: 64.2,
    problems_attempted: 3,
    problems_completed: 2,
    problems_fully_solved: 1,
    test_success_rate: 0.75,
    language_proficiency: { python: { problems: 2, average_score: 70.5 } },
    skill_performance: { 'Hash maps': { score: 88, problems: 1 }, 'Dynamic programming': { score: 32, problems: 1 } },
    weak_areas: ['Dynamic programming'],
    strong_areas: ['Hash maps'],
    complexity_understanding: { assessed: 0, met_expected: 0, rate: null, note: 'Not enough passing submissions to assess complexity.' },
    code_quality: { average_score_10: 7.5, method: 'deterministic checks' },
    time_management: { minutes_per_problem: [12.5, 20], total_minutes: 40, estimated_minutes: 45, time_limit_minutes: 45, ended_by: 'candidate' },
    recommended_practice: [{ problem_id: 'climb', title: 'Climbing Stairs', difficulty: 'easy', topics: ['Dynamic programming'] }],
    problems: [],
    level: { start: 'intermediate', reason: 'Stage 2 score was 72/100.' },
  },
}

function storeCreds() {
  window.localStorage.setItem(`interviewmind.coding.session.${INTERVIEW}`, JSON.stringify(CREDS))
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={[`/coding/${INTERVIEW}`]}>
      <Routes>
        <Route path="/coding/:interviewId" element={<CodingPage />} />
      </Routes>
    </MemoryRouter>
  )
}

async function openWorkspace(problem = makeProblem(), session = makeSession()) {
  storeCreds()
  svc.getSession.mockResolvedValue(session)
  svc.getProblem.mockResolvedValue(problem)
  renderPage()
  await screen.findByRole('heading', { name: problem.title })
}

beforeEach(() => {
  vi.clearAllMocks()
  svc.saveDraft.mockResolvedValue({ saved_at: new Date().toISOString() })
  svc.listSubmissions.mockResolvedValue([])
  svc.getConfig.mockResolvedValue({
    problem_count: 3, duration_minutes: 45, max_runs_per_problem: 30,
    scoring_weights: { correctness: 70, efficiency: 15, quality: 15 }, runs_per_minute: 10, submits_per_minute: 3, submit_is_final: true,
  })
  svc.getLanguages.mockResolvedValue([])
})

describe('Coding round page', () => {
  it('resumes the session stored in localStorage and renders the problem with its examples', async () => {
    await openWorkspace()
    expect(svc.getSession).toHaveBeenCalledWith('sess-1', 'tok-1')
    expect(svc.startSession).not.toHaveBeenCalled()
    expect(svc.getProblem).toHaveBeenCalledWith('sess-1', 'tok-1', 0)

    expect(screen.getByText('Easy')).toBeInTheDocument()
    expect(screen.getAllByText('Hash maps').length).toBeGreaterThan(0)
    expect(screen.getByText(/Time limit 2000 ms/)).toBeInTheDocument()
    expect(screen.getByText(/Memory limit 256 MB/)).toBeInTheDocument()
    const examples = screen.getAllByTestId('problem-example')
    expect(examples).toHaveLength(2)
    expect(within(examples[0]).getByText('nums = [2,7,11,15], target = 9')).toBeInTheDocument()
    expect(within(examples[0]).getByText('nums[0] + nums[1] equals 9.')).toBeInTheDocument()
    expect(screen.getByText(/checked against 4 hidden tests/)).toBeInTheDocument()

    // "Why this problem" is collapsible and comes from the backend's selection reason.
    await userEvent.click(screen.getByRole('button', { name: /why this problem/i }))
    expect(screen.getByText('Hash maps are core for the Backend Engineer role.')).toBeInTheDocument()

    // Starter code for the first language is loaded into the editor.
    expect(screen.getByLabelText('Code editor for Two Sum')).toHaveValue('def two_sum(nums, target):\n    pass\n')
  })

  it('starts a new session when none is stored and remembers its token', async () => {
    svc.startSession.mockResolvedValue({ session_token: 'new-token', session: makeSession({ session_id: 'sess-new' }) })
    svc.getProblem.mockResolvedValue(makeProblem())
    renderPage()
    await userEvent.click(await screen.findByRole('button', { name: 'Start coding round' }))
    await screen.findByRole('heading', { name: 'Two Sum' })
    expect(svc.startSession).toHaveBeenCalledWith(INTERVIEW, null)
    expect(JSON.parse(window.localStorage.getItem(`interviewmind.coding.session.${INTERVIEW}`)!)).toEqual({ session_id: 'sess-new', token: 'new-token' })
  })

  it('switching language loads the saved draft or starter code and autosaves the switch', async () => {
    await openWorkspace(makeProblem({ draft: { language: 'python', code: 'print("my draft")', saved_at: new Date().toISOString() } }))
    const editor = screen.getByLabelText('Code editor for Two Sum')
    expect(editor).toHaveValue('print("my draft")')

    await userEvent.selectOptions(screen.getByLabelText('Language'), 'javascript')
    expect(editor).toHaveValue('function twoSum(nums, target) {\n}\n')
    await waitFor(() => expect(svc.saveDraft).toHaveBeenCalledWith('sess-1', 'tok-1', 0, 'javascript', 'function twoSum(nums, target) {\n}\n'))

    await userEvent.selectOptions(screen.getByLabelText('Language'), 'python')
    expect(editor).toHaveValue('print("my draft")')
  })

  it('run shows visible example results and never renders hidden test inputs', async () => {
    await openWorkspace()
    svc.run.mockResolvedValue({ submission_id: 'run-1', execution: runExecution })
    await userEvent.click(screen.getByRole('button', { name: /run examples/i }))

    await screen.findByText('Wrong answer')
    expect(svc.run).toHaveBeenCalledWith('sess-1', 'tok-1', 0, 'python', 'def two_sum(nums, target):\n    pass\n')
    const table = screen.getByRole('table')
    expect(within(table).getByText('[1,1]')).toBeInTheDocument()
    expect(screen.getByText('debug line')).toBeInTheDocument()
    expect(screen.getByText('41 ms')).toBeInTheDocument()
    expect(screen.getByText('9120 KB')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText(/Run finished: 1 of 2 example tests passed/)).toBeInTheDocument())
  })

  it('submit asks for confirmation, then shows the evaluation and the next-problem button', async () => {
    await openWorkspace()
    svc.submit.mockResolvedValue(submitResponse)
    svc.getSession.mockResolvedValue(makeSession({
      current_position: 1,
      problems: [
        { position: 0, problem_id: 'two_sum', title: 'Two Sum', difficulty: 'easy', status: 'submitted', language: 'python', score: 81.5 },
        { position: 1, problem_id: 'lru', title: 'LRU Cache', difficulty: 'medium', status: 'active', language: null, score: null },
      ],
    }))

    await userEvent.click(screen.getByRole('button', { name: /^submit$/i }))
    const dialog = await screen.findByRole('dialog', { name: 'Submit this solution?' })
    expect(svc.submit).not.toHaveBeenCalled()
    await userEvent.click(within(dialog).getByRole('button', { name: 'Submit final answer' }))

    const evaluation = await screen.findByTestId('evaluation')
    expect(svc.submit).toHaveBeenCalledTimes(1)
    expect(within(evaluation).getByRole('img', { name: 'Problem score: 81.5 out of 100' })).toBeInTheDocument()
    expect(within(evaluation).getByText('58.3 / 70')).toBeInTheDocument()
    expect(within(evaluation).getAllByText('Not assessed').length).toBeGreaterThan(0)
    expect(within(evaluation).getByText('All example tests pass.')).toBeInTheDocument()
    expect(within(evaluation).getByText('Use a hash map for O(n) lookups.')).toBeInTheDocument()
    expect(within(evaluation).getByText('Single pass with a hash map from value to index.')).toBeInTheDocument()
    expect(within(evaluation).getByText(/Reference material for this problem/)).toBeInTheDocument()
    expect(within(evaluation).getByText('Using the same element twice.')).toBeInTheDocument()

    // Hidden tests: counters and pass/fail chips only.
    expect(screen.getByText(/Hidden tests · 3\/4 passed/)).toBeInTheDocument()
    expect(screen.getByText('Hidden 2: failed · Time limit exceeded')).toBeInTheDocument()
    expect(screen.queryByText(/SECRET_HIDDEN_INPUT/)).not.toBeInTheDocument()

    expect(screen.getByRole('button', { name: 'Next problem' })).toBeInTheDocument()
  })

  // Regression: after a refresh there is no in-memory interview session; the tracker must use the server's flag.
  it.each([
    [true, 'Completed'],
    [false, 'Skipped'],
  ])('stage tracker on the results page shows Stage 1 from the server (resume_used=%s)', async (resumeUsed, label) => {
    storeCreds()
    svc.getSession.mockResolvedValue(makeSession({ status: 'completed', summary_available: true, resume_used: resumeUsed }))
    svc.getResults.mockResolvedValue(results)
    renderPage()
    await screen.findByTestId('coding-results')
    const stage1 = screen.getByText('Resume & Role Match').closest('li') ?? document.body
    expect(within(stage1 as HTMLElement).getByText(label)).toBeInTheDocument()
  })

  it('skip asks for confirmation before calling the API and never submits code', async () => {
    await openWorkspace()
    svc.skip.mockResolvedValue({ next: { completed: false, position: 1, adaptive_reason: 'Next problem.' } })
    await userEvent.click(screen.getByRole('button', { name: /^skip$/i }))
    const dialog = await screen.findByRole('dialog', { name: 'Skip this problem?' })
    expect(dialog).toHaveTextContent('A skipped problem scores 0 and cannot be reopened.')
    expect(svc.skip).not.toHaveBeenCalled()
    await userEvent.click(within(dialog).getByRole('button', { name: 'Skip problem' }))
    await waitFor(() => expect(svc.skip).toHaveBeenCalledWith('sess-1', 'tok-1', 0))
    expect(svc.submit).not.toHaveBeenCalled()
  })

  it('503 execution_unavailable says the attempt was not recorded and offers a retry', async () => {
    await openWorkspace()
    svc.run.mockRejectedValue(new CodingApiError(503, 'execution_unavailable', 'Sandbox is not running.'))
    await userEvent.click(screen.getByRole('button', { name: /run examples/i }))
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Code execution is unavailable right now')
    expect(alert).toHaveTextContent(/NOT recorded/)
    expect(alert).toHaveTextContent('Sandbox is not running.')
    expect(within(alert).getByRole('button', { name: /try again/i })).toBeInTheDocument()
  })

  it('429 rate limit shows the server message and disables Run and Submit briefly', async () => {
    await openWorkspace()
    svc.run.mockRejectedValue(new CodingApiError(429, 'rate_limited', 'Too many run requests. Try again in 12 s.'))
    await userEvent.click(screen.getByRole('button', { name: /run examples/i }))
    expect(await screen.findByText('Too many run requests. Try again in 12 s.')).toBeInTheDocument()
    expect(screen.getByText(/Please wait 1[12] s/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /run examples/i })).toBeDisabled()
    expect(screen.getByRole('button', { name: /^submit$/i })).toBeDisabled()
  })

  it('timer counts down on the server clock (skew-corrected) and shows the expired state', async () => {
    // The server clock is one hour ahead of this browser; only 2 s remain on the server.
    const serverNow = Date.now() + 3600_000
    const session = makeSession({
      server_time: new Date(serverNow).toISOString(),
      deadline_at: new Date(serverNow + 2000).toISOString(),
    })
    await openWorkspace(makeProblem(), session)
    const timer = screen.getByTestId('countdown')
    expect(timer.textContent).toMatch(/00:0[12]/)

    svc.getSession.mockResolvedValue({ ...session, status: 'expired' })
    svc.getResults.mockResolvedValue({ ...results, status: 'expired' })
    await waitFor(() => expect(svc.getResults).toHaveBeenCalled(), { timeout: 5000 })
    expect(await screen.findByTestId('coding-results')).toBeInTheDocument()
    expect(screen.getByText('The round ended when time ran out.', { exact: false })).toBeInTheDocument()
  })

  it('renders the results of a completed round', async () => {
    storeCreds()
    svc.getSession.mockResolvedValue(makeSession({ status: 'completed', summary_available: true }))
    svc.getResults.mockResolvedValue(results)
    renderPage()
    const view = await screen.findByTestId('coding-results')
    expect(within(view).getByRole('heading', { name: 'Coding score: 64.2/100' })).toBeInTheDocument()
    expect(within(view).getByText('75%')).toBeInTheDocument()
    expect(within(view).getByRole('meter', { name: 'Hash maps' })).toHaveAttribute('aria-valuenow', '88')
    expect(within(view).getByRole('meter', { name: 'Dynamic programming' })).toHaveAttribute('aria-valuenow', '32')
    expect(within(view).getAllByText('Dynamic programming').length).toBeGreaterThan(1)
    expect(within(view).getByText(/Not assessed: Not enough passing submissions/)).toBeInTheDocument()
    expect(within(view).getByText(/Average 7.5\/10/)).toBeInTheDocument()
    expect(within(view).getByText('Climbing Stairs')).toBeInTheDocument()
    expect(within(view).getByText(/average 70.5\/100/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /view final report/i })).toBeInTheDocument()
    expect(svc.getProblem).not.toHaveBeenCalled()
  })

  it('explains a lost session key instead of failing silently', async () => {
    storeCreds()
    svc.getSession.mockRejectedValue(new CodingApiError(403, 'forbidden', 'This coding session belongs to someone else.'))
    renderPage()
    expect(await screen.findByText('This browser lost access to the coding session')).toBeInTheDocument()
    expect(window.localStorage.getItem(`interviewmind.coding.session.${INTERVIEW}`)).toBeNull()
  })
})
