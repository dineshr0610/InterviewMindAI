"""Explicit database selection (DATABASE_BACKEND). Each case runs in a fresh interpreter: the engine is built at import."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
PG = "postgresql://user:SECRETPW@db.example.invalid:5432/app"


def _run(env_extra: dict, code: str):
    env = {**os.environ, "DATABASE_URL": "", "DIRECT_URL": "", **env_extra}
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=120)


def test_sqlite_mode_ignores_database_url_and_hides_credentials():
    out = _run({"DATABASE_BACKEND": "sqlite", "DATABASE_URL": PG, "SQLITE_FALLBACK_URL": "sqlite+aiosqlite:///./x.db"},
               "import json;from app.core import database as d;print(json.dumps([d.db_url, d.describe_target()]))")
    assert out.returncode == 0, out.stderr[-400:]
    url, target = json.loads(out.stdout.strip().splitlines()[-1])
    assert url.startswith("sqlite+aiosqlite") and target == {"driver": "sqlite", "host": "local file"}


def test_postgres_target_description_never_contains_password():
    out = _run({"DATABASE_BACKEND": "postgres", "DATABASE_URL": PG},
               "import json;from app.core import database as d;print(json.dumps(d.describe_target()))")
    assert out.returncode == 0, out.stderr[-400:]
    assert "SECRETPW" not in out.stdout and "db.example.invalid" in out.stdout


def test_postgres_mode_rejects_a_sqlite_url_and_unknown_modes_fail_loudly():
    bad = _run({"DATABASE_BACKEND": "postgres", "DATABASE_URL": "sqlite:///x.db"}, "from app.core import database")
    assert bad.returncode != 0 and "not a PostgreSQL URL" in bad.stderr
    bad = _run({"DATABASE_BACKEND": "mongo"}, "from app.core import database")
    assert bad.returncode != 0 and "DATABASE_BACKEND must be" in bad.stderr


def test_postgres_mode_never_falls_back_to_sqlite():
    code = ("import asyncio;from app.core import database as d\n"
            "try: asyncio.run(d.init_db())\nexcept Exception as e: print('RAISED', type(e).__name__)\n"
            "print('FALLBACK', d.using_fallback_db)")
    out = _run({"DATABASE_BACKEND": "postgres", "DATABASE_URL": "postgresql://u:p@127.0.0.1:1/x",
                "DB_FALLBACK_TO_SQLITE": "true"}, code)
    assert "RAISED" in out.stdout and "FALLBACK False" in out.stdout, out.stdout + out.stderr[-300:]
