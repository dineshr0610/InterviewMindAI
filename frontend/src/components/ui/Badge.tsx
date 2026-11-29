import React from 'react'
import { cn } from '../../utils/cn'

export type BadgeTone = 'primary' | 'success' | 'warning' | 'error' | 'neutral' | 'highlight'

/** Tone classes built only from theme tokens; text stays AA-readable on every dark surface. */
export const BADGE_TONES: Record<BadgeTone, string> = {
  primary: 'bg-primary/15 text-primary border-primary/40',
  success: 'bg-accent/15 text-accent border-accent/40',
  warning: 'bg-warning/15 text-warning border-warning/40',
  error: 'bg-error/15 text-error border-error/40',
  neutral: 'bg-surface-light text-text-secondary border-border',
  highlight: 'bg-highlight/15 text-highlight border-highlight/40',
}

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: BadgeTone
  size?: 'sm' | 'md'
  pill?: boolean
}

export function Badge({ tone = 'neutral', size = 'sm', pill, className, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 border font-semibold leading-tight',
        size === 'sm' ? 'px-1.5 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs',
        pill ? 'rounded-full' : 'rounded-md',
        BADGE_TONES[tone],
        className
      )}
      {...props}
    />
  )
}
