"""
InterviewMind AI Backend — FastAPI Application Entry Point.

Run with:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import asyncio
import logging
import socket
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent
workspace_dir = backend_dir.parent

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))
if str(workspace_dir) not in sys.path:
    sys.path.insert(0, str(workspace_dir))

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import asyncpg
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError

from app.api.routes import auth_router, coding_admin_router, coding_router, health_router, interview_router
from app.core import database as db_module
from app.core.config import settings
from app.core.database import close_db, init_db
from app.core.exceptions import BaseInterviewException
from app.core.logging import get_logger, setup_logging
from app.core.middleware import setup_middleware

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan handler for startup and shutdown events.

    On startup:
        - Sets up logging
        - Initializes database engine & tables
    On shutdown:
        - Disposes database connection pool
    """
    setup_logging()
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)
    try:
        await init_db()
        if db_module.using_fallback_db:
            logger.warning(
                "Running on LOCAL SQLite fallback database (%s). "
                "Restore your Supabase project / DATABASE_URL to use Postgres.",
                settings.SQLITE_FALLBACK_URL,
            )
        else:
            logger.info("Database initialized successfully.")
    except Exception as exc:
        logger.error("Database initialization FAILED for %s (%s): %s. Requests needing the database will answer 503. "
                     "Check DATABASE_URL / DATABASE_BACKEND, or run `python scripts/supabase_check.py`.",
                     db_module.describe_target(), db_module.database_backend, type(exc).__name__)
        logger.info("Will connect on first database access.")

    if not await _load_dataset_catalog():
        _ensure_catalog_retry()
    _start_local_ai()
    _probe_code_execution()

    yield

    await _stop_catalog_retry()
    logger.info("Shutting down %s...", settings.APP_NAME)
    await close_db()
    logger.info("Shutdown complete.")


def _probe_code_execution() -> None:
    """Probe which coding-round languages really execute (sandbox / provider) in the background."""
    from app.execution import engine as execution_engine

    async def probe() -> None:
        try:
            status = await asyncio.to_thread(execution_engine.language_status)
            logger.info("Code execution languages: %s",
                        {e["id"]: (e.get("provider"), e["available"]) for e in status})
        except Exception as exc:  # reported again on /api/coding/languages; startup must not fail
            logger.error("Code execution probe failed: %s", type(exc).__name__)

    asyncio.get_running_loop().create_task(probe())


async def _load_dataset_catalog() -> bool:
    """Load the canonical dataset from the active database. No fallback to repository files."""
    from app.data.catalog import CatalogUnavailable, load_catalog, set_catalog

    source = "local_sqlite" if (db_module.using_fallback_db or str(db_module.db_url).startswith("sqlite")) else "database"
    try:
        catalog = await load_catalog(db_module.engine, source)
        set_catalog(catalog)
        logger.info("Dataset catalogue loaded from %s (version %s): %s", source, catalog.dataset_version, catalog.counts)
        return True
    except CatalogUnavailable as exc:
        set_catalog(None, str(exc))
        logger.error("DATASET UNAVAILABLE: %s", exc)
        return False


# Bounded exponential backoff for reloading the catalogue after a failed load (transient DNS/network errors).
DATASET_RETRY_INITIAL_SECONDS = 5.0
DATASET_RETRY_MAX_SECONDS = 300.0
_catalog_retry_task: "asyncio.Task | None" = None
catalog_retry_state: dict = {"active": False, "attempts": 0, "next_retry_in_seconds": None, "last_error": None}


def _backoff_delays():
    """5, 10, 20, 40, 80, 160, 300, 300, ... seconds, with +-10% jitter so restarts do not synchronise."""
    import random

    delay = DATASET_RETRY_INITIAL_SECONDS
    while True:
        yield min(delay, DATASET_RETRY_MAX_SECONDS) * random.uniform(0.9, 1.1)
        delay = min(delay * 2, DATASET_RETRY_MAX_SECONDS)


def _ensure_catalog_retry() -> None:
    """Start the retry loop unless one is already running (never two competing tasks)."""
    global _catalog_retry_task
    if _catalog_retry_task is not None and not _catalog_retry_task.done():
        return
    _catalog_retry_task = asyncio.create_task(_retry_dataset_catalog(), name="dataset-catalog-retry")


async def _stop_catalog_retry() -> None:
    global _catalog_retry_task
    task, _catalog_retry_task = _catalog_retry_task, None
    if task is not None and not task.done():
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    catalog_retry_state.update(active=False, next_retry_in_seconds=None)


async def _retry_dataset_catalog() -> None:
    """Retry loading the catalogue until it succeeds. Until then data endpoints answer 503
    DATASET_UNAVAILABLE; no other data source is substituted. A failed attempt never installs a
    partial catalogue (load_catalog assembles the whole catalogue before it is published)."""
    from app.data.catalog import catalog_status

    catalog_retry_state.update(active=True, attempts=0, last_error=catalog_status().get("error"))
    try:
        for delay in _backoff_delays():
            catalog_retry_state["next_retry_in_seconds"] = round(delay, 1)
            await asyncio.sleep(delay)
            catalog_retry_state["attempts"] += 1
            if await _load_dataset_catalog():
                logger.info("Dataset catalogue recovered after %d attempt(s).", catalog_retry_state["attempts"])
                _start_local_ai()  # rebuild the semantic index from the recovered catalogue
                return
            catalog_retry_state["last_error"] = catalog_status().get("error")
            logger.warning("Dataset catalogue still unavailable (attempt %d).", catalog_retry_state["attempts"])
    finally:
        catalog_retry_state.update(active=False, next_retry_in_seconds=None)


def _start_local_ai() -> None:
    """Warm up Ollama models and build the offline semantic index without blocking startup."""
    import threading

    def worker() -> None:
        try:
            from ai_engine.providers.ollama_client import get_ollama_client

            client = get_ollama_client()
            health = client.health()
            logger.info("Ollama status: %s (%s)", health.get("status"), health.get("models"))
            if health.get("status") == "unavailable":
                logger.warning("Ollama is not reachable; AI features will use labelled fallbacks until it is started.")
                return
            if settings.AI_WARMUP_ON_STARTUP:
                client.warm_up()
            if settings.LOCAL_SEMANTIC_INDEX:
                from ai_engine.services.question_bank_service import get_question_bank_service

                get_question_bank_service().start_semantic_index(background=False)
        except Exception as exc:  # never block or crash startup
            logger.warning("Local AI startup tasks failed: %s", exc)

    threading.Thread(target=worker, daemon=True, name="local-ai-startup").start()


def create_app() -> FastAPI:
    """
    Application factory function.
    Creates and configures FastAPI application instance.
    """
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=settings.APP_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Configure middleware
    setup_middleware(app)

    # Register routers
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(interview_router)
    app.include_router(coding_router)
    app.include_router(coding_admin_router)

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "success": True,
            "message": "InterviewMind AI Backend is running",
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": "/api/health",
        }

    # Register global exception handlers
    _register_exception_handlers(app)

    logger.info("Application created successfully.")
    return app


def _register_exception_handlers(app: FastAPI) -> None:
    """
    Register custom exception handlers for application.
    Ensures all errors return consistent, structured JSON responses.
    """

    @app.exception_handler(BaseInterviewException)
    async def base_interview_exception_handler(
        request: Request, exc: BaseInterviewException
    ) -> JSONResponse:
        logger.warning("Domain exception [%s]: %s", exc.error_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "error_code": exc.error_code,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = []
        for error in exc.errors():
            field = " -> ".join(str(loc) for loc in error.get("loc", []))
            msg = error.get("msg", "")
            errors.append({"field": field, "message": msg})

        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "Validation error",
                "errors": errors,
                "error_code": "VALIDATION_ERROR",
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.detail,
                "error_code": "HTTP_ERROR",
            },
            headers=getattr(exc, "headers", None),  # Retry-After, WWW-Authenticate
        )

    from app.data.catalog import CatalogUnavailable

    @app.exception_handler(CatalogUnavailable)
    async def dataset_unavailable_handler(request: Request, exc: CatalogUnavailable) -> JSONResponse:
        logger.error("Dataset unavailable on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=503,
            content={"success": False, "message": str(exc), "error_code": "DATASET_UNAVAILABLE"},
        )

    @app.exception_handler(OperationalError)
    @app.exception_handler(InterfaceError)
    @app.exception_handler(DBAPIError)
    @app.exception_handler(asyncpg.PostgresError)
    @app.exception_handler(asyncpg.InterfaceError)
    # Connection-level failures that asyncpg raises before SQLAlchemy can wrap them (refused, reset, DNS).
    @app.exception_handler(ConnectionError)
    @app.exception_handler(socket.gaierror)
    async def database_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Database error on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=503,
            content={
                "success": False,
                "message": "Database is unavailable. Please check the server database configuration and try again.",
                "error_code": "DATABASE_UNAVAILABLE",
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("Unhandled internal exception: %s", str(exc), exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "An unexpected internal error occurred.",
                "error_code": "INTERNAL_SERVER_ERROR",
            },
        )

    logger.info("Global exception handlers registered successfully.")


# Create default application instance
app = create_app()
