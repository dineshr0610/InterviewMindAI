import { CheckCircle2, Lock, XCircle } from 'lucide-react'
import { Badge } from '../ui/Badge'
import { ValueView } from './RichText'
import { labelFor } from './codingUtils'
import type { CodingSignature, ExecutionReport, HiddenTestResult, VisibleTestResult } from '../../types/coding'

interface Props {
  execution: ExecutionReport
  signature?: CodingSignature | null
  isSql?: boolean
}

/** Execution report from the backend. Hidden tests show only pass/fail and an error category. */
export function ExecutionResult({ execution, signature, isSql }: Props) {
  const visible = execution.tests.filter((t): t is VisibleTestResult => t.visibility !== 'hidden')
  const hidden = execution.tests.filter((t): t is HiddenTestResult => t.visibility === 'hidden')
  const compileFailed = execution.status === 'compile_error' || execution.compile?.ok === false
  const ok = execution.total != null && execution.total > 0 && execution.passed === execution.total

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={compileFailed || execution.status === 'rejected' ? 'error' : ok ? 'success' : 'warning'} size="md">
          {labelFor(execution.status)}
        </Badge>
        {execution.total != null && (
          <span className="text-sm text-text">
            <span className="font-semibold">{execution.passed ?? 0}/{execution.total}</span> tests passed
          </span>
        )}
      </div>

      {execution.message && <p className="text-sm text-text-secondary">{execution.message}</p>}

      {compileFailed && execution.compile?.output && (
        <section aria-label="Compiler output">
          <h4 className="mb-1 text-sm font-semibold text-error">Compile error</h4>
          <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-lg border border-error/40 bg-background p-3 font-mono text-xs text-text">
            {execution.compile.output}
          </pre>
        </section>
      )}

      {visible.length > 0 && (
        <section aria-label="Example test results">
          <h4 className="mb-2 text-sm font-semibold text-text">
            Example tests{execution.visible_total != null ? ` · ${execution.visible_passed ?? 0}/${execution.visible_total} passed` : ''}
          </h4>
          <div className="overflow-x-auto rounded-lg border border-border">
            <table className="min-w-full text-left text-xs">
              <caption className="sr-only">Results for the visible example tests</caption>
              <thead className="bg-surface-light/60 text-text">
                <tr>
                  <th scope="col" className="px-2 py-1.5 font-semibold">#</th>
                  <th scope="col" className="px-2 py-1.5 font-semibold">Result</th>
                  <th scope="col" className="px-2 py-1.5 font-semibold">{isSql ? 'Data' : 'Input'}</th>
                  <th scope="col" className="px-2 py-1.5 font-semibold">Expected</th>
                  <th scope="col" className="px-2 py-1.5 font-semibold">Actual</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((t) => (
                  <tr key={`v-${t.index}`} className="border-t border-border align-top">
                    <td className="px-2 py-1.5 text-text-secondary">{t.index + 1}</td>
                    <td className="px-2 py-1.5">
                      <span className={`inline-flex items-center gap-1 font-semibold ${t.passed ? 'text-accent' : 'text-error'}`}>
                        {t.passed ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> : <XCircle className="h-3.5 w-3.5" aria-hidden />}
                        {labelFor(t.status)}
                      </span>
                      {(t.error || t.message) && (
                        <pre className="mt-1 max-w-[260px] whitespace-pre-wrap break-words font-mono text-[11px] text-text-secondary">{t.error || t.message}</pre>
                      )}
                    </td>
                    <td className="min-w-[120px] px-2 py-1.5"><ValueView value={t.input} signature={signature} mode={isSql ? 'raw' : 'args'} /></td>
                    <td className="min-w-[100px] px-2 py-1.5"><ValueView value={t.expected} /></td>
                    <td className="min-w-[100px] px-2 py-1.5">{'actual' in t && t.actual !== undefined ? <ValueView value={t.actual} /> : <span className="text-text-secondary">—</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {(hidden.length > 0 || (execution.hidden_total ?? 0) > 0) && (
        <section aria-label="Hidden test results" data-testid="hidden-tests">
          <h4 className="mb-2 inline-flex items-center gap-1.5 text-sm font-semibold text-text">
            <Lock className="h-3.5 w-3.5" aria-hidden />
            Hidden tests · {execution.hidden_passed ?? hidden.filter((h) => h.passed).length}/{execution.hidden_total ?? hidden.length} passed
          </h4>
          <ul className="flex flex-wrap gap-1.5">
            {hidden.map((t, i) => (
              <li key={`h-${t.index}`}>
                <Badge tone={t.passed ? 'success' : 'error'} size="md">
                  Hidden {i + 1}: {t.passed ? 'passed' : `failed · ${labelFor(t.status)}`}
                </Badge>
              </li>
            ))}
          </ul>
          <p className="mt-1 text-xs text-text-secondary">Hidden test inputs and expected outputs are not shown.</p>
        </section>
      )}

      {execution.stdout && (
        <section aria-label="Program output">
          <h4 className="mb-1 text-sm font-semibold text-text">Output (stdout)</h4>
          <pre className="max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-background p-3 font-mono text-xs text-text">{execution.stdout}</pre>
        </section>
      )}

      <dl className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
        <div><dt className="text-text-secondary">Wall time</dt><dd className="font-mono text-text">{execution.wall_ms != null ? `${execution.wall_ms} ms` : '—'}</dd></div>
        <div><dt className="text-text-secondary">CPU time</dt><dd className="font-mono text-text">{execution.cpu_ms != null ? `${execution.cpu_ms} ms` : '—'}</dd></div>
        <div><dt className="text-text-secondary">Peak memory</dt><dd className="font-mono text-text">{execution.peak_memory_kb != null ? `${execution.peak_memory_kb} KB` : '—'}</dd></div>
        <div><dt className="text-text-secondary">Runner</dt><dd className="font-mono text-text">{[execution.provider, execution.isolation].filter(Boolean).join(' · ') || '—'}</dd></div>
      </dl>
    </div>
  )
}
