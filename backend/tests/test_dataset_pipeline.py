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
