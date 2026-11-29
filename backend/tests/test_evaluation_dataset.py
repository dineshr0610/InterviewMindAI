"""Schema checks for the labelled answer-evaluation cases (Dataset E)."""

import json
from pathlib import Path

from app.domain.roles import list_roles

PATH = Path(__file__).resolve().parents[1] / "data" / "sources" / "evaluation" / "answer_evaluation_cases.jsonl"


def test_evaluation_cases_schema():
    rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    role_ids = {r["id"] for r in list_roles()}
    assert len({r["id"] for r in rows}) == len(rows)
    for r in rows:
        assert r["role"] in role_ids
        assert r["label"] in {"excellent", "partial", "misconception", "irrelevant"}
        lo, hi = r["expected_score_range"]
        assert 0 <= lo <= hi <= 10
        assert r["split"] == "test"
        if r["label"] == "misconception":
            assert r["expected_misconception_keywords"]
