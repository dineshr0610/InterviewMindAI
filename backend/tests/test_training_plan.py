"""Stage 4 training plan: every focus area comes from a measured weakness and carries a measurable target."""

from __future__ import annotations

from app.domain.training_plan import build_stage_scores, build_training_plan

CODING_ROUND = {
    "coding_round": {
        "skill_performance": {"Input Validation": {"score": 0.0}, "Hashing": {"score": 29.5}},
        "weak_areas": ["Input Validation", "Hashing"],
        "complexity_understanding": {"assessed": 1, "met_expected": 0, "rate": 0.0},
        "recommended_practice": [
            {"problem_id": "be_status", "title": "Choose the HTTP Status Code", "difficulty": "easy",
             "topics": ["Input Validation"]},
        ],
    },
}


def _plan(**overrides):
    args = {"stage_scores": {"stages": {}}, "skill_gaps": {}, "weak_topics": [], "misconceptions": [], "coding": None}
    args.update(overrides)
    return build_training_plan(**args)


def test_misconception_becomes_a_correction_task_not_a_fake_topic():
    plan = _plan(misconceptions=["Claims B-tree lookups are constant time"])
    area = plan["focus_areas"][0]
    assert "uses Claims" not in " ".join(area["practice"])
    assert any(p.startswith("Explain why this is wrong") for p in area["practice"])
    assert area["target"]


def test_coding_weak_areas_recommend_the_round_s_own_practice_problems_with_targets():
    plan = _plan(coding=CODING_ROUND)
    by_focus = {a["focus"]: a for a in plan["focus_areas"]}
    assert by_focus["Input Validation"]["practice"] == ['Solve "Choose the HTTP Status Code" (easy)']
    assert "70/100" in by_focus["Input Validation"]["target"] and "now 0.0/100" in by_focus["Input Validation"]["target"]
    assert "algorithms and complexity" in by_focus


def test_every_focus_area_has_evidence_and_a_target():
    plan = _plan(weak_topics=[{"topic": "Backend Development", "score": 5.0}], coding=CODING_ROUND,
                 skill_gaps={"missing_skills": ["Microservices"]})
    assert plan["has_gaps"]
    for area in plan["focus_areas"]:
        assert area["reason"] and area["target"], area


def test_unmeasured_stages_are_excluded_not_zero():
    scores = build_stage_scores(resume_match={}, messages=[], technical_performance=6.0,
                                communication_performance=None, coding=None)
    assert scores["stages"]["coding"]["measured"] is False and scores["stages"]["coding"]["score"] is None
    assert scores["overall_score"] == 60.0 and scores["overall_basis"] == ["technical_knowledge"]
    assert scores["complete"] is False


def test_evaluator_gap_phrases_become_concepts():
    plan = _plan(skill_gaps={"weak_concepts": ["Missing trade-offs"]})
    area = plan["focus_areas"][0]
    assert area["focus"] == "trade-offs" and "Missing trade-offs" in area["reason"]
    assert "uses Missing" not in " ".join(area["practice"]) and area["target"]
