import { Badge } from '../ui/Badge'
import { Card } from '../ui/Card'
import { EmptyState } from '../ui/StateMessage'
import { ScoreBar, ScoreRing } from './EvaluationView'
import { difficultyTone, labelFor } from './codingUtils'
import type { CodingSessionStatus, CodingSummary } from '../../types/coding'

const ENDED_BY: Record<string, string> = {
  candidate: 'You finished the round',
  all_problems: 'All problems were answered',
  no_more_problems: 'No further role-relevant problem was available',
  time_limit: 'The time limit was reached',
}

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface-light/30 p-3">
      <p className="text-xs text-text-secondary">{label}</p>
      <p className="text-xl font-bold text-text">{value}</p>
      {hint && <p className="text-xs text-text-secondary">{hint}</p>}
    </div>
  )
}

/** Stage 3 results: every number comes from the backend's session summary. */
export function ResultsView({ summary, status }: { summary: CodingSummary; status: CodingSessionStatus }) {
  const skills = Object.entries(summary.skill_performance ?? {}).sort((a, b) => b[1].score - a[1].score)
  const langs = Object.entries(summary.language_proficiency ?? {})
  const cu = summary.complexity_understanding
  const cq = summary.code_quality
  const tm = summary.time_management
  const rate = summary.test_success_rate

  return (
    <div className="space-y-5" data-testid="coding-results">
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center gap-5">
          <ScoreRing score={summary.coding_score} label="Coding score" size={112} />
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold uppercase tracking-wider text-primary">Stage 3 of 4 · Coding round results</p>
            <h2 className="text-2xl font-bold text-text">
              Coding score: {summary.coding_score != null ? `${summary.coding_score}/100` : 'Not available'}
            </h2>
            <p className="text-sm text-text-secondary">
              {status === 'expired' ? 'The round ended when time ran out.' : tm?.ended_by ? ENDED_BY[tm.ended_by] ?? '' : ''}
              {summary.level?.start ? ` Starting level: ${summary.level.start}.` : ''}
            </p>
            {summary.level?.reason && <p className="text-xs text-text-secondary">{summary.level.reason}</p>}
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Test success rate" value={rate != null ? `${Math.round(rate * 1000) / 10}%` : 'Not available'} />
          <Stat label="Problems attempted" value={String(summary.problems_attempted ?? 0)} />
          <Stat label="Problems submitted" value={String(summary.problems_completed ?? 0)} />
          <Stat label="Fully solved" value={String(summary.problems_fully_solved ?? 0)} />
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="space-y-3">
          <h3 className="text-lg font-bold text-text">Skill performance</h3>
          {skills.length === 0 ? (
            <EmptyState compact title="No skills measured" message="No problem was submitted, so no skill could be scored." />
          ) : (
            <div className="space-y-3">
              {skills.map(([name, s]) => (
                <ScoreBar key={name} label={name} value={s.score} max={100} note={`${s.problems} problem${s.problems === 1 ? '' : 's'}`} />
              ))}
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <h4 className="text-sm font-semibold text-text">Strong areas</h4>
              {summary.strong_areas?.length ? (
                <ul className="mt-1 flex flex-wrap gap-1.5">{summary.strong_areas.map((a) => <li key={a}><Badge tone="success" size="md">{a}</Badge></li>)}</ul>
              ) : <p className="text-sm text-text-secondary">None identified (score 80+ needed).</p>}
            </div>
            <div>
              <h4 className="text-sm font-semibold text-text">Weak areas</h4>
              {summary.weak_areas?.length ? (
                <ul className="mt-1 flex flex-wrap gap-1.5">{summary.weak_areas.map((a) => <li key={a}><Badge tone="error" size="md">{a}</Badge></li>)}</ul>
              ) : <p className="text-sm text-text-secondary">None identified.</p>}
            </div>
          </div>
          {summary.not_assessed_areas?.length ? (
            <p className="text-sm text-text-secondary">
              Not assessed (problems skipped or not reached, so no evidence either way): {summary.not_assessed_areas.join(', ')}.
            </p>
          ) : null}
        </Card>

        <Card className="space-y-4">
          <h3 className="text-lg font-bold text-text">How you worked</h3>
          <section>
            <h4 className="text-sm font-semibold text-text">Language proficiency</h4>
            {langs.length === 0 ? (
              <p className="text-sm text-text-secondary">Not assessed: no submission.</p>
            ) : (
              <ul className="mt-1 space-y-1 text-sm text-text-secondary">
                {langs.map(([l, v]) => (
                  <li key={l}><span className="font-semibold text-text">{l}</span>: average {v.average_score}/100 over {v.problems} problem{v.problems === 1 ? '' : 's'}</li>
                ))}
              </ul>
            )}
          </section>
          <section>
            <h4 className="text-sm font-semibold text-text">Complexity understanding <span className="font-normal text-text-secondary">(automated estimate)</span></h4>
            <p className="text-sm text-text-secondary">
              {cu && cu.rate != null
                ? `Efficiency averaged ${Math.round(cu.rate * 100)}% of the available points over ${cu.assessed} assessed problem${cu.assessed === 1 ? '' : 's'}; ${cu.met_expected} reached the expected complexity.`
                : `Not assessed${cu?.note ? `: ${cu.note}` : '.'}`}
            </p>
          </section>
          <section>
            <h4 className="text-sm font-semibold text-text">Code quality <span className="font-normal text-text-secondary">(automated checks)</span></h4>
            <p className="text-sm text-text-secondary">
              {cq && cq.average_score_10 != null
                ? `Average ${cq.average_score_10}/10${cq.method ? ` (${cq.method})` : ''}.`
                : cq?.note ?? 'Not assessed.'}
            </p>
          </section>
          <section>
            <h4 className="text-sm font-semibold text-text">Time management</h4>
            {tm ? (
              <ul className="text-sm text-text-secondary">
                <li>Total time: {tm.total_minutes != null ? `${tm.total_minutes} min` : '—'}{tm.time_limit_minutes != null ? ` of ${tm.time_limit_minutes} min` : ''}</li>
                {tm.estimated_minutes != null && <li>Estimated for these problems: {tm.estimated_minutes} min</li>}
                {tm.minutes_per_problem?.length > 0 && <li>Per submitted problem: {tm.minutes_per_problem.map((m) => `${m} min`).join(', ')}</li>}
              </ul>
            ) : <p className="text-sm text-text-secondary">Not available.</p>}
          </section>
        </Card>
      </div>

      {summary.problems?.length > 0 && (
        <Card>
          <h3 className="mb-3 text-lg font-bold text-text">Problems</h3>
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="text-text-secondary">
                <tr>
                  <th scope="col" className="py-1.5 pr-3 font-semibold">#</th>
                  <th scope="col" className="py-1.5 pr-3 font-semibold">Problem</th>
                  <th scope="col" className="py-1.5 pr-3 font-semibold">Status</th>
                  <th scope="col" className="py-1.5 pr-3 font-semibold">Language</th>
                  <th scope="col" className="py-1.5 pr-3 font-semibold">Tests</th>
                  <th scope="col" className="py-1.5 font-semibold">Score</th>
                </tr>
              </thead>
              <tbody>
                {summary.problems.map((p) => (
                  <tr key={p.position} className="border-t border-border text-text">
                    <td className="py-1.5 pr-3">{p.position + 1}</td>
                    <td className="py-1.5 pr-3">
                      {p.title ?? p.problem_id} <Badge tone={difficultyTone(p.difficulty)}>{p.difficulty}</Badge>
                    </td>
                    <td className="py-1.5 pr-3">{labelFor(p.status)}</td>
                    <td className="py-1.5 pr-3">{p.language ?? '—'}</td>
                    <td className="py-1.5 pr-3">{p.tests_total ? `${p.tests_passed ?? 0}/${p.tests_total}` : '—'}</td>
                    <td className="py-1.5 font-semibold">{p.score}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Card>
        <h3 className="mb-2 text-lg font-bold text-text">Recommended practice</h3>
        {summary.recommended_practice?.length ? (
          <ul className="grid gap-2 sm:grid-cols-2">
            {summary.recommended_practice.map((p) => (
              <li key={p.problem_id} className="rounded-lg border border-border p-3">
                <p className="font-semibold text-text">{p.title}</p>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  <Badge tone={difficultyTone(p.difficulty)}>{p.difficulty}</Badge>
                  {p.topics.map((t) => <Badge key={t}>{t}</Badge>)}
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-text-secondary">No extra practice recommended: no weak coding area was measured.</p>
        )}
      </Card>
    </div>
  )
}
