import { useEffect, useRef, useState } from 'react'
import { Sparkles, Loader2, AlertTriangle, RefreshCw, Cpu } from 'lucide-react'
import { Card } from '../ui/Card'
import { interviewService } from '../../services/interviewService'
import { pollDelay } from '../../utils/pollDelay'
import { Badge } from '../ui/Badge'

interface Explanation {
  overall_summary: string
  strengths: string[]
  priorities: { area: string; why: string; first_step: string }[]
  study_tips: string[]
  next_mock_interview_focus: string[]
  grounding?: { dropped_items: number }
}

interface JobInfo {
  job_id?: string
  status: string
  model?: string | null
  error?: string | null
  duration_seconds?: number
  explanation?: Explanation
}


/** Stage 4: AI-generated explanation of the computed report (local Ollama). Never changes scores. */
export function AiReportPanel({ interviewId }: { interviewId: string }) {
  const [job, setJob] = useState<JobInfo>({ status: 'starting' })
  const [message, setMessage] = useState<string | null>(null)
  const [retrying, setRetrying] = useState(false)
  const timer = useRef<number | null>(null)
  const attempts = useRef(0)

  const start = async (retry = false) => {
    if (retry) setRetrying(true)
    try {
      attempts.current = 0
      setJob(await interviewService.startReportExplanation(interviewId, retry))
      setMessage(null)
    } catch (err) {
      const text = err instanceof Error ? err.message : 'Could not start the AI explanation.'
      // 409 = AI turned off or no report yet; shown as information, not as a failure of the report.
      setJob({ status: text.includes('turned off') ? 'disabled' : 'failed', error: text })
    } finally {
      setRetrying(false)
    }
  }

  useEffect(() => {
    start()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interviewId])

  useEffect(() => {
    if (!job.job_id || (job.status !== 'pending' && job.status !== 'running')) return
    timer.current = window.setTimeout(async () => {
      try {
        setJob(await interviewService.getReportExplanation(job.job_id!))
      } catch (err) {
        setMessage(err instanceof Error ? err.message : 'Could not check the AI explanation.')
      }
    }, pollDelay(attempts.current++, job.status))
    return () => {
      if (timer.current) window.clearTimeout(timer.current)
    }
  }, [job])

  const header = (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <Sparkles className="h-4 w-4 text-highlight" aria-hidden />
        <h3 className="text-lg font-bold text-text">AI coach explanation</h3>
        <Badge tone="highlight">AI-generated · scores above are computed, not AI</Badge>
      </div>
      {job.model && (
        <span className="flex items-center gap-1 text-xs text-text-secondary">
          <Cpu className="h-3 w-3" aria-hidden /> {job.model} (local Ollama){job.duration_seconds ? ` · ${job.duration_seconds}s` : ''}
        </span>
      )}
    </div>
  )

  if (job.status === 'disabled') {
    return (
      <Card className="p-4 sm:p-4">
        <p className="text-sm text-text-secondary">AI explanations are turned off (RESUME_AI_MODE=off). The report above is complete.</p>
      </Card>
    )
  }
  if (job.status === 'starting' || job.status === 'pending' || job.status === 'running') {
    return (
      <Card className="space-y-3 border-highlight/30" data-testid="ai-report-pending" aria-busy="true">
        {header}
        <p className="flex items-center gap-2 text-sm text-text-secondary" role="status" aria-live="polite">
          <Loader2 className="h-4 w-4 shrink-0 animate-spin text-highlight" aria-hidden />
          {job.status === 'starting'
            ? 'Starting the AI explanation...'
            : 'The local model is explaining your results (about 1 minute; longer if another AI task is running).'}
        </p>
        <div className="space-y-2" aria-hidden>
          <div className="h-3 w-full animate-pulse rounded bg-surface-light" />
          <div className="h-3 w-3/4 animate-pulse rounded bg-surface-light" />
        </div>
        {message && <p className="text-xs text-warning" role="alert">{message}</p>}
      </Card>
    )
  }
  if (job.status !== 'ready' || !job.explanation) {
    return (
      <Card className="space-y-3 border-warning/40" data-testid="ai-report-failed">
        {header}
        <p className="flex items-start gap-2 text-sm text-text" role="alert">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden />
          <span>The AI explanation could not be generated. {job.error || ''} Your scores and training plan above are unaffected.</span>
        </p>
        <button
          type="button"
          onClick={() => start(true)}
          disabled={retrying}
          aria-busy={retrying || undefined}
          className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-warning/50 px-3 py-1.5 text-xs font-medium text-warning hover:bg-warning/10 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${retrying ? 'animate-spin' : ''}`} aria-hidden /> {retrying ? 'Retrying…' : 'Retry'}
        </button>
      </Card>
    )
  }

  const ex = job.explanation
  return (
    <Card className="space-y-4 border-highlight/30" data-testid="ai-report-ready">
      {header}
      <p className="text-sm text-text leading-relaxed">{ex.overall_summary}</p>
      {ex.priorities.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-text">Priorities</h4>
          {ex.priorities.map((p, i) => (
            <div key={i} className="rounded-lg border border-border p-3">
              <p className="text-sm font-semibold text-text">{i + 1}. {p.area}</p>
              <p className="text-xs text-text-secondary">{p.why}</p>
              <p className="text-xs text-primary mt-1">First step: {p.first_step}</p>
            </div>
          ))}
        </div>
      )}
      <div className="grid gap-4 sm:grid-cols-3">
        {[['Strengths', ex.strengths], ['Study tips', ex.study_tips], ['Next mock interview', ex.next_mock_interview_focus]].map(
          ([title, items]) =>
            (items as string[]).length > 0 && (
              <div key={title as string}>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-text-secondary mb-1">{title as string}</h4>
                <ul className="list-disc pl-4 text-xs text-text-secondary space-y-0.5">
                  {(items as string[]).map((item, i) => <li key={i}>{item}</li>)}
                </ul>
              </div>
            ),
        )}
      </div>
      {ex.grounding && ex.grounding.dropped_items > 0 && (
        <p className="text-[11px] text-text-secondary">{ex.grounding.dropped_items} ungrounded item(s) were removed automatically.</p>
      )}
    </Card>
  )
}

export default AiReportPanel
