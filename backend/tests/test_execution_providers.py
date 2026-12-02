"""Execution providers: Judge0 adapter protocol (fake HTTP server), single-file programs, routing, failures.

Real Judge0 calls run only in tests/integration/test_judge0_live.py when JUDGE0_* credentials are set.
"""

from __future__ import annotations

import base64
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import httpx
import pytest

from app.execution import engine, programs, providers
from app.execution.providers import J_ACCEPTED, J_COMPILE, J_TLE, Judge0Provider, MockProvider, ProviderError, RemoteRun
from app.execution.win_sandbox import RunOutcome

TWO_SUM = {
    "id": "t_two_sum", "kind": "function", "time_limit_ms": 2000, "memory_limit_mb": 256,
    "signature": {"function": "two_sum", "params": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}],
                  "returns": "int[]"},
    "comparison": {"mode": "exact"},
}
TESTS = [
    {"args": [[2, 7, 11, 15], 9], "expected": [0, 1], "visibility": "example"},
    {"args": [[3, 2, 4], 6], "expected": [1, 2], "visibility": "hidden"},
    {"args": [[3, 3], 6], "expected": [0, 1], "visibility": "hidden"},
]
SOURCES = {
    "python": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n",
    "javascript": "function twoSum(nums, target) { const m = new Map(); for (let i = 0; i < nums.length; i++) { if (m.has(target - nums[i])) return [m.get(target - nums[i]), i]; m.set(nums[i], i); } }\n",
    "java": "import java.util.HashMap;\nimport java.util.Map;\npublic class Solution { public int[] twoSum(int[] nums, int target) { Map<Integer,Integer> m = new HashMap<>(); for (int i = 0; i < nums.length; i++) { Integer j = m.get(target - nums[i]); if (j != null) return new int[]{j, i}; m.put(nums[i], i);} return new int[0]; } }\n",
    "cpp": "std::vector<int> two_sum(const std::vector<int>& nums, int target) { for (int i = 0; i < (int)nums.size(); i++) for (int j = i + 1; j < (int)nums.size(); j++) if (nums[i] + nums[j] == target) return {i, j}; return {}; }\n",
    "c": "#include <stdlib.h>\nint* two_sum(int* nums, int n, int target, int* rs) { for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (nums[i] + nums[j] == target) { int* r = malloc(2 * sizeof(int)); r[0] = i; r[1] = j; *rs = 2; return r; } *rs = 0; return NULL; }\n",
    "typescript": "function twoSum(nums: number[], target: number): number[] { for (let i = 0; i < nums.length; i++) for (let j = i + 1; j < nums.length; j++) if (nums[i] + nums[j] === target) return [i, j]; return []; }\n",
}


@pytest.fixture(autouse=True)
def _clean_providers(monkeypatch):
    providers.reset_providers()
    providers.usage.__init__()
    monkeypatch.setattr(engine, "_status", None)
    yield
    providers.reset_providers()
    monkeypatch.setattr(engine, "_status", None)


# ------------------------------------------------------------------ local runner for single-file programs (trusted test code)

def _run_single_file(language: str, program: str, stdin: bytes) -> RemoteRun:
    """Compile and run a single-file program the way Judge0 would. Test-only: runs our own trusted programs."""
    tmp = Path(tempfile.mkdtemp())
    try:
        if language in ("python", "sql"):
            (tmp / "main.py").write_text(program, encoding="utf-8")
            cmd, comp = [sys.executable, "-I", str(tmp / "main.py")], None
        elif language in ("javascript", "typescript"):
            name = "main.ts" if language == "typescript" else "main.js"
            (tmp / name).write_text(program, encoding="utf-8")
            flags = ["--experimental-strip-types", "--no-warnings"] if language == "typescript" else []
            cmd, comp = [shutil.which("node"), *flags, str(tmp / name)], None
        elif language == "java":
            (tmp / "Main.java").write_text(program, encoding="utf-8")
            comp = [shutil.which("javac"), "-encoding", "UTF-8", "-d", str(tmp), str(tmp / "Main.java")]
            cmd = [shutil.which("java"), "-cp", str(tmp), "Main"]
        else:
            ext = "cpp" if language == "cpp" else "c"
            (tmp / f"main.{ext}").write_text(program, encoding="utf-8")
            comp = [shutil.which("g++" if ext == "cpp" else "gcc"), "-O2", "-o", str(tmp / "a.exe"), str(tmp / f"main.{ext}")]
            cmd = [str(tmp / "a.exe")]
        if comp:
            c = subprocess.run(comp, capture_output=True, timeout=120)
            if c.returncode != 0:
                return RemoteRun(RunOutcome(1, b"", b"", False, 0, None, None, False, False),
                                 (c.stderr + c.stdout).decode("utf-8", "replace"), J_COMPILE, "Compilation Error")
        r = subprocess.run(cmd, input=stdin, capture_output=True, timeout=60)
        return RemoteRun(RunOutcome(r.returncode, r.stdout, r.stderr, False, 5.0, 0.005, 10_000_000, False, False),
                         None, J_ACCEPTED if r.returncode == 0 else 11, "Accepted")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _have(language: str) -> bool:
    need = {"python": "python", "javascript": "node", "typescript": "node", "java": "javac", "cpp": "g++", "c": "gcc"}[language]
    return language == "python" or shutil.which(need) is not None


@pytest.mark.parametrize("language", sorted(SOURCES))
def test_single_file_programs_are_judged_correctly_through_a_remote_provider(language):
    if not _have(language):
        pytest.skip(f"{language} toolchain not installed")
    mock = MockProvider(_run_single_file)
    report = engine._execute_remote(TWO_SUM, language, SOURCES[language], TESTS, mode="submit", provider=mock)
    assert report["status"] == "completed", report
    assert report["passed"] == 3 and report["hidden_passed"] == 2
    # one submission per test; inputs only - expected outputs never leave the backend
    assert len(mock.calls) == 3
    for call in mock.calls:
        blob = call["stdin"].decode("utf-8") + call["program"]
        assert '"expected"' not in blob


def test_remote_compile_error_is_reported():
    if not _have("java"):
        pytest.skip("java not installed")
    report = engine._execute_remote(TWO_SUM, "java", "class Solution { int[] twoSum(int[] n, int t) { return n }",
                                    TESTS, mode="submit", provider=MockProvider(_run_single_file))
    assert report["status"] == "compile_error" and report["compile"]["output"]


def test_sql_runs_through_remote_python_harness():
    problem = {"id": "s", "kind": "sql", "time_limit_ms": 2000, "memory_limit_mb": 128,
               "sql": {"schema": "CREATE TABLE t (x INTEGER);"}, "comparison": {"mode": "sql_rows"}}
    tests = [{"data": "INSERT INTO t VALUES (1),(2);", "expected": {"columns": ["s"], "rows": [[3]]}, "visibility": "example"}]
    report = engine._execute_remote(problem, "sql", "SELECT SUM(x) AS s FROM t", tests, mode="run",
                                    provider=MockProvider(_run_single_file))
    assert report["passed"] == 1, report


def test_remote_hidden_test_failures_reveal_nothing():
    leak = "def two_sum(nums, target):\n    print(nums)\n    raise ValueError(str(nums))\n"
    report = engine._execute_remote(TWO_SUM, "python", leak, TESTS, mode="run", provider=MockProvider(_run_single_file))
    hidden = json.dumps([t for t in report["tests"] if t["visibility"] == "hidden"])
    assert "3, 2, 4" not in hidden and "message" not in hidden
    assert report["stdout"] is None


# ------------------------------------------------------------------ Judge0 protocol against a fake server

class FakeJudge0:
    """Minimal Judge0 CE API: /about, /languages, POST/GET /submissions/batch."""

    def __init__(self, behaviour=None):
        self.behaviour = behaviour or (lambda sub, n: {"status": {"id": 3, "description": "Accepted"}})
        self.submissions = {}
        self.requests = []
        self.polls = 0
        self.counter = itertools.count(1)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path == "/about":
            return httpx.Response(200, json={"version": "1.14.0"})
        if path == "/languages":
            return httpx.Response(200, json=[{"id": 71, "name": "Python (3.8.1)"}, {"id": 100, "name": "Python (3.12.5)"},
                                             {"id": 91, "name": "Java (JDK 17.0.6)"}, {"id": 62, "name": "Java (OpenJDK 13.0.1)"},
                                             {"id": 102, "name": "JavaScript (Node.js 22.08.0)"}])
        if path == "/submissions/batch" and request.method == "POST":
            body = json.loads(request.content)
            out = []
            for sub in body["submissions"]:
                token = f"tok-{next(self.counter):06d}"
                self.submissions[token] = sub
                out.append({"token": token})
            return httpx.Response(201, json=out)
        if path == "/submissions/batch" and request.method == "GET":
            self.polls += 1
            tokens = request.url.params["tokens"].split(",")
            items = []
            for t in tokens:
                sub = self.submissions[t]
                res = {"token": t, "time": "0.01", "memory": 9000, "stdout": None, "stderr": None,
                       "compile_output": None, "exit_code": 0, **self.behaviour(sub, self.polls)}
                items.append(res)
            return httpx.Response(200, json={"submissions": items})
        return httpx.Response(404)


def _judge0(monkeypatch, fake) -> Judge0Provider:
    monkeypatch.setenv("JUDGE0_BASE_URL", "https://judge0.example.test")
    monkeypatch.setenv("JUDGE0_AUTH_MODE", "token")
    monkeypatch.setenv("JUDGE0_API_KEY", "test-key-not-real")
    monkeypatch.setenv("JUDGE0_POLL_INTERVAL_SECONDS", "0")
    return Judge0Provider(transport=httpx.MockTransport(fake))


def _python_echo(sub, polls):
    """Execute the submitted (trusted, test-generated) python program to produce realistic stdout."""
    program = base64.b64decode(sub["source_code"]).decode()
    stdin = base64.b64decode(sub["stdin"])
    run = _run_single_file("python", program, stdin)
    return {"status": {"id": 3, "description": "Accepted"}, "stdout": base64.b64encode(run.outcome.stdout).decode()}


def test_judge0_language_discovery_picks_newest_or_pinned(monkeypatch):
    provider = _judge0(monkeypatch, FakeJudge0())
    assert provider.language_id("python") == (100, "Python (3.12.5)")
    assert provider.language_id("java")[0] == 91
    monkeypatch.setenv("JUDGE0_LANGUAGE_IDS", "python=71")
    assert provider.language_id("python")[0] == 71
    assert provider.language_id("cpp") == (None, None)


def test_judge0_request_shape_and_judging(monkeypatch):
    fake = FakeJudge0(_python_echo)
    provider = _judge0(monkeypatch, fake)
    report = engine._execute_remote(TWO_SUM, "python", SOURCES["python"], TESTS, mode="submit", provider=provider)
    assert report["passed"] == 3, report
    posts = [r for r in fake.requests if r.method == "POST"]
    assert len(posts) == 1
    assert posts[0].headers["X-Auth-Token"] == "test-key-not-real"
    assert posts[0].url.params["base64_encoded"] == "true"
    body = json.loads(posts[0].content)
    for sub in body["submissions"]:
        assert "expected_output" not in sub and sub["enable_network"] is False
        assert sub["language_id"] == 100 and sub["cpu_time_limit"] <= 20 and sub["memory_limit"] <= 2_048_000
        assert b"expected" not in base64.b64decode(sub["stdin"])


def test_judge0_polls_until_finished(monkeypatch):
    def slow(sub, polls):
        if polls < 3:
            return {"status": {"id": 2, "description": "Processing"}}
        return _python_echo(sub, polls)

    fake = FakeJudge0(slow)
    report = engine._execute_remote(TWO_SUM, "python", SOURCES["python"], TESTS, mode="submit", provider=_judge0(monkeypatch, fake))
    assert report["passed"] == 3 and fake.polls >= 3


def test_judge0_status_mapping(monkeypatch):
    def tle(sub, polls):
        return {"status": {"id": J_TLE, "description": "Time Limit Exceeded"}}

    report = engine._execute_remote(TWO_SUM, "python", SOURCES["python"], TESTS, mode="submit",
                                    provider=_judge0(monkeypatch, FakeJudge0(tle)))
    assert {t["status"] for t in report["tests"]} == {"timeout"}

    def compile_err(sub, polls):
        return {"status": {"id": J_COMPILE, "description": "Compilation Error"},
                "compile_output": base64.b64encode(b"Main.java:3: error: ';' expected").decode()}

    report = engine._execute_remote(TWO_SUM, "python", SOURCES["python"], TESTS, mode="submit",
                                    provider=_judge0(monkeypatch, FakeJudge0(compile_err)))
    assert report["status"] == "compile_error"


@pytest.mark.parametrize("status_id", [13, 14])
def test_judge0_internal_errors_are_never_accepted(monkeypatch, status_id):
    def broken(sub, polls):
        return {"status": {"id": status_id, "description": "Internal Error"}}

    with pytest.raises(ProviderError):
        engine._execute_remote(TWO_SUM, "python", SOURCES["python"], TESTS, mode="submit",
                               provider=_judge0(monkeypatch, FakeJudge0(broken)))


def test_judge0_outage_opens_the_circuit(monkeypatch):
    def down(request):
        raise httpx.ConnectError("boom")

    provider = _judge0(monkeypatch, down)
    monkeypatch.setattr(providers.time, "sleep", lambda s: None)
    for _ in range(2):
        with pytest.raises(ProviderError):
            provider.languages()
    assert providers.usage.circuit_open("judge0")
    assert provider.health()["status"] in ("degraded", "down")


def test_judge0_bad_credentials_and_rate_limits(monkeypatch):
    monkeypatch.setattr(providers.time, "sleep", lambda s: None)
    provider = _judge0(monkeypatch, lambda r: httpx.Response(401))
    with pytest.raises(ProviderError, match="credentials"):
        provider.languages()
    providers.usage.__init__()
    provider = _judge0(monkeypatch, lambda r: httpx.Response(429))
    with pytest.raises(ProviderError, match="429"):
        provider.languages()


def test_judge0_malformed_responses_are_rejected(monkeypatch):
    def weird(request):
        if request.url.path == "/languages":
            return httpx.Response(200, json=[{"id": 100, "name": "Python (3.12.5)"}])
        if request.method == "POST":
            return httpx.Response(201, json=[{"token": "x"}])  # wrong count / invalid token
        return httpx.Response(200, json={})

    with pytest.raises(ProviderError):
        engine._execute_remote(TWO_SUM, "python", SOURCES["python"], TESTS, mode="submit",
                               provider=_judge0(monkeypatch, weird))


def test_daily_quota_is_enforced(monkeypatch):
    monkeypatch.setenv("JUDGE0_DAILY_REQUEST_QUOTA", "1")
    provider = _judge0(monkeypatch, FakeJudge0())
    provider.languages()  # 1 request
    provider._languages = None
    with pytest.raises(ProviderError, match="quota"):
        provider.languages()


def test_unconfigured_judge0_disables_languages_instead_of_failing_open(monkeypatch):
    monkeypatch.setenv("CODE_EXECUTION_PROVIDER", "judge0")
    monkeypatch.delenv("JUDGE0_BASE_URL", raising=False)
    status = {e["id"]: e for e in engine.language_status(refresh=True)}
    assert all(not e["available"] for e in status.values())
    assert "JUDGE0_BASE_URL" in status["python"]["reason"]
    with pytest.raises(engine.ExecutionUnavailable):
        engine.execute(TWO_SUM, "python", SOURCES["python"], TESTS)


def test_routes_can_keep_sql_and_python_local(monkeypatch):
    monkeypatch.setenv("CODE_EXECUTION_PROVIDER", "judge0")
    monkeypatch.setenv("CODE_EXECUTION_ROUTES", "python=local,sql=local")
    assert providers.route("python") == "local" and providers.route("java") == "judge0"


def test_mock_provider_is_refused_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CODE_EXECUTION_PROVIDER", "mock")
    providers.install_provider("mock", MockProvider(lambda *a: None))
    status = {e["id"]: e for e in engine.language_status(refresh=True)}
    assert not status["python"]["available"] and "production" in status["python"]["reason"]


def test_api_keys_never_appear_in_health_output(monkeypatch):
    provider = _judge0(monkeypatch, FakeJudge0())
    providers.install_provider("judge0", provider)
    monkeypatch.setenv("CODE_EXECUTION_PROVIDER", "judge0")
    assert "test-key-not-real" not in json.dumps(engine.provider_health())
