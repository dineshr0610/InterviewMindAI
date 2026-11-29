"""Read-only Supabase connectivity and inventory check. Never prints secrets.

    python scripts/supabase_check.py            # human-readable
    python scripts/supabase_check.py --json     # machine-readable (used by reports)

Checks: DNS, REST reachability with the secret key, Postgres login via DATABASE_URL,
extensions (vector), public tables with row counts, and the document_embeddings columns.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parent.parent
ENV = dotenv_values(BACKEND / ".env")


def scrub(text: str) -> str:
    out = str(text)
    for key in ("DATABASE_URL", "DIRECT_URL", "SUPABASE_SECRET_KEY", "SUPABASE_PUBLISHABLE_KEY"):
        value = ENV.get(key)
        if value:
            out = out.replace(value, f"<{key}>")
    return re.sub(r"(postgres(?:ql)?://[^:]+:)[^@]+@", r"\1***@", out)


def check_dns(host: str) -> dict:
    try:
        return {"ok": True, "addresses": len({a[4][0] for a in socket.getaddrinfo(host, 443)})}
    except OSError as exc:
        return {"ok": False, "category": "DNS", "error": scrub(exc)}


def check_rest() -> dict:
    import httpx

    url, key = (ENV.get("SUPABASE_URL") or "").rstrip("/"), ENV.get("SUPABASE_SECRET_KEY") or ""
    if not url or not key:
        return {"ok": False, "category": "CONFIG", "error": "SUPABASE_URL or SUPABASE_SECRET_KEY missing"}
    try:
        r = httpx.get(url + "/rest/v1/", headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=15)
    except httpx.HTTPError as exc:
        return {"ok": False, "category": "NETWORK", "error": scrub(type(exc).__name__ + ": " + str(exc))}
    category = {401: "AUTH", 403: "PERMISSION"}.get(r.status_code)
    return {"ok": r.status_code == 200, "status": r.status_code, **({"category": category} if category else {})}


async def check_db() -> dict:
    import asyncpg

    dsn = (ENV.get("DATABASE_URL") or "").replace("postgresql+asyncpg://", "postgresql://")
    if not dsn:
        return {"ok": False, "category": "CONFIG", "error": "DATABASE_URL missing"}
    try:
        conn = await asyncio.wait_for(asyncpg.connect(dsn, statement_cache_size=0), timeout=20)
    except Exception as exc:  # categorise without leaking
        msg = scrub(f"{type(exc).__name__}: {exc}")
        low = msg.lower()
        cat = ("AUTH" if "password" in low or "authentication" in low else
               "TENANT_NOT_FOUND" if "tenant" in low else
               "DNS" if "getaddrinfo" in low or "name" in low and "resolve" in low else
               "TIMEOUT" if "timeout" in type(exc).__name__.lower() else "CONNECT")
        return {"ok": False, "category": cat, "error": msg[:300]}
    try:
        info = {
            "ok": True,
            "server_version": await conn.fetchval("show server_version"),
            "current_user_is_superuser": await conn.fetchval("select rolsuper from pg_roles where rolname = current_user"),
            "extensions": sorted(r[0] for r in await conn.fetch("select extname from pg_extension")),
            "vector_available": bool(await conn.fetchval("select 1 from pg_available_extensions where name='vector'")),
            "tables": {},
        }
        for (name,) in await conn.fetch(
            "select table_name from information_schema.tables where table_schema='public' and table_type='BASE TABLE' order by 1"
        ):
            info["tables"][name] = await conn.fetchval(f'select count(*) from public."{name}"')
        if "document_embeddings" in info["tables"]:
            info["document_embeddings_columns"] = {
                r[0]: r[1] for r in await conn.fetch(
                    "select attname, format_type(atttypid, atttypmod) from pg_attribute "
                    "where attrelid='public.document_embeddings'::regclass and attnum>0 and not attisdropped"
                )
            }
            info["document_embeddings_sources"] = {
                str(r[0]): r[1] for r in await conn.fetch(
                    "select coalesce(metadata->>'source', metadata->>'provenance', 'none'), count(*) "
                    "from public.document_embeddings group by 1 order by 2 desc limit 12"
                )
            }
        info["alembic_version"] = (
            await conn.fetchval("select version_num from alembic_version") if "alembic_version" in info["tables"] else None
        )
        return info
    finally:
        await conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    host = urlparse(ENV.get("SUPABASE_URL") or "").hostname or ""
    db_host = urlparse((ENV.get("DATABASE_URL") or "").replace("+asyncpg", "")).hostname or ""
    report = {
        "supabase_api_dns": check_dns(host) if host else {"ok": False, "category": "CONFIG"},
        "database_dns": check_dns(db_host) if db_host else {"ok": False, "category": "CONFIG"},
        "rest": check_rest(),
        "database": asyncio.run(check_db()),
    }
    if args.json:
        print(json.dumps(report, indent=2, default=str))
        return
    for name, result in report.items():
        state = "OK" if result.get("ok") else f"FAIL ({result.get('category', 'UNKNOWN')})"
        print(f"{name:18} {state}")
        for k, v in result.items():
            if k not in ("ok",):
                print(f"    {k}: {v}")
    sys.exit(0 if all(r.get("ok") for r in report.values()) else 1)


if __name__ == "__main__":
    main()
