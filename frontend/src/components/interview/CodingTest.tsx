import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle, Play, XCircle } from 'lucide-react'
import { Card } from '../ui/Card'
import { Button } from '../ui/Button'
import { LoadingSpinner } from '../common/LoadingSpinner'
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

  if (loading) return <LoadingSpinner message="Selecting a coding problem for your role..." />

  if (!problem) {
    return (
      <Card className="p-6 space-y-4">
        <p className="text-warning">The coding test could not be loaded: {error}</p>
        <Button variant="outline" onClick={onSkip}>Continue to final report</Button>
      </Card>
    )
  }

  const result: CodingResult | undefined = submission?.result

  return (
    <div className="space-y-5">
      <Card className="p-6 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xl font-bold text-text">{problem.title}</h2>
          <span className="text-sm text-text-secondary">
            {problem.difficulty} · {problem.coding_topic} · {problem.language}
          </span>
        </div>
        <p className="text-text leading-relaxed">{problem.statement}</p>
        <dl className="grid gap-2 text-sm text-text-secondary md:grid-cols-3">
          <div><dt className="font-semibold text-text">Input</dt><dd>{problem.input}</dd></div>
          <div><dt className="font-semibold text-text">Output</dt><dd>{problem.output}</dd></div>
          <div><dt className="font-semibold text-text">Constraints</dt><dd>{problem.constraints}</dd></div>
        </dl>
        <div>
          <p className="text-sm font-semibold text-text mb-1">Examples</p>
          <ul className="space-y-1 font-mono text-xs text-text-secondary">
            {problem.test_cases.map((t, i) => (
              <li key={i}>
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

      <Card className="p-4 space-y-3">
        <label htmlFor="code-editor" className="text-sm font-semibold text-text">
          Your solution ({problem.language})
        </label>
        <textarea
          id="code-editor"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          onKeyDown={(e) => {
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
          className="w-full rounded-lg border border-surface-light bg-background p-3 font-mono text-sm text-text focus:border-primary focus:outline-none"
        />
        {error && (
          <p className="flex items-center gap-2 text-sm text-warning"><AlertCircle className="h-4 w-4" />{error}</p>
        )}
        <div className="flex flex-wrap gap-3">
          <Button onClick={run} isLoading={running} disabled={running || !code.trim()}>
            <Play className="mr-2 h-4 w-4" /> Run tests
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
        <Card className="p-6 space-y-4" aria-live="polite">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-lg font-bold text-text">Results</h3>
            <span className="text-2xl font-bold text-accent">
              {result.coding_score !== null ? `${result.coding_score}/10` : 'Not scored'}
            </span>
          </div>
          {result.missing_dependency && <p className="text-warning">{result.missing_dependency}</p>}
          {result.compile_error && <p className="font-mono text-sm text-warning">{result.compile_error}</p>}
          <p className="text-text-secondary">
            Passed {result.passed}/{result.total} tests
            {result.hidden_total ? ` (${result.hidden_passed ?? 0}/${result.hidden_total} hidden)` : ''}
            {result.execution_time_ms != null ? ` · ${result.execution_time_ms.toFixed(1)} ms total` : ''}
          </p>
          <ul className="space-y-1 text-sm">
            {result.test_results.map((t) => (
              <li key={t.index} className="flex items-start gap-2">
                {t.passed ? <CheckCircle className="mt-0.5 h-4 w-4 text-accent" /> : <XCircle className="mt-0.5 h-4 w-4 text-warning" />}
                <span className="text-text-secondary">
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
