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
    ai = await asyncio.to_thread(_ai_health)
    database = "sqlite_fallback" if db_module.using_fallback_db else "configured"
    overall = "healthy" if ai.get("status") == "ok" else "degraded"
    response = health_response(
        status_str=overall,
        version=settings.APP_VERSION,
        database=database,
        ai_provider=ai.get("status", "unknown"),
    )
    response["ai"] = ai
    return response


def _ai_health() -> dict:
    try:
        from ai_engine.providers.ollama_client import get_ollama_client
        from ai_engine.services.question_bank_service import get_question_bank_service

        health = get_ollama_client().health()
        index = get_question_bank_service().vector_index
        health["local_semantic_index"] = {"ready": index.ready, "vectors": index.size, "error": index.last_error}
        return health
    except Exception as exc:  # health checks must not raise
        return {"status": "error", "error": str(exc)}
