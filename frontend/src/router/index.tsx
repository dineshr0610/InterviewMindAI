import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import HomePage from '../pages/Home'
import InterviewPage from '../pages/Interview'
import NotFoundPage from '../pages/NotFound'
import { LoadingState } from '../components/ui/StateMessage'

// Lazy so the Monaco editor is only downloaded when the coding round opens.
const CodingPage = lazy(() => import('../pages/Coding'))

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/interview" element={<InterviewPage />} />
        <Route
          path="/coding/:interviewId"
          element={
            <Suspense fallback={<LoadingState title="Loading the coding round..." />}>
              <CodingPage />
            </Suspense>
          }
        />
        <Route path="/404" element={<NotFoundPage />} />
        <Route path="*" element={<Navigate to="/404" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
