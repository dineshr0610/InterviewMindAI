import React from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  X,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Briefcase,
  Layers,
  ArrowRight,
  TrendingUp,
  Target,
  ShieldCheck,
} from 'lucide-react'
import { Button } from '../ui/Button'
import { AiInsightsPanel, type AiInsights } from './AiInsightsPanel'

export interface ScoreBreakdown {
  core_skills: number
  technical_concepts: number
  project_experience: number
  frameworks_tools: number
  relevant_experience: number
}

export interface MatchedArea {
  topic: string
  category: string
  confidence: number
  evidence?: string
  source?: string
  section?: string
  /** explicit = skill named; equivalent = a specific instance named (Kafka -> Message Queues); implied = related work only */
  evidence_type?: 'explicit' | 'equivalent' | 'implied' | string
  matched_phrase?: string
  reason?: string
}

const EVIDENCE_LABEL: Record<string, string> = {
  explicit: 'Named',
  equivalent: 'Equivalent',
  implied: 'Implied only',
}

export interface MissingArea {
  topic?: string
  category?: string
  importance?: string
}

export interface FeedbackData {
  summary: string
  strengths: string[]
  focus_areas: string[]
  resume_improvements: string[]
}

export interface Module1AnalysisResult {
  selected_role: string
  role_match_score: number
  score_breakdown: ScoreBreakdown
  matched_areas: MatchedArea[]
  partial_matches?: MatchedArea[]
  missing_areas: (string | MissingArea)[]
  unrelated_skills?: string[]
  feedback: FeedbackData
  interview_context: MatchedArea[]
  analysis_source?: 'hybrid' | 'deterministic'
  /** ready | pending (local model still working) | failed | disabled */
  ai_analysis_status?: string
  /** Scoring rules v2 (backend app/resume_processing/scorer.py) */
  required_coverage?: number | null
  preferred_coverage?: number | null
  practical_evidence?: number | null
  resume_completeness?: number | null
  missing_sections?: string[]
  /** Subset of missing_areas that are nice-to-have, not required */
  missing_preferred?: string[]
  has_work_experience?: boolean | null
  score_explanation?: string[]
  scoring_version?: string | null
  /** AI-generated interpretation from the local model (polled while ai_analysis_status is pending) */
  ai_insights?: AiInsights | null
  ai_job_id?: string | null
  ai_model?: string | null
  ai_error?: string | null
  /** RESUME_AI_MODE in effect: on | sync | off */
  ai_mode?: string | null
}

interface PreInterviewAnalysisModalProps {
  isOpen: boolean
  onClose: () => void
  onProceed: () => void
  analysis: Module1AnalysisResult | null
  candidateName: string
  isLoading?: boolean
}

export const PreInterviewAnalysisModal: React.FC<PreInterviewAnalysisModalProps> = ({
  isOpen,
  onClose,
  onProceed,
  analysis,
  candidateName,
  isLoading,
}) => {
  if (!isOpen || !analysis) return null

  const getScoreColor = (score: number) => {
    if (score >= 75) return 'text-emerald-400'
    if (score >= 50) return 'text-amber-400'
    if (score >= 25) return 'text-blue-400'
    return 'text-indigo-400'
  }

  const breakdownItems = [
    { label: 'Core Skills', value: analysis.score_breakdown?.core_skills ?? 0, icon: Target },
    { label: 'Technical Concepts', value: analysis.score_breakdown?.technical_concepts ?? 0, icon: Layers },
    { label: 'Project Experience', value: analysis.score_breakdown?.project_experience ?? 0, icon: Briefcase },
    { label: 'Frameworks & Tools', value: analysis.score_breakdown?.frameworks_tools ?? 0, icon: ShieldCheck },
    { label: 'Relevant Experience', value: analysis.score_breakdown?.relevant_experience ?? 0, icon: TrendingUp },
  ]

  const hasMatchedAreas = Boolean(analysis.matched_areas && analysis.matched_areas.length > 0)
  const aiStatus = analysis.ai_mode === 'off' ? 'disabled' : analysis.ai_analysis_status ?? 'disabled'
  const fmt = (v?: number | null) => (v === null || v === undefined ? 'n/a' : `${v}%`)
  const scoreParts = [
    { label: 'Required skills', value: analysis.required_coverage, hint: '60% of the role match' },
    { label: 'Preferred skills', value: analysis.preferred_coverage, hint: '15% of the role match' },
    { label: 'Practical evidence', value: analysis.practical_evidence, hint: '25%: shown in projects or work' },
    { label: 'Resume completeness', value: analysis.resume_completeness, hint: 'Not part of the role match' },
  ]

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm overflow-y-auto">
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 15 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 15 }}
          transition={{ duration: 0.2 }}
          className="relative w-full max-w-3xl max-h-[90vh] flex flex-col rounded-2xl bg-surface border border-surface-light shadow-2xl overflow-hidden my-auto"
        >
          {/* Header */}
          <div className="flex items-center justify-between px-6 py-4 border-b border-surface-light bg-surface-light/40">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/20 text-primary">
                <Sparkles className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-text">Resume Analysis & Role Alignment</h3>
                <p className="text-xs text-text-secondary">
                  Candidate: <span className="font-semibold text-text">{candidateName}</span> • Role:{' '}
                  <span className="font-semibold text-primary">{analysis.selected_role}</span>
                </p>
                <p className="text-[10px] text-text-secondary mt-1">
                  Analysis Source:{' '}
                  <span className={`font-semibold ${aiStatus === 'failed' ? 'text-amber-400' : 'text-emerald-400'}`}>
                    {aiStatus === 'ready'
                      ? 'Evidence-based matching + AI insights (local model)'
                      : aiStatus === 'pending'
                        ? 'Evidence-based matching (AI insights being generated)'
                        : aiStatus === 'failed'
                          ? 'Evidence-based matching (AI insights failed; see below)'
                          : 'Evidence-based matching (AI insights turned off)'}
                  </span>
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-text-secondary hover:text-text hover:bg-surface-light transition-colors"
              aria-label="Close"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Scrollable Content */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">

            {/* Top Score Banner (Deterministic Baseline) */}
            <div className={`grid grid-cols-1 sm:grid-cols-3 gap-4 p-5 rounded-xl bg-gradient-to-br from-surface-light/80 to-surface-light/30 border border-surface-light`}>
              <div className="flex flex-col items-center justify-center sm:border-r border-surface-light/50 sm:pr-4">
                <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider text-center">
                  ROLE MATCH
                </span>
                <div className="flex items-baseline gap-1 mt-1">
                  <span className={`text-4xl font-extrabold ${getScoreColor(analysis.role_match_score)}`}>
                    {analysis.role_match_score}
                  </span>
                  <span className="text-sm text-text-secondary">/ 100</span>
                </div>
                <p className="text-[9px] text-text-secondary/70 mt-2 text-center px-2">
                  Required skills, preferred skills and practical evidence for this role.
                </p>
              </div>

              <div className="sm:col-span-2 space-y-2.5 pl-0 sm:pl-2">
                <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider block">
                  Score by category
                </span>
                <div className="space-y-2">
                  {breakdownItems.map((item) => (
                    <div key={item.label} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="text-text-secondary flex items-center gap-1.5">
                          <item.icon className="h-3.5 w-3.5 text-primary/70" />
                          {item.label}
                        </span>
                        <span className="font-semibold text-text">{item.value}%</span>
                      </div>
                      <div className="h-1.5 w-full bg-surface-light rounded-full overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          animate={{ width: `${item.value}%` }}
                          transition={{ duration: 0.5, delay: 0.1 }}
                          className="h-full bg-primary rounded-full"
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* How the score was calculated (scoring rules v2) */}
            {analysis.required_coverage !== undefined && analysis.required_coverage !== null && (
              <div className="space-y-3 p-4 rounded-xl bg-surface-light/20 border border-surface-light/60" data-testid="score-explanation">
                <h4 className="text-xs font-bold text-text uppercase tracking-wider">How this score was calculated</h4>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {scoreParts.map((part) => (
                    <div key={part.label} className="rounded-lg bg-surface/60 border border-surface-light p-2.5">
                      <p className="text-[10px] text-text-secondary uppercase tracking-wider">{part.label}</p>
                      <p className={`text-lg font-bold ${getScoreColor(part.value ?? 0)}`}>{fmt(part.value)}</p>
                      <p className="text-[10px] text-text-secondary/80">{part.hint}</p>
                    </div>
                  ))}
                </div>
                {analysis.score_explanation && analysis.score_explanation.length > 0 && (
                  <ul className="list-disc pl-5 space-y-1 text-xs text-text-secondary leading-relaxed">
                    {analysis.score_explanation.map((line, idx) => (
                      <li key={idx}>{line}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}

            {/* AI resume insights (local Ollama), clearly separated from the evidence-based analysis */}
            <AiInsightsPanel
              jobId={analysis.ai_job_id}
              initialStatus={aiStatus}
              initialInsights={analysis.ai_insights}
              initialModel={analysis.ai_model}
              initialError={analysis.ai_error}
              mode={analysis.ai_mode}
            />

            {/* Collapsible Baseline Details */}
            <details open className="group space-y-4 border border-surface-light rounded-xl p-4 bg-surface/50">
              <summary className="text-xs font-bold text-text uppercase tracking-wider cursor-pointer list-none flex items-center justify-between">
                <span>Skill evidence: matched, partial and missing</span>
                <span className="text-text-secondary group-open:rotate-180 transition-transform">▼</span>
              </summary>
              <div className="pt-4 space-y-6">
                {/* Keyword Extraction / Resume Facts Section */}
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    {hasMatchedAreas ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                    ) : (
                      <Layers className="h-4 w-4 text-indigo-400" />
                    )}
                    <h4 className="text-sm font-bold text-text">
                      {hasMatchedAreas
                        ? `Role Keywords Found in Resume (${analysis.matched_areas.length})`
                        : `No Direct Keywords Found (0 Matches)`}
                    </h4>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-48 overflow-y-auto pr-1">
                    {hasMatchedAreas ? (
                      analysis.matched_areas.map((match, i) => (
                        <div
                          key={i}
                          className="p-3 rounded-lg bg-surface-light/30 border border-surface-light/60 transition-colors"
                        >
                          <div className="flex items-center justify-between mb-1">
                            <span className="font-semibold text-xs text-text">{match.topic}</span>
                            {match.source && (
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-surface-light text-text-secondary font-medium truncate max-w-[120px]">
                                {match.source}
                              </span>
                            )}
                          </div>
                          {match.evidence_type && (
                            <p className="text-[10px] text-text-secondary mb-1">
                              <span className="font-semibold text-text">{EVIDENCE_LABEL[match.evidence_type] ?? match.evidence_type}</span>
                              {match.section ? ` · ${match.section}` : ''} · confidence {Math.round(match.confidence * 100)}%
                            </p>
                          )}
                          {match.evidence ? (
                            <p className="text-[11px] text-text-secondary line-clamp-2 italic">
                              &ldquo;{match.evidence}&rdquo;
                            </p>
                          ) : (
                            <p className="text-[11px] text-text-secondary">No resume text recorded for this match.</p>
                          )}
                          {match.reason && <p className="mt-1 text-[10px] text-text-secondary">{match.reason}</p>}
                        </div>
                      ))
                    ) : (
                      <div className="col-span-2 p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/30 space-y-2">
                        <p className="text-xs text-indigo-200 leading-relaxed font-medium">
                          Zero direct keyword matches were detected in this resume for <strong>{analysis.selected_role}</strong>.
                        </p>
                      </div>
                    )}
                  </div>
                </div>

                {/* Partial / implied evidence: shown separately so it is never mistaken for proof */}
                {analysis.partial_matches && analysis.partial_matches.length > 0 && (
                  <div className="p-4 rounded-xl bg-surface-light/20 border border-surface-light space-y-2">
                    <h4 className="text-xs font-bold text-text uppercase tracking-wider">
                      Partially evidenced ({analysis.partial_matches.length}): suggested, not proven
                    </h4>
                    <ul className="space-y-1.5">
                      {analysis.partial_matches.map((m, i) => (
                        <li key={i} className="text-[11px] text-text-secondary">
                          <span className="font-semibold text-text">{m.topic}</span>
                          {' · '}{m.reason || (m.evidence ? `“${m.evidence}”` : 'related evidence')}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Baseline Missing Areas (Always shown) */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {/* Missing Topics */}
                  <div className="p-4 rounded-xl bg-surface-light/20 border border-surface-light space-y-2">
                    <div className="flex items-center gap-2">
                      <AlertCircle className="h-4 w-4 text-amber-400" />
                      <h4 className="text-xs font-bold text-text uppercase tracking-wider">
                        No evidence found ({analysis.missing_areas?.length ?? 0})
                      </h4>
                    </div>
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {analysis.missing_areas && analysis.missing_areas.length > 0 ? (
                        analysis.missing_areas.map((m, idx) => {
                          const skillName = typeof m === 'string' ? m : m?.topic || String(m)
                          const isPreferred = (analysis.missing_preferred ?? []).includes(skillName)
                          return (
                            <span
                              key={idx}
                              title={isPreferred ? 'Nice-to-have for this role' : 'Required for this role'}
                              className={`text-xs px-2.5 py-1 rounded-md font-medium border ${isPreferred
                                ? 'bg-surface-light/60 text-text-secondary border-surface-light'
                                : 'bg-amber-500/15 text-amber-300 border-amber-500/30'}`}
                            >
                              {skillName}{isPreferred ? ' (preferred)' : ''}
                            </span>
                          )
                        })
                      ) : (
                        <span className="text-xs text-text-secondary">Every role skill has some evidence.</span>
                      )}
                    </div>
                  </div>

                  {/* Other skills on the resume that this role does not ask for */}
                  <div className="p-4 rounded-xl bg-surface-light/20 border border-surface-light space-y-2">
                    <h4 className="text-xs font-bold text-text uppercase tracking-wider">
                      Other skills found ({analysis.unrelated_skills?.length ?? 0})
                    </h4>
                    <p className="text-[10px] text-text-secondary">Not required for this role; they do not change the score.</p>
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {(analysis.unrelated_skills ?? []).map((s, idx) => (
                        <span key={idx} className="text-xs px-2.5 py-1 rounded-md bg-surface-light/60 text-text-secondary border border-surface-light">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

              </div>
            </details>
          </div>

          {/* Footer Actions */}
          <div className="flex items-center justify-between px-6 py-4 border-t border-surface-light bg-surface-light/20">
            <button
              onClick={onClose}
              className="text-xs font-medium text-text-secondary hover:text-text transition-colors"
            >
              Back to Form
            </button>
            <Button
              variant="primary"
              size="md"
              onClick={onProceed}
              isLoading={isLoading}
              className="group gap-2"
            >
              Start AI Interview
              <ArrowRight className="h-4 w-4 group-hover:translate-x-1 transition-transform" />
            </Button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  )
}
export default PreInterviewAnalysisModal
