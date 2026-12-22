import { useState, useCallback, useRef } from 'react'
import { InterviewSession, ChatMessage, InterviewHistory } from '../types'
import { interviewService } from '../services/interviewService'
import { parseEvaluation } from '../utils/parser'
import { clearActiveInterview, getActiveInterviewId, setActiveInterviewId } from '../services/activeInterview'

export function useInterview() {
  const [session, setSession] = useState<InterviewSession | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // true while a refresh is rebuilding the interview from the server
  const [restoring, setRestoring] = useState<boolean>(() => getActiveInterviewId() !== null)

  const submittingRef = useRef(false)

  const startInterview = useCallback(
    async (
      candidateName: string,
      jobRole: string,
      topic?: string,
      difficulty?: 'Easy' | 'Medium' | 'Hard',
      resumeText?: string,
      resumeFile?: string
    ) => {
      try {
        setIsLoading(true)
        setError(null)
        submittingRef.current = false

        const response = await interviewService.startInterview({
          candidate_name: candidateName,
          job_role: jobRole,
          // Let the backend select a role-aware baseline topic unless the
          // candidate explicitly selected a technical topic.
          topic: topic || undefined,
          difficulty: difficulty || 'Easy',
          resume_text: resumeText,
        })

        const initialQuestion = response.question || response.first_question

        if (!initialQuestion) {
          throw new Error('Backend did not return the first interview question.')
        }

        const initialDifficulty = response.difficulty || difficulty || 'Easy'

        const initialMessages: ChatMessage[] = [
          {
            id: 'question-1',
            type: 'question',
            content: initialQuestion,
            timestamp: Date.now(),
            difficulty: initialDifficulty,
          },
        ]

        setActiveInterviewId(response.interview_id)
        setSession({
          id: response.interview_id,
          candidateName,
          role: jobRole,
          topic: topic || jobRole,
          difficulty: initialDifficulty,
          currentDifficulty: initialDifficulty,
          previousDifficulty: initialDifficulty,
          difficultyShift: 'unchanged',
          startTime: Date.now(),
          messages: initialMessages,
          isLoading: false,
          resumeFile: resumeFile || undefined,
          resumeContext: resumeText || undefined,
          resumeUsed: Boolean(resumeText),
        })

        return response
      } catch (err) {
        const errorMsg =
          err instanceof Error ? err.message : 'Failed to start interview'

        setError(errorMsg)
        console.error('[useInterview] Start interview error:', err)
        throw err
      } finally {
        setIsLoading(false)
      }
    },
    []
  )

  const submitAnswer = useCallback(
    async (answer: string) => {
      if (!session) {
        throw new Error('No active interview session')
      }

      if (session.endTime) {
        return {
          evaluation: session.currentEvaluation,
          nextQuestion: null,
          completed: true,
        }
      }

      if (submittingRef.current || isLoading) {
        return null
      }

      const trimmedAnswer = answer ? answer.trim() : ''
      if (trimmedAnswer.length < 10) {
        const validationError = 'Answer must be at least 10 non-whitespace characters.'
        setError(validationError)
        throw new Error(validationError)
      }

      const answeredQuestionCount = session.messages.filter(
        (m) => m.type === 'answer'
      ).length

      const currentQuestion = session.messages
        .filter((m) => m.type === 'question')
        .pop()

      if (!currentQuestion) {
        throw new Error('No active question found.')
      }

      try {
        submittingRef.current = true
        setIsLoading(true)
        setError(null)

        const answerMessage: ChatMessage = {
          id: `answer-${Date.now()}`,
          type: 'answer',
          content: trimmedAnswer,
          timestamp: Date.now(),
        }

        setSession((prev) =>
          prev
            ? {
              ...prev,
              messages: [...prev.messages, answerMessage],
            }
            : null
        )

        const response = await interviewService.submitAnswer({
          interview_id: session.id,
          answer: trimmedAnswer,
          // One key per question number: retries are replayed, an identical answer to the next question is not.
          idempotency_key: `${session.id}:answer:${answeredQuestionCount + 1}`,
        })

        const evaluation = parseEvaluation(
          response.evaluation || response
        )

        const prevDiff = session.currentDifficulty || session.difficulty || 'Easy'
        const score = evaluation.score

        // Compute adaptive difficulty level
        let nextDiff = response.difficulty || response.evaluation?.difficulty
        if (!nextDiff) {
          if (score >= 8) {
            nextDiff = prevDiff === 'Easy' ? 'Medium' : 'Hard'
          } else if (score <= 4) {
            nextDiff = prevDiff === 'Hard' ? 'Medium' : 'Easy'
          } else {
            nextDiff = prevDiff
          }
        }

        let shift: 'increased' | 'decreased' | 'unchanged' = 'unchanged'
        if (score >= 8) {
          shift = 'increased'
        } else if (score <= 4) {
          shift = 'decreased'
        }

        evaluation.difficulty = nextDiff
        evaluation.difficultyShift = shift

        const newAnsweredCount = answeredQuestionCount + 1

        // Store the evaluation permanently in the timeline.
        const evaluationMessage: ChatMessage = {
          id: `evaluation-${newAnsweredCount}-${Date.now()}`,
          type: 'evaluation',
          content: evaluation.feedback || `Score: ${evaluation.score}/10`,
          timestamp: Date.now(),
          difficulty: nextDiff,
          evaluation,
        }

        const nextQ =
          response.next_question ||
          response.nextQuestion ||
          evaluation.nextQuestion

        if (nextQ) {
          const existingQuestions = session.messages
            .filter((m) => m.type === 'question')
            .map((q) => q.content.trim().toLowerCase())

          const duplicateQuestion = existingQuestions.includes(
            nextQ.trim().toLowerCase()
          )

          if (duplicateQuestion) {
            throw new Error(
              'The AI returned a duplicate question. Please restart the interview.'
            )
          }

          const questionMessage: ChatMessage = {
            id: `question-${newAnsweredCount + 1}-${Date.now()}`,
            type: 'question',
            content: nextQ.trim(),
            timestamp: Date.now(),
            difficulty: nextDiff,
          }

          setSession((prev) =>
            prev
              ? {
                ...prev,
                currentDifficulty: nextDiff,
                previousDifficulty: prevDiff,
                difficultyShift: shift,
                messages: [
                  ...prev.messages,
                  evaluationMessage,
                  questionMessage,
                ],
                currentEvaluation: evaluation,
              }
              : null
          )
        } else {
          setSession((prev) =>
            prev
              ? {
                ...prev,
                currentDifficulty: nextDiff,
                previousDifficulty: prevDiff,
                difficultyShift: shift,
                messages: [...prev.messages, evaluationMessage],
                currentEvaluation: evaluation,
              }
              : null
          )
        }

        if (response.status === 'completed') {
          const results: InterviewHistory | undefined = await interviewService.getHistory(session.id)
          clearActiveInterview()
          setSession((prev) => prev ? { ...prev, endTime: Date.now(), results } : null)
        }

        return {
          evaluation,
          nextQuestion: nextQ || null,
          completed: false,
        }
      } catch (err) {
        const errorMsg =
          err instanceof Error
            ? err.message
            : 'Failed to submit answer'

        setError(errorMsg)
        console.error('[useInterview] Submit answer error:', err)
        throw err
      } finally {
        submittingRef.current = false
        setIsLoading(false)
      }
    },
    [session, isLoading]
  )

  const endInterview = useCallback(async () => {
    if (!session) {
      throw new Error('No active interview session')
    }

    if (session.endTime) {
      return
    }

    try {
      setIsLoading(true)
      setError(null)

      await interviewService.endInterview(session.id)

      let results: InterviewHistory | undefined
      try {
        results = await interviewService.getHistory(session.id)
      } catch (err) {
        console.warn('[useInterview] History fetch failed after end:', err)
      }

      clearActiveInterview()
      setSession((prev) => (prev ? { ...prev, endTime: Date.now(), results } : null))
    } catch (err) {
      const errorMsg =
        err instanceof Error
          ? err.message
          : 'Failed to end interview'

      setError(errorMsg)
      console.error('[useInterview] End interview error:', err)
      throw err
    } finally {
      setIsLoading(false)
    }
  }, [session])

  const resetSession = useCallback(() => {
    clearActiveInterview()
    submittingRef.current = false
    setSession(null)
    setError(null)
    setIsLoading(false)
  }, [])

  /**
   * Rebuild the interview in progress after a browser refresh: the transcript, the evaluations and the question that
   * is still waiting for an answer come from the server. Completed (or unknown / foreign) interviews are never resumed.
   */
  const restoreInterview = useCallback(async (): Promise<boolean> => {
    const id = getActiveInterviewId()
    if (!id) {
      setRestoring(false)
      return false
    }
    try {
      const [detail, history] = await Promise.all([interviewService.getInterview(id), interviewService.getHistory(id)])
      if (String(detail.status).toLowerCase() !== 'active') {
        clearActiveInterview()
        return false
      }
      const rows: any[] = Array.isArray(history.messages) ? history.messages : []
      const messages: ChatMessage[] = []
      const base = Date.now()
      let n = 0
      rows.forEach((row) => {
        const diff = row.question_difficulty || row.difficulty || detail.difficulty
        messages.push({ id: `question-${++n}-${row.id}`, type: 'question', content: row.question, timestamp: base + n, difficulty: diff })
        if (row.answer) {
          messages.push({ id: `answer-${n}-${row.id}`, type: 'answer', content: row.answer, timestamp: base + n })
          const evaluation = parseEvaluation(row)
          evaluation.difficulty = detail.difficulty
          messages.push({
            id: `evaluation-${n}-${row.id}`, type: 'evaluation',
            content: evaluation.feedback || `Score: ${evaluation.score}/10`, timestamp: base + n,
            difficulty: detail.difficulty, evaluation,
          })
        }
      })
      const pending = rows.find((r) => !r.answer)
      if (!pending && detail.current_question) {
        messages.push({ id: `question-${++n}-current`, type: 'question', content: detail.current_question, timestamp: base + n, difficulty: detail.difficulty })
      }
      const lastEval = [...messages].reverse().find((m) => m.type === 'evaluation')?.evaluation
      const resumeText: string | undefined = detail.resume_used ? '(restored)' : undefined
      setSession({
        id,
        candidateName: detail.candidate_name,
        role: detail.role,
        topic: detail.topic,
        difficulty: detail.difficulty,
        currentDifficulty: detail.difficulty,
        previousDifficulty: detail.difficulty,
        difficultyShift: 'unchanged',
        startTime: detail.started_at ? new Date(detail.started_at.endsWith('Z') ? detail.started_at : `${detail.started_at}Z`).getTime() : Date.now(),
        messages,
        currentEvaluation: lastEval,
        isLoading: false,
        resumeContext: resumeText,
        resumeUsed: Boolean(detail.resume_used),
      })
      return true
    } catch (err) {
      // 404 (not yours / deleted), 401 (signed out) or a network error: do not keep trying a dead id.
      clearActiveInterview()
      return false
    } finally {
      setRestoring(false)
    }
  }, [])

  return {
    session,
    isLoading,
    error,
    restoring,
    restoreInterview,
    startInterview,
    submitAnswer,
    endInterview,
    resetSession,
  }
}
