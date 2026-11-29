import { motion } from 'framer-motion'
import { Card } from '../ui/Card'
import { Evaluation } from '../../types'
import { Star, TrendingUp, TrendingDown, AlertCircle, CheckCircle, Loader2, Zap } from 'lucide-react'

interface PerformancePanelProps {
  evaluation: Evaluation | null
  isLoading: boolean
  hasActiveQuestion: boolean
  hasAnswerInProgress: boolean
  currentDifficulty?: string
}

export function PerformancePanel({
  evaluation,
  isLoading,
  hasActiveQuestion,
  hasAnswerInProgress,
  currentDifficulty,
}: PerformancePanelProps) {
  // While submitting, show evaluating.
  if (isLoading) {
    return (
      <Card className="space-y-4" aria-busy="true">
        <div className="flex items-center gap-2 text-text">
          <Loader2 className="h-5 w-5 animate-spin text-primary" aria-hidden />
          <h2 className="font-semibold">Evaluating...</h2>
        </div>
        <p className="text-sm text-text-secondary" role="status" aria-live="polite">
          The AI is reviewing your response.
        </p>
        <div className="space-y-3" aria-hidden>
          <div className="h-4 bg-surface-light rounded animate-pulse" />
          <div className="h-4 bg-surface-light rounded animate-pulse w-3/4" />
          <div className="h-4 bg-surface-light rounded animate-pulse w-1/2" />
        </div>
      </Card>
    )
  }

  // No evaluation yet — show waiting-for-response state.
  if (!evaluation) {
    return (
      <Card className="space-y-4">
        <div className="flex items-center gap-2">
          <Star className="h-5 w-5 text-primary" aria-hidden />
          <h2 className="font-semibold text-text">Performance</h2>
        </div>
        <div className="flex items-center justify-center rounded-lg border border-dashed border-border py-6 text-center" role="status" aria-live="polite">
          {hasAnswerInProgress ? (
            <div className="space-y-2">
              <p className="text-text-secondary text-sm">Recording your response...</p>
            </div>
          ) : (
            <p className="text-text-secondary text-sm">
              {hasActiveQuestion ? 'Waiting for response...' : 'Waiting for a question...'}
            </p>
          )}
        </div>
        <p className="text-xs text-text-secondary text-center">
          Performance appears after you submit an answer.
        </p>
      </Card>
    )
  }

  const scorePercentage = (evaluation.score / 10) * 100
  const scoreColor =
    evaluation.score >= 7
      ? 'text-accent'
      : evaluation.score >= 5
        ? 'text-warning'
        : 'text-error'

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      aria-live="polite"
    >
      <Card className="space-y-6">
        {/* Score Section */}
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Star className={`h-5 w-5 ${scoreColor}`} aria-hidden />
            <h2 className="font-semibold text-text">Performance Score</h2>
          </div>
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className={`text-3xl font-bold ${scoreColor}`}>
                {evaluation.score}
              </span>
              <span className="text-sm text-text-secondary">/ 10</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-surface-light" role="progressbar" aria-label="Answer score" aria-valuenow={evaluation.score} aria-valuemin={0} aria-valuemax={10}>
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${scorePercentage}%` }}
                transition={{ duration: 0.5, ease: 'easeOut' }}
                className={`h-full rounded-full ${
                  scoreColor === 'text-accent'
                    ? 'bg-accent'
                    : scoreColor === 'text-warning'
                      ? 'bg-warning'
                      : 'bg-error'
                }`}
              />
            </div>
          </div>
        </div>

        {/* Real-Time Adaptive Difficulty Feedback Banner */}
        <div
          className={`p-3.5 rounded-xl border flex items-start gap-3 text-xs ${
            evaluation.score >= 8
              ? 'border-accent/40 bg-accent/10 text-accent'
              : evaluation.score <= 4
                ? 'border-error/40 bg-error/10 text-error'
                : 'border-warning/40 bg-warning/10 text-warning'
          }`}
        >
          {evaluation.score >= 8 ? (
            <div className="mt-0.5 flex-shrink-0 rounded-lg bg-accent/20 p-1.5 text-accent">
              <TrendingUp className="h-4 w-4" aria-hidden />
            </div>
          ) : evaluation.score <= 4 ? (
            <div className="mt-0.5 flex-shrink-0 rounded-lg bg-error/20 p-1.5 text-error">
              <TrendingDown className="h-4 w-4" aria-hidden />
            </div>
          ) : (
            <div className="mt-0.5 flex-shrink-0 rounded-lg bg-warning/20 p-1.5 text-warning">
              <Zap className="h-4 w-4" aria-hidden />
            </div>
          )}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-bold text-[13px]">
                {evaluation.score >= 8
                  ? `▲ Adaptive Difficulty Scaled UP (${evaluation.difficulty || currentDifficulty || 'Advanced'})`
                  : evaluation.score <= 4
                    ? `▼ Adaptive Difficulty Calibrated (${evaluation.difficulty || currentDifficulty || 'Foundational'})`
                    : `▶ Difficulty Maintained (${evaluation.difficulty || currentDifficulty || 'Intermediate'})`}
              </span>
            </div>
            <p className="mt-1 text-text-secondary leading-relaxed">
              {evaluation.score >= 8
                ? `High technical proficiency (${evaluation.score}/10) detected. Next question will test deeper edge cases & complexity.`
                : evaluation.score <= 4
                  ? `Conceptual gap detected (${evaluation.score}/10). Calibrating next question to reinforce core fundamentals.`
                  : `Solid response (${evaluation.score}/10). Continuing at current assessment depth.`}
            </p>
          </div>
        </div>

        {/* Feedback Section */}
        {evaluation.feedback && (
          <div className="space-y-2">
            <h3 className="font-semibold text-text">Feedback</h3>
            <p className="text-sm text-text-secondary leading-relaxed">
              {evaluation.feedback}
            </p>
          </div>
        )}

        {/* Strengths Section */}
        {evaluation.strengths.length > 0 && (
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <CheckCircle className="h-5 w-5 text-accent" aria-hidden />
              <h3 className="font-semibold text-text">Strengths</h3>
            </div>
            <ul className="space-y-2">
              {evaluation.strengths.map((strength, index) => (
                <motion.li
                  key={index}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="flex items-start gap-2 text-sm text-text-secondary"
                >
                  <span className="text-accent mt-1">•</span>
                  <span>{strength}</span>
                </motion.li>
              ))}
            </ul>
          </div>
        )}

        {/* Improvements Section */}
        {evaluation.weaknesses.length > 0 && (
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-warning" aria-hidden />
              <h3 className="font-semibold text-text">Areas to Improve</h3>
            </div>
            <ul className="space-y-2">
              {evaluation.weaknesses.map((weakness, index) => (
                <motion.li
                  key={index}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="flex items-start gap-2 text-sm text-text-secondary"
                >
                  <span className="text-warning mt-1">•</span>
                  <span>{weakness}</span>
                </motion.li>
              ))}
            </ul>
          </div>
        )}

        {/* Next Question Hint */}
        {evaluation.nextQuestion && (
          <div className="border-t border-border pt-4">
            <div className="flex items-start gap-2 text-xs text-text-secondary">
              <TrendingUp className="h-4 w-4 flex-shrink-0 mt-0.5" />
              <span>Next question is loading...</span>
            </div>
          </div>
        )}
      </Card>
    </motion.div>
  )
}
