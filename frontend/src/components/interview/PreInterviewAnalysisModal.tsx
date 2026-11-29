import React, { useRef } from 'react'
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
  ChevronDown,
  Wrench,
} from 'lucide-react'
import { Button } from '../ui/Button'
import { AiInsightsPanel, type AiInsights } from './AiInsightsPanel'
import { Badge, type BadgeTone } from '../ui/Badge'
import { useDialogA11y } from '../../hooks/useDialogA11y'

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
  /** direct | equivalent | partial | listed_only (scoring 2.1) */
  evidence_class?: 'direct' | 'equivalent' | 'partial' | 'listed_only' | string
  /** true when the evidence is use in Projects or Work Experience */
  counts_as_practical?: boolean
  /** certainty that the phrase refers to this skill (not proficiency) */
  match_confidence?: number
  evidence_strength?: 'demonstrated' | 'stated' | 'listed' | 'other' | string
  supporting_evidence?: { section: string; phrase: string; quote: string; evidence_type?: string }[]
}

/** Evidence classes mapped to semantic theme tones: direct = success, equivalent = primary, partial = warning, listed only = neutral. */
const CLASS_STYLE: Record<string, { label: string; tone: BadgeTone; hint: string }> = {
  direct: { label: 'Direct', tone: 'success', hint: 'The skill is named' },
  equivalent: { label: 'Equivalent', tone: 'primary', hint: 'A specific technology of this skill is named' },
  partial: { label: 'Partial', tone: 'warning', hint: 'Related work only; not proof' },
  listed_only: { label: 'Listed only', tone: 'neutral', hint: 'Only in the Skills list; not shown in use' },
}

const EvidenceBadges: React.FC<{ match: MatchedArea }> = ({ match }) => {
  const cls = match.evidence_class ? CLASS_STYLE[match.evidence_class] : undefined
  return (
    <div className="flex flex-wrap items-center gap-1.5 mb-1.5" data-testid="evidence-badges">
      {cls ? (
        <Badge tone={cls.tone} title={cls.hint}>
          {cls.label}
          <span className="sr-only">: {cls.hint}</span>
        </Badge>
      ) : match.evidence_type ? (
        <span className="text-[11px] font-semibold text-text">{EVIDENCE_LABEL[match.evidence_type] ?? match.evidence_type}</span>
      ) : null}
      {match.counts_as_practical && (
        <Badge tone="highlight" title="Counts toward practical evidence">
          <Wrench className="h-3 w-3" aria-hidden />
          Shown in use
        </Badge>
      )}
      <span className="text-[11px] text-text-secondary">
        {match.section ? `${match.section} · ` : ''}credit {Math.round(match.confidence * 100)}%
      </span>
    </div>
  )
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
  const panelRef = useRef<HTMLDivElement>(null)
  const open = isOpen && Boolean(analysis)
  useDialogA11y(open, panelRef, onClose)

  if (!open || !analysis) return null

  const getScoreColor = (score: number) => {
    if (score >= 75) return 'text-accent'
    if (score >= 50) return 'text-primary'
    if (score >= 25) return 'text-warning'
    return 'text-error'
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
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 p-2 backdrop-blur-sm sm:p-4"
        onMouseDown={(e) => {
          if (e.target === e.currentTarget) onClose()
        }}
      >
        <motion.div
          ref={panelRef}
          role="dialog"
          aria-modal="true"
          aria-labelledby="analysis-dialog-title"
          tabIndex={-1}
          initial={{ opacity: 0, scale: 0.95, y: 15 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 15 }}
          transition={{ duration: 0.2 }}
          className="relative flex max-h-[calc(100dvh-1rem)] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-2xl sm:max-h-[90vh]"
        >
          {/* Header */}
          <div className="flex items-start justify-between gap-3 border-b border-border bg-surface-light/40 px-4 py-4 sm:px-6">
            <div className="flex min-w-0 items-start gap-3">
              <div className="hidden h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/20 text-primary sm:flex">
                <Sparkles className="h-5 w-5" aria-hidden />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold uppercase tracking-wider text-primary">Stage 1 of 4 · Resume analysis</p>
                <h2 id="analysis-dialog-title" className="text-lg font-bold text-text">Resume Analysis & Role Alignment</h2>
                <p className="break-words text-xs text-text-secondary">
                  Candidate: <span className="font-semibold text-text">{candidateName}</span> • Role:{' '}
                  <span className="font-semibold text-primary">{analysis.selected_role}</span>
                </p>
                <p className="mt-1 text-[11px] text-text-secondary">
                  Analysis Source:{' '}
                  <span className={`font-semibold ${aiStatus === 'failed' ? 'text-warning' : 'text-accent'}`}>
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
              type="button"
              onClick={onClose}
              className="shrink-0 rounded-lg p-2 text-text-secondary transition-colors hover:bg-surface-light hover:text-text"
              aria-label="Close resume analysis"
            >
              <X className="h-5 w-5" aria-hidden />
            </button>
          </div>

          {/* Scrollable Content */}
          <div className="flex-1 space-y-6 overflow-y-auto p-4 sm:p-6">

            {/* Top Score Banner (Deterministic Baseline) */}
            <section aria-labelledby="role-match-heading" className="grid grid-cols-1 gap-4 rounded-xl border border-border bg-surface-light/40 p-4 sm:grid-cols-3 sm:p-5">
              <div className="flex flex-col items-center justify-center border-border sm:border-r sm:pr-4">
                <h3 id="role-match-heading" className="text-center text-xs font-semibold uppercase tracking-wider text-text-secondary">
                  Role match
                </h3>
                <div className="flex items-baseline gap-1 mt-1">
                  <span className={`text-4xl font-extrabold ${getScoreColor(analysis.role_match_score)}`}>
                    {analysis.role_match_score}
                  </span>
                  <span className="text-sm text-text-secondary">/ 100</span>
                </div>
                <p className="mt-2 px-2 text-center text-[11px] text-text-secondary">
                  Required skills, preferred skills and practical evidence for this role.
                </p>
              </div>

              <div className="sm:col-span-2 space-y-2.5 pl-0 sm:pl-2">
                <h3 className="block text-xs font-semibold uppercase tracking-wider text-text-secondary">
                  Score by category
                </h3>
                <div className="space-y-2">
                  {breakdownItems.map((item) => (
                    <div key={item.label} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="text-text-secondary flex items-center gap-1.5">
                          <item.icon className="h-3.5 w-3.5 text-primary" aria-hidden />
                          {item.label}
                        </span>
                        <span className="font-semibold text-text">{item.value}%</span>
                      </div>
                      <div
                        className="h-1.5 w-full overflow-hidden rounded-full bg-background"
                        role="progressbar"
                        aria-label={item.label}
                        aria-valuenow={item.value}
                        aria-valuemin={0}
                        aria-valuemax={100}
                      >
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
            </section>

            {/* How the score was calculated (scoring rules v2) */}
            {analysis.required_coverage !== undefined && analysis.required_coverage !== null && (
              <section className="space-y-3 rounded-xl border border-border bg-surface-light/20 p-4" data-testid="score-explanation">
                <h3 className="text-xs font-bold uppercase tracking-wider text-text">How this score was calculated</h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {scoreParts.map((part) => (
                    <div key={part.label} className="min-w-0 rounded-lg border border-border bg-surface/60 p-2.5">
                      <p className="text-[11px] uppercase tracking-wider text-text-secondary">{part.label}</p>
                      <p className={`text-lg font-bold ${part.value == null ? 'text-text-secondary' : getScoreColor(part.value)}`}>{fmt(part.value)}</p>
                      <p className="text-[11px] text-text-secondary">{part.hint}</p>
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
              </section>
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
            <details open className="group space-y-4 rounded-xl border border-border bg-surface/50 p-4">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-2 rounded text-xs font-bold uppercase tracking-wider text-text [&::-webkit-details-marker]:hidden">
                <span>Skill evidence: matched, partial and missing</span>
                <ChevronDown className="h-4 w-4 shrink-0 text-text-secondary transition-transform group-open:rotate-180" aria-hidden />
              </summary>
              {/* Legend, so badge colour is never the only carrier of meaning */}
              <ul className="flex flex-wrap gap-1.5 pt-3" aria-label="Evidence badge legend">
                {Object.values(CLASS_STYLE).map((c) => (
                  <li key={c.label} title={c.hint}>
                    <Badge tone={c.tone}>{c.label}</Badge>
                    <span className="sr-only">: {c.hint}</span>
                  </li>
                ))}
                <li title="Counts toward practical evidence">
                  <Badge tone="highlight"><Wrench className="h-3 w-3" aria-hidden />Shown in use</Badge>
                  <span className="sr-only">: counts toward practical evidence</span>
                </li>
              </ul>
              <div className="pt-4 space-y-6">
                {/* Keyword Extraction / Resume Facts Section */}
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    {hasMatchedAreas ? (
                      <CheckCircle2 className="h-4 w-4 text-accent" aria-hidden />
                    ) : (
                      <Layers className="h-4 w-4 text-text-secondary" aria-hidden />
                    )}
                    <h3 className="text-sm font-bold text-text">
                      {hasMatchedAreas
                        ? `Role Keywords Found in Resume (${analysis.matched_areas.length})`
                        : `No Direct Keywords Found (0 Matches)`}
                    </h3>
                  </div>
                  <div className="grid max-h-64 grid-cols-1 gap-3 overflow-y-auto pr-1 sm:grid-cols-2" tabIndex={0} role="region" aria-label="Matched skills">
                    {hasMatchedAreas ? (
                      analysis.matched_areas.map((match, i) => (
                        <div
                          key={i}
                          className="min-w-0 rounded-lg border border-border bg-surface-light/30 p-3"
                        >
                          <div className="mb-1 flex items-center justify-between gap-2">
                            <span className="min-w-0 break-words text-xs font-semibold text-text">{match.topic}</span>
                            {match.source && (
                              <span className="max-w-[120px] shrink-0 truncate rounded bg-surface-light px-1.5 py-0.5 text-[11px] font-medium text-text-secondary" title={match.source}>
                                {match.source}
                              </span>
                            )}
                          </div>
                          <EvidenceBadges match={match} />
                          {match.evidence ? (
                            <p className="line-clamp-2 break-words text-[11px] italic text-text-secondary">
                              &ldquo;{match.evidence}&rdquo;
                            </p>
                          ) : (
                            <p className="text-[11px] text-text-secondary">No resume text recorded for this match.</p>
                          )}
                          {match.reason && <p className="mt-1 text-[11px] text-text-secondary">{match.reason}</p>}
                        </div>
                      ))
                    ) : (
                      <div className="space-y-2 rounded-xl border border-dashed border-border bg-surface-light/20 p-4 sm:col-span-2">
                        <p className="text-xs font-medium leading-relaxed text-text">
                          Zero direct keyword matches were detected in this resume for <strong>{analysis.selected_role}</strong>.
                        </p>
                      </div>
                    )}
                  </div>
                </div>

                {/* Partial / implied evidence: shown separately so it is never mistaken for proof */}
                {analysis.partial_matches && analysis.partial_matches.length > 0 && (
                  <div className="space-y-2 rounded-xl border border-warning/30 bg-warning/5 p-4">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-text">
                      Partially evidenced ({analysis.partial_matches.length}): suggested, not proven
                    </h3>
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
                  <div className="space-y-2 rounded-xl border border-border bg-surface-light/20 p-4">
                    <div className="flex items-center gap-2">
                      <AlertCircle className="h-4 w-4 text-warning" aria-hidden />
                      <h3 className="text-xs font-bold uppercase tracking-wider text-text">
                        No evidence found ({analysis.missing_areas?.length ?? 0})
                      </h3>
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
                              className={`rounded-md border px-2.5 py-1 text-xs font-medium ${isPreferred
                                ? 'border-border bg-surface-light/60 text-text-secondary'
                                : 'border-warning/40 bg-warning/15 text-warning'}`}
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
                  <div className="space-y-2 rounded-xl border border-border bg-surface-light/20 p-4">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-text">
                      Other skills found ({analysis.unrelated_skills?.length ?? 0})
                    </h3>
                    <p className="text-[11px] text-text-secondary">Not required for this role; they do not change the score.</p>
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {(analysis.unrelated_skills ?? []).length === 0 && (
                        <span className="text-xs text-text-secondary">No other skills were found.</span>
                      )}
                      {(analysis.unrelated_skills ?? []).map((s, idx) => (
                        <span key={idx} className="rounded-md border border-border bg-surface-light/60 px-2.5 py-1 text-xs text-text-secondary">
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
          <div className="flex flex-col-reverse gap-2 border-t border-border bg-surface-light/20 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6 sm:py-4">
            <Button variant="ghost" size="sm" onClick={onClose}>
              Back to Form
            </Button>
            <Button
              variant="primary"
              size="md"
              onClick={onProceed}
              isLoading={isLoading}
              loadingText="Starting interview..."
              className="group gap-2"
            >
              Start AI Interview
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden />
            </Button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  )
}
export default PreInterviewAnalysisModal
