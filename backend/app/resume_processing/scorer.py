"""Deterministic, explainable scoring for Stage 1 (scoring rules v2).

Every number is computed from the evidence the matcher found; nothing is estimated or inflated.

Units
-----
A role's skills come from the canonical catalogue (``role_skills``):

* **required** skills each count as one unit;
* **alternative groups** ("any 1 of React / Angular / Vue") count as ``min`` units, credited with the
  candidate's best ``min`` options -- knowing one framework is not penalised for missing the others;
* **preferred** skills are nice-to-have and are scored separately.

Each unit earns the confidence of its best evidence (0 if missing). Confidence already encodes evidence
strength and section: project/work use 0.95, summary 0.82, skills list 0.75, equivalent technology <= 0.85,
implied <= 0.65. Repeated mentions add nothing (only the strongest piece of evidence counts).

Scores (0-100)
--------------
* ``required_coverage``  -- share of required units evidenced, weighted by confidence.
* ``preferred_coverage`` -- the same for preferred skills.
* ``practical_evidence`` -- required units whose best evidence is *use* in Projects or Work Experience
  (a skill that is only listed earns nothing here).
* ``project_experience`` / ``relevant_experience`` (breakdown) -- practical evidence split by section.
  A resume without a work-experience section scores 0 there and is flagged; this is reported, not hidden.
* ``role_match_score`` = 0.60 required + 0.15 preferred + 0.25 practical
  (0.70 / 0.30 when a role has no preferred skills).
* ``resume_completeness`` -- which standard sections the resume has. Not part of the role match.

Category breakdown (core skills / technical concepts / frameworks & tools) uses the same units restricted to
the category, with preferred skills at half weight.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from app.resume_processing.config import load_scoring_config
from app.resume_processing.matcher import MatchResult, alternative_groups
from app.resume_processing.schemas import ScoreBreakdown

logger = logging.getLogger("interviewmind.resume_processing.scorer")

SCORING_VERSION = "2.1"
WEIGHTS = {"required": 0.60, "preferred": 0.15, "practical": 0.25}
PRACTICAL_SECTIONS = {"Projects", "Work Experience"}
COMPLETENESS_SECTIONS = {
    "skills": "Skills",
    "projects": "Projects",
    "experience": "Work experience",
    "education": "Education",
    "summary": "Summary / profile",
}


@dataclass
class ScoreDetails:
    """Explainable sub-scores attached to the Stage 1 output."""
    required_coverage: float
    preferred_coverage: Optional[float]
    practical_evidence: float
    resume_completeness: float
    missing_sections: List[str] = field(default_factory=list)
    has_work_experience: bool = False
    required_units: float = 0.0
    preferred_units: int = 0
    explanation: List[str] = field(default_factory=list)
    scoring_version: str = SCORING_VERSION


def _requirements(match: MatchResult) -> Dict[str, str]:
    raw = match.role_profile.raw_role_data or {}
    req = raw.get("_requirements")
    if isinstance(req, dict) and req:
        return {k.lower(): v for k, v in req.items()}
    # Legacy role definitions (no requirement data): everything not in a group is required.
    grouped = {i.lower() for items, _ in alternative_groups(match.role_profile) for i in items}
    out = {}
    for name in _all_role_skills(match):
        out[name.lower()] = "option" if name.lower() in grouped else "required"
    return out


def _all_role_skills(match: MatchResult) -> List[str]:
    rp = match.role_profile
    seen, out = set(), []
    for s in rp.core_skills + rp.programming_languages + rp.technical_concepts + rp.frameworks_tools:
        if s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def _best_evidence(match: MatchResult) -> Dict[str, Tuple[float, str]]:
    """skill (lower) -> (confidence, section label) of its strongest evidence."""
    best: Dict[str, Tuple[float, str]] = {}
    for m in list(match.matched_areas) + list(match.partial_matches):
        key = m.topic.lower()
        if key not in best or m.confidence > best[key][0]:
            best[key] = (m.confidence, m.section)
    return best


def _units_selection(names: List[str], requirements: Dict[str, str], groups, credit_of):
    """([(skill, credit)] counted, units) over required singles plus alternative-group units among ``names``.

    A group "any N of" counts N units credited with its N best members, so a group counts once however many
    options the resume shows.
    """
    names_l = {n.lower() for n in names}
    units = 0.0
    chosen: List[Tuple[str, float]] = []
    grouped = set()
    for items, needed in groups:
        members = [i.lower() for i in items if i.lower() in names_l]
        if not members:
            continue
        grouped.update(members)
        need = min(needed, len(members))
        units += need
        chosen += sorted(((i, credit_of(i)) for i in members), key=lambda x: x[1], reverse=True)[:need]
    for n in sorted(names_l - grouped):
        if requirements.get(n, "required") == "required":
            units += 1
            chosen.append((n, credit_of(n)))
    return chosen, units


def _units_credit(names: List[str], requirements: Dict[str, str], groups, credit_of) -> Tuple[float, float]:
    """(credit, units) over required singles plus alternative-group units among ``names``."""
    chosen, units = _units_selection(names, requirements, groups, credit_of)
    return sum(c for _, c in chosen), units


class DeterministicScorer:
    """Calculates deterministic numerical scores from match results."""

    def __init__(self) -> None:
        self.config = load_scoring_config()

    def compute_score(self, match_result: MatchResult) -> tuple[float, ScoreBreakdown]:
        score, breakdown, _ = self.compute(match_result)
        return score, breakdown

    def compute(self, match: MatchResult) -> Tuple[float, ScoreBreakdown, ScoreDetails]:
        requirements = _requirements(match)
        groups = alternative_groups(match.role_profile)
        best = _best_evidence(match)
        all_skills = _all_role_skills(match)

        def conf(name: str) -> float:
            return best.get(name.lower(), (0.0, ""))[0]

        def conf_in(sections):
            def f(name: str) -> float:
                c, sec = best.get(name.lower(), (0.0, ""))
                return c if sec in sections else 0.0
            return f

        req_credit, req_units = _units_credit(all_skills, requirements, groups, conf)
        required_cov = req_credit / req_units if req_units else 0.0
        preferred = [s for s in all_skills if requirements.get(s.lower()) == "preferred"]
        preferred_cov = (sum(conf(s) for s in preferred) / len(preferred)) if preferred else None
        practical_units, _ = _units_selection(all_skills, requirements, groups, conf_in(PRACTICAL_SECTIONS))
        prac_credit = sum(c for _, c in practical_units)
        # Split the same counted practical credit by where it was shown, so Projects + Work = Practical evidence.
        proj_credit = sum(c for n, c in practical_units if best.get(n, (0.0, ""))[1] == "Projects")
        work_credit = sum(c for n, c in practical_units if best.get(n, (0.0, ""))[1] == "Work Experience")
        practical = prac_credit / req_units if req_units else 0.0

        if preferred_cov is None:
            overall = 0.70 * required_cov + 0.30 * practical
        else:
            overall = WEIGHTS["required"] * required_cov + WEIGHTS["preferred"] * preferred_cov + WEIGHTS["practical"] * practical
        overall = round(max(0.0, min(100.0, overall * 100.0)), 1)

        rp = match.role_profile
        breakdown = ScoreBreakdown(
            core_skills=self._category(rp.core_skills + rp.programming_languages, requirements, groups, conf),
            technical_concepts=self._category(rp.technical_concepts, requirements, groups, conf),
            frameworks_tools=self._category(rp.frameworks_tools, requirements, groups, conf),
            project_experience=round(100.0 * proj_credit / req_units, 1) if req_units else 0.0,
            relevant_experience=round(100.0 * work_credit / req_units, 1) if req_units else 0.0,
        )
        details = self._details(match, required_cov, preferred_cov, practical, req_units, len(preferred),
                               breakdown.project_experience, breakdown.relevant_experience)
        return overall, breakdown, details

    @staticmethod
    def _category(names: List[str], requirements, groups, conf) -> float:
        if not names:
            return 0.0
        credit, units = _units_credit(names, requirements, groups, conf)
        pref = [n for n in names if requirements.get(n.lower()) == "preferred"]
        credit += 0.5 * sum(conf(n) for n in pref)
        units += 0.5 * len(pref)
        return round(100.0 * credit / units, 1) if units else 0.0

    @staticmethod
    def _details(match: MatchResult, required_cov, preferred_cov, practical, req_units, n_pref,
                 proj_pct: float = 0.0, work_pct: float = 0.0) -> ScoreDetails:
        parsed = getattr(match.candidate_profile, "parsed_resume", None)
        sections = set(parsed.sections) if parsed else set()
        present = [k for k in COMPLETENESS_SECTIONS if k in sections]
        missing = [COMPLETENESS_SECTIONS[k] for k in COMPLETENESS_SECTIONS if k not in sections]
        completeness = round(100.0 * len(present) / len(COMPLETENESS_SECTIONS), 1)
        has_work = "experience" in sections
        explanation = [
            f"Required skills: {required_cov * 100:.0f}% of {req_units:g} required units are evidenced "
            "(alternatives such as 'one framework' count once; each skill earns the confidence of its best evidence).",
            (f"Preferred skills: {preferred_cov * 100:.0f}% of {n_pref} nice-to-have skills are evidenced."
             if preferred_cov is not None else "This role lists no preferred skills."),
            f"Practical evidence: {practical * 100:.0f}% of the required units are shown in use in projects or work "
            "experience; skills that are only listed, stated in the summary or implied by a job title earn nothing here.",
            f"Project experience ({proj_pct:.0f}%) and work experience ({work_pct:.0f}%) split that practical evidence by "
            "where each skill was shown, so together they equal the practical-evidence score.",
            ("Work experience: no work-experience section was found, so experience evidence is 0. "
             "Projects still count as practical evidence." if not has_work else
             "Work experience: a work-experience section was found and used as evidence."),
            f"Resume completeness: {completeness:.0f}% of standard sections present"
            + (f" (missing: {', '.join(missing)})." if missing else "."),
            "Role match = 60% required + 15% preferred + 25% practical evidence. "
            "Scores are not curved: 100 would mean every required skill is shown in project or work use.",
        ]
        return ScoreDetails(
            required_coverage=round(required_cov * 100, 1),
            preferred_coverage=round(preferred_cov * 100, 1) if preferred_cov is not None else None,
            practical_evidence=round(practical * 100, 1),
            resume_completeness=completeness,
            missing_sections=missing,
            has_work_experience=has_work,
            required_units=req_units,
            preferred_units=n_pref,
            explanation=explanation,
        )


# Global scorer instance
_scorer_instance: Optional[DeterministicScorer] = None


def get_scorer() -> DeterministicScorer:
    global _scorer_instance
    if _scorer_instance is None:
        _scorer_instance = DeterministicScorer()
    return _scorer_instance
