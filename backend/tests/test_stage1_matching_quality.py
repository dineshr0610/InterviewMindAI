"""Stage 1 matching regressions: implied evidence, alternative groups, word-boundary associations."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.resume_processing.matcher import _phrase_in
from app.resume_processing.service import get_resume_processing_service

RESUMES = Path(__file__).resolve().parents[2] / "RESUME"
BACKEND_TEXT = (
    "Senior Backend Engineer (Node.js & Go). Experience: built microservices with NestJS and PostgreSQL, "
    "asynchronous message brokers with RabbitMQ and Apache Kafka, Redis caching and distributed locks. "
    "Skills: TypeScript, Go, Docker, Git, REST APIs."
)


@pytest.fixture(autouse=True)
def deterministic_only(monkeypatch):
    monkeypatch.setenv("RESUME_AI_MODE", "off")


def test_word_boundaries_prevent_false_associations():
    assert not _phrase_in("ml", "built html pages")
    assert not _phrase_in("rag", "improved storage and leverage")
    assert _phrase_in("rag", "built a rag pipeline")
    assert _phrase_in("load balanc", "configured load balancers")


def test_implied_evidence_and_language_alternatives():
    out = get_resume_processing_service().process(resume_data=BACKEND_TEXT, role="Backend Developer")
    matched = {m.topic for m in out.matched_areas} | {m.topic for m in out.partial_matches}
    assert {"Message Queues", "SQL", "Concurrency", "Backend Development"} <= matched
    # TypeScript and Go are evidenced, so the other language options are not reported as gaps.
    assert not {"Java", "Python", "C#"} & set(out.missing_areas)


@pytest.mark.skipif(not RESUMES.exists(), reason="sample resumes not present")
def test_role_match_discriminates_between_roles():
    service = get_resume_processing_service()
    backend_pdf = (RESUMES / "3.Backend Developer Resume - Anitha Rajendran.pdf").read_bytes()
    own = service.process(resume_data=backend_pdf, role="Backend Developer", filename="a.pdf").role_match_score
    other = service.process(resume_data=backend_pdf, role="Data Analyst", filename="a.pdf").role_match_score
    assert own >= 35 and other <= 15 and own - other >= 25
