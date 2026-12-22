import { useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { Header } from '../../components/layout/Header'
import { Footer } from '../../components/layout/Footer'
import { PerformanceAnalysis } from '../../components/interview/PerformanceAnalysis'
import { FinalReport } from '../../components/interview/FinalReport'
import { StageProgress } from '../../components/interview/StageProgress'
import { interviewService } from '../../services/interviewService'
import { codingStorage } from '../../services/codingService'
import type { FinalAssessment } from '../../types'
import { ChatTimeline } from '../../components/interview/ChatTimeline'
import { Button } from '../../components/ui/Button'
import { useInterviewContext } from '../../context/InterviewContext'
import { ToastContainer } from '../../components/common/Toast'
import type { ToastProps } from '../../components/common/Toast'
import { ChevronDown } from 'lucide-react'
import { Card } from '../../components/ui/Card'
import { ErrorState, EmptyState, LoadingState } from '../../components/ui/StateMessage'
import { motion } from 'framer-motion'

import { InterviewStatus } from '../../components/interview/InterviewStatus'
import { InterviewRoom } from '../../components/interview/InterviewRoom'
import { MediaReadinessGate } from '../../components/interview/MediaReadinessGate'
import { QuestionPanel } from '../../components/interview/QuestionPanel'
import { ResponsePanel } from '../../components/interview/ResponsePanel'
import { PerformancePanel } from '../../components/interview/PerformancePanel'
import { EndInterviewDialog } from '../../components/interview/EndInterviewDialog'
import { useMediaDevices } from '../../hooks/useMediaDevices'
import { useInterviewerState } from '../../hooks/useInterviewerState'

export default function InterviewPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const {
    session,
    isLoading,
    error,
    submitAnswer,
    endInterview,
    restoring,
    restoreInterview,
  } = useInterviewContext()

  const [toasts, setToasts] = useState<ToastProps[]>([])
  const [showTimeline, setShowTimeline] = useState(false)
  const [showEndDialog, setShowEndDialog] = useState(false)
  const [gatePassed, setGatePassed] = useState(false)
  const [recording, setRecording] = useState(false)
  const [questionSpeaking, setQuestionSpeaking] = useState(false)
  const [isListeningForInput, setIsListeningForInput] = useState(false)
  // Post-interview stage flow: Stage 2 review -> Stage 3 coding (/coding/:interviewId) -> Stage 4 report.
  const [postStage, setPostStage] = useState<'review' | 'report'>('review')
  const [codingSkipped, setCodingSkipped] = useState(false)
  const [assessment, setAssessment] = useState<FinalAssessment | null>(null)
  const [reportError, setReportError] = useState<string | null>(null)
  const [reportLoading, setReportLoading] = useState(false)

  // Always re-fetched: the backend rebuilds the final assessment when the coding round completes.
  const openReport = async (skipped: boolean) => {
    if (!session) return
    setCodingSkipped(skipped)
    setPostStage('report')
    setReportError(null)
    setAssessment(null)
    setReportLoading(true)
    try {
      setAssessment(await interviewService.getFinalAssessment(session.id))
    } catch (err) {
      setReportError(err instanceof Error ? err.message : 'Could not load the final report')
    } finally {
      setReportLoading(false)
    }
  }

  const media = useMediaDevices()

  // Returning from the coding round: show the refreshed Stage 4 report.
  const returnState = location.state as { codingCompleted?: boolean; interviewId?: string } | null
  useEffect(() => {
    if (session && returnState?.codingCompleted && returnState.interviewId === session.id) {
      void openReport(false)
      navigate('.', { replace: true, state: null })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [returnState?.codingCompleted, session?.id])

  const storedCoding = session ? codingStorage.getSession(session.id) : null
  const openCoding = () => {
    if (session) navigate(`/coding/${session.id}`)
  }

  // Request camera/mic access once when the interview page loads. This never
  // blocks the interview — if it fails we gracefully fall back to text.
  useEffect(() => {
    media.startCamera()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (session) return
    // A refresh empties the in-memory session: rebuild it from the server before giving up.
    let alive = true
    restoreInterview().then((ok) => {
      if (alive && !ok) navigate('/')
    })
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session])

  useEffect(() => {
    if (error) {
      addToast('error', error)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [error])

  const addToast = (
    type: 'error' | 'success' | 'info',
    message: string
  ) => {
    const id = `toast-${Date.now()}`
    setToasts((prev) => [
      ...prev,
      {
        id,
        type,
        message,
        onClose: removeToast,
      },
    ])
  }

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }

  const currentQuestion = session?.messages
    .filter((m) => m.type === 'question')
    .pop()

  const lastAnswer = session?.messages
    .filter((m) => m.type === 'answer')
    .pop()

  const questionCount = session
    ? session.messages.filter((m) => m.type === 'question').length
    : 0

  const hasActiveQuestion = Boolean(currentQuestion)
  const hasCurrentEvaluation = Boolean(session?.currentEvaluation)

  const interviewerCtl = useInterviewerState({
    hasQuestion: hasActiveQuestion,
    ttsSpeaking: questionSpeaking,
    isSubmitting: isLoading,
    isRecording: recording,
    hasCurrentAnswer: hasCurrentEvaluation,
    isListeningForInput,
  })

  const handleSubmitAnswer = async (answer: string) => {
    setQuestionSpeaking(false)
    interviewerCtl.setListening(false)
    try {
      const result = await submitAnswer(answer)

      if (result?.completed) {
        addToast(
          'success',
          'Interview complete! Generating your performance analysis.'
        )
      } else {
        addToast('success', 'Answer submitted! AI is evaluating...')
        interviewerCtl.onNextQuestion()
      }
    } catch (err) {
      const errorMsg =
        err instanceof Error ? err.message : 'Failed to submit answer'

      addToast('error', errorMsg)
    }
  }

  const handleRequestEnd = () => {
    setShowEndDialog(true)
  }

  const handleConfirmEnd = async () => {
    try {
      await endInterview()
      setShowEndDialog(false)
      addToast('success', 'Interview ended.')
    } catch (err) {
      const errorMsg =
        err instanceof Error ? err.message : 'Failed to end interview'
      addToast('error', errorMsg)
      setShowEndDialog(false)
    }
  }

  if (!session) {
    return restoring ? <LoadingState title="Restoring your interview..." /> : null
  }

  const isComplete = Boolean(session.endTime)

  // ================================================================
  // COMPLETED INTERVIEW
  // ================================================================
  if (isComplete) {
    return (
      <div className="flex flex-col min-h-screen">
        <Header title={`Interview Complete - ${session.role}`} />

        <main id="main-content" tabIndex={-1} className="flex-1 px-4 py-6 outline-none sm:py-8 md:px-6 lg:px-8">
          <div className="mx-auto max-w-5xl space-y-6">
            <StageProgress
              current={postStage === 'review' ? 'interview' : postStage}
              completed={[
                ...(session.resumeUsed ? (['resume'] as const) : []),
                'interview',
                ...(postStage === 'report' && !codingSkipped ? (['coding'] as const) : []),
                ...(postStage === 'report' && assessment ? (['report'] as const) : []),
              ]}
              skipped={[
                ...(session.resumeUsed ? [] : (['resume'] as const)),
                ...(codingSkipped ? (['coding'] as const) : []),
              ]}
            />

            {postStage === 'review' && (
              <>
                <PerformanceAnalysis
                  messages={session.messages}
                  candidateName={session.candidateName}
                  role={session.role}
                  startTime={session.startTime}
                  endTime={session.endTime}
                  resumeUsed={session.resumeUsed}
                />
                <Card className="space-y-3 text-center">
                  <h2 className="text-lg font-bold text-text">What&apos;s next</h2>
                  <p className="text-sm text-text-secondary">
                    Stage 3 is an optional, timed coding round with problems chosen for your role. You can skip it and go straight to the final report.
                  </p>
                  <div className="flex flex-col justify-center gap-3 sm:flex-row sm:flex-wrap">
                    <Button onClick={openCoding}>{storedCoding ? 'Resume coding round' : 'Start coding round'}</Button>
                    <Button variant="ghost" onClick={() => openReport(true)}>Skip coding and view final report</Button>
                  </div>
                </Card>
              </>
            )}

            {postStage === 'report' && (
              <>
                {reportLoading && (
                  <Card>
                    <LoadingState
                      title="Building your final report..."
                      message="Combining your interview and coding results into scores and a training plan."
                    />
                  </Card>
                )}
                {reportError && !reportLoading && (
                  <ErrorState
                    title="The final report could not be loaded"
                    message={reportError}
                    onRetry={() => openReport(codingSkipped)}
                  />
                )}
                {!reportLoading && !reportError && !assessment && (
                  <EmptyState title="No report yet" message="The final report will appear here once it is ready." />
                )}
                {assessment && !reportLoading && <FinalReport assessment={assessment} interviewId={session.id} />}
                <div className="flex flex-col justify-center gap-3 sm:flex-row sm:flex-wrap">
                  {codingSkipped && (
                    <Button variant="outline" onClick={openCoding}>{storedCoding ? 'Resume coding round' : 'Take the coding round'}</Button>
                  )}
                  <Button variant="outline" onClick={() => navigate('/')}>Start New Interview</Button>
                </div>
              </>
            )}
          </div>
        </main>

        <Footer />

        <ToastContainer toasts={toasts} onClose={removeToast} />
      </div>
    )
  }

  const currentDifficulty =
    currentQuestion?.difficulty ||
    session.currentDifficulty ||
    session.difficulty ||
    'Easy'

  return (
    <div className="flex flex-col min-h-screen">
      <Header title={`Interview - ${session.role}`} />

      <main id="main-content" tabIndex={-1} className="flex-1 px-4 py-4 outline-none sm:py-6 md:px-6 lg:px-8">
        <div className="mx-auto max-w-[1500px] space-y-5">
          <StageProgress
            current="interview"
            completed={session.resumeUsed ? ['resume'] : []}
            skipped={session.resumeUsed ? [] : ['resume']}
          />

          <InterviewStatus
            candidateName={session.candidateName}
            resumeUsed={Boolean(session.resumeUsed)}
            questionNumber={questionCount}
            totalQuestions={null}
            startTime={session.startTime}
            onEndInterview={handleRequestEnd}
            endDisabled={isLoading}
            difficulty={currentDifficulty}
          />

          {session.messages.length === 0 ? (
            <Card>
              <LoadingState
                title="Loading your first question..."
                message="The interviewer is preparing a question for your role."
              />
            </Card>
          ) : (
            <div className="grid gap-5 lg:grid-cols-5 lg:gap-6">
              {/* LEFT: Candidate interaction area (question + answer) */}
              <section aria-label="Question and answer" className="order-2 min-w-0 space-y-5 lg:order-1 lg:col-span-3">
                {currentQuestion && (
                  <QuestionPanel
                    question={currentQuestion.content}
                    questionNumber={questionCount}
                    totalQuestions={null}
                    topic={session.topic}
                    difficulty={currentDifficulty}
                    onSpeakStateChange={(speaking) => {
                      setQuestionSpeaking(speaking)
                      if (speaking && hasActiveQuestion) {
                        interviewerCtl.promptQuestion(currentQuestion.content)
                      } else if (!speaking) {
                        interviewerCtl.reset()
                      }
                    }}
                  />
                )}

                {!currentQuestion && !isLoading && (
                  <Card>
                    <LoadingState compact title="Waiting for the next question..." />
                  </Card>
                )}

                {currentQuestion && isLoading && (
                  <Card className="border-primary/40">
                    <LoadingState
                      compact
                      title="Submitting and evaluating your answer..."
                      message="The AI is reviewing your response; the next question follows automatically."
                    />
                  </Card>
                )}

                {currentQuestion && !isLoading && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                  >
                    <ResponsePanel
                      onSubmit={handleSubmitAnswer}
                      isLoading={isLoading}
                      micLevel={media.getMicrophoneLevel()}
                      microphoneActive={media.isMicrophoneActive}
                      onMicUnavailable={() => {
                        addToast(
                          'info',
                          'Microphone is off. Turn on your microphone to use voice input.'
                        )
                      }}
                      onSpeakingStateChange={(listening) => {
                        setRecording(listening)
                        setIsListeningForInput(listening)
                        interviewerCtl.setListening(listening)
                      }}
                    />
                  </motion.div>
                )}

                {lastAnswer && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2 }}
                    className="rounded-xl border border-border bg-surface/50 p-4"
                  >
                    <h2 className="mb-2 text-sm font-semibold text-text-secondary">
                      Your Last Answer
                    </h2>
                    <p className="break-words leading-relaxed text-text">
                      {lastAnswer.content}
                    </p>
                  </motion.div>
                )}

                {session.messages.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setShowTimeline(!showTimeline)}
                    aria-expanded={showTimeline}
                    aria-controls="chat-history"
                    className="flex w-full items-center justify-between rounded-xl border border-border bg-surface px-4 py-3 transition-colors hover:border-primary"
                  >
                    <span className="font-semibold text-text">
                      Chat History
                    </span>

                    <ChevronDown
                      aria-hidden
                      className={`h-4 w-4 text-text-secondary transition-transform ${
                        showTimeline ? 'rotate-180' : ''
                      }`}
                    />
                  </button>
                )}

                {showTimeline && (
                  <motion.div
                    id="chat-history"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    tabIndex={0}
                    aria-label="Chat history"
                    className="max-h-96 overflow-y-auto rounded-xl border border-border bg-surface/50 p-4"
                  >
                    <ChatTimeline messages={session.messages} />
                  </motion.div>
                )}
              </section>

              {/* RIGHT: Interviewer area (video + controls + performance) */}
              <section aria-label="Interviewer and feedback" className="order-1 min-w-0 space-y-5 lg:order-2 lg:col-span-2">
                {!gatePassed ? (
                  <div className="rounded-xl border border-border bg-surface/40 p-4">
                    <MediaReadinessGate
                      status={media.readiness}
                      hasCamera={media.isCameraActive}
                      hasMicrophone={media.isMicrophoneActive}
                      hasAudio={media.speakerEnabled}
                      onContinue={() => {
                        setGatePassed(true)
                        if (media.readiness === 'denied' || media.readiness === 'unavailable') {
                          addToast(
                            'info',
                            'Camera unavailable. Continuing with audio/text interview.'
                          )
                        }
                      }}
                      onRetry={async () => {
                        await media.retryAccess()
                      }}
                    />
                  </div>
                ) : (
                  <InterviewRoom
                    status={interviewerCtl.status}
                    micLevel={media.getMicrophoneLevel()}
                    cameraActive={media.isCameraActive}
                    cameraEnabled={media.cameraEnabled}
                    microphoneEnabled={media.microphoneEnabled}
                    microphoneActive={media.isMicrophoneActive}
                    speakerEnabled={media.speakerEnabled}
                    onToggleCamera={media.toggleCamera}
                    onToggleMicrophone={media.toggleMicrophone}
                    onToggleSpeaker={media.toggleSpeaker}
                    setVideoElement={media.setVideoElement}
                  />
                )}

                <PerformancePanel
                  evaluation={session.currentEvaluation || null}
                  isLoading={isLoading}
                  hasActiveQuestion={hasActiveQuestion}
                  hasAnswerInProgress={recording}
                  currentDifficulty={currentDifficulty}
                />
              </section>
            </div>
          )}
        </div>
      </main>

      <Footer />

      <EndInterviewDialog
        open={showEndDialog}
        isLoading={isLoading}
        onConfirm={handleConfirmEnd}
        onCancel={() => setShowEndDialog(false)}
      />

      <ToastContainer toasts={toasts} onClose={removeToast} />
    </div>
  )
}
