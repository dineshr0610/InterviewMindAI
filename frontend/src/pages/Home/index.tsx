import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { useState, useRef, useEffect, ChangeEvent } from 'react'
import { Header } from '../../components/layout/Header'
import { Footer } from '../../components/layout/Footer'
import { Input } from '../../components/ui/Input'
import { JobRoleCombobox } from '../../components/ui/JobRoleCombobox'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { useInterviewContext } from '../../context/InterviewContext'
import { interviewService } from '../../services/interviewService'
import { Sparkles, ArrowRight, FileText, Upload, X, Loader2 } from 'lucide-react'
import { motion } from 'framer-motion'

import { PreInterviewAnalysisModal, Module1AnalysisResult } from '../../components/interview/PreInterviewAnalysisModal'
import { StageProgress } from '../../components/interview/StageProgress'

interface FormData {
  name: string
  role: string
  topic: string
}

export default function HomePage() {
  const navigate = useNavigate()
  const { startInterview, isLoading, error } = useInterviewContext()
  const [submitError, setSubmitError] = useState<string | null>(null)

  const [resumeFile, setResumeFile] = useState<File | null>(null)
  const [resumeContext, setResumeContext] = useState<string | null>(null)
  const [resumeLoading, setResumeLoading] = useState(false)
  const [resumeError, setResumeError] = useState<string | null>(null)
  const [analysisResult, setAnalysisResult] = useState<Module1AnalysisResult | null>(null)
  const [showAnalysisModal, setShowAnalysisModal] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysisError, setAnalysisError] = useState<string | null>(null)
  const analysisRequestRef = useRef(0)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    defaultValues: {
      name: '',
      role: '',
      topic: '',
    },
  })

  const selectedRole = watch('role')

  const roleField = register('role', {
    required: 'Job role is required',
    minLength: {
      value: 2,
      message: 'Job role must be at least 2 characters',
    },
  })

  const fetchResumeAnalysis = async (text: string, targetRole: string, candidateName: string) => {
    if (!text || !targetRole) return null
    // Only the latest request may update the screen: a slow response for a previously selected
    // role must never overwrite the analysis for the role that is selected now.
    const requestId = ++analysisRequestRef.current
    try {
      setIsAnalyzing(true)
      setAnalysisError(null)
      const res = await interviewService.analyzeResume(text, targetRole, candidateName)
      const data = res.data || res
      if (requestId !== analysisRequestRef.current) return null
      setAnalysisResult(data)
      return data
    } catch (err) {
      if (requestId === analysisRequestRef.current) {
        const message = err instanceof Error ? err.message : 'Resume analysis failed.'
        setAnalysisResult(null)
        setAnalysisError(`Resume analysis failed: ${message}`)
      }
      return null
    } finally {
      if (requestId === analysisRequestRef.current) setIsAnalyzing(false)
    }
  }

  // Auto-analyze resume when target role changes
  useEffect(() => {
    let active = true

    const validateAndFetch = async () => {
      if (resumeContext && selectedRole && selectedRole.trim().length >= 2) {
        try {
          const normalizedCurrent = await interviewService.normalizeRole(selectedRole.trim())
          if (!active) return

          if (analysisResult) {
            // explicit validation
            if (analysisResult.selected_role === normalizedCurrent) {
              return // Reuse the existing analysis!
            } else {
              setAnalysisResult(null) // Mark stale by clearing
            }
          }

          await fetchResumeAnalysis(resumeContext, selectedRole.trim(), getValues('name') || 'Candidate')
        } catch (err) {
          if (!active) return
          // Never leave the previous role's analysis on screen when the new role could not be analysed.
          setAnalysisResult(null)
          const message = err instanceof Error ? err.message : 'Resume analysis failed.'
          setAnalysisError(`Resume analysis failed: ${message}`)
        }
      }
    }

    const timer = setTimeout(() => {
      validateAndFetch()
    }, 1000) // resume analysis is a slow local-LLM call; avoid firing it per keystroke

    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [selectedRole, resumeContext])

  const handleResumeUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setResumeError(null)
    setResumeLoading(true)

    try {
      const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
      const isDocx = file.name.toLowerCase().endsWith('.docx')

      if (!isPdf && !isDocx) {
        throw new Error('Please upload a valid PDF or DOCX resume.')
      }

      if (file.size > 5 * 1024 * 1024) {
        throw new Error('The resume file is too large. Maximum size is 5 MB.')
      }

      const currentRole = getValues('role')
      const result = await interviewService.uploadResume(file, currentRole || undefined)

      if (!result.resume_text) {
        throw new Error('Unable to read text from this resume.')
      }

      setResumeFile(file)
      setResumeContext(result.resume_text)
      setResumeError(null)

      if (currentRole && currentRole.trim()) {
        await fetchResumeAnalysis(result.resume_text, currentRole, getValues('name') || 'Candidate')
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to upload resume'
      setResumeError(errorMsg)
      setResumeFile(null)
      setResumeContext(null)
      setAnalysisResult(null)
    } finally {
      setResumeLoading(false)
      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
    }
  }

  const handleRemoveResume = () => {
    setResumeFile(null)
    setResumeContext(null)
    setResumeError(null)
    setAnalysisResult(null)
    setAnalysisError(null)
    setShowAnalysisModal(false)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const handlePreviewAnalysis = async () => {
    if (!resumeContext) return
    const currentRole = getValues('role')
    if (!currentRole || !currentRole.trim()) {
      setResumeError('Please select a Target Job Role to see role-specific match analysis.')
      return
    }

    try {
      const normalizedCurrent = await interviewService.normalizeRole(currentRole.trim())

      if (!analysisResult || analysisResult.selected_role !== normalizedCurrent) {
        const analysis = await fetchResumeAnalysis(
          resumeContext,
          currentRole.trim(),
          getValues('name') || 'Candidate'
        )
        if (analysis) {
          setShowAnalysisModal(true)
        }
      } else {
        setShowAnalysisModal(true)
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Resume analysis failed.'
      setAnalysisError(`Resume analysis failed: ${message}`)
    }
  }

  const proceedWithInterview = async () => {
    const data = getValues()
    try {
      setSubmitError(null)
      await startInterview(
        data.name,
        data.role,
        data.topic || undefined,
        'Easy',
        resumeContext || undefined,
        resumeFile?.name || undefined
      )
      setShowAnalysisModal(false)
      navigate('/interview')
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to start interview'
      setSubmitError(errorMsg)
      console.error('[Home] Interview start error:', err)
    }
  }

  const onSubmit = async (data: FormData) => {
    try {
      setSubmitError(null)

      // If a resume is uploaded, present the pre-interview analysis overview first!
      if (resumeContext && data.role) {
        let currentAnalysis = analysisResult
        
        const normalizedCurrent = await interviewService.normalizeRole(data.role.trim())

        if (!currentAnalysis || currentAnalysis.selected_role !== normalizedCurrent) {
          currentAnalysis = await fetchResumeAnalysis(
            resumeContext,
            data.role.trim(),
            data.name || 'Candidate'
          )
        }
        if (currentAnalysis) {
          setShowAnalysisModal(true)
          return
        }
        // The analysis failed and its error is shown; do not silently start without it.
        return
      }

      await proceedWithInterview()
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to start interview'
      setSubmitError(errorMsg)
      console.error('[Home] Interview start error:', err)
    }
  }

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.2,
      },
    },
  }

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.5 },
    },
  }

  return (
    <div className="flex flex-col min-h-screen">
      <Header showHome={false} />

      <main id="main-content" tabIndex={-1} className="flex-1 px-4 py-8 outline-none sm:py-12 md:px-6 lg:px-8">
        <motion.div
          className="mx-auto max-w-2xl space-y-8 sm:space-y-10"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          {/* Hero Section */}
          <motion.section variants={itemVariants} className="space-y-4 py-2 text-center sm:py-6">
            <h2 className="text-3xl font-bold text-text sm:text-4xl md:text-5xl">
              Prepare for your interview
            </h2>
            <p className="text-base text-text-secondary sm:text-lg">
              Practice with questions tailored to your target role and experience.
            </p>
          </motion.section>

          <motion.section variants={itemVariants} aria-labelledby="workflow-heading" className="space-y-3">
            <h2 id="workflow-heading" className="text-sm font-semibold uppercase tracking-wider text-text-secondary">
              How it works: four stages
            </h2>
            <StageProgress
              current="resume"
              completed={analysisResult ? ['resume'] : []}
            />
            <p className="text-sm text-text-secondary">
              Stage 1 analyses your resume against the role (optional). Then a technical interview, an optional coding
              test and a final report with a training plan.
            </p>
          </motion.section>

          <div className="flex justify-center items-center">
            {/* Form Section */}
            <motion.section variants={itemVariants} className="w-full">
              <Card variant="elevated" className="space-y-6 p-5 sm:p-8">
                <div>
                  <h2 className="text-2xl font-bold text-text">Start Interview</h2>
                </div>

                <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate aria-label="Start interview">
                  <Input
                    {...register('name', {
                      required: 'Name is required',
                      minLength: {
                        value: 2,
                        message: 'Name must be at least 2 characters',
                      },
                    })}
                    label="Candidate Name"
                    placeholder="e.g., Alex Johnson"
                    error={errors.name?.message}
                  />

                  <JobRoleCombobox
                    label="Target Job Role"
                    name={roleField.name}
                    value={watch('role') || ''}
                    onChange={(value) => {
                      setValue('role', value.trim(), { shouldValidate: true })
                    }}
                    placeholder="Select a role or type your own"
                    error={errors.role?.message}
                  />

                  {/* Resume Upload */}
                  <div className="w-full space-y-2">
                    <div>
                      <p id="resume-label" className="block text-sm font-medium text-text">Resume (Optional)</p>
                      <p id="resume-hint" className="mt-1 text-sm text-text-secondary">Add your resume for questions tailored to your experience.</p>
                    </div>

                    {!resumeFile ? (
                      <button
                        type="button"
                        onClick={() => fileInputRef.current?.click()}
                        disabled={resumeLoading}
                        aria-labelledby="resume-label resume-upload-text"
                        aria-describedby="resume-hint"
                        aria-busy={resumeLoading || undefined}
                        className="flex w-full flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed border-border p-6 text-text-secondary transition-colors duration-200 hover:border-primary hover:bg-surface-light/50 disabled:cursor-wait"
                      >
                        {resumeLoading ? (
                          <>
                            <Loader2 className="h-8 w-8 animate-spin text-primary" aria-hidden />
                            <span id="resume-upload-text" className="text-sm" role="status">Processing resume...</span>
                          </>
                        ) : (
                          <>
                            <Upload className="h-8 w-8 text-primary" aria-hidden />
                            <span id="resume-upload-text" className="text-sm font-medium text-text">Upload Resume</span>
                            <span className="text-xs">Supported format: PDF, DOCX</span>
                          </>
                        )}
                      </button>
                    ) : (
                      <motion.div
                        initial={{ opacity: 0, y: 5 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="space-y-2.5 rounded-lg border border-primary/30 bg-primary/10 p-3.5"
                      >
                        <div className="flex items-center justify-between gap-3">
                          <div className="flex min-w-0 items-center gap-3">
                            <FileText className="h-8 w-8 flex-shrink-0 text-primary" aria-hidden />
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium text-text" title={resumeFile.name}>{resumeFile.name}</p>
                              <p className="text-xs text-text-secondary" role="status" aria-live="polite">
                                {analysisResult ? (
                                  <span className="text-primary font-semibold">
                                    Match: {analysisResult.role_match_score}/100 • {analysisResult.matched_areas?.length || 0} skills aligned{' '}
                                    {analysisResult.role_match_score === 0 || !analysisResult.matched_areas?.length
                                      ? '(Foundational Mode)'
                                      : ''}
                                  </span>
                                ) : isAnalyzing ? (
                                  <span className="inline-flex items-center gap-1.5">
                                    <Loader2 className="h-3 w-3 animate-spin text-primary" aria-hidden />
                                    Analyzing role fit (this can take a moment)...
                                  </span>
                                ) : analysisError ? (
                                  'Resume uploaded · analysis not available'
                                ) : (
                                  'Resume uploaded · choose a target role to see the match'
                                )}
                              </p>
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={handleRemoveResume}
                            className="rounded-lg p-2 text-text-secondary transition-colors hover:bg-error/10 hover:text-error"
                            aria-label={`Remove resume ${resumeFile.name}`}
                          >
                            <X className="h-4 w-4" aria-hidden />
                          </button>
                        </div>

                        {/* Preview Analysis Button */}
                        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-primary/20 pt-2">
                          <button
                            type="button"
                            onClick={handlePreviewAnalysis}
                            disabled={isAnalyzing}
                            className="-mx-1 flex min-h-9 items-center gap-1.5 rounded px-1 text-xs font-semibold text-primary transition-colors hover:underline disabled:cursor-wait disabled:opacity-60"
                          >
                            <Sparkles className="h-3.5 w-3.5" aria-hidden />
                            {analysisResult ? 'View Match Breakdown & Gaps' : 'Preview Match Analysis'}
                          </button>
                          {analysisResult && (
                            <span className="min-w-0 break-words text-[11px] text-text-secondary">
                              Target: <strong className="text-text">{analysisResult.selected_role}</strong>
                            </span>
                          )}
                        </div>
                      </motion.div>
                    )}

                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                      onChange={handleResumeUpload}
                      className="hidden"
                      tabIndex={-1}
                      aria-hidden
                    />

                    {analysisError && (
                      <p className="text-sm text-error" role="alert" data-testid="analysis-error">{analysisError}</p>
                    )}
                    {resumeError && (
                      <p className="text-sm text-error" role="alert">{resumeError}</p>
                    )}
                  </div>

                  {submitError && (
                    <div className="rounded-lg border border-error/40 bg-error/10 p-3 text-sm text-error" role="alert">
                      {submitError}
                    </div>
                  )}

                  {error && (
                    <div className="rounded-lg border border-error/40 bg-error/10 p-3 text-sm text-error" role="alert">
                      {error}
                    </div>
                  )}

                  <div className="pt-2">
                    <p className="text-sm text-text-secondary text-center mb-4">
                      Your interview adapts to your answers and performance.
                    </p>
                    <Button
                      type="submit"
                      variant="primary"
                      size="lg"
                      isLoading={isSubmitting || isLoading || isAnalyzing}
                      loadingText={isAnalyzing ? 'Analyzing resume...' : 'Starting interview...'}
                      className="group w-full"
                    >
                      Start Interview
                      <ArrowRight className="h-5 w-5 transition-transform group-hover:translate-x-1" aria-hidden />
                    </Button>
                  </div>
                </form>

                <div className="pt-2">
                  <p className="text-xs text-text-secondary text-center">
                    No account required
                  </p>
                </div>
              </Card>
            </motion.section>
          </div>
        </motion.div>
      </main>

      {/* Pre-Interview Resume Match & Skill Gaps Modal */}
      <PreInterviewAnalysisModal
        isOpen={showAnalysisModal}
        onClose={() => setShowAnalysisModal(false)}
        onProceed={proceedWithInterview}
        analysis={analysisResult}
        candidateName={watch('name') || 'Candidate'}
        isLoading={isLoading}
      />

      <Footer />
    </div>
  )
}
