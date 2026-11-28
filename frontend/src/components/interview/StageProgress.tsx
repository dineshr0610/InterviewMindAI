import { Check } from 'lucide-react'

export type StageKey = 'resume' | 'interview' | 'coding' | 'report'

const STAGES: { key: StageKey; label: string }[] = [
  { key: 'resume', label: '1. Resume & Role Match' },
  { key: 'interview', label: '2. Technical Interview' },
  { key: 'coding', label: '3. Coding Test' },
  { key: 'report', label: '4. Final Report & Plan' },
]

interface StageProgressProps {
  current: StageKey
  completed: StageKey[]
  skipped?: StageKey[]
}

/** Shows where the candidate is in the fixed four-stage workflow. */
export function StageProgress({ current, completed, skipped = [] }: StageProgressProps) {
  return (
    <ol className="grid grid-cols-2 gap-2 md:grid-cols-4" aria-label="Interview stages">
      {STAGES.map((stage) => {
        const done = completed.includes(stage.key)
        const isSkipped = skipped.includes(stage.key)
        const active = stage.key === current
        return (
          <li
            key={stage.key}
            aria-current={active ? 'step' : undefined}
            className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm ${
              active
                ? 'border-primary bg-primary/10 text-text'
                : done
                  ? 'border-accent/40 text-text'
                  : 'border-surface-light text-text-secondary'
            }`}
          >
            {done && <Check className="h-4 w-4 text-accent" aria-hidden />}
            <span>{stage.label}</span>
            {isSkipped && <span className="ml-auto text-xs text-warning">skipped</span>}
          </li>
        )
      })}
    </ol>
  )
}
