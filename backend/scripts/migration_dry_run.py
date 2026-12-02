"""Execute an Alembic migration's upgrade() inside a transaction on the configured database, then ROLL BACK.

    python scripts/migration_dry_run.py 010_stage3_coding_round

PostgreSQL DDL is transactional, so this proves the migration applies cleanly to the real schema without
changing anything. Secrets are never printed.
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402
from sqlalchemy import inspect, text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import get_async_db_url  # noqa: E402


def load(revision: str):
    path = next((BACKEND / "alembic" / "versions").glob(f"{revision}*.py"))
    spec = importlib.util.spec_from_file_location(revision, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def main(revision: str) -> int:
    module = load(revision)
    engine = create_async_engine(get_async_db_url(settings.DIRECT_URL or settings.DATABASE_URL),
                                 connect_args={"statement_cache_size": 0})
    async with engine.connect() as conn:
        trans = await conn.begin()
        try:
            def run(sync_conn):
                before = set(inspect(sync_conn).get_table_names())
                ctx = MigrationContext.configure(sync_conn)
                with Operations.context(ctx):
                    module.upgrade()
                insp = inspect(sync_conn)
                after = set(insp.get_table_names())
                cols = [c["name"] for c in insp.get_columns("coding_problems")]
                return sorted(after - before), cols

            new_tables, cols = await conn.run_sync(run)
            rls = (await conn.execute(text(
                "select relname, relrowsecurity from pg_class where relname = any(:t)"), {"t": new_tables})).all()
            print("upgrade() succeeded inside the transaction")
            print("new tables:", new_tables)
            print("coding_problems columns:", len(cols), cols[-17:])
            print("RLS enabled:", {r[0]: r[1] for r in rls})
        finally:
            await trans.rollback()
            print("ROLLED BACK - no changes were kept")
    await engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "010_stage3_coding_round")))
