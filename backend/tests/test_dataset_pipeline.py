"""Canonical dataset pipeline: import idempotency, verification, DB-loaded catalogue, honest failures.

These run against real SQLite database files. PostgreSQL/Supabase execution is not covered here
(no server available in this environment); the PostgreSQL DDL is validated statically instead.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import create_async_engine

from app.data.bundle import build_bundle
from app.data.catalog import CatalogUnavailable, get_catalog, load_catalog, set_catalog
from app.data.importer import import_bundle, verify_import
from app.models import catalog as m

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def bundle():
    return build_bundle()


@pytest.fixture
async def engine(tmp_path):
    eng = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'catalog.db'}")
    yield eng
    await eng.dispose()


async def test_import_is_idempotent_and_verified(engine, bundle):
    first = await import_bundle(engine, bundle, create_tables=True)
    assert first["technical_questions"]["inserted"] == len(bundle.tables["technical_questions"])
    second = await import_bundle(engine, bundle, create_tables=True)
    for name, stats in second.items():
        if isinstance(stats, dict) and "inserted" in stats:
            assert stats["inserted"] == 0, name
            assert stats.get("updated", 0) == 0, name
    assert first["dataset_version_id"] == second["dataset_version_id"]
    checks = await verify_import(engine, bundle)
    assert checks["ok"], checks["problems"]
    assert checks["duplicate_question_groups"] == 0 and checks["orphan_questions"] == 0
    assert all(c["questions"] and c["coding_problems"] and c["skills"] for c in checks["role_coverage"].values())
    assert len(checks["role_coverage"]) == 10


async def test_better_verified_record_is_not_overwritten(engine, bundle):
    await import_bundle(engine, bundle, create_tables=True)
    q = bundle.tables["technical_questions"][0]
    async with engine.begin() as conn:
        await conn.execute(update(m.TechnicalQuestion.__table__).where(m.TechnicalQuestion.__table__.c.id == q["id"])
                           .values(verification_status="verified", question=q["question"] + " (reviewed)", record_hash="x"))
    result = await import_bundle(engine, bundle, create_tables=True)
    assert result["technical_questions"]["skipped"] == 1
    loaded = await load_catalog(engine, "local_sqlite")
    reviewed = next(x for x in loaded.questions if x["id"] == q["id"])
    assert reviewed["question"].endswith("(reviewed)")


async def test_runtime_catalogue_from_database_serves_all_stages(engine, bundle):
    await import_bundle(engine, bundle, create_tables=True)
    catalog = await load_catalog(engine, "local_sqlite")
    assert catalog.source == "local_sqlite" and catalog.dataset_version == bundle.version
    assert catalog.counts["questions"] == len(bundle.tables["technical_questions"])
    set_catalog(catalog)

    from ai_engine.services.question_bank_service import QuestionBankService
    from app.domain import coding
    from app.domain.roles import list_roles, resolve_role
    from app.domain.training_plan import load_topics
    from app.resume_processing.service import get_resume_processing_service

    assert len(list_roles()) == 10
    assert resolve_role("Machine Learning Engineer")["id"] == "machine_learning_engineer"
    bank = QuestionBankService.get_instance()
    assert bank.retrieve_candidates("Backend Developer", search_query="postgresql index", limit=3)
    problem = coding.select_coding_problem("java_developer")
    assert "hidden_test_count" in coding.public_problem_view(problem)
    assert load_topics()
    out = get_resume_processing_service().process(
        resume_data="Backend engineer. Built REST APIs with Django and PostgreSQL; Kafka consumers.",
        role="Backend Developer",
    )
    assert out.role_match_score > 0


async def test_empty_database_is_reported_not_papered_over(engine):
    with pytest.raises(CatalogUnavailable):
        await load_catalog(engine, "database")  # no tables at all
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: m.DatasetVersion.metadata.create_all(c, tables=[t.__table__ for t in m.CATALOG_TABLES]))
    with pytest.raises(CatalogUnavailable, match="no imported dataset"):
        await load_catalog(engine, "database")  # tables but no data


async def test_api_returns_503_when_dataset_unavailable():
    from httpx import ASGITransport, AsyncClient

    from main import app

    set_catalog(None, "The database has no imported dataset.")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/interview/roles")
        health = (await client.get("/api/health")).json()
    assert resp.status_code == 503 and resp.json()["error_code"] == "DATASET_UNAVAILABLE"
    assert health["checks"]["dataset"] == "unavailable" and health["status"] == "degraded"
    with pytest.raises(CatalogUnavailable):
        get_catalog()


def test_migration_005_renders_valid_postgres_ddl_without_alters():
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", "url=postgresql+asyncpg://offline:offline@localhost/offline",
         "upgrade", "004_assessment_extensions:005_canonical_dataset_catalog", "--sql"],
        cwd=BACKEND, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr[-500:]
    sql = result.stdout
    assert sql.count("CREATE TABLE") == 15
    assert "ALTER TABLE" not in sql and "DROP" not in sql
    for constraint in ("uq_question_role_content", "ck_question_difficulty", "ck_test_visibility", "uq_review_item"):
        assert constraint in sql


async def test_plan_mode_reports_changes_without_writing(engine, bundle):
    planned = await import_bundle(engine, bundle, create_tables=True, commit=False)
    assert planned["rolled_back"] is True and planned["technical_questions"]["inserted"] == len(bundle.tables["technical_questions"])
    async with engine.connect() as conn:
        from sqlalchemy import func, select
        assert (await conn.execute(select(func.count()).select_from(m.TechnicalQuestion.__table__))).scalar_one() == 0
    await import_bundle(engine, bundle, create_tables=True)
    again = await import_bundle(engine, bundle, commit=False)
    assert all(not (v.get("inserted") or v.get("updated")) for v in again.values() if isinstance(v, dict))


async def test_skill_links_for_coding_training_and_provenance(engine, bundle):
    t = bundle.tables
    assert {p["id"] for p in t["coding_problems"]} == {l["problem_id"] for l in t["coding_problem_skills"]}
    assert all(s["trust_level"] in {"ai_generated", "public_derived", "project_curated", "unknown"} for s in t["dataset_sources"])
    ai = next(s for s in t["dataset_sources"] if s["provenance"] == "Antigravity_Internal_Knowledge")
    assert ai["trust_level"] == "ai_generated"
    await import_bundle(engine, bundle, create_tables=True)
    catalog = await load_catalog(engine, "local_sqlite")
    assert catalog.missing_optional_tables == []
    set_catalog(catalog)
    from app.domain.training_plan import match_topic

    assert match_topic("Kubernetes")["id"] == "kubernetes"          # via training_topic_skills
    assert match_topic("Containerization")["id"] == "docker"        # curated link, no alias match
    assert all(p["skills"] for p in catalog.coding_problems)


def test_migrations_006_007_render_rls_and_lockdown():
    root = Path(__file__).resolve().parents[1]
    out = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", "url=postgresql+asyncpg://u:p@localhost/x", "upgrade",
         "005_canonical_dataset_catalog:007_lock_down_public_schema", "--sql"],
        cwd=root, capture_output=True, text=True, check=True,
    ).stdout
    assert out.count("CREATE TABLE") == 3 and "DROP TABLE" not in out
    assert "ENABLE ROW LEVEL SECURITY" in out and "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon" in out


def test_stage3_migrations_render_without_drops_and_lock_down_new_tables():
    root = Path(__file__).resolve().parents[1]
    out = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", "url=postgresql+asyncpg://u:p@localhost/x", "upgrade",
         "007_lock_down_public_schema:head", "--sql"],
        cwd=root, capture_output=True, text=True, check=True,
    ).stdout
    assert "DROP TABLE" not in out and "DROP COLUMN" not in out
    for table in ("coding_sessions", "coding_submissions", "coding_execution_results", "coding_evaluation_results",
                  "coding_reference_solutions", "role_coding_topics", "code_execution_usage"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in out, table
    assert "ENABLE ROW LEVEL SECURITY" in out and "REVOKE ALL ON public.%I FROM anon, authenticated" in out
    assert "uq_coding_sessions_one_active" in out and "WHERE status = 'active'" in out


async def test_link_table_changes_are_updated_not_reported_unchanged(engine, bundle):
    import copy

    from sqlalchemy import select

    await import_bundle(engine, bundle, create_tables=True)
    changed = copy.deepcopy(bundle)
    rs = next(r for r in changed.tables["role_skills"] if r["alternative_group"])
    rs["requirement"], rs["alternative_group"], rs["group_min"] = "preferred", None, None
    tc = changed.tables["coding_test_cases"][0]
    tc["expected"] = ["changed"]
    res = await import_bundle(engine, changed)
    assert res["role_skills"]["updated"] == 1 and res["coding_test_cases"]["updated"] == 1
    t = m.RoleSkill.__table__
    async with engine.connect() as conn:
        row = (await conn.execute(select(t.c.requirement, t.c.alternative_group).where(
            (t.c.role_id == rs["role_id"]) & (t.c.skill_id == rs["skill_id"])))).one()
    assert tuple(row) == ("preferred", None)
    again = await import_bundle(engine, changed, commit=False)
    assert again["role_skills"]["updated"] == 0 and again["coding_test_cases"]["updated"] == 0


async def test_failed_startup_load_is_retried_until_it_succeeds(monkeypatch):
    import main

    results = iter([False, False, True])
    calls = []

    async def fake_load():
        calls.append(1)
        return next(results)

    monkeypatch.setattr(main, "DATASET_RETRY_INITIAL_SECONDS", 0.001)
    monkeypatch.setattr(main, "_load_dataset_catalog", fake_load)
    monkeypatch.setattr(main, "_start_local_ai", lambda: calls.append("ai"))
    await main._retry_dataset_catalog()
    assert calls == [1, 1, 1, "ai"]
    assert main.catalog_retry_state["attempts"] == 3 and main.catalog_retry_state["active"] is False


def test_backoff_is_exponential_and_bounded():
    import itertools

    import main

    delays = list(itertools.islice(main._backoff_delays(), 9))
    nominal = [5, 10, 20, 40, 80, 160, 300, 300, 300]
    assert all(0.9 * n <= d <= 1.1 * n for d, n in zip(delays, nominal))


async def test_only_one_retry_task_runs(monkeypatch):
    import asyncio

    import main

    started = []

    async def slow_retry():
        started.append(1)
        await asyncio.sleep(10)

    monkeypatch.setattr(main, "_retry_dataset_catalog", slow_retry)
    main._ensure_catalog_retry()
    main._ensure_catalog_retry()
    main._ensure_catalog_retry()
    await asyncio.sleep(0.01)
    assert started == [1]
    await main._stop_catalog_retry()
    assert main._catalog_retry_task is None


async def test_failed_load_never_publishes_a_partial_catalogue(tmp_path, bundle):
    """A database that breaks mid-load must leave the previous state (no catalogue), never a half one."""
    from app.data.catalog import catalog_status

    eng = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'partial.db'}")
    await import_bundle(eng, bundle, create_tables=True)
    async with eng.begin() as conn:
        from sqlalchemy import text

        await conn.execute(text("DROP TABLE training_resources"))   # a table needed late in the load
    set_catalog(None, "previous failure")
    with pytest.raises(CatalogUnavailable):
        await load_catalog(eng, "database")
    assert catalog_status()["loaded"] is False
    await eng.dispose()


async def test_health_reports_separate_checks_when_ollama_is_down(async_client, monkeypatch):
    """Real shape of OllamaClient.health() when the server is unreachable: model names are plain strings."""
    from ai_engine.providers import ollama_client

    class Down:
        config = ollama_client.OllamaConfig()

        def health(self):
            return {"status": "unavailable", "error": "connection refused",
                    "models": {"chat_model": "qwen3:4b", "fallback_chat_model": "qwen3:1.7b"}}

    ollama_client.set_ollama_client(Down())
    res = await async_client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert set(body["checks"]) >= {"database", "ai_provider", "dataset", "resume_ai"}
    assert body["database"]["status"] in ("ok", "unreachable") and "kind" in body["database"]
    assert body["checks"]["ai_provider"] != "ok" and body["status"] == "degraded"
    assert body["checks"]["resume_ai"] in ("unavailable", "off") and body["resume_ai"]["model"] == "qwen3:4b"


async def test_connection_level_db_errors_return_503_database_unavailable(async_client, monkeypatch):
    """asyncpg raises ConnectionRefusedError / gaierror before SQLAlchemy wraps them; clients still get a clear 503."""
    import socket

    from app.services import interview_service as svc

    for exc in (ConnectionRefusedError("refused"), socket.gaierror(11001, "getaddrinfo failed")):
        async def boom(*args, _exc=exc, **kwargs):
            raise _exc

        monkeypatch.setattr(svc.InterviewService, "start_interview", boom)
        res = await async_client.post("/api/interview/start", json={
            "candidate_name": "Test Candidate", "role": "Backend Developer", "topic": "Backend Development", "difficulty": "Medium"})
        assert res.status_code == 503 and res.json()["error_code"] == "DATABASE_UNAVAILABLE"


def test_catalog_failure_messages_distinguish_connection_from_missing_data():
    from app.data.catalog import _describe_load_failure as describe

    timeout = describe(TimeoutError(), "database")
    assert "Cannot connect" in timeout and "alembic" not in timeout and "import_datasets" not in timeout
    missing = describe(RuntimeError('relation "job_roles" does not exist'), "database")
    assert "catalogue tables are missing" in missing and "alembic upgrade head" in missing
    denied = describe(RuntimeError("permission denied for table job_roles"), "database")
    assert "may not read" in denied and "alembic" not in denied
    assert "postgresql://" not in timeout
