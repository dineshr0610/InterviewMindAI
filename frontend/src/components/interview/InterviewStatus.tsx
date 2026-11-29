import { motion } from 'framer-motion'
import type { ReactNode } from 'react'
import { QuestionTimer } from './QuestionTimer'
import { Button } from '../ui/Button'
import { LogOut, FileText } from 'lucide-react'

interface InterviewStatusProps {
  candidateName: string
  resumeUsed: boolean
  questionNumber: number
  totalQuestions: number | null
  startTime: number
  onEndInterview: () => void
  endDisabled: boolean
  difficulty?: string
}

export function InterviewStatus({
  candidateName,
  resumeUsed,
  questionNumber,
  totalQuestions,
  startTime,
  onEndInterview,
  endDisabled,
  difficulty = 'Easy',
}: InterviewStatusProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      className="grid grid-cols-2 gap-4 rounded-xl border border-border bg-surface/60 p-4 sm:grid-cols-3 lg:flex lg:flex-wrap lg:items-center lg:justify-between"
    >
      <StatusItem
        label="Candidate"
        value={
          <span className="flex min-w-0 flex-wrap items-center gap-1.5 font-semibold text-text">
            <span className="truncate">{candidateName}</span>
            {resumeUsed && (
              <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
                <FileText className="h-3 w-3" aria-hidden />
                Resume-Based
              </span>
            )}
          </span>
        }
      />

      <StatusItem
        label="Interview Type"
        value={resumeUsed ? 'Resume-Based' : 'Foundational'}
      />

      <StatusItem
        label="Adaptive AI Level"
        value={
          <span className="flex items-center gap-1.5 font-semibold">
            {difficulty === 'Hard' ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-error/40 bg-error/10 px-2.5 py-0.5 text-xs font-semibold text-error">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-error" aria-hidden />
                Hard (Advanced)
              </span>
            ) : difficulty === 'Medium' ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-warning/40 bg-warning/10 px-2.5 py-0.5 text-xs font-semibold text-warning">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-warning" aria-hidden />
                Medium (Intermediate)
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 rounded-full border border-accent/40 bg-accent/10 px-2.5 py-0.5 text-xs font-semibold text-accent">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" aria-hidden />
                Easy (Foundational)
              </span>
            )}
          </span>
        }
      />

      <StatusItem
        label="Question"
        value={
          totalQuestions && totalQuestions > 0
            ? `${questionNumber} / ${totalQuestions}`
            : String(questionNumber)
        }
      />

      <StatusItem label="Status" value={<LiveBadge />} />

      <div className="col-span-2 sm:col-span-1 lg:order-last">
        <QuestionTimer startTime={startTime} />
      </div>

      <Button
        variant="danger"
        size="sm"
        onClick={onEndInterview}
        disabled={endDisabled}
        className="col-span-2 sm:col-span-1"
      >
        <LogOut className="h-4 w-4" aria-hidden />
        End Interview
      </Button>
    </motion.div>
  )
}

function StatusItem({
  label,
  value,
}: {
  label: string
  value: ReactNode
}) {
  return (
    <div className="min-w-0">
      <p className="text-xs text-text-secondary">{label}</p>
      <div className="truncate">{value}</div>
    </div>
  )
}

function LiveBadge() {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="relative flex h-2.5 w-2.5" aria-hidden>
        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-accent opacity-75" />
        <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-accent" />
      </span>
      <span className="font-semibold text-accent">Live</span>
    </span>
  )
}
