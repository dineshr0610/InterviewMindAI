"""Pydantic schemas for Module 1 contracts adhering strictly to module1_output_schema.json."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.utils.resume import MAX_RESUME_TEXT_CHARS


class ScoreBreakdown(BaseModel):
    core_skills: float = Field(..., ge=0, le=100, description="Core skills score (0-100)")
    technical_concepts: float = Field(..., ge=0, le=100, description="Technical concepts score (0-100)")
    project_experience: float = Field(..., ge=0, le=100, description="Project experience score (0-100)")
    frameworks_tools: float = Field(..., ge=0, le=100, description="Frameworks and tools score (0-100)")
    relevant_experience: float = Field(..., ge=0, le=100, description="Relevant work experience score (0-100)")


class MatchedArea(BaseModel):
    topic: str = Field(..., description="Canonical name of the skill or concept")
    category: str = Field(..., description="Category: core_skills, technical_concepts, frameworks_tools, etc.")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    section: str = Field(..., description="Section of resume: Projects, Experience, Skills, Certifications, etc.")
    source: str = Field(..., description="Specific project name, company, or section context")
    evidence: str = Field(..., description="Concrete sentence or phrase extracted from resume proving usage")
    evidence_type: str = Field(
        default="explicit",
        description="explicit (skill named) | equivalent (specific instance named) | implied (related work only)",
    )
    matched_phrase: Optional[str] = Field(default=None, description="Exact resume phrase that matched")
    reason: Optional[str] = Field(default=None, description="Why this evidence supports (or only suggests) the skill")
    # Added in scoring 2.1 (backward compatible; older clients ignore them).
    evidence_class: Optional[str] = Field(
        default=None,
        description="direct | equivalent | partial | listed_only (missing skills are reported in missing_areas)",
    )
    counts_as_practical: bool = Field(default=False, description="True when the evidence is use in Projects or Work")
    match_confidence: Optional[float] = Field(
        default=None, ge=0.0, le=1.0,
        description="How certain it is that the phrase refers to this skill (not the candidate's proficiency)",
    )
    evidence_strength: Optional[str] = Field(
        default=None, description="demonstrated (projects/work) | stated (summary, achievements) | listed (skills) | other",
    )
    supporting_evidence: List[Dict[str, str]] = Field(
        default_factory=list, description="Other verbatim resume evidence for the same skill (section, phrase, quote)",
    )


class InterviewContextItem(BaseModel):
    topic: str = Field(..., description="Technical topic or skill")
    category: str = Field(..., description="Category from role knowledge base")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Match confidence")
    evidence: str = Field(..., description="Evidence sentence from resume for personalized question generation")
    source: str = Field(..., description="Project name or experience title")


class Feedback(BaseModel):
    strengths: List[str] = Field(default_factory=list, description="Key candidate strengths identified")
    focus_areas: List[str] = Field(default_factory=list, description="Role-relevant areas requiring attention or study")
    resume_improvements: List[str] = Field(default_factory=list, description="Suggestions for improving resume clarity")


class CompetencyEvidence(BaseModel):
    topic: str = Field(..., description="Technical topic or skill")
    category: str = Field(..., description="Category from role knowledge base")
    status: str = Field(..., description="'strong_match', 'partial_match', or 'missing'")
    evidence: str = Field(..., description="Concrete sentence or phrase extracted from resume proving usage")
    source: str = Field(..., description="Project name, company, or section context")
    confidence: float = Field(0.0, description="Match confidence")

class CompetencyMatrix(BaseModel):
    target_role: str = Field(..., description="Canonical target role")
    programming_languages: List[CompetencyEvidence] = Field(default_factory=list)
    core_skills: List[CompetencyEvidence] = Field(default_factory=list)
    frameworks_tools: List[CompetencyEvidence] = Field(default_factory=list)
    technical_concepts: List[CompetencyEvidence] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    experience_evidence: List[Dict[str, Any]] = Field(default_factory=list)

class Module1Output(BaseModel):
    selected_role: str = Field(..., description="Selected target role name")
    role_match_score: float = Field(..., ge=0, le=100, description="Deterministic overall role match score (0-100)")
    score_breakdown: ScoreBreakdown = Field(..., description="Breakdown across 5 weighted categories")
    matched_areas: List[MatchedArea] = Field(default_factory=list, description="High-confidence matching skills with evidence")
    partial_matches: List[MatchedArea] = Field(default_factory=list, description="Moderate-confidence or partial matches with evidence")
    missing_areas: List[str] = Field(default_factory=list, description="Key role skills/concepts not demonstrated in resume")
    unrelated_skills: List[str] = Field(default_factory=list, description="Skills present in resume that do not belong to selected role")
    feedback: Feedback = Field(default_factory=Feedback, description="Actionable feedback breakdown")
    interview_context: List[InterviewContextItem] = Field(
        default_factory=list,
        description="Structured context passed to Module 2 for personalized question generation",
    )
    competency_matrix: Optional[CompetencyMatrix] = Field(
        default=None,
        description="Shared normalized resume evidence matrix",
    )
    ai_analysis: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "Validated, evidence-grounded AI qualitative analysis (AIResumeAnalysisOutput). "
            "Never mixed into the deterministic fields above; None when AI is unavailable."
        ),
    )
    analysis_source: str = Field(
        default="deterministic",
        description=(
            "'deterministic' = only the deterministic analysis is present (AI unavailable/rejected). "
            "'hybrid' = deterministic analysis plus a separate validated ai_analysis block. "
            "role_match_score and score_breakdown are ALWAYS deterministic."
        ),
    )
    required_coverage: Optional[float] = Field(default=None, description="Required-skill coverage 0-100 (scoring v2)")
    preferred_coverage: Optional[float] = Field(default=None, description="Preferred-skill coverage 0-100; null if the role has none")
    practical_evidence: Optional[float] = Field(default=None, description="Required skills shown in project/work use, 0-100")
    resume_completeness: Optional[float] = Field(default=None, description="Share of standard resume sections present, 0-100")
    missing_sections: List[str] = Field(default_factory=list, description="Standard sections not found in the resume")
    missing_preferred: List[str] = Field(default_factory=list, description="Entries of missing_areas that are nice-to-have (preferred), not required")
    has_work_experience: Optional[bool] = Field(default=None, description="Whether a work-experience section was found")
    score_explanation: List[str] = Field(default_factory=list, description="Plain-language explanation of every score")
    scoring_version: Optional[str] = Field(default=None, description="Version of the documented scoring rules")
    ai_insights: Optional[Dict[str, Any]] = Field(
        default=None,
        description="AI-generated (local Ollama) interpretation: assessment, role fit, projects, improvements, "
                    "interview prep. Grounded against the resume; never evidence, never changes scores.",
    )
    ai_job_id: Optional[str] = Field(default=None, description="Poll GET /api/interview/resume/ai-insights/{ai_job_id}")
    ai_model: Optional[str] = Field(default=None, description="Ollama model that produced ai_insights")
    ai_error: Optional[str] = Field(default=None, description="Why AI insights failed (no resume content)")
    ai_mode: Optional[str] = Field(default=None, description="RESUME_AI_MODE in effect: on | sync | off")
    ai_analysis_status: Optional[str] = Field(
        default=None,
        description=(
            "ready | pending (local model still working; deterministic results shown) | failed | disabled | "
            "skipped (no evidenced skill, so there is nothing to interpret; reason in ai_error)"
        ),
    )


class Module1AnalysisRequest(BaseModel):
    role: str = Field(..., description="Selected technical role name or role_id")
    resume_text: Optional[str] = Field(
        None, max_length=MAX_RESUME_TEXT_CHARS, description="Pre-extracted or raw resume text",
    )
    candidate_name: Optional[str] = Field(None, description="Candidate name (optional)")


AIMatchStatus = Literal["strong_match", "partial_match", "missing_evidence"]


class AIRequirementMatch(BaseModel):
    """A role requirement (concept/skill) assessed against the resume."""

    requirement: str
    importance: Optional[str] = None
    status: AIMatchStatus
    evidence: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class AITechnologyMatch(BaseModel):
    """A role technology/tool assessed against the resume."""

    technology: str
    status: AIMatchStatus
    evidence: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class AIProjectMatch(BaseModel):
    project: str = Field(...)
    relevance: str = Field(default="")
    evidence: List[str] = Field(default_factory=list)


class AIScoreBreakdown(BaseModel):
    core_requirements: float = Field(default=0.0)
    supporting_requirements: float = Field(default=0.0)
    technology_alignment: float = Field(default=0.0)
    project_relevance: float = Field(default=0.0)
    experience_relevance: float = Field(default=0.0)


class AIResumeAnalysisOutput(BaseModel):
    target_role: str = Field(default="")
    summary: str = Field(default="")
    ai_match_score: Optional[float] = Field(default=None)
    ai_score_breakdown: Optional[AIScoreBreakdown] = Field(default=None)
    core_requirements: List[AIRequirementMatch] = Field(default_factory=list)
    supporting_requirements: List[AIRequirementMatch] = Field(default_factory=list)
    technology_matches: List[AITechnologyMatch] = Field(default_factory=list)
    strong_matches: List[str] = Field(default_factory=list)
    partial_matches: List[str] = Field(default_factory=list)
    missing_or_unverified: List[str] = Field(default_factory=list)
    relevant_projects: List[AIProjectMatch] = Field(default_factory=list)
    skill_gaps: List[str] = Field(default_factory=list)
    transferable_skills: List[str] = Field(default_factory=list)
    interview_focus_areas: List[str] = Field(default_factory=list)


