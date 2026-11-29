import React from 'react'
import { AlertTriangle, Inbox, RefreshCw } from 'lucide-react'
import { cn } from '../../utils/cn'
import { Button } from './Button'

/** CSS spinner (the global prefers-reduced-motion rule stops it for users who ask). */
export function Spinner({ className }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={cn('inline-block h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-primary border-t-transparent', className)}
    />
  )
}

interface StateProps {
  title?: string
  message?: React.ReactNode
  className?: string
  compact?: boolean
  children?: React.ReactNode
}

/** Loading placeholder for any async view; announced politely to screen readers. */
export function LoadingState({ title, message, className, compact, children }: StateProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        'flex flex-col items-center justify-center gap-3 text-center',
        compact ? 'py-4' : 'py-10',
        className
      )}
    >
      <Spinner className={compact ? 'h-5 w-5' : 'h-8 w-8'} />
      {title && <p className="font-semibold text-text">{title}</p>}
      {message && <p className="max-w-md text-sm text-text-secondary">{message}</p>}
      {children}
    </div>
  )
}

interface ErrorStateProps extends StateProps {
  onRetry?: () => void
  retryLabel?: string
  retrying?: boolean
}

/** Error block with an optional retry action; announced assertively. */
export function ErrorState({
  title = 'Something went wrong',
  message,
  className,
  onRetry,
  retryLabel = 'Try again',
  retrying,
  children,
}: ErrorStateProps) {
  return (
    <div role="alert" className={cn('rounded-xl border border-error/40 bg-error/10 p-4', className)}>
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-error" aria-hidden />
        <div className="min-w-0 flex-1 space-y-1">
          <p className="font-semibold text-text">{title}</p>
          {message && <div className="break-words text-sm text-text-secondary">{message}</div>}
          {children}
          {onRetry && (
            <div className="pt-2">
              <Button variant="outline" size="sm" onClick={onRetry} isLoading={retrying}>
                <RefreshCw className="h-4 w-4" aria-hidden />
                {retryLabel}
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

/** Neutral "nothing here yet" block so no async area is ever blank. */
export function EmptyState({ title, message, className, compact, children }: StateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-border text-center',
        compact ? 'px-4 py-5' : 'px-6 py-10',
        className
      )}
    >
      <Inbox className="h-6 w-6 text-text-secondary" aria-hidden />
      {title && <p className="font-semibold text-text">{title}</p>}
      {message && <p className="max-w-md text-sm text-text-secondary">{message}</p>}
      {children}
    </div>
  )
}
