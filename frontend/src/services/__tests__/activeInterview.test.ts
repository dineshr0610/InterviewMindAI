import { beforeEach, describe, expect, it } from 'vitest'
import { clearActiveInterview, getActiveInterviewId, setActiveInterviewId } from '../activeInterview'

describe('activeInterview', () => {
  beforeEach(() => window.localStorage.clear())

  it('remembers the interview in progress and forgets it', () => {
    expect(getActiveInterviewId()).toBeNull()
    setActiveInterviewId('iv-1')
    expect(getActiveInterviewId()).toBe('iv-1')
    clearActiveInterview()
    expect(getActiveInterviewId()).toBeNull()
  })
})
