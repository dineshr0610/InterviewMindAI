import { Fragment, type ReactNode } from 'react'
import { showArgs } from './codingUtils'
import type { CodingSignature } from '../../types/coding'

/** Inline `code` and **bold** spans, rendered as React nodes (never as HTML). */
function inline(text: string): ReactNode[] {
  const parts = text.split(/(`[^`]+`|\*\*[^*]+\*\*)/g)
  return parts.map((part, i) => {
    if (part.startsWith('`') && part.endsWith('`') && part.length > 1) {
      return (
        <code key={i} className="rounded bg-surface-light px-1 py-0.5 font-mono text-[0.85em] text-text">
          {part.slice(1, -1)}
        </code>
      )
    }
    if (part.startsWith('**') && part.endsWith('**') && part.length > 3) {
      return <strong key={i} className="text-text">{part.slice(2, -2)}</strong>
    }
    return <Fragment key={i}>{part}</Fragment>
  })
}

/** Small, safe renderer for the markdown-ish problem text: paragraphs, bullet lists, fenced code, inline code. */
export function RichText({ text, className }: { text: string | null | undefined; className?: string }) {
  if (!text) return null
  const blocks = text.replace(/\r\n/g, '\n').split(/\n{2,}/)
  return (
    <div className={className ?? 'space-y-2 text-sm leading-relaxed text-text-secondary'}>
      {blocks.map((block, i) => {
        if (block.startsWith('```')) {
          const body = block.replace(/^```[a-zA-Z]*\n?/, '').replace(/```\s*$/, '')
          return (
            <pre key={i} className="overflow-x-auto rounded-lg bg-background p-3 font-mono text-xs text-text">
              {body}
            </pre>
          )
        }
        const lines = block.split('\n')
        if (lines.every((l) => /^\s*[-*]\s+/.test(l))) {
          return (
            <ul key={i} className="list-disc space-y-1 pl-5">
              {lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*]\s+/, ''))}</li>)}
            </ul>
          )
        }
        return (
          <p key={i} className="whitespace-pre-line break-words">
            {inline(block)}
          </p>
        )
      })}
    </div>
  )
}

function isTable(v: unknown): v is { columns: string[]; rows: unknown[][] } {
  return Boolean(v && typeof v === 'object' && Array.isArray((v as any).columns) && Array.isArray((v as any).rows))
}

/** Displays a test input/output: SQL result tables, SQL scripts, or JSON values. */
export function ValueView({ value, signature, mode = 'value' }: { value: unknown; signature?: CodingSignature | null; mode?: 'args' | 'value' | 'raw' }) {
  if (isTable(value)) {
    return (
      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-left font-mono text-xs">
          <thead>
            <tr>
              {value.columns.map((c) => (
                <th key={c} scope="col" className="border border-border bg-surface-light px-2 py-1 font-semibold text-text">{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {value.rows.map((row, i) => (
              <tr key={i}>
                {row.map((cell, j) => (
                  <td key={j} className="border border-border px-2 py-1 text-text-secondary">{cell === null ? 'NULL' : String(cell)}</td>
                ))}
              </tr>
            ))}
            {value.rows.length === 0 && (
              <tr><td colSpan={value.columns.length} className="border border-border px-2 py-1 text-text-secondary">(no rows)</td></tr>
            )}
          </tbody>
        </table>
      </div>
    )
  }
  const text = mode === 'raw' && typeof value === 'string' ? value : mode === 'args' ? showArgs(value, signature) : showArgs(value)
  return <pre className="max-h-48 overflow-auto whitespace-pre-wrap break-all font-mono text-xs text-text">{text}</pre>
}
