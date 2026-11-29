"""Run a command against the Supabase *direct* Postgres host derived from backend/.env.

Why this exists: if the Supavisor pooler in ``DATABASE_URL`` rejects the project (``TENANT_NOT_FOUND``) while
the direct host ``db.<project-ref>.supabase.co`` works, this wrapper lets you migrate, import, test and run the
backend against the real Supabase database without editing ``.env``.

It reads ``SUPABASE_URL`` (for the project ref) and the password from ``DIRECT_URL``/``DATABASE_URL``, builds
``postgresql+asyncpg://postgres:<password>@db.<ref>.supabase.co:5432/postgres``, puts it in the child process
environment as ``DATABASE_URL`` and ``DIRECT_URL``, and forces ``DB_FALLBACK_TO_SQLITE=false`` so the child can
never silently use SQLite. Nothing is printed except the project-ref prefix; ``.env`` is never modified.

    python scripts/with_supabase_direct.py python -m alembic upgrade head
    python scripts/with_supabase_direct.py python scripts/import_datasets.py --apply
    python scripts/with_supabase_direct.py python -m uvicorn main:app --host 127.0.0.1 --port 8000

The direct host is IPv6-only on Supabase's free tier; it works only where IPv6 is available.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

BACKEND = Path(__file__).resolve().parents[1]


def direct_url() -> tuple[str, str]:
    from dotenv import dotenv_values

    env = {**dotenv_values(BACKEND / ".env"), **{k: v for k, v in os.environ.items() if k.startswith(("SUPABASE_", "DIRECT_", "DATABASE_"))}}
    ref = (urlparse(env.get("SUPABASE_URL") or "").hostname or "").split(".")[0]
    if not ref:
        raise SystemExit("SUPABASE_URL is not set in backend/.env")
    for key in ("DIRECT_URL", "DATABASE_URL"):
        raw = env.get(key) or ""
        parsed = urlparse(raw.replace("postgresql+asyncpg", "postgresql"))
        if parsed.password:
            password = unquote(parsed.password)
            break
    else:
        raise SystemExit("No database password found in DIRECT_URL or DATABASE_URL")
    # Fault-injection tests route through scripts/tcp_fault_proxy.py: SUPABASE_DB_HOST_OVERRIDE=127.0.0.1:65432
    host = os.getenv("SUPABASE_DB_HOST_OVERRIDE") or f"db.{ref}.supabase.co:5432"
    return f"postgresql+asyncpg://postgres:{quote(password, safe='')}@{host}/postgres", ref


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    url, ref = direct_url()
    child_env = dict(os.environ, DATABASE_URL=url, DIRECT_URL=url, DB_FALLBACK_TO_SQLITE="false",
                     INTERVIEWMIND_DB_TARGET="supabase_direct")
    print(f"[with_supabase_direct] target: Supabase project {ref[:4]}… (direct host, SQLite fallback disabled)", flush=True)
    return subprocess.call(sys.argv[1:], cwd=BACKEND, env=child_env)


if __name__ == "__main__":
    sys.exit(main())
