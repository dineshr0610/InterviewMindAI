import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Code2, FileText, ShieldCheck } from 'lucide-react'
import { Header } from '../../components/layout/Header'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { ErrorState, LoadingState } from '../../components/ui/StateMessage'
import { StageProgress, type StageKey } from '../../components/interview/StageProgress'
import { FinalReport } from '../../components/interview/FinalReport'
import { ResultsView } from '../../components/coding/ResultsView'
import { describeError, useOnlineStatus, type DescribedError } from '../../components/coding/codingUtils'
import { codingService, codingStorage, toCodingError } from '../../services/codingService'
import { interviewService } from '../../services/interviewService'
import { useInterviewContext } from '../../context/InterviewContext'
import { CodingWorkspace } from './CodingWorkspace'
import type {
  CodingConfig, CodingLanguageId, CodingLanguageStatus, CodingResults, CodingSessionView, StoredCodingSession,
} from '../../types/coding'
import type { FinalAssessment } from '../../types'

type Phase =
  | { kind: 'loading' }
  | { kind: 'intro'; notice?: DescribedError }
  | { kind: 'workspace' }
  | { kind: 'results'; results: CodingResults | null; error?: string }
  | { kind: 'fatal'; error: DescribedError; canRetry: boolean }

/** Stage 3 coding round: start or resume a server-side session, solve problems, then see results. */
export default function CodingPage() {
  const { interviewId = '' } = useParams()
  const navigate = useNavigate()
  const online = useOnlineStatus()
  const { session: interviewSession } = useInterviewContext()

  const [phase, setPhase] = useState<Phase>({ kind: 'loading' })
  const [creds, setCreds] = useState<StoredCodingSession | null>(null)
  const [session, setSession] = useState<CodingSessionView | null>(null)
  const [receivedAt, setReceivedAt] = useState<number>(Date.now())
  const [config, setConfig] = useState<CodingConfig | null>(null)
  const [languages, setLanguages] = useState<CodingLanguageStatus[] | null>(null)
  const [introError, setIntroError] = useState<string | null>(null)
  const [preferred, setPreferred] = useState<CodingLanguageId | ''>('')
  const [starting, setStarting] = useState(false)
  const [startError, setStartError] = useState<DescribedError | null>(null)
  const [report, setReport] = useState<{ loading: boolean; data: FinalAssessment | null; error: string | null } | null>(null)

  const loadResults = useCallback(async (c: StoredCodingSession) => {
    setPhase({ kind: 'results', results: null })
    try {
      const results = await codingService.getResults(c.session_id, c.token)
      setPhase({ kind: 'results', results })
    } catch (err) {
      setPhase({ kind: 'results', results: null, error: toCodingError(err).message })
    }
  }, [])

  const sessionLost = useCallback(
    (d: DescribedError) => {
      codingStorage.clearSession(interviewId)
      setCreds(null)
      setSession(null)
      setPhase({ kind: 'fatal', error: d, canRetry: false })
    },
    [interviewId]
  )

  /** Fetches session state; ends in the workspace (active) or the results view (closed). */
  const syncSession = useCallback(
    async (c: StoredCodingSession) => {
      const s = await codingService.getSession(c.session_id, c.token)
      setSession(s)
      setReceivedAt(Date.now())
      if (s.status === 'active') setPhase((p) => (p.kind === 'workspace' ? p : { kind: 'workspace' }))
      else await loadResults(c)
    },
    [loadResults]
  )

  const loadIntro = useCallback(async () => {
    setIntroError(null)
    try {
      const [cfg, langs] = await Promise.all([codingService.getConfig(), codingService.getLanguages()])
      setConfig(cfg)
      setLanguages(langs)
    } catch (err) {
      setIntroError(toCodingError(err).message)
    }
  }, [])

  const boot = useCallback(async () => {
    setPhase({ kind: 'loading' })
    const stored = codingStorage.getSession(interviewId)
    if (stored) {
      setCreds(stored)
      try {
        await syncSession(stored)
        return
      } catch (err) {
        const e = toCodingError(err)
        const d = describeError(e, 'load')
        if (d.kind === 'session_lost') {
          codingStorage.clearSession(interviewId)
          setCreds(null)
          setPhase({ kind: 'intro', notice: d })
          void loadIntro()
          return
        }
        setPhase({ kind: 'fatal', error: d, canRetry: true })
        return
      }
    }
    setPhase({ kind: 'intro' })
    void loadIntro()
  }, [interviewId, syncSession, loadIntro])

  useEffect(() => {
    void boot()
  }, [boot])

  const start = async () => {
    setStarting(true)
    setStartError(null)
    try {
      const res = await codingService.startSession(interviewId, preferred || null)
      const c = { session_id: res.session.session_id, token: res.session_token }
      codingStorage.setSession(interviewId, c)
      setCreds(c)
      setSession(res.session)
      setReceivedAt(Date.now())
      setPhase({ kind: 'workspace' })
    } catch (err) {
      const e = toCodingError(err)
      if (e.code === 'active_session_exists') {
        setStartError({
          kind: 'session_lost',
          title: 'A coding round is already running for this interview',
          message:
            'It was started in another browser or its session key was cleared from this one, so it cannot be resumed here. ' +
            'It will close automatically when its time limit ends.',
        })
      } else if (e.code === 'interview_not_completed') {
        setStartError({ kind: 'generic', title: 'Finish the technical interview first', message: e.message })
      } else {
        setStartError(describeError(e, 'start'))
      }
    } finally {
      setStarting(false)
    }
  }

  const refresh = useCallback(async () => {
    if (!creds) return
    try {
      await syncSession(creds)
    } catch (err) {
      const d = describeError(toCodingError(err), 'load')
      if (d.kind === 'session_lost') sessionLost(d)
      else throw err
    }
  }, [creds, syncSession, sessionLost])

  const onFinished = useCallback(() => {
    if (creds) void loadResults(creds)
  }, [creds, loadResults])

  const openFinalReport = async () => {
    // The Interview page holds the in-memory Stage 1/2 session; go back to it when it is this interview.
    if (interviewSession?.id === interviewId) {
      navigate('/interview', { state: { codingCompleted: true, interviewId } })
      return
    }
    setReport({ loading: true, data: null, error: null })
    try {
      setReport({ loading: false, data: await interviewService.getFinalAssessment(interviewId), error: null })
    } catch (err) {
      setReport({ loading: false, data: null, error: err instanceof Error ? err.message : 'Could not load the final report' })
    }
  }

  // ------------------------------------------------------------------ render
  // The server's record wins (it survives refreshes and direct visits); the in-memory interview session is only a
  // fallback before a coding session exists.
  const resumeUsed =
    session?.resume_used ?? (interviewSession?.id === interviewId && Boolean(interviewSession?.resumeUsed))
  const stagesBefore: StageKey[] = resumeUsed ? ['resume', 'interview'] : ['interview']
  const stagesSkipped: StageKey[] = resumeUsed ? [] : ['resume']
  let body: ReactNode = null
  if (phase.kind === 'loading') {
    body = (
      <Card>
        <LoadingState title="Loading the coding round..." message="Checking for a round in progress for this interview." />
      </Card>
    )
  } else if (phase.kind === 'fatal') {
    body = (
      <div className="mx-auto max-w-2xl space-y-4">
        <ErrorState title={phase.error.title} message={phase.error.message} onRetry={phase.canRetry ? () => void boot() : undefined} />
        <Button variant="outline" onClick={() => navigate(interviewSession?.id === interviewId ? '/interview' : '/')}>
          <ArrowLeft className="h-4 w-4" aria-hidden />
          {interviewSession?.id === interviewId ? 'Back to the interview' : 'Back to home'}
        </Button>
      </div>
    )
  } else if (phase.kind === 'intro') {
    const usable = (languages ?? []).filter((l) => l.available)
    body = (
      <div className="mx-auto max-w-3xl space-y-4">
        <StageProgress current="coding" completed={stagesBefore} skipped={stagesSkipped} />
        {phase.notice && (
          <ErrorState title={phase.notice.title} message={`${phase.notice.message} You can start a new round below if none is running.`} />
        )}
        <Card className="space-y-5">
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-primary/15">
              <Code2 className="h-6 w-6 text-primary" aria-hidden />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-primary">Stage 3 of 4</p>
              <h1 className="text-2xl font-bold text-text">Coding round</h1>
              <p className="text-sm text-text-secondary">
                Problems are chosen for your role and adapt to how you do. Your code runs in a sandbox on the server, which also scores it.
              </p>
            </div>
          </div>

          {introError && <ErrorState title="Round details could not be loaded" message={introError} onRetry={() => void loadIntro()} />}
          {!config && !introError && <LoadingState compact title="Loading round details..." />}
          {config && (
            <ul className="grid gap-2 text-sm text-text-secondary sm:grid-cols-2">
              <li><span className="font-semibold text-text">{config.problem_count}</span> problem{config.problem_count === 1 ? '' : 's'}</li>
              <li><span className="font-semibold text-text">{config.duration_minutes} minutes</span> in total</li>
              <li>Up to <span className="font-semibold text-text">{config.max_runs_per_problem}</span> example runs per problem</li>
              <li>Score: correctness {config.scoring_weights.correctness ?? 70}, efficiency {config.scoring_weights.efficiency ?? 15}, quality {config.scoring_weights.quality ?? 15}</li>
              {config.submit_is_final && <li className="sm:col-span-2"><ShieldCheck className="mr-1 inline h-4 w-4 text-warning" aria-hidden />Each submission is final: you cannot resubmit a problem.</li>}
            </ul>
          )}

          {languages && (
            <div className="space-y-1">
              <label htmlFor="preferred-language" className="text-sm font-semibold text-text">Preferred language (optional)</label>
              <select
                id="preferred-language"
                value={preferred}
                onChange={(e) => setPreferred(e.target.value as CodingLanguageId | '')}
                className="block min-h-11 w-full rounded-lg border border-border bg-surface-light px-3 text-text sm:w-72"
              >
                <option value="">No preference</option>
                {usable.map((l) => (
                  <option key={l.id} value={l.id}>{l.name}{l.version ? ` ${l.version}` : ''}</option>
                ))}
              </select>
              {languages.some((l) => !l.available) && (
                <p className="text-xs text-text-secondary">
                  Not available on this server: {languages.filter((l) => !l.available).map((l) => `${l.name}${l.reason ? ` (${l.reason})` : ''}`).join('; ')}
                </p>
              )}
              {usable.length === 0 && (
                <p className="text-sm text-warning">No programming language can currently execute on this server. Starting may fail until the sandbox is available.</p>
              )}
            </div>
          )}

          {startError && <ErrorState title={startError.title} message={startError.message} />}
          {!online && <p className="text-sm text-warning" role="alert">You are offline. Connect to start the round.</p>}

          <div className="flex flex-col gap-3 sm:flex-row">
            <Button onClick={() => void start()} isLoading={starting} loadingText="Starting..." disabled={!online}>
              Start coding round
            </Button>
            <Button variant="ghost" onClick={() => navigate(interviewSession?.id === interviewId ? '/interview' : '/')}>
              <ArrowLeft className="h-4 w-4" aria-hidden />Back
            </Button>
          </div>
        </Card>
      </div>
    )
  } else if (phase.kind === 'workspace' && creds && session) {
    body = (
      <CodingWorkspace
        key={session.session_id}
        creds={creds}
        session={session}
        receivedAt={receivedAt}
        onRefresh={refresh}
        onFinished={onFinished}
        onSessionLost={sessionLost}
      />
    )
  } else if (phase.kind === 'results') {
    body = (
      <div className="mx-auto max-w-5xl space-y-5">
        <StageProgress current="coding" completed={[...stagesBefore, 'coding']} skipped={stagesSkipped} />
        {!phase.results && !phase.error && (
          <Card><LoadingState title="Building your coding results..." message="The server is scoring the round and updating your final report." /></Card>
        )}
        {phase.error && <ErrorState title="Results could not be loaded" message={phase.error} onRetry={() => creds && void loadResults(creds)} />}
        {phase.results && <ResultsView summary={phase.results.summary} status={phase.results.status} />}
        <div className="flex flex-col gap-3 sm:flex-row">
          <Button onClick={() => void openFinalReport()} isLoading={report?.loading} loadingText="Loading report...">
            <FileText className="h-4 w-4" aria-hidden />View final report (Stage 4)
          </Button>
          <Button variant="outline" onClick={() => navigate('/')}>Start new interview</Button>
        </div>
        {report?.error && <ErrorState title="The final report could not be loaded" message={report.error} onRetry={() => void openFinalReport()} />}
        {report?.data && <FinalReport assessment={report.data} interviewId={interviewId} />}
      </div>
    )
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Header title="Coding Round" />
      <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 px-3 py-4 outline-none sm:px-4 md:px-6">
        <div className="mx-auto min-w-0 max-w-[1800px]">{body}</div>
      </main>
    </div>
  )
}
