"""Supabase PostgreSQL + pgvector question retrieval.

Embeddings are produced locally by Ollama (see ``embedding_provider``). They
are stored in a dedicated column (default ``embedding_ollama``) next to the
legacy 1536-d Gemini ``embedding`` column, so vectors from different models are
never compared. Rows also carry ``metadata.embedding_model``; retrieval filters
on it as a second guard.

If Supabase is unreachable the retriever returns no documents and a circuit
breaker skips remote calls for a cool-down period, so the local question bank
fallback answers immediately instead of waiting on network timeouts.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional

import httpx
from dotenv import load_dotenv
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from ai_engine.embeddings.embedding_provider import embedding_provider

load_dotenv()

logger = logging.getLogger("interviewmind.vectorstores.supabase")

RAG_CANDIDATE_POOL_SIZE = 8
_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")


def _safe_identifier(value: str, default: str) -> str:
    value = (value or "").strip()
    return value if _IDENT.match(value) else default


EMBEDDING_COLUMN = _safe_identifier(os.getenv("PGVECTOR_EMBEDDING_COLUMN", "embedding_ollama"), "embedding_ollama")
MATCH_FUNCTION = _safe_identifier(
    os.getenv("PGVECTOR_MATCH_FUNCTION", "match_document_embeddings_ollama"), "match_document_embeddings_ollama"
)
# pgvector retrieval is opt-in: the live project has no Ollama vector column or match function yet
# (see alembic/pgvector_ollama_migration.sql). While disabled, no query embedding or network call is made.
PGVECTOR_ENABLED = os.getenv("PGVECTOR_ENABLED", "false").strip().lower() in ("1", "true", "yes", "on")
CIRCUIT_COOLDOWN_SECONDS = float(os.getenv("VECTOR_STORE_COOLDOWN_SECONDS", "300"))
REMOTE_TIMEOUT_SECONDS = float(os.getenv("VECTOR_STORE_TIMEOUT_SECONDS", "5"))


class SchemaMissing(RuntimeError):
    """The match function or vector column does not exist; retrying cannot help."""


class _CircuitBreaker:
    def __init__(self) -> None:
        self._open_until = 0.0
        self._permanent: Optional[str] = None
        self._lock = threading.Lock()

    def is_open(self) -> bool:
        with self._lock:
            return self._permanent is not None or time.time() < self._open_until

    def disable(self, reason: str) -> None:
        """Stop all remote vector calls for the life of the process (schema not installed)."""
        with self._lock:
            already = self._permanent is not None
            self._permanent = reason
        if not already:
            logger.warning("Supabase vector retrieval disabled until restart: %s. Using the local question bank. "
                           "See docs/DATABASE.md to enable pgvector.", reason)

    def trip(self, reason: str) -> None:
        with self._lock:
            self._open_until = time.time() + CIRCUIT_COOLDOWN_SECONDS
        logger.warning("Vector store disabled for %.0fs: %s", CIRCUIT_COOLDOWN_SECONDS, reason)

    def reset(self) -> None:
        with self._lock:
            self._open_until = 0.0
            self._permanent = None


circuit = _CircuitBreaker()


class SupabaseVectorRetriever(BaseRetriever):
    k: int = RAG_CANDIDATE_POOL_SIZE
    similarity_threshold: float = float(os.getenv("PGVECTOR_SIMILARITY_THRESHOLD", "0.55"))

    # -- public API ------------------------------------------------------
    def get_filtered_documents(self, query: str, metadata_filter: Optional[dict] = None) -> List[Document]:
        supabase_url = os.getenv("SUPABASE_URL", "").strip()
        supabase_key = os.getenv("SUPABASE_SECRET_KEY", "").strip()
        db_url = os.getenv("DATABASE_URL", "").strip()

        if not PGVECTOR_ENABLED:
            return []
        if not (supabase_url and supabase_key) and "postgres" not in db_url.lower():
            return []
        if circuit.is_open():
            return []

        try:
            query_embedding = embedding_provider.embed_query(query)
        except Exception as exc:
            logger.error("Query embedding failed: %s", exc)
            return []

        expected = embedding_provider.DIMENSIONS
        if len(query_embedding) != expected:
            logger.error("Expected %d-dimensional query embedding, got %d", expected, len(query_embedding))
            return []

        model_filter = dict(metadata_filter or {})
        model_filter["embedding_model"] = embedding_provider.MODEL

        rows: List[Dict[str, Any]] = []
        remote_failed = False
        if supabase_url and supabase_key:
            try:
                rows = self._query_rest(supabase_url, supabase_key, query_embedding, model_filter)
            except SchemaMissing as exc:
                circuit.disable(str(exc))
                return []
            except Exception as exc:
                remote_failed = True
                logger.warning("Supabase REST vector search failed: %s", exc)

        if not rows and "postgres" in db_url.lower():
            try:
                rows = _run_coro(self._query_direct(db_url, query_embedding, model_filter))
                remote_failed = False
            except Exception as exc:
                if type(exc).__name__ in ("UndefinedColumnError", "UndefinedFunctionError", "UndefinedTableError"):
                    circuit.disable(f"column {EMBEDDING_COLUMN} is missing")
                    return []
                remote_failed = True
                logger.warning("Direct pgvector search failed: %s", exc)

        if remote_failed and not rows:
            circuit.trip("Supabase/pgvector unreachable")
            return []

        documents: List[Document] = []
        for row in rows:
            metadata = dict(row.get("metadata") or {})
            metadata["similarity"] = row.get("similarity")
            metadata["source"] = "supabase_pgvector"
            documents.append(Document(page_content=row.get("content", ""), metadata=metadata))
        logger.info("Retrieved %d documents from Supabase pgvector.", len(documents))
        return documents

    def _get_relevant_documents(
        self, query: str, *, run_manager: Optional[CallbackManagerForRetrieverRun] = None
    ) -> List[Document]:
        return self.get_filtered_documents(query)

    # -- transports --------------------------------------------------------
    def _query_rest(self, url: str, key: str, embedding: List[float], metadata_filter: dict) -> List[Dict[str, Any]]:
        response = httpx.post(
            url.rstrip("/") + f"/rest/v1/rpc/{MATCH_FUNCTION}",
            headers={"apikey": key, "Authorization": "Bearer " + key, "Content-Type": "application/json"},
            json={
                "query_embedding": embedding,
                "metadata_filter": metadata_filter,
                "match_threshold": self.similarity_threshold,
                "match_count": self.k,
            },
            timeout=REMOTE_TIMEOUT_SECONDS,
        )
        if response.status_code == 404:
            raise SchemaMissing(f"RPC {MATCH_FUNCTION} does not exist")
        if response.status_code != 200:
            raise RuntimeError(f"RPC {MATCH_FUNCTION} returned {response.status_code}: {response.text[:200]}")
        return response.json() or []

    async def _query_direct(self, db_url: str, embedding: List[float], metadata_filter: dict) -> List[Dict[str, Any]]:
        import asyncpg

        dsn = db_url.replace("postgresql+asyncpg://", "postgresql://")
        # asyncpg's own timeout closes the socket on failure; wrapping connect() in wait_for leaked it.
        conn = await asyncpg.connect(dsn, statement_cache_size=0, timeout=REMOTE_TIMEOUT_SECONDS)
        try:
            emb = "[" + ",".join(f"{v:.7g}" for v in embedding) + "]"
            records = await conn.fetch(
                f"""
                SELECT id, content, metadata, 1 - ({EMBEDDING_COLUMN} <=> $1::vector) AS similarity
                FROM public.document_embeddings
                WHERE {EMBEDDING_COLUMN} IS NOT NULL
                  AND metadata @> $2::jsonb
                  AND (metadata->>'status' IS NULL OR metadata->>'status' != 'inactive')
                  AND 1 - ({EMBEDDING_COLUMN} <=> $1::vector) >= $3
                ORDER BY {EMBEDDING_COLUMN} <=> $1::vector
                LIMIT $4
                """,
                emb, json.dumps(metadata_filter), self.similarity_threshold, self.k,
            )
        finally:
            await conn.close()
        out = []
        for r in records:
            meta = r["metadata"]
            out.append({
                "id": str(r["id"]),
                "content": r["content"],
                "metadata": meta if isinstance(meta, dict) else json.loads(meta or "{}"),
                "similarity": float(r["similarity"] or 0.0),
            })
        return out


def _run_coro(coro):
    """Run a coroutine from sync code (retrieval runs in worker threads, not the event loop)."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Called from inside a running loop: execute in a private thread + loop.
    result: Dict[str, Any] = {}

    def runner() -> None:
        try:
            result["value"] = asyncio.run(coro)
        except BaseException as exc:  # propagate to caller
            result["error"] = exc

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join()
    if "error" in result:
        raise result["error"]
    return result.get("value")


retriever = SupabaseVectorRetriever()
