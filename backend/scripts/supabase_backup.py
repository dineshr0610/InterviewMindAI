"""Export every row of selected Supabase tables to JSONL files under ../backups/supabase/<timestamp>/.

Read-only. Uses the same connection resolution as the backend (run it through
``scripts/with_supabase_direct.py`` when the pooler is unavailable). Never prints credentials.

    python scripts/with_supabase_direct.py python scripts/supabase_backup.py interviews interview_messages
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import settings  # noqa: E402
from app.core.database import get_async_db_url  # noqa: E402

OUT_ROOT = Path(__file__).resolve().parents[2] / "backups" / "supabase"


async def main(tables: list[str]) -> int:
    engine = create_async_engine(get_async_db_url(settings.DATABASE_URL))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = OUT_ROOT / stamp
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"created_at": stamp, "tables": {}}
    async with engine.connect() as conn:
        for table in tables:
            rows = (await conn.execute(text(f'SELECT * FROM public."{table}"'))).mappings().all()
            with (out / f"{table}.jsonl").open("w", encoding="utf-8") as fh:
                for row in rows:
                    fh.write(json.dumps({k: (str(v) if not isinstance(v, (int, float, bool, type(None), dict, list, str)) else v)
                                         for k, v in row.items()}, ensure_ascii=False, default=str) + "\n")
            manifest["tables"][table] = len(rows)
            print(f"{table}: {len(rows)} rows")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    await engine.dispose()
    print(f"backup written to backups/supabase/{stamp}/")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:] or ["interviews", "interview_messages", "code_submissions", "document_embeddings"])))
