import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  CheckCircle2, Circle, CircleDot, Clock, FileCode2, Flag, Lock, Play, RotateCcw, Send, SkipForward, Sparkles, WifiOff,
} from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { EmptyState, ErrorState, LoadingState } from '../../components/ui/StateMessage'
import CodeEditor from '../../components/coding/CodeEditor'
import { ProblemPanel } from '../../components/coding/ProblemPanel'
import { ExecutionResult } from '../../components/coding/ExecutionResult'
import { EvaluationView } from '../../components/coding/EvaluationView'
import { ConfirmDialog } from '../../components/coding/ConfirmDialog'
import { Tabs } from '../../components/coding/Tabs'
import {
  describeError, formatClock, formatTime, labelFor, useCountdown, useOnlineStatus, type DescribedError,
} from '../../components/coding/codingUtils'
import { codingService, codingStorage, toCodingError, type CodingApiError } from '../../services/codingService'
import { cn } from '../../utils/cn'
import type {
  CodingLanguageId, CodingProblemView, CodingSessionView, ExecutionReport, SubmissionListItem, SubmitResponse,
  StoredCodingSession,
} from '../../types/coding'

type SaveState = { state: 'idle' | 'saving' | 'saved' | 'unsaved' | 'error'; at?: string; message?: string }
type Busy = 'run' | 'submit' | 'skip' | 'finish' | null
type Action = 'run' | 'submit' | 'skip' | 'finish'

interface Props {
  creds: StoredCodingSession
  session: CodingSessionView
  receivedAt: number
  /** Re-fetches the session; the page switches to results when it is no longer active. */
  onRefresh: () => Promise<void>
  /** The round has ended (completed via the API, by the last submission, or by time). */
  onFinished: () => void
  /** The session key no longer works in this browser. */
  onSessionLost: (err: DescribedError) => void
}

const AUTOSAVE_MS = 1500
const DEFAULT_COOLDOWN_S = 10

export function CodingWorkspace({ creds, session, receivedAt, onRefresh, onFinished, onSessionLost }: Props) {
  const sid = creds.session_id
  const token = creds.token
  const online = useOnlineStatus()

  const [viewPos, setViewPos] = useState(session.current_position)
  const [problems, setProblems] = useState<Record<number, CodingProblemView>>({})
  const [problemError, setProblemError] = useState<CodingApiError | null>(null)
  const [loadingProblem, setLoadingProblem] = useState(false)

  // Editor state belongs to `editorPos` (the active problem the code was loaded for).
  const [editorPos, setEditorPos] = useState<number | null>(null)
  const [language, setLanguage] = useState<CodingLanguageId | null>(null)
  const [code, setCode] = useState('')
  const codeByLang = useRef<Partial<Record<CodingLanguageId, string>>>({})
  const [save, setSave] = useState<SaveState>({ state: 'idle' })
  const saveTimer = useRef<number | null>(null)
  const latest = useRef({ pos: null as number | null, language: null as CodingLanguageId | null, code: '' })
  latest.current = { pos: editorPos, language, code }

  const [runResult, setRunResult] = useState<Record<number, ExecutionReport>>({})
  const [submitResult, setSubmitResult] = useState<Record<number, SubmitResponse>>({})
  const [busy, setBusy] = useState<Busy>(null)
  const [actionError, setActionError] = useState<(DescribedError & { retry?: Action }) | null>(null)
  const [cooldownUntil, setCooldownUntil] = useState<number | null>(null)
  const [now, setNow] = useState(Date.now())
  const [runLimited, setRunLimited] = useState<Record<number, boolean>>({})
  const [announce, setAnnounce] = useState('')
  const [dialog, setDialog] = useState<'submit' | 'reset' | 'finish' | 'skip' | null>(null)
  const [tab, setTab] = useState('results')
  const [submissions, setSubmissions] = useState<SubmissionListItem[] | null>(null)
  const [submissionsError, setSubmissionsError] = useState<string | null>(null)
  const [formatter, setFormatter] = useState<(() => void) | null>(null)

  const problem = problems[viewPos]
  const sessionActive = session.status === 'active'
  const editable = Boolean(problem && problem.status === 'active' && sessionActive && editorPos === viewPos)

  // ------------------------------------------------------------------ countdown
  const remaining = useCountdown(session.deadline_at, session.server_time, receivedAt)
  const expiredHandled = useRef(false)
  useEffect(() => {
    if (remaining != null && remaining <= 0 && sessionActive && !expiredHandled.current) {
      expiredHandled.current = true
      // The server closes the session on its next access; refresh to pick that up.
      void onRefresh().finally(() => {
        window.setTimeout(() => { expiredHandled.current = false }, 5000)
      })
    }
  }, [remaining, sessionActive, onRefresh])

  useEffect(() => {
    if (!cooldownUntil) return
    const id = window.setInterval(() => {
      setNow(Date.now())
      if (Date.now() >= cooldownUntil) setCooldownUntil(null)
    }, 500)
    return () => window.clearInterval(id)
  }, [cooldownUntil])
  const coolingDown = cooldownUntil != null && now < cooldownUntil

  // ------------------------------------------------------------------ errors
  const handleError = useCallback(
    async (err: unknown, action: Action | 'save' | 'load') => {
      const e = toCodingError(err)
      const d = describeError(e, action)
      if (d.kind === 'session_lost') {
        onSessionLost(d)
        return d
      }
      if (d.kind === 'session_closed') {
        await onRefresh()
        return d
      }
      if (d.kind === 'problem_closed') {
        setProblems((p) => {
          const next = { ...p }
          delete next[viewPos]
          return next
        })
        void onRefresh()
      }
      if (e.code === 'run_limit') setRunLimited((r) => ({ ...r, [viewPos]: true }))
      if (e.code === 'rate_limited') {
        setNow(Date.now())
        setCooldownUntil(Date.now() + (e.retryAfter ?? DEFAULT_COOLDOWN_S) * 1000)
      }
      if (action !== 'save' && action !== 'load') {
        setActionError({ ...d, retry: d.kind === 'unavailable' || d.kind === 'network' ? action : undefined })
      }
      return d
    },
    [onRefresh, onSessionLost, viewPos]
  )

  // ------------------------------------------------------------------ problem loading
  const loadProblem = useCallback(
    async (pos: number) => {
      setLoadingProblem(true)
      setProblemError(null)
      try {
        const p = await codingService.getProblem(sid, token, pos)
        setProblems((prev) => ({ ...prev, [pos]: p }))
      } catch (err) {
        const e = toCodingError(err)
        const d = describeError(e, 'load')
        if (d.kind === 'session_lost') onSessionLost(d)
        else setProblemError(e)
      } finally {
        setLoadingProblem(false)
      }
    },
    [sid, token, onSessionLost]
  )

  useEffect(() => {
    if (!problems[viewPos]) void loadProblem(viewPos)
  }, [viewPos, problems, loadProblem])

  // Initialise the editor once per active problem: local backup > server draft > starter code.
  useEffect(() => {
    if (!problem || problem.status !== 'active' || editorPos === viewPos) return
    const available = problem.languages.map((l) => l.id)
    const local = codingStorage.getDraft(sid, viewPos)
    const draft = problem.draft
    const draftAt = draft.saved_at ? Date.parse(draft.saved_at) : 0
    codeByLang.current = {}
    let lang: CodingLanguageId
    let text: string
    let unsaved = false
    if (local && available.includes(local.language) && local.updated_at > draftAt && local.code !== draft.code) {
      lang = local.language
      text = local.code
      unsaved = true
    } else if (draft.language && available.includes(draft.language) && draft.code != null) {
      lang = draft.language
      text = draft.code
    } else {
      const prev = latest.current.language
      lang = prev && available.includes(prev) ? prev : available[0]
      text = problem.languages.find((l) => l.id === lang)?.starter_code ?? ''
    }
    setEditorPos(viewPos)
    setLanguage(lang)
    setCode(text)
    setSave(unsaved ? { state: 'unsaved' } : draft.saved_at ? { state: 'saved', at: draft.saved_at } : { state: 'idle' })
    if (unsaved) scheduleSave(0)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [problem, viewPos])

  // ------------------------------------------------------------------ autosave
  const flushSave = useCallback(async () => {
    if (saveTimer.current) {
      window.clearTimeout(saveTimer.current)
      saveTimer.current = null
    }
    const { pos, language: lang, code: text } = latest.current
    if (pos == null || !lang) return
    setSave({ state: 'saving' })
    try {
      const res = await codingService.saveDraft(sid, token, pos, lang, text)
      if (latest.current.code === text && latest.current.language === lang) {
        setSave({ state: 'saved', at: res.saved_at })
        codingStorage.clearDraft(sid, pos)
      }
    } catch (err) {
      const d = await handleError(err, 'save')
      setSave({ state: 'error', message: d.kind === 'network' ? 'Offline: kept in this browser' : d.message })
    }
  }, [sid, token, handleError])

  const scheduleSave = (delay = AUTOSAVE_MS) => {
    if (saveTimer.current) window.clearTimeout(saveTimer.current)
    saveTimer.current = window.setTimeout(() => void flushSave(), delay)
  }

  useEffect(() => () => {
    if (saveTimer.current) window.clearTimeout(saveTimer.current)
  }, [])

  const onCodeChange = (value: string) => {
    if (!editable || !language) return
    setCode(value)
    codeByLang.current[language] = value
    codingStorage.setDraft(sid, viewPos, { language, code: value, updated_at: Date.now() })
    setSave({ state: 'unsaved' })
    scheduleSave()
  }

  const switchLanguage = (next: CodingLanguageId) => {
    if (!problem || !language || next === language) return
    codeByLang.current[language] = code
    const draft = problem.draft
    const text =
      codeByLang.current[next] ??
      (draft.language === next && draft.code != null ? draft.code : problem.languages.find((l) => l.id === next)?.starter_code ?? '')
    setLanguage(next)
    setCode(text)
    latest.current = { pos: editorPos, language: next, code: text }
    codingStorage.setDraft(sid, viewPos, { language: next, code: text, updated_at: Date.now() })
    setSave({ state: 'unsaved' })
    void flushSave()
  }

  const resetToStarter = () => {
    if (!problem || !language) return
    const starter = problem.languages.find((l) => l.id === language)?.starter_code ?? ''
    setDialog(null)
    onCodeChange(starter)
  }

  // ------------------------------------------------------------------ actions
  const run = async () => {
    if (!language || !problem) return
    setBusy('run')
    setActionError(null)
    setTab('results')
    setAnnounce('Running your code against the example tests...')
    try {
      const res = await codingService.run(sid, token, viewPos, language, code)
      setRunResult((r) => ({ ...r, [viewPos]: res.execution }))
      setProblems((p) => (p[viewPos] ? { ...p, [viewPos]: { ...p[viewPos], runs_used: p[viewPos].runs_used + 1 } } : p))
      setSave({ state: 'saved', at: new Date().toISOString() })
      codingStorage.clearDraft(sid, viewPos)
      const ex = res.execution
      setAnnounce(
        ex.status === 'compile_error'
          ? 'Run finished with a compile error.'
          : `Run finished: ${ex.visible_passed ?? ex.passed ?? 0} of ${ex.visible_total ?? ex.total ?? 0} example tests passed.`
      )
    } catch (err) {
      const d = await handleError(err, 'run')
      setAnnounce(`${d.title}. ${d.message}`)
    } finally {
      setBusy(null)
    }
  }

  const submit = async () => {
    if (!language || !problem) return
    setBusy('submit')
    setActionError(null)
    setTab('results')
    setAnnounce('Submitting: running all tests and scoring on the server...')
    try {
      const res = await codingService.submit(sid, token, viewPos, language, code)
      setDialog(null)
      setSubmitResult((r) => ({ ...r, [viewPos]: res }))
      codingStorage.clearDraft(sid, viewPos)
      setProblems((p) => ({
        ...p,
        [viewPos]: {
          ...p[viewPos],
          status: 'submitted',
          draft: { language, code, saved_at: new Date().toISOString() },
          optimal_approach: res.optimal_approach ?? p[viewPos].optimal_approach,
        },
      }))
      setAnnounce(`Submission scored ${res.evaluation.score} out of 100. ${res.execution.passed ?? 0} of ${res.execution.total ?? 0} tests passed.`)
      void onRefreshQuiet()
    } catch (err) {
      setDialog(null)
      const d = await handleError(err, 'submit')
      setAnnounce(`${d.title}. ${d.message}`)
    } finally {
      setBusy(null)
    }
  }

  const skip = async () => {
    setBusy('skip')
    setActionError(null)
    try {
      const res = await codingService.skip(sid, token, viewPos)
      setDialog(null)
      codingStorage.clearDraft(sid, viewPos)
      setProblems((p) => {
        const next = { ...p }
        delete next[viewPos]
        return next
      })
      if (res.next.completed || res.next.position == null) {
        onFinished()
      } else {
        await onRefreshQuiet()
        setViewPos(res.next.position)
      }
    } catch (err) {
      setDialog(null)
      await handleError(err, 'skip')
    } finally {
      setBusy(null)
    }
  }

  const finish = async () => {
    setBusy('finish')
    setActionError(null)
    try {
      if (editable && save.state === 'unsaved') await flushSave()
      await codingService.complete(sid, token)
      setDialog(null)
      onFinished()
    } catch (err) {
      setDialog(null)
      await handleError(err, 'finish')
    } finally {
      setBusy(null)
    }
  }

  const retry = (a?: Action) => {
    if (a === 'run') void run()
    else if (a === 'submit') setDialog('submit')
    else if (a === 'skip') void skip()
    else if (a === 'finish') void finish()
  }

  const onRefreshQuiet = async () => {
    try {
      await onRefresh()
    } catch {
      /* the page shows its own error */
    }
  }

  const goNext = (res: SubmitResponse) => {
    if (res.next.completed || res.next.position == null) onFinished()
    else setViewPos(res.next.position)
  }

  const selectPosition = async (pos: number) => {
    if (pos === viewPos) return
    if (editable && save.state === 'unsaved') await flushSave()
    setActionError(null)
    setViewPos(pos)
  }

  // ------------------------------------------------------------------ submissions history
  const loadSubmissions = useCallback(async () => {
    setSubmissionsError(null)
    try {
      setSubmissions(await codingService.listSubmissions(sid, token))
    } catch (err) {
      setSubmissionsError(toCodingError(err).message)
    }
  }, [sid, token])
  useEffect(() => {
    if (tab === 'history') void loadSubmissions()
  }, [tab, loadSubmissions, runResult, submitResult])

  // ------------------------------------------------------------------ derived
  const positions = useMemo(
    () => Array.from({ length: Math.max(session.total_problems || 0, session.problems.length) }, (_, i) => i),
    [session.total_problems, session.problems.length]
  )
  const slot = session.problems.find((p) => p.position === viewPos)
  const submitted = submitResult[viewPos]
  const priorResult = problem?.result
  const runsLeft = problem?.max_runs != null ? Math.max(0, problem.max_runs - problem.runs_used) : null
  const runDisabled = !editable || busy !== null || coolingDown || Boolean(runLimited[viewPos]) || runsLeft === 0 || !online
  const submitDisabled = !editable || busy !== null || coolingDown || !online
  const warn = remaining != null && remaining < 5 * 60 * 1000
  const currentLang = problem?.languages.find((l) => l.id === language)
  const displayLang = editable
    ? currentLang
    : problem?.languages.find((l) => l.id === problem.draft.language) ?? problem?.languages[0]

  // ------------------------------------------------------------------ render
  const resultsTab = (
    <div className="space-y-4">
      {actionError && (
        <ErrorState
          title={actionError.title}
          message={actionError.message}
          onRetry={actionError.retry ? () => retry(actionError.retry) : undefined}
          retrying={busy !== null}
        />
      )}
      {coolingDown && (
        <p className="text-sm text-warning" role="status">
          Please wait {Math.max(1, Math.ceil((cooldownUntil! - now) / 1000))} s before running or submitting again.
        </p>
      )}
      {busy === 'run' && <LoadingState compact title="Running example tests..." />}
      {busy === 'submit' && <LoadingState compact title="Running all tests and scoring..." message="Hidden tests run on the server." />}

      {submitted ? (
        <div className="space-y-5">
          <EvaluationView evaluation={submitted.evaluation} optimalApproach={submitted.optimal_approach} commonMistakes={problem?.common_mistakes} />
          <details className="rounded-lg border border-border p-3">
            <summary className="cursor-pointer text-sm font-semibold text-text">Test details</summary>
            <div className="mt-3">
              <ExecutionResult execution={submitted.execution} signature={problem?.signature} isSql={problem?.kind === 'sql'} />
            </div>
          </details>
          {submitted.next.adaptive_reason && !submitted.next.completed && (
            <p className="text-sm text-text-secondary"><Sparkles className="mr-1 inline h-4 w-4 text-highlight" aria-hidden />{submitted.next.adaptive_reason}</p>
          )}
          <Button onClick={() => goNext(submitted)} className="w-full sm:w-auto">
            {submitted.next.completed ? 'View coding results' : 'Next problem'}
          </Button>
        </div>
      ) : priorResult ? (
        <div className="space-y-5">
          {priorResult.evaluation ? (
            <EvaluationView evaluation={priorResult.evaluation} optimalApproach={problem?.optimal_approach} commonMistakes={problem?.common_mistakes} />
          ) : (
            <EmptyState compact title="No evaluation stored" />
          )}
          {priorResult.execution && (
            <details className="rounded-lg border border-border p-3">
              <summary className="cursor-pointer text-sm font-semibold text-text">Test details</summary>
              <div className="mt-3">
                <ExecutionResult execution={priorResult.execution} signature={problem?.signature} isSql={problem?.kind === 'sql'} />
              </div>
            </details>
          )}
        </div>
      ) : problem?.status === 'skipped' ? (
        <EmptyState compact title="Skipped" message="This problem was skipped and scores 0." />
      ) : runResult[viewPos] ? (
        <ExecutionResult execution={runResult[viewPos]} signature={problem?.signature} isSql={problem?.kind === 'sql'} />
      ) : (
        busy === null && !actionError && (
          <EmptyState compact title="No results yet" message="Run your code to check it against the example tests. Submit when you are ready: submission is final." />
        )
      )}
    </div>
  )

  const historyTab = (
    <div>
      {submissionsError && <ErrorState title="Could not load submissions" message={submissionsError} onRetry={loadSubmissions} />}
      {!submissions && !submissionsError && <LoadingState compact title="Loading submissions..." />}
      {submissions && submissions.length === 0 && <EmptyState compact title="No runs or submissions yet" />}
      {submissions && submissions.length > 0 && (
        <ul className="space-y-1.5 text-sm">
          {submissions.map((s) => (
            <li key={s.submission_id} className="flex flex-wrap items-center gap-2 rounded-lg border border-border px-2 py-1.5">
              <Badge tone={s.kind === 'submit' ? 'primary' : 'neutral'}>{s.kind === 'submit' ? 'Submit' : 'Run'}</Badge>
              <span className="text-text">{s.language}</span>
              <span className="text-text-secondary">{labelFor(s.status)}</span>
              {s.total != null && <span className="text-text-secondary">{s.passed ?? 0}/{s.total} tests</span>}
              {s.score != null && <span className="font-semibold text-text">{s.score}/100</span>}
              <span className="ml-auto text-xs text-text-secondary">{formatTime(s.created_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )

  return (
    <div className="flex flex-col gap-3">
      {/* -------------------------------------------------- round header */}
      <div className="flex flex-col gap-3 rounded-xl border border-border bg-surface px-4 py-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <FileCode2 className="h-5 w-5 shrink-0 text-primary" aria-hidden />
          <h1 className="text-base font-bold text-text sm:text-lg">Coding round{session.role_name ? ` · ${session.role_name}` : ''}</h1>
          <span className="group relative inline-flex">
            <Badge tone="highlight" size="md" tabIndex={0} aria-describedby="level-reason" className="cursor-help">
              Level: {session.level}
            </Badge>
            {session.level_reason && (
              <span
                id="level-reason"
                role="tooltip"
                className="pointer-events-none absolute left-0 top-full z-30 mt-1 hidden w-72 rounded-lg border border-border bg-surface-light p-2 text-xs text-text shadow-lg group-focus-within:block group-hover:block"
              >
                {session.level_reason}
              </span>
            )}
          </span>
        </div>

        <nav aria-label="Problems in this round">
          <ol className="flex flex-wrap gap-1.5">
            {positions.map((pos) => {
              const p = session.problems.find((x) => x.position === pos)
              const current = pos === viewPos
              if (!p) {
                return (
                  <li key={pos}>
                    <span className="inline-flex items-center gap-1 rounded-lg border border-dashed border-border px-2.5 py-1.5 text-xs text-text-secondary" aria-label={`Problem ${pos + 1}: not unlocked yet`}>
                      <Lock className="h-3.5 w-3.5" aria-hidden />{pos + 1}
                    </span>
                  </li>
                )
              }
              const Icon = p.status === 'submitted' ? CheckCircle2 : p.status === 'skipped' ? Circle : CircleDot
              return (
                <li key={pos}>
                  <button
                    type="button"
                    onClick={() => void selectPosition(pos)}
                    aria-current={current ? 'step' : undefined}
                    aria-label={`Problem ${pos + 1}: ${p.title ?? ''}, ${labelFor(p.status)}${p.score != null ? `, score ${p.score}` : ''}`}
                    className={cn(
                      'inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-semibold',
                      current ? 'border-primary bg-primary/15 text-text' : 'border-border text-text-secondary hover:border-primary'
                    )}
                  >
                    <Icon className={cn('h-3.5 w-3.5', p.status === 'submitted' ? 'text-accent' : p.status === 'active' ? 'text-primary' : '')} aria-hidden />
                    {pos + 1}
                    {p.score != null && <span className="font-normal">· {Math.round(p.score)}</span>}
                  </button>
                </li>
              )
            })}
          </ol>
        </nav>

        <div className="flex flex-wrap items-center gap-2">
          <div
            className={cn(
              'inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 font-mono text-sm font-semibold',
              remaining != null && remaining <= 0 ? 'border-error/50 text-error' : warn ? 'border-warning/50 bg-warning/10 text-warning' : 'border-border text-text'
            )}
            role="timer"
            aria-label="Time remaining"
            data-testid="countdown"
          >
            <Clock className="h-4 w-4" aria-hidden />
            {remaining == null ? '--:--' : remaining <= 0 ? "Time's up" : formatClock(remaining)}
          </div>
          <Button variant="outline" size="sm" onClick={() => setDialog('finish')} disabled={!sessionActive || busy !== null}>
            <Flag className="h-4 w-4" aria-hidden />Finish round
          </Button>
        </div>
      </div>

      {!online && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-warning/50 bg-warning/10 px-3 py-2 text-sm text-text">
          <WifiOff className="h-4 w-4 text-warning" aria-hidden />
          You are offline. Your code is kept in this browser and will be saved when the connection returns. Run and Submit are disabled.
        </div>
      )}
      {remaining != null && remaining <= 0 && sessionActive && (
        <div role="alert" className="rounded-lg border border-error/50 bg-error/10 px-3 py-2 text-sm text-text">
          Time is up. The server is closing the round; your results will appear shortly.
        </div>
      )}

      <div aria-live="polite" role="status" className="sr-only">{announce}</div>

      {/* -------------------------------------------------- panels */}
      {!problem ? (
        <div className="rounded-xl border border-border bg-surface p-4">
          {problemError ? (
            <ErrorState
              title={problemError.code === 'no_problem_available' || problemError.code === 'problem_unavailable' ? 'This problem is not available' : 'The problem could not be loaded'}
              message={problemError.message}
              onRetry={() => void loadProblem(viewPos)}
              retrying={loadingProblem}
            />
          ) : (
            <div aria-busy="true" className="space-y-3" data-testid="problem-skeleton">
              <span className="sr-only">Loading problem...</span>
              <div className="h-6 w-1/2 animate-pulse rounded bg-surface-light" />
              <div className="h-4 w-1/3 animate-pulse rounded bg-surface-light" />
              <div className="h-40 animate-pulse rounded bg-surface-light" />
            </div>
          )}
        </div>
      ) : (
        <div className="grid min-w-0 gap-3 lg:grid-cols-2 2xl:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)_minmax(0,1fr)]">
          <section aria-label="Problem" className="min-w-0 overflow-y-auto rounded-xl border border-border bg-surface p-4 lg:max-h-[calc(100vh-11rem)] lg:row-span-2 2xl:row-span-1">
            <ProblemPanel problem={problem} />
          </section>

          <section aria-label="Code editor" className="flex min-w-0 flex-col gap-2 rounded-xl border border-border bg-surface p-3">
            <div className="flex flex-wrap items-center gap-2">
              <label htmlFor="language-select" className="text-sm text-text-secondary">Language</label>
              <select
                id="language-select"
                value={(editable ? language : displayLang?.id) ?? ''}
                onChange={(e) => switchLanguage(e.target.value as CodingLanguageId)}
                disabled={!editable || busy !== null}
                className="min-h-9 rounded-lg border border-border bg-surface-light px-2 text-sm text-text disabled:opacity-60"
              >
                {problem.languages.map((l) => (
                  <option key={l.id} value={l.id}>{l.name}{l.version ? ` (${l.version})` : ''}</option>
                ))}
              </select>
              <Button variant="ghost" size="sm" onClick={() => formatter?.()} disabled={!editable || !formatter} title={formatter ? 'Format document' : 'Formatting is not available for this language'}>
                Format
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setDialog('reset')} disabled={!editable || busy !== null}>
                <RotateCcw className="h-4 w-4" aria-hidden />Reset
              </Button>
              <span className="ml-auto text-xs text-text-secondary" aria-live="polite" data-testid="save-state">
                {!editable
                  ? problem.status !== 'active' ? 'View only' : ''
                  : save.state === 'saving' ? 'Saving…'
                  : save.state === 'saved' ? `Saved ${save.at ? formatTime(save.at) : ''}`
                  : save.state === 'unsaved' ? 'Not saved yet'
                  : save.state === 'error' ? `Not saved${save.message ? `: ${save.message}` : ''}`
                  : ''}
              </span>
            </div>
            {currentLang?.function_name && problem.kind !== 'sql' && (
              <p className="text-xs text-text-secondary">Implement <code className="font-mono text-text">{currentLang.function_name}</code>. Tip: press Ctrl+M to let Tab move focus out of the editor.</p>
            )}
            <div className="h-[420px] min-h-[320px] lg:h-[calc(100vh-24rem)] lg:min-h-[360px]">
              <CodeEditor
                value={editable ? code : problem.draft.code ?? ''}
                onChange={onCodeChange}
                language={displayLang?.monaco ?? 'plaintext'}
                readOnly={!editable}
                ariaLabel={`Code editor for ${problem.title}`}
                onFormatterChange={(fn) => setFormatter(() => fn)}
              />
            </div>
          </section>

          <section aria-label="Run and submit" className="flex min-w-0 flex-col gap-3 rounded-xl border border-border bg-surface p-3 lg:col-start-2 2xl:col-start-auto 2xl:max-h-[calc(100vh-11rem)]">
            {problem.status === 'active' && sessionActive && !submitted && (
              <div className="flex flex-wrap items-center gap-2">
                <Button variant="secondary" size="sm" onClick={() => void run()} disabled={runDisabled} isLoading={busy === 'run'} loadingText="Running...">
                  <Play className="h-4 w-4" aria-hidden />Run examples
                </Button>
                <Button size="sm" onClick={() => setDialog('submit')} disabled={submitDisabled} isLoading={busy === 'submit'} loadingText="Submitting...">
                  <Send className="h-4 w-4" aria-hidden />Submit
                </Button>
                <Button variant="ghost" size="sm" onClick={() => setDialog('skip')} disabled={busy !== null}>
                  <SkipForward className="h-4 w-4" aria-hidden />Skip
                </Button>
                <span className="ml-auto text-xs text-text-secondary">
                  {runsLeft != null ? `${problem.runs_used}/${problem.max_runs} runs used` : ''}
                </span>
              </div>
            )}
            {problem.status !== 'active' && slot && (
              <p className="text-sm text-text-secondary">
                {slot.status === 'submitted' ? `Submitted${slot.language ? ` in ${slot.language}` : ''}. This problem is view-only.` : 'Skipped. This problem is view-only.'}
              </p>
            )}
            <Tabs
              label="Execution output"
              active={tab}
              onChange={setTab}
              tabs={[
                { id: 'results', label: 'Results', content: resultsTab },
                { id: 'history', label: 'Submissions', content: historyTab },
              ]}
            />
          </section>
        </div>
      )}

      {/* -------------------------------------------------- dialogs */}
      <ConfirmDialog
        open={dialog === 'submit'}
        title="Submit this solution?"
        confirmLabel="Submit final answer"
        busy={busy === 'submit'}
        busyLabel="Submitting..."
        onConfirm={() => void submit()}
        onCancel={() => setDialog(null)}
      >
        <p>Submission is <strong className="text-text">final</strong> for this problem. Your code runs against the example and hidden tests and is scored on the server.</p>
        <p>You cannot edit or resubmit this problem afterwards.</p>
      </ConfirmDialog>
      <ConfirmDialog
        open={dialog === 'reset'}
        title="Reset to starter code?"
        confirmLabel="Reset code"
        danger
        onConfirm={resetToStarter}
        onCancel={() => setDialog(null)}
      >
        <p>Your current code for this language will be replaced by the starter code.</p>
      </ConfirmDialog>
      <ConfirmDialog
        open={dialog === 'skip'}
        title="Skip this problem?"
        confirmLabel="Skip problem"
        danger
        busy={busy === 'skip'}
        busyLabel="Skipping..."
        onConfirm={() => void skip()}
        onCancel={() => setDialog(null)}
      >
        <p>A skipped problem scores 0 and cannot be reopened.</p>
      </ConfirmDialog>
      <ConfirmDialog
        open={dialog === 'finish'}
        title="Finish the coding round?"
        confirmLabel="Finish round"
        danger
        busy={busy === 'finish'}
        busyLabel="Finishing..."
        onConfirm={() => void finish()}
        onCancel={() => setDialog(null)}
      >
        <p>Problems you have not submitted will be counted as skipped (score 0). Your results are then added to the final report.</p>
      </ConfirmDialog>
    </div>
  )
}
