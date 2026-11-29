import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle, Play, XCircle } from 'lucide-react'
import { Card } from '../ui/Card'
import { Button } from '../ui/Button'
import { ErrorState, LoadingState } from '../ui/StateMessage'
import { Badge } from '../ui/Badge'
import { interviewService } from '../../services/interviewService'
import type { CodeSubmissionResponse, CodingProblem, CodingResult, FinalAssessment } from '../../types'

interface CodingTestProps {
  interviewId: string
  difficulty?: string
  onFinished: (assessment: FinalAssessment | null) => void
  onSkip: () => void
}

function errorMessage(err: unknown): string {
  const anyErr = err as { response?: { data?: { message?: string; detail?: string } }; message?: string }
  return anyErr?.response?.data?.message || anyErr?.response?.data?.detail || anyErr?.message || 'Request failed'
}

const show = (value: unknown) => JSON.stringify(value)

/** Stage 3: role-specific coding problem, sandboxed execution on the backend, results. */
export function CodingTest({ interviewId, difficulty, onFinished, onSkip }: CodingTestProps) {
  const [problem, setProblem] = useState<CodingProblem | null>(null)
  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [submission, setSubmission] = useState<CodeSubmissionResponse | null>(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    interviewService
      .getCodingProblem(interviewId, difficulty)
      .then((p) => {
        if (cancelled) return
        setProblem(p)
        setCode(p.starter)
      })
      .catch((err) => !cancelled && setError(errorMessage(err)))
      .finally(() => !cancelled && setLoading(false))
    return () => {
      cancelled = true
    }
  }, [interviewId, difficulty])

  const run = async () => {
    if (!problem) return
    setRunning(true)
    setError(null)
    try {
      setSubmission(await interviewService.submitCode(interviewId, problem.id, code))
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  if (loading) {
    return (
      <Card>
        <LoadingState
          title="Selecting a coding problem for your role..."
          message="Stage 3 of 4 · Coding test"
        />
      </Card>
    )
  }

  if (!problem) {
    return (
      <Card className="space-y-4">
        <ErrorState title="The coding test could not be loaded" message={error || 'No problem was returned for this role.'} />
        <Button variant="outline" onClick={onSkip}>Continue to final report</Button>
      </Card>
    )
  }

  const result: CodingResult | undefined = submission?.result

  return (
    <div className="space-y-5">
      <Card className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-primary">Stage 3 of 4 · Coding test</p>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xl font-bold text-text">{problem.title}</h2>
          <span className="flex flex-wrap gap-1.5">
            <Badge tone={problem.difficulty === 'Hard' ? 'error' : problem.difficulty === 'Medium' ? 'warning' : 'success'}>{problem.difficulty}</Badge>
            <Badge>{problem.coding_topic}</Badge>
            <Badge tone="primary">{problem.language}</Badge>
          </span>
        </div>
        <p className="break-words leading-relaxed text-text">{problem.statement}</p>
        <dl className="grid gap-3 text-sm text-text-secondary md:grid-cols-3">
          <div><dt className="font-semibold text-text">Input</dt><dd>{problem.input}</dd></div>
          <div><dt className="font-semibold text-text">Output</dt><dd>{problem.output}</dd></div>
          <div><dt className="font-semibold text-text">Constraints</dt><dd>{problem.constraints}</dd></div>
        </dl>
        <div>
          <h3 className="mb-1 text-sm font-semibold text-text">Examples</h3>
          <ul className="space-y-1 overflow-x-auto rounded-lg border border-border bg-background p-3 font-mono text-xs text-text-secondary">
            {problem.test_cases.map((t, i) => (
              <li key={i} className="whitespace-pre-wrap break-all">
                {problem.function_name}({(t.input as unknown[]).map(show).join(', ')}) → {show(t.output)}
              </li>
            ))}
          </ul>
          {(problem.hidden_test_count ?? 0) > 0 && (
            <p className="mt-1 text-xs text-text-secondary">
              Plus {problem.hidden_test_count} hidden tests run on the server.
            </p>
          )}
        </div>
      </Card>

      <Card className="space-y-3">
        <label htmlFor="code-editor" className="block text-sm font-semibold text-text">
          Your solution ({problem.language})
        </label>
        <p id="code-editor-help" className="text-xs text-text-secondary">
          Tab inserts four spaces. To leave the editor with the keyboard, press Escape and then Tab.
        </p>
        <textarea
          id="code-editor"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          aria-describedby="code-editor-help"
          onKeyDown={(e) => {
            if (e.key === 'Escape') {
              // Release the Tab trap so keyboard users can move on to the Run tests button.
              e.currentTarget.dataset.tabRelease = 'true'
              return
            }
            if (e.key === 'Tab' && e.currentTarget.dataset.tabRelease === 'true') {
              delete e.currentTarget.dataset.tabRelease
              return
            }
            if (e.key === 'Tab') {
              e.preventDefault()
              const el = e.currentTarget
              const { selectionStart, selectionEnd } = el
              const next = code.slice(0, selectionStart) + '    ' + code.slice(selectionEnd)
              setCode(next)
              requestAnimationFrame(() => el.setSelectionRange(selectionStart + 4, selectionStart + 4))
            }
          }}
          spellCheck={false}
          rows={16}
          maxLength={20000}
          onBlur={(e) => {
            delete e.currentTarget.dataset.tabRelease
          }}
          className="w-full rounded-lg border-2 border-border bg-background p-3 font-mono text-sm text-text focus:border-primary focus:outline-none"
        />
        {error && (
          <p className="flex items-start gap-2 text-sm text-error" role="alert">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
            <span className="break-words">Running the tests failed: {error}</span>
          </p>
        )}
        {running && (
          <p className="sr-only" role="status">Running your code against the tests...</p>
        )}
        <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
          <Button onClick={run} isLoading={running} loadingText="Running tests..." disabled={running || !code.trim()}>
            <Play className="h-4 w-4" aria-hidden /> Run tests
          </Button>
          {result ? (
            <Button variant="secondary" onClick={() => onFinished(submission?.final_assessment ?? null)}>
              Continue to final report
            </Button>
          ) : (
            <Button variant="ghost" onClick={onSkip}>Skip coding test</Button>
          )}
        </div>
      </Card>

      {result && (
        <Card className="space-y-4" aria-live="polite">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-lg font-bold text-text">Results</h3>
            <span className="text-2xl font-bold text-accent">
              {result.coding_score !== null ? `${result.coding_score}/10` : 'Not scored'}
            </span>
          </div>
          {result.missing_dependency && <p className="text-warning">{result.missing_dependency}</p>}
          {result.compile_error && <pre className="overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-warning/40 bg-warning/10 p-3 font-mono text-sm text-warning">{result.compile_error}</pre>}
          <p className="text-text-secondary">
            Passed {result.passed}/{result.total} tests
            {result.hidden_total ? ` (${result.hidden_passed ?? 0}/${result.hidden_total} hidden)` : ''}
            {result.execution_time_ms != null ? ` · ${result.execution_time_ms.toFixed(1)} ms total` : ''}
          </p>
          <ul className="space-y-1 text-sm">
            {result.test_results.map((t) => (
              <li key={t.index} className="flex items-start gap-2">
                {t.passed ? <CheckCircle className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden /> : <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-error" aria-hidden />}
                <span className="sr-only">{t.passed ? 'Passed: ' : 'Failed: '}</span>
                <span className="min-w-0 break-all text-text-secondary">
                  {t.kind === 'example'
                    ? `Example ${t.index + 1}: expected ${show(t.expected)}, got ${show(t.actual)}`
                    : `Hidden test ${t.index + 1}`}
                  {t.error ? ` · ${t.error}` : ''}
                </span>
              </li>
            ))}
          </ul>
          <div className="grid gap-2 text-sm md:grid-cols-3">
            <p className="text-text-secondary">Estimated time complexity: <span className="text-text">{result.estimated_time_complexity ?? 'n/a'}</span></p>
            <p className="text-text-secondary">Expected: <span className="text-text">{result.reference_time_complexity ?? 'n/a'}</span></p>
            <p className="text-text-secondary">Code quality: <span className="text-text">{result.code_quality ?? 'n/a'}/10</span></p>
          </div>
          {result.feedback && result.feedback.length > 0 && (
            <ul className="list-disc pl-5 text-sm text-text-secondary">
              {result.feedback.map((f, i) => <li key={i}>{f}</li>)}
            </ul>
          )}
          <p className="text-xs text-text-secondary">
            Complexity and quality are {result.analysis_method ?? 'static estimates'}; correctness comes from the test runs.
          </p>
        </Card>
      )}
    </div>
  )
}
