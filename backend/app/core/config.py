"""
Application configuration using Pydantic Settings.
Loads environment variables from .env file.
"""

from __future__ import annotations

from typing import ClassVar, List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    All values have defaults for local development.
    """

    # Application
    APP_NAME: str = "InterviewMind AI Backend"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "AI Mock Interview Platform Backend"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database Connection URLs
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/interviewmind"
    DIRECT_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/interviewmind"
    DATABASE_ECHO: bool = False
    # Use a local SQLite DB if the primary DB is unreachable at startup.
    # Supabase is the primary database. Switching to the local SQLite file is an explicit opt-in
    # (DB_FALLBACK_TO_SQLITE=true); it is labelled 'local_sqlite' everywhere when used.
    DB_FALLBACK_TO_SQLITE: bool = False
    # Explicit database selection:
    #   auto     - DATABASE_URL decides (default); DB_FALLBACK_TO_SQLITE may swap to SQLite if it is unreachable.
    #   postgres - DATABASE_URL must be PostgreSQL; never falls back (a dead Supabase fails loudly).
    #   sqlite   - SQLITE_FALLBACK_URL is the primary database by choice; DATABASE_URL is ignored.
    DATABASE_BACKEND: str = "auto"
    SQLITE_FALLBACK_URL: str = "sqlite+aiosqlite:///./interviewmind_local.db"

    # Supabase Credentials
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SECRET_KEY: str = ""

    # Local AI (Ollama): every OLLAMA_* setting is read in ONE place, OllamaConfig.from_env()
    # (ai_engine/providers/ollama_client.py), which all model calls share through get_ollama_client().
    # Load the chat model at startup (uses ~2.3 GB VRAM even before the first request).
    AI_WARMUP_ON_STARTUP: bool = False
    # Build (or load from cache) the local semantic index of the question bank at startup.
    LOCAL_SEMANTIC_INDEX: bool = True

    # Authentication (see app/core/auth.py). The JWT secret comes from AUTH_JWT_SECRET (>= 32 chars). When it is not
    # set, a random secret is generated once and stored in backend/data/.auth_secret (git-ignored), so tokens
    # survive restarts without anything being written to .env.
    AUTH_JWT_SECRET: str = ""
    AUTH_TOKEN_TTL_MINUTES: int = 720
    AUTH_MIN_PASSWORD_LENGTH: int = 10
    AUTH_ALLOW_REGISTRATION: bool = True
    # False (default): no sign-in is needed; callers without a token are anonymous guests (no ownership filtering, never
    # administrators). True: every interview / coding endpoint demands a valid Bearer token and enforces ownership.
    AUTH_REQUIRED: bool = False
    # Comma-separated e-mail addresses that become administrators when they register.
    AUTH_ADMIN_EMAILS: str = ""

    # Request protection
    MAX_REQUEST_BODY_BYTES: int = 6 * 1024 * 1024  # resume limit is 5 MB plus multipart overhead
    RATE_LIMITS_ENABLED: bool = True
    HSTS_ENABLED: bool = False  # enable behind HTTPS only

    # CORS Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "https://interview-mind-ai-three.vercel.app",
    ]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]

    # Interview Defaults & Adaptive Difficulty Thresholds
    DEFAULT_MAX_QUESTIONS: int = 50
    MAX_INTERVIEW_QUESTIONS: int = 50
    DEFAULT_DIFFICULTY: str = "Easy"
    SCORE_UPGRADE_THRESHOLD: int = 8
    SCORE_DOWNGRADE_THRESHOLD: int = 4

    model_config: ClassVar[dict] = {
        "env_file": [".env", "backend/.env"],
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore",
    }


settings = Settings()


def _export_backend_env() -> None:
    """Make backend/.env values visible to modules that read os.environ (code execution, Ollama client).

    Existing environment variables win. Sandboxed candidate processes never inherit os.environ: they are
    started with an explicit minimal environment (app.execution.sandbox.minimal_env).
    """
    from pathlib import Path

    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)


_export_backend_env()
