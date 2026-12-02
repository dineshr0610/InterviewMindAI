import { useId, useRef, type ReactNode } from 'react'
import { cn } from '../../utils/cn'

export interface TabDef {
  id: string
  label: ReactNode
  content: ReactNode
}

/** WAI-ARIA tabs: roving tabindex, Arrow/Home/End keys move between tabs. */
export function Tabs({ tabs, active, onChange, label }: { tabs: TabDef[]; active: string; onChange: (id: string) => void; label: string }) {
  const base = useId()
  const refs = useRef<Record<string, HTMLButtonElement | null>>({})
  const index = Math.max(0, tabs.findIndex((t) => t.id === active))

  const focusTab = (i: number) => {
    const t = tabs[(i + tabs.length) % tabs.length]
    onChange(t.id)
    refs.current[t.id]?.focus()
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div
        role="tablist"
        aria-label={label}
        className="flex gap-1 border-b border-border"
        onKeyDown={(e) => {
          if (e.key === 'ArrowRight') { e.preventDefault(); focusTab(index + 1) }
          else if (e.key === 'ArrowLeft') { e.preventDefault(); focusTab(index - 1) }
          else if (e.key === 'Home') { e.preventDefault(); focusTab(0) }
          else if (e.key === 'End') { e.preventDefault(); focusTab(tabs.length - 1) }
        }}
      >
        {tabs.map((t) => {
          const selected = t.id === tabs[index].id
          return (
            <button
              key={t.id}
              ref={(el) => { refs.current[t.id] = el }}
              type="button"
              role="tab"
              id={`${base}-tab-${t.id}`}
              aria-selected={selected}
              aria-controls={`${base}-panel-${t.id}`}
              tabIndex={selected ? 0 : -1}
              onClick={() => onChange(t.id)}
              className={cn(
                '-mb-px border-b-2 px-3 py-2 text-sm font-semibold',
                selected ? 'border-primary text-text' : 'border-transparent text-text-secondary hover:text-text'
              )}
            >
              {t.label}
            </button>
          )
        })}
      </div>
      {tabs.map((t) => {
        const selected = t.id === tabs[index].id
        return (
          <div
            key={t.id}
            role="tabpanel"
            id={`${base}-panel-${t.id}`}
            aria-labelledby={`${base}-tab-${t.id}`}
            hidden={!selected}
            tabIndex={0}
            className="min-h-0 flex-1 overflow-y-auto pt-3 outline-none"
          >
            {selected && t.content}
          </div>
        )
      })}
    </div>
  )
}
