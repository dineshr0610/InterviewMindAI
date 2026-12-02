import { BookOpen, CalendarDays, ExternalLink } from 'lucide-react'
import { Card } from '../ui/Card'
import type { FinalAssessment } from '../../types'
import { AiReportPanel } from './AiReportPanel'

const STAGE_LABELS: Record<string, string> = {
  resume_strength: 'Resume strength',
  role_match: 'Job-role match',
  technical_knowledge: 'Technical knowledge',
  problem_solving: 'Problem solving',
  communication: 'Communication',
  coding: 'Coding',
}

/** How the overall score was computed: weighted average over the measured stages only (weights re-normalised). */
function OverallCalculation({ stages, weights }: { stages: Record<string, { score: number | null; measured: boolean }>; weights?: Record<string, number> }) {
  if (!weights) return null
  const measured = Object.entries(stages).filter(([k, s]) => s.measured && s.score != null && weights[k] != null)
  const skipped = Object.entries(stages).filter(([k, s]) => !(s.measured && s.score != null) && weights[k] != null)
  const total = measured.reduce((sum, [k]) => sum + weights[k], 0)
  if (!measured.length || total <= 0) return null
  return (
    <details className="rounded-lg border border-border p-3 text-sm text-text-secondary">
      <summary className="cursor-pointer font-medium text-text">How the overall score is calculated</summary>
      <p className="mt-2">Weighted average of the measured stages. Weights are re-normalised over the stages that were measured.</p>
      <ul className="mt-2 space-y-1">
        {measured.map(([k, s]) => (
          <li key={k}>
            {STAGE_LABELS[k] ?? k}: {s.score}/100 × {Math.round((weights[k] / total) * 1000) / 10}%
          </li>
        ))}
      </ul>
      {skipped.length > 0 && (
        <p className="mt-2">Not measured, so excluded (not counted as zero): {skipped.map(([k]) => STAGE_LABELS[k] ?? k).join(', ')}.</p>
      )}
    </details>
  )
}

/** Stage 4: per-stage scores, gaps and the personalised training plan, from the backend assessment. */
export function FinalReport({ assessment, interviewId }: { assessment: FinalAssessment; interviewId?: string }) {
  const stages = assessment.stage_scores?.stages ?? {}
  const plan = assessment.training_plan
  const overall = assessment.stage_scores?.overall_score

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
            <p className="text-xs font-semibold uppercase tracking-wider text-primary">Stage 4 of 4 · Final report</p>
            <h2 className="text-2xl font-bold text-text">Final Interview Report</h2>
            {assessment.candidate_summary && (
              <p className="mt-1 text-sm text-text-secondary">{assessment.candidate_summary}</p>
            )}
          </div>
          <div className="sm:text-right">
            <p className="text-sm text-text-secondary">Overall</p>
            <p className="text-3xl font-bold text-accent">{overall != null ? `${overall}/100` : 'n/a'}</p>
            {!assessment.stage_scores?.complete && (
              <p className="text-xs text-text-secondary">Based on measured stages only</p>
            )}
          </div>
        </div>

        {Object.keys(stages).length === 0 && (
          <p className="rounded-lg border border-dashed border-border p-4 text-sm text-text-secondary">
            No stage scores were recorded for this attempt.
          </p>
        )}
        {overall != null && <OverallCalculation stages={stages} weights={assessment.stage_scores?.weights} />}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(stages).map(([key, stage]) => (
            <div key={key} className="rounded-lg border border-border bg-surface-light/30 p-3">
              <h3 className="text-sm font-normal text-text-secondary">{STAGE_LABELS[key] ?? key}</h3>
              <p className={`text-xl font-bold ${stage.measured && stage.score != null ? 'text-text' : 'text-text-secondary'}`}>
                {stage.measured && stage.score != null ? `${stage.score}/100` : 'Not measured'}
              </p>
              <p className="text-xs text-text-secondary">{stage.detail}</p>
            </div>
          ))}
        </div>
      </Card>

      {interviewId && <AiReportPanel interviewId={interviewId} />}

      {(assessment.misconceptions_detected?.length ?? 0) > 0 && (
        <Card>
          <h3 className="mb-3 text-lg font-bold text-text">Misconceptions to correct</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm text-text-secondary">
            {assessment.misconceptions_detected!.map((m, i) => <li key={i}>{m}</li>)}
          </ul>
        </Card>
      )}

      {plan && (
        <Card className="space-y-5">
          <div className="flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-accent" aria-hidden />
            <h3 className="text-lg font-bold text-text">Personalised Training Plan</h3>
          </div>
          {!plan.has_gaps ? (
            <p className="text-sm text-text-secondary">No measurable gaps were found in this attempt.</p>
          ) : (
            <>
              <ol className="space-y-4">
                {plan.focus_areas.map((area, i) => (
                  <li key={i} className="rounded-lg border border-border p-4">
                    <h4 className="font-semibold text-text">{area.focus}</h4>
                    <p className="text-xs text-text-secondary">Why: {area.reason}</p>
                    {area.target && <p className="mt-1 text-xs font-medium text-accent">Target: {area.target}</p>}
                    {area.practice.length > 0 && (
                      <ul className="mt-2 list-disc pl-5 text-sm text-text-secondary">
                        {area.practice.map((p, j) => <li key={j}>{p}</li>)}
                      </ul>
                    )}
                    {area.resources.length > 0 && (
                      <ul className="mt-2 flex flex-wrap gap-3 text-sm">
                        {area.resources.map((r) => (
                          <li key={r.url}>
                            <a href={r.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 rounded text-primary underline-offset-2 hover:underline">
                              {r.title} <ExternalLink className="h-3 w-3" aria-hidden />
                              <span className="sr-only">(opens in a new tab)</span>
                            </a>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                ))}
              </ol>
              <div>
                <div className="mb-2 flex items-center gap-2">
                  <CalendarDays className="h-4 w-4 text-accent" aria-hidden />
                  <h4 className="font-semibold text-text">Roadmap</h4>
                </div>
                <ul className="space-y-1 text-sm text-text-secondary">
                  {plan.schedule.map((w) => (
                    <li key={w.week}><span className="font-semibold text-text">Week {w.week}:</span> {w.focus_areas.join(', ')}</li>
                  ))}
                </ul>
              </div>
            </>
          )}
          <p className="text-xs text-text-secondary">{plan.basis}</p>
        </Card>
      )}
    </div>
  )
}
