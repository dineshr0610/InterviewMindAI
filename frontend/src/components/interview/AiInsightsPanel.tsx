import React, { useCallback, useEffect, useRef, useState } from 'react'
import { Sparkles, Loader2, AlertTriangle, RefreshCw, Cpu } from 'lucide-react'
import { interviewService } from '../../services/interviewService'

/** Grounded AI interpretation produced by the local Ollama model (backend app/resume_processing/ai_insights.py). */
export interface AiInsights {
  overall_assessment: string
  strongest_qualifications: string[]
  relevant_experience: string
  technical_strengths: string[]
  areas_to_improve: string[]
  role_fit: {
    summary: string
    projects_demonstrate_skills: string
    experience_vs_expectations: string
    missing_qualifications: string[]
    claimed_but_not_demonstrated: string[]
  }
  project_insights: {
    project: string
    technical_value: string
    technologies: string[]
    role_relevance: string
    missing_details: string[]
  }[]
  improvements: {
    resume_changes: string[]
    vague_bullets: string[]
    missing_metrics: string[]
    missing_technical_details: string[]
    skills_to_improve: string[]
  }
  interview_prep: {
    likely_questions: string[]
    projects_to_explain: string[]
    challenge_areas: string[]
    skills_to_deepen: string[]
  }
  insufficient_evidence: string[]
  grounding?: { dropped_items: number; rule: string }
}

interface JobInfo {
  status: 'pending' | 'running' | 'ready' | 'failed' | string
  model?: string | null
  error?: string | null
  duration_seconds?: number
  queue_position?: number
  insights?: AiInsights
}

interface Props {
  jobId?: string | null
  /** ready | pending | failed | disabled, as returned by /resume/analyze */
  initialStatus?: string | null
  initialInsights?: AiInsights | null
  initialModel?: string | null
  initialError?: string | null
  mode?: string | null
}

const POLL_MS = 4000

const List: React.FC<{ title: string; items?: string[]; tone?: string }> = ({ title, items, tone = 'text-primary' }) =>
  items && items.length > 0 ? (
    <div>
      <h5 className={`text-[10px] font-semibold uppercase tracking-wider mb-1 ${tone}`}>{title}</h5>
      <ul className="list-disc pl-4 text-xs text-text-secondary space-y-0.5 leading-relaxed">
        {items.map((item, idx) => <li key={idx}>{item}</li>)}
      </ul>
    </div>
  ) : null

const Para: React.FC<{ title: string; text?: string }> = ({ title, text }) =>
  text ? (
    <div>
      <h5 className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider mb-1">{title}</h5>
      <p className="text-xs text-text leading-relaxed">{text}</p>
    </div>
  ) : null

export const AiInsightsPanel: React.FC<Props> = ({ jobId, initialStatus, initialInsights, initialModel, initialError, mode }) => {
  const [job, setJob] = useState<JobInfo>({
    status: initialStatus || 'disabled',
    insights: initialInsights || undefined,
    model: initialModel,
    error: initialError,
  })
  const [pollError, setPollError] = useState<string | null>(null)
  const [retrying, setRetrying] = useState(false)
  const timer = useRef<number | null>(null)

  // Reset whenever a new analysis (new job) is shown; never keep a previous resume's insights.
  useEffect(() => {
    setJob({ status: initialStatus || 'disabled', insights: initialInsights || undefined, model: initialModel, error: initialError })
    setPollError(null)
  }, [jobId, initialStatus, initialInsights, initialModel, initialError])

  const poll = useCallback(async () => {
    if (!jobId) return
    try {
      const info: JobInfo = await interviewService.getResumeAiInsights(jobId)
      setJob(info)
      setPollError(null)
    } catch (err) {
      setPollError(err instanceof Error ? err.message : 'Could not reach the server to check AI insights.')
    }
  }, [jobId])

  // Poll only while the job is pending/running; one timer at a time.
  useEffect(() => {
    const active = jobId && (job.status === 'pending' || job.status === 'running')
    if (!active) return
    timer.current = window.setTimeout(poll, POLL_MS)
    return () => {
      if (timer.current) window.clearTimeout(timer.current)
    }
  }, [jobId, job, poll])

  const retry = async () => {
    if (!jobId || retrying) return
    setRetrying(true)
    try {
      setJob(await interviewService.retryResumeAiInsights(jobId))
      setPollError(null)
    } catch (err) {
      setPollError(err instanceof Error ? err.message : 'Retry failed.')
    } finally {
      setRetrying(false)
    }
  }

  const header = (
    <div className="flex items-center justify-between gap-2">
      <div className="flex items-center gap-2">
        <Sparkles className="h-4 w-4 text-violet-400" />
        <h4 className="text-sm font-bold text-text">AI resume insights</h4>
        <span className="text-[10px] px-1.5 py-0.5 rounded bg-violet-500/15 text-violet-300 border border-violet-500/30">
          AI-generated · not evidence
        </span>
      </div>
      {job.model && (
        <span className="text-[10px] text-text-secondary flex items-center gap-1" data-testid="ai-model">
          <Cpu className="h-3 w-3" /> {job.model} (local Ollama){job.duration_seconds ? ` · ${job.duration_seconds}s` : ''}
        </span>
      )}
    </div>
  )

  if (job.status === 'disabled' || mode === 'off') {
    return (
      <div className="p-3 rounded-xl bg-surface-light/20 border border-surface-light/60" data-testid="ai-insights-disabled">
        <p className="text-xs text-text-secondary leading-relaxed">
          <span className="font-semibold text-text">AI insights are turned off</span> (RESUME_AI_MODE=off). The
          evidence-based analysis on this page is complete. Set RESUME_AI_MODE=on in backend/.env and restart the backend to
          add AI insights from the local model.
        </p>
      </div>
    )
  }

  if (job.status === 'pending' || job.status === 'running') {
    return (
      <div className="space-y-2 p-4 rounded-xl bg-violet-500/5 border border-violet-500/25" data-testid="ai-insights-pending">
        {header}
        <p className="text-xs text-text-secondary flex items-center gap-2">
          <Loader2 className="h-3.5 w-3.5 animate-spin text-violet-400" />
          {job.status === 'running'
            ? 'The local model is writing the insights (usually 1–3 minutes on this machine).'
            : job.queue_position
              ? `Queued (position ${job.queue_position}); the local model handles one analysis at a time.`
              : 'Starting the local model…'}
        </p>
        <p className="text-[11px] text-text-secondary/80">
          The evidence-based results below are already complete; you can read them or start the interview while this runs.
        </p>
        {pollError && <p className="text-[11px] text-amber-400">{pollError}</p>}
      </div>
    )
  }

  if (job.status === 'failed' || !job.insights) {
    return (
      <div className="space-y-2 p-4 rounded-xl bg-amber-500/10 border border-amber-500/30" data-testid="ai-insights-failed">
        {header}
        <p className="text-xs text-amber-300 flex items-start gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>
            AI insights could not be generated. {job.error || pollError || ''} The evidence-based analysis below is unaffected.
          </span>
        </p>
        {jobId && (
          <button
            onClick={retry}
            disabled={retrying}
            className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border border-amber-500/40 text-amber-200 hover:bg-amber-500/10 disabled:opacity-50"
            data-testid="ai-insights-retry"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${retrying ? 'animate-spin' : ''}`} /> Retry AI insights
          </button>
        )}
      </div>
    )
  }

  const ins = job.insights
  return (
    <div className="space-y-4 p-4 rounded-xl bg-violet-500/5 border border-violet-500/25" data-testid="ai-insights-ready">
      {header}
      <p className="text-[11px] text-text-secondary/80">
        Written by the local model from your resume, the role requirements and the evidence analysis. It interprets that
        evidence; it does not change the score or add evidence.
        {ins.grounding && ins.grounding.dropped_items > 0
          ? ` ${ins.grounding.dropped_items} ungrounded item(s) were removed automatically.`
          : ''}
      </p>

      <Para title="Overall assessment" text={ins.overall_assessment} />
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <List title="Strongest qualifications" items={ins.strongest_qualifications} tone="text-emerald-400" />
        <List title="Technical strengths" items={ins.technical_strengths} tone="text-emerald-400" />
        <List title="Areas to improve" items={ins.areas_to_improve} tone="text-rose-400" />
        <Para title="Relevant experience" text={ins.relevant_experience} />
      </div>

      <div className="space-y-2 pt-1">
        <h5 className="text-xs font-bold text-text">Role fit</h5>
        <Para title="Summary" text={ins.role_fit?.summary} />
        <Para title="Do the projects show the role's skills?" text={ins.role_fit?.projects_demonstrate_skills} />
        <Para title="Experience vs. role expectations" text={ins.role_fit?.experience_vs_expectations} />
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <List title="Important missing qualifications" items={ins.role_fit?.missing_qualifications} tone="text-rose-400" />
          <List title="Listed but not demonstrated" items={ins.role_fit?.claimed_but_not_demonstrated} tone="text-amber-400" />
        </div>
      </div>

      {ins.project_insights && ins.project_insights.length > 0 && (
        <div className="space-y-2 pt-1">
          <h5 className="text-xs font-bold text-text">Project insights</h5>
          {ins.project_insights.map((p, idx) => (
            <div key={idx} className="p-3 rounded-lg bg-surface-light/30 border border-surface-light/60 space-y-1.5">
              <h6 className="text-xs font-bold text-text">{p.project}</h6>
              <p className="text-[11px] text-text-secondary leading-relaxed"><span className="text-text">Technical value:</span> {p.technical_value}</p>
              <p className="text-[11px] text-text-secondary leading-relaxed"><span className="text-text">Role relevance:</span> {p.role_relevance}</p>
              {p.technologies.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {p.technologies.map((t) => (
                    <span key={t} className="text-[10px] px-1.5 py-0.5 rounded bg-primary/10 text-primary border border-primary/20">{t}</span>
                  ))}
                </div>
              )}
              <List title="Would strengthen this description" items={p.missing_details} tone="text-amber-400" />
            </div>
          ))}
        </div>
      )}

      <div className="space-y-2 pt-1">
        <h5 className="text-xs font-bold text-text">Improvement recommendations</h5>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <List title="Resume changes" items={ins.improvements?.resume_changes} />
          <List title="Weak or vague bullets (quoted)" items={ins.improvements?.vague_bullets} tone="text-amber-400" />
          <List title="Missing measurable results" items={ins.improvements?.missing_metrics} />
          <List title="Missing technical details" items={ins.improvements?.missing_technical_details} />
          <List title="Skills to improve" items={ins.improvements?.skills_to_improve} tone="text-rose-400" />
        </div>
      </div>

      <div className="space-y-2 pt-1">
        <h5 className="text-xs font-bold text-text">Interview preparation</h5>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <List title="Likely questions" items={ins.interview_prep?.likely_questions} />
          <List title="Projects to prepare to explain" items={ins.interview_prep?.projects_to_explain} />
          <List title="Areas an interviewer may challenge" items={ins.interview_prep?.challenge_areas} tone="text-amber-400" />
          <List title="Skills to understand more deeply" items={ins.interview_prep?.skills_to_deepen} />
        </div>
      </div>

      <List title="Not enough evidence in the resume to judge" items={ins.insufficient_evidence} tone="text-text-secondary" />
    </div>
  )
}

export default AiInsightsPanel
