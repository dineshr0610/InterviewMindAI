"""
Pytest configuration and shared fixtures for backend testing.

No test may reach a real model server: an autouse fixture installs a fake
Ollama client whose network methods raise ``OllamaUnavailableError`` (the same
failure the app sees when Ollama is not running). Tests that need model output
mock ``OllamaChatModel.invoke`` / the client explicitly. Real-model checks live
in ``tests/integration`` and are skipped unless ``RUN_OLLAMA_INTEGRATION=1``.
"""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator, Generator

import pytest
from httpx import AsyncClient, ASGITransport

from main import app

_SOURCE_CATALOG = None


def pytest_configure(config):
    """Load the canonical catalogue for tests from the versioned source files.

    Production reads it from the database (Supabase). Tests use the same normalisation
    pipeline in memory (``source='source_bundle'``) so they need no database.
    """
    global _SOURCE_CATALOG
    from app.data.bundle import build_bundle
    from app.data.catalog import catalog_from_bundle, set_catalog

    _SOURCE_CATALOG = catalog_from_bundle(build_bundle())
    set_catalog(_SOURCE_CATALOG)


@pytest.fixture(autouse=True)
def canonical_catalog():
    """Each test starts with the source catalogue (tests may replace it)."""
    from app.data.catalog import set_catalog

    set_catalog(_SOURCE_CATALOG)
    yield
    set_catalog(_SOURCE_CATALOG)


@pytest.fixture(scope="session")
def _unit_test_db_url(tmp_path_factory) -> str:
    return f"sqlite+aiosqlite:///{tmp_path_factory.mktemp('db') / 'unit_tests.db'}"


@pytest.fixture(autouse=True)
def isolated_database(request, monkeypatch, _unit_test_db_url):
    """Unit tests never touch a remote database.

    ``app.core.database`` builds its engine at import time from DATABASE_URL in backend/.env (the Supabase
    pooler). Without this fixture, any code path that uses the global engine (health ping, startup, routes
    without a session override) opened real network connections. Every test gets a local SQLite engine, and
    any attempt to open a PostgreSQL connection fails loudly. Real-database tests opt out with
    ``@pytest.mark.supabase_integration``.
    """
    if request.node.get_closest_marker("supabase_integration"):
        yield
        return
    import asyncpg
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    from app.core import database as db_module

    engine = db_module._build_engine(_unit_test_db_url)
    monkeypatch.setattr(db_module, "engine", engine)
    monkeypatch.setattr(db_module, "db_url", _unit_test_db_url)
    monkeypatch.setattr(db_module, "async_session_factory",
                        async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False))
    monkeypatch.setattr(db_module, "using_fallback_db", False)

    async def _no_remote_postgres(*args, **kwargs):
        raise RuntimeError("Unit tests must not connect to a PostgreSQL server (use @pytest.mark.supabase_integration).")

    monkeypatch.setattr(asyncpg, "connect", _no_remote_postgres)
    yield
    try:
        asyncio.get_event_loop().run_until_complete(engine.dispose())
    except Exception:  # pragma: no cover - best effort cleanup
        pass


@pytest.fixture(autouse=True)
def default_test_user(request, monkeypatch):
    """Most tests exercise features, not login: the auth dependency resolves to a fixed administrator.

    Tests that verify authentication itself carry ``@pytest.mark.real_auth``; they get the real dependency.
    Rate-limit counters are reset for every test.
    """
    from uuid import UUID

    from app.core.auth import AuthUser, get_current_user
    from app.core.ratelimit import reset_rate_limits
    from main import app

    reset_rate_limits()
    if request.node.get_closest_marker("real_auth"):
        from app.core.config import settings

        monkeypatch.setattr(settings, "AUTH_REQUIRED", True)  # these tests cover the sign-in-required deployment mode
        app.dependency_overrides.pop(get_current_user, None)
        yield
        return
    user = AuthUser(id=UUID("00000000-0000-0000-0000-00000000aaaa"), email="test@example.com",
                    display_name="Test User", role="admin")
    app.dependency_overrides[get_current_user] = lambda: user
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create a single event loop for the test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


class OfflineOllamaClient:
    """Stand-in client: configuration is real, every model call fails as 'unavailable'."""

    def __init__(self) -> None:
        from ai_engine.providers.ollama_client import OllamaConfig

        self.config = OllamaConfig()

    def _fail(self, *args, **kwargs):
        from ai_engine.providers.ollama_client import OllamaUnavailableError

        raise OllamaUnavailableError("Ollama disabled in unit tests")

    chat = chat_structured = embed = list_models = _fail

    def health(self):
        return {"status": "unavailable", "base_url": "test", "error": "disabled in unit tests", "models": {}}

    def warm_up(self):
        return None


@pytest.fixture(autouse=True)
def offline_local_ai(request, monkeypatch):
    """Isolate every test from the real Ollama server and from cross-test caches."""
    if request.node.get_closest_marker("ollama_integration"):
        yield
        return

    from ai_engine.providers import ollama_client
    from ai_engine.vectorstores import supabase_store
    from app.resume_processing.ai_insights import get_insights_service

    ollama_client.set_ollama_client(OfflineOllamaClient())
    get_insights_service().clear()
    supabase_store.circuit.reset()
    # Unit tests never reach a remote database: the pgvector store reads these at call time.
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "")
    monkeypatch.setenv("AI_WARMUP_ON_STARTUP", "false")
    monkeypatch.setenv("RESUME_AI_MODE", "off")  # AI insights have their own tests with a fake Ollama client
    monkeypatch.setattr("app.core.config.settings.AI_WARMUP_ON_STARTUP", False)
    monkeypatch.setattr("app.core.config.settings.LOCAL_SEMANTIC_INDEX", False)

    # Same canned response the suite used before the migration, so resume-analysis
    # tests that do not patch the LLM keep their established expectations.
    from langchain_core.messages import AIMessage
    from ai_engine.models.llm import OllamaChatModel

    def mock_invoke(*args, **kwargs):
        return AIMessage(
            content='{"summary": "Mock summary", "core_requirements": '
            '[{"requirement": "Mock Req", "status": "missing_evidence", "confidence": 0.0}]}'
        )

    monkeypatch.setattr(OllamaChatModel, "invoke", mock_invoke)
    yield
    ollama_client.set_ollama_client(None)
    get_insights_service().clear()


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async test client for API testing."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
