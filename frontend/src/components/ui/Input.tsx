import React from 'react'
import { cn } from '../../utils/cn'

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string
  error?: string
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, className, id, ...props }, ref) => {
    const autoId = React.useId()
    const fieldId = id ?? autoId
    const errorId = `${fieldId}-error`
    return (
      <div className="w-full space-y-2">
        {label && <label htmlFor={fieldId} className="block text-sm font-medium text-text">{label}</label>}
        <input
          ref={ref}
          id={fieldId}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          className={cn(
            'w-full px-4 py-2.5 rounded-lg bg-surface border-2 border-border text-text placeholder-text-secondary transition-all duration-200 focus:outline-none focus:border-primary focus:bg-surface-light disabled:cursor-not-allowed disabled:opacity-60',
            error && 'border-error focus:border-error',
            className
          )}
          {...props}
        />
        {error && <p id={errorId} className="text-sm text-error" role="alert">{error}</p>}
      </div>
    )
  }
)

Input.displayName = 'Input'
