import React from 'react'
import { cn } from '../../utils/cn'

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'outlined' | 'elevated'
}

export const Card = React.forwardRef<HTMLDivElement, CardProps>(
  ({ className, variant = 'default', ...props }, ref) => {
    const variants = {
      default: 'bg-surface border border-border',
      outlined: 'border border-border bg-surface/60',
      elevated: 'bg-surface border border-border shadow-lg shadow-primary/10',
    }

    return (
      <div
        ref={ref}
        className={cn('rounded-xl p-4 sm:p-6', variants[variant], className)}
        {...props}
      />
    )
  }
)

Card.displayName = 'Card'
