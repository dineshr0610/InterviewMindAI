"""Integration tests against the REAL Supabase PostgreSQL database.

Skipped unless SUPABASE_INTEGRATION=1 and DATABASE_URL points at PostgreSQL. Run them with:

    $env:SUPABASE_INTEGRATION = "1"
    python scripts/with_supabase_direct.py python -m pytest tests/test_supabase_integration.py -v

They only read, except the idempotency test, which runs the importer inside a transaction that is rolled back.
"""

from __future__ import annotations

import asyncio
import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.database import get_async_db_url

RUN = os.getenv("SUPABASE_INTEGRATION") == "1" and settings.DATABASE_URL.startswith("postgres")
pytestmark = [
    pytest.mark.supabase_integration,
    pytest.mark.skipif(not RUN, reason="set SUPABASE_INTEGRATION=1 and point DATABASE_URL at Supabase"),
]

ROLES = {
    "frontend_developer", "backend_developer", "full_stack_developer", "python_developer", "java_developer",
    "data_analyst", "machine_learning_engineer", "ai_engineer", "database_developer", "devops_cloud_engineer",
}


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


async def _query(sql: str, **params):
    engine = create_async_engine(get_async_db_url(settings.DATABASE_URL))
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql), params)).all()
    finally:
        await engine.dispose()


def q(sql: str, **params):
    return _run(_query(sql, **params))


def test_connection_is_supabase_postgres():
    (db, version, user), = q("select current_database(), version(), current_user")
    assert db == "postgres" and version.startswith("PostgreSQL") and user == "postgres"
    assert q("select count(*) from pg_namespace where nspname in ('auth','storage','vault')")[0][0] == 3  # Supabase schemas


def test_migrations_at_head():
    from pathlib import Path

    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    head = ScriptDirectory.from_config(cfg).get_current_head()
    assert [r[0] for r in q("select version_num from alembic_version")] == [head]


def test_every_public_table_has_rls_and_no_api_role_grants():
    no_rls = q("""select c.relname from pg_class c join pg_namespace n on n.oid=c.relnamespace
                  where n.nspname='public' and c.relkind='r' and not c.relrowsecurity""")
    assert no_rls == [], f"tables without RLS: {no_rls}"
    grants = q("""select table_name, grantee, privilege_type from information_schema.role_table_grants
                  where table_schema='public' and grantee in ('anon','authenticated')""")
    assert grants == [], f"API roles still have table privileges: {grants[:10]}"
    exposed = q("""select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace
                   where n.nspname='public' and p.proname in
                   ('match_document_embeddings','match_document_embeddings_filtered','test_document_similarity')
                   and has_function_privilege('anon', p.oid, 'execute')""")
    assert exposed == [], f"legacy RPC functions callable by anon: {exposed}"


def test_all_ten_roles_have_complete_core_coverage():
    rows = q("""select r.id,
                (select count(*) from role_skills s where s.role_id=r.id and s.requirement='required'),
                (select count(*) from technical_questions t where t.role_id=r.id and t.status='active'),
                (select count(distinct t.difficulty) from technical_questions t where t.role_id=r.id),
                (select count(*) from question_reference_answers a join technical_questions t on t.id=a.question_id where t.role_id=r.id),
                (select count(*) from coding_problem_roles p where p.role_id=r.id)
                from job_roles r""")
    assert {r[0] for r in rows} == ROLES
    for rid, required, questions, difficulties, answers, coding in rows:
        assert required >= 10 and questions >= 200 and difficulties == 3 and answers > 0 and coding >= 3, rid


def test_referential_integrity_and_no_duplicates():
    assert q("select count(*) from (select role_id, content_hash from technical_questions group by 1,2 having count(*)>1) d")[0][0] == 0
    assert q("select count(*) from question_skills qs left join skills s on s.id=qs.skill_id where s.id is null")[0][0] == 0
    assert q("select count(*) from coding_test_cases t left join coding_problems p on p.id=t.problem_id where p.id is null")[0][0] == 0
    # every coding problem has public examples AND hidden tests, and a skill link
    rows = q("""select p.id,
                sum(case when t.visibility='example' then 1 else 0 end), sum(case when t.visibility='hidden' then 1 else 0 end),
                (select count(*) from coding_problem_skills s where s.problem_id=p.id)
                from coding_problems p join coding_test_cases t on t.problem_id=p.id group by p.id""")
    assert len(rows) == q("select count(*) from coding_problems")[0][0]
    assert all(ex > 0 and hid > 0 and sk > 0 for _, ex, hid, sk in rows)


def test_ai_drafts_are_never_marked_verified():
    assert q("select count(*) from question_reference_answers where verification_status in ('verified','reviewed')")[0][0] == 0
    drafts = q("""select count(*) from question_reference_answers a join technical_questions t on t.id=a.question_id
                  where t.provenance='Antigravity_Internal_Knowledge' and a.verification_status<>'ai_generated_draft'""")
    assert drafts[0][0] == 0
    # quarantined records live only in the review queue
    assert q("select count(*) from dataset_review_queue where reason like 'v3_quarantine%'")[0][0] > 0
    assert q("""select count(*) from technical_questions t join dataset_review_queue r
                on r.record_key=t.id and r.reason like 'v3_quarantine%'""")[0][0] == 0


def test_import_is_idempotent_against_supabase():
    from app.data.bundle import build_bundle
    from app.data.importer import import_bundle

    async def plan():
        engine = create_async_engine(get_async_db_url(settings.DATABASE_URL))
        try:
            return await import_bundle(engine, build_bundle(), commit=False)
        finally:
            await engine.dispose()

    results = _run(plan())
    assert results.get("rolled_back") is True
    changes = {k: (v["inserted"], v.get("updated", 0)) for k, v in results.items()
               if isinstance(v, dict) and (v.get("inserted") or v.get("updated"))}
    assert changes == {}, f"re-import would change: {changes}"


def test_runtime_catalogue_loads_from_supabase_and_hides_hidden_tests():
    from app.data.catalog import load_catalog
    from app.domain.coding import public_problem_view

    async def load():
        engine = create_async_engine(get_async_db_url(settings.DATABASE_URL))
        try:
            return await load_catalog(engine, "database")
        finally:
            await engine.dispose()

    cat = _run(load())
    assert cat.source == "database" and cat.missing_optional_tables == []
    assert set(cat.roles) == ROLES and cat.counts["questions"] >= 3000
    assert all(cat.role_requirements(r)["required"] for r in ROLES)
    for problem in cat.coding_problems:
        view = public_problem_view(problem)
        assert "hidden_tests" not in view and "reference_solution_code" not in view
        assert problem["skills"], problem["id"]
    assert any(tp["skills"] for tp in cat.training_topics)
