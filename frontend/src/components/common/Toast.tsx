import { motion, AnimatePresence } from 'framer-motion'
import { AlertCircle, CheckCircle, Info, X } from 'lucide-react'
import { useEffect } from 'react'

export interface ToastProps {
  id: string
  type: 'error' | 'success' | 'info'
  message: string
  duration?: number
  onClose: (id: string) => void
}

export function Toast({ id, type, message, duration = 3000, onClose }: ToastProps) {
  useEffect(() => {
    const timer = setTimeout(() => onClose(id), type === 'error' ? Math.max(duration, 6000) : duration)
    return () => clearTimeout(timer)
  }, [id, duration, onClose, type])

  const bgColor =
    type === 'error'
      ? 'bg-surface border-error/50'
      : type === 'success'
        ? 'bg-surface border-accent/50'
        : 'bg-surface border-primary/50'

  const Icon =
    type === 'error' ? AlertCircle : type === 'success' ? CheckCircle : Info

  const iconColor =
    type === 'error'
      ? 'text-error'
      : type === 'success'
        ? 'text-accent'
        : 'text-primary'

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      role={type === 'error' ? 'alert' : 'status'}
      className={`flex items-start gap-3 rounded-xl border px-4 py-3 shadow-lg ${bgColor}`}
    >
      <Icon className={`mt-0.5 h-5 w-5 flex-shrink-0 ${iconColor}`} aria-hidden />
      <p className="min-w-0 flex-1 break-words text-sm text-text">{message}</p>
      <button
        type="button"
        onClick={() => onClose(id)}
        className="-m-1 rounded p-1 text-text-secondary hover:text-text"
        aria-label="Dismiss notification"
      >
        <X className="h-4 w-4" aria-hidden />
      </button>
    </motion.div>
  )
}

export function ToastContainer({
  toasts,
  onClose,
}: {
  toasts: ToastProps[]
  onClose: (id: string) => void
}) {
  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 top-0 z-[60] flex flex-col items-end gap-3 p-4 [&>*]:pointer-events-auto [&>*]:w-full [&>*]:max-w-sm"
    >
      <AnimatePresence>
        {toasts.map((toast) => (
          <Toast
            key={toast.id}
            {...toast}
            onClose={onClose}
          />
        ))}
      </AnimatePresence>
    </div>
  )
}
