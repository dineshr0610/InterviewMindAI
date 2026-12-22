"""Stage 4 AI report explanation: unit tests with a FAKE Ollama client (no real model)."""

from __future__ import annotations

import json
import time

import pytest

from ai_engine.providers import ollama_client as oc
from app.domain import ai_report
from app.domain.ai_report import build_report_input, get_report_explainer, sanitize

ASSESSMENT = {
    "selected_role": "Backend Developer",
    "role_id": "backend_developer",
    "stage_scores": {"stages": {
        "role_match": {"score": 77.0, "measured": True, "detail": "Resume vs role requirements"},
        "technical_knowledge": {"score": 30.0, "measured": True, "detail": "3 answers evaluated by the LLM"},
        "coding": {"score": None, "measured": False, "detail": "Coding test not taken"},
    }},
    "skill_gaps": {"missing_skills": ["Microservices"], "weak_topics": ["Caching"], "weak_concepts": ["cache invalidation"]},
    "misconceptions_detected": ["Caching is the source of truth"],
    "training_plan": {"focus_areas": [{"focus": "Caching", "reason": "Scored 2/10 in the technical interview"}]},
}

GOOD = {
    "overall_summary": "You showed a strong resume match for backend work. Your overall score was 54/100. "
                       "Caching answers need work. Learn Haskell monads too.",
    "strengths": ["Resume matches the role well", "Strong Elixir skills"],
    "priorities": [{"area": "Caching", "why": "Your answers treated the cache as the source of truth.",
                    "first_step": "Read about cache invalidation strategies"},
                   {"area": "Rust", "why": "x", "first_step": "y"}],
    "study_tips": ["Explain each answer out loud"],
    "next_mock_interview_focus": ["Cache invalidation trade-offs"],
}


class Fake:
    def __init__(self, *script):
        self.config = oc.OllamaConfig()
        self.script, self.calls = list(script), []

    def chat(self, messages, *, model=None, **kw):
        self.calls.append((model, messages[-1]["content"]))
        out = self.script.pop(0)
        if isinstance(out, Exception):
            raise out
        return oc.ChatResult(content=json.dumps(out), model=model, duration_seconds=1, prompt_tokens=400, completion_tokens=200)


@pytest.fixture
def fake():
    def install(*script):
        c = Fake(*script)
        oc.set_ollama_client(c)
        get_report_explainer().clear()
        return c
    yield install
    oc.set_ollama_client(None)
    get_report_explainer().clear()


def wait(job_id):
    deadline = time.time() + 5
    while time.time() < deadline:
        info = get_report_explainer().get(job_id)
        if info["status"] in ("ready", "failed"):
            return info
        time.sleep(0.02)
    return get_report_explainer().get(job_id)


def test_unmeasured_stages_are_labelled_not_scored():
    inp = build_report_input(ASSESSMENT, "Backend Developer")
    assert inp["stages"]["coding"] == "not measured" and "coding" not in inp["stage_levels"]
    assert inp["stage_levels"]["role_match"] == "strong" and inp["weak_topics"] == ["Caching"]


def test_grounded_explanation_and_no_score_restatement(fake):
    client = fake(GOOD)
    job = get_report_explainer().submit(ASSESSMENT, "Backend Developer", ["Microservices", "Caching"])
    info = wait(job["job_id"])
    ex = info["explanation"]
    assert info["status"] == "ready" and info["model"] == client.config.chat_model
    assert "54/100" not in ex["overall_summary"] and "Haskell" not in ex["overall_summary"]
    assert ex["overall_summary"].startswith("You showed a strong resume match")
    assert ex["strengths"] == ["Resume matches the role well"]           # invented Elixir removed
    assert [p["area"] for p in ex["priorities"]] == ["Caching"]           # invented Rust priority removed
    assert ex["grounding"]["dropped_items"] >= 3
    prompt = json.loads(client.calls[0][1])
    assert prompt["stages"]["coding"] == "not measured" and "77" not in client.calls[0][1]   # no raw numbers sent


def test_failure_is_reported_and_retry_is_explicit(fake):
    client = fake(oc.OllamaUnavailableError("down"), GOOD)
    explainer = get_report_explainer()
    first = wait(explainer.submit(ASSESSMENT, "Backend Developer", [])["job_id"])
    assert first["status"] == "failed" and "not reachable" in first["error"] and "explanation" not in first
    again = explainer.submit(ASSESSMENT, "Backend Developer", [])          # no automatic re-run
    assert again["status"] == "failed" and len(client.calls) == 1
    retried = wait(explainer.submit(ASSESSMENT, "Backend Developer", [], retry=True)["job_id"])
    assert retried["status"] == "ready" and retried["attempts"] == 2 and len(client.calls) == 2


def test_fallback_model_on_timeout(fake):
    client = fake(oc.OllamaTimeoutError("slow"), GOOD)
    info = wait(get_report_explainer().submit(ASSESSMENT, "Backend Developer", [])["job_id"])
    assert info["status"] == "ready" and info["model"] == client.config.fallback_chat_model


def test_sanitize_never_invents_content():
    out = sanitize({"overall_summary": "", "strengths": None, "priorities": "bad"}, build_report_input(ASSESSMENT, "x"), {}, [])
    assert out["overall_summary"].startswith("The model did not return") and out["priorities"] == []


async def test_endpoint_requires_a_report(async_client, monkeypatch):
    import uuid

    from app.services import interview_service as svc

    async def no_report(self, interview_id):
        return {"final_assessment": None}

    monkeypatch.setenv("RESUME_AI_MODE", "on")
    async def allowed(self, interview_id, user):  # ownership is covered in test_auth_authorization.py
        return None

    monkeypatch.setattr(svc.InterviewService, "get_final_assessment", no_report)
    monkeypatch.setattr(svc.InterviewService, "ensure_access", allowed)
    res = await async_client.post(f"/api/interview/{uuid.uuid4()}/assessment/ai-explanation")
    assert res.status_code == 409
    missing = await async_client.get("/api/interview/assessment/ai-explanation/nope")
    assert missing.status_code == 404


def test_explanation_never_changes_the_computed_report(fake):
    """Stage 4 rule: AI explains; it cannot alter scores, gaps or the training plan."""
    import copy

    fake(GOOD)
    original = copy.deepcopy(ASSESSMENT)
    job = get_report_explainer().submit(ASSESSMENT, "Backend Developer", ["Caching"])
    info = wait(job["job_id"])
    assert info["status"] == "ready"
    assert ASSESSMENT == original                                    # input untouched, byte for byte
    assert "stage_scores" not in info["explanation"] and "overall_score" not in json.dumps(info["explanation"])
