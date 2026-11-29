import React from 'react'
import { cn } from '../../utils/cn'

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger'
  size?: 'sm' | 'md' | 'lg'
  isLoading?: boolean
  /** Text shown next to the spinner while loading (default "Loading..."). */
  loadingText?: string
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = 'primary', size = 'md', isLoading, loadingText, disabled, children, type = 'button', ...props }, ref) => {
    const baseStyles = 'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors duration-200 disabled:cursor-not-allowed disabled:opacity-50'

    const variants = {
      primary: 'bg-primary hover:bg-primary-dark text-background',
      secondary: 'border border-border bg-surface-light text-text hover:border-primary hover:bg-surface-light/70',
      outline: 'border-2 border-primary text-primary hover:bg-primary/10',
      danger: 'border-2 border-error text-error hover:bg-error/10',
      ghost: 'text-primary hover:bg-primary/10',
    }

    const sizes = {
      sm: 'min-h-9 px-3 py-2 text-sm',
      md: 'min-h-11 px-4 py-2.5 text-base',
      lg: 'min-h-12 px-6 py-3 text-lg',
    }

    return (
      <button
        ref={ref}
        type={type}
        disabled={isLoading || disabled}
        aria-busy={isLoading || undefined}
        className={cn(baseStyles, variants[variant], sizes[size], className)}
        {...props}
      >
        {isLoading ? (
          <>
            <span aria-hidden className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-current border-t-transparent" />
            {loadingText ?? 'Loading...'}
          </>
        ) : (
          children
        )}
      </button>
    )
  }
)

Button.displayName = 'Button'
