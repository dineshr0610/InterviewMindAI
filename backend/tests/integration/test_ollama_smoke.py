"""Real local-model smoke tests. Skipped unless RUN_OLLAMA_INTEGRATION=1.

Kept deliberately small (local inference is ~4-5 tokens/s on a 4 GB GPU):
  * embeddings only (no generation)
  * one short question generation (<= ~100 output tokens)
  * one short structured evaluation (<= ~100-200 output tokens)
Extended checks (several evaluations, full resume analysis) need RUN_OLLAMA_EXTENDED=1 too.
Timings are written to data/smoke_results.json.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.ollama_integration,
    pytest.mark.skipif(os.getenv("RUN_OLLAMA_INTEGRATION") != "1", reason="set RUN_OLLAMA_INTEGRATION=1 to run"),
]
extended = pytest.mark.skipif(os.getenv("RUN_OLLAMA_EXTENDED") != "1", reason="set RUN_OLLAMA_EXTENDED=1 for long checks")

REPO = Path(__file__).resolve().parents[3]
RESULTS = Path(__file__).resolve().parents[2] / "data" / "smoke_results.json"
QUESTION = "How does a B-tree index speed up a range query in PostgreSQL?"
WRONG = "A B-tree hashes every key into a bucket, so range queries take constant time."


def record(name: str, **values):
    data = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    data[name] = {**values, "recorded_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    RESULTS.write_text(json.dumps(data, indent=2), encoding="utf-8")


@pytest.fixture(scope="module")
def client():
    from ai_engine.providers.ollama_client import get_ollama_client, set_ollama_client

    set_ollama_client(None)
    c = get_ollama_client()
    health = c.health()
    if health["status"] == "unavailable":
        pytest.skip(f"Ollama not reachable: {health.get('error')}")
    assert health["models"]["chat_model"]["installed"], health
    assert health["models"]["embedding_model"]["installed"], health
    return c


def test_embeddings_only(client):
    import numpy as np

    from ai_engine.embeddings.embedding_provider import EmbeddingProvider

    emb = EmbeddingProvider(client=client)
    t = time.perf_counter()
    a, b, c = emb.embed_documents([
        "How does a B-tree index work in PostgreSQL?",
        "Explain how PostgreSQL B-tree indexes speed up lookups.",
        "What is the virtual DOM in React?",
    ])
    elapsed = time.perf_counter() - t
    t = time.perf_counter()
    emb.embed_query("database indexing")
    query_s = time.perf_counter() - t
    cos = lambda x, y: float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y)))
    record("embeddings", model=client.config.embedding_model, dims=len(a), batch3_s=round(elapsed, 3),
           query_s=round(query_s, 3), sim_related=round(cos(a, b), 3), sim_unrelated=round(cos(a, c), 3),
           num_gpu=client.config.embedding_num_gpu)
    assert len(a) == client.config.embedding_dimensions
    assert cos(a, b) > cos(a, c) + 0.1


def test_short_question_generation(client):
    from ai_engine.models.llm import QUESTION_JSON_SCHEMA

    result = client.chat(
        [{"role": "system", "content": "You are a technical interviewer. Reply with JSON {\"question\": \"...\"}."},
         {"role": "user", "content": "Ask one medium-difficulty question about PostgreSQL indexing."}],
        json_schema=QUESTION_JSON_SCHEMA, max_tokens=100, temperature=0.2,
    )
    question = json.loads(result.content)["question"]
    gen = result.raw.get("eval_count") or 0
    dur = (result.raw.get("eval_duration") or 0) / 1e9
    record("question_generation", model=result.model, total_s=round(result.duration_seconds, 2),
           output_tokens=gen, tokens_per_s=round(gen / dur, 2) if dur else None, think=client.config.think,
           question=question)
    assert len(question) > 15 and "?" in question or question.lower().startswith(("explain", "describe", "how"))


def test_short_evaluation_detects_misconception(client):
    from ai_engine.services.evaluation_service import EvaluationService

    t = time.perf_counter()
    result = EvaluationService(client=client).evaluate(QUESTION, WRONG, "PostgreSQL indexing", "Medium")
    elapsed = time.perf_counter() - t
    record("evaluation", model=result["evaluation_model"], total_s=round(elapsed, 2), score=result["score"],
           misconceptions=result["misconceptions"], max_tokens=client.config.max_tokens_evaluation)
    assert result["evaluation_source"] == "llm"
    assert result["score"] <= 4
    assert result["misconceptions"], "the hashing claim should be reported as a misconception"


@extended
def test_extended_evaluation_orders_quality(client):
    from ai_engine.services.evaluation_service import EvaluationService

    good = ("A B-tree keeps keys sorted in balanced pages; the planner descends to the first key >= the lower bound "
            "in O(log n) and walks leaf pages in order until the upper bound.")
    service = EvaluationService(client=client)
    good_score = service.evaluate(QUESTION, good, "PostgreSQL", "Medium")["score"]
    irrelevant = service.evaluate(QUESTION, "I like agile teams and clear communication.", "PostgreSQL", "Medium")["score"]
    assert good_score >= 7 and irrelevant <= 2


@extended
def test_extended_resume_analysis(client, monkeypatch):
    """Real Ollama: AI resume insights are generated, validated and grounded."""
    from app.resume_processing.ai_insights import get_insights_service
    from app.resume_processing.service import get_resume_processing_service

    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fixtures"))
    from resume_cases import CASES

    monkeypatch.setenv("RESUME_AI_MODE", "sync")
    get_insights_service().clear()
    text = next(c for c in CASES if c["id"] == "strong_backend")["text"]
    t = time.perf_counter()
    output = get_resume_processing_service().process(resume_data=text, role="backend_developer")
    record("resume_insights", total_s=round(time.perf_counter() - t, 1), status=output.ai_analysis_status,
           model=output.ai_model)
    assert output.ai_analysis_status == "ready" and output.analysis_source == "hybrid"
    insights = output.ai_insights
    assert insights["overall_assessment"] and insights["interview_prep"]["likely_questions"]
    assert all(p["project"] in ("Ledger Service",) for p in insights["project_insights"])

@extended
def test_extended_report_explanation(client):
    """Real Ollama: Stage 4 explanation is generated, grounded, and never restates scores."""
    import json as _json
    import time as _time

    from app.domain.ai_report import get_report_explainer

    assessment = {
        "selected_role": "Backend Developer", "role_id": "backend_developer",
        "stage_scores": {"stages": {
            "role_match": {"score": 77.0, "measured": True, "detail": "Resume vs role requirements"},
            "technical_knowledge": {"score": 30.0, "measured": True, "detail": "3 answers evaluated by the LLM"},
            "coding": {"score": None, "measured": False, "detail": "Coding test not taken"}}},
        "skill_gaps": {"missing_skills": ["Microservices"], "weak_topics": ["Caching"], "weak_concepts": ["cache invalidation"]},
        "misconceptions_detected": ["Caching is the source of truth"],
        "training_plan": {"focus_areas": [{"focus": "Caching", "reason": "Scored 2/10 in the technical interview"}]},
    }
    explainer = get_report_explainer()
    explainer.clear()
    t = _time.perf_counter()
    job = explainer.submit(assessment, "Backend Developer", ["Microservices", "Caching"])
    while explainer.get(job["job_id"])["status"] in ("pending", "running") and _time.perf_counter() - t < 400:
        _time.sleep(1)
    info = explainer.get(job["job_id"])
    record("report_explanation", total_s=round(_time.perf_counter() - t, 1), status=info["status"], model=info.get("model"),
           completion_tokens=info.get("completion_tokens"))
    assert info["status"] == "ready", info.get("error")
    ex = info["explanation"]
    assert ex["overall_summary"] and ex["priorities"]
    assert not any(ch in _json.dumps(ex) for ch in ("/100",)), "scores must not be restated"
