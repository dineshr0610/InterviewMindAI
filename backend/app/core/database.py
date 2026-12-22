"""
Database configuration using SQLAlchemy 2.0 async with Supabase PostgreSQL.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

logger = logging.getLogger("interviewmind.database")


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


def get_async_db_url(url: str) -> str:
    """Ensure database connection string uses the proper async driver."""
    if not url:
        return "sqlite+aiosqlite:///./interviewmind.db"
    if url.startswith("sqlite://"):
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    if url.startswith("sqlite+aiosqlite://"):
        return url
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    return url


def _build_engine(url: str) -> AsyncEngine:
    """Create an async engine with pool settings appropriate for the driver."""
    kwargs: dict = {"echo": settings.DATABASE_ECHO}
    if not url.startswith("sqlite"):
        kwargs.update({
            "pool_size": 5,
            "max_overflow": 10,
            "pool_pre_ping": True,
            # Recycle before typical NAT/firewall idle limits on hosted Postgres (Supabase).
            "pool_recycle": 240,
            # Fail fast instead of hanging when the remote DB is unreachable. Server-side TCP keepalives keep
            # idle pooled connections from being silently dropped by middleboxes between requests (observed
            # on the Supabase direct IPv6 host: "connection was closed in the middle of operation").
            "connect_args": {
                "timeout": 10,
                "server_settings": {
                    "tcp_keepalives_idle": "30",
                    "tcp_keepalives_interval": "10",
                    "tcp_keepalives_count": "3",
                },
            },
        })
    return create_async_engine(url, **kwargs)


def _validated_backend() -> str:
    mode = (settings.DATABASE_BACKEND or "auto").strip().lower()
    if mode not in {"auto", "postgres", "sqlite"}:
        raise RuntimeError(f"DATABASE_BACKEND must be auto, postgres or sqlite (got {mode!r}).")
    return mode


database_backend = _validated_backend()
db_url = get_async_db_url(settings.SQLITE_FALLBACK_URL if database_backend == "sqlite" else settings.DATABASE_URL)
if database_backend == "postgres" and db_url.startswith("sqlite"):
    raise RuntimeError("DATABASE_BACKEND=postgres but DATABASE_URL is not a PostgreSQL URL.")

engine: AsyncEngine = _build_engine(db_url)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# True when the app is running on the local SQLite fallback database.
using_fallback_db: bool = False


def describe_target(url: str | None = None) -> dict:
    """Driver and host of the active database. Never includes credentials, database names or file paths."""
    from urllib.parse import urlparse

    url = url or db_url
    if url.startswith("sqlite"):
        return {"driver": "sqlite", "host": "local file"}
    parsed = urlparse(url.replace("postgresql+asyncpg://", "postgresql://", 1))
    return {"driver": "postgresql", "host": parsed.hostname or "unknown", "port": parsed.port}


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the active session factory (may change after a fallback swap)."""
    return async_session_factory


async def _activate_sqlite_fallback() -> None:
    """Swap the global engine/session factory to the local SQLite database."""
    global engine, async_session_factory, db_url, using_fallback_db

    old_engine = engine
    db_url = get_async_db_url(settings.SQLITE_FALLBACK_URL)
    engine = _build_engine(db_url)
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    using_fallback_db = True
    try:
        await old_engine.dispose()
    except Exception:  # pragma: no cover - best effort cleanup
        pass


async def get_db() -> AsyncSession:
    """
    FastAPI dependency that provides an async database session.
    Yields a session and ensures it is closed after use.
    """
    async with get_session_factory()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def _backup_sqlite_file() -> None:
    """Copy the local SQLite file to backups/ before a schema change (additive changes only, but data is precious)."""
    import shutil
    from datetime import datetime
    from pathlib import Path
    from urllib.parse import unquote

    raw = db_url.split("///", 1)[-1]
    path = Path(unquote(raw))
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.exists() and path.stat().st_size > 0:
        dest = path.parent.parent / "backups" / f"pre-auth-{datetime.now():%Y%m%dT%H%M%S}"
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest / path.name)
        logger.warning("Backed up %s to %s before adding interviews.user_id", path.name, dest)


def _add_owner_column(sync_conn) -> None:
    """Additive upgrade for databases created before accounts existed (no data is changed or removed)."""
    from sqlalchemy import inspect, text

    inspector = inspect(sync_conn)
    if "interviews" not in inspector.get_table_names():
        return
    if "user_id" in {c["name"] for c in inspector.get_columns("interviews")}:
        return
    if sync_conn.dialect.name == "sqlite":
        _backup_sqlite_file()
        sync_conn.execute(text("ALTER TABLE interviews ADD COLUMN user_id CHAR(32) REFERENCES users(id) ON DELETE SET NULL"))
    else:
        sync_conn.execute(text("ALTER TABLE interviews ADD COLUMN user_id UUID REFERENCES users(id) ON DELETE SET NULL"))
    sync_conn.execute(text("CREATE INDEX IF NOT EXISTS ix_interviews_user_id ON interviews (user_id)"))


async def _create_tables() -> None:
    from app.models import CodeSubmission, Interview, InterviewMessage, User  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_add_owner_column)


async def init_db() -> None:
    """
    Create all database tables.
    Should be called on application startup.

    If the primary database is unreachable and DB_FALLBACK_TO_SQLITE is
    enabled, the app switches to a local SQLite database so interviews can
    still be created and persisted.
    """
    try:
        await _create_tables()
    except Exception as exc:
        if db_url.startswith("sqlite") or database_backend != "auto" or not settings.DB_FALLBACK_TO_SQLITE:
            raise
        logger.error(
            "Primary database unreachable (%s). Falling back to local SQLite: %s",
            exc,
            settings.SQLITE_FALLBACK_URL,
        )
        await _activate_sqlite_fallback()
        await _create_tables()


async def close_db() -> None:
    """
    Dispose of the database engine.
    Should be called on application shutdown.
    """
    await engine.dispose()
