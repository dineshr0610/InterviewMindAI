import { useState } from 'react'
import { ChevronDown, Clock, Cpu, Info, MemoryStick } from 'lucide-react'
import { Badge } from '../ui/Badge'
import { RichText, ValueView } from './RichText'
import { difficultyTone } from './codingUtils'
import type { CodingProblemView } from '../../types/coding'

function attributionText(a: unknown): string | null {
  if (!a) return null
  if (typeof a === 'string') return a
  if (typeof a === 'object') {
    const o = a as Record<string, unknown>
    const text = [o.text, o.attribution, o.name, o.title, o.license].filter((x) => typeof x === 'string').join(' · ')
    return text || null
  }
  return null
}

function reasons(r: CodingProblemView['selection_reason']): string[] {
  if (!r) return []
  return Array.isArray(r) ? r.filter(Boolean) : [r]
}

/** Left panel: everything the candidate needs to understand the problem. */
export function ProblemPanel({ problem }: { problem: CodingProblemView }) {
  const [whyOpen, setWhyOpen] = useState(false)
  const why = reasons(problem.selection_reason)
  const attribution = attributionText(problem.attribution)
  const isSql = problem.kind === 'sql'

  return (
    <article aria-labelledby="problem-title" className="space-y-5">
      <header className="space-y-2">
        <h2 id="problem-title" className="text-xl font-bold text-text">{problem.title}</h2>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={difficultyTone(problem.difficulty)} size="md">
            <span className="sr-only">Difficulty: </span>
            {problem.difficulty ? problem.difficulty[0].toUpperCase() + problem.difficulty.slice(1) : 'Unrated'}
          </Badge>
          {problem.kind === 'sql' && <Badge tone="primary" size="md">SQL</Badge>}
          {problem.topics.map((t) => (
            <Badge key={t} tone="neutral" size="md">{t}</Badge>
          ))}
        </div>
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-text-secondary">
          {problem.time_limit_ms != null && (
            <li className="inline-flex items-center gap-1"><Cpu className="h-3.5 w-3.5" aria-hidden />Time limit {problem.time_limit_ms} ms</li>
          )}
          {problem.memory_limit_mb != null && (
            <li className="inline-flex items-center gap-1"><MemoryStick className="h-3.5 w-3.5" aria-hidden />Memory limit {problem.memory_limit_mb} MB</li>
          )}
          {problem.estimated_minutes != null && (
            <li className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" aria-hidden />About {problem.estimated_minutes} min</li>
          )}
        </ul>
      </header>

      {(why.length > 0 || problem.adaptive_reason) && (
        <div className="rounded-lg border border-border bg-surface-light/30">
          <button
            type="button"
            aria-expanded={whyOpen}
            aria-controls="why-this-problem"
            onClick={() => setWhyOpen((v) => !v)}
            className="flex w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-left text-sm font-semibold text-text"
          >
            <span className="inline-flex items-center gap-2"><Info className="h-4 w-4 text-primary" aria-hidden />Why this problem?</span>
            <ChevronDown className={`h-4 w-4 text-text-secondary transition-transform ${whyOpen ? 'rotate-180' : ''}`} aria-hidden />
          </button>
          {whyOpen && (
            <div id="why-this-problem" className="space-y-2 px-3 pb-3 text-sm text-text-secondary">
              {problem.adaptive_reason && <p>{problem.adaptive_reason}</p>}
              {why.length > 0 && (
                <ul className="list-disc space-y-1 pl-5">
                  {why.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              )}
            </div>
          )}
        </div>
      )}

      <section aria-label="Problem statement">
        <RichText text={problem.statement} />
        {problem.description && problem.description !== problem.statement && (
          <RichText text={problem.description} className="mt-2 space-y-2 text-sm leading-relaxed text-text-secondary" />
        )}
      </section>

      {problem.signature?.function && !isSql && (
        <section>
          <h3 className="mb-1 text-sm font-semibold text-text">Function</h3>
          <code className="block overflow-x-auto rounded-lg bg-background p-2 font-mono text-xs text-text">
            {problem.signature.function}({(problem.signature.params ?? []).map((p) => `${p.name}${p.type ? `: ${p.type}` : ''}`).join(', ')})
            {problem.signature.returns ? ` -> ${problem.signature.returns}` : ''}
          </code>
        </section>
      )}

      {isSql && problem.sql_schema != null && (
        <section>
          <h3 className="mb-1 text-sm font-semibold text-text">Database schema</h3>
          <ValueView value={problem.sql_schema} mode="raw" />
        </section>
      )}

      {problem.input_format && (
        <section>
          <h3 className="mb-1 text-sm font-semibold text-text">Input</h3>
          <RichText text={problem.input_format} />
        </section>
      )}
      {problem.output_format && (
        <section>
          <h3 className="mb-1 text-sm font-semibold text-text">Output</h3>
          <RichText text={problem.output_format} />
        </section>
      )}
      {problem.constraints && (
        <section>
          <h3 className="mb-1 text-sm font-semibold text-text">Constraints</h3>
          <RichText text={problem.constraints} />
        </section>
      )}

      {problem.examples.length > 0 && (
        <section aria-labelledby="examples-heading" className="space-y-3">
          <h3 id="examples-heading" className="text-sm font-semibold text-text">Examples</h3>
          {problem.examples.map((ex, i) => (
            <div key={i} className="space-y-2 rounded-lg border border-border bg-background/60 p-3" data-testid="problem-example">
              <p className="text-xs font-semibold uppercase tracking-wide text-text-secondary">Example {i + 1}</p>
              <div>
                <p className="text-xs text-text-secondary">{isSql ? 'Data' : 'Input'}</p>
                <ValueView value={ex.input} signature={problem.signature} mode={isSql ? 'raw' : 'args'} />
              </div>
              <div>
                <p className="text-xs text-text-secondary">Expected output</p>
                <ValueView value={ex.expected} />
              </div>
              {ex.explanation && <p className="text-xs text-text-secondary"><span className="font-semibold text-text">Explanation: </span>{ex.explanation}</p>}
            </div>
          ))}
          {problem.hidden_test_count > 0 && (
            <p className="text-xs text-text-secondary">
              Your final submission is also checked against {problem.hidden_test_count} hidden test{problem.hidden_test_count === 1 ? '' : 's'}.
            </p>
          )}
        </section>
      )}

      {attribution && <p className="border-t border-border pt-3 text-xs text-text-secondary">Source: {attribution}</p>}
    </article>
  )
}
