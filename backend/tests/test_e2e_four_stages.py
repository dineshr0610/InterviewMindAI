"""Mocked end-to-end workflow through the real FastAPI routes and a real (temporary SQLite) database.

Stage 1 upload + analysis -> Stage 2 interview (start, answers, end) -> Stage 3 coding
(problem, sandboxed submission) -> Stage 4 final assessment. Only the LLM is faked
(deterministic structured evaluations); the database, adaptive controller, question
bank, sandbox and assessment code all run for real.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base
from app.core.dependencies import get_db_session
from main import app

from tests.test_resume_documents_and_metrics import BACKEND_CASE, make_pdf  # synthetic resume, no real CVs
REFERENCE = Path(__file__).resolve().parents[1] / "data" / "coding" / "solutions"


class FakeEvalClient:
    """Structured evaluations without a model: score follows answer length; flags a known wrong claim."""

    def __init__(self):
        from ai_engine.providers.ollama_client import OllamaConfig

        self.config = OllamaConfig()
        self.calls = 0

    def chat_structured(self, messages, schema, **kwargs):
        self.calls += 1
        answer = messages[-1]["content"].split("[ANSWER]")[-1]
        wrong = "constant time" in answer
        score = 3 if wrong else (8 if len(answer) > 200 else 6)
        return schema.model_validate({
            "score": score, "technical_correctness": score, "conceptual_understanding": score,
            "completeness": score, "relevance": 8, "explanation_quality": 7,
            "feedback": "Specific feedback for this answer.",
            "strengths": ["Explained the main mechanism"], "weaknesses": ["Missing trade-offs"],
            "correct_points": ["Core idea"], "missing_concepts": ["Index maintenance cost"],
            "misconceptions": ["Claims B-tree lookups are constant time"] if wrong else [],
            "example_answer": "A B-tree keeps keys sorted in balanced pages.",
        })


@pytest.fixture
async def client(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'e2e.db'}")
    from app.models import CodeSubmission, Interview, InterviewMessage  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override():
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = override
    fake = FakeEvalClient()
    monkeypatch.setattr("app.providers.ai_provider.AIEvaluationService.client", property(lambda self: fake))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        c.fake = fake
        yield c
    app.dependency_overrides.pop(get_db_session, None)
    await engine.dispose()


def data(resp):
    assert 200 <= resp.status_code < 300, resp.text
    body = resp.json()
    return body.get("data", body)


async def test_complete_four_stage_journey(client):
    # ---- Stage 1: upload + resume/role analysis --------------------------------
    up = data(await client.post("/api/interview/resume/upload",
                                files={"file": ("synthetic_backend.pdf", make_pdf(BACKEND_CASE["text"].splitlines()), "application/pdf")}))
    resume_text = up["resume_text"]
    assert len(resume_text) > 300

    analysis = data(await client.post("/api/interview/resume/analyze",
                                      json={"resume_text": resume_text, "role": "Backend Developer", "candidate_name": "E2E"}))
    assert 0 <= analysis["role_match_score"] <= 100
    assert analysis["matched_areas"] or analysis["partial_matches"]
    assert "missing_areas" in analysis

    # ---- Stage 2: adaptive technical interview --------------------------------
    start = data(await client.post("/api/interview/start", json={
        "candidate_name": "E2E", "role": "Backend Developer", "topic": "Backend Development",
        "difficulty": "Medium", "resume_text": resume_text,
    }))
    interview_id = start["interview_id"]
    asked = [start["question"]]
    answers = [
        "I would add a composite B-tree index so the planner can seek to the first key and walk leaf pages in "
        "order, then confirm with EXPLAIN ANALYZE. Indexes add write cost, so I would only index selective "
        "columns used in filters and joins, and monitor bloat and vacuum on write-heavy tables.",
        "A B-tree index hashes keys so lookups are constant time for range queries.",
        "Use idempotent PUT and DELETE, validate input with a schema, and return 409 on conflicts.",
    ]
    strategies = []
    for answer in answers:
        res = data(await client.post("/api/interview/answer", json={"interview_id": interview_id, "answer": answer}))
        assert res["technical_evaluation"]["evaluation_source"] == "llm"
        strategies.append(res["assessment_state"]["next_strategy"])
        if res.get("next_question"):
            assert res["next_question"] not in asked, "question repeated"
            asked.append(res["next_question"])
    assert "misconception_diagnostic" in strategies  # the wrong answer triggered a diagnostic follow-up
    assert client.fake.calls == len(answers)

    ended = data(await client.post(f"/api/interview/{interview_id}/end"))
    assert ended["status"] == "completed"

    # ---- Stage 3: coding test (role-specific, sandboxed, hidden tests) ---------
    problem = data(await client.post(f"/api/interview/{interview_id}/coding/problem", json={}))["problem"]
    assert "hidden_tests" not in problem and problem["hidden_test_count"] > 0
    from app.domain.coding import get_coding_problem

    internal = get_coding_problem(problem["id"])
    assert "backend_developer" in internal["roles"]
    solution = internal["reference_solution_code"]
    submitted = data(await client.post(f"/api/interview/{interview_id}/coding/submit",
                                       json={"problem_id": problem["id"], "source_code": solution}))
    result = submitted["result"]
    assert result["passed"] == result["total"] and result["coding_score"] >= 8, (problem["id"], internal.get("language"), internal.get("kind"), {k: result.get(k) for k in ("status", "error", "tests")})

    # ---- Stage 4: final assessment from stored results ------------------------
    final = data(await client.get(f"/api/interview/{interview_id}/assessment"))["final_assessment"]
    stages = final["stage_scores"]["stages"]
    assert stages["technical_knowledge"]["measured"] and stages["coding"]["measured"]
    assert stages["coding"]["score"] == round(result["coding_score"] * 10, 1)
    assert stages["role_match"]["measured"]
    assert final["questions_answered"] == len(answers)
    assert "Claims B-tree lookups are constant time" in final["misconceptions_detected"]
    assert final["evaluation_sources"] == {"llm": len(answers)}
    plan = final["training_plan"]
    assert plan["has_gaps"] and plan["schedule"]
    assert any("Misconception detected" in f["reason"] for f in plan["focus_areas"])


async def test_coding_stage_requires_completed_interview(client):
    start = data(await client.post("/api/interview/start", json={
        "candidate_name": "E2E", "role": "Java Developer", "topic": "Java", "difficulty": "Easy"}))
    resp = await client.post(f"/api/interview/{start['interview_id']}/coding/problem", json={})
    assert resp.status_code >= 400
    await client.post(f"/api/interview/{start['interview_id']}/end")
    problem = data(await client.post(f"/api/interview/{start['interview_id']}/coding/problem", json={}))["problem"]
    from app.domain.coding import get_coding_problem

    assert "java_developer" in get_coding_problem(problem["id"])["roles"]  # previously broken for Java
