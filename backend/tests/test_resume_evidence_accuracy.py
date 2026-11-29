"""Stage 1 evidence accuracy: false positives, evidence classes, practical evidence, scoring and confidence.

All resumes here are synthetic. Each test names the rule it protects.
"""

from __future__ import annotations

import pytest

from app.resume_processing.evidence import (
    MAPPING_REASONS, EVIDENCE_RULES, best_explicit_hit, looks_like_job_title, skill_variants,
)
from app.resume_processing.extractor import get_extractor
from app.resume_processing.matcher import get_matcher
from app.resume_processing.normalizer import get_normalizer
from app.resume_processing.parser import parse_resume_text
from app.resume_processing.scorer import WEIGHTS, get_scorer
from app.resume_processing.service import get_resume_processing_service


BACKEND_RESUME = """Alex Rivera
Senior Backend Developer
alex@example.com

SUMMARY
Backend engineer with 6 years building APIs in Node.js (NestJS, Express) and Go.

SKILLS
Go, Node.js, TypeScript, PostgreSQL, Redis, RabbitMQ, Docker, REST, gRPC

EXPERIENCE
Senior Backend Developer, Example Corp (2021 - Present)
- Optimized PostgreSQL connection pooling, reducing query latency by 40%.
- Designed RabbitMQ consumers for order events processing 2M messages per day.
- Implemented a distributed mutex with Redis to prevent double charging.

Backend Developer, Sample Inc (2018 - 2021)
- Built NestJS services in TypeScript for the billing platform.

PROJECTS
Cron Scheduler
- Built a fault-tolerant cron scheduler across a cluster of 10 nodes.
Order Service
- Built a Go-based order fulfillment service using PostgreSQL and Redis; p99 latency 120 ms.

EDUCATION
B.Sc. Computer Science, Example University, 2018
"""


@pytest.fixture(autouse=True)
def _ai_off(monkeypatch):
    monkeypatch.setenv("RESUME_AI_MODE", "off")


def analyse(text: str, role: str = "Backend Developer"):
    return get_resume_processing_service().process(resume_data=text, role=role)


def by_topic(out, topic):
    for m in list(out.matched_areas) + list(out.partial_matches or []):
        if m.topic == topic:
            return m
    return None


def candidate(text: str):
    return get_extractor().extract(parse_resume_text(text))


def explicit(text: str, skill: str):
    norm = get_normalizer()
    canonical = norm.normalize(skill)
    aliases = set(norm._canonical_to_aliases.get(canonical, set())) | skill_variants(skill)
    return best_explicit_hit(candidate(text), skill, aliases)


def resume(section: str, line: str) -> str:
    return f"Sam Doe\n\n{section.upper()}\n- {line}\n"


# --- 1. False positives ------------------------------------------------------------------------------------

def test_nodes_is_not_nodejs_and_summary_node_is_used():
    m = by_topic(analyse(BACKEND_RESUME), "Node.js")
    assert m is not None
    assert m.section == "Summary" and m.matched_phrase == "Node.js"
    assert "nodes" not in m.evidence


def test_nodes_alone_gives_no_nodejs():
    assert explicit(resume("Projects", "Built a cron scheduler across a cluster of 10 nodes."), "Node.js") is None
    assert explicit(resume("Projects", "Wrote a Node backend for chat."), "Node.js") is not None


@pytest.mark.parametrize("line", [
    "Ready to go live with the release.", "Happy to go the extra mile.", "Known as the go-to person for releases.",
])
def test_ordinary_go_is_not_the_language(line):
    assert explicit(resume("Experience", line), "Go") is None


def test_go_based_project_is_go_evidence():
    hit = explicit(resume("Projects", "Built a Go-based order service with PostgreSQL."), "Go")
    assert hit is not None and hit.section == "projects"


def test_letter_c_is_not_c_language():
    for line in ("Earned grade c in physics.", "Section C of the report.", "Used C# for tooling.", "Wrote C++ code."):
        assert best_explicit_hit(candidate(resume("Experience", line)), "C", {"c"}) is None
    assert best_explicit_hit(candidate(resume("Experience", "Wrote device drivers in C and Python.")), "C", {"c"})


def test_sql_is_not_matched_inside_other_words():
    assert explicit(resume("Experience", "Migrated data from MySQL to NoSQL stores."), "SQL") is None
    assert explicit(resume("Experience", "Wrote SQL reports for finance."), "SQL") is not None


def test_rest_of_the_team_is_not_rest():
    assert explicit(resume("Experience", "Mentored the rest of the team on testing."), "REST API") is None
    assert explicit(resume("Experience", "Built REST endpoints for payments."), "REST API") is not None
    assert explicit(resume("Experience", "Designed RESTful APIs."), "REST API") is not None


def test_java_is_not_javascript():
    assert explicit(resume("Experience", "Built dashboards in JavaScript."), "Java") is None
    assert explicit(resume("Experience", "Built services in Java 17."), "Java") is not None


def test_ordinary_express_is_not_expressjs():
    assert explicit(resume("Experience", "Expressed concerns and express gratitude to clients."), "Express.js") is None
    assert explicit(resume("Experience", "Built REST APIs with Node.js and Express."), "Express.js") is not None


def test_dotnet_needs_the_name():
    assert explicit(resume("Experience", "Increased throughput. Network reliability improved."), ".NET") is None
    assert explicit(resume("Experience", "Built services on .NET 8 with C#."), ".NET") is not None


def test_postgres_is_an_alias_of_postgresql():
    hit = explicit(resume("Experience", "Tuned Postgres indexes for reporting."), "PostgreSQL")
    assert hit is not None and hit.phrase.lower() == "postgres"


def test_typescript_supports_javascript_as_labelled_equivalent():
    out = analyse(BACKEND_RESUME)
    js = by_topic(out, "JavaScript")
    assert js.evidence_type == "equivalent" and js.evidence_class == "equivalent"
    assert js.matched_phrase == "TypeScript" and "requires JavaScript" in js.reason


# --- 2. Job titles -----------------------------------------------------------------------------------------

def test_job_title_alone_does_not_prove_backend_development():
    text = """Pat Lee
Senior Backend Developer

EXPERIENCE
Senior Backend Developer, Example Corp (2020 - Present)
- Mentored new hires and ran weekly planning meetings.
"""
    out = analyse(text)
    m = by_topic(out, "Backend Development")
    assert m is None or m.evidence_class == "partial"
    assert "Backend Development" in out.missing_areas or (m and m.confidence < 0.72)


def test_backend_development_uses_described_work_not_the_title():
    m = by_topic(analyse(BACKEND_RESUME), "Backend Development")
    assert m is not None
    assert "Example Corp" not in m.evidence and m.evidence.startswith("Built NestJS services")


def test_job_title_detector():
    assert looks_like_job_title("Senior Backend Developer")
    assert looks_like_job_title("Senior Backend Developer, Example Corp (2021 - Present)")
    assert not looks_like_job_title("Built NestJS services in TypeScript for the billing platform.")
    assert not looks_like_job_title("Backend engineer with 6 years building APIs")


# --- 3. Evidence classes and practical evidence ---------------------------------------------------------

def test_rest_only_in_skills_is_listed_only():
    m = by_topic(analyse(BACKEND_RESUME), "REST API")
    assert m.section == "Skills" and m.evidence_class == "listed_only"
    assert m.counts_as_practical is False and m.evidence_strength == "listed"


def test_go_in_project_is_direct_practical_evidence():
    m = by_topic(analyse(BACKEND_RESUME), "Go")
    assert m.section == "Projects" and m.evidence_class == "direct" and m.counts_as_practical
    assert "Go-based" in m.evidence


def test_postgresql_in_work_is_equivalent_sql_evidence():
    m = by_topic(analyse(BACKEND_RESUME), "SQL")
    assert m.evidence_class == "equivalent" and m.matched_phrase == "PostgreSQL"
    assert m.section == "Work Experience" and m.counts_as_practical
    assert "SQL database engine" in m.reason


def test_summary_mention_is_not_practical():
    m = by_topic(analyse(BACKEND_RESUME), "Express.js")
    assert m.section == "Summary" and m.counts_as_practical is False and m.evidence_strength == "stated"


def test_grpc_listed_in_skills_does_not_prove_microservices():
    out = analyse(BACKEND_RESUME)
    m = by_topic(out, "Microservices")
    assert m is None or m.evidence_class == "partial"


def test_authentication_and_authorization_absent_are_missing():
    out = analyse(BACKEND_RESUME)
    assert "Authentication" in out.missing_areas and "Authorization" in out.missing_areas


def test_git_missing_is_a_missing_preferred_skill():
    out = analyse(BACKEND_RESUME)
    assert "Git" in out.missing_preferred
    req = get_matcher().match(candidate(BACKEND_RESUME), "Backend Developer").role_profile.raw_role_data["_requirements"]
    assert req["Git"] == "preferred"


def test_supporting_evidence_is_verbatim_resume_text():
    out = analyse(BACKEND_RESUME)
    for m in list(out.matched_areas) + list(out.partial_matches or []):
        assert m.evidence in BACKEND_RESUME or m.evidence.strip() in BACKEND_RESUME
        for s in m.supporting_evidence:
            assert s["quote"].strip() in BACKEND_RESUME


def test_repeated_mentions_do_not_inflate_the_score():
    once = analyse(BACKEND_RESUME).role_match_score
    repeated = analyse(BACKEND_RESUME + "\nADDITIONAL\n- Used Redis. Used Redis. Used Redis with Go and Go.\n")
    assert repeated.role_match_score <= once + 0.5


# --- 4. Mappings ---------------------------------------------------------------------------------------------

def test_every_reviewed_mapping_has_a_reason():
    for concept, rule in EVIDENCE_RULES.items():
        for kind in ("equivalent", "implied"):
            if rule.get(kind):
                assert MAPPING_REASONS.get(concept, {}).get(kind), f"{concept}/{kind} has no recorded reason"


def test_job_titles_are_never_equivalent_evidence():
    for concept, rule in EVIDENCE_RULES.items():
        for phrase, _ in rule.get("equivalent", []):
            assert not looks_like_job_title(phrase.title()), f"{concept}: '{phrase}' is a job title"


# --- 5. Scoring formula, confidence ---------------------------------------------------------------------------

def test_role_match_formula_is_reproducible():
    match = get_matcher().match(candidate(BACKEND_RESUME), "Backend Developer")
    score, _breakdown, d = get_scorer().compute(match)
    expected = (WEIGHTS["required"] * d.required_coverage + WEIGHTS["preferred"] * d.preferred_coverage
                + WEIGHTS["practical"] * d.practical_evidence)
    assert abs(score - expected) <= 0.15          # inputs are displayed rounded to 0.1
    assert 0.0 <= score <= 100.0


def test_project_and_work_split_add_up_to_practical_evidence():
    match = get_matcher().match(candidate(BACKEND_RESUME), "Backend Developer")
    _score, b, d = get_scorer().compute(match)
    assert abs((b.project_experience + b.relevant_experience) - d.practical_evidence) <= 0.2


def test_missing_skills_earn_nothing_and_listed_only_earns_no_practical_credit():
    text = "Sam Doe\n\nSKILLS\nGo, PostgreSQL, Redis, Docker\n"
    out = analyse(text)
    assert out.practical_evidence == 0.0
    assert out.required_coverage > 0.0


def test_match_confidence_is_separate_from_section_strength():
    m = by_topic(analyse(BACKEND_RESUME), "Docker")
    assert m.evidence_class == "listed_only"
    assert m.match_confidence >= 0.95           # it certainly says Docker ...
    assert m.confidence < 0.8                   # ... but listing it is weak evidence


def test_resume_completeness_is_not_part_of_role_match():
    out = analyse(BACKEND_RESUME)
    without_education = analyse(BACKEND_RESUME.split("EDUCATION")[0])
    assert out.resume_completeness > without_education.resume_completeness
    assert out.role_match_score == without_education.role_match_score


# --- Regression tests for the five must-fix bugs found in the final review (2026-11-29) ---------------------------

def _units(text):
    from app.resume_processing.evidence import iter_resume_units
    return [(s, t) for s, _src, t in iter_resume_units(candidate(text))]


def test_bug1_headerless_experience_bullet_stays_evidence():
    units = _units("Sam Doe\n\nEXPERIENCE\nBuilt a payment service in Go with PostgreSQL and Kafka.\n")
    assert any("payment service in Go" in t for _s, t in units)
    hit = explicit("Sam Doe\n\nEXPERIENCE\nBuilt a payment service in Go with PostgreSQL and Kafka.\n", "PostgreSQL")
    assert hit is not None


@pytest.mark.parametrize("line", [
    "Backend engineer at Acme building microservices in Go",
    "Pair-programmed alongside senior engineers, shipping Kafka consumers",
    "Supported data scientists - migrating Spark jobs to Airflow",
    "Onboarded new engineers | wrote Terraform modules for AWS",
    "Data Engineer - Kafka, Spark, Airflow",
])
def test_bug2_work_lines_are_not_job_titles(line):
    assert not looks_like_job_title(line)


@pytest.mark.parametrize("line", [
    "Senior Backend Developer", "Senior Backend Developer, Example Corp (2021 - Present)",
    "Software Engineer at Example Inc", "Lead Data Scientist | Example Labs | 2019-2022",
])
def test_bug2_real_titles_still_detected(line):
    assert looks_like_job_title(line)


@pytest.mark.parametrize("line", ["Scored grade C in Physics, chemistry", "Plan C put me in charge",
                                  "Moved Section C of the CI/CD runbook"])
def test_bug5_letter_c_in_ordinary_text(line):
    assert best_explicit_hit(candidate(resume("Experience", line)), "C", {"c"}) is None


@pytest.mark.parametrize("line", ["Worked at American Express, London", "Express interest early, then follow up"])
def test_bug5_express_in_ordinary_text(line):
    assert explicit(resume("Experience", line), "Express.js") is None


def test_bug5_real_c_and_express_still_match():
    assert best_explicit_hit(candidate(resume("Experience", "Wrote firmware in C for microcontrollers.")), "C", {"c"})
    assert explicit(resume("Experience", "Built REST APIs with Node.js and Express."), "Express.js") is not None
