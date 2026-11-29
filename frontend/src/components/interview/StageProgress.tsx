import { Check, Minus } from 'lucide-react'
import { cn } from '../../utils/cn'

export type StageKey = 'resume' | 'interview' | 'coding' | 'report'

const STAGES: { key: StageKey; label: string; short: string }[] = [
  { key: 'resume', label: 'Resume & Role Match', short: 'Resume' },
  { key: 'interview', label: 'Technical Interview', short: 'Interview' },
  { key: 'coding', label: 'Coding Test', short: 'Coding' },
  { key: 'report', label: 'Final Report & Plan', short: 'Report' },
]

interface StageProgressProps {
  current: StageKey
  completed: StageKey[]
  skipped?: StageKey[]
  className?: string
}

/** Shows where the candidate is in the fixed four-stage workflow. */
export function StageProgress({ current, completed, skipped = [], className }: StageProgressProps) {
  return (
    <nav aria-label="Interview progress" className={className}>
      <ol className="grid grid-cols-2 gap-2 md:grid-cols-4">
        {STAGES.map((stage, index) => {
          const isSkipped = skipped.includes(stage.key)
          const done = completed.includes(stage.key) && !isSkipped
          const active = stage.key === current
          const state = done ? (active ? 'Completed · current' : 'Completed') : active ? 'Current stage' : isSkipped ? 'Skipped' : 'Upcoming'
          return (
            <li
              key={stage.key}
              aria-current={active ? 'step' : undefined}
              className={cn(
                'flex min-w-0 items-center gap-2.5 rounded-xl border px-3 py-2.5',
                active
                  ? 'border-primary bg-primary/10'
                  : done
                    ? 'border-accent/40 bg-accent/5'
                    : 'border-border bg-surface/60'
              )}
            >
              <span
                aria-hidden
                className={cn(
                  'flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold',
                  active
                    ? 'bg-primary text-background'
                    : done
                      ? 'bg-accent text-background'
                      : 'border border-border text-text-secondary'
                )}
              >
                {done ? <Check className="h-4 w-4" /> : isSkipped ? <Minus className="h-4 w-4" /> : index + 1}
              </span>
              <span className="min-w-0">
                <span className={cn('block text-sm font-semibold leading-snug', active || done ? 'text-text' : 'text-text-secondary')}>
                  <span className="sr-only">Stage {index + 1}: </span>
                  <span className="sm:hidden">{stage.short}</span>
                  <span className="hidden sm:inline">{stage.label}</span>
                </span>
                <span
                  className={cn(
                    'block text-xs',
                    active ? 'text-primary' : done ? 'text-accent' : isSkipped ? 'text-warning' : 'text-text-secondary'
                  )}
                >
                  {state}
                </span>
              </span>
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
