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
    SQLITE_FALLBACK_URL: str = "sqlite+aiosqlite:///./interviewmind_local.db"

    # Supabase Credentials
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SECRET_KEY: str = ""

    # Local AI (Ollama). The ai_engine reads the same variables via OllamaConfig.from_env().
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_CHAT_MODEL: str = "qwen3:4b"
    OLLAMA_FALLBACK_CHAT_MODEL: str = "qwen3:1.7b"
    OLLAMA_EMBEDDING_MODEL: str = "qwen3-embedding:0.6b"
    OLLAMA_EMBEDDING_DIMENSIONS: int = 1024
    # Load models into memory and build the local semantic index at startup.
    AI_WARMUP_ON_STARTUP: bool = True
    LOCAL_SEMANTIC_INDEX: bool = True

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
