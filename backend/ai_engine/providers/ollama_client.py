"""Centralized, provider-independent access to a local Ollama server.

Every AI call in InterviewMind (chat generation, structured JSON output and
embeddings) goes through :class:`OllamaClient`. Application code never talks to
the Ollama HTTP API directly, so models, timeouts and retry policy are changed
in configuration only.

Design rules
------------
* Failures raise typed :class:`AIProviderError` subclasses. Nothing in this
  module fabricates a response when the model is unavailable.
* Structured output uses Ollama's native ``format`` (JSON schema) support and is
  validated with Pydantic before it is returned.
* Retries are bounded and only applied to transient failures (connection
  errors, timeouts, 5xx). A 4xx such as "model not found" fails immediately.
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Type, TypeVar

import httpx

# --- in-flight chat tracking ------------------------------------------------------------------------------
# Ollama serves one generation at a time on this hardware. Background CPU work (the semantic index build)
# checks this counter and pauses while a chat generation runs, so it does not slow the user-facing request.
_inflight_lock = threading.Lock()
_inflight_chats = 0
_idle_event = threading.Event()
_idle_event.set()


def _chat_started() -> None:
    global _inflight_chats
    with _inflight_lock:
        _inflight_chats += 1
        _idle_event.clear()


def _chat_finished() -> None:
    global _inflight_chats
    with _inflight_lock:
        _inflight_chats = max(0, _inflight_chats - 1)
        if _inflight_chats == 0:
            _idle_event.set()


def chats_in_flight() -> int:
    with _inflight_lock:
        return _inflight_chats


def wait_for_chat_idle(max_wait: float) -> bool:
    """Block until no chat generation is running (or ``max_wait`` seconds pass). Returns True when idle."""
    return _idle_event.wait(timeout=max(0.0, max_wait))
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

load_dotenv()

logger = logging.getLogger("interviewmind.ai_engine.ollama")

T = TypeVar("T", bound=BaseModel)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class AIProviderError(RuntimeError):
    """Base class for every local-AI failure."""


class OllamaUnavailableError(AIProviderError):
    """The Ollama server could not be reached."""


class OllamaTimeoutError(AIProviderError):
    """The request exceeded the configured timeout."""


class OllamaModelError(AIProviderError):
    """The model is missing, failed to load, or ran out of memory."""


class AIResponseError(AIProviderError):
    """The model answered, but the output was empty, not JSON or failed validation."""


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class OllamaConfig:
    base_url: str = "http://127.0.0.1:11434"
    chat_model: str = "qwen3:4b"
    fallback_chat_model: str = "qwen3:1.7b"
    embedding_model: str = "qwen3-embedding:0.6b"
    embedding_dimensions: int = 1024
    connect_timeout: float = 5.0
    request_timeout: float = 120.0
    max_retries: int = 2
    retry_backoff: float = 1.5
    temperature: float = 0.2
    num_ctx: int = 4096  # measured: 4096 -> 66% on the 4 GB GPU, ~20 tok/s; 8192 -> 55%, ~14 tok/s
    keep_alive: str = "30m"
    think: bool = False
    # Embedding model placement: 0 = CPU. Keeps the 4 GB GPU for the chat model.
    embedding_num_gpu: Optional[int] = 0
    # Output caps per task (tokens). At ~5 tok/s on an RTX 2050 these bound latency.
    max_tokens_question: int = 160
    max_tokens_evaluation: int = 600  # every list field is now required: ~260-380 tokens observed, headroom for long answers
    max_tokens_resume: int = 900

    @classmethod
    def from_env(cls) -> "OllamaConfig":
        return cls(
            # On Windows "localhost" resolves to ::1 first and a refused IPv6 connect costs ~2 s;
            # Ollama listens on IPv4 by default, so use the loopback address directly.
            base_url=re.sub(r"//localhost(?=[:/]|$)", "//127.0.0.1", os.getenv("OLLAMA_BASE_URL", cls.base_url)).rstrip("/"),
            chat_model=os.getenv("OLLAMA_CHAT_MODEL", cls.chat_model).strip(),
            fallback_chat_model=os.getenv("OLLAMA_FALLBACK_CHAT_MODEL", cls.fallback_chat_model).strip(),
            embedding_model=os.getenv("OLLAMA_EMBEDDING_MODEL", cls.embedding_model).strip(),
            embedding_dimensions=_env_int("OLLAMA_EMBEDDING_DIMENSIONS", cls.embedding_dimensions),
            connect_timeout=_env_float("OLLAMA_CONNECT_TIMEOUT_SECONDS", cls.connect_timeout),
            request_timeout=_env_float("OLLAMA_REQUEST_TIMEOUT_SECONDS", cls.request_timeout),
            max_retries=max(0, _env_int("OLLAMA_MAX_RETRIES", cls.max_retries)),
            retry_backoff=_env_float("OLLAMA_RETRY_BACKOFF_SECONDS", cls.retry_backoff),
            temperature=_env_float("OLLAMA_TEMPERATURE", cls.temperature),
            num_ctx=_env_int("OLLAMA_NUM_CTX", cls.num_ctx),
            keep_alive=os.getenv("OLLAMA_KEEP_ALIVE", cls.keep_alive),
            think=os.getenv("OLLAMA_THINK", "false").strip().lower() in ("1", "true", "yes"),
            embedding_num_gpu=(
                None if os.getenv("OLLAMA_EMBEDDING_NUM_GPU", "0").strip().lower() in ("", "auto")
                else _env_int("OLLAMA_EMBEDDING_NUM_GPU", 0)
            ),
            max_tokens_question=_env_int("OLLAMA_MAX_TOKENS_QUESTION", cls.max_tokens_question),
            max_tokens_evaluation=_env_int("OLLAMA_MAX_TOKENS_EVALUATION", cls.max_tokens_evaluation),
            max_tokens_resume=_env_int("OLLAMA_MAX_TOKENS_RESUME", cls.max_tokens_resume),
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def strip_reasoning(text: str) -> str:
    """Remove any <think>...</think> block a reasoning model may still emit."""
    return _THINK_BLOCK.sub("", text or "").strip()


def extract_json(text: str) -> Any:
    """Parse a JSON value from model text, tolerating code fences and leading prose."""
    cleaned = strip_reasoning(text)
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                pass
    raise AIResponseError("Model output was not valid JSON.")


@dataclass
class ChatResult:
    content: str
    model: str
    duration_seconds: float
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


class OllamaClient:
    """Thread-safe synchronous Ollama client shared by all AI services."""

    def __init__(self, config: Optional[OllamaConfig] = None, transport: Optional[httpx.BaseTransport] = None) -> None:
        self.config = config or OllamaConfig.from_env()
        self._transport = transport
        self._client: Optional[httpx.Client] = None
        self._lock = threading.Lock()
        # Monotonic time until which the server counts as down after a connection failure (see _post).
        self._down_until = 0.0
        self._down_error: Optional[OllamaUnavailableError] = None

    # -- transport ---------------------------------------------------------
    def _http(self) -> httpx.Client:
        with self._lock:
            if self._client is None:
                self._client = httpx.Client(
                    base_url=self.config.base_url,
                    timeout=httpx.Timeout(self.config.request_timeout, connect=self.config.connect_timeout),
                    transport=self._transport,
                )
            return self._client

    def close(self) -> None:
        with self._lock:
            if self._client is not None:
                self._client.close()
                self._client = None

    def _post(self, path: str, payload: Dict[str, Any], timeout: Optional[float] = None) -> Dict[str, Any]:
        # Fail fast while the server is known to be down: without this every AI call of one answer (evaluation,
        # question generation, embeddings) repeats the full retry/backoff, so an answer took ~30 s with Ollama stopped.
        if self._down_error is not None and time.monotonic() < self._down_until:
            raise OllamaUnavailableError(str(self._down_error))
        attempts = self.config.max_retries + 1
        last_exc: Optional[Exception] = None
        for attempt in range(attempts):
            try:
                kwargs: Dict[str, Any] = {"json": payload}
                if timeout is not None:
                    kwargs["timeout"] = httpx.Timeout(timeout, connect=self.config.connect_timeout)
                response = self._http().post(path, **kwargs)
            except httpx.TimeoutException as exc:
                # Not retried: a generation that hit the timeout will hit it again on the same hardware.
                raise OllamaTimeoutError(f"Ollama request to {path} timed out.") from exc
            except httpx.TransportError as exc:
                last_exc = OllamaUnavailableError(
                    f"Cannot reach Ollama at {self.config.base_url}. Is `ollama serve` running?"
                )
                last_exc.__cause__ = exc
            else:
                self._down_error = None
                if response.status_code < 400:
                    try:
                        return response.json()
                    except ValueError as exc:
                        raise AIResponseError("Ollama returned a non-JSON HTTP body.") from exc
                detail = self._error_detail(response)
                if response.status_code == 404 or "not found" in detail.lower():
                    raise OllamaModelError(
                        f"Model '{payload.get('model')}' is not available. Run `ollama pull {payload.get('model')}`."
                    )
                if response.status_code < 500:
                    raise AIProviderError(f"Ollama rejected the request ({response.status_code}): {detail}")
                lowered = detail.lower()
                if "memory" in lowered or "out of memory" in lowered:
                    raise OllamaModelError(f"Insufficient memory to run '{payload.get('model')}': {detail}")
                last_exc = OllamaModelError(f"Ollama server error ({response.status_code}): {detail}")
            if attempt < attempts - 1:
                delay = self.config.retry_backoff * (attempt + 1)
                logger.warning("Ollama %s failed (%s); retry %d/%d in %.1fs", path, last_exc, attempt + 1, attempts - 1, delay)
                time.sleep(delay)
        assert last_exc is not None
        if isinstance(last_exc, OllamaUnavailableError):
            self._down_error = last_exc
            self._down_until = time.monotonic() + _env_float("OLLAMA_DOWN_COOLDOWN_SECONDS", 15.0)
        raise last_exc

    @staticmethod
    def _error_detail(response: httpx.Response) -> str:
        try:
            body = response.json()
            return str(body.get("error") or body)[:300]
        except ValueError:
            return response.text[:300]

    # -- chat ----------------------------------------------------------------
    def chat(
        self,
        messages: Sequence[Dict[str, str]],
        *args: Any,
        **kwargs: Any,
    ) -> ChatResult:
        """Run a chat completion (see ``_chat``) and record that a generation is in flight."""
        _chat_started()
        try:
            return self._chat(messages, *args, **kwargs)
        finally:
            _chat_finished()

    def _chat(
        self,
        messages: Sequence[Dict[str, str]],
        *,
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None,
        timeout: Optional[float] = None,
        use_fallback_model: bool = True,
        num_ctx: Optional[int] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResult:
        """Run a chat completion. Falls back to the smaller model only for model/memory errors."""
        primary = model or self.config.chat_model
        try:
            return self._chat_once(primary, messages, json_schema, temperature, timeout, num_ctx, max_tokens)
        except OllamaModelError as exc:
            fallback = self.config.fallback_chat_model
            if not use_fallback_model or not fallback or fallback == primary:
                raise
            logger.warning("Primary model '%s' failed (%s); using fallback model '%s'.", primary, exc, fallback)
            return self._chat_once(fallback, messages, json_schema, temperature, timeout, num_ctx, max_tokens)

    def _chat_once(
        self,
        model: str,
        messages: Sequence[Dict[str, str]],
        json_schema: Optional[Dict[str, Any]],
        temperature: Optional[float],
        timeout: Optional[float],
        num_ctx: Optional[int] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResult:
        payload: Dict[str, Any] = {
            "model": model,
            "messages": list(messages),
            "stream": False,
            "think": self.config.think,
            "keep_alive": self.config.keep_alive,
            "options": {
                "temperature": self.config.temperature if temperature is None else temperature,
                "num_ctx": num_ctx or self.config.num_ctx,
            },
        }
        if max_tokens:
            payload["options"]["num_predict"] = int(max_tokens)
        if json_schema is not None:
            payload["format"] = json_schema
        started = time.perf_counter()
        data = self._post("/api/chat", payload, timeout=timeout)
        elapsed = time.perf_counter() - started
        content = strip_reasoning(str((data.get("message") or {}).get("content") or ""))
        if not content:
            raise AIResponseError(f"Model '{model}' returned an empty response.")
        logger.info(
            "Ollama chat model=%s duration=%.2fs prompt_tokens=%s completion_tokens=%s",
            model, elapsed, data.get("prompt_eval_count"), data.get("eval_count"),
        )
        # Ollama silently truncates prompts that overflow num_ctx and silently stops at num_predict.
        # Make both visible (sizes only; never content) so a cut-off answer is not mistaken for a model error.
        ctx = payload["options"]["num_ctx"]
        used = int(data.get("prompt_eval_count") or 0) + int(data.get("eval_count") or 0)
        if used >= ctx - 16:
            logger.warning("Ollama context window full for model=%s (%d of num_ctx=%d tokens); the prompt may "
                           "have been truncated. Raise OLLAMA_NUM_CTX or shorten the prompt.", model, used, ctx)
        if data.get("done_reason") == "length":
            logger.warning("Ollama output for model=%s stopped at the token limit (num_predict=%s).",
                           model, payload["options"].get("num_predict"))
        return ChatResult(
            content=content,
            model=model,
            duration_seconds=elapsed,
            prompt_tokens=data.get("prompt_eval_count"),
            completion_tokens=data.get("eval_count"),
            raw=data,
        )

    def chat_structured(
        self,
        messages: Sequence[Dict[str, str]],
        schema: Type[T],
        *,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        timeout: Optional[float] = None,
        validation_retries: int = 1,
        num_ctx: Optional[int] = None,
        max_tokens: Optional[int] = None,
    ) -> T:
        """Return a Pydantic-validated object, using Ollama's JSON-schema structured output."""
        json_schema = schema.model_json_schema()
        last_error: Optional[Exception] = None
        convo = list(messages)
        for attempt in range(validation_retries + 1):
            result = self.chat(
                convo, model=model, json_schema=json_schema, temperature=temperature, timeout=timeout, num_ctx=num_ctx,
                max_tokens=max_tokens,
            )
            try:
                return schema.model_validate(extract_json(result.content))
            except (AIResponseError, ValidationError) as exc:
                last_error = exc
                logger.warning("Structured output failed validation (attempt %d): %s", attempt + 1, str(exc)[:300])
                convo = list(messages) + [
                    {"role": "assistant", "content": result.content[:2000]},
                    {"role": "user", "content": "That output did not match the required JSON schema. Return only valid JSON matching the schema."},
                ]
        raise AIResponseError(f"Structured output failed validation: {last_error}")

    # -- embeddings ----------------------------------------------------------
    def embed(self, texts: Sequence[str], *, model: Optional[str] = None, timeout: Optional[float] = None) -> List[List[float]]:
        if not texts:
            return []
        model_name = model or self.config.embedding_model
        payload: Dict[str, Any] = {"model": model_name, "input": list(texts), "keep_alive": self.config.keep_alive, "truncate": True}
        if self.config.embedding_num_gpu is not None:
            payload["options"] = {"num_gpu": self.config.embedding_num_gpu}
        data = self._post("/api/embed", payload, timeout=timeout)
        vectors = data.get("embeddings") or []
        if len(vectors) != len(texts):
            raise AIResponseError(f"Expected {len(texts)} embeddings from '{model_name}', got {len(vectors)}.")
        expected = self.config.embedding_dimensions
        for vec in vectors:
            if len(vec) != expected:
                raise AIResponseError(
                    f"Embedding model '{model_name}' returned {len(vec)} dimensions; "
                    f"OLLAMA_EMBEDDING_DIMENSIONS is {expected}. Refusing to mix vector sizes."
                )
        return [list(map(float, v)) for v in vectors]

    # -- health --------------------------------------------------------------
    def list_models(self) -> List[str]:
        try:
            response = self._http().get("/api/tags", timeout=httpx.Timeout(self.config.connect_timeout))
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Cannot reach Ollama at {self.config.base_url}.") from exc
        return [m.get("name", "") for m in response.json().get("models", [])]

    def health(self) -> Dict[str, Any]:
        """Report server reachability and whether each configured model is installed."""
        wanted = {
            "chat_model": self.config.chat_model,
            "fallback_chat_model": self.config.fallback_chat_model,
            "embedding_model": self.config.embedding_model,
        }
        try:
            installed = self.list_models()
        except OllamaUnavailableError as exc:
            return {"status": "unavailable", "base_url": self.config.base_url, "error": str(exc), "models": wanted}

        def present(name: str) -> bool:
            if not name:
                return False
            base = name if ":" in name else f"{name}:latest"
            return name in installed or base in installed

        models = {key: {"name": name, "installed": present(name)} for key, name in wanted.items() if name}
        required_ok = models["chat_model"]["installed"] and models["embedding_model"]["installed"]
        return {
            "status": "ok" if required_ok else "degraded",
            "base_url": self.config.base_url,
            "models": models,
        }

    def warm_up(self) -> None:
        """Load the chat and embedding models into memory so the first user request is not slow."""
        try:
            self._post(
                "/api/generate",
                {"model": self.config.chat_model, "prompt": "", "keep_alive": self.config.keep_alive,
                 "options": {"num_ctx": self.config.num_ctx}},  # same num_ctx as real calls: no reload later
            )
            self.embed(["warm up"])
            logger.info("Ollama models warmed up (%s, %s).", self.config.chat_model, self.config.embedding_model)
        except AIProviderError as exc:
            logger.warning("Ollama warm-up skipped: %s", exc)


_default_client: Optional[OllamaClient] = None
_default_lock = threading.Lock()


def get_ollama_client() -> OllamaClient:
    global _default_client
    with _default_lock:
        if _default_client is None:
            _default_client = OllamaClient()
        return _default_client


def set_ollama_client(client: Optional[OllamaClient]) -> None:
    """Replace the shared client (used by tests and after config reloads)."""
    global _default_client
    with _default_lock:
        _default_client = client
