"""Stage 4: per-stage scores and a personalised, evidence-linked training plan.

Everything here is deterministic and derived from measured results. A stage
that was not completed is reported as ``measured: False`` with a null score
and is excluded from the overall score (never filled with a placeholder).
Resources come from the canonical catalogue (training_topics / training_resources).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional


# Relative weights of measured stages in the overall score (re-normalised over measured stages).
STAGE_WEIGHTS = {
    "resume_strength": 0.10,
    "role_match": 0.10,
    "technical_knowledge": 0.30,
    "problem_solving": 0.15,
    "communication": 0.10,
    "coding": 0.25,
}


def load_topics() -> List[Dict[str, Any]]:
    """Training topics/resources from the canonical catalogue."""
    from app.data.catalog import get_catalog

    return get_catalog().training_topics


def match_topic(text: str) -> Optional[Dict[str, Any]]:
    """Map a gap/topic to a resource topic.

    A canonical skill name is resolved through the database relationship ``training_topic_skills`` first;
    free text falls back to topic-alias matching (longest alias wins).
    """
    from app.data.catalog import get_catalog

    linked = get_catalog().topics_for_skill(text)
    if linked:
        return linked[0]
    lowered = f" {(text or '').lower()} "
    best, best_len = None, 0
    for topic in load_topics():
        for alias in topic["aliases"]:
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", lowered) and len(alias) > best_len:
                best, best_len = topic, len(alias)
    return best


def _stage(score_100: Optional[float], source: str, detail: str) -> Dict[str, Any]:
    if score_100 is None:
        return {"score": None, "measured": False, "source": source, "detail": detail}
    return {"score": round(max(0.0, min(100.0, float(score_100))), 1), "measured": True, "source": source, "detail": detail}


def _avg(values: List[float]) -> Optional[float]:
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 2) if values else None


def build_stage_scores(
    *,
    resume_match: Dict[str, Any],
    messages: List[Dict[str, Any]],
    technical_performance: Optional[float],
    communication_performance: Optional[float],
    coding: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    module1 = resume_match.get("module1_output") or {}
    resume_strength = resume_match.get("resume_strength")
    role_match = module1.get("role_match_score", resume_match.get("match_score"))

    answered = [m for m in messages if m.get("answer")]
    llm_reasoning = [m.get("reasoning") for m in answered if m.get("evaluation_source") == "llm" and m.get("reasoning") is not None]
    coding_score = (coding or {}).get("coding_score")
    coding_complexity = (coding or {}).get("complexity_score")
    problem_solving_parts = []
    if llm_reasoning:
        problem_solving_parts.append(_avg(llm_reasoning) * 10)
    if coding_complexity is not None and (coding or {}).get("passed"):
        problem_solving_parts.append(float(coding_complexity) * 10)

    heuristic_count = sum(1 for m in answered if m.get("evaluation_source") == "heuristic_fallback")
    tech_detail = f"{len(answered)} answers evaluated"
    if heuristic_count:
        tech_detail += f" ({heuristic_count} by keyword heuristic because the AI evaluator was unavailable)"

    stages = {
        "resume_strength": _stage(resume_strength, "stage1_deterministic", "Skills/projects/experience overlap with the role"),
        "role_match": _stage(role_match, "stage1_deterministic", "Deterministic role match score"),
        "technical_knowledge": _stage(technical_performance * 10 if technical_performance is not None else None,
                                      "stage2_evaluation", tech_detail),
        "problem_solving": _stage(_avg(problem_solving_parts), "stage2_reasoning+stage3_complexity",
                                  "Reasoning sub-scores of AI-evaluated answers and coding complexity"),
        "communication": _stage(communication_performance * 10 if communication_performance is not None else None,
                                "stage2_communication_analysis", "Clarity, structure and fluency indicators"),
        "coding": _stage(coding_score * 10 if isinstance(coding_score, (int, float)) else None, "stage3_sandbox",
                         (f"{coding.get('passed')}/{coding.get('total')} tests passed" if coding else "Coding test not taken")),
    }
    measured = {k: v["score"] for k, v in stages.items() if v["measured"]}
    weight_total = sum(STAGE_WEIGHTS[k] for k in measured)
    overall = round(sum(STAGE_WEIGHTS[k] * s for k, s in measured.items()) / weight_total, 1) if weight_total else None
    return {
        "stages": stages,
        "overall_score": overall,
        "overall_basis": sorted(measured),
        "weights": STAGE_WEIGHTS,
        "complete": len(measured) == len(STAGE_WEIGHTS),
    }


def build_training_plan(
    *,
    stage_scores: Dict[str, Any],
    skill_gaps: Dict[str, Any],
    weak_topics: List[Dict[str, Any]],
    misconceptions: List[str],
    coding: Optional[Dict[str, Any]],
    weeks: int = 4,
) -> Dict[str, Any]:
    """Prioritised focus areas, each linked to the evidence that produced it, spread over ``weeks``."""
    candidates: List[Dict[str, Any]] = []

    def add(label: str, reason: str, priority: int) -> None:
        if not label:
            return
        key = label.strip().lower()
        if any(c["key"] == key for c in candidates):
            return
        topic = match_topic(label)
        candidates.append({
            "key": key,
            "focus": label.strip(),
            "reason": reason,
            "priority": priority,
            "topic_id": topic["id"] if topic else None,
            "resources": (topic or {}).get("resources", []),
            "practice": (topic or {}).get("practice", []) or [f"Write and explain a small example that uses {label.strip()}."],
        })

    for item in sorted(weak_topics, key=lambda w: w.get("score", 10)):
        add(item["topic"], f"Scored {item['score']}/10 in the technical interview", 1)
    for m in misconceptions[:4]:
        topic = match_topic(m)
        add(topic["id"].replace("_", " ") if topic else m[:80], f"Misconception detected: {m[:160]}", 1)
    if coding and coding.get("total"):
        if coding.get("passed", 0) < coding.get("total", 0):
            add(coding.get("coding_topic") or "algorithms",
                f"Coding test: {coding.get('passed')}/{coding.get('total')} tests passed", 1)
        elif coding.get("complexity_score", 10) < 10:
            add("algorithms and complexity", "Coding solution was correct but less efficient than the reference", 2)
    for skill in (skill_gaps.get("missing_skills") or [])[:6]:
        add(skill, "Required for the selected role but not evidenced on the resume", 2)
    for concept in (skill_gaps.get("weak_concepts") or [])[:4]:
        add(concept, "Concept the evaluator reported as missing or weak", 3)
    comm = (stage_scores.get("stages") or {}).get("communication", {})
    if comm.get("measured") and comm.get("score") is not None and comm["score"] < 60:
        add("communication", f"Communication indicator {comm['score']}/100", 2)

    candidates.sort(key=lambda c: c["priority"])
    focus = candidates[:8]
    schedule = []
    if focus:
        per_week = max(1, -(-len(focus) // weeks))  # ceil
        for week in range(weeks):
            chunk = focus[week * per_week:(week + 1) * per_week]
            if chunk:
                schedule.append({"week": week + 1, "focus_areas": [c["focus"] for c in chunk]})
        schedule.append({
            "week": len(schedule) + 1,
            "focus_areas": ["Retake a mock interview and coding test to measure progress"],
        })
    for c in focus:
        c.pop("key", None)
    return {
        "focus_areas": focus,
        "schedule": schedule,
        "basis": "Derived from measured interview, coding and resume results; resources are suggestions.",
        "has_gaps": bool(focus),
    }
