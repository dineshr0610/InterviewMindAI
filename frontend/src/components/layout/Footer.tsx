export function Footer() {
  return (
    <footer className="mt-auto border-t border-border bg-surface/80 px-4 py-6 sm:px-6">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 text-sm text-text-secondary sm:flex-row">
        <p>© 2024 InterviewMind AI. All rights reserved.</p>
        <nav aria-label="Footer" className="flex items-center gap-4">
          <a href="#" className="hover:text-primary">Privacy</a>
          <a href="#" className="hover:text-primary">Terms</a>
          <a href="#" className="hover:text-primary">Contact</a>
        </nav>
      </div>
    </footer>
  )
}
