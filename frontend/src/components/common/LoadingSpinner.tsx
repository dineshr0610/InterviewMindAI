import { Spinner } from '../ui/StateMessage'

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg'
  message?: string
}

/** Spinner with an optional message; announced to screen readers as a status update. */
export function LoadingSpinner({ size = 'md', message }: LoadingSpinnerProps) {
  const sizeClass = {
    sm: 'h-4 w-4',
    md: 'h-8 w-8',
    lg: 'h-12 w-12',
  }[size]

  return (
    <div role="status" aria-live="polite" className="flex flex-col items-center justify-center gap-3 py-6">
      <Spinner className={sizeClass} />
      <p className={message ? 'text-sm text-text-secondary' : 'sr-only'}>{message || 'Loading'}</p>
    </div>
  )
}
