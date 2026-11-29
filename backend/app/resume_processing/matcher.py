"""Selected-role matching engine for Module 1.

Performs multi-level matching (exact, semantic, evidence-based) against ONLY
the user-selected role profile dynamically loaded from technical_roles.json.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from app.resume_processing.config import get_role_by_identifier, load_scoring_config
from app.resume_processing.extractor import ExtractedCandidateProfile, ExtractedEvidence
from app.resume_processing.normalizer import get_normalizer
from app.resume_processing.evidence import (
    PRACTICAL_SECTION_KEYS, EvidenceHit, best_explicit_hit, best_indirect_hit, phrase_pattern, skill_variants,
)


def evidence_class(hit: EvidenceHit) -> str:
    """direct | equivalent | partial | listed_only, from the evidence kind and where it was found."""
    if hit.evidence_type == "implied":
        return "partial"
    if hit.section == "skills":
        return "listed_only"
    return "direct" if hit.evidence_type == "explicit" else "equivalent"


def match_confidence(hit: EvidenceHit, skill: str) -> float:
    """Certainty that the phrase refers to the skill, independent of section or proficiency.

    exact name 1.0 · registered alias/spelling 0.95 · equivalent mapping = its reviewed strength · implied = its
    (lower) strength. Section does not change it: "Go" in a skills list is certainly Go, it is just not shown in use.
    """
    if hit.evidence_type == "explicit":
        return 1.0 if hit.phrase.strip().lower() == skill.strip().lower() else 0.95
    factor = {"projects": 1.0, "experience": 1.0, "skills": 0.85}.get(hit.section, 0.9)
    return round(min(1.0, hit.confidence / factor), 2)


def evidence_strength(section: str) -> str:
    if section in PRACTICAL_SECTION_KEYS:
        return "demonstrated"
    if section in ("summary", "achievements"):
        return "stated"
    if section == "skills":
        return "listed"
    return "other"
from app.resume_processing.schemas import MatchedArea

logger = logging.getLogger("interviewmind.resume_processing.matcher")


@dataclass
class RoleSkillCategory:
    category_name: str
    skills: List[str]


@dataclass
class RoleProfile:
    role_id: str
    role_name: str
    core_skills: List[str]
    programming_languages: List[str]
    technical_concepts: List[str]
    frameworks_tools: List[str]
    raw_role_data: Dict[str, Any]


@dataclass
class MatchResult:
    selected_role: str
    role_profile: RoleProfile
    matched_areas: List[MatchedArea]
    partial_matches: List[MatchedArea]
    missing_areas: List[str]
    unrelated_skills: List[str]
    category_matches: Dict[str, List[MatchedArea]] = field(default_factory=dict)
    candidate_profile: Optional[ExtractedCandidateProfile] = None


LANGUAGE_ALTERNATIVES_REQUIRED = 2

# Role-definition keys whose entries are interchangeable options (a backend role accepts
# Spring Boot OR Django OR FastAPI ...). Value = how many options a candidate is expected to show.
ALTERNATIVE_GROUPS = {
    "programming_languages": LANGUAGE_ALTERNATIVES_REQUIRED,
    "frameworks": 2,
    "databases": 2,
    "cloud_platforms": 1,
    "visualization": 2,
}


def alternative_groups(role_profile) -> list:
    """[(items, needed)] for the alternative groups present in this role definition."""
    raw = role_profile.raw_role_data or {}
    if isinstance(raw.get("_alternative_groups"), dict):
        # Canonical catalogue definition (includes per-role must-have overrides).
        return [(list(g["members"]), min(int(g["min"]), len(g["members"])))
                for g in raw["_alternative_groups"].values() if g.get("members")]
    groups = []
    for key, needed in ALTERNATIVE_GROUPS.items():
        items = raw.get(key)
        if isinstance(items, list) and items:
            groups.append(([str(i) for i in items], min(needed, len(items))))
    return groups


class RoleMatcher:
    """Matches a candidate profile strictly against one selected technical role."""

    def __init__(self) -> None:
        self.normalizer = get_normalizer()
        self.scoring_config = load_scoring_config()

    def build_role_profile(self, role_dict: Dict[str, Any]) -> RoleProfile:
        """Parse role definition JSON dynamically into structured categories."""
        role_id = role_dict.get("role_id", "custom_role")
        role_name = role_dict.get("role_name", "Technical Role")

        core = list(role_dict.get("core_skills", []))
        languages = list(role_dict.get("programming_languages", []))

        # Identify concepts from various domain keys in technical_roles.json
        concept_keys = [
            "concepts",
            "core_concepts",
            "machine_learning",
            "deep_learning",
            "statistics",
            "specializations",
            "security",
            "cloud_platforms",
            "core_services",
            "networking",
            "software_engineering",
            "advanced",
        ]
        concepts: List[str] = []
        for key in concept_keys:
            if key in role_dict and isinstance(role_dict[key], list):
                concepts.extend(role_dict[key])

        # Identify frameworks, libraries, databases, and tools
        tools_keys = [
            "frameworks",
            "libraries",
            "databases",
            "tools",
            "mlops",
            "containers",
            "infrastructure",
            "visualization",
            "testing",
            "devops",
            "development",
            "cloud_security",
        ]
        tools: List[str] = []
        for key in tools_keys:
            if key in role_dict and isinstance(role_dict[key], list):
                tools.extend(role_dict[key])

        return RoleProfile(
            role_id=role_id,
            role_name=role_name,
            core_skills=self._dedup(core),
            programming_languages=self._dedup(languages),
            technical_concepts=self._dedup(concepts),
            frameworks_tools=self._dedup(tools),
            raw_role_data=role_dict,
        )

    def match(
        self,
        candidate: ExtractedCandidateProfile,
        selected_role_identifier: str,
    ) -> MatchResult:
        role_dict = get_role_by_identifier(selected_role_identifier)
        if not role_dict:
            raise ValueError(f"Role '{selected_role_identifier}' not found in technical_roles.json knowledge base.")

        role_profile = self.build_role_profile(role_dict)
        matching_rules = self.scoring_config.get("matching", {})
        semantic_threshold = float(matching_rules.get("semantic_match_threshold", 0.72))
        partial_threshold = float(matching_rules.get("partial_match_threshold", 0.55))

        all_role_skills_map: Dict[str, str] = {}
        for s in role_profile.core_skills:
            all_role_skills_map[s] = "core_skills"
        for s in role_profile.programming_languages:
            all_role_skills_map[s] = "programming_languages"
        for s in role_profile.technical_concepts:
            all_role_skills_map[s] = "technical_concepts"
        for s in role_profile.frameworks_tools:
            all_role_skills_map[s] = "frameworks_tools"

        matched_areas: List[MatchedArea] = []
        partial_matches: List[MatchedArea] = []
        missing_areas: List[str] = []
        matched_role_skills: Set[str] = set()
        category_matches: Dict[str, List[MatchedArea]] = {
            "core_skills": [],
            "programming_languages": [],
            "technical_concepts": [],
            "frameworks_tools": [],
        }

        # Check each role skill
        for role_skill, category in all_role_skills_map.items():
            match = self._match_single_skill(
                role_skill=role_skill,
                category=category,
                candidate=candidate,
                semantic_threshold=semantic_threshold,
                partial_threshold=partial_threshold,
            )

            if match:
                matched_role_skills.add(role_skill)
                if match.confidence >= semantic_threshold:
                    matched_areas.append(match)
                else:
                    partial_matches.append(match)
                # Partial evidence earns proportional (lower) credit instead of zero.
                category_matches[category].append(match)
            else:
                missing_areas.append(role_skill)

        # Alternative groups (languages, frameworks, databases, cloud platforms...): once the
        # candidate evidences enough options, the remaining options are not reported as gaps.
        strong = {m.topic for m in matched_areas}
        for items, needed in alternative_groups(role_profile):
            if sum(1 for i in items if i in strong) >= needed:
                options = set(items)
                missing_areas = [m for m in missing_areas if m not in options]

        # Identify unrelated skills (skills present on resume but outside selected role)
        unrelated_skills: List[str] = []
        normalized_role_skills = {
            self.normalizer.normalize(s).lower() for s in all_role_skills_map.keys()
        }
        evidenced_names = [m.topic for m in matched_areas + partial_matches]
        for cand_skill in candidate.all_skills:
            norm_cand = self.normalizer.normalize(cand_skill).lower()
            if norm_cand in normalized_role_skills:
                continue
            # Umbrella terms already covered by a more specific role skill ("API" -> "REST API").
            terms = self.normalizer._canonical_to_aliases.get(self.normalizer.normalize(cand_skill), {norm_cand})
            if any(_phrase_in(term, name) for term in terms for name in evidenced_names):
                continue
            unrelated_skills.append(cand_skill)

        return MatchResult(
            selected_role=role_profile.role_name,
            role_profile=role_profile,
            matched_areas=matched_areas,
            partial_matches=partial_matches,
            missing_areas=missing_areas,
            unrelated_skills=unrelated_skills,
            category_matches=category_matches,
            candidate_profile=candidate,
        )

    def _match_single_skill(
        self,
        role_skill: str,
        category: str,
        candidate: ExtractedCandidateProfile,
        semantic_threshold: float,
        partial_threshold: float,
    ) -> Optional[MatchedArea]:
        """Classify one role skill as explicit / equivalent / implied evidence (or None = missing).

        Explicit mentions always win. Indirect evidence is used only when the skill is not named,
        and is capped below explicit confidence (implied evidence stays a partial match).
        """
        canonical = self.normalizer.normalize(role_skill)
        aliases = (set(self.normalizer._canonical_to_aliases.get(canonical, set()))
                   | skill_variants(role_skill) | skill_variants(canonical))
        explicit = best_explicit_hit(candidate, role_skill, aliases)
        indirect = best_indirect_hit(candidate, role_skill)
        # The strongest evidence wins: "Vue.js" used in a project (equivalent, 0.85) says more about
        # JavaScript than "JavaScript" in a skills list (explicit, 0.75). Ties go to the explicit mention.
        hit = explicit
        if indirect is not None and (explicit is None or indirect.confidence > explicit.confidence):
            hit = indirect
        if hit is None or hit.confidence < partial_threshold:
            return None
        other = indirect if hit is explicit else explicit
        supporting = []
        if other is not None and other.snippet != hit.snippet and other.confidence >= partial_threshold:
            supporting.append({"section": other.section_label, "phrase": other.phrase, "quote": other.snippet[:300],
                               "evidence_type": other.evidence_type})
        return MatchedArea(
            topic=role_skill,
            category=category,
            confidence=hit.confidence,
            section=hit.section_label,
            source=hit.source,
            evidence=hit.snippet[:300],
            evidence_type=hit.evidence_type,
            matched_phrase=hit.phrase,
            reason=hit.reason,
            evidence_class=evidence_class(hit),
            counts_as_practical=hit.section in PRACTICAL_SECTION_KEYS,
            match_confidence=match_confidence(hit, role_skill),
            evidence_strength=evidence_strength(hit.section),
            supporting_evidence=supporting,
        )

    @staticmethod
    def _dedup(items: List[str]) -> List[str]:
        seen = set()
        out = []
        for item in items:
            cleaned = item.strip()
            if cleaned and cleaned.lower() not in seen:
                seen.add(cleaned.lower())
                out.append(cleaned)
        return out


# Global matcher instance
_matcher_instance: Optional[RoleMatcher] = None


def _phrase_in(phrase: str, text: str) -> bool:
    """Whole-word/phrase containment (plural endings allowed)."""
    if not phrase or not text:
        return False
    return phrase_pattern(phrase).search(text) is not None


def get_matcher() -> RoleMatcher:
    global _matcher_instance
    if _matcher_instance is None:
        _matcher_instance = RoleMatcher()
    return _matcher_instance
