import { useEffect, useState } from 'react'
import type { CodingApiError } from '../../services/codingService'
import type { CodingSignature } from '../../types/coding'

export type ErrorKind = 'session_lost' | 'session_closed' | 'problem_closed' | 'rate' | 'unavailable' | 'network' | 'generic'

export interface DescribedError {
  kind: ErrorKind
  title: string
  message: string
}

/** Turns a normalised API error into clear UI copy. `action` names what the user was doing. */
export function describeError(err: CodingApiError, action: 'run' | 'submit' | 'save' | 'load' | 'skip' | 'finish' | 'start'): DescribedError {
  switch (err.code) {
    case 'token_required':
    case 'forbidden':
    case 'session_not_found':
      return {
        kind: 'session_lost',
        title: 'This browser lost access to the coding session',
        message:
          'The session key stored in this browser is missing or does not match the session. ' +
          'Session keys are only kept in the browser that started the round, so it cannot be resumed here.',
      }
    case 'session_closed':
      return { kind: 'session_closed', title: 'The coding round has ended', message: err.message }
    case 'problem_closed':
      return { kind: 'problem_closed', title: 'This problem is already closed', message: err.message }
    case 'rate_limited':
      return { kind: 'rate', title: 'Too many requests', message: err.message }
    case 'run_limit':
      return { kind: 'rate', title: 'Run limit reached', message: err.message }
    case 'execution_unavailable':
      return {
        kind: 'unavailable',
        title: 'Code execution is unavailable right now',
        message:
          `${action === 'submit' ? 'Your submission' : 'This run'} was NOT recorded and does not count. ` +
          `Your code is still in the editor; try again in a moment. (${err.message})`,
      }
    case 'language_unavailable':
      return { kind: 'generic', title: 'Language not available', message: err.message }
    case 'no_problem_available':
      return { kind: 'generic', title: 'No coding problem is available', message: err.message }
    case 'network_error':
    case 'timeout':
      return {
        kind: 'network',
        title: err.code === 'timeout' ? 'The server did not respond in time' : 'Connection problem',
        message:
          action === 'submit'
            ? `${err.message} Your submission may not have been recorded; the session will be refreshed when you retry.`
            : err.message,
      }
    default:
      return { kind: 'generic', title: 'Request failed', message: err.message }
  }
}

/** Compact JSON for test inputs/outputs. */
export function showValue(value: unknown): string {
  if (value === undefined) return '—'
  if (typeof value === 'string') return JSON.stringify(value)
  try {
    return JSON.stringify(value)
  } catch {
    return String(value)
  }
}

/** Renders function arguments as `name = value` pairs when the signature names them. */
export function showArgs(input: unknown, signature?: CodingSignature | null): string {
  const params = signature?.params
  if (Array.isArray(input) && params && params.length === input.length) {
    return input.map((v, i) => `${params[i].name} = ${showValue(v)}`).join(', ')
  }
  if (input && typeof input === 'object' && !Array.isArray(input)) {
    try {
      return JSON.stringify(input, null, 2)
    } catch {
      return String(input)
    }
  }
  return showValue(input)
}

export const STATUS_LABELS: Record<string, string> = {
  passed: 'Passed',
  wrong_answer: 'Wrong answer',
  runtime_error: 'Runtime error',
  timeout: 'Time limit exceeded',
  memory_limit: 'Memory limit exceeded',
  not_run: 'Not run',
  compile_error: 'Compile error',
  completed: 'Completed',
  rejected: 'Rejected',
}

export const labelFor = (s: string | null | undefined) =>
  s ? STATUS_LABELS[s] ?? s.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()) : '—'

export function difficultyTone(d: string | null | undefined): 'success' | 'warning' | 'error' | 'neutral' {
  const v = (d || '').toLowerCase()
  return v === 'easy' ? 'success' : v === 'medium' ? 'warning' : v === 'hard' ? 'error' : 'neutral'
}

export function formatClock(ms: number): string {
  const total = Math.max(0, Math.ceil(ms / 1000))
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  const mm = String(m).padStart(2, '0')
  const ss = String(s).padStart(2, '0')
  return h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`
}

export function formatTime(iso: string | number | Date): string {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

/**
 * Milliseconds left until `deadlineAt`, measured on the server's clock: the offset between the
 * server's `server_time` and the local clock (when the session was fetched) corrects for clock skew.
 */
export function useCountdown(deadlineAt: string | null, serverTime: string | null, receivedAt: number | null) {
  const compute = () => {
    if (!deadlineAt || !serverTime || receivedAt == null) return null
    const offset = Date.parse(serverTime) - receivedAt
    return Date.parse(deadlineAt) - (Date.now() + offset)
  }
  const [remaining, setRemaining] = useState<number | null>(compute)
  useEffect(() => {
    setRemaining(compute())
    if (!deadlineAt) return
    const id = window.setInterval(() => setRemaining(compute()), 1000)
    return () => window.clearInterval(id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deadlineAt, serverTime, receivedAt])
  return remaining
}

export function useOnlineStatus() {
  const [online, setOnline] = useState(() => (typeof navigator === 'undefined' ? true : navigator.onLine !== false))
  useEffect(() => {
    const on = () => setOnline(true)
    const off = () => setOnline(false)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    return () => {
      window.removeEventListener('online', on)
      window.removeEventListener('offline', off)
    }
  }, [])
  return online
}
