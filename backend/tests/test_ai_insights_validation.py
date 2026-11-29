"""AI resume insights must agree with the deterministic analysis (fake Ollama client; no real model).

Regression cases from the accuracy audit:
6  Authentication/Authorization absent  -> the AI may not claim them.
7  Git missing and preferred             -> never called "required".
8  Measurable results                    -> reported with the resume's exact values, invented numbers removed.
9  Ollama timeout                        -> deterministic analysis intact, job "failed" with a retryable message.
10 Duplicate requests                    -> one generation.
"""

from __future__ import annotations

import copy
import json

import pytest

from ai_engine.providers import ollama_client as oc
from app.resume_processing.ai_insights import get_insights_service
from app.resume_processing.service import get_resume_processing_service
from tests.test_resume_evidence_accuracy import BACKEND_RESUME
from tests.test_ai_insights import FakeClient

BASE = {
    "overall_assessment": "Backend profile with work on PostgreSQL, RabbitMQ and Redis.",
    "strongest_qualifications": ["Optimized PostgreSQL connection pooling, reducing query latency by 40%"],
    "relevant_experience": "Backend roles at Example Corp and Sample Inc.",
    "technical_strengths": ["PostgreSQL performance tuning"],
    "areas_to_improve": ["No evidence of authentication work"],
    "role_fit": {"summary": "Partial fit.", "projects_demonstrate_skills": "The Order Service shows Go use.",
                 "experience_vs_expectations": "Work history covers backend services.",
                 "missing_qualifications": ["Authentication"], "claimed_but_not_demonstrated": []},
    "project_insights": [],
    "improvements": {"resume_changes": ["Describe the API design decisions"], "vague_bullets": [],
                     "missing_metrics": [], "missing_technical_details": [], "skills_to_improve": ["Authorization"]},
    "interview_prep": {"likely_questions": ["How did you size the PostgreSQL pool?", "How does the mutex expire?"],
                       "projects_to_explain": [], "challenge_areas": ["Distributed mutex failure modes"],
                       "skills_to_deepen": ["Message Queues"]},
    "insufficient_evidence": ["Authentication and authorization are not described"],
}


def with_(**changes):
    out = copy.deepcopy(BASE)
    for path, value in changes.items():
        node = out
        keys = path.split("__")
        for k in keys[:-1]:
            node = node[k]
        node[keys[-1]] = value
    return out


@pytest.fixture
def fake():
    def install(*script):
        client = FakeClient(list(script))
        oc.set_ollama_client(client)
        get_insights_service().clear()
        return client
    yield install
    oc.set_ollama_client(None)
    get_insights_service().clear()


def run(mode, monkeypatch, text=BACKEND_RESUME):
    monkeypatch.setenv("RESUME_AI_MODE", mode)
    return get_resume_processing_service().process(resume_data=text, role="Backend Developer")


def insights(fake, monkeypatch, output):
    fake(output)
    out = run("sync", monkeypatch)
    assert out.ai_analysis_status == "ready"
    return out.ai_insights


def test_case6_missing_auth_cannot_be_claimed(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(
        strongest_qualifications=["Implemented JWT authentication and role-based authorization for APIs",
                                  "Optimized PostgreSQL connection pooling, reducing query latency by 40%"],
        relevant_experience="Built secure services with authentication. Backend roles at Example Corp.",
    ))
    assert not any("authentication" in s.lower() for s in ins["strongest_qualifications"])
    assert "authentication" not in ins["relevant_experience"].lower()
    # stating the absence is allowed
    assert ins["areas_to_improve"] == ["No evidence of authentication work"]
    assert ins["insufficient_evidence"] == ["Authentication and authorization are not described"]
    assert ins["grounding"]["reasons"].get("missing_skill_claimed", 0) >= 2


def test_case7_missing_preferred_git_is_never_required(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(role_fit__missing_qualifications=[
        "Git is a required skill that is missing", "Git (preferred) is not shown", "Authentication"]))
    assert ins["role_fit"]["missing_qualifications"] == ["Git (preferred) is not shown", "Authentication"]


def test_case8_metrics_must_match_the_resume(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(
        strongest_qualifications=["Optimized PostgreSQL connection pooling, reducing query latency by 40%",
                                  "Cut query latency by 60% with PostgreSQL tuning",
                                  "5+ years constructing high-throughput APIs"],
        relevant_experience="6 years building APIs in Node.js and Go.",
    ))
    assert ins["strongest_qualifications"] == ["Optimized PostgreSQL connection pooling, reducing query latency by 40%"]
    assert ins["relevant_experience"].startswith("6 years")          # exact value from the resume is kept
    assert ins["grounding"]["reasons"]["unsupported_number"] >= 2


def test_listed_or_summary_only_technology_is_not_a_demonstrated_strength(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(technical_strengths=[
        "gRPC services for high-throughput systems",                 # gRPC only in Skills
        "Express.js APIs",                                           # Express only in the summary
        "PostgreSQL performance tuning",                             # shown in work experience
        "Docker is listed in the skills section",                    # honest: says listed
    ]))
    assert ins["technical_strengths"] == ["PostgreSQL performance tuning", "Docker is listed in the skills section"]


def test_overclaim_removed_when_coverage_is_partial(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(
        overall_assessment="Strong evidence for most backend skills. Work covers PostgreSQL and RabbitMQ."))
    assert "most backend skills" not in ins["overall_assessment"]
    assert "PostgreSQL" in ins["overall_assessment"]


def test_project_technologies_must_appear_in_that_project(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(project_insights=[{
        "project": "Order Service", "technical_value": "Go service backed by PostgreSQL and Redis.",
        "technologies": ["Go", "PostgreSQL", "Redis", "RabbitMQ"],   # RabbitMQ is in work, not this project
        "role_relevance": "Shows backend service work.", "missing_details": ["Throughput"],
    }]))
    assert ins["project_insights"][0]["technologies"] == ["Go", "PostgreSQL", "Redis"]


def test_case9_timeout_keeps_deterministic_analysis_and_reports_retryable_failure(fake, monkeypatch):
    fake(oc.OllamaTimeoutError("slow"), oc.OllamaTimeoutError("slow"))
    baseline = run("off", monkeypatch)
    out = run("sync", monkeypatch)
    assert out.role_match_score == baseline.role_match_score
    assert [m.topic for m in out.matched_areas] == [m.topic for m in baseline.matched_areas]
    assert out.ai_analysis_status == "failed" and out.ai_insights is None
    assert out.ai_error and "Retry" in out.ai_error


def test_case10_duplicate_requests_generate_once(fake, monkeypatch):
    client = fake(BASE)
    first = run("sync", monkeypatch)
    second = run("sync", monkeypatch)
    assert first.ai_job_id == second.ai_job_id
    assert len(client.calls) == 1


def test_interview_start_reuses_insights_without_queueing(fake, monkeypatch):
    client = fake(BASE)
    monkeypatch.setenv("RESUME_AI_MODE", "on")
    out = get_resume_processing_service().process(resume_data=BACKEND_RESUME, role="Backend Developer",
                                                  request_ai=False)
    assert out.ai_job_id is None and out.ai_analysis_status == "disabled"
    assert client.calls == []


def test_prompt_marks_listed_and_practical_evidence(fake, monkeypatch):
    client = fake(BASE)
    run("sync", monkeypatch)
    prompt = json.loads(client.calls[0][2])
    ev = {e["skill"]: e for e in prompt["evidence_analysis"]["evidenced"]}
    assert ev["REST API"]["class"] == "listed_only" and ev["REST API"]["practical"] is False
    assert ev["Go"]["practical"] is True
    assert "Git" in prompt["evidence_analysis"]["missing_preferred"]
    assert "match_score" not in prompt["evidence_analysis"]


def test_missing_skill_cannot_be_said_to_be_listed(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(
        overall_assessment="Work covers PostgreSQL and RabbitMQ. The resume lists Git but does not show evidence of its use.",
        improvements__resume_changes=["Show Git usage in projects or work experience"],
    ))
    assert "lists Git" not in ins["overall_assessment"] and "PostgreSQL" in ins["overall_assessment"]
    assert ins["improvements"]["resume_changes"] == ["Show Git usage in projects or work experience"]


def test_missing_skills_cannot_be_called_partial_evidence(fake, monkeypatch):
    """Observed with qwen3:4b: 'partial evidence for ... HTTP, Microservices ... 1 preferred skill (Git)'."""
    ins = insights(fake, monkeypatch, with_(overall_assessment=(
        "The resume shows partial evidence for 3 required skills (REST API, HTTP, Microservices) and 1 preferred "
        "skill (Git). Work covers PostgreSQL and RabbitMQ.")))
    assert "Git" not in ins["overall_assessment"] and "Microservices" not in ins["overall_assessment"]
    assert "PostgreSQL" in ins["overall_assessment"]


# --- Regression tests for the must-fix validator bugs found in the final review (2026-11-29) ----------------------

def test_bug3_bare_verbs_do_not_hide_missing_skill_claims(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(
        role_fit__summary="Projects show solid Authentication and Authorization work.",
        role_fit__projects_demonstrate_skills="The projects demonstrate Authentication using JWT.",
        improvements__resume_changes=["Add details of any authentication work"],
    ))
    assert "Authentication" not in ins["role_fit"]["summary"]
    assert "Authentication" not in ins["role_fit"]["projects_demonstrate_skills"]
    assert ins["improvements"]["resume_changes"] == ["Add details of any authentication work"]


def test_bug4_numbers_must_match_value_and_unit(fake, monkeypatch):
    ins = insights(fake, monkeypatch, with_(strongest_qualifications=[
        "Has 2 years of backend work",                                  # resume says 6 years
        "Cut latency to 40 ms with PostgreSQL pooling",                 # resume says 40%, not 40 ms
        "Made scheduling 10x faster",                                   # resume has 10 nodes, not 10x
        "Optimized PostgreSQL connection pooling, reducing query latency by 40%",
    ]))
    assert ins["strongest_qualifications"] == [
        "Optimized PostgreSQL connection pooling, reducing query latency by 40%"]
