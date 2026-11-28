"""AI resume insights: unit tests with a FAKE Ollama client (no real model is called here).

The real-model check is tests/integration/test_ollama_smoke.py::test_extended_resume_analysis
(RUN_OLLAMA_EXTENDED=1) and the live verification in RESUME_AI_ANALYSIS_VERIFICATION.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from resume_cases import CASES  # noqa: E402

from ai_engine.providers import ollama_client as oc  # noqa: E402
from app.resume_processing import ai_insights  # noqa: E402
from app.resume_processing.ai_insights import get_insights_service  # noqa: E402
from app.resume_processing.service import get_resume_processing_service  # noqa: E402

BACKEND = next(c for c in CASES if c["id"] == "strong_backend")["text"]

GOOD = {
    "overall_assessment": "Strong backend profile with production API work. The match score is 77%. Uses Rust daily.",
    "strongest_qualifications": ["Built REST APIs in Go serving production traffic", "Kubernetes operator author"],
    "relevant_experience": "Backend Engineer building REST APIs and caching.",
    "technical_strengths": ["PostgreSQL schema design and Redis caching", "Expert in Elixir"],
    "areas_to_improve": ["No microservices evidence"],
    "role_fit": {
        "summary": "Good fit for backend work.",
        "projects_demonstrate_skills": "Ledger Service shows concurrency handling.",
        "experience_vs_expectations": "Production experience matches expectations.",
        "missing_qualifications": ["Microservices", "Learn Haskell"],
        "claimed_but_not_demonstrated": ["Server-side Programming", "TypeScript"],
    },
    "project_insights": [
        {"project": "Ledger Service", "technical_value": "Distributed locks under concurrent writes.",
         "technologies": ["Docker", "Terraform"], "role_relevance": "Shows concurrency control.",
         "missing_details": ["Throughput numbers"]},
        {"project": "Invented Mobile App", "technical_value": "x", "technologies": [], "role_relevance": "y",
         "missing_details": ["z"]},
    ],
    "improvements": {
        "resume_changes": ["Describe the ledger's consistency model"],
        "vague_bullets": ["vague_bullets: 'Containerised with Docker and deployed via GitHub Actions'",
                          "Did many great things with blockchain"],
        "missing_metrics": ["Ledger throughput"],
        "missing_technical_details": ["Kafka consumer group design"],
        "skills_to_improve": ["Microservices"],
    },
    "interview_prep": {
        "likely_questions": ["How do your distributed locks avoid deadlocks?", "Why Redis for caching?"],
        "projects_to_explain": ["Ledger Service", "Some Other Project"],
        "challenge_areas": ["Consistency guarantees in the ledger"],
        "skills_to_deepen": ["Message Queues"],
    },
    "insufficient_evidence": ["Team size is not stated"],
}


class FakeClient:
    """Fake Ollama client: scripted responses per model, records calls."""

    def __init__(self, script):
        self.config = oc.OllamaConfig()
        self.script = script          # list of (model -> response or exception)
        self.calls = []

    def chat(self, messages, *, model=None, **kwargs):
        self.calls.append((model, kwargs.get("max_tokens"), messages[-1]["content"]))
        outcome = self.script.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return oc.ChatResult(content=json.dumps(outcome), model=model, duration_seconds=1.0,
                             prompt_tokens=900, completion_tokens=700)

    def health(self):
        return {"status": "ok", "models": {}}


@pytest.fixture
def fake(monkeypatch):
    def install(*script):
        client = FakeClient(list(script))
        oc.set_ollama_client(client)
        get_insights_service().clear()
        return client
    yield install
    oc.set_ollama_client(None)
    get_insights_service().clear()


def run(mode, monkeypatch, text=BACKEND, role="Backend Developer"):
    monkeypatch.setenv("RESUME_AI_MODE", mode)
    return get_resume_processing_service().process(resume_data=text, role=role)


def test_sync_mode_returns_grounded_insights_and_keeps_deterministic_score(fake, monkeypatch):
    client = fake(GOOD)
    baseline = run("off", monkeypatch)
    out = run("sync", monkeypatch)
    assert out.role_match_score == baseline.role_match_score            # AI never changes the score
    assert out.ai_analysis_status == "ready" and out.analysis_source == "hybrid" and out.ai_model == client.config.chat_model
    ins = out.ai_insights
    # score restatement and an invented technology (Rust) removed from the assessment
    assert "77" not in ins["overall_assessment"] and "Rust" not in ins["overall_assessment"]
    assert ins["overall_assessment"].startswith("Strong backend profile")
    # claims naming technologies absent from the resume are dropped (Kubernetes, Elixir)
    assert not any("Kubernetes" in s for s in ins["strongest_qualifications"])
    assert not any("Elixir" in s for s in ins["technical_strengths"])
    # advice may name role requirements but not unrelated technologies (Haskell)
    assert ins["role_fit"]["missing_qualifications"] == ["Microservices"]
    # "claimed" must be a skill the resume mentions
    assert ins["role_fit"]["claimed_but_not_demonstrated"] == ["TypeScript"]
    # unknown project dropped; project technologies limited to resume text (Terraform removed)
    assert [p["project"] for p in ins["project_insights"]] == ["Ledger Service"]
    assert ins["project_insights"][0]["technologies"] == ["Docker"]
    # quoted bullets must be resume text; label prefix and quotes stripped
    assert ins["improvements"]["vague_bullets"] == ["Containerised with Docker and deployed via GitHub Actions"]
    assert ins["interview_prep"]["projects_to_explain"] == ["Ledger Service"]
    assert ins["grounding"]["dropped_items"] >= 6
    # prompt carries the role requirements, the deterministic evidence and no contact details
    prompt = json.loads(client.calls[0][2])
    assert prompt["target_role"] == "Backend Developer"
    assert "Message Queues" in prompt["role_requirements"]["required"]
    assert any(e["skill"] == "REST API" for e in prompt["evidence_analysis"]["evidenced"])
    assert "@" not in client.calls[0][2]
    assert client.calls[0][1] == ai_insights._max_tokens()


def test_fallback_model_used_when_primary_times_out(fake, monkeypatch):
    client = fake(oc.OllamaTimeoutError("slow"), GOOD)
    out = run("sync", monkeypatch)
    assert out.ai_analysis_status == "ready"
    assert [c[0] for c in client.calls] == [client.config.chat_model, client.config.fallback_chat_model]
    assert out.ai_model == client.config.fallback_chat_model


def test_malformed_output_then_fallback_failure_is_reported_not_fabricated(fake, monkeypatch):
    fake({"not": "insights"}, oc.AIResponseError("bad json"))
    out = run("sync", monkeypatch)
    assert out.ai_analysis_status == "failed" and out.ai_insights is None
    assert out.analysis_source == "deterministic" and out.matched_areas      # evidence analysis intact
    assert "usable" in out.ai_error


def test_ollama_unavailable_fails_fast_without_fallback(fake, monkeypatch):
    client = fake(oc.OllamaUnavailableError("down"))
    out = run("sync", monkeypatch)
    assert out.ai_analysis_status == "failed" and "not reachable" in out.ai_error
    assert len(client.calls) == 1 and out.role_match_score > 0


def test_off_mode_never_calls_the_model(fake, monkeypatch):
    client = fake()
    out = run("off", monkeypatch)
    assert out.ai_analysis_status == "disabled" and out.ai_mode == "off" and client.calls == []


def test_background_jobs_are_deduplicated_and_pollable(fake, monkeypatch):
    import time

    client = fake(GOOD)
    first = run("on", monkeypatch)
    second = run("on", monkeypatch)
    assert first.ai_job_id == second.ai_job_id and first.ai_analysis_status in ("pending", "ready")
    deadline = time.time() + 5
    while get_insights_service().get(first.ai_job_id)["status"] != "ready" and time.time() < deadline:
        time.sleep(0.02)
    assert get_insights_service().get(first.ai_job_id)["status"] == "ready"
    assert len(client.calls) == 1                                         # one generation for both requests
    third = run("on", monkeypatch)
    assert third.ai_analysis_status == "ready" and third.ai_insights      # served from the finished job


def test_retry_only_reruns_failed_jobs(fake, monkeypatch):
    client = fake(oc.OllamaUnavailableError("down"), GOOD)
    out = run("sync", monkeypatch)
    svc = get_insights_service()
    assert svc.get(out.ai_job_id)["status"] == "failed"
    svc.retry(out.ai_job_id)
    import time
    deadline = time.time() + 5
    while svc.get(out.ai_job_id)["status"] != "ready" and time.time() < deadline:
        time.sleep(0.02)
    assert svc.get(out.ai_job_id)["status"] == "ready" and svc.get(out.ai_job_id)["attempts"] == 2
    svc.retry(out.ai_job_id)                                              # no-op on a finished job
    assert len(client.calls) == 2


async def test_api_poll_and_retry_endpoints(fake, monkeypatch, async_client):
    fake(oc.OllamaUnavailableError("down"), GOOD)
    monkeypatch.setenv("RESUME_AI_MODE", "sync")
    res = await async_client.post("/api/interview/resume/analyze",
                                  json={"resume_text": BACKEND, "role": "Backend Developer"})
    body = res.json()["data"]
    assert res.status_code == 200 and body["ai_analysis_status"] == "failed" and body["ai_job_id"]
    poll = (await async_client.get(f"/api/interview/resume/ai-insights/{body['ai_job_id']}")).json()["data"]
    assert poll["status"] == "failed" and poll["generated"] == "ai"
    retry = (await async_client.post(f"/api/interview/resume/ai-insights/{body['ai_job_id']}/retry")).json()["data"]
    assert retry["status"] in ("pending", "running", "ready")
    missing = await async_client.get("/api/interview/resume/ai-insights/doesnotexist")
    assert missing.status_code == 404


def test_insights_feed_interview_focus_areas():
    hints = ai_insights.interview_hints({"interview_prep": {"challenge_areas": ["Ledger consistency"],
                                                            "skills_to_deepen": ["Message Queues"]},
                                         "role_fit": {"missing_qualifications": ["Microservices"]},
                                         "improvements": {"skills_to_improve": ["Microservices"]},
                                         "technical_strengths": ["Redis caching"]})
    assert hints["interview_focus_areas"] == ["Ledger consistency", "Message Queues"]
    assert hints["skill_gaps"] == ["Microservices"] and hints["strong_matches"] == ["Redis caching"]
    assert ai_insights.interview_hints(None) == {}
