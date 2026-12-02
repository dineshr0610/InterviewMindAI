import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'
import { cleanup, configure } from '@testing-library/react'

// Async UI assertions get more headroom than the 1 s default so the suite is stable on a loaded machine.
configure({ asyncUtilTimeout: 5000 })

afterEach(() => {
  cleanup()
  try {
    window.localStorage.clear()
  } catch {
    /* ignore */
  }
})
