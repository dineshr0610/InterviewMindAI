/**
 * Delay before the next status check of a background AI job.
 * Starts at 3 s and grows by half each time up to 15 s; a queued job (waiting for the GPU) and a hidden tab
 * are checked less often. Local generations take 1–3 minutes, so this keeps requests to a handful per job.
 */
export function pollDelay(attempt: number, status?: string): number {
  if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return 30000
  const base = Math.min(15000, Math.round(3000 * Math.pow(1.5, Math.max(0, attempt))))
  return status === 'pending' ? Math.max(base, 8000) : base
}
