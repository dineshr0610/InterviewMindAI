"""Execution providers: *where* a program runs. Judging always happens in :mod:`app.execution.engine`.

Providers
---------
``local``   the in-process orchestrated OS sandbox (Job Object + AppContainer on Windows, rlimits + network
            namespace on Linux). Needs the language toolchains installed on the server.
``judge0``  a Judge0 CE compatible HTTP API (Judge0 Cloud via RapidAPI, a self-hosted Judge0, or any instance
            with the same API). Needs no local compilers.
``mock``    deterministic stand-in for automated tests. Refused when ``APP_ENV=production``.

Routing (environment, backend only):

    CODE_EXECUTION_PROVIDER=local|judge0|mock     default provider (default: local)
    CODE_EXECUTION_ROUTES=sql=local,python=local  per-language overrides (optional)

Judge0 settings: JUDGE0_BASE_URL, JUDGE0_AUTH_MODE (rapidapi|token|none), JUDGE0_API_KEY,
JUDGE0_RAPIDAPI_HOST (defaults to the URL host), JUDGE0_LANGUAGE_IDS (e.g. "python=100,java=91" to pin
versions), JUDGE0_TIMEOUT_SECONDS, JUDGE0_POLL_INTERVAL_SECONDS. The key is read only here and is never
returned by any API or logged.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

from app.execution.win_sandbox import RunOutcome

logger = logging.getLogger("interviewmind.execution.providers")

PROVIDERS = ("local", "judge0", "mock")


class ProviderError(RuntimeError):
    """The provider failed (outage, quota, malformed response). Results must not be accepted."""


def default_provider() -> str:
    value = os.environ.get("CODE_EXECUTION_PROVIDER", "local").strip().lower() or "local"
    return value if value in PROVIDERS else "local"


def route(language: str) -> str:
    routes = {}
    for part in os.environ.get("CODE_EXECUTION_ROUTES", "").split(","):
        if "=" in part:
            lang, prov = (x.strip().lower() for x in part.split("=", 1))
            if prov in PROVIDERS:
                routes[lang] = prov
    return routes.get(language, default_provider())


def production() -> bool:
    return os.environ.get("APP_ENV", "development").strip().lower() == "production"


# ============================================================================= usage + circuit breaker

class _Usage:
    """In-process counters (persisted per day by the service layer into code_execution_usage)."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.by_day: Dict[tuple, Dict[str, int]] = {}
        self.failures_in_row: Dict[str, int] = {}
        self.open_until: Dict[str, float] = {}
        self.last_error: Dict[str, str] = {}

    def record(self, provider: str, requests: int = 0, executions: int = 0, failed: bool = False,
               error: Optional[str] = None) -> None:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self.lock:
            row = self.by_day.setdefault((provider, day), {"provider_requests": 0, "executions": 0, "failures": 0})
            row["provider_requests"] += requests
            row["executions"] += executions
            if failed:
                row["failures"] += 1
                self.failures_in_row[provider] = self.failures_in_row.get(provider, 0) + 1
                self.last_error[provider] = (error or "")[:300]
                if self.failures_in_row[provider] >= CIRCUIT_THRESHOLD:
                    self.open_until[provider] = time.monotonic() + CIRCUIT_COOLDOWN_SECONDS
            elif executions:
                self.failures_in_row[provider] = 0

    def circuit_open(self, provider: str) -> bool:
        with self.lock:
            return self.open_until.get(provider, 0) > time.monotonic()

    def today(self, provider: str) -> Dict[str, int]:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self.lock:
            return dict(self.by_day.get((provider, day), {"provider_requests": 0, "executions": 0, "failures": 0}))


CIRCUIT_THRESHOLD = 3
CIRCUIT_COOLDOWN_SECONDS = 60.0
usage = _Usage()


def daily_quota(provider: str) -> Optional[int]:
    raw = os.environ.get(f"{provider.upper()}_DAILY_REQUEST_QUOTA") or os.environ.get("CODE_EXECUTION_DAILY_QUOTA")
    try:
        return int(raw) if raw else None
    except ValueError:
        return None


# ============================================================================= Judge0

@dataclass
class RemoteRun:
    outcome: RunOutcome
    compile_error: Optional[str]
    status_id: int
    status: str


# Judge0 status ids (GET /statuses)
J_QUEUE, J_PROCESSING, J_ACCEPTED, J_WRONG, J_TLE, J_COMPILE = 1, 2, 3, 4, 5, 6
J_RUNTIME = {7, 8, 9, 10, 11, 12}
J_INTERNAL, J_EXEC_FORMAT = 13, 14

LANGUAGE_PATTERNS = {
    "python": r"^Python \(3\.",
    "sql": r"^Python \(3\.",          # SQL problems run in our Python/SQLite harness
    "mongodb": r"^Python \(3\.",      # MongoDB problems run in our Python query-engine harness
    "bash": r"^Bash \(",
    "java": r"^Java \((OpenJDK|JDK) ",
    "javascript": r"^JavaScript \(Node\.js ",
    "typescript": r"^TypeScript \(",
    "c": r"^C \(GCC ",
    "cpp": r"^C\+\+ \(GCC ",
}
STARTUP_SECONDS = {"python": 1.0, "sql": 1.0, "mongodb": 1.0, "bash": 0.5, "java": 2.0, "javascript": 1.0, "typescript": 1.5, "c": 0.5, "cpp": 0.5}
EXTRA_MEMORY_MB = {"mongodb": 64, "bash": 32, "java": 384, "javascript": 192, "typescript": 192, "python": 64, "sql": 64, "c": 16, "cpp": 16}


def _version_key(name: str) -> tuple:
    nums = re.findall(r"\d+", name)
    return tuple(int(n) for n in nums[:4])


class Judge0Provider:
    name = "judge0"

    def __init__(self, transport=None) -> None:
        self.base_url = os.environ.get("JUDGE0_BASE_URL", "").strip().rstrip("/")
        self.auth_mode = os.environ.get("JUDGE0_AUTH_MODE", "rapidapi" if "rapidapi" in self.base_url else "token").strip().lower()
        self._key = os.environ.get("JUDGE0_API_KEY", "").strip()
        self.rapid_host = os.environ.get("JUDGE0_RAPIDAPI_HOST", "").strip() or (urlparse(self.base_url).hostname or "")
        self.timeout = float(os.environ.get("JUDGE0_TIMEOUT_SECONDS", "60"))
        self.poll_interval = float(os.environ.get("JUDGE0_POLL_INTERVAL_SECONDS", "0.8"))
        self.transport = transport
        self._languages: Optional[List[Dict[str, Any]]] = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ configuration
    def configured(self) -> tuple[bool, Optional[str]]:
        if not self.base_url.startswith("https://") and not self.base_url.startswith("http://localhost"):
            return False, "JUDGE0_BASE_URL is not set (https URL required)"
        if self.auth_mode in ("rapidapi", "token") and not self._key:
            return False, "JUDGE0_API_KEY is not set"
        return True, None

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json",
                   "User-Agent": "interviewmind-code-runner"}
        if self.auth_mode == "rapidapi":
            headers.update({"X-RapidAPI-Key": self._key, "X-RapidAPI-Host": self.rapid_host})
        elif self.auth_mode == "token":
            headers["X-Auth-Token"] = self._key
        return headers

    def _client(self):
        import httpx

        return httpx.Client(base_url=self.base_url, headers=self._headers(), timeout=httpx.Timeout(20.0, connect=10.0),
                            transport=self.transport, follow_redirects=False)

    def _request(self, client, method: str, path: str, **kwargs):
        """One HTTP request with bounded retries on 429/5xx. Never logs headers or bodies."""
        import httpx

        if usage.circuit_open(self.name):
            raise ProviderError("Judge0 is temporarily unavailable (circuit open after repeated failures).")
        quota = daily_quota(self.name)
        if quota is not None and usage.today(self.name)["provider_requests"] >= quota:
            raise ProviderError("The daily code-execution quota for Judge0 has been reached.")
        delay = 1.0
        for attempt in range(3):
            try:
                response = client.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                usage.record(self.name, requests=1, failed=True, error=type(exc).__name__)
                if attempt == 2:
                    raise ProviderError(f"Judge0 is unreachable ({type(exc).__name__}).") from exc
                time.sleep(delay)
                delay *= 2
                continue
            usage.record(self.name, requests=1)
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(delay if response.status_code != 429 else delay * 2)
                delay *= 2
                continue
            if response.status_code in (401, 403):
                usage.record(self.name, failed=True, error=f"HTTP {response.status_code}")
                raise ProviderError("Judge0 rejected the credentials (check JUDGE0_API_KEY / JUDGE0_AUTH_MODE).")
            if response.status_code == 429:
                usage.record(self.name, failed=True, error="HTTP 429")
                raise ProviderError("Judge0 rate limit or quota exceeded (HTTP 429).")
            if response.status_code >= 400:
                usage.record(self.name, failed=True, error=f"HTTP {response.status_code}")
                raise ProviderError(f"Judge0 returned HTTP {response.status_code}.")
            try:
                return response.json()
            except ValueError as exc:
                usage.record(self.name, failed=True, error="invalid JSON")
                raise ProviderError("Judge0 returned a malformed response.") from exc
        raise ProviderError("Judge0 request failed.")

    # ------------------------------------------------------------------ discovery
    def languages(self) -> List[Dict[str, Any]]:
        with self._lock:
            if self._languages is None:
                with self._client() as client:
                    data = self._request(client, "GET", "/languages")
                if not isinstance(data, list) or not all(isinstance(x, dict) and "id" in x and "name" in x for x in data):
                    raise ProviderError("Judge0 /languages returned an unexpected shape.")
                self._languages = [{"id": int(x["id"]), "name": str(x["name"])} for x in data
                                   if not x.get("is_archived")]
            return list(self._languages)

    def language_id(self, language: str) -> tuple[Optional[int], Optional[str]]:
        """(Judge0 language id, display name). Pins from JUDGE0_LANGUAGE_IDS win; otherwise the newest
        matching version is chosen."""
        pins = {}
        for part in os.environ.get("JUDGE0_LANGUAGE_IDS", "").split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                if v.strip().isdigit():
                    pins[k.strip().lower()] = int(v)
        langs = self.languages()
        if language in pins:
            match = next((x for x in langs if x["id"] == pins[language]), None)
            return (match["id"], match["name"]) if match else (None, None)
        pattern = LANGUAGE_PATTERNS.get(language)
        candidates = [x for x in langs if pattern and re.search(pattern, x["name"])]
        if not candidates:
            return None, None
        best = max(candidates, key=lambda x: _version_key(x["name"]))
        return best["id"], best["name"]

    def health(self) -> Dict[str, Any]:
        ok, reason = self.configured()
        if not ok:
            return {"provider": self.name, "status": "not_configured", "reason": reason}
        if usage.circuit_open(self.name):
            return {"provider": self.name, "status": "degraded", "reason": "circuit open after repeated failures",
                    "last_error": usage.last_error.get(self.name)}
        started = time.perf_counter()
        try:
            with self._client() as client:
                about = self._request(client, "GET", "/about")
            return {"provider": self.name, "status": "ok", "version": (about or {}).get("version"),
                    "latency_ms": round((time.perf_counter() - started) * 1000), "usage_today": usage.today(self.name)}
        except ProviderError as exc:
            return {"provider": self.name, "status": "down", "reason": str(exc)}

    # ------------------------------------------------------------------ execution
    def run_many(self, language: str, program: str, stdins: List[bytes], *, cpu_seconds: float, memory_mb: int,
                 compiler_options: Optional[str] = None) -> List[RemoteRun]:
        """One submission per stdin (batched up to 20), polled until finished. Raises ProviderError on any
        provider-side failure so that no partial/failed execution is ever accepted as a result."""
        ok, reason = self.configured()
        if not ok:
            raise ProviderError(f"Judge0 is not configured: {reason}.")
        lang_id, _ = self.language_id(language)
        if lang_id is None:
            raise ProviderError(f"Judge0 offers no runtime for {language}.")
        cpu = min(20.0, max(0.5, cpu_seconds + STARTUP_SECONDS.get(language, 1.0)))
        limits = {
            "cpu_time_limit": round(cpu, 2), "cpu_extra_time": 0.5, "wall_time_limit": round(min(30.0, cpu * 2 + 2), 2),
            "memory_limit": min(2_048_000, (memory_mb + EXTRA_MEMORY_MB.get(language, 64)) * 1024),
            "stack_limit": 128_000 if language in ("c", "cpp") else 64_000,
            "max_processes_and_or_threads": 64 if language in ("java", "javascript", "typescript") else 8,
            "enable_network": False, "max_file_size": 1024, "redirect_stderr_to_stdout": False,
        }
        encoded_source = base64.b64encode(program.encode("utf-8")).decode("ascii")
        submissions = []
        for stdin in stdins:
            sub = {"language_id": lang_id, "source_code": encoded_source,
                   "stdin": base64.b64encode(stdin).decode("ascii"), **limits}
            if compiler_options:
                sub["compiler_options"] = compiler_options
            submissions.append(sub)
        results: List[Optional[RemoteRun]] = [None] * len(stdins)
        deadline = time.monotonic() + self.timeout + cpu * len(stdins) / 4
        with self._client() as client:
            tokens: List[str] = []
            for start in range(0, len(submissions), 20):
                batch = submissions[start:start + 20]
                created = self._request(client, "POST", "/submissions/batch", params={"base64_encoded": "true"},
                                        json={"submissions": batch})
                if not isinstance(created, list) or len(created) != len(batch):
                    raise ProviderError("Judge0 batch response does not match the request.")
                for item in created:
                    token = (item or {}).get("token")
                    if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9-]{8,64}", token):
                        raise ProviderError("Judge0 did not accept a submission: " + str((item or {}).get("error") or item)[:200])
                    tokens.append(token)
            pending = set(range(len(tokens)))
            fields = "token,stdout,stderr,compile_output,message,status,time,memory,exit_code,wall_time"
            while pending:
                if time.monotonic() > deadline:
                    raise ProviderError("Judge0 did not finish the submissions in time.")
                time.sleep(self.poll_interval)
                ids = sorted(pending)
                for start in range(0, len(ids), 20):
                    chunk = ids[start:start + 20]
                    data = self._request(client, "GET", "/submissions/batch",
                                         params={"tokens": ",".join(tokens[i] for i in chunk),
                                                 "base64_encoded": "true", "fields": fields})
                    items = (data or {}).get("submissions")
                    if not isinstance(items, list) or len(items) != len(chunk):
                        raise ProviderError("Judge0 batch status response is malformed.")
                    for i, item in zip(chunk, items):
                        if not isinstance(item, dict) or item.get("token") != tokens[i]:
                            raise ProviderError("Judge0 returned results for an unexpected submission.")
                        status_id = int(((item.get("status") or {}).get("id")) or 0)
                        if status_id in (J_QUEUE, J_PROCESSING):
                            continue
                        if status_id in (J_INTERNAL, J_EXEC_FORMAT) or status_id == 0 or status_id > 14:
                            usage.record(self.name, failed=True, error=f"status {status_id}")
                            raise ProviderError(f"Judge0 internal error (status {status_id}); the run was not accepted.")
                        results[i] = self._to_run(item, status_id, cpu, memory_mb)
                        pending.discard(i)
        usage.record(self.name, executions=len(stdins))
        return [r for r in results if r is not None]

    @staticmethod
    def _b64(value: Any) -> bytes:
        if not value:
            return b""
        try:
            return base64.b64decode(value)
        except (ValueError, TypeError):
            raise ProviderError("Judge0 returned output that is not valid base64.")

    def _to_run(self, item: Dict[str, Any], status_id: int, cpu: float, memory_mb: int) -> RemoteRun:
        stdout = self._b64(item.get("stdout"))[:2_000_000]
        stderr = self._b64(item.get("stderr"))[:200_000]
        compile_out = self._b64(item.get("compile_output")).decode("utf-8", "replace")[:20_000]
        try:
            seconds = float(item.get("time")) if item.get("time") is not None else None
        except (TypeError, ValueError):
            seconds = None
        memory_kb = item.get("memory") if isinstance(item.get("memory"), int) else None
        timed_out = status_id == J_TLE
        memory_hit = bool(memory_kb and memory_kb >= (memory_mb + 8) * 1024) and status_id in J_RUNTIME
        exit_code = item.get("exit_code") if isinstance(item.get("exit_code"), int) else (0 if status_id == J_ACCEPTED else 1)
        outcome = RunOutcome(exit_code=None if timed_out else exit_code, stdout=stdout, stderr=stderr,
                             timed_out=timed_out, wall_ms=round((seconds or 0) * 1000, 1), cpu_seconds=seconds,
                             peak_memory_bytes=memory_kb * 1024 if memory_kb else None, memory_limit_hit=memory_hit,
                             output_truncated=False)
        return RemoteRun(outcome, compile_out if status_id == J_COMPILE else None, status_id,
                         str((item.get("status") or {}).get("description") or ""))


# ============================================================================= mock (tests only)

class MockProvider:
    """Deterministic provider for automated tests. ``responder(language, program, stdin) -> RemoteRun``."""

    name = "mock"

    def __init__(self, responder: Optional[Callable[[str, str, bytes], RemoteRun]] = None) -> None:
        self.responder = responder
        self.calls: List[Dict[str, Any]] = []

    def configured(self) -> tuple[bool, Optional[str]]:
        if production():
            return False, "the mock provider is never allowed in production"
        if self.responder is None:
            return False, "no mock responder installed"
        return True, None

    def health(self) -> Dict[str, Any]:
        ok, reason = self.configured()
        return {"provider": self.name, "status": "ok" if ok else "not_configured", "reason": reason}

    def language_id(self, language: str):
        return (1, f"mock-{language}")

    def run_many(self, language: str, program: str, stdins: List[bytes], *, cpu_seconds: float, memory_mb: int,
                 compiler_options: Optional[str] = None) -> List[RemoteRun]:
        ok, reason = self.configured()
        if not ok:
            raise ProviderError(f"Mock provider unavailable: {reason}.")
        out = []
        for stdin in stdins:
            self.calls.append({"language": language, "program": program, "stdin": stdin})
            out.append(self.responder(language, program, stdin))
        usage.record(self.name, requests=len(stdins), executions=len(stdins))
        return out


_remote_lock = threading.Lock()
_remote: Dict[str, Any] = {}


def remote_provider(name: str):
    with _remote_lock:
        if name not in _remote:
            _remote[name] = Judge0Provider() if name == "judge0" else MockProvider()
        return _remote[name]


def install_provider(name: str, provider) -> None:
    """Replace a remote provider instance (tests, or re-configuration)."""
    with _remote_lock:
        _remote[name] = provider


def reset_providers() -> None:
    with _remote_lock:
        _remote.clear()
