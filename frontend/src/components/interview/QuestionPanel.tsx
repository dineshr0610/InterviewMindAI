import { motion } from 'framer-motion'
import { Card } from '../ui/Card'
import { Button } from '../ui/Button'
import { MessageCircle, Volume2, Square, FileText, Zap } from 'lucide-react'
import { useTextToSpeech } from '../../hooks/useTextToSpeech'

interface QuestionPanelProps {
  question: string
  questionNumber: number
  totalQuestions: number | null
  topic?: string
  difficulty?: string
  onSpeakStateChange?: (speaking: boolean) => void
}

export function QuestionPanel({
  question,
  questionNumber,
  totalQuestions,
  topic,
  difficulty = 'Easy',
  onSpeakStateChange,
}: QuestionPanelProps) {
  const { speaking, isSupported, speak, stop } = useTextToSpeech()

  const handleListen = () => {
    if (speaking) {
      stop()
      onSpeakStateChange?.(false)
    } else {
      onSpeakStateChange?.(true)
      speak(question)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      key={question}
    >
      <Card className="space-y-4">
        <div className="flex items-start gap-3">
          <div className="hidden h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-primary/20 sm:flex">
            <MessageCircle className="h-6 w-6 text-primary" aria-hidden />
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-primary">
                AI Interviewer · Question {questionNumber}
              </h2>
              {topic && (
                <span className="inline-flex items-center gap-1 rounded-full bg-surface-light px-2 py-0.5 text-[11px] font-medium text-text-secondary">
                  <FileText className="h-3 w-3" aria-hidden />
                  {topic}
                </span>
              )}
              {difficulty && (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold border ${
                    difficulty === 'Hard'
                      ? 'border-error/40 bg-error/10 text-error'
                      : difficulty === 'Medium'
                        ? 'border-warning/40 bg-warning/10 text-warning'
                        : 'border-accent/40 bg-accent/10 text-accent'
                  }`}
                >
                  <Zap className="h-3 w-3" aria-hidden />
                  Adaptive: {difficulty}
                </span>
              )}
            </div>

            <p className="break-words text-base font-semibold leading-relaxed text-text sm:text-lg" aria-live="polite">
              &ldquo;{question}&rdquo;
            </p>

            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-text-secondary">
              {totalQuestions && totalQuestions > 0 ? (
                <span className="font-medium">
                  Question {questionNumber} of {totalQuestions}
                </span>
              ) : (
                <span className="font-medium">Question {questionNumber}</span>
              )}
            </div>
          </div>
        </div>

        {isSupported && (
          <div className="flex justify-end">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleListen}
              aria-pressed={speaking}
            >
              {speaking ? (
                <Square className="h-4 w-4" aria-hidden />
              ) : (
                <Volume2 className="h-4 w-4" aria-hidden />
              )}
              {speaking ? 'Stop' : 'Listen to Question'}
            </Button>
          </div>
        )}
      </Card>
    </motion.div>
  )
}
