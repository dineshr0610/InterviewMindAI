import { useRef } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { LogOut } from 'lucide-react'
import { Button } from '../ui/Button'
import { useDialogA11y } from '../../hooks/useDialogA11y'

interface EndInterviewDialogProps {
  open: boolean
  isLoading: boolean
  onConfirm: () => void
  onCancel: () => void
}

export function EndInterviewDialog({
  open,
  isLoading,
  onConfirm,
  onCancel,
}: EndInterviewDialogProps) {
  const panelRef = useRef<HTMLDivElement>(null)
  useDialogA11y(open, panelRef, () => {
    if (!isLoading) onCancel()
  })

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => !isLoading && onCancel()}
            aria-hidden
            className="absolute inset-0 bg-background/80 backdrop-blur-sm"
          />
          <motion.div
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="end-interview-title"
            aria-describedby="end-interview-desc"
            tabIndex={-1}
            initial={{ opacity: 0, scale: 0.95, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 10 }}
            transition={{ duration: 0.2 }}
            className="relative w-full max-w-md rounded-xl border border-border bg-surface p-6 shadow-2xl"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-warning/15">
                <LogOut className="h-5 w-5 text-warning" aria-hidden />
              </div>
              <h2 id="end-interview-title" className="text-lg font-semibold text-text">End Interview?</h2>
            </div>
            <p id="end-interview-desc" className="mt-3 text-sm text-text-secondary">
              Your current interview progress will be saved. You will be able to
              view your performance analysis.
            </p>

            <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
              <Button variant="outline" onClick={onCancel} disabled={isLoading} data-autofocus>
                Continue Interview
              </Button>
              <Button
                variant="primary"
                isLoading={isLoading}
                loadingText="Ending..."
                onClick={onConfirm}
              >
                End Interview
              </Button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  )
}
