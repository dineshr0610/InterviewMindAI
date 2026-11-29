"""Regression tests for interview-start latency and AI reliability (no real Ollama, no network)."""

from __future__ import annotations

import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from ai_engine.providers import ai_queue
from ai_engine.providers import ollama_client
from ai_engine.services import interview_service as ai_interview
from ai_engine.services.question_controller import AdaptiveQuestionController
from ai_engine.vectorstores import supabase_store


def test_controller_fallback_exists_and_skips_asked_questions():
    controller = AdaptiveQuestionController("Python")
    first = controller.fallback("Medium", [])
    assert first and "Python" in first
    second = controller.fallback("Medium", [first])
    assert second != first


def test_question_invoke_refuses_when_budget_spent():
    llm = MagicMock()
    with pytest.raises(ai_interview.QuestionBudgetExceeded):
        ai_interview._question_invoke(llm, "prompt", time.monotonic() + 1)
    llm.invoke.assert_not_called()


def test_question_invoke_passes_remaining_time_and_no_slow_fallback_model():
    llm = MagicMock()
    ai_interview._question_invoke(llm, "prompt", time.monotonic() + 20)
    kwargs = llm.invoke.call_args.kwargs
    assert 15 < kwargs["timeout"] <= 20
    assert kwargs["use_fallback_model"] is False


def test_ai_queue_reports_busy_while_background_job_runs():
    release = threading.Event()
    future = ai_queue.submit(release.wait, 5)
    try:
        assert ai_queue.busy() is True
    finally:
        release.set()
        future.result(timeout=5)
    deadline = time.time() + 2
    while ai_queue.busy() and time.time() < deadline:
        time.sleep(0.01)
    assert ai_queue.busy() is False


def test_chat_in_flight_counter_and_idle_wait():
    ollama_client._chat_started()
    try:
        assert ollama_client.chats_in_flight() == 1
        assert ollama_client.wait_for_chat_idle(0.05) is False
    finally:
        ollama_client._chat_finished()
    assert ollama_client.chats_in_flight() == 0
    assert ollama_client.wait_for_chat_idle(0.05) is True


def test_question_generation_skips_model_while_background_generation_runs(monkeypatch):
    """Interview start must not wait for the GPU held by resume insights; it uses a bank question."""
    monkeypatch.setattr(ai_interview, "_background_generation_running", lambda: True)
    calls = []
    monkeypatch.setattr(ai_interview, "_question_invoke", lambda *a, **k: calls.append(a) or None)
    service = ai_interview.InterviewService()
    started = time.perf_counter()
    result = service.generate_question(
        "Python", "Medium", [], resume_text="Built a Flask API in Python", role="Python Developer",
        resume_match={"role": "Python Developer"}, interview_phase="resume_phase",
    )
    assert calls == []
    assert time.perf_counter() - started < 10
    assert isinstance(result, dict) and (result.get("question") or result.get("answer"))


def test_pgvector_disabled_by_default_makes_no_calls(monkeypatch):
    monkeypatch.setattr(supabase_store, "PGVECTOR_ENABLED", False)
    with patch.object(supabase_store.embedding_provider, "embed_query") as embed, \
         patch("ai_engine.vectorstores.supabase_store.httpx.post") as post:
        assert supabase_store.SupabaseVectorRetriever().get_filtered_documents("binary search") == []
    embed.assert_not_called()
    post.assert_not_called()


def test_pgvector_missing_rpc_disables_retrieval_until_restart(monkeypatch):
    monkeypatch.setattr(supabase_store, "PGVECTOR_ENABLED", True)
    monkeypatch.setenv("SUPABASE_URL", "https://example.invalid")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "test-key")
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///x.db")
    supabase_store.circuit.reset()
    response = MagicMock(status_code=404, text="not found")
    dims = supabase_store.embedding_provider.DIMENSIONS
    try:
        with patch.object(supabase_store.embedding_provider, "embed_query", return_value=[0.0] * dims) as embed, \
             patch("ai_engine.vectorstores.supabase_store.httpx.post", return_value=response) as post:
            retriever = supabase_store.SupabaseVectorRetriever()
            assert retriever.get_filtered_documents("q1") == []
            assert retriever.get_filtered_documents("q2") == []
        assert post.call_count == 1          # second call short-circuits: no repeated 404s
        assert embed.call_count == 1
        assert supabase_store.circuit.is_open()
    finally:
        supabase_store.circuit.reset()


def test_index_build_pauses_while_chat_runs(monkeypatch, tmp_path):
    from ai_engine.services import local_vector_index as lvi

    order = []

    class Embedder:
        MODEL, DIMENSIONS = "fake", 4

        def embed_documents(self, texts, batch_size=32):
            order.append(("embed", ollama_client.chats_in_flight()))
            return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

    ollama_client._chat_started()
    timer = threading.Timer(0.2, ollama_client._chat_finished)
    timer.start()
    index = lvi.LocalVectorIndex(embedder=Embedder(), cache_dir=tmp_path)
    assert index.build([{"id": "1", "question": "q"}], "fingerprint", batch_size=1)
    timer.join()
    assert order == [("embed", 0)]          # embedding waited until the chat finished


# --- Regression tests for the three should-fix issues (2026-11-29) ------------------------------------------------

def test_busy_counter_released_when_future_cancelled_or_submit_fails(monkeypatch):
    import concurrent.futures

    release = threading.Event()
    running = ai_queue.submit(release.wait, 5)          # occupies the single worker
    queued = ai_queue.submit(lambda: None)                # waits behind it
    assert queued.cancel() is True                        # cancelled before it ever runs
    release.set()
    running.result(timeout=5)
    deadline = time.time() + 2
    while ai_queue.busy() and time.time() < deadline:
        time.sleep(0.01)
    assert ai_queue.busy() is False                       # the cancelled job did not leak the counter

    class Broken:
        def submit(self, *a, **k):
            raise RuntimeError("cannot schedule new futures after shutdown")

    monkeypatch.setattr(ai_queue, "_executor", Broken())
    with pytest.raises(RuntimeError):
        ai_queue.submit(lambda: None)
    assert ai_queue.busy() is False
    monkeypatch.setattr(ai_queue, "_executor", None)


def test_bank_fallback_applies_the_callers_topic_check():
    from ai_engine.services.question_bank_service import bank_fallback_question

    first = bank_fallback_question("Backend Developer", "Caching", "medium", [])
    assert first is not None
    rejected = {first["question"]}
    second = bank_fallback_question("Backend Developer", "Caching", "medium", [], accept=lambda t: t not in rejected)
    assert second is not None and second["question"] not in rejected
    assert bank_fallback_question("Backend Developer", "Caching", "medium", [], accept=lambda t: False) is None


@pytest.mark.asyncio
async def test_service_fallback_validates_topic_and_runs_off_the_event_loop(monkeypatch):
    """Without a resume, a bank question must still pass the topic check (it used to be compared with itself)."""
    import asyncio as aio
    from ai_engine.services import question_bank_service as qbs
    from app.services import interview_service as svc_mod

    seen_threads = []
    real = qbs.bank_fallback_question

    def spy(*a, **k):
        seen_threads.append(threading.current_thread() is threading.main_thread())
        return real(*a, **k)

    monkeypatch.setattr(qbs, "bank_fallback_question", spy)
    service = svc_mod.InterviewService.__new__(svc_mod.InterviewService)

    class FailingProvider:
        async def generate_question(self, **kwargs):
            raise RuntimeError("model unavailable")

    service.ai_provider = FailingProvider()
    text, meta = await service._retrieve_question(
        topic="Caching", difficulty="medium", previous_questions=[], resume_text=None,
        role_config={"name": "Backend Developer"},
    )
    assert text
    if meta.get("source") == "question_bank_fallback":
        assert "cach" in text.lower()                         # topic-aligned, not an arbitrary role question
    assert seen_threads and seen_threads[0] is False         # ran in a worker thread, not on the loop thread


@pytest.mark.asyncio
async def test_off_topic_bank_question_is_skipped_without_resume(monkeypatch):
    from ai_engine.services import question_bank_service as qbs
    from app.services import interview_service as svc_mod

    class FakeBank:
        def retrieve_candidates(self, *a, **k):
            return [{"question": "Explain the CSS box model and margin collapsing in detail."},
                    {"question": "How does caching with Redis reduce read latency for an API?"}]

    monkeypatch.setattr(qbs, "get_question_bank_service", lambda: FakeBank())
    service = svc_mod.InterviewService.__new__(svc_mod.InterviewService)

    class FailingProvider:
        async def generate_question(self, **kwargs):
            raise RuntimeError("model unavailable")

    service.ai_provider = FailingProvider()
    text, meta = await service._retrieve_question(
        topic="Caching", difficulty="medium", previous_questions=[], resume_text=None,
        role_config={"name": "Backend Developer"},
    )
    assert meta["source"] == "question_bank_fallback"
    assert text.startswith("How does caching")          # the off-topic CSS question was rejected
