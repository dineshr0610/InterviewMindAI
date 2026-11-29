"""Regressions for the QA audit: answer-evaluation fields and scores, long resumes, role validation,
AI-insight fallbacks and skipping, best coding submission. No real model is called."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from resume_cases import CASES  # noqa: E402

from ai_engine.providers import ollama_client as oc  # noqa: E402
from ai_engine.services.evaluation_service import SYSTEM_PROMPT, EvaluationService, TechnicalEvaluation  # noqa: E402
from app.domain.communication import analyze_communication, find_fillers  # noqa: E402
from app.domain.evaluation import normalize_technical_evaluation  # noqa: E402
from app.resume_processing import ai_insights  # noqa: E402
from app.resume_processing.ai_insights import get_insights_service  # noqa: E402
from app.resume_processing.service import get_resume_processing_service  # noqa: E402
from app.services.interview_service import InterviewService  # noqa: E402
from app.utils.resume import MAX_RESUME_TEXT_CHARS, RESUME_PROMPT_CONTEXT_CHARS  # noqa: E402

BACKEND = next(c for c in CASES if c["id"] == "strong_backend")["text"]
CHEF = next(c for c in CASES if c["id"] == "unrelated_chef")["text"]
QUESTION = "How does a B-tree index speed up a range query in PostgreSQL?"
GOOD_ANSWER = ("A B-tree keeps keys sorted in balanced pages. The planner descends from the root to the first key in "
               "O(log n) page reads, then walks the linked leaf pages in order until the upper bound.")


def payload(score: int, **overrides):
    base = {
        "feedback": "Specific feedback about the B-tree answer.",
        "misconceptions": [], "correct_points": ["Keys are kept sorted"], "strengths": ["Explained leaf traversal"],
        "weaknesses": ["Mention index-only scans"], "missing_concepts": ["Index-only scans"],
        "technical_correctness": score, "conceptual_understanding": score, "completeness": score,
        "relevance": score, "explanation_quality": score, "score": score,
        "example_answer": "A B-tree keeps keys sorted, so a range scan seeks the lower bound and walks leaf pages.",
    }
    base.update(overrides)
    return base


# ----------------------------------------------------------------------------- issue 1/2: evaluation


def test_evaluation_schema_requires_lists_and_puts_analysis_before_scores():
    schema = TechnicalEvaluation.model_json_schema()
    props = list(schema["properties"])
    # Ollama only reliably emits "required" properties: before the fix the list fields were optional and the
    # model skipped them, so strengths/weaknesses/correct_points were always empty.
    assert set(schema["required"]) == set(props)
    for field in ("strengths", "weaknesses", "correct_points", "misconceptions", "missing_concepts"):
        assert props.index(field) < props.index("score")
    for field in ("score", "technical_correctness", "completeness"):
        assert schema["properties"][field]["minimum"] == 0 and schema["properties"][field]["maximum"] == 10
    assert "partially correct (3-6)" in SYSTEM_PROMPT


def test_partial_scores_pass_through_unchanged():
    for score in (3, 4, 5, 6):
        raw = EvaluationService.to_public_dict(TechnicalEvaluation.model_validate(payload(score)), model="m")
        assert normalize_technical_evaluation(raw, QUESTION, GOOD_ANSWER)["technical_score"] == score


def test_negative_or_numeric_items_are_not_credited_as_strengths():
    ev = TechnicalEvaluation.model_validate(payload(
        5, strengths=["The candidate did not address the technical question", "0", "Explained sorted keys"],
        correct_points=["Does not mention leaf pages", "Keys are sorted"], weaknesses=["0"]))
    assert ev.strengths == ["Explained sorted keys"]
    assert ev.correct_points == ["Keys are sorted"]
    assert ev.weaknesses == []
    zero = TechnicalEvaluation.model_validate(payload(0, strengths=["Attempted"], correct_points=["Something"]))
    assert zero.strengths == [] and zero.correct_points == []


def test_example_answer_is_never_the_candidates_answer_or_a_verdict():
    nonsense = "banana purple sky dances quickly over moon cheese"
    for example in (nonsense, "The answer is entirely irrelevant and nonsensical."):
        raw = EvaluationService.to_public_dict(TechnicalEvaluation.model_validate(payload(0, example_answer=example)))
        out = normalize_technical_evaluation(raw, QUESTION, nonsense)
        assert out["example_answer"] != example and "banana" not in out["example_answer"]
    good = EvaluationService.to_public_dict(TechnicalEvaluation.model_validate(payload(9)))
    assert normalize_technical_evaluation(good, QUESTION, GOOD_ANSWER)["example_answer"] == payload(9)["example_answer"]


def test_filler_advice_only_when_fillers_are_present():
    clean = ("The maximum number of page reads is logarithmic. The sum of the work is bounded. "
             "Languages like Python and Go both use B-tree indexes through the database.")
    assert find_fillers(clean) == []
    assert not any("filler" in item.lower() for item in analyze_communication(clean, QUESTION)["improvements"])
    filled = "Um, so basically the index is, like, sorted. Uh, the planner walks the leaves."
    assert {"um", "uh", "basically", "like"} <= set(find_fillers(filled))
    assert any("filler" in item.lower() for item in analyze_communication(filled, QUESTION)["improvements"])


class _FakeEval:
    def __init__(self, data):
        self.config = oc.OllamaConfig(chat_model="fake:4b")
        self.data = data

    def chat_structured(self, messages, schema, **kwargs):
        return schema.model_validate(self.data)


@pytest.fixture
async def api(tmp_path, monkeypatch):
    from app.core.database import Base
    from app.core.dependencies import get_db_session
    from app.models import CodeSubmission, Interview, InterviewMessage  # noqa: F401
    from main import app

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'qa.db'}")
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
    monkeypatch.setenv("RESUME_AI_MODE", "off")
    fake = _FakeEval(payload(10, misconceptions=[]))
    monkeypatch.setattr("app.providers.ai_provider.AIEvaluationService.client", property(lambda self: fake))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        c.fake = fake
        yield c
    app.dependency_overrides.pop(get_db_session, None)
    await engine.dispose()


def _data(resp, status=None):
    assert (resp.status_code == status) if status else (200 <= resp.status_code < 300), resp.text
    body = resp.json()
    return body.get("data", body)


async def test_answer_response_carries_strengths_improvements_correct_points_and_misconceptions(api):
    start = _data(await api.post("/api/interview/start", json={"candidate_name": "QA", "role": "Backend Developer"}))
    res = _data(await api.post("/api/interview/answer", json={"interview_id": start["interview_id"], "answer": GOOD_ANSWER}))
    assert res["score"] == 10
    assert res["strengths"] == ["Explained leaf traversal"]
    assert res["improvements"] == ["Mention index-only scans"]
    assert res["correct_points"] == ["Keys are kept sorted"]
    assert res["misconceptions"] == []                        # a list, not null
    assert res["example_answer"] and res["example_answer"] != GOOD_ANSWER
    assert not any("filler" in i.lower() for i in res["communication_evaluation"]["improvements"])


# ----------------------------------------------------------------------------- issue 3: long resumes


async def test_long_resume_accepted_at_start_and_prompt_context_is_bounded(api):
    long_resume = BACKEND + "\n" + ("Built and operated REST APIs with PostgreSQL and Redis caching. " * 400)
    assert len(long_resume) > 16000
    _data(await api.post("/api/interview/resume/analyze", json={"resume_text": long_resume, "role": "Backend Developer"}))
    start = _data(await api.post("/api/interview/start", json={
        "candidate_name": "QA", "role": "Backend Developer", "resume_text": long_resume}), 201)
    assert start["resume_match"]["stage1_source"] == "module1"   # analysed on the full text
    ctx = InterviewService._resume_context(long_resume, {"matched_areas": ["x"]})
    assert len(ctx) == RESUME_PROMPT_CONTEXT_CHARS
    too_long = "x" * (MAX_RESUME_TEXT_CHARS + 1)
    assert (await api.post("/api/interview/resume/analyze", json={"resume_text": too_long, "role": "Backend Developer"})).status_code == 422
    assert (await api.post("/api/interview/start", json={"candidate_name": "QA", "role": "Backend Developer",
                                                          "resume_text": too_long})).status_code == 422


# ----------------------------------------------------------------------------- issue 4: roles


async def test_unknown_role_is_rejected_consistently_when_a_resume_is_scored(api):
    role = "Underwater Basket Weaver"
    analyze = await api.post("/api/interview/resume/analyze", json={"resume_text": BACKEND, "role": role})
    start = await api.post("/api/interview/start", json={"candidate_name": "QA", "role": role, "resume_text": BACKEND})
    assert analyze.status_code == 400 and start.status_code == 422
    assert "not a role in the catalogue" in json.dumps(analyze.json())
    assert "not a role in the catalogue" in json.dumps(start.json())
    # Custom roles stay available for interviews without a resume (UI: "Other - Type your own role").
    custom = _data(await api.post("/api/interview/start", json={"candidate_name": "QA", "role": role}), 201)
    assert custom["role"]["custom"] is True and custom["role"]["name"] == role


async def test_role_aliases_resolve_the_same_in_analyze_and_start(api):
    analyze = _data(await api.post("/api/interview/resume/analyze", json={"resume_text": BACKEND, "role": "Web Developer"}))
    start = _data(await api.post("/api/interview/start", json={
        "candidate_name": "QA", "role": "Web Developer", "resume_text": BACKEND}), 201)
    assert analyze["selected_role"] == "Frontend Developer"
    assert start["role"]["id"] == "frontend_developer" and start["resume_match"]["stage1_source"] == "module1"


# ----------------------------------------------------------------------------- issues 5/6: AI insights


class _FakeInsightsClient:
    def __init__(self, outputs):
        self.config = oc.OllamaConfig()
        self.outputs, self.calls = list(outputs), 0

    def chat(self, messages, *, model=None, **kwargs):
        self.calls += 1
        return oc.ChatResult(content=json.dumps(self.outputs.pop(0)), model=model, duration_seconds=1.0)

    def health(self):
        return {"status": "ok", "models": {}}


@pytest.fixture
def insights_client():
    def install(*outputs):
        client = _FakeInsightsClient(outputs)
        oc.set_ollama_client(client)
        get_insights_service().clear()
        return client
    yield install
    oc.set_ollama_client(None)
    get_insights_service().clear()


def test_fallbacks_are_truthful_when_every_sentence_is_removed(insights_client, monkeypatch):
    ungrounded = {
        "overall_assessment": "Expert in Rust and Haskell. Has 15 years of Elixir.",
        "role_fit": {"summary": "x", "experience_vs_expectations": "Ten years at Google with Rust and Haskell."},
    }
    insights_client(ungrounded)
    monkeypatch.setenv("RESUME_AI_MODE", "sync")
    out = get_resume_processing_service().process(resume_data=BACKEND, role="Backend Developer")
    assert out.has_work_experience is True and out.ai_analysis_status == "ready"
    ins = out.ai_insights
    fit = ins["role_fit"]["experience_vs_expectations"]
    assert "No work experience" not in fit and fit == "Not enough grounded detail to summarise."
    overall = ins["overall_assessment"]
    assert "did not return" not in overall
    assert overall.startswith("The resume shows evidence for ") and "required skills" in overall
    assert str(int(out.role_match_score)) not in overall          # no score restatement


def test_ai_job_is_skipped_when_nothing_is_evidenced(insights_client, monkeypatch):
    client = insights_client()
    monkeypatch.setenv("RESUME_AI_MODE", "on")
    service = get_resume_processing_service()
    for text in (CHEF, "lorem ipsum dolor sit amet " * 20):
        out = service.process(resume_data=text, role="Backend Developer")
        assert not out.matched_areas and not out.partial_matches
        assert out.ai_analysis_status == "skipped" and out.ai_job_id is None
        assert out.ai_error and "no evidence" in out.ai_error
    assert client.calls == 0
    assert not ai_insights.get_insights_service()._jobs          # nothing queued


# ----------------------------------------------------------------------------- issue 7: coding


def test_final_assessment_keeps_the_best_coding_submission():
    best = {"coding_score": 9, "passed": 9}
    assert InterviewService._best_coding_result(best, {"coding_score": 3}) is best
    newer = {"coding_score": 10}
    assert InterviewService._best_coding_result(best, newer) is newer
    assert InterviewService._best_coding_result(None, {"coding_score": 0})["coding_score"] == 0
    assert InterviewService._best_coding_result(best, {"coding_score": None}) is best
