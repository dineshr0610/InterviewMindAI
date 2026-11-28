"""Stage 1 background AI analysis: deterministic result is immediate, AI enrichment arrives via cache."""

from __future__ import annotations

import threading
import time

from app.resume_processing import ai_analyzer
from app.resume_processing.ai_analyzer import AIResumeAnalyzer
from app.resume_processing.service import get_resume_processing_service

RESUME = ("Backend developer. Skills: Python, FastAPI, PostgreSQL, Docker, REST APIs, Git. "
          "Project: Order Service - built REST APIs with FastAPI and PostgreSQL, containerised with Docker.")


def test_background_mode_returns_deterministic_then_hybrid(monkeypatch):
    monkeypatch.setenv("RESUME_AI_MODE", "background")
    release = threading.Event()
    calls = []

    def slow_llm(self, prompt, profile, role):
        calls.append(1)
        release.wait(5)
        return {"target_role": role.role_name, "summary": "Grounded summary", "core_requirements": []}

    monkeypatch.setattr(AIResumeAnalyzer, "_call_llm", slow_llm)
    service = get_resume_processing_service()

    first = service.process(resume_data=RESUME, role="Backend Developer")
    assert first.analysis_source == "deterministic"
    assert first.ai_analysis_status == "pending"
    assert first.role_match_score is not None          # Stage 1 result is complete without the LLM

    second = service.process(resume_data=RESUME, role="Backend Developer")
    assert second.ai_analysis_status == "pending"       # no duplicate background job
    release.set()
    for _ in range(50):
        if ai_analyzer._ANALYSIS_CACHE:
            break
        time.sleep(0.05)
    third = service.process(resume_data=RESUME, role="Backend Developer")
    assert third.analysis_source == "hybrid" and third.ai_analysis_status == "ready"
    assert third.ai_analysis["summary"] == "Grounded summary"
    assert len(calls) == 1


def test_background_failure_is_reported_and_not_retried_immediately(monkeypatch):
    monkeypatch.setenv("RESUME_AI_MODE", "background")
    ai_analyzer._FAILED.clear()
    calls = []
    monkeypatch.setattr(AIResumeAnalyzer, "_call_llm", lambda self, p, pr, r: calls.append(1) or None)
    service = get_resume_processing_service()
    service.process(resume_data=RESUME + " Kafka", role="Backend Developer")
    for _ in range(50):
        if ai_analyzer._FAILED:
            break
        time.sleep(0.05)
    again = service.process(resume_data=RESUME + " Kafka", role="Backend Developer")
    assert again.ai_analysis_status == "failed" and again.analysis_source == "deterministic"
    assert len(calls) == 1
    ai_analyzer._FAILED.clear()


def test_ollama_timeouts_are_not_retried():
    import httpx
    import pytest
    from ai_engine.providers.ollama_client import OllamaClient, OllamaConfig, OllamaTimeoutError

    attempts = {"n": 0}

    def handler(request):
        attempts["n"] += 1
        raise httpx.ReadTimeout("slow")

    client = OllamaClient(OllamaConfig(max_retries=2, retry_backoff=0), transport=httpx.MockTransport(handler))
    with pytest.raises(OllamaTimeoutError):
        client.chat([{"role": "user", "content": "x"}], use_fallback_model=False)
    assert attempts["n"] == 1
