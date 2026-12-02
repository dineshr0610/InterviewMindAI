"""Execution engine: language availability, sandboxed runs and server-side judging.

Public entry points
-------------------
* :func:`language_status` - which languages really run on this host, with their isolation level
* :func:`execute`         - run candidate code against test cases and judge it

Security properties (each is covered by ``tests/test_execution_engine.py``):

* Candidate code never runs in the API process; every run is a separate OS process in a fresh workspace,
  with an explicit minimal environment (no database URLs, Supabase or API keys).
* Memory, CPU time, wall time, process count and output size are capped by the OS (Job Object / rlimit).
* On Windows, Java, JavaScript, TypeScript, C and C++ run inside an AppContainer: no network and no access
  to any host file outside the run's own workspace. Python and SQL run in an isolated interpreter with an
  irremovable audit hook; with ``scripts/setup_code_sandbox.py`` they run inside the AppContainer too.
* The sandbox receives test *inputs* only. Expected outputs stay in this process; pass/fail, timings and
  scores are computed here. Results are framed with a per-run random nonce, duplicate frames fail the test,
  and returned values are re-validated against the declared return type.
* Hidden tests: clients get pass/fail and a generic error category only, never inputs, outputs, messages,
  or the program's stdout.
* If the OS sandbox required for a language cannot be applied, the code is not executed (fail closed).
"""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import threading
import time
from typing import Any, Dict, List, Optional

from pathlib import Path

from app.execution import programs, providers
from app.execution.judge import outputs_match
from app.execution.languages import LANGUAGES, REQUIRED_TOOLS, SourceRejected, check_source, sandbox_python, toolchains
from app.execution.sandbox import IS_WINDOWS, OS_ISOLATION, PROCESS_GUARDED, new_workspace, remove_workspace, run_local
from app.execution.types import normalise_result
from app.execution.win_sandbox import SandboxSetupError

logger = logging.getLogger("interviewmind.execution")

MAX_TESTS_PER_RUN = 200
MAX_OUTPUT_BYTES = 2_000_000
MAX_RESTARTS = 6
_GENERIC_KINDS = {"StackOverflow", "MemoryError"}
# Languages whose runtime has its own guard (audit hook / SecurityManager / Node permission model), so a
# process-level sandbox is acceptable in development when no OS sandbox is available.
_LANGUAGE_GUARDED = {"python", "sql", "java", "javascript", "typescript"}


def _env_flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() not in ("0", "false", "no", "off", "")


def settings() -> Dict[str, Any]:
    production = os.environ.get("APP_ENV", "development").strip().lower() == "production"
    return {
        "enabled": _env_flag("CODE_EXECUTION_ENABLED", True),
        "production": production,
        # Process-level isolation is acceptable for local development only unless explicitly allowed.
        "allow_process_guarded": _env_flag("CODE_EXECUTION_ALLOW_PROCESS_GUARDED", not production),
        "allowlist": {x.strip() for x in os.environ.get("CODE_EXECUTION_LANGUAGES", "").split(",") if x.strip()},
        "max_concurrent": int(os.environ.get("CODE_EXECUTION_MAX_CONCURRENT", "4")),
    }


_slots_lock = threading.Lock()
_slots: Optional[threading.BoundedSemaphore] = None


def _slot() -> threading.BoundedSemaphore:
    global _slots
    with _slots_lock:
        if _slots is None:
            _slots = threading.BoundedSemaphore(max(1, settings()["max_concurrent"]))
        return _slots


class ExecutionUnavailable(RuntimeError):
    pass


# ============================================================================= availability

_PROBE = {
    "id": "__probe__", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 128,
    "signature": {"function": "add_one", "params": [{"name": "x", "type": "int"}], "returns": "int"},
    "comparison": {"mode": "exact"},
}
_PROBE_SOURCES = {
    "python": "def add_one(x):\n    return x + 1\n",
    "javascript": "function addOne(x) { return x + 1; }\n",
    "typescript": "function addOne(x: number): number { return x + 1; }\n",
    "java": "class Solution { public int addOne(int x) { return x + 1; } }\n",
    "cpp": "int add_one(int x) { return x + 1; }\n",
    "c": "int add_one(int x) { return x + 1; }\n",
}
_SQL_PROBE = {
    "id": "__sql_probe__", "kind": "sql", "time_limit_ms": 2000, "memory_limit_mb": 128,
    "sql": {"schema": "CREATE TABLE t (x INTEGER);"}, "comparison": {"mode": "sql_rows"},
}

_MONGO_PROBE = {"id": "__mongo_probe__", "kind": "mongo", "time_limit_ms": 2000, "memory_limit_mb": 128,
                "comparison": {"mode": "exact"}}
_STDIO_PROBE = {"id": "__stdio_probe__", "kind": "stdio", "time_limit_ms": 2000, "memory_limit_mb": 128,
                "comparison": {"mode": "text"}}
_STDIO_PROBE_SOURCES = {"python": "print(int(input()) + 1)\n", "bash": "read x\necho $((x + 1))\n"}


def _probe_run(language: str, runner) -> Dict[str, Any]:
    if language == "sql":
        return runner(_SQL_PROBE, "sql", "SELECT x + 1 AS y FROM t",
                      [{"data": "INSERT INTO t VALUES (41);", "expected": {"columns": ["y"], "rows": [[42]]},
                        "visibility": "example"}])
    if language == "mongodb":
        return runner(_MONGO_PROBE, "mongodb", '{"collection": "c", "find": {"x": {"$gt": 1}}, "projection": {"_id": 0}}',
                      [{"data": {"c": [{"_id": 1, "x": 1}, {"_id": 2, "x": 2}]}, "expected": [{"x": 2}],
                        "visibility": "example"}])
    if language == "bash":
        return runner(_STDIO_PROBE, "bash", _STDIO_PROBE_SOURCES["bash"],
                      [{"stdin": "41\n", "expected": "42", "visibility": "example"}])
    return runner(_PROBE, language, _PROBE_SOURCES[language], [{"args": [41], "expected": 42, "visibility": "example"}])


_status_lock = threading.Lock()
_status: Optional[Dict[str, Dict[str, Any]]] = None


def isolation_for(language: str) -> str:
    if language in ("python", "sql"):
        return OS_ISOLATION if sandbox_python()[1] else PROCESS_GUARDED
    if IS_WINDOWS:
        return OS_ISOLATION
    from app.execution.sandbox import _posix_can_unshare_net

    return OS_ISOLATION if _posix_can_unshare_net() else PROCESS_GUARDED


def _probe_language(language: str, tools: Dict[str, Optional[str]]) -> Dict[str, Any]:
    provider_name = providers.route(language)
    if provider_name != "local":
        return _probe_remote(language, provider_name)
    spec = LANGUAGES[language]
    missing = [t for t in REQUIRED_TOOLS[language] if not tools.get(t)]
    entry = {"id": language, "name": spec.name, "monaco": spec.monaco, "version": spec.version_label,
             "available": False, "isolation": None, "reason": None, "provider": "local"}
    if missing:
        entry["reason"] = ("Bash has no OS-level sandbox on this host; route it to a remote provider "
                           "(CODE_EXECUTION_ROUTES=bash=judge0)" if language == "bash"
                           else f"toolchain not installed: {', '.join(missing)}")
        return entry
    isolation = isolation_for(language)
    entry["isolation"] = isolation
    cfg = settings()
    if isolation == PROCESS_GUARDED and not (language in _LANGUAGE_GUARDED and cfg["allow_process_guarded"]):
        entry["reason"] = ("no OS-level sandbox for this language on this host"
                           if language not in _LANGUAGE_GUARDED else
                           "process-level isolation is not allowed in production (set up the OS sandbox)")
        return entry
    try:
        report = _probe_run(language, lambda p, l, src, t: _execute(p, l, src, t, mode="submit", tools=tools))
    except Exception as exc:  # never let a probe crash the API
        entry["reason"] = f"probe failed: {type(exc).__name__}"
        logger.warning("Language probe %s failed: %s", language, exc)
        return entry
    if report["status"] == "completed" and report["passed"] == report["total"] == 1:
        entry["available"] = True
    else:
        entry["reason"] = f"probe did not pass in the sandbox ({report['status']}: {report.get('message')})"
        logger.warning("Language probe %s: %s", language, entry["reason"])
    return entry


_PROBE_CACHE_FILE = Path(__file__).resolve().parents[2] / "data" / "cache" / "execution_provider_probe.json"


def _probe_cache_key(provider_name: str, language: str, provider) -> str:
    base = getattr(provider, "base_url", provider_name)
    lang_id, _ = provider.language_id(language)
    return f"{provider_name}|{base}|{language}|{lang_id}"


def _probe_remote(language: str, provider_name: str) -> Dict[str, Any]:
    """A remote language is enabled only after a probe program actually ran there (cached for
    CODE_EXECUTION_PROBE_TTL_HOURS, default 24, so restarts do not spend provider quota)."""
    spec = LANGUAGES[language]
    entry = {"id": language, "name": spec.name, "monaco": spec.monaco, "version": None, "available": False,
             "isolation": "remote_provider", "reason": None, "provider": provider_name}
    if provider_name == "mock" and providers.production():
        entry["reason"] = "the mock execution provider is refused in production"
        return entry
    provider = providers.remote_provider(provider_name)
    ok, reason = provider.configured()
    if not ok:
        entry["reason"] = f"{provider_name}: {reason}"
        return entry
    try:
        lang_id, display = provider.language_id(language)
    except providers.ProviderError as exc:
        entry["reason"] = f"{provider_name}: {exc}"
        return entry
    if lang_id is None:
        entry["reason"] = f"{provider_name} offers no runtime for {spec.name}"
        return entry
    entry["version"] = display
    entry["provider_language_id"] = lang_id
    ttl = float(os.environ.get("CODE_EXECUTION_PROBE_TTL_HOURS", "24")) * 3600
    key = _probe_cache_key(provider_name, language, provider)
    cache: Dict[str, Any] = {}
    if provider_name != "mock":
        try:
            cache = json.loads(_PROBE_CACHE_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cache = {}
        hit = cache.get(key)
        if hit and time.time() - hit.get("at", 0) < ttl:
            entry["available"], entry["reason"] = hit["available"], hit.get("reason")
            entry["probed_at"] = hit.get("at")
            return entry
    try:
        report = _probe_run(language, lambda p, l, src, t: _execute_remote(p, l, src, t, mode="submit", provider=provider))
        entry["available"] = report["status"] == "completed" and report["passed"] == 1
        if not entry["available"]:
            entry["reason"] = f"probe did not pass on {provider_name} ({report['status']}: {report.get('message')})"
    except providers.ProviderError as exc:
        entry["reason"] = f"{provider_name}: {exc}"
        return entry  # outages are not cached
    if provider_name != "mock":
        cache[key] = {"available": entry["available"], "reason": entry["reason"], "at": time.time()}
        try:
            _PROBE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            _PROBE_CACHE_FILE.write_text(json.dumps(cache, indent=1), encoding="utf-8")
        except OSError:
            pass
    return entry


def language_status(refresh: bool = False) -> List[Dict[str, Any]]:
    """Probe every language once (compile + run through the real sandbox) and cache the result."""
    global _status
    with _status_lock:
        if _status is None or refresh:
            cfg = settings()
            tools = toolchains()
            result: Dict[str, Dict[str, Any]] = {}
            for language in LANGUAGES:
                if not cfg["enabled"]:
                    result[language] = {"id": language, "name": LANGUAGES[language].name, "available": False,
                                        "monaco": LANGUAGES[language].monaco, "isolation": None,
                                        "version": LANGUAGES[language].version_label,
                                        "reason": "code execution is disabled (CODE_EXECUTION_ENABLED=false)"}
                elif cfg["allowlist"] and language not in cfg["allowlist"]:
                    result[language] = {"id": language, "name": LANGUAGES[language].name, "available": False,
                                        "monaco": LANGUAGES[language].monaco, "isolation": None,
                                        "version": LANGUAGES[language].version_label,
                                        "reason": "not enabled (CODE_EXECUTION_LANGUAGES)"}
                else:
                    result[language] = _probe_language(language, tools)
            _status = result
        return [dict(v) for v in _status.values()]


def available_language_ids() -> List[str]:
    return [entry["id"] for entry in language_status() if entry["available"]]


_data_libs_lock = threading.Lock()
_data_libs_ok: Optional[bool] = None


def data_libs_available(refresh: bool = False) -> bool:
    """True only if numpy+pandas really import and work inside the local Python sandbox (probed once)."""
    global _data_libs_ok
    with _data_libs_lock:
        if _data_libs_ok is None or refresh:
            probe = {"id": "__data_probe__", "kind": "function", "time_limit_ms": 8000, "memory_limit_mb": 512,
                     "runtime_requirements": ["numpy", "pandas"], "comparison": {"mode": "exact"},
                     "signature": {"function": "f", "params": [{"name": "xs", "type": "int[]"}], "returns": "int"}}
            src = ("import numpy as np\nimport pandas as pd\n\ndef f(xs):\n"
                   "    df = pd.DataFrame({'x': xs, 'g': [v % 2 for v in xs]})\n"
                   "    return int(df.groupby('g')['x'].sum().max() + np.array(xs).sum())\n")
            try:
                if providers.route("python") != "local":
                    _data_libs_ok = False
                else:
                    report = _execute(probe, "python", src, [{"args": [[1, 2, 3, 4]], "expected": 16,
                                                             "visibility": "example"}], mode="submit", tools=toolchains())
                    _data_libs_ok = report["status"] == "completed" and report["passed"] == 1
                    if not _data_libs_ok:
                        logger.warning("Data-library probe failed: %s %s", report["status"], report.get("message"))
            except Exception as exc:
                logger.warning("Data-library probe error: %s", type(exc).__name__)
                _data_libs_ok = False
        return _data_libs_ok


def languages_for_problem(problem: Dict[str, Any]) -> List[str]:
    """Languages that are available here AND can express this problem (and that the problem allows).
    Problems with runtime_requirements (numpy/pandas) are offered only where those libraries were probed."""
    allowed = set(problem.get("languages") or LANGUAGES)
    langs = [lang for lang in available_language_ids() if lang in allowed and LANGUAGES[lang].supports(problem)]
    if problem.get("runtime_requirements"):
        langs = [lang for lang in langs if lang == "python" and data_libs_available()]
    return langs


# ============================================================================= execution

_FRAME = re.compile(r"^(\d+) (OK|ERR) ?(.*)$")


def _parse_frames(stdout: bytes, nonce: str) -> Dict[str, Any]:
    text = stdout.decode("utf-8", errors="replace")
    frames: Dict[int, List[str]] = {}
    duplicates: set = set()
    load_error = None
    captured = None
    prefix = nonce + " "
    for line in text.splitlines():
        if not line.startswith(prefix):
            continue
        body = line[len(prefix):]
        if body.startswith("LOADERR "):
            load_error = load_error or _unhex(body[8:])
            continue
        if body.startswith("STDOUT "):
            captured = _unhex(body[7:])
            continue
        m = _FRAME.match(body)
        if not m:
            continue
        index = int(m.group(1))
        if index in frames:
            duplicates.add(index)
            continue
        frames[index] = [m.group(2), m.group(3)]
    return {"frames": frames, "duplicates": duplicates, "load_error": load_error, "stdout": captured}


def _unhex(value: str) -> str:
    try:
        return bytes.fromhex(value.strip()).decode("utf-8", errors="replace")
    except ValueError:
        return ""


def _sanitize_compiler_output(text: str, workspace: str) -> str:
    out = text.replace(workspace + os.sep, "").replace(workspace, "")
    out = out.replace(workspace.replace("\\", "/") + "/", "")
    lines = [ln for ln in out.splitlines() if "warning: [removal]" not in ln and "Security Manager" not in ln]
    out = "\n".join(lines).strip()
    return out[:6000] + ("\n... (truncated)" if len(out) > 6000 else "")


def _decode_result(problem: Dict[str, Any], raw: str) -> Any:
    value = json.loads(raw)
    if problem.get("kind") == "mongo":
        if not isinstance(value, list):
            raise ValueError("malformed MongoDB result")
        return value
    if problem.get("kind") == "sql":
        if not isinstance(value, dict) or not isinstance(value.get("rows"), list):
            raise ValueError("malformed SQL result")
        return value
    return normalise_result(problem["signature"]["returns"], value)


def execute(problem: Dict[str, Any], language: str, source: str, tests: List[Dict[str, Any]], *,
            mode: str = "submit") -> Dict[str, Any]:
    """Run ``source`` against ``tests`` and judge it.

    ``tests``: ``[{"args"|"data": ..., "expected": ..., "visibility": "example"|"hidden"}]`` (function
    problems use ``args``; SQL problems use ``data``). ``mode`` is ``run`` (visible tests, program stdout is
    returned for debugging) or ``submit``.
    """
    cfg = settings()
    if not cfg["enabled"]:
        raise ExecutionUnavailable("Code execution is disabled on this server (CODE_EXECUTION_ENABLED=false).")
    status = {e["id"]: e for e in language_status()}
    entry = status.get(language)
    if entry is None:
        raise ExecutionUnavailable(f"Unknown language '{language}'.")
    if not entry["available"]:
        raise ExecutionUnavailable(f"{entry['name']} is not available on this server: {entry['reason']}.")
    if not LANGUAGES[language].supports(problem) or (problem.get("languages") and language not in problem["languages"]):
        raise ExecutionUnavailable(f"This problem cannot be solved in {entry['name']}.")
    if len(tests) > MAX_TESTS_PER_RUN:
        raise ValueError(f"at most {MAX_TESTS_PER_RUN} tests per run")
    acquired = _slot().acquire(timeout=60)
    if not acquired:
        raise ExecutionUnavailable("The code runner is busy. Please try again in a moment.")
    try:
        provider_name = entry.get("provider") or "local"
        if provider_name == "local":
            report = _execute(problem, language, source, tests, mode=mode, tools=toolchains())
        else:
            try:
                report = _execute_remote(problem, language, source, tests, mode=mode,
                                         provider=providers.remote_provider(provider_name))
            except providers.ProviderError as exc:
                # Never turn a provider failure into a verdict: the caller gets an error, nothing is scored.
                raise ExecutionUnavailable(f"The code execution service failed: {exc}") from exc
        report["provider"] = provider_name
        return report
    finally:
        _slot().release()


def _base_report(language: str, tests: List[Dict[str, Any]]) -> Dict[str, Any]:
    visible = sum(1 for t in tests if t.get("visibility", "example") != "hidden")
    return {
        "language": language, "isolation": isolation_for(language), "status": "completed", "message": None,
        "compile": {"ok": True, "output": None, "duration_ms": None},
        "tests": [], "passed": 0, "total": len(tests), "visible_passed": 0, "visible_total": visible,
        "hidden_passed": 0, "hidden_total": len(tests) - visible,
        "wall_ms": None, "cpu_ms": None, "peak_memory_kb": None, "stdout": None,
    }


def _execute(problem: Dict[str, Any], language: str, source: str, tests: List[Dict[str, Any]], *, mode: str,
             tools: Dict[str, Optional[str]]) -> Dict[str, Any]:
    if problem.get("kind") == "stdio":
        return _execute_stdio(problem, language, source, tests, mode=mode, provider=None)
    report = _base_report(language, tests)
    try:
        check_source(language, source)
    except SourceRejected as exc:
        report.update(status="rejected", message=str(exc))
        report["compile"] = {"ok": False, "output": str(exc), "duration_ms": 0}
        report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
        return report

    spec = LANGUAGES[language]
    ws = new_workspace()
    try:
        try:
            prepared = spec.prepare(ws, source, problem, tools)
        except SourceRejected as exc:
            report.update(status="rejected", message=str(exc))
            report["compile"] = {"ok": False, "output": str(exc), "duration_ms": 0}
            report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
            return report

        if prepared.compile is not None:
            step = prepared.compile
            outcome = run_local(step.argv, cwd=ws, env=step.env, stdin=step.stdin, timeout_s=step.timeout_s,
                                memory_mb=step.memory_mb, cpu_seconds=step.cpu_seconds,
                                max_processes=step.max_processes, max_output_bytes=200_000,
                                os_isolation=step.os_isolation)
            compiler_text = _sanitize_compiler_output(
                (outcome.stderr + b"\n" + outcome.stdout).decode("utf-8", errors="replace"), prepared.workspace)
            report["compile"] = {"ok": outcome.exit_code == 0 and not outcome.timed_out,
                                 "output": compiler_text or None, "duration_ms": outcome.wall_ms}
            if outcome.timed_out or outcome.exit_code != 0:
                report.update(status="compile_error",
                              message="Compilation timed out." if outcome.timed_out else "Compilation failed.")
                report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
                return report

        _run_tests(problem, prepared, tests, report, mode)
        return report
    except SandboxSetupError as exc:
        logger.error("Sandbox setup failed for %s: %s", language, exc)
        report.update(status="sandbox_error", message="The secure sandbox could not be created, so the code was not run.")
        report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
        return report
    finally:
        remove_workspace(ws)


def _payload_for(problem: Dict[str, Any], test: Dict[str, Any]) -> Any:
    return {"data": test["data"]} if problem.get("kind") in ("sql", "mongo") else test["args"]


def _run_tests(problem: Dict[str, Any], prepared, tests: List[Dict[str, Any]], report: Dict[str, Any], mode: str) -> None:
    results: Dict[int, Dict[str, Any]] = {}
    wall = 0.0
    cpu = 0.0
    peak = 0
    start = 0
    restarts = 0
    stdout_text: Optional[str] = None
    load_error: Optional[str] = None
    while start < len(tests) and restarts <= MAX_RESTARTS:
        nonce = "@@" + secrets.token_hex(16)
        step = prepared.run([_payload_for(problem, t) for t in tests[start:]], nonce)
        outcome = run_local(step.argv, cwd=ws_of(prepared), env=step.env, stdin=step.stdin, timeout_s=step.timeout_s,
                            memory_mb=step.memory_mb, cpu_seconds=step.cpu_seconds, max_processes=step.max_processes,
                            max_output_bytes=MAX_OUTPUT_BYTES, os_isolation=step.os_isolation)
        wall += outcome.wall_ms or 0
        cpu += (outcome.cpu_seconds or 0) * 1000
        peak = max(peak, outcome.peak_memory_bytes or 0)
        parsed = _parse_frames(outcome.stdout, nonce)
        if parsed["stdout"] and stdout_text is None:
            stdout_text = parsed["stdout"]
        if parsed["load_error"]:
            load_error = parsed["load_error"]
            break
        if start == 0 and not parsed["frames"]:
            syntax = _script_syntax_error(prepared, outcome.stderr)
            if syntax:
                load_error = syntax if "SyntaxError" in syntax else "SyntaxError: " + syntax
                break
        if start == 0 and not parsed["frames"]:
            syntax = _script_syntax_error(prepared, outcome.stderr)
            if syntax:
                load_error = "SyntaxError: " + syntax if "SyntaxError" not in syntax else syntax
                break
        for local, frame in parsed["frames"].items():
            index = start + local
            if index >= len(tests) or index in results:
                continue
            if local in parsed["duplicates"]:
                results[index] = {"status": "runtime_error", "kind": "DuplicateResult",
                                  "message": "The program printed more than one result for this test."}
                continue
            results[index] = _judge_frame(problem, tests[index], frame)
        missing = next((i for i in range(start, len(tests)) if i not in results), None)
        if missing is None:
            break
        if outcome.timed_out:
            results[missing] = {"status": "timeout", "kind": "Timeout", "message": "Time limit exceeded."}
        elif outcome.memory_limit_hit:
            results[missing] = {"status": "memory_limit", "kind": "MemoryError", "message": "Memory limit exceeded."}
        elif outcome.output_truncated:
            results[missing] = {"status": "runtime_error", "kind": "OutputLimit", "message": "Output limit exceeded."}
        else:
            code = outcome.exit_code
            results[missing] = {"status": "runtime_error", "kind": "Crash",
                                "message": f"The program crashed (exit code {code})." if code is not None else "The program crashed."}
        start = missing + 1
        restarts += 1

    report["wall_ms"] = round(wall, 1)
    report["cpu_ms"] = round(cpu, 1) if cpu else None
    report["peak_memory_kb"] = round(peak / 1024) if peak else None
    if load_error is not None:
        is_syntax = "SyntaxError" in load_error or "IndentationError" in load_error
        report.update(status="compile_error", message="The code could not be loaded.")
        report["compile"] = {"ok": False, "output": load_error[:4000], "duration_ms": None}
        report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
        report["compile"]["kind"] = "syntax" if is_syntax else "load"
        return

    entries = []
    for i, test in enumerate(tests):
        res = results.get(i) or {"status": "not_run", "kind": None, "message": "Not run (earlier failures exhausted the retry budget)."}
        entries.append(_test_entry(test, i, res["status"], res))
    report["tests"] = entries
    report["passed"] = sum(1 for e in entries if e["passed"])
    report["visible_passed"] = sum(1 for e in entries if e["passed"] and e["visibility"] != "hidden")
    report["hidden_passed"] = sum(1 for e in entries if e["passed"] and e["visibility"] == "hidden")
    statuses = {e["status"] for e in entries}
    if "timeout" in statuses:
        report["message"] = "Time limit exceeded on at least one test."
    elif "memory_limit" in statuses:
        report["message"] = "Memory limit exceeded on at least one test."
    elif "runtime_error" in statuses:
        report["message"] = "Runtime error on at least one test."
    else:
        report["message"] = f"{report['passed']}/{report['total']} tests passed."
    # Program output can echo its inputs, so it is only returned when every test in the run is visible.
    if mode == "run" and stdout_text and all(t.get("visibility", "example") != "hidden" for t in tests):
        report["stdout"] = stdout_text[:4000]


def ws_of(prepared) -> str:
    return prepared.workspace


def _script_syntax_error(prepared, stderr: bytes) -> Optional[str]:
    """Node reports syntax errors of the whole script on stderr before any test runs."""
    if not prepared.script_name:
        return None
    text = stderr.decode("utf-8", errors="replace")
    markers = ("SyntaxError", "ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX", "ERR_INVALID_TYPESCRIPT_SYNTAX")
    if not any(m in text for m in markers):
        return None

    def shift(match):
        line = int(match.group(1)) - prepared.line_offset
        return f"solution:{line}" if line > 0 else "harness"

    script = os.path.join(prepared.workspace, prepared.script_name)
    text = re.sub(re.escape(script) + r":(\d+)", shift, text)
    text = re.sub(r"file:///\S*" + re.escape(prepared.script_name) + r":(\d+)(?::\d+)?", shift, text)
    text = _sanitize_compiler_output(text, prepared.workspace)
    lines = [ln for ln in text.splitlines()
             if ln.strip() and not ln.strip().startswith("at ") and "Node.js v" not in ln]
    return "\n".join(lines[:15])


def _judge_frame(problem: Dict[str, Any], test: Dict[str, Any], frame: List[str]) -> Dict[str, Any]:
    status, rest = frame
    if status == "OK":
        try:
            actual = _decode_result(problem, rest)
        except (ValueError, json.JSONDecodeError) as exc:
            return {"status": "wrong_answer", "kind": "InvalidReturn", "message": f"Invalid return value: {exc}", "actual": None}
        passed = outputs_match(actual, test["expected"], problem.get("comparison"))
        return {"status": "passed" if passed else "wrong_answer", "kind": None, "message": None, "actual": actual}
    kind, _, hexmsg = rest.partition(" ")
    kind = re.sub(r"[^A-Za-z0-9_]", "", kind)[:40] or "RuntimeError"
    status_name = "runtime_error"
    if kind == "MemoryError":
        status_name = "memory_limit"
    return {"status": status_name, "kind": kind, "message": _unhex(hexmsg)[:500]}


def _test_entry(test: Dict[str, Any], index: int, status: str, res: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    visibility = test.get("visibility", "example")
    entry: Dict[str, Any] = {"index": index, "visibility": visibility, "status": status, "passed": status == "passed"}
    res = res or {}
    if visibility == "hidden":
        # Hidden tests: no input, no expected/actual value, no message (it could echo the hidden input),
        # and only a generic error category (exception class names can be chosen by the candidate).
        kind = res.get("kind")
        if status == "runtime_error":
            entry["error"] = kind if kind in _GENERIC_KINDS else "RuntimeError"
        elif status in ("timeout", "memory_limit"):
            entry["error"] = {"timeout": "Timeout", "memory_limit": "MemoryLimit"}[status]
        return entry
    entry["input"] = test["args"] if "args" in test else (test["stdin"] if "stdin" in test else test.get("data"))
    entry["expected"] = test.get("expected")
    if "actual" in res:
        entry["actual"] = res["actual"]
    if res.get("kind"):
        entry["error"] = res["kind"]
    if res.get("message"):
        entry["message"] = res["message"]
    return entry



# ============================================================================= remote execution

def _execute_remote(problem: Dict[str, Any], language: str, source: str, tests: List[Dict[str, Any]], *,
                    mode: str, provider) -> Dict[str, Any]:
    """One provider submission per test (inputs only). Judging is identical to local execution."""
    if problem.get("kind") == "stdio":
        return _execute_stdio(problem, language, source, tests, mode=mode, provider=provider)
    report = _base_report(language, tests)
    report["isolation"] = "remote_provider"
    try:
        check_source(language, source)
    except SourceRejected as exc:
        report.update(status="rejected", message=str(exc))
        report["compile"] = {"ok": False, "output": str(exc), "duration_ms": 0}
        report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
        return report
    program = programs.build(language, problem, source)
    per_test_seconds = max(0.1, int(problem.get("time_limit_ms") or 2000) / 1000)
    nonces = ["@@" + secrets.token_hex(16) for _ in tests]
    stdins = [programs.stdin_for(language, problem, source, [_payload_for(problem, t)], nonce,
                                 per_query_seconds=per_test_seconds) for t, nonce in zip(tests, nonces)]
    runs = provider.run_many(language, program, stdins, cpu_seconds=per_test_seconds,
                             memory_mb=int(problem.get("memory_limit_mb") or 256),
                             compiler_options=programs.COMPILER_OPTIONS.get(language))
    if len(runs) != len(tests):
        raise providers.ProviderError("the provider returned a different number of results than tests sent")
    offset, _ = programs.line_offset(language, problem, source)
    compile_error = next((r.compile_error for r in runs if r.compile_error is not None), None)
    if compile_error is not None:
        report.update(status="compile_error", message="Compilation failed.")
        report["compile"] = {"ok": False, "output": _shift_lines(compile_error, offset)[:6000] or "Compilation error.",
                             "duration_ms": None}
        report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
        return report
    results: Dict[int, Dict[str, Any]] = {}
    captured: List[str] = []
    wall = cpu = 0.0
    peak = 0
    for i, (test, run, nonce) in enumerate(zip(tests, runs, nonces)):
        outcome = run.outcome
        wall += outcome.wall_ms or 0
        cpu += (outcome.cpu_seconds or 0) * 1000
        peak = max(peak, outcome.peak_memory_bytes or 0)
        parsed = _parse_frames(outcome.stdout, nonce)
        if parsed["load_error"]:
            report.update(status="compile_error", message="The code could not be loaded.")
            report["compile"] = {"ok": False, "output": parsed["load_error"][:4000], "duration_ms": None}
            report["tests"] = [_test_entry(t, j, "not_run", None) for j, t in enumerate(tests)]
            return report
        if not parsed["frames"] and language in ("javascript", "typescript"):
            text = outcome.stderr.decode("utf-8", "replace")
            if "SyntaxError" in text:
                report.update(status="compile_error", message="The code could not be loaded.")
                lines = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("at ")]
                report["compile"] = {"ok": False, "output": _shift_lines("\n".join(lines[:15]), offset), "duration_ms": None}
                report["tests"] = [_test_entry(t, j, "not_run", None) for j, t in enumerate(tests)]
                return report
        if parsed["stdout"] and test.get("visibility", "example") != "hidden":
            captured.append(parsed["stdout"])
        frame = parsed["frames"].get(0)
        if 0 in parsed["duplicates"]:
            results[i] = {"status": "runtime_error", "kind": "DuplicateResult",
                          "message": "The program printed more than one result for this test."}
        elif frame is not None:
            results[i] = _judge_frame(problem, test, frame)
        elif outcome.timed_out:
            results[i] = {"status": "timeout", "kind": "Timeout", "message": "Time limit exceeded."}
        elif outcome.memory_limit_hit:
            results[i] = {"status": "memory_limit", "kind": "MemoryError", "message": "Memory limit exceeded."}
        else:
            results[i] = {"status": "runtime_error", "kind": "Crash",
                          "message": f"The program crashed ({run.status or 'runtime error'})."}
    report["wall_ms"] = round(wall, 1)
    report["cpu_ms"] = round(cpu, 1) if cpu else None
    report["peak_memory_kb"] = round(peak / 1024) if peak else None
    entries = [_test_entry(t, i, results[i]["status"], results[i]) for i, t in enumerate(tests)]
    report["tests"] = entries
    report["passed"] = sum(1 for e in entries if e["passed"])
    report["visible_passed"] = sum(1 for e in entries if e["passed"] and e["visibility"] != "hidden")
    report["hidden_passed"] = sum(1 for e in entries if e["passed"] and e["visibility"] == "hidden")
    statuses = {e["status"] for e in entries}
    report["message"] = ("Time limit exceeded on at least one test." if "timeout" in statuses else
                         "Memory limit exceeded on at least one test." if "memory_limit" in statuses else
                         "Runtime error on at least one test." if "runtime_error" in statuses else
                         f"{report['passed']}/{report['total']} tests passed.")
    if mode == "run" and captured and all(t.get("visibility", "example") != "hidden" for t in tests):
        report["stdout"] = "\n".join(captured)[:4000]
    return report


def _shift_lines(text: str, offset: int) -> str:
    """Map compiler line numbers of the generated file back to the candidate's own lines."""
    if not offset:
        return text

    def shift(m):
        line = int(m.group(2)) - offset
        return f"{m.group(1)}{line if line > 0 else '?'}"

    return re.sub(r"((?:main|Main|source|solution|prog)\.\w+:)(\d+)", shift, text)


def provider_health() -> Dict[str, Any]:
    names = {providers.route(lang) for lang in LANGUAGES}
    out: Dict[str, Any] = {"default": providers.default_provider(), "routes": {lang: providers.route(lang) for lang in LANGUAGES}}
    for name in sorted(names):
        if name == "local":
            out["local"] = {"provider": "local", "status": "ok" if settings()["enabled"] else "disabled"}
        else:
            out[name] = providers.remote_provider(name).health()
            out[name]["usage_today"] = providers.usage.today(name)
            out[name]["daily_quota"] = providers.daily_quota(name)
    return out



# ============================================================================= script problems (stdin -> stdout)

def _execute_stdio(problem: Dict[str, Any], language: str, source: str, tests: List[Dict[str, Any]], *, mode: str,
                   provider) -> Dict[str, Any]:
    """Whole-program problems: each test feeds ``stdin`` and compares the program's stdout as text.

    Hidden tests: neither the output nor stderr is returned. Locally only Python is supported (Bash needs a
    remote provider); the Python child installs the same audit hook as function problems."""
    report = _base_report(language, tests)
    report["isolation"] = "remote_provider" if provider is not None else isolation_for(language)
    try:
        check_source(language, source)
    except SourceRejected as exc:
        report.update(status="rejected", message=str(exc))
        report["compile"] = {"ok": False, "output": str(exc), "duration_ms": 0}
        report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
        return report
    per_test = max(0.1, int(problem.get("time_limit_ms") or 2000) / 1000)
    memory = int(problem.get("memory_limit_mb") or 256)
    if language == "python":
        stdins = [json.dumps({"code": source, "stdin": t["stdin"]}).encode("utf-8") for t in tests]
    else:
        stdins = [t["stdin"].encode("utf-8") for t in tests]
    outcomes = []
    if provider is not None:
        runs = provider.run_many(language, programs.build(language, problem, source), stdins, cpu_seconds=per_test,
                                 memory_mb=memory, compiler_options=programs.COMPILER_OPTIONS.get(language))
        if len(runs) != len(tests):
            raise providers.ProviderError("the provider returned a different number of results than tests sent")
        outcomes = [r.outcome for r in runs]
    else:
        if language != "python":
            raise ExecutionUnavailable(f"{language} script problems need a remote execution provider.")
        from app.execution.mongo_child import STDIO_PY_CHILD

        python, in_container = sandbox_python()
        ws = new_workspace()
        try:
            (ws / "child.py").write_text(STDIO_PY_CHILD, encoding="utf-8")
            for stdin in stdins:
                outcomes.append(run_local([python, "-I", "-S", "-B", str(ws / "child.py")], cwd=ws,
                                          env=__import__("app.execution.sandbox", fromlist=["minimal_env"]).minimal_env(),
                                          stdin=stdin, timeout_s=per_test + 1.0, memory_mb=memory + 64,
                                          cpu_seconds=per_test + 1.0, max_processes=1, max_output_bytes=MAX_OUTPUT_BYTES,
                                          os_isolation=in_container))
        except SandboxSetupError:
            report.update(status="sandbox_error", message="The secure sandbox could not be created, so the code was not run.")
            report["tests"] = [_test_entry(t, i, "not_run", None) for i, t in enumerate(tests)]
            return report
        finally:
            remove_workspace(ws)
    results: Dict[int, Dict[str, Any]] = {}
    wall = cpu = 0.0
    peak = 0
    for i, (test, outcome) in enumerate(zip(tests, outcomes)):
        wall += outcome.wall_ms or 0
        cpu += (outcome.cpu_seconds or 0) * 1000
        peak = max(peak, outcome.peak_memory_bytes or 0)
        out_text = outcome.stdout.decode("utf-8", "replace")
        err_text = outcome.stderr.decode("utf-8", "replace")
        if i == 0 and language == "python" and outcome.exit_code not in (0, None) and "SyntaxError" in err_text:
            report.update(status="compile_error", message="The code could not be loaded.")
            report["compile"] = {"ok": False, "output": "\n".join(err_text.strip().splitlines()[-4:]), "duration_ms": None}
            report["tests"] = [_test_entry(t, j, "not_run", None) for j, t in enumerate(tests)]
            return report
        if outcome.timed_out:
            results[i] = {"status": "timeout", "kind": "Timeout", "message": "Time limit exceeded."}
        elif outcome.memory_limit_hit:
            results[i] = {"status": "memory_limit", "kind": "MemoryError", "message": "Memory limit exceeded."}
        elif outcome.exit_code not in (0, None):
            tail = "\n".join(err_text.strip().splitlines()[-3:])
            results[i] = {"status": "runtime_error", "kind": "NonZeroExit", "message": f"Exit code {outcome.exit_code}. {tail}"[:500],
                          "actual": out_text[:2000]}
        else:
            passed = outputs_match(out_text, test["expected"], problem.get("comparison") or {"mode": "text"})
            results[i] = {"status": "passed" if passed else "wrong_answer", "kind": None, "message": None,
                          "actual": out_text[:2000]}
    report["wall_ms"] = round(wall, 1)
    report["cpu_ms"] = round(cpu, 1) if cpu else None
    report["peak_memory_kb"] = round(peak / 1024) if peak else None
    entries = [_test_entry(t, i, results[i]["status"], results[i]) for i, t in enumerate(tests)]
    report["tests"] = entries
    report["passed"] = sum(1 for e in entries if e["passed"])
    report["visible_passed"] = sum(1 for e in entries if e["passed"] and e["visibility"] != "hidden")
    report["hidden_passed"] = sum(1 for e in entries if e["passed"] and e["visibility"] == "hidden")
    report["message"] = f"{report['passed']}/{report['total']} tests passed."
    return report
