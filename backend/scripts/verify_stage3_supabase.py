"""Read-only verification of the Stage 3 coding catalogue in the configured database (Supabase).

    python scripts/verify_stage3_supabase.py

Checks: migration head, active v2 problems and their tests/solutions/topics, retired legacy rows, per-role
coverage, RLS on Stage 3 tables, that the Supabase REST API (publishable key) cannot read hidden tests or
reference solutions, and that the runtime catalogue loads from the database. Never prints secrets.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

import httpx  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import get_async_db_url  # noqa: E402

QUERIES = {
    "alembic_version": "select version_num from alembic_version",
    "problems_by_status_format": "select status, format_version, count(*) from coding_problems group by 1, 2 order by 1, 2",
    "active_v2_by_kind": "select kind, count(*) from coding_problems where status='active' and format_version=2 group by 1 order by 1",
    "active_by_difficulty": "select difficulty, count(*) from coding_problems where status='active' group by 1 order by 1",
    "active_by_source": "select source_id, license, count(*) from coding_problems where status='active' group by 1, 2 order by 3 desc",
    "tests_by_visibility": "select t.visibility, count(*) from coding_test_cases t join coding_problems p on p.id=t.problem_id where p.status='active' group by 1",
    "problems_without_hidden_tests": "select count(*) from coding_problems p where status='active' and (select count(*) from coding_test_cases t where t.problem_id=p.id and t.visibility='hidden') < 3",
    "problems_without_reference": "select count(*) from coding_problems p where status='active' and format_version=2 and not exists (select 1 from coding_reference_solutions r where r.problem_id=p.id and r.verification_status='passed')",
    "reference_solutions_by_language": "select language, verification_status, count(*) from coding_reference_solutions group by 1, 2 order by 3 desc",
    "retired_legacy": "select id from coding_problems where status='inactive' order by id",
    "per_role_active_problems": "select r.role_id, count(*) from coding_problem_roles r join coding_problems p on p.id=r.problem_id where p.status='active' group by 1 order by 2 desc",
    "role_blueprint_rows": "select role_id, count(*) from role_coding_topics group by 1 order by 1",
    "coding_topics": "select count(*) from coding_topics",
    "rls_stage3": "select relname, relrowsecurity from pg_class where relname in ('coding_problems','coding_test_cases','coding_reference_solutions','coding_sessions','coding_submissions','coding_execution_results','coding_evaluation_results','role_coding_topics','coding_topics','code_execution_usage') order by 1",
    "anon_privileges_on_stage3": "select table_name, privilege_type from information_schema.role_table_grants where grantee in ('anon','authenticated') and table_name in ('coding_test_cases','coding_reference_solutions','coding_sessions','coding_submissions') order by 1",
}


async def main() -> int:
    engine = create_async_engine(get_async_db_url(settings.DATABASE_URL), connect_args={"statement_cache_size": 0})
    out = {}
    async with engine.connect() as conn:
        for name, q in QUERIES.items():
            out[name] = [list(r) for r in (await conn.execute(text(q))).all()]
    from app.data.catalog import load_catalog

    catalog = await load_catalog(engine, "database")
    out["runtime_catalogue"] = {"coding_problems": len(catalog.coding_problems), "coding_topics": len(catalog.coding_topics),
                                "roles_with_blueprints": len(catalog.role_coding_topics),
                                "missing_optional_tables": catalog.missing_optional_tables}
    await engine.dispose()

    rest = {}
    if settings.SUPABASE_URL and settings.SUPABASE_PUBLISHABLE_KEY:
        headers = {"apikey": settings.SUPABASE_PUBLISHABLE_KEY, "Authorization": f"Bearer {settings.SUPABASE_PUBLISHABLE_KEY}"}
        for table in ("coding_test_cases", "coding_reference_solutions", "coding_problems", "coding_sessions"):
            r = httpx.get(f"{settings.SUPABASE_URL.rstrip('/')}/rest/v1/{table}?select=*&limit=1", headers=headers, timeout=20)
            body = r.text[:120]
            rest[table] = {"status": r.status_code, "rows_returned": (len(r.json()) if r.status_code == 200 else None),
                           "note": body if r.status_code != 200 else None}
    out["public_rest_api_with_publishable_key"] = rest
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
