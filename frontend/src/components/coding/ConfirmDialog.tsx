import { useId, useRef, type ReactNode } from 'react'
import { AlertTriangle } from 'lucide-react'
import { Button } from '../ui/Button'
import { useDialogA11y } from '../../hooks/useDialogA11y'

interface ConfirmDialogProps {
  open: boolean
  title: string
  children: ReactNode
  confirmLabel: string
  cancelLabel?: string
  busy?: boolean
  busyLabel?: string
  danger?: boolean
  onConfirm: () => void
  onCancel: () => void
}

/** Accessible modal confirmation (focus trap, Escape to cancel, focus restored on close). */
export function ConfirmDialog({
  open,
  title,
  children,
  confirmLabel,
  cancelLabel = 'Cancel',
  busy,
  busyLabel,
  danger,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const panelRef = useRef<HTMLDivElement>(null)
  const id = useId()
  useDialogA11y(open, panelRef, () => {
    if (!busy) onCancel()
  })
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div aria-hidden className="absolute inset-0 bg-background/80 backdrop-blur-sm" onClick={() => !busy && onCancel()} />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${id}-title`}
        aria-describedby={`${id}-desc`}
        tabIndex={-1}
        className="relative w-full max-w-md rounded-xl border border-border bg-surface p-6 shadow-2xl"
      >
        <div className="flex items-center gap-3">
          <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${danger ? 'bg-error/15' : 'bg-warning/15'}`}>
            <AlertTriangle className={`h-5 w-5 ${danger ? 'text-error' : 'text-warning'}`} aria-hidden />
          </div>
          <h2 id={`${id}-title`} className="text-lg font-semibold text-text">{title}</h2>
        </div>
        <div id={`${id}-desc`} className="mt-3 space-y-2 text-sm text-text-secondary">{children}</div>
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button variant="outline" onClick={onCancel} disabled={busy} data-autofocus>
            {cancelLabel}
          </Button>
          <Button variant={danger ? 'danger' : 'primary'} onClick={onConfirm} isLoading={busy} loadingText={busyLabel}>
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  )
}
