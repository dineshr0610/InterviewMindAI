import { useNavigate } from 'react-router-dom'
import { Button } from '../ui/Button'
import { Brain, Home } from 'lucide-react'

interface HeaderProps {
  title?: string
  showHome?: boolean
}

export function Header({ title = 'InterviewMind AI', showHome = true }: HeaderProps) {
  const navigate = useNavigate()

  return (
    <>
      <a
        href="#main-content"
        className="sr-only-focusable fixed left-4 top-2 z-[70] rounded-lg bg-primary px-4 py-2 font-semibold text-background"
      >
        Skip to main content
      </a>
      <header className="sticky top-0 z-40 border-b border-border bg-surface/90 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/20">
              <Brain className="h-6 w-6 text-primary" aria-hidden />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-base font-bold text-text sm:text-xl" title={title}>{title}</h1>
              <p className="hidden text-xs text-text-secondary sm:block">AI-Powered Interview Platform</p>
            </div>
          </div>
          <nav aria-label="Primary" className="flex items-center gap-2">
            {showHome && (
              <Button variant="outline" size="sm" onClick={() => navigate('/')}>
                <Home className="h-4 w-4" aria-hidden />
                <span>Home</span>
              </Button>
            )}
          </nav>
        </div>
      </header>
    </>
  )
}
