import type { ReactNode } from 'react'
import { BookOpen, ThumbsDown, ThumbsUp, Wrench } from 'lucide-react'
import { RichText } from './RichText'
import type { CodingEvaluation } from '../../types/coding'

export function ScoreRing({ score, label, size = 96 }: { score: number | null; label: string; size?: number }) {
  const r = 40
  const c = 2 * Math.PI * r
  const pct = score == null ? 0 : Math.max(0, Math.min(100, score)) / 100
  const color = score == null ? 'var(--color-text-secondary)' : score >= 80 ? 'var(--color-accent)' : score >= 50 ? 'var(--color-warning)' : 'var(--color-error)'
  return (
    <div className="relative inline-flex shrink-0 items-center justify-center" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${score == null ? 'not available' : `${score} out of 100`}`}>
      <svg viewBox="0 0 100 100" className="h-full w-full -rotate-90" aria-hidden>
        <circle cx="50" cy="50" r={r} fill="none" stroke="var(--color-surface-light)" strokeWidth="10" />
        <circle cx="50" cy="50" r={r} fill="none" stroke={color} strokeWidth="10" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - pct)} />
      </svg>
      <span className="absolute text-xl font-bold text-text" aria-hidden>{score == null ? '—' : Math.round(score)}</span>
    </div>
  )
}

export function ScoreBar({ label, value, max, note }: { label: string; value: number | null | undefined; max: number; note?: string }) {
  const assessed = value != null
  const pct = assessed ? Math.max(0, Math.min(1, value! / max)) * 100 : 0
  return (
    <div>
      <div className="flex items-baseline justify-between gap-2 text-sm">
        <span className="text-text">{label}</span>
        <span className={assessed ? 'font-semibold text-text' : 'text-text-secondary'}>
          {assessed ? `${Math.round(value! * 10) / 10} / ${max}` : 'Not assessed'}
        </span>
      </div>
      <div
        className="mt-1 h-2 overflow-hidden rounded-full bg-surface-light"
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={assessed ? value! : undefined}
        aria-valuetext={assessed ? `${value} of ${max}` : 'Not assessed'}
      >
        <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
      </div>
      {note && <p className="mt-0.5 text-xs text-text-secondary">{note}</p>}
    </div>
  )
}

function List({ title, items, icon }: { title: string; items: string[] | undefined; icon: ReactNode }) {
  if (!items || items.length === 0) return null
  return (
    <section>
      <h4 className="mb-1 inline-flex items-center gap-1.5 text-sm font-semibold text-text">{icon}{title}</h4>
      <ul className="list-disc space-y-1 pl-5 text-sm text-text-secondary">
        {items.map((s, i) => <li key={i}>{s}</li>)}
      </ul>
    </section>
  )
}

interface Props {
  evaluation: CodingEvaluation
  optimalApproach?: string | null
  commonMistakes?: string[] | null
}

/** Server-computed evaluation of a final submission (score out of 100: 70 correctness / 15 efficiency / 15 quality). */
export function EvaluationView({ evaluation, optimalApproach, commonMistakes }: Props) {
  const weights = evaluation.breakdown?.weights ?? { correctness: 70, efficiency: 15, quality: 15 }
  const complexity = evaluation.breakdown?.complexity
  const quality = evaluation.breakdown?.quality
  const fb = evaluation.feedback
  const approach = optimalApproach ?? fb?.optimal_approach
  const mistakes = (fb?.common_mistakes_for_this_problem?.length ? fb.common_mistakes_for_this_problem : commonMistakes) ?? []

  return (
    <div className="space-y-5" data-testid="evaluation">
      <div className="flex flex-wrap items-center gap-4">
        <ScoreRing score={evaluation.score} label="Problem score" />
        <div className="min-w-[200px] flex-1 space-y-3">
          <ScoreBar label="Correctness" value={evaluation.correctness_score} max={weights.correctness ?? 70} />
          <ScoreBar label="Efficiency" value={evaluation.efficiency_score} max={weights.efficiency ?? 15} />
          <ScoreBar label="Code quality" value={evaluation.quality_score} max={weights.quality ?? 15} />
        </div>
      </div>

      {(complexity || quality) && (
        <div className="grid gap-3 sm:grid-cols-2">
          {complexity && (
            <section className="rounded-lg border border-border p-3 text-sm">
              <h4 className="font-semibold text-text">Complexity</h4>
              {complexity.status && complexity.status !== 'not_assessed' && (complexity.estimated_time || complexity.expected_time) ? (
                <dl className="mt-1 space-y-0.5 text-text-secondary">
                  {complexity.estimated_time && <div><dt className="inline">Your solution: </dt><dd className="inline font-mono text-text">{complexity.estimated_time}</dd></div>}
                  {complexity.expected_time && <div><dt className="inline">Expected time: </dt><dd className="inline font-mono text-text">{complexity.expected_time}</dd></div>}
                  {complexity.expected_space && <div><dt className="inline">Expected space: </dt><dd className="inline font-mono text-text">{complexity.expected_space}</dd></div>}
                </dl>
              ) : (
                <p className="mt-1 text-text-secondary">Not assessed</p>
              )}
              {complexity.method && <p className="mt-1 text-xs text-text-secondary">Method: {complexity.method}</p>}
              {complexity.notes?.length > 0 && (
                <ul className="mt-1 list-disc pl-5 text-xs text-text-secondary">{complexity.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
              )}
            </section>
          )}
          {quality && (
            <section className="rounded-lg border border-border p-3 text-sm">
              <h4 className="font-semibold text-text">Code quality</h4>
              <p className="mt-1 text-text-secondary">
                {quality.score_10 != null ? <><span className="font-semibold text-text">{quality.score_10}/10</span> (automated checks)</> : 'Not assessed'}
              </p>
              {quality.method && <p className="text-xs text-text-secondary">Method: {quality.method}</p>}
              {quality.issues?.length > 0 && (
                <ul className="mt-1 list-disc pl-5 text-xs text-text-secondary">{quality.issues.map((n, i) => <li key={i}>{n}</li>)}</ul>
              )}
            </section>
          )}
        </div>
      )}

      <List title="Strengths" items={fb?.strengths} icon={<ThumbsUp className="h-4 w-4 text-accent" aria-hidden />} />
      <List title="Weaknesses" items={fb?.weaknesses} icon={<ThumbsDown className="h-4 w-4 text-error" aria-hidden />} />
      <List title="Suggestions" items={fb?.suggestions} icon={<Wrench className="h-4 w-4 text-primary" aria-hidden />} />

      {approach && (
        <section className="rounded-lg border border-primary/30 bg-primary/5 p-3">
          <h4 className="mb-1 inline-flex items-center gap-1.5 text-sm font-semibold text-text"><BookOpen className="h-4 w-4 text-primary" aria-hidden />Optimal approach</h4>
          <RichText text={approach} />
        </section>
      )}

      {mistakes.length > 0 && (
        <section className="rounded-lg border border-border p-3">
          <h4 className="text-sm font-semibold text-text">Common mistakes for this problem</h4>
          <p className="mb-1 text-xs text-text-secondary">Reference material for this problem, not a judgement of your code.</p>
          <ul className="list-disc space-y-1 pl-5 text-sm text-text-secondary">{mistakes.map((m, i) => <li key={i}>{m}</li>)}</ul>
        </section>
      )}

      {fb?.evidence_note && <p className="text-xs text-text-secondary">{fb.evidence_note}</p>}
    </div>
  )
}
