import { InterviewProvider } from './context/InterviewContext'
import { AppRouter } from './router'
import { MotionConfig } from 'framer-motion'

function App() {
  return (
    // reducedMotion="user": framer-motion skips transform/layout animations when the OS asks for reduced motion.
    <MotionConfig reducedMotion="user">
      <InterviewProvider>
        <AppRouter />
      </InterviewProvider>
    </MotionConfig>
  )
}

export default App
