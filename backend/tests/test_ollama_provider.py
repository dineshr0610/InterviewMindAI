"""Unit tests for the centralized Ollama client (no real server; httpx.MockTransport)."""

from __future__ import annotations

import json
from typing import List

import httpx
import pytest
from pydantic import BaseModel

from ai_engine.providers.ollama_client import (
    AIProviderError,
    AIResponseError,
    OllamaClient,
    OllamaConfig,
    OllamaModelError,
    OllamaUnavailableError,
    extract_json,
    strip_reasoning,
)

CFG = OllamaConfig(
    base_url="http://ollama.test", chat_model="primary:4b", fallback_chat_model="small:1b",
    embedding_model="emb:0.6b", embedding_dimensions=4, max_retries=1, retry_backoff=0.0,
)


def make_client(handler) -> OllamaClient:
    return OllamaClient(CFG, transport=httpx.MockTransport(handler))


def chat_reply(content: str, model: str = "primary:4b") -> httpx.Response:
    return httpx.Response(200, json={"model": model, "message": {"role": "assistant", "content": content}, "eval_count": 5})


class Answer(BaseModel):
    question: str


def test_chat_returns_content_and_sends_expected_payload():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return chat_reply("hello")

    result = make_client(handler).chat([{"role": "user", "content": "hi"}], json_schema={"type": "object"})
    assert result.content == "hello"
    assert seen["model"] == "primary:4b"
    assert seen["stream"] is False
    assert seen["think"] is False
    assert seen["format"] == {"type": "object"}


def test_reasoning_block_is_stripped():
    assert strip_reasoning("<think>secret plan</think>\n{\"a\": 1}") == '{"a": 1}'
    assert extract_json("```json\n{\"a\": 2}\n```") == {"a": 2}
    assert extract_json("Sure! {\"a\": 3} hope that helps") == {"a": 3}


def test_extract_json_rejects_prose():
    with pytest.raises(AIResponseError):
        extract_json("I cannot answer that.")


def test_empty_response_is_an_error_not_a_blank_result():
    client = make_client(lambda r: chat_reply("   "))
    with pytest.raises(AIResponseError):
        client.chat([{"role": "user", "content": "hi"}], use_fallback_model=False)


def test_missing_model_uses_fallback_model():
    calls: List[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        model = json.loads(request.content)["model"]
        calls.append(model)
        if model == "primary:4b":
            return httpx.Response(404, json={"error": "model 'primary:4b' not found"})
        return chat_reply("from fallback", model=model)

    result = make_client(handler).chat([{"role": "user", "content": "hi"}])
    assert result.content == "from fallback"
    assert result.model == "small:1b"
    assert calls == ["primary:4b", "small:1b"]


def test_out_of_memory_is_a_model_error():
    client = make_client(lambda r: httpx.Response(500, json={"error": "model requires more system memory"}))
    with pytest.raises(OllamaModelError):
        client.chat([{"role": "user", "content": "hi"}], use_fallback_model=False)


def test_server_down_raises_unavailable_after_bounded_retries():
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        raise httpx.ConnectError("connection refused")

    with pytest.raises(OllamaUnavailableError):
        make_client(handler).chat([{"role": "user", "content": "hi"}])
    assert attempts["n"] == CFG.max_retries + 1  # no fallback-model retry for a dead server


def test_server_down_is_remembered_so_later_calls_fail_fast():
    """After the retries are exhausted the next calls must not repeat the retry/backoff (QA: ~30 s per answer)."""
    calls: List[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        raise httpx.ConnectError("refused")

    client = make_client(handler)
    with pytest.raises(OllamaUnavailableError):
        client.chat([{"role": "user", "content": "hi"}])
    first = len(calls)
    assert first == CFG.max_retries + 1
    with pytest.raises(OllamaUnavailableError):
        client.embed(["x"])
    assert len(calls) == first  # no new HTTP attempt inside the cooldown


def test_bad_request_is_not_retried():
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        return httpx.Response(400, json={"error": "invalid format"})

    with pytest.raises(AIProviderError):
        make_client(handler).chat([{"role": "user", "content": "hi"}])
    assert attempts["n"] == 1


def test_structured_output_validates_and_retries_once():
    replies = iter(['{"wrong": 1}', '{"question": "What is an index?"}'])
    client = make_client(lambda r: chat_reply(next(replies)))
    result = client.chat_structured([{"role": "user", "content": "q"}], Answer)
    assert result.question == "What is an index?"


def test_structured_output_gives_up_with_error():
    client = make_client(lambda r: chat_reply('{"wrong": 1}'))
    with pytest.raises(AIResponseError):
        client.chat_structured([{"role": "user", "content": "q"}], Answer, validation_retries=1)


def test_embed_validates_count_and_dimensions():
    ok = make_client(lambda r: httpx.Response(200, json={"embeddings": [[0.1, 0.2, 0.3, 0.4]]}))
    assert ok.embed(["a"]) == [[0.1, 0.2, 0.3, 0.4]]

    wrong_dims = make_client(lambda r: httpx.Response(200, json={"embeddings": [[0.1, 0.2]]}))
    with pytest.raises(AIResponseError, match="dimensions"):
        wrong_dims.embed(["a"])

    wrong_count = make_client(lambda r: httpx.Response(200, json={"embeddings": []}))
    with pytest.raises(AIResponseError):
        wrong_count.embed(["a", "b"])


def test_health_reports_missing_models():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"models": [{"name": "primary:4b"}]})

    health = make_client(handler).health()
    assert health["status"] == "degraded"
    assert health["models"]["chat_model"]["installed"] is True
    assert health["models"]["embedding_model"]["installed"] is False


def test_health_when_server_unreachable():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    assert make_client(handler).health()["status"] == "unavailable"


def test_llm_runnable_converts_langchain_messages():
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_core.prompts import PromptTemplate
    from ai_engine.models.llm import to_ollama_messages

    assert to_ollama_messages("hi") == [{"role": "user", "content": "hi"}]
    assert to_ollama_messages([SystemMessage(content="s"), HumanMessage(content="u")]) == [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "u"},
    ]
    prompt = PromptTemplate.from_template("Q: {x}").invoke({"x": "1"})
    assert to_ollama_messages(prompt) == [{"role": "user", "content": "Q: 1"}]


def test_no_gemini_dependency_remains_importable():
    import importlib.util

    assert importlib.util.find_spec("ai_engine.key_pool") is None


def test_localhost_base_url_is_normalised_to_ipv4(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434/")
    assert OllamaConfig.from_env().base_url == "http://127.0.0.1:11434"
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://gpu-box.local:11434")
    assert OllamaConfig.from_env().base_url == "http://gpu-box.local:11434"
