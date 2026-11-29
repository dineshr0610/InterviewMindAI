"""Backfill local Ollama embeddings into Supabase pgvector.

Prerequisite: run ``alembic/pgvector_ollama_migration.sql`` once.

Modes
-----
* default (dry run): report how many rows need embeddings; writes nothing.
* ``--apply``: embed rows whose ``embedding_ollama`` is NULL (or whose
  ``metadata.embedding_model`` differs from the configured model) and update
  them in batches. Only ``embedding_ollama`` and ``metadata.embedding_model``
  are written; content and the legacy Gemini column are never modified.
* ``--seed-canonical --apply``: insert the active rows of the canonical ``technical_questions``
  table (same database; import it first with scripts/import_datasets.py) and embed them.
  Rows whose ``metadata.id`` already exists are skipped, so embeddings always map 1:1 to
  canonical question ids.

Usage (from backend/)::

    python scripts/backfill_ollama_embeddings.py
    python scripts/backfill_ollama_embeddings.py --apply
    python scripts/backfill_ollama_embeddings.py --seed-canonical --apply
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(BACKEND / ".env")

from ai_engine.embeddings.embedding_provider import embedding_provider  # noqa: E402
from ai_engine.vectorstores.supabase_store import EMBEDDING_COLUMN  # noqa: E402



def _vec(values) -> str:
    return "[" + ",".join(f"{v:.7g}" for v in values) + "]"


async def seed_canonical(conn, apply: bool) -> int:
    existing = {r[0] for r in await conn.fetch("SELECT metadata->>'id' FROM public.document_embeddings WHERE metadata ? 'id'")}
    rows = []
    for r in await conn.fetch(
        "SELECT q.id, q.question, q.difficulty, q.intent, q.topic, q.provenance, j.name AS role "
        "FROM public.technical_questions q JOIN public.job_roles j ON j.id = q.role_id WHERE q.status = 'active'"
    ):
        if r["id"] in existing:
            continue
        meta = {"id": r["id"], "role": r["role"], "difficulty": r["difficulty"], "intent": r["intent"],
                "topic": r["topic"], "provenance": r["provenance"], "source": "technical_questions"}
        rows.append((r["question"], json.dumps(meta)))
    print(f"Canonical questions to insert: {len(rows)} (already present: {len(existing)})")
    if apply and rows:
        await conn.executemany(
            "INSERT INTO public.document_embeddings (content, metadata) VALUES ($1, $2::jsonb)", rows
        )
    return len(rows)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write changes (default is a dry run)")
    parser.add_argument("--seed-canonical", action="store_true", help="insert the canonical V3 bank first")
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    import asyncpg

    dsn = os.getenv("DATABASE_URL", "").replace("postgresql+asyncpg://", "postgresql://")
    if "postgres" not in dsn:
        sys.exit("DATABASE_URL is not a PostgreSQL URL.")
    conn = await asyncpg.connect(dsn, statement_cache_size=0)
    try:
        col_type = await conn.fetchval(
            "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
            "WHERE attrelid = 'public.document_embeddings'::regclass AND attname = $1",
            EMBEDDING_COLUMN,
        )
        if not col_type:
            sys.exit(f"Column {EMBEDDING_COLUMN} missing. Run alembic/pgvector_ollama_migration.sql first.")
        expected = f"vector({embedding_provider.DIMENSIONS})"
        if col_type != expected:
            sys.exit(f"Column {EMBEDDING_COLUMN} is {col_type}, but the configured model produces {expected}.")

        if args.seed_canonical:
            await seed_canonical(conn, args.apply)

        model = embedding_provider.MODEL
        pending = await conn.fetch(
            f"SELECT id, content FROM public.document_embeddings "
            f"WHERE {EMBEDDING_COLUMN} IS NULL OR coalesce(metadata->>'embedding_model', '') <> $1 ORDER BY id",
            model,
        )
        total = await conn.fetchval("SELECT count(*) FROM public.document_embeddings")
        print(f"Rows: {total}; needing {model} embeddings: {len(pending)}")
        if not args.apply:
            print("Dry run only. Re-run with --apply to write embeddings.")
            return

        started = time.time()
        for start in range(0, len(pending), args.batch_size):
            batch = pending[start : start + args.batch_size]
            vectors = embedding_provider.embed_documents([r["content"] for r in batch])
            await conn.executemany(
                f"UPDATE public.document_embeddings SET {EMBEDDING_COLUMN} = $2::vector, "
                f"metadata = coalesce(metadata, '{{}}'::jsonb) || jsonb_build_object('embedding_model', $3::text) "
                f"WHERE id = $1",
                [(r["id"], _vec(v), model) for r, v in zip(batch, vectors)],
            )
            print(f"  embedded {min(start + args.batch_size, len(pending))}/{len(pending)}")
        print(f"Done in {time.time() - started:.1f}s.")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
