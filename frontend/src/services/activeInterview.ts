// The interview in progress, so a browser refresh can restore it. Only the id is stored: the transcript and progress
// are rebuilt from the server, and a completed interview is never resumed.
const KEY = 'interviewmind.activeInterview'

function storage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null
  } catch {
    return null
  }
}

export function getActiveInterviewId(): string | null {
  return storage()?.getItem(KEY) ?? null
}

export function setActiveInterviewId(id: string): void {
  storage()?.setItem(KEY, id)
}

export function clearActiveInterview(): void {
  storage()?.removeItem(KEY)
}
