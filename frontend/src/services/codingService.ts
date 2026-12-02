import type { AxiosError, AxiosRequestConfig } from 'axios'
import { api } from './api'
import type {
  CodingConfig,
  CodingLanguageId,
  CodingLanguageStatus,
  CodingProblemView,
  CodingResults,
  CodingSessionView,
  NextInfo,
  RunResponse,
  StartSessionResponse,
  StoredCodingSession,
  SubmissionListItem,
  SubmitResponse,
} from '../types/coding'

const BASE = '/api/coding'
const TOKEN_HEADER = 'X-Coding-Session-Token'
const SESSION_KEY = (interviewId: string) => `interviewmind.coding.session.${interviewId}`
const DRAFT_KEY = (sessionId: string, position: number) => `interviewmind.coding.draft.${sessionId}.${position}`

/** Normalised API error: HTTP status (0 = no response), backend error_code and a readable message. */
export class CodingApiError extends Error {
  status: number
  code: string
  /** Seconds to wait before retrying, parsed from a 429 message when the backend states it. */
  retryAfter: number | null

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'CodingApiError'
    this.status = status
    this.code = code
    const match = status === 429 ? /in (\d+)\s*s/i.exec(message) : null
    this.retryAfter = match ? Number(match[1]) : null
  }
}

export function toCodingError(err: unknown): CodingApiError {
  if (err instanceof CodingApiError) return err
  const ax = err as AxiosError<{ message?: string; error_code?: string; detail?: unknown }>
  if (ax && ax.isAxiosError) {
    const res = ax.response
    if (!res) {
      const timeout = ax.code === 'ECONNABORTED' || ax.code === 'ETIMEDOUT'
      return new CodingApiError(
        0,
        timeout ? 'timeout' : 'network_error',
        timeout
          ? 'The server took too long to respond.'
          : 'Cannot reach the server. Check your connection; your code is kept in this browser.'
      )
    }
    const data = res.data
    const detail = data?.detail
    const message =
      data?.message ||
      (typeof detail === 'string' ? detail : undefined) ||
      (Array.isArray(detail) ? 'The request was rejected by the server (validation error).' : undefined) ||
      `Request failed with status ${res.status}.`
    return new CodingApiError(res.status, data?.error_code || `http_${res.status}`, message)
  }
  return new CodingApiError(0, 'unknown', err instanceof Error ? err.message : 'Unexpected error.')
}

async function request<T>(config: AxiosRequestConfig, token?: string): Promise<T> {
  try {
    const response = await api.request({
      ...config,
      url: `${BASE}${config.url}`,
      headers: { ...(config.headers || {}), ...(token ? { [TOKEN_HEADER]: token } : {}) },
    })
    const body = response.data
    if (body && typeof body === 'object' && 'success' in body) {
      if (body.success === false) {
        throw new CodingApiError(response.status, body.error_code || 'error', body.message || 'Request failed.')
      }
      return body.data as T
    }
    return body as T
  } catch (err) {
    throw toCodingError(err)
  }
}

function safeStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null
  } catch {
    return null
  }
}

export interface LocalDraft {
  language: CodingLanguageId
  code: string
  updated_at: number
}

export const codingStorage = {
  getSession(interviewId: string): StoredCodingSession | null {
    try {
      const raw = safeStorage()?.getItem(SESSION_KEY(interviewId))
      if (!raw) return null
      const parsed = JSON.parse(raw)
      return parsed && typeof parsed.session_id === 'string' && typeof parsed.token === 'string' ? parsed : null
    } catch {
      return null
    }
  },
  setSession(interviewId: string, value: StoredCodingSession) {
    try {
      safeStorage()?.setItem(SESSION_KEY(interviewId), JSON.stringify(value))
    } catch {
      /* storage unavailable (private mode / quota); the session still works until the tab closes */
    }
  },
  clearSession(interviewId: string) {
    try {
      safeStorage()?.removeItem(SESSION_KEY(interviewId))
    } catch {
      /* ignore */
    }
  },
  getDraft(sessionId: string, position: number): LocalDraft | null {
    try {
      const raw = safeStorage()?.getItem(DRAFT_KEY(sessionId, position))
      return raw ? (JSON.parse(raw) as LocalDraft) : null
    } catch {
      return null
    }
  },
  setDraft(sessionId: string, position: number, draft: LocalDraft) {
    try {
      safeStorage()?.setItem(DRAFT_KEY(sessionId, position), JSON.stringify(draft))
    } catch {
      /* ignore */
    }
  },
  clearDraft(sessionId: string, position: number) {
    try {
      safeStorage()?.removeItem(DRAFT_KEY(sessionId, position))
    } catch {
      /* ignore */
    }
  },
}

export const codingService = {
  async getLanguages(): Promise<CodingLanguageStatus[]> {
    const data = await request<{ languages: CodingLanguageStatus[] }>({ method: 'GET', url: '/languages' })
    return data.languages ?? []
  },

  getConfig(): Promise<CodingConfig> {
    return request<CodingConfig>({ method: 'GET', url: '/config' })
  },

  startSession(interviewId: string, preferredLanguage?: CodingLanguageId | null): Promise<StartSessionResponse> {
    return request<StartSessionResponse>({
      method: 'POST',
      url: '/sessions',
      data: { interview_id: interviewId, ...(preferredLanguage ? { preferred_language: preferredLanguage } : {}) },
    })
  },

  getSession(sessionId: string, token: string): Promise<CodingSessionView> {
    return request<CodingSessionView>({ method: 'GET', url: `/sessions/${sessionId}` }, token)
  },

  getProblem(sessionId: string, token: string, position: number): Promise<CodingProblemView> {
    return request<CodingProblemView>({ method: 'GET', url: `/sessions/${sessionId}/problems/${position}` }, token)
  },

  saveDraft(sessionId: string, token: string, position: number, language: CodingLanguageId, code: string) {
    return request<{ saved_at: string }>(
      { method: 'PUT', url: `/sessions/${sessionId}/problems/${position}/draft`, data: { language, code } },
      token
    )
  },

  run(sessionId: string, token: string, position: number, language: CodingLanguageId, code: string) {
    return request<RunResponse>(
      { method: 'POST', url: `/sessions/${sessionId}/problems/${position}/run`, data: { language, code } },
      token
    )
  },

  submit(sessionId: string, token: string, position: number, language: CodingLanguageId, code: string) {
    return request<SubmitResponse>(
      { method: 'POST', url: `/sessions/${sessionId}/problems/${position}/submit`, data: { language, code } },
      token
    )
  },

  skip(sessionId: string, token: string, position: number) {
    return request<{ next: NextInfo }>({ method: 'POST', url: `/sessions/${sessionId}/problems/${position}/skip` }, token)
  },

  async listSubmissions(sessionId: string, token: string): Promise<SubmissionListItem[]> {
    const data = await request<{ submissions: SubmissionListItem[] }>(
      { method: 'GET', url: `/sessions/${sessionId}/submissions` },
      token
    )
    return data.submissions ?? []
  },

  complete(sessionId: string, token: string): Promise<CodingResults> {
    return request<CodingResults>({ method: 'POST', url: `/sessions/${sessionId}/complete` }, token)
  },

  getResults(sessionId: string, token: string): Promise<CodingResults> {
    return request<CodingResults>({ method: 'GET', url: `/sessions/${sessionId}/results` }, token)
  },
}
