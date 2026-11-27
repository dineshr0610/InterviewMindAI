"""Regression tests for adaptive strategy selection (endless-loop and misconception fixes)."""

from __future__ import annotations

from ai_engine.services.question_controller import MAX_FOLLOW_UP_DEPTH, choose_next_strategy
from app.domain.adaptive import adapt_after_answer
from app.domain.roles import resolve_role


def _state(depth: int = 0, **extra):
    base = {
        "current_topic": "PostgreSQL",
        "current_difficulty": "Medium",
        "follow_up_depth": depth,
        "topics_covered": ["PostgreSQL"],
        "topic_inventory": {"technologies": ["PostgreSQL", "Node.js", "Docker"]},
    }
    base.update(extra)
    return base


def _adapt(state, score=3, missing=None, misconceptions=None):
    return adapt_after_answer(
        state=state, role=resolve_role("Backend Developer"), technical_score=score,
        current_topic=state["current_topic"], current_difficulty=state["current_difficulty"],
        concept="MVCC", missing_points=missing or [], strengths=[], weaknesses=[],
        misconceptions=misconceptions,
    )


def test_depth_cap_wins_over_misconception():
    assert choose_next_strategy(2, MAX_FOLLOW_UP_DEPTH, has_misconception=True) == "topic_transition"
    assert choose_next_strategy(2, 0, has_misconception=True) == "misconception_diagnostic"


def test_missing_points_alone_do_not_trigger_misconception_diagnostic():
    state = _adapt(_state(), score=5, missing=["Did not mention vacuum"])
    assert state["next_strategy"] != "misconception_diagnostic"
    assert state["misconceptions"] == []
    assert "Did not mention vacuum" in state["missing_concepts"]


def test_real_misconception_is_diagnosed_once_only():
    wrong = ["MVCC locks every row on read"]
    first = _adapt(_state(), misconceptions=wrong)
    assert first["next_strategy"] == "misconception_diagnostic"
    assert first["misconceptions_diagnosed"] == wrong

    # The same misconception reported again must not cause a second diagnostic turn.
    second = _adapt({**first, "follow_up_depth": 0}, misconceptions=wrong)
    assert second["next_strategy"] != "misconception_diagnostic"


def test_interview_never_stalls_on_one_topic():
    """Simulate a candidate who always answers weakly with a fresh misconception."""
    state = _state()
    topics = []
    for turn in range(8):
        state = _adapt(state, score=2, missing=["gap"], misconceptions=[f"wrong claim {turn}"])
        topics.append(state["current_topic"])
        assert state["follow_up_depth"] <= MAX_FOLLOW_UP_DEPTH
    assert len(set(topics)) > 1, f"stuck on {topics}"


def test_legacy_graph_node_transitions_after_depth_cap():
    from ai_engine.graphs.interview_nodes import update_interview_state

    state = {
        "question": "q", "answer": "a", "score": 3, "history": [], "question_number": 0,
        "max_questions": 10, "difficulty": "Medium", "follow_up_depth": MAX_FOLLOW_UP_DEPTH,
        "misconceptions": ["still wrong"],
    }
    state = update_interview_state(state)
    assert state["next_strategy"] == "topic_transition"
    assert state["misconceptions"] == []
