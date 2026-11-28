"""Isolated execution of untrusted candidate Python code (Stage 3).

Candidate code never runs inside the API process. Each submission runs in a
fresh child interpreter with layered restrictions:

1. ``python -I -S -B`` in an empty temporary directory, with a scrubbed
   environment (no API keys, database URLs or user paths are inherited).
2. OS limits: on Windows a Job Object (memory cap, a single process, killed
   when the job handle closes); on POSIX ``setrlimit`` (address space, CPU,
   file size, process count).
3. A Python audit hook installed *before* the candidate code is compiled. It
   blocks file opens, imports of system modules, subprocess/os.system, sockets,
   ctypes, frame and gc introspection. Audit hooks cannot be removed once added.
4. The child only receives test *arguments* and reports raw return values.
   Expected outputs (including hidden tests) stay in this process, which does
   the judging, so printing fake "passed" output cannot change the result.
   Results are framed with a random per-run nonce.
5. Wall-clock timeout and a cap on output size.

Limitations: this is defence in depth, not a VM. There is no network namespace
on Windows (sockets are blocked by the audit hook only). For hostile multi-user
deployments run submissions in a container or a judge service (e.g. Judge0)
and set ``CODE_EXECUTION_ENABLED=false`` here.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

EXECUTION_ENABLED = os.getenv("CODE_EXECUTION_ENABLED", "true").strip().lower() not in ("0", "false", "no")
TIMEOUT_SECONDS = float(os.getenv("CODE_EXECUTION_TIMEOUT_SECONDS", "8"))
MEMORY_LIMIT_MB = int(os.getenv("CODE_EXECUTION_MEMORY_MB", "256"))
MAX_OUTPUT_BYTES = 1_000_000
MAX_SOURCE_CHARS = 20_000

# Child program. It never contains candidate code; the code arrives on stdin.
_CHILD = r'''
import sys, json, time, io
_read = sys.stdin.read
_payload = json.loads(_read())
_nonce = _payload.pop("nonce")
_out = sys.stdout
_write = _out.write
_flush = _out.flush

ALLOWED_MODULES = {
    "math", "cmath", "collections", "collections.abc", "heapq", "bisect", "itertools", "functools",
    "operator", "string", "re", "json", "typing", "dataclasses", "decimal", "fractions",
    "statistics", "random", "copy", "enum", "array", "abc", "numbers", "sys",
}
for _m in ALLOWED_MODULES:
    if _m != "sys":
        try:
            __import__(_m)
        except Exception:
            pass

BLOCKED_PREFIXES = (
    "open", "os.", "subprocess.", "socket.", "ctypes.", "shutil.", "winreg.", "msvcrt.",
    "sys._getframe", "sys._current_frames", "sys.setprofile", "sys.settrace",
    "gc.get_objects", "gc.get_referrers", "gc.get_referents", "object.__getattr__", "code.__new__",
    "urllib.", "http.", "ftplib.", "smtplib.", "webbrowser.", "pty.", "fcntl.", "resource.",
    "_winapi.", "signal.", "cpython.", "function.__new__",
)

def _hook(event, args):
    if event == "import":
        name = args[0] or ""
        if name not in ALLOWED_MODULES and name.split(".")[0] not in {m.split(".")[0] for m in ALLOWED_MODULES}:
            raise ImportError("import of '%s' is not allowed in the coding sandbox" % name)
        return
    if event == "exec" or event == "compile" or event.startswith("builtins.") :
        return
    for prefix in BLOCKED_PREFIXES:
        if event == prefix or event.startswith(prefix):
            raise PermissionError("operation '%s' is not allowed in the coding sandbox" % event)

def _to_json(value, depth=0):
    if depth > 200:
        raise ValueError("result nested too deeply")
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if value == value and value not in (float("inf"), float("-inf")) else repr(value)
    if isinstance(value, (list, tuple)):
        return [_to_json(v, depth + 1) for v in value]
    if isinstance(value, dict):
        return {str(k): _to_json(v, depth + 1) for k, v in value.items()}
    raise TypeError("return value of type %s is not JSON-compatible" % type(value).__name__)

def _emit(obj):
    _write(_nonce + json.dumps(obj) + "\n")
    _flush()

sys.stdout = io.StringIO()   # candidate prints are discarded
sys.stderr = io.StringIO()
sys.setrecursionlimit(5000)
sys.addaudithook(_hook)

ns = {"__name__": "candidate"}
try:
    _code = compile(_payload["code"], "<candidate>", "exec")
    exec(_code, ns, ns)
except BaseException as exc:
    _emit({"compile_error": "%s: %s" % (type(exc).__name__, exc), "results": []})
    raise SystemExit(0)

fn = ns.get(_payload["function"])
if not callable(fn):
    _emit({"compile_error": "Function '%s' is not defined" % _payload["function"], "results": []})
    raise SystemExit(0)

results = []
for index, args in enumerate(_payload["tests"]):
    started = time.perf_counter()
    try:
        actual = fn(*args)
        results.append({"index": index, "actual": _to_json(actual), "error": None,
                        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3)})
    except BaseException as exc:
        results.append({"index": index, "actual": None, "error": "%s: %s" % (type(exc).__name__, exc),
                        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3)})
_emit({"compile_error": None, "results": results})
'''


def _clean_env() -> Dict[str, str]:
    """Only what the interpreter needs; never inherit secrets."""
    env: Dict[str, str] = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}
    if os.name == "nt":
        for key in ("SYSTEMROOT", "SystemRoot", "WINDIR"):
            if key in os.environ:
                env[key] = os.environ[key]
    return env


class _WindowsJob:
    """Job Object: memory limit, single active process, kill on close."""

    def __init__(self, memory_mb: int) -> None:
        import ctypes
        from ctypes import wintypes

        self._ctypes = ctypes
        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k32.CreateJobObjectW.restype = wintypes.HANDLE
        self._k32.OpenProcess.restype = wintypes.HANDLE
        self.handle = self._k32.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError("CreateJobObject failed")

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

        class BASIC(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD),
            ]

        class EXTENDED(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", BASIC), ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x8
        JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x100
        JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x400
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
        info = EXTENDED()
        info.BasicLimitInformation.LimitFlags = (
            JOB_OBJECT_LIMIT_ACTIVE_PROCESS | JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        )
        info.BasicLimitInformation.ActiveProcessLimit = 1
        info.ProcessMemoryLimit = memory_mb * 1024 * 1024
        ok = self._k32.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info))
        if not ok:
            self.close()
            raise OSError("SetInformationJobObject failed")

    def assign(self, pid: int) -> None:
        PROCESS_SET_QUOTA, PROCESS_TERMINATE = 0x0100, 0x0001
        proc = self._k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, pid)
        if not proc:
            raise OSError("OpenProcess failed")
        try:
            if not self._k32.AssignProcessToJobObject(self.handle, proc):
                raise OSError("AssignProcessToJobObject failed")
        finally:
            self._k32.CloseHandle(proc)

    def close(self) -> None:
        if self.handle:
            self._k32.CloseHandle(self.handle)
            self.handle = None


def _posix_limits(memory_mb: int, cpu_seconds: int):
    def apply() -> None:  # runs in the child before exec
        import resource

        mem = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        if hasattr(resource, "RLIMIT_NPROC"):
            resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
        os.setsid()

    return apply


def run_python_function(
    source_code: str,
    function_name: str,
    test_args: List[List[Any]],
    *,
    timeout_seconds: float = TIMEOUT_SECONDS,
    memory_mb: int = MEMORY_LIMIT_MB,
) -> Dict[str, Any]:
    """Execute ``function_name`` from ``source_code`` on each argument list in a sandboxed child.

    Returns ``{"compile_error", "results": [{index, actual, error, elapsed_ms}], "timed_out",
    "sandbox"}``. No pass/fail judgement happens here.
    """
    if not EXECUTION_ENABLED:
        return {"compile_error": None, "results": [], "timed_out": False, "disabled": True, "sandbox": None}
    if len(source_code) > MAX_SOURCE_CHARS:
        return {"compile_error": f"Source exceeds {MAX_SOURCE_CHARS} characters.", "results": [], "timed_out": False}

    nonce = "@@" + secrets.token_hex(16) + "@@"
    payload = json.dumps({"code": source_code, "function": function_name, "tests": test_args, "nonce": nonce})
    job: Optional[_WindowsJob] = None
    sandbox = "windows_job_object" if os.name == "nt" else "posix_rlimit"

    with tempfile.TemporaryDirectory(prefix="imcode_") as tmp:
        child = Path(tmp) / "child.py"
        child.write_text(_CHILD, encoding="utf-8")
        kwargs: Dict[str, Any] = dict(
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=tmp, env=_clean_env(),
        )
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["preexec_fn"] = _posix_limits(memory_mb, max(1, int(math.ceil(timeout_seconds))))

        started = time.perf_counter()
        proc = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(child)], **kwargs)
        try:
            if os.name == "nt":
                try:
                    job = _WindowsJob(memory_mb)
                    job.assign(proc.pid)  # before the payload (and so the candidate code) is sent
                except OSError:
                    proc.kill()
                    proc.wait()
                    if job:
                        job.close()
                    return {"compile_error": None, "results": [], "timed_out": False,
                            "sandbox_error": "Could not apply sandbox limits; code was not executed.", "sandbox": None}
            try:
                stdout, _stderr = proc.communicate(payload.encode("utf-8"), timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                return {"compile_error": None, "results": [], "timed_out": True, "sandbox": sandbox,
                        "wall_ms": round((time.perf_counter() - started) * 1000, 1)}
        finally:
            if job:
                job.close()  # KILL_ON_JOB_CLOSE terminates anything left in the job

    wall_ms = round((time.perf_counter() - started) * 1000, 1)
    text = stdout[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")
    framed = [line[len(nonce):] for line in text.splitlines() if line.startswith(nonce)]
    if not framed:
        crashed = "The program crashed or exceeded the memory limit before producing results."
        if proc.returncode not in (0, None):
            crashed += f" (exit code {proc.returncode})"
        return {"compile_error": None, "results": [], "timed_out": False, "crashed": crashed,
                "sandbox": sandbox, "wall_ms": wall_ms}
    try:
        data = json.loads(framed[-1])
    except json.JSONDecodeError:
        return {"compile_error": None, "results": [], "timed_out": False, "crashed": "Malformed sandbox output.",
                "sandbox": sandbox, "wall_ms": wall_ms}
    data.update({"timed_out": False, "sandbox": sandbox, "wall_ms": wall_ms})
    return data


def values_equal(actual: Any, expected: Any) -> bool:
    """Deep equality with float tolerance (JSON-normalised values)."""
    if isinstance(expected, float) or isinstance(actual, float):
        if isinstance(actual, bool) or isinstance(expected, bool):
            return actual == expected
        if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
            return math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-6)
        return False
    if isinstance(expected, list) and isinstance(actual, list):
        return len(actual) == len(expected) and all(values_equal(a, e) for a, e in zip(actual, expected))
    if isinstance(expected, dict) and isinstance(actual, dict):
        return actual.keys() == expected.keys() and all(values_equal(actual[k], expected[k]) for k in expected)
    return type(actual) is type(expected) and actual == expected if isinstance(expected, bool) else actual == expected
