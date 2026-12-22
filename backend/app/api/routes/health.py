"""
Health check endpoint.
Provides a simple health check for monitoring and load balancers.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.utils.response import health_response

logger = logging.getLogger("interviewmind.routes.health")
router = APIRouter(tags=["Health"])


@router.get(
    "/api/health",
    summary="Health Check",
    description="Check if the backend service and its dependencies are operational.",
)
async def health_check():
    """
    Health check endpoint.

    Returns the status of the application, database, and AI provider.
    This is useful for monitoring, load balancers, and Kubernetes probes.
    """
    import asyncio

    from app.core import database as db_module
    from app.core.config import settings

    logger.debug("Health check requested.")
    from app.data.catalog import catalog_status

    ai, db = await asyncio.gather(asyncio.to_thread(_ai_health), _database_health(db_module))
    data = catalog_status()
    try:
        import main as app_main

        data["retry"] = dict(app_main.catalog_retry_state)
    except Exception:  # pragma: no cover - health must never raise
        pass
    from app.resume_processing.ai_insights import ai_mode

    mode = ai_mode()
    models = ai.get("models") if isinstance(ai.get("models"), dict) else {}

    def _model(key: str) -> dict:
        value = models.get(key)
        return value if isinstance(value, dict) else {"name": value, "installed": None}

    chat_installed = _model("chat_model").get("installed")
    resume_ai = "off" if mode == "off" else ("ok" if ai.get("status") == "ok" and chat_installed else "unavailable")
    overall = "healthy" if (db["status"] == "ok" and not db.get("fallback_active") and data.get("loaded")
                            and ai.get("status") == "ok") else "degraded"
    response = health_response(
        status_str=overall,
        version=settings.APP_VERSION,
        database=db["status"],
        ai_provider=ai.get("status", "unknown"),
    )
    response["ai"] = ai
    response["database"] = db
    response["checks"]["dataset"] = data.get("source") if data.get("loaded") else "unavailable"
    response["checks"]["resume_ai"] = resume_ai
    response["resume_ai"] = {"mode": mode, "model": _model("chat_model").get("name"),
                             "fallback_model": _model("fallback_chat_model").get("name")}
    response["dataset"] = data  # not "data": that key is the API response envelope
    return response


async def _database_health(db_module) -> dict:
    """Actually talk to the database (SELECT 1, 4 s budget). 'ok' means a live round-trip just succeeded."""
    import asyncio
    import time

    from sqlalchemy import text

    kind = "sqlite_fallback" if db_module.using_fallback_db else (
        "sqlite" if str(db_module.db_url).startswith("sqlite") else "postgresql")
    info = {"kind": kind, "backend_mode": db_module.database_backend, "target": db_module.describe_target(),
            "fallback_active": bool(db_module.using_fallback_db)}
    if db_module.using_fallback_db:
        info["warning"] = ("The configured PostgreSQL/Supabase database was unreachable; this process is running on "
                           "the local SQLite fallback. Data written now is NOT in Supabase.")
    started = time.perf_counter()
    try:
        async def ping():
            async with db_module.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        await asyncio.wait_for(ping(), timeout=4)
        return {"status": "ok", **info, "latency_ms": round((time.perf_counter() - started) * 1000)}
    except Exception as exc:  # never leak connection strings
        return {"status": "unreachable", **info, "error": type(exc).__name__}


def _ai_health() -> dict:
    try:
        from ai_engine.providers.ollama_client import get_ollama_client
        from ai_engine.services.question_bank_service import get_question_bank_service

        health = get_ollama_client().health()
        try:
            index = get_question_bank_service().vector_index
            health["local_semantic_index"] = {"ready": index.ready, "vectors": index.size, "error": index.last_error}
        except Exception as exc:  # dataset not loaded: reported under "data", not as an AI failure
            health["local_semantic_index"] = {"ready": False, "vectors": 0, "error": type(exc).__name__}
        return health
    except Exception as exc:  # health checks must not raise
        return {"status": "error", "error": str(exc)}
