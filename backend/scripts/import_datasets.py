"""Canonical dataset import: sources -> validation -> normalisation -> duplicates -> report -> DB -> verification.

    python scripts/import_datasets.py                      # dry run: build + validate + write report, no DB access
    python scripts/import_datasets.py --apply              # import into DATABASE_URL (Supabase), then verify
    python scripts/import_datasets.py --apply --target local    # import into the local SQLite development DB
    python scripts/import_datasets.py --verify             # verify what is already in the target DB

The configured database must already have the schema (`alembic upgrade head`). The local SQLite
target creates the catalogue tables itself. There is no silent fallback between targets: if the
configured database is unreachable the command fails and says why. Secrets are never printed.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.core.config import settings  # noqa: E402
from app.core.database import get_async_db_url  # noqa: E402
from app.data.bundle import build_bundle  # noqa: E402
from app.data.importer import import_bundle, verify_import  # noqa: E402

REPORT_DIR = BACKEND / "data" / "import_reports"


def target_url(target: str, explicit: str | None) -> tuple[str, str]:
    if explicit:
        return get_async_db_url(explicit), "explicit"
    if target == "local":
        return get_async_db_url(settings.SQLITE_FALLBACK_URL), "local_sqlite"
    return get_async_db_url(settings.DATABASE_URL), "configured"


def describe(url: str) -> str:
    return url.split("://", 1)[0] + "://" + (url.rsplit("@", 1)[-1] if "@" in url else url.split("://", 1)[-1])


async def run(args) -> int:
    from sqlalchemy.ext.asyncio import create_async_engine

    t0 = time.time()
    bundle = build_bundle()
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    report_path = Path(args.report) if args.report else REPORT_DIR / f"import-{stamp}.json"
    report = {"bundle": bundle.report, "mode": "dry-run"}
    print(f"Built bundle {bundle.version} in {time.time() - t0:.1f}s; sources sha256={bundle.source_sha256[:12]}")
    print("Table counts:", json.dumps(bundle.report["table_counts"]))
    print("Review queue:", bundle.report["review_queue"], json.dumps(bundle.report["review_by_reason"]))

    if args.apply or args.verify or args.plan:
        url, kind = target_url(args.target, args.database_url)
        print(f"Target: {kind} ({describe(url)})")
        kwargs = {} if url.startswith("sqlite") else {"connect_args": {"timeout": 15}}
        engine = create_async_engine(url, **kwargs)
        try:
            if args.apply or args.plan:
                from app.data.importer import CODING_ENTITIES

                results = await import_bundle(engine, bundle, create_tables=url.startswith("sqlite") and args.apply,
                                              commit=bool(args.apply), only=CODING_ENTITIES if args.only_coding else None)
                report["mode"] = "apply" if args.apply else "plan (rolled back)"
                if args.plan:
                    changes = sum(s.get("inserted", 0) + s.get("updated", 0) for s in results.values() if isinstance(s, dict))
                    print(f"PLAN (transaction rolled back, nothing written): {changes} row changes would be made")
                report["import"] = results
                for name, stats in results.items():
                    if isinstance(stats, dict):
                        print(f"  {name:28} " + " ".join(f"{k}={v}" for k, v in stats.items() if k != "skipped_keys"))
            checks = await verify_import(engine, bundle)
            report["verification"] = checks
            print("Verification:", "OK" if checks["ok"] else "PROBLEMS", json.dumps(checks["problems"]))
            print("Duplicate question groups:", checks["duplicate_question_groups"], "| orphan questions:", checks["orphan_questions"])
        except Exception as exc:
            message = str(exc)
            from urllib.parse import unquote, urlparse
            secrets = [settings.DATABASE_URL, settings.DIRECT_URL, settings.SUPABASE_SECRET_KEY]
            for u in (settings.DATABASE_URL, settings.DIRECT_URL):
                pw = urlparse((u or "").replace("+asyncpg", "")).password
                if pw:
                    secrets += [pw, unquote(pw)]
            for secret in secrets:
                if secret:
                    message = message.replace(secret, "<redacted>")
            print(f"FAILED ({type(exc).__name__}): {message[:400]}")
            report["error"] = {"type": type(exc).__name__, "message": message[:400]}
            report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
            return 2
        finally:
            await engine.dispose()
    report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print("Report:", report_path)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write to the target database")
    parser.add_argument("--verify", action="store_true", help="only verify the target database")
    parser.add_argument("--plan", action="store_true",
                        help="database-aware dry run: run the upserts in a transaction, report changes, roll back")
    parser.add_argument("--target", choices=["configured", "local"], default="configured")
    parser.add_argument("--only-coding", action="store_true",
                        help="write only the Stage 3 coding catalogue (problems, tests, topics, blueprints, sources)")
    parser.add_argument("--database-url", default=None, help="explicit async SQLAlchemy URL (e.g. for tests)")
    parser.add_argument("--report", default=None)
    sys.exit(asyncio.run(run(parser.parse_args())))


if __name__ == "__main__":
    main()
