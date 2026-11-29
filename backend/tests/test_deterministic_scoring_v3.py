"""Deterministic scoring rules v2 (see app/resume_processing/scorer.py docstring).

role_match = 0.60 required coverage + 0.15 preferred coverage + 0.25 practical evidence
(0.70 / 0.30 when the role has no preferred skills). Practical evidence only counts skills whose
strongest evidence is use in Projects or Work Experience.
"""
import pytest

from app.resume_processing.extractor import ExtractedCandidateProfile
from app.resume_processing.matcher import MatchResult, RoleProfile
from app.resume_processing.schemas import MatchedArea
from app.resume_processing.scorer import DeterministicScorer


def create_mock_role(core=None, lang=None, concepts=None, tools=None, requirements=None, groups=None):
    raw = {}
    if requirements is not None:
        raw["_requirements"] = requirements
    if groups is not None:
        raw["_alternative_groups"] = groups
    return RoleProfile(
        role_id="test_role",
        role_name="Test Role",
        core_skills=core or [],
        programming_languages=lang or [],
        technical_concepts=concepts or [],
        frameworks_tools=tools or [],
        raw_role_data=raw,
    )


def create_mock_candidate(skills=None, projects=None, experience=None):
    return ExtractedCandidateProfile(
        raw_text="Mock resume text",
        projects=projects or [],
        experience=experience or [],
        all_skills=set(skills) if skills else set(),
    )


def create_match_result(role, candidate, matched_areas=None, category_matches=None, partial=None):
    return MatchResult(
        candidate_profile=candidate,
        role_profile=role,
        matched_areas=matched_areas or [],
        partial_matches=partial or [],
        missing_areas=[],
        unrelated_skills=[],
        category_matches=category_matches or {},
        selected_role="test_role",
    )


def m(topic, category="core_skills", confidence=1.0, section="Projects"):
    return MatchedArea(topic=topic, category=category, confidence=confidence, section=section, source="s", evidence="e")


def test_a_all_requirements_strongly_evidenced():
    role = create_mock_role(core=["Python"], concepts=["Agile"], tools=["Git"])
    matches = [m("Python"), m("Agile", "technical_concepts"), m("Git", "frameworks_tools")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert overall == 100.0
    assert breakdown.core_skills == breakdown.technical_concepts == breakdown.frameworks_tools == 100.0
    assert breakdown.project_experience == 100.0
    # Best evidence is in Projects, so none of it is credited as work experience.
    assert breakdown.relevant_experience == 0.0


def test_a2_work_experience_is_credited_separately():
    role = create_mock_role(core=["Python", "SQL"])
    matches = [m("Python", section="Work Experience"), m("SQL", section="Projects")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert overall == 100.0
    assert breakdown.relevant_experience == 50.0
    assert breakdown.project_experience == 50.0


def test_b_half_requirements():
    role = create_mock_role(core=["Python", "Java"], concepts=["Agile", "Scrum"], tools=["Git", "Docker"])
    matches = [m("Python"), m("Agile", "technical_concepts"), m("Git", "frameworks_tools")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert breakdown.core_skills == breakdown.technical_concepts == breakdown.frameworks_tools == 50.0
    assert breakdown.project_experience == 50.0
    assert overall == 50.0


def test_c_10_of_40_requirements_not_100_percent():
    core = [f"Skill{i}" for i in range(10)]
    role = create_mock_role(core=core, concepts=[f"Concept{i}" for i in range(10)], tools=[f"Tool{i}" for i in range(20)])
    matches = [m(c) for c in core]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert breakdown.core_skills == 100.0
    assert breakdown.technical_concepts == 0.0
    assert breakdown.frameworks_tools == 0.0
    assert breakdown.project_experience == 25.0
    assert overall == 25.0


def test_d_listed_only_skills_earn_no_practical_credit():
    role = create_mock_role(core=["Python", "Java", "C++"])
    matches = [m("Python"), m("Java", section="Skills"), m("C++", section="Skills")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert breakdown.core_skills == 100.0
    assert breakdown.project_experience == pytest.approx(33.3, abs=0.1)
    assert overall == pytest.approx(70.0 + 30.0 / 3, abs=0.1)


def test_k_category_zero_requirements():
    role = create_mock_role(core=["Python"], concepts=[], tools=["Git"])
    matches = [m("Python"), m("Git", "frameworks_tools")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert breakdown.technical_concepts == 0.0
    assert breakdown.core_skills == breakdown.frameworks_tools == 100.0
    assert overall == 100.0  # an empty category is not a gap


def test_p_duplicate_evidence_does_not_inflate():
    role = create_mock_role(core=["Python"])
    matches = [m("Python"), m("Python", confidence=0.5, section="Skills"), m("Python", section="Work Experience")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert breakdown.core_skills == 100.0
    assert overall == 100.0


def test_r_partial_evidence():
    role = create_mock_role(core=["Python"])
    matches = [m("Python", confidence=0.5, section="Skills")]
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), matches))
    assert breakdown.core_skills == 50.0
    assert overall == 35.0  # 0.7 * 50, no practical evidence


def test_n_empty_resume():
    role = create_mock_role(core=["Python"])
    overall, breakdown = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate()))
    assert overall == 0.0
    assert breakdown.core_skills == 0.0


def test_o_empty_role():
    role = create_mock_role()
    overall, _ = DeterministicScorer().compute_score(create_match_result(role, create_mock_candidate(), [m("Python")]))
    assert overall == 0.0


def test_preferred_skills_weigh_less_than_required():
    req = {"python": "required", "sql": "required", "docker": "preferred", "git": "preferred"}
    role = create_mock_role(core=["Python", "SQL"], tools=["Docker", "Git"], requirements=req)
    only_required = DeterministicScorer().compute_score(
        create_match_result(role, create_mock_candidate(), [m("Python"), m("SQL")]))[0]
    only_preferred = DeterministicScorer().compute_score(
        create_match_result(role, create_mock_candidate(), [m("Docker", "frameworks_tools"), m("Git", "frameworks_tools")]))[0]
    assert only_required == 85.0      # 60 required + 25 practical, preferred missing
    assert only_preferred == 15.0     # preferred alone cannot make a strong match


def test_alternative_group_counts_once():
    groups = {"frameworks": {"min": 1, "members": ["React", "Angular", "Vue"]}}
    req = {"javascript": "required", "react": "option", "angular": "option", "vue": "option"}
    role = create_mock_role(core=["JavaScript"], tools=["React", "Angular", "Vue"], requirements=req, groups=groups)
    overall, _ = DeterministicScorer().compute_score(
        create_match_result(role, create_mock_candidate(), [m("JavaScript"), m("Vue", "frameworks_tools")]))
    assert overall == 100.0  # one framework satisfies "any 1"; Angular/React are not gaps


def test_details_explain_every_score():
    role = create_mock_role(core=["Python"], requirements={"python": "required"})
    _, _, details = DeterministicScorer().compute(create_match_result(role, create_mock_candidate(), [m("Python")]))
    assert details.required_coverage == 100.0
    assert details.preferred_coverage is None
    assert details.practical_evidence == 100.0
    assert len(details.explanation) >= 5
    assert details.has_work_experience is False
