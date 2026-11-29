"""AI resume insights (Stage 1): a grounded, local-LLM interpretation of the deterministic analysis.

What it is
    The deterministic analyser (parser -> evidence -> matcher -> scorer) stays the source of truth for skills,
    evidence, matches, gaps and the match score. This module asks the local Ollama model to *interpret* that
    result for the candidate: overall impression, role fit, project insights, resume improvements and
    interview preparation. It never changes a score and never adds evidence.

How it runs (RESUME_AI_MODE)
    ``on`` (default) / ``background``: the analysis request returns immediately with ``ai_analysis_status``
        ``pending`` and an ``ai_job_id``; one background worker generates the insights; the frontend polls
        ``GET /api/interview/resume/ai-insights/{job_id}``. Identical requests share one job (no duplicates).
    ``sync``: wait for the result (tests / fast hardware).
    ``off``: no AI call; status ``disabled``.

Grounding
    The prompt contains only the role requirements (from the active catalogue database), the deterministic
    results and a compact, contact-free extract of the resume. The model output is validated against a JSON
    schema, then every item that names a technology found neither in the resume nor in the role requirements,
    every project that is not in the resume, and every "quoted" bullet that is not resume text is dropped.
    Removed items are counted in ``grounding.dropped_items``.

Performance (RTX 2050, 4 GB)
    One worker thread, so only one generation and one model at a time. A compact prompt (~1.5k tokens), a bounded
    output (``RESUME_AI_MAX_TOKENS``), the shared ``OLLAMA_NUM_CTX`` (no model reload) and ``OLLAMA_KEEP_ALIVE``.
    The primary model (``OLLAMA_CHAT_MODEL``) is tried first; the fallback model (``OLLAMA_FALLBACK_CHAT_MODEL``) is
    used once if the primary times out, returns unusable JSON or cannot be loaded. Logs contain timings, sizes and
    model names only, never resume text.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from pydantic import BaseModel, Field, ValidationError

from ai_engine.providers import ai_queue

logger = logging.getLogger("interviewmind.resume_processing.ai_insights")

PROMPT_VERSION = "insights-v2"
MAX_ITEMS = 4
MAX_ITEM_CHARS = 260
MAX_PARAGRAPH_CHARS = 700
MAX_PROJECTS = 2


def ai_mode() -> str:
    mode = os.getenv("RESUME_AI_MODE", "on").strip().lower()
    return {"background": "on", "true": "on", "1": "on", "false": "off", "0": "off"}.get(mode, mode)


def _timeout() -> float:
    return float(os.getenv("RESUME_AI_TIMEOUT_SECONDS", "240"))


def _max_tokens() -> int:
    return int(os.getenv("RESUME_AI_MAX_TOKENS", "1400"))


def _cache_ttl() -> float:
    return float(os.getenv("RESUME_AI_CACHE_TTL_SECONDS", str(6 * 3600)))


# ----------------------------------------------------------------------------- output schema

def _L(lo: int, hi: int, desc: str):
    return Field(..., min_length=lo, max_length=hi, description=desc)


class ProjectInsight(BaseModel):
    project: str = Field(..., description="Project title copied exactly from the resume")
    technical_value: str = Field(..., description="What is technically valuable or difficult about it (1-2 sentences)")
    technologies: List[str] = _L(0, 5, "Technologies named in THIS project's text")
    role_relevance: str = Field(..., description="Why it matters, or does not, for the target role")
    missing_details: List[str] = _L(1, 2, "Details that would make the description stronger (scale, design, results)")


class RoleFit(BaseModel):
    summary: str = Field(..., description="How well the resume fits the target role (2-3 sentences, no numbers)")
    projects_demonstrate_skills: str = Field(..., description="Whether the projects show the role's key skills")
    experience_vs_expectations: str = Field(..., description="Work experience versus what the role expects")
    missing_qualifications: List[str] = _L(0, 2, "Important missing role requirements")
    claimed_but_not_demonstrated: List[str] = _L(0, 2, "Skills listed but not shown in any project or job")


class Improvements(BaseModel):
    resume_changes: List[str] = _L(1, 2, "Specific edits to the resume")
    vague_bullets: List[str] = _L(0, 2, "Weak or vague bullets, quoted exactly from the resume")
    missing_metrics: List[str] = _L(0, 2, "Where a measurable result is missing")
    missing_technical_details: List[str] = _L(0, 2, "Technical details that are missing")
    skills_to_improve: List[str] = _L(1, 2, "Skills or topics to study for this role")


class InterviewPrep(BaseModel):
    likely_questions: List[str] = _L(2, 2, "Technical questions an interviewer is likely to ask about THIS resume")
    projects_to_explain: List[str] = _L(0, 2, "Project titles the candidate should prepare to explain")
    challenge_areas: List[str] = _L(1, 2, "Claims or areas an interviewer may probe or challenge")
    skills_to_deepen: List[str] = _L(1, 2, "Skills that need stronger practical understanding")


class ResumeInsights(BaseModel):
    overall_assessment: str = Field(..., description="Overall professional impression (2-3 sentences, no numbers)")
    strongest_qualifications: List[str] = _L(1, 2, "Strongest qualifications, grounded in the resume")
    relevant_experience: str = Field(..., description="Relevant experience in 1-2 sentences, or say none is listed")
    technical_strengths: List[str] = _L(1, 2, "Technical strengths shown in projects or jobs")
    areas_to_improve: List[str] = _L(1, 2, "Weaknesses or gaps for this role")
    role_fit: RoleFit
    project_insights: List[ProjectInsight] = _L(0, 2, "Insights for the most important projects in the resume")
    improvements: Improvements
    interview_prep: InterviewPrep
    insufficient_evidence: List[str] = _L(0, 2, "Things that cannot be judged from the resume")


INSIGHTS_JSON_SCHEMA = ResumeInsights.model_json_schema()

SYSTEM_PROMPT = (
    "You are a senior technical recruiter reviewing one resume for one target role. "
    "You receive (1) the role requirements, (2) a deterministic evidence analysis that is the source of truth for "
    "which skills are evidenced, partial or missing, and (3) an extract of the resume.\n"
    "Rules:\n"
    "- Use ONLY facts present in the resume extract or the evidence analysis. Never invent projects, employers, "
    "dates, certifications, metrics, skills or achievements.\n"
    "- Do not contradict the evidence analysis: a skill it lists as missing is missing; a partial skill is "
    "suggested, not proven.\n"
    "- If the resume does not show something, say so explicitly (also list it under insufficient_evidence).\n"
    "- 'project' must be a project title copied from the resume. 'vague_bullets' must quote resume text exactly and "
    "contain only bullets that lack a concrete result, scale or technical detail; return [] if every bullet is specific.\n"
    "- evidence_analysis.evidenced items carry a class: 'direct' or 'equivalent' with practical=true were SHOWN in a "
    "project or job; 'listed_only' was only listed in Skills; practical=false means stated (summary) but not shown. "
    "Describe listed-only and summary-only skills as listed or stated, never as demonstrated, used in production or "
    "in a project. technical_strengths may only name skills with practical=true.\n"
    "- Copy every number (years, percentages, counts, latency) exactly as the resume writes it; never round, add "
    "'+', estimate or combine numbers. Do not restate the match score or coverage percentages.\n"
    "- A missing preferred skill is 'preferred' (nice to have), never 'required'.\n"
    "- Do not describe how something was implemented (authentication, scaling, testing ...) unless the resume says so.\n"
    "- Facts describe the resume; recommendations (resume_changes, skills_to_improve, likely_questions) are advice.\n"
    "- Be specific and concise: at most 2 items per list, each under 20 words; at most 2 projects; paragraphs at most "
    "2 sentences. Return an empty list when the resume gives nothing grounded for a list.\n"
    "Return only JSON matching the schema."
)

_CONTACT = re.compile(
    r"(\S+@\S+|\+?\d[\d \-()]{7,}\d|https?://\S+|www\.\S+|\b(?:linkedin|github)\.com/\S+)", re.IGNORECASE
)


def _clip(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _scrub(text: str) -> str:
    return _CONTACT.sub("", text or "")


# ----------------------------------------------------------------------------- prompt

@dataclass
class InsightsInput:
    role_name: str
    required: List[str]
    preferred: List[str]
    options: List[str]
    deterministic: Dict[str, Any]
    resume_sections: Dict[str, Any]
    resume_text: str                      # full cleaned text, used only for grounding checks (never logged)
    project_titles: List[str]
    has_work_experience: bool
    known_technologies: Dict[str, str] = field(default_factory=dict)   # alias/name (lower) -> canonical (lower)
    evidenced_skills: Set[str] = field(default_factory=set)            # canonical (lower), from the matcher
    demonstrated_skills: Set[str] = field(default_factory=set)         # best evidence in Projects / Work Experience
    dataset_version: str = ""
    # Grounding-only data (never sent to the model, never logged).
    project_texts: Dict[str, str] = field(default_factory=dict)        # project title -> its full text
    practical_text: str = ""                                            # all project + work-experience text
    missing_skills: Dict[str, str] = field(default_factory=dict)       # missing skill (lower) -> required|preferred
    required_coverage: float = 0.0

    def prompt(self) -> str:
        payload = {
            "target_role": self.role_name,
            "role_requirements": {
                "required": self.required, "preferred": self.preferred,
                "interchangeable_options": self.options,
            },
            "evidence_analysis": self.deterministic,
            "resume_extract": self.resume_sections,
            "has_work_experience_section": self.has_work_experience,
        }
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    def key(self, model: str) -> str:
        basis = "|".join([PROMPT_VERSION, model, self.dataset_version, self.prompt()])
        return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:32]


TECH_CATEGORIES = {"language", "framework", "library", "database", "tool", "platform"}
# Aliases that are ordinary English words or too short to police reliably.
_GENERIC_ALIASES = {"go", "r", "c", "ts", "js", "ml", "ai", "dl", "api", "apis", "rest", "node", "express", "spring",
                    "oracle", "excel", "mongo", "postgres", "react js", "my sql", "c sharp"}


# Common technologies that are not part of the role catalogue. The grounding check must recognise them too,
# otherwise an invented "expert in Rust" would pass simply because no role lists Rust.
EXTRA_TECHNOLOGIES = [
    "Rust", "Kotlin", "Swift", "Scala", "Ruby", "Ruby on Rails", "PHP", "Laravel", "Elixir", "Haskell", "Perl",
    "Dart", "Flutter", "React Native", "Svelte", "Vue.js", "jQuery", "Bootstrap", "Firebase", "GraphQL", "gRPC",
    "Kafka", "RabbitMQ", "Elasticsearch", "Cassandra", "DynamoDB", "SQLite", "MariaDB", "Neo4j", "AWS", "Azure",
    "GCP", "Google Cloud", "AWS Lambda", "Heroku", "Vercel", "Netlify", "Spark", "Hadoop", "Airflow", "dbt",
    "Kubernetes", "Helm", "OpenShift", "Nginx", "Apache", "Linux", "Unity", "Unreal Engine", "Solidity",
    "Blockchain", "MATLAB", "Fortran", "COBOL", "Objective-C", "Xamarin", "Electron", "Deno", "Bun", "NestJS",
    "Flask", "Streamlit", "OpenCV", "Keras", "LangGraph", "LlamaIndex", "Ollama", "Selenium", "Playwright",
    "Postman", "Jira", "Figma", "Tailwind",
]


def technology_vocabulary(skills: Iterable[Dict[str, Any]]) -> Dict[str, str]:
    """alias -> canonical for technology skills (languages, frameworks, databases, tools, platforms)."""
    vocab: Dict[str, str] = {name.lower(): name.lower() for name in EXTRA_TECHNOLOGIES}
    for s in skills:
        if s.get("category") not in TECH_CATEGORIES:
            continue
        canon = s["name"].lower()
        for term in [s["name"], *(s.get("aliases") or [])]:
            term = (term or "").lower().strip()
            if len(term) >= 3 and term not in _GENERIC_ALIASES:
                vocab[term] = canon
    return vocab


def build_input(match_result, profile, scoring: Dict[str, Any], dataset_version: str = "",
                known_technologies: Optional[Dict[str, str]] = None) -> InsightsInput:
    """Assemble the compact prompt input from the deterministic pipeline objects."""
    role = match_result.role_profile
    reqs = (role.raw_role_data or {}).get("_requirements") or {}
    groups = (role.raw_role_data or {}).get("_alternative_groups") or {}
    in_group = {m for g in groups.values() for m in g.get("members", [])}
    all_role = role.core_skills + role.programming_languages + role.technical_concepts + role.frameworks_tools
    required = [s for s in dict.fromkeys(all_role) if reqs.get(s, "required") == "required" and s not in in_group]
    preferred = [s for s in dict.fromkeys(all_role) if reqs.get(s) == "preferred" and s not in in_group]
    options = [f"any {g.get('min', 1)} of: {', '.join(g.get('members', []))}" for g in groups.values() if g.get("members")]

    def area(m) -> Dict[str, Any]:
        cls = getattr(m, "evidence_class", None) or m.evidence_type
        return {"skill": m.topic, "class": cls, "section": m.section,
                "practical": bool(getattr(m, "counts_as_practical", m.section in ("Projects", "Work Experience"))),
                "phrase": _clip(m.matched_phrase or "", 40)}

    # The resume text is sent once (resume_extract); evidence items carry only the matched phrase, not the quote.
    deterministic = {
        "required_coverage_pct": scoring.get("required_coverage"),
        "practical_evidence_pct": scoring.get("practical_evidence"),
        "evidenced": [area(m) for m in match_result.matched_areas][:25],
        "partial_only": [area(m) for m in match_result.partial_matches][:12],
        "missing_required": [s for s in match_result.missing_areas if reqs.get(s, "required") == "required"][:20],
        "missing_preferred": [s for s in match_result.missing_areas if reqs.get(s) == "preferred"][:12],
    }

    parsed = getattr(profile, "parsed_resume", None)
    sections: Dict[str, Any] = {}
    titles: List[str] = []
    project_texts: Dict[str, str] = {}
    practical: List[str] = []
    if parsed:
        for name, sec in parsed.sections.items():
            if name in ("projects", "experience"):
                items = []
                for it in sec.items[:5]:
                    body = " ".join(it.bullet_points) if it.bullet_points else it.description
                    items.append({"title": _clip(_scrub(it.title), 100), "text": _clip(_scrub(body), 450)})
                    if name == "projects":
                        titles.append(_scrub(it.title).strip())
                        project_texts[_scrub(it.title).strip()] = f"{it.title} {body}"
                for it in sec.items:
                    practical.append(f"{it.title or ''} {' '.join(it.bullet_points) if it.bullet_points else it.description or ''}")
                sections[name] = items
            elif name in ("skills", "summary", "education", "certifications", "achievements", "activities"):
                limit = {"summary": 450, "skills": 350}.get(name, 220)
                sections[name] = _clip(_scrub(sec.raw_text), limit)
    if not sections:
        sections["text"] = _clip(_scrub(getattr(profile, "raw_text", "") or ""), 2500)

    return InsightsInput(
        role_name=role.role_name, required=required, preferred=preferred, options=options,
        deterministic=deterministic, resume_sections=sections,
        resume_text=(getattr(profile, "raw_text", "") or ""),
        project_titles=[t for t in titles if t],
        has_work_experience=bool(scoring.get("has_work_experience")),
        known_technologies=dict(known_technologies or {}),
        evidenced_skills={m.topic.lower() for m in list(match_result.matched_areas) + list(match_result.partial_matches)},
        demonstrated_skills={m.topic.lower() for m in match_result.matched_areas
                             if m.section in ("Projects", "Work Experience")},
        dataset_version=dataset_version,
        project_texts=project_texts,
        practical_text=" ".join(practical),
        missing_skills={**{s.lower(): "preferred" for s in deterministic["missing_preferred"]},
                        **{s.lower(): "required" for s in deterministic["missing_required"]}},
        required_coverage=float(scoring.get("required_coverage") or 0.0),
    )


# ----------------------------------------------------------------------------- grounding

def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9+#./ ]+", " ", (text or "").lower()).split())


def _has(term: str, norm_text: str) -> bool:
    t = _norm(term)
    return bool(t) and re.search(rf"(?<![a-z0-9]){re.escape(t)}(?:s|es)?(?![a-z0-9])", norm_text) is not None


# Numbers in a statement (years, %, counts, latency) must appear in the resume exactly as written.
# Each number is compared together with its unit: "40 ms" is not supported by "40%", "2 years" not by "6 years".
_NUMBER = re.compile(
    r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*(\+|%|x\b|k\b|ms\b|m\b|s\b|years?\b|yrs?\b|months?\b)?(\+)?", re.I)
_UNIT_ALIASES = {"year": "years", "yr": "years", "yrs": "years", "month": "months"}
# A sentence about a missing skill is allowed only as a statement of absence ...
_ABSENCE = re.compile(
    r"\b(no|not|missing|lacks?|lacking|without|absent|insufficient|unclear|unproven|gap|gaps|doesn't|does not|"
    r"never|nice[- ]to[- ]have|only listed|listed only)\b",
    re.I,
)
# ... or as advice that starts with an instruction ("Add ...", "Show Git usage ..."). Bare verbs elsewhere are claims:
# "Projects show solid Authentication work" must not pass.
_ADVICE_START = re.compile(
    r"^\s*(?:add|adding|show|include|mention|demonstrate|highlight|describe|document|learn|study|practi[cs]e|"
    r"prepare|consider|strengthen|improve|quantify|gain|get|build|explore|review|recommend(?:ed)?|"
    r"(?:it )?(?:would|could) (?:help|strengthen|improve))\b",
    re.I,
)
_OVERCLAIM = re.compile(
    r"\b(?:(?:strong|extensive|solid|deep|comprehensive)\s+(?:evidence|experience|background|coverage)\s+"
    r"(?:for|in|with|of|across)\s+(?:most|all|every|nearly all)\b|(?:most|all|every)\s+(?:of\s+the\s+)?"
    r"(?:required|key|core|backend|frontend|role|listed)\s+(?:skills|requirements)\b)",
    re.I,
)
_REQUIRED_WORD = re.compile(r"\b(required|must[- ]have|mandatory|essential|core requirement)\b", re.I)


_SCORE_TALK = re.compile(r"(\d+(?:\.\d+)?\s*%|\bmatch score\b|\bcoverage\b|\b\d+\s*/\s*\d+\b)", re.I)
_LABEL_PREFIX = re.compile(r"^\s*[a-z_ ]{3,40}:\s*", re.I)
_QUOTES = "'\"\u201c\u201d\u2018\u2019"


class _Grounder:
    """Technology mentions are resolved to canonical skills. A statement about the candidate may only name
    technologies found in the resume (or evidenced by the matcher); advice may also name role requirements."""

    def __init__(self, inp: InsightsInput) -> None:
        self.inp = inp
        self.resume_norm = f" {_norm(inp.resume_text)} "
        self.vocab = inp.known_technologies
        role = {s.lower() for s in inp.required + inp.preferred}
        for opt in inp.options:
            role |= {x.strip().lower() for x in opt.split(":", 1)[-1].split(",")}
        self.role = role
        self.in_resume = {c for term, c in self.vocab.items() if _has(term, self.resume_norm)} | set(inp.evidenced_skills)
        self.practical_norm = f" {_norm(inp.practical_text)} "
        self.resume_numbers = {(self._num(m.group(1)), self._unit(m)) for m in _NUMBER.finditer(inp.resume_text or "")}
        self.missing = dict(inp.missing_skills)
        self.dropped = 0
        self.reasons: Dict[str, int] = {}

    # -- claim checks ------------------------------------------------------------------------------------
    @staticmethod
    def _num(value: str) -> str:
        value = value.replace(",", "")
        return value.rstrip("0").rstrip(".") if "." in value else value

    @staticmethod
    def _unit(m: "re.Match") -> str:
        unit = (m.group(2) or "").lower()
        if unit == "+" or m.group(3):
            unit = unit if unit != "+" else ""
        return _UNIT_ALIASES.get(unit, unit)

    def _reject(self, why: str) -> bool:
        self.reasons[why] = self.reasons.get(why, 0) + 1
        return False

    def numbers_ok(self, text: str) -> bool:
        """Every number must appear in the resume with the same unit; '5+' needs '5+' in the resume.

        A bare number (no unit) is accepted when the resume has that value with any unit. Numbers 1-3 without a
        unit are list counts ("2 projects") and are not checked; with a unit ("2 years") they are.
        """
        resume = self.inp.resume_text or ""
        values = {v for v, _ in self.resume_numbers}
        for m in _NUMBER.finditer(text or ""):
            value, unit = self._num(m.group(1)), self._unit(m)
            plus = m.group(2) == "+" or bool(m.group(3))
            if value in {"1", "2", "3"} and not unit and not plus:
                continue
            if unit and (value, unit) not in self.resume_numbers:
                return self._reject("unsupported_number")
            if not unit and value not in values:
                return self._reject("unsupported_number")
            if plus and not re.search(rf"(?<![\d.]){re.escape(m.group(1))}\s*\+", resume):
                return self._reject("unsupported_number")
        return True

    def missing_ok(self, text: str) -> bool:
        """A skill the analysis reports missing may only be mentioned as absent or as advice."""
        low = f" {_norm(text)} "
        named = [skill for skill in self.missing if _has(skill, low)]
        if named and not (_ABSENCE.search(text) or _ADVICE_START.search(text)):
            return self._reject("missing_skill_claimed")
        for skill in named:
            # "The resume lists Git ..." when the resume never names Git is an invented fact, however hedged.
            if not _has(skill, self.resume_norm) and re.search(
                    rf"\b(?:lists?|listed|mentions?|mentioned|includes?|included|names?|claims?)\b[^.;]{{0,40}}"
                    rf"{re.escape(skill)}|{re.escape(skill)}[^.;]{{0,25}}\b(?:is|are) (?:listed|mentioned|included)\b",
                    text, re.I):
                return self._reject("missing_skill_said_listed")
        for skill in named:
            if (self.missing[skill] == "preferred" and _REQUIRED_WORD.search(text)
                    and not re.search(r"\bpreferred\b|nice[- ]to[- ]have", text, re.I)):
                return self._reject("preferred_called_required")
        return True

    def demonstrated_ok(self, text: str) -> bool:
        """Technologies presented as strengths must be shown in a project or job, not only listed or stated."""
        hedged = re.search(r"\b(listed|lists|mentions?|states?|summary)\b", text, re.I)
        for tech in self.mentions(text):
            terms = [t for t, c in self.vocab.items() if c == tech]
            if not hedged and not any(_has(t, self.practical_norm) for t in terms):
                return self._reject("not_demonstrated")
        return True

    def overclaim_ok(self, text: str) -> bool:
        if _OVERCLAIM.search(text or "") and self.inp.required_coverage < 75:
            return self._reject("overclaim")
        return True

    def fact_ok(self, text: str) -> bool:
        """A statement about the candidate."""
        if not self.claim_ok(text):
            return self._reject("unknown_technology")
        return self.numbers_ok(text) and self.missing_ok(text) and self.overclaim_ok(text)

    def strength_ok(self, text: str) -> bool:
        return self.fact_ok(text) and self.demonstrated_ok(text)

    def guidance_ok(self, text: str) -> bool:
        """Advice: may name role requirements, but must not invent numbers or call a preferred skill required."""
        if not self.advice_ok(text):
            return self._reject("unknown_technology")
        return self.numbers_ok(text) and self.missing_ok(text) and self.overclaim_ok(text)

    def gap_ok(self, text: str) -> bool:
        """An item of a gap list (missing qualifications, skills to improve): naming a missing skill is the point,
        but it must still not invent technologies or numbers, or call a preferred skill required."""
        if not self.advice_ok(text):
            return self._reject("unknown_technology")
        if not self.numbers_ok(text):
            return False
        low = f" {_norm(text)} "
        for skill, kind in self.missing.items():
            if kind == "preferred" and _has(skill, low) and _REQUIRED_WORD.search(text) and not re.search(
                    r"preferred|nice[- ]to[- ]have", text, re.I):
                return self._reject("preferred_called_required")
        return True

    def project_tech_ok(self, project_title: str, tech: str) -> bool:
        body = f" {_norm(self.inp.project_texts.get(project_title, ''))} "
        canon = self.vocab.get(tech.lower().strip(), tech.lower().strip())
        terms = {tech, canon} | {t for t, c in self.vocab.items() if c == canon}
        return any(_has(t, body) for t in terms)

    def _in_resume(self, term: str) -> bool:
        return _has(term, self.resume_norm) or self.vocab.get(term.lower().strip()) in self.in_resume

    def mentions(self, text: str) -> Set[str]:
        low = f" {_norm(text)} "
        return {c for term, c in self.vocab.items() if _has(term, low)}

    def claim_ok(self, text: str) -> bool:
        return self.mentions(text) <= self.in_resume

    def claimed_ok(self, text: str) -> bool:
        """'Claimed but not demonstrated' must name a skill the resume actually mentions."""
        low = f" {_norm(text)} "
        named = {c for c in self.in_resume if _has(c, low)}
        not_shown = named - self.inp.demonstrated_skills
        return bool(not_shown) and self.claim_ok(text)

    def advice_ok(self, text: str) -> bool:
        return self.mentions(text) <= (self.in_resume | self.role)

    def items(self, values: List[str], check) -> List[str]:
        out = []
        for v in values or []:
            v = _clip(str(v), MAX_ITEM_CHARS)
            if not v or v.lower() in {"n/a", "none", "null"}:
                continue
            if check(v):
                out.append(v)
            else:
                self.dropped += 1
        return out[:MAX_ITEMS]

    def paragraph(self, text: str, check, fallback: str, no_scores: bool = False) -> str:
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if s]
        kept = []
        for s in sentences:
            if no_scores and _SCORE_TALK.search(s):
                continue                       # the app shows scores; the model must not restate them
            if check(s):
                kept.append(s)
            else:
                self.dropped += 1
        return _clip(" ".join(kept), MAX_PARAGRAPH_CHARS) or fallback

    def quoted(self, values: List[str]) -> List[str]:
        out = []
        for v in values or []:
            v = _LABEL_PREFIX.sub("", str(v)).strip().strip(_QUOTES).strip()
            tokens = _norm(v).split()
            if tokens and sum(1 for t in tokens if f" {t} " in self.resume_norm) / len(tokens) >= 0.8:
                out.append(_clip(v, MAX_ITEM_CHARS))
            else:
                self.dropped += 1
        return out[:MAX_ITEMS]

    def project_title(self, name: str) -> Optional[str]:
        want = set(_norm(name).split())
        best, score = None, 0.0
        for title in self.inp.project_titles:
            have = set(_norm(title).split())
            if want and have:
                s = len(want & have) / min(len(want), len(have))
                if s > score:
                    best, score = title, s
        return best if score >= 0.6 else None


class _D:
    """Tolerant attribute view over the model's JSON: missing fields read as empty, lists are truncated by
    the sanitiser. The JSON schema already asks for every field; this only avoids discarding a useful answer
    because one list came back short."""

    def __init__(self, data: Any) -> None:
        self._d = data if isinstance(data, dict) else {}

    def __getattr__(self, key: str) -> Any:
        value = self._d.get(key)
        if isinstance(value, dict):
            return _D(value)
        if isinstance(value, list):
            return [(_D(v) if isinstance(v, dict) else str(v)) for v in value if v is not None]
        if value is None:
            return _D({}) if key in ("role_fit", "improvements", "interview_prep") else ""
        return value if isinstance(value, str) else str(value)


def parse_model_output(data: Any) -> "_D":
    if not isinstance(data, dict) or not str(data.get("overall_assessment") or "").strip():
        raise ValueError("model output has no overall_assessment")
    return _D(data)


def deterministic_summary(inp: InsightsInput) -> str:
    """Short factual summary from the deterministic evidence analysis (no score), used when every sentence of
    the model's overall assessment failed grounding."""
    det = inp.deterministic or {}
    required = {s.lower() for s in inp.required}
    evidenced = [a["skill"] for a in det.get("evidenced") or [] if a.get("skill", "").lower() in required]
    practical = [a["skill"] for a in det.get("evidenced") or []
                 if a.get("skill", "").lower() in required and a.get("practical")]
    missing = list(det.get("missing_required") or [])
    parts = [f"The resume shows evidence for {len(evidenced)} of the {len(evidenced) + len(missing)} required "
             f"skills checked for {inp.role_name}"
             + (f", {len(practical)} of them in projects or work experience." if evidenced else ".")]
    if missing:
        shown = ", ".join(missing[:4]) + (f" and {len(missing) - 4} more" if len(missing) > 4 else "")
        parts.append(f"No evidence was found for {shown}.")
    return " ".join(parts)


def sanitize(raw: Any, inp: InsightsInput) -> Dict[str, Any]:
    if isinstance(raw, BaseModel):
        raw = _D(raw.model_dump())
    g = _Grounder(inp)
    no_exp_note = "No work experience section was found; the evidence comes from projects and skills."
    # Fallbacks must stay true for the actual case: the "no work experience" note only when there is none.
    no_detail_note = "Not enough grounded detail to summarise."
    projects = []
    for p in raw.project_insights[: MAX_PROJECTS + 2]:
        title = g.project_title(p.project)
        if not title:
            g.dropped += 1
            continue
        # A technology is listed for a project only when that project's own text names it.
        techs = [t for t in p.technologies if g.project_tech_ok(title, t)]
        g.dropped += len(p.technologies) - len(techs)
        projects.append({
            "project": title,
            "technical_value": g.paragraph(p.technical_value, g.fact_ok, "Not enough detail in the resume to judge."),
            "technologies": list(dict.fromkeys(techs))[:6],
            "role_relevance": g.paragraph(p.role_relevance, g.guidance_ok, "Relevance unclear from the resume text."),
            "missing_details": g.items(p.missing_details, g.guidance_ok),
        })
        if len(projects) == MAX_PROJECTS:
            break
    relevant_experience = g.paragraph(raw.relevant_experience, g.fact_ok, "Not stated in the resume.")
    if not inp.has_work_experience and re.search(r"\b(years?|employed|worked at|company|employer|full-time)\b",
                                                 relevant_experience, re.I):
        relevant_experience, g.dropped = no_exp_note, g.dropped + 1
    result = {
        "overall_assessment": g.paragraph(raw.overall_assessment, g.guidance_ok, deterministic_summary(inp), no_scores=True),
        "strongest_qualifications": g.items(raw.strongest_qualifications, g.fact_ok),
        "relevant_experience": relevant_experience,
        "technical_strengths": g.items(raw.technical_strengths, g.strength_ok),
        "areas_to_improve": g.items(raw.areas_to_improve, g.gap_ok),
        "role_fit": {
            "summary": g.paragraph(raw.role_fit.summary, g.guidance_ok, "No grounded role-fit summary.", no_scores=True),
            "projects_demonstrate_skills": g.paragraph(raw.role_fit.projects_demonstrate_skills, g.guidance_ok, "Not enough project detail."),
            "experience_vs_expectations": (g.paragraph(raw.role_fit.experience_vs_expectations, g.guidance_ok,
                                                       no_detail_note, no_scores=True)
                                           if inp.has_work_experience else no_exp_note),
            "missing_qualifications": g.items(raw.role_fit.missing_qualifications, g.gap_ok),
            "claimed_but_not_demonstrated": g.items(raw.role_fit.claimed_but_not_demonstrated, g.claimed_ok),
        },
        "project_insights": projects,
        "improvements": {
            "resume_changes": g.items(raw.improvements.resume_changes, g.guidance_ok),
            "vague_bullets": g.quoted(raw.improvements.vague_bullets),
            "missing_metrics": g.items(raw.improvements.missing_metrics, g.guidance_ok),
            "missing_technical_details": g.items(raw.improvements.missing_technical_details, g.guidance_ok),
            "skills_to_improve": g.items(raw.improvements.skills_to_improve, g.gap_ok),
        },
        "interview_prep": {
            "likely_questions": g.items(raw.interview_prep.likely_questions, g.guidance_ok),
            "projects_to_explain": [t for t in (g.project_title(x) for x in raw.interview_prep.projects_to_explain) if t][:MAX_ITEMS],
            "challenge_areas": g.items(raw.interview_prep.challenge_areas, g.guidance_ok),
            "skills_to_deepen": g.items(raw.interview_prep.skills_to_deepen, g.gap_ok),
        },
        "insufficient_evidence": g.items(raw.insufficient_evidence, g.gap_ok),
        "grounding": {"dropped_items": g.dropped,
                      "reasons": dict(g.reasons),
                      "rule": "Removed: technologies absent from the resume and role, numbers not in the resume, "
                              "missing skills described as present, listed-only skills presented as demonstrated, "
                              "broad over-claims, unknown projects and unquoted 'bullets'."},
    }
    return result


def interview_hints(insights: Optional[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Fields the interview/assessment stages read (focus areas, gaps, strengths), taken from grounded insights."""
    if not insights:
        return {}
    prep = insights.get("interview_prep") or {}
    imp = insights.get("improvements") or {}
    fit = insights.get("role_fit") or {}
    return {
        "interview_focus_areas": list(dict.fromkeys((prep.get("challenge_areas") or []) + (prep.get("skills_to_deepen") or []))),
        "skill_gaps": list(dict.fromkeys((fit.get("missing_qualifications") or []) + (imp.get("skills_to_improve") or []))),
        "transferable_skills": [],
        "strong_matches": insights.get("technical_strengths") or [],
    }


# ----------------------------------------------------------------------------- jobs

class InsightsUnavailable(Exception):
    """Ollama could not produce usable insights (unreachable, timeout, invalid output)."""


@dataclass
class _Job:
    id: str
    inp: InsightsInput
    status: str = "pending"              # pending | running | ready | failed
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    model: Optional[str] = None
    created: float = field(default_factory=time.time)
    started: Optional[float] = None
    finished: Optional[float] = None
    attempts: int = 0
    stats: Dict[str, Any] = field(default_factory=dict)

    def public(self, queue_position: Optional[int] = None) -> Dict[str, Any]:
        out = {"job_id": self.id, "status": self.status, "model": self.model, "error": self.error,
               "attempts": self.attempts, "generated": "ai", "prompt_version": PROMPT_VERSION}
        if self.started and self.finished:
            out["duration_seconds"] = round(self.finished - self.started, 1)
        if self.status == "pending" and queue_position is not None:
            out["queue_position"] = queue_position
        if self.result is not None:
            out["insights"] = copy.deepcopy(self.result)
        out.update({k: v for k, v in self.stats.items() if k in ("prompt_tokens", "completion_tokens")})
        return out


class InsightsService:
    """One worker, deduplicated jobs, bounded in-memory cache."""

    MAX_JOBS = 64

    def __init__(self) -> None:
        self._jobs: Dict[str, _Job] = {}
        self._lock = threading.Lock()
        self._queue: List[str] = []

    # -- public API ----------------------------------------------------------
    def submit(self, inp: InsightsInput) -> _Job:
        from ai_engine.providers.ollama_client import get_ollama_client

        key = inp.key(get_ollama_client().config.chat_model)
        with self._lock:
            self._evict()
            job = self._jobs.get(key)
            if job and job.status in ("pending", "running", "ready", "failed"):
                return job                       # dedupe: same resume + role + data + model
            job = _Job(id=key, inp=inp)
            self._jobs[key] = job
            self._queue.append(key)
        ai_queue.submit(self._run, key)
        return job

    def peek(self, inp: InsightsInput) -> Optional[_Job]:
        """The existing job for this input, if any. Never queues a new generation."""
        from ai_engine.providers.ollama_client import get_ollama_client

        with self._lock:
            return self._jobs.get(inp.key(get_ollama_client().config.chat_model))

    def retry(self, job_id: str) -> Optional[_Job]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            if job.status != "failed":
                return job                       # never duplicate a running or finished job
            job.status, job.error, job.result = "pending", None, None
            self._queue.append(job_id)
        ai_queue.submit(self._run, job_id)
        return job

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            pos = self._queue.index(job_id) + 1 if job_id in self._queue else None
            return job.public(pos)

    def run_sync(self, inp: InsightsInput) -> _Job:
        job = self.submit(inp)
        deadline = time.time() + _timeout() * 2 + 30
        while time.time() < deadline:
            with self._lock:
                if job.status in ("ready", "failed"):
                    return job
            time.sleep(0.05)
        return job

    def clear(self) -> None:
        with self._lock:
            self._jobs.clear()
            self._queue.clear()

    # -- worker --------------------------------------------------------------
    def _run(self, key: str) -> None:
        with self._lock:
            job = self._jobs.get(key)
            if not job or job.status != "pending":
                return
            if key in self._queue:
                self._queue.remove(key)
            job.status, job.started, job.attempts = "running", time.time(), job.attempts + 1
        try:
            result, model, stats = self._generate(job.inp)
            with self._lock:
                job.result, job.model, job.stats, job.status = result, model, stats, "ready"
        except Exception as exc:  # noqa: BLE001 - reported to the client as a failed job
            with self._lock:
                job.status, job.error = "failed", _public_error(exc)
            logger.warning("Resume AI insights failed: %s", type(exc).__name__)
        finally:
            with self._lock:
                job.finished = time.time()

    def _generate(self, inp: InsightsInput) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        from ai_engine.providers.ollama_client import (
            AIResponseError, OllamaModelError, OllamaTimeoutError, OllamaUnavailableError, extract_json,
            get_ollama_client,
        )

        client = get_ollama_client()
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": inp.prompt()}]
        models = [client.config.chat_model]
        if client.config.fallback_chat_model and client.config.fallback_chat_model not in models:
            models.append(client.config.fallback_chat_model)
        last: Optional[Exception] = None
        for model in models:
            try:
                res = client.chat(messages, model=model, json_schema=INSIGHTS_JSON_SCHEMA, temperature=0.1,
                                  timeout=_timeout(), use_fallback_model=False, max_tokens=_max_tokens())
                raw = parse_model_output(extract_json(res.content))
                stats = {"prompt_tokens": res.prompt_tokens, "completion_tokens": res.completion_tokens}
                logger.info("Resume AI insights generated by %s in %.1fs (prompt=%s, output=%s tokens)",
                            model, res.duration_seconds, res.prompt_tokens, res.completion_tokens)
                return sanitize(raw, inp), model, stats
            except OllamaUnavailableError:
                raise                              # nothing to fall back to: the server is not reachable
            except (OllamaTimeoutError, OllamaModelError, AIResponseError, ValidationError, ValueError) as exc:
                last = exc
                logger.warning("Resume AI insights: model %s failed (%s)%s", model, type(exc).__name__,
                               "; trying fallback model" if model != models[-1] else "")
        raise InsightsUnavailable(str(last) if last else "no model produced valid insights")

    def _evict(self) -> None:
        now = time.time()
        for key in [k for k, j in self._jobs.items()
                    if j.status in ("ready", "failed") and j.finished and now - j.finished > _cache_ttl()]:
            self._jobs.pop(key, None)
        while len(self._jobs) >= self.MAX_JOBS:
            done = [k for k, j in self._jobs.items() if j.status in ("ready", "failed")]
            if not done:
                break
            self._jobs.pop(min(done, key=lambda k: self._jobs[k].finished or 0), None)


def _public_error(exc: Exception) -> str:
    name = type(exc).__name__
    if name == "OllamaUnavailableError":
        return "The local AI service (Ollama) is not reachable. Start Ollama and retry."
    if name in ("OllamaTimeoutError",):
        return "The local model took too long to respond. Retry, or set RESUME_AI_TIMEOUT_SECONDS higher."
    if name == "InsightsUnavailable" and "timed out" in str(exc).lower():
        return "Both local models timed out. Retry when the GPU is idle."
    if name in ("InsightsUnavailable", "AIResponseError", "ValidationError"):
        return "The local model did not return usable structured insights. Retry to generate them again."
    if name == "OllamaModelError":
        return "The configured local model could not be loaded (memory or missing model)."
    return "AI insights could not be generated."


_service: Optional[InsightsService] = None
_service_lock = threading.Lock()


def get_insights_service() -> InsightsService:
    global _service
    with _service_lock:
        if _service is None:
            _service = InsightsService()
        return _service
