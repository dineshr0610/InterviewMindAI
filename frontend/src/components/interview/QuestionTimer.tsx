import { useEffect, useState } from 'react'
import { Clock3 } from 'lucide-react'

interface InterviewDurationProps {
  startTime: number
}

export function QuestionTimer({ startTime }: InterviewDurationProps) {
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    const update = () => {
      setElapsed(Math.floor((Date.now() - startTime) / 1000))
    }

    update()
    const interval = window.setInterval(update, 1000)

    return () => window.clearInterval(interval)
  }, [startTime])

  const minutes = Math.floor(elapsed / 60)
  const seconds = elapsed % 60
  const formatted = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`

  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-surface-light/60 px-4 py-2.5">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
        <Clock3 size={20} aria-hidden />
      </div>

      <div>
        <div className="text-xs font-semibold uppercase tracking-wider text-text-secondary">
          Interview Duration
        </div>
        <div className="font-mono text-xl font-bold tracking-widest text-text" aria-label={`Elapsed ${minutes} minutes ${seconds} seconds`} role="timer">
          {formatted}
        </div>
      </div>
    </div>
  )
}
