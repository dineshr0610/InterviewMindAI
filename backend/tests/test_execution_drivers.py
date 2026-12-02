"""Hidden test drivers: language-specific problems (decorators, classes/interfaces, closures, generics, concurrency)
and numpy/pandas problems are judged by author-written drivers that the candidate never sees."""

from __future__ import annotations

import json

import pytest

from app.execution import engine
from app.services.coding_round_service import public_problem

AVAILABLE = set(engine.available_language_ids())


def need(lang):
    if lang not in AVAILABLE:
        pytest.skip(f"{lang} not available")


RETRY = {
    "id": "t_retry", "kind": "function", "time_limit_ms": 2000, "memory_limit_mb": 256, "languages": ["python"],
    "signature": {"function": "check_retry", "params": [{"name": "fail_times", "type": "int"}, {"name": "attempts", "type": "int"}],
                  "returns": "string[]"},
    "comparison": {"mode": "exact"},
    "starter_overrides": {"python": "def retry(times):\n    pass\n"},
    "drivers": {"python": (
        "def check_retry(fail_times, attempts):\n"
        "    log = []\n"
        "    @retry(attempts)\n"
        "    def flaky(x):\n"
        "        log.append('call')\n"
        "        if len(log) <= fail_times:\n"
        "            raise ValueError('boom')\n"
        "        return x * 2\n"
        "    try:\n"
        "        return [str(flaky(21)), str(len(log)), flaky.__name__]\n"
        "    except ValueError:\n"
        "        return ['failed', str(len(log)), flaky.__name__]\n")},
}
RETRY_TESTS = [{"args": [0, 3], "expected": ["42", "1", "flaky"], "visibility": "example"},
               {"args": [2, 3], "expected": ["42", "3", "flaky"], "visibility": "hidden"},
               {"args": [3, 3], "expected": ["failed", "3", "flaky"], "visibility": "hidden"}]
GOOD_RETRY = ("import functools\n\ndef retry(times):\n    def deco(fn):\n        @functools.wraps(fn)\n"
              "        def wrapper(*a, **k):\n            for i in range(times):\n                try:\n"
              "                    return fn(*a, **k)\n                except Exception:\n"
              "                    if i == times - 1:\n                        raise\n        return wrapper\n    return deco\n")


def test_python_decorator_problem_is_judged_by_hidden_driver():
    need("python")
    report = engine.execute(RETRY, "python", GOOD_RETRY, RETRY_TESTS)
    assert report["passed"] == 3, report
    no_wraps = GOOD_RETRY.replace("        @functools.wraps(fn)\n", "")
    assert engine.execute(RETRY, "python", no_wraps, RETRY_TESTS)["passed"] == 0  # __name__ not preserved


def test_drivers_and_overrides_are_not_exposed_publicly():
    view = public_problem({**RETRY, "title": "Retry", "difficulty": "Medium", "statement": "s", "examples": [],
                           "hidden_tests": RETRY_TESTS[1:]}, {})
    assert "check_retry(fail_times" not in json.dumps(view) and "drivers" not in view


JAVA_STACK = {
    "id": "t_generic_stack", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 256, "languages": ["java"],
    "signature": {"function": "run_ops", "params": [{"name": "ops", "type": "string[]"}], "returns": "string[]"},
    "comparison": {"mode": "exact"},
    "starter_overrides": {"java": "import java.util.*;\n\nclass BoundedStack<T> {\n}\n"},
    "drivers": {"java": (
        "class Driver {\n"
        "  static String[] runOps(String[] ops) {\n"
        "    BoundedStack<String> s = new BoundedStack<>(2);\n"
        "    java.util.List<String> out = new java.util.ArrayList<>();\n"
        "    for (String op : ops) {\n"
        "      try {\n"
        "        if (op.startsWith(\"push \")) { s.push(op.substring(5)); out.add(\"ok\"); }\n"
        "        else { out.add(s.pop()); }\n"
        "      } catch (IllegalStateException e) { out.add(\"error\"); }\n"
        "    }\n"
        "    return out.toArray(new String[0]);\n"
        "  }\n"
        "}\n")},
}
JAVA_TESTS = [{"args": [["push a", "push b", "push c", "pop", "pop", "pop"]],
               "expected": ["ok", "ok", "error", "b", "a", "error"], "visibility": "example"}]
JAVA_GOOD = ("import java.util.*;\n\nclass BoundedStack<T> {\n  private final Deque<T> items = new ArrayDeque<>();\n"
             "  private final int cap;\n  BoundedStack(int cap) { this.cap = cap; }\n"
             "  void push(T x) { if (items.size() == cap) throw new IllegalStateException(\"full\"); items.push(x); }\n"
             "  T pop() { if (items.isEmpty()) throw new IllegalStateException(\"empty\"); return items.pop(); }\n}\n")


def test_java_generic_class_problem_with_driver():
    need("java")
    assert engine.execute(JAVA_STACK, "java", JAVA_GOOD, JAVA_TESTS)["passed"] == 1
    bad = engine.execute(JAVA_STACK, "java", "class BoundedStack<T> { BoundedStack(int c) {} }\n", JAVA_TESTS)
    assert bad["status"] == "compile_error"  # missing push/pop


JS_COUNTER = {
    "id": "t_counter", "kind": "function", "time_limit_ms": 2000, "memory_limit_mb": 256, "languages": ["javascript"],
    "signature": {"function": "drive_counter", "params": [{"name": "n", "type": "int"}], "returns": "int[]"},
    "comparison": {"mode": "exact"},
    "starter_overrides": {"javascript": "function makeCounter(start) {\n}\n"},
    "drivers": {"javascript": (
        "async function driveCounter(n) {\n"
        "  const a = makeCounter(n), b = makeCounter(0);\n"
        "  a.inc(); a.inc(); b.inc();\n"
        "  const later = await new Promise(r => setTimeout(() => r(a.value()), 1));\n"
        "  return [later, b.value()];\n"
        "}\n")},
}


def test_javascript_closure_problem_with_async_driver():
    need("javascript")
    good = "function makeCounter(start) { let v = start; return { inc() { v += 1; }, value() { return v; } }; }\n"
    tests = [{"args": [5], "expected": [7, 1], "visibility": "example"}]
    assert engine.execute(JS_COUNTER, "javascript", good, tests)["passed"] == 1
    shared = "let v = 0; function makeCounter(start) { v = start; return { inc() { v += 1; }, value() { return v; } }; }\n"
    assert engine.execute(JS_COUNTER, "javascript", shared, tests)["passed"] == 0  # shared state is caught


def test_pandas_problem_runs_only_where_probed():
    problem = {"id": "t_pd", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 512, "languages": ["python"],
               "runtime_requirements": ["numpy", "pandas"], "comparison": {"mode": "exact"},
               "signature": {"function": "top_city", "params": [{"name": "rows", "type": "string[][]"}], "returns": "string"}}
    if not engine.data_libs_available():
        assert engine.languages_for_problem(problem) == []
        pytest.skip("numpy/pandas not available in the sandbox on this host")
    src = ("import pandas as pd\n\ndef top_city(rows):\n    df = pd.DataFrame(rows, columns=['city', 'amount'])\n"
           "    df['amount'] = df['amount'].astype(int)\n    return df.groupby('city')['amount'].sum().idxmax()\n")
    tests = [{"args": [[["a", "1"], ["b", "5"], ["a", "3"]]], "expected": "b", "visibility": "example"}]
    assert engine.execute(problem, "python", src, tests)["passed"] == 1


# ------------------------------------------------------------------------------------------- security additions

def test_asyncio_is_refused_under_process_only_isolation(monkeypatch):
    """Without an OS sandbox (no network isolation) sockets - and therefore asyncio's event loop - stay blocked."""
    need("python")
    from app.execution import languages

    monkeypatch.setattr(languages, "sandbox_python", lambda: (__import__("sys").executable, False))
    problem = {**RETRY, "drivers": None, "starter_overrides": None,
               "signature": {"function": "f", "params": [{"name": "n", "type": "int"}], "returns": "int"}}
    src = "import asyncio\n\ndef f(n):\n    return asyncio.run(asyncio.sleep(0, result=n))\n"
    report = engine._execute(problem, "python", src, [{"args": [3], "expected": 3, "visibility": "example"}],
                             mode="run", tools=__import__("app.execution.languages", fromlist=["toolchains"]).toolchains())
    assert report["passed"] == 0 and report["status"] in ("compile_error", "completed")


def test_driver_payload_never_contains_expected_outputs(tmp_path):
    from app.execution import languages

    tests = [{"args": [2, 3], "expected": ["SECRET-EXPECTED-VALUE"], "visibility": "hidden"}]
    prepared = languages.LANGUAGES["python"].prepare(tmp_path, GOOD_RETRY, RETRY, languages.toolchains())
    step = prepared.run([t["args"] for t in tests], "@@nonce")
    assert b"SECRET-EXPECTED-VALUE" not in step.stdin and b"expected" not in step.stdin


def test_pandas_cannot_read_project_files():
    need("python")
    if not engine.data_libs_available():
        pytest.skip("numpy/pandas not available in the sandbox on this host")
    from pathlib import Path

    secret = Path(__file__).resolve().parents[1] / ".env"
    problem = {"id": "t_pd_read", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 512, "languages": ["python"],
               "runtime_requirements": ["pandas"], "comparison": {"mode": "exact"},
               "signature": {"function": "f", "params": [{"name": "x", "type": "int"}], "returns": "int"}}
    src = f"import pandas as pd\n\ndef f(x):\n    return len(pd.read_csv({str(secret)!r}, header=None))\n"
    report = engine.execute(problem, "python", src, [{"args": [1], "expected": 0, "visibility": "example"}], mode="run")
    assert report["passed"] == 0
    assert report["tests"][0]["status"] == "runtime_error" and report["tests"][0]["error"] == "PermissionError"
    assert "SUPABASE" not in json.dumps(report) and "DATABASE_URL" not in json.dumps(report)


def test_debugging_starter_is_shown_but_never_judged():
    """The buggy starter is only a starting point; judging always runs the submitted code."""
    need("python")
    from app.execution.languages import starter_for

    problem = {**RETRY, "exercise_type": "debugging"}
    assert starter_for("python", problem) == RETRY["starter_overrides"]["python"]
    assert engine.execute(RETRY, "python", RETRY["starter_overrides"]["python"], RETRY_TESTS)["passed"] == 0


INTROSPECT = {"id": "t_introspect", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 256,
              "languages": ["python"], "comparison": {"mode": "exact"},
              "signature": {"function": "f", "params": [{"name": "n", "type": "int"}], "returns": "string"}}


def _run_one(src):
    report = engine.execute(INTROSPECT, "python", src, [{"args": [1], "expected": "?", "visibility": "example"}], mode="run")
    return report["tests"][0]


def test_dataclasses_and_inspect_signature_work_in_the_sandbox():
    need("python")
    dc = ("from dataclasses import dataclass, field\n@dataclass(order=True)\nclass P:\n    x: int\n"
          "    y: list = field(default_factory=list)\ndef f(n):\n    return str(P(n) < P(n + 1))\n")
    assert _run_one(dc)["status"] == "wrong_answer"  # ran and returned "True" (expected is a placeholder)
    sig = "import inspect\ndef g(a, b=2, *, c=3): pass\ndef f(n):\n    return str(inspect.signature(g))\n"
    assert _run_one(sig)["status"] == "wrong_answer"


def test_harness_module_nonce_and_payload_are_unreachable():
    need("python")
    src = ("import sys\ndef f(n):\n    m = sys.modules.get('__main__')\n"
           "    return 'leak' if m is not None and hasattr(m, '_nonce') else 'safe'\n")
    report = engine.execute(INTROSPECT, "python", src, [{"args": [1], "expected": "safe", "visibility": "example"}], mode="run")
    assert report["passed"] == 1


@pytest.mark.parametrize("src", [
    "def f(n):\n    g = (i for i in [1])\n    return str(g.gi_frame.f_back)\n",
    "def f(n):\n    try:\n        1 / 0\n    except Exception as e:\n        return str(e.__traceback__.tb_frame.f_back.f_globals)\n",
    "def g():\n    return 1\ndef f(n):\n    g.__code__.replace(co_consts=(None, 2))\n    return 'built'\n",
])
def test_frames_and_code_construction_stay_blocked(src):
    need("python")
    test = _run_one(src)
    assert test["status"] == "runtime_error" and test["error"] == "PermissionError"


def test_javascript_unhandled_rejection_does_not_lose_other_results():
    need("javascript")
    problem = {"id": "t_rej", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 256, "languages": ["javascript"],
               "comparison": {"mode": "exact"},
               "signature": {"function": "f", "params": [{"name": "n", "type": "int"}], "returns": "int"}}
    src = "function f(n) { if (n === 1) { Promise.reject(new Error('stray')); } return n * 2; }\n"
    tests = [{"args": [1], "expected": 2, "visibility": "example"}, {"args": [2], "expected": 4, "visibility": "example"}]
    assert engine.execute(problem, "javascript", src, tests, mode="run")["passed"] == 2


def test_python_thread_pool_executor_works():
    need("python")
    problem = {"id": "t_tpe", "kind": "function", "time_limit_ms": 3000, "memory_limit_mb": 256, "languages": ["python"],
               "comparison": {"mode": "exact"},
               "signature": {"function": "f", "params": [{"name": "n", "type": "int"}], "returns": "int"}}
    src = ("from concurrent.futures import ThreadPoolExecutor\n\ndef f(n):\n    with ThreadPoolExecutor(4) as ex:\n"
           "        return sum(ex.map(lambda x: x * x, range(n)))\n")
    assert engine.execute(problem, "python", src, [{"args": [10], "expected": 285, "visibility": "example"}])["passed"] == 1


@pytest.mark.parametrize("src", [
    "from collections import namedtuple\nP = namedtuple('P', 'x y')\ndef f(n):\n    return str(P(n, 2).x)\n",
    "from typing import TypedDict\nTD = TypedDict('TD', {'a': int})\ndef f(n):\n    return str(TD(a=n)['a'])\n",
    "import csv, io\ndef f(n):\n    return str(len(list(csv.reader(io.StringIO('a,b')))[0]) - 1)\n",
])
def test_namedtuple_typeddict_and_csv_work(src):
    need("python")
    report = engine.execute(INTROSPECT, "python", src, [{"args": [1], "expected": "1", "visibility": "example"}], mode="run")
    assert report["passed"] == 1, report


def test_asyncio_timeout_is_reliable_under_the_os_sandbox():
    need("python")
    from app.execution import languages

    if not languages.sandbox_python()[1]:
        pytest.skip("asyncio is only enabled under the OS sandbox")
    src = ("import asyncio\nasync def work(n):\n    async with asyncio.timeout(1):\n        await asyncio.sleep(0)\n"
           "        return await asyncio.wait_for(asyncio.sleep(0, result=n), 1)\ndef f(n):\n    return str(asyncio.run(work(n)))\n")
    tests = [{"args": [1], "expected": "1", "visibility": "example"}]
    assert all(engine.execute(INTROSPECT, "python", src, tests, mode="run")["passed"] == 1 for _ in range(4))
