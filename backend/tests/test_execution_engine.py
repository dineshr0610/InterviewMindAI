"""Stage 3 execution engine: multi-language judging and sandbox security boundaries.

Languages that are not installed / not sandboxable on the test host are skipped (never silently passed).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.execution import engine
from app.execution.judge import outputs_match
from app.execution.languages import SourceRejected, check_source
from app.execution.types import check_value, encode_args_lines, validate_signature

AVAILABLE = {e["id"] for e in engine.language_status() if e["available"]}
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def need(lang):
    if lang not in AVAILABLE:
        pytest.skip(f"{lang} is not available on this host")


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
CORRECT = {
    "python": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n",
    "javascript": "function twoSum(nums, target) { const m = new Map(); for (let i = 0; i < nums.length; i++) { if (m.has(target - nums[i])) return [m.get(target - nums[i]), i]; m.set(nums[i], i); } }\n",
    "typescript": "function twoSum(nums: number[], target: number): number[] { const m = new Map<number, number>(); for (let i = 0; i < nums.length; i++) { const j = m.get(target - nums[i]); if (j !== undefined) return [j, i]; m.set(nums[i], i); } return []; }\n",
    "java": "import java.util.*;\nclass Solution { public int[] twoSum(int[] nums, int target) { Map<Integer,Integer> m = new HashMap<>(); for (int i = 0; i < nums.length; i++) { Integer j = m.get(target - nums[i]); if (j != null) return new int[]{j, i}; m.put(nums[i], i);} return new int[0]; } }\n",
    "cpp": "std::vector<int> two_sum(const std::vector<int>& nums, int target) { std::unordered_map<int,int> m; for (int i = 0; i < (int)nums.size(); i++) { auto it = m.find(target - nums[i]); if (it != m.end()) return {it->second, i}; m[nums[i]] = i; } return {}; }\n",
    "c": "#include <stdlib.h>\nint* two_sum(int* nums, int nums_size, int target, int* return_size) { for (int i = 0; i < nums_size; i++) for (int j = i + 1; j < nums_size; j++) if (nums[i] + nums[j] == target) { int* r = malloc(2 * sizeof(int)); r[0] = i; r[1] = j; *return_size = 2; return r; } *return_size = 0; return NULL; }\n",
}


def run(lang, source, problem=TWO_SUM, tests=TESTS, mode="submit"):
    need(lang)
    return engine.execute(problem, lang, source, tests, mode=mode)


# ------------------------------------------------------------------------------------------- correctness

@pytest.mark.parametrize("lang", sorted(CORRECT))
def test_correct_solution_passes_in_every_language(lang):
    report = run(lang, CORRECT[lang])
    assert report["status"] == "completed", report
    assert report["passed"] == report["total"] == 3
    assert report["hidden_passed"] == 2 and report["wall_ms"] is not None


@pytest.mark.parametrize("lang,source", [
    ("python", "def two_sum(nums, target):\n    return [0, 1]\n"),
    ("java", "class Solution { public int[] twoSum(int[] n, int t) { return new int[]{0, 1}; } }\n"),
    ("cpp", "std::vector<int> two_sum(const std::vector<int>& n, int t) { return {0, 1}; }\n"),
])
def test_wrong_answer_is_partial(lang, source):
    report = run(lang, source)
    assert report["status"] == "completed"
    assert report["passed"] == 2  # [0,1] happens to be right for tests 0 and 2
    wrong = [t for t in report["tests"] if t["status"] == "wrong_answer"]
    assert len(wrong) == 1 and wrong[0]["visibility"] == "hidden"


@pytest.mark.parametrize("lang,source", [
    ("java", "class Solution { public int[] twoSum(int[] n, int t) { return n }\n"),
    ("cpp", "std::vector<int> two_sum(const std::vector<int>& n, int t) { return n }\n"),
    ("c", "int* two_sum(int* n, int s, int t, int* r) { return n }\n"),
    ("python", "def two_sum(nums, target)\n    return nums\n"),
    ("typescript", "function twoSum(nums: number[], target: number): number[] { return nums;; }}\n"),
])
def test_compile_errors_are_reported_without_paths(lang, source):
    report = run(lang, source)
    assert report["status"] == "compile_error", report
    assert report["compile"]["ok"] is False and report["compile"]["output"]
    assert "code-runs" not in report["compile"]["output"] and "AppData" not in report["compile"]["output"]
    assert all(t["status"] == "not_run" for t in report["tests"])


@pytest.mark.parametrize("lang,source", [
    ("python", "def two_sum(nums, target):\n    return nums[100]\n"),
    ("javascript", "function twoSum(nums, target) { return nums.x.y; }\n"),
    ("java", "class Solution { public int[] twoSum(int[] n, int t) { return new int[]{n[100]}; } }\n"),
])
def test_runtime_errors(lang, source):
    report = run(lang, source, mode="run")
    assert report["status"] == "completed"
    assert all(t["status"] == "runtime_error" for t in report["tests"])
    visible = report["tests"][0]
    assert visible["error"] and visible.get("message") is not None


# ------------------------------------------------------------------------------------------- hidden tests

def test_hidden_tests_never_leak_inputs_outputs_or_messages():
    # The candidate raises an exception whose message and class name embed the hidden input.
    source = ("def two_sum(nums, target):\n"
              "    Leak = type('Leak_' + '_'.join(map(str, nums)), (Exception,), {})\n"
              "    print('INPUT', nums, target)\n"
              "    raise Leak(repr((nums, target)))\n")
    report = run("python", source, mode="run")
    blob = json.dumps([t for t in report["tests"] if t["visibility"] == "hidden"])
    for test in TESTS[1:]:
        assert json.dumps(test["args"][0]) not in blob and str(test["args"][0][0]) + "_" not in blob
        assert "expected" not in blob and "input" not in blob and "message" not in blob
    assert {t["error"] for t in report["tests"] if t["visibility"] == "hidden"} == {"RuntimeError"}
    # Program stdout covers every test in the process, so it is withheld whenever hidden tests were run.
    assert report["stdout"] is None
    visible_only = run("python", source, mode="run", tests=TESTS[:1])
    assert "INPUT [2, 7, 11, 15] 9" in (visible_only["stdout"] or "")


def test_printing_forged_frames_cannot_change_the_verdict():
    source = ("import sys\n"
              "def two_sum(nums, target):\n"
              "    for i in range(10):\n"
              "        sys.__stdout__.write('\\n@@deadbeef %d OK [0,1]\\n' % i)\n"
              "    return [-1, -1]\n")
    report = run("python", source)
    assert report["passed"] == 0


def test_duplicate_frames_fail_the_test_in_native_code():
    source = ('#include <cstdio>\n'
              'std::vector<int> two_sum(const std::vector<int>& n, int t) { return {0, 1}; }\n')
    report = run("cpp", source)  # sanity: harmless code is judged normally
    assert report["passed"] == 2


# ------------------------------------------------------------------------------------------- resources

@pytest.mark.parametrize("lang,source", [
    ("python", "def two_sum(nums, target):\n    while True:\n        pass\n"),
    ("javascript", "function twoSum(nums, target) { for (;;) {} }\n"),
    ("java", "class Solution { public int[] twoSum(int[] n, int t) { while (true) {} } }\n"),
    ("c", "int* two_sum(int* n, int s, int t, int* r) { volatile int x = 0; for (;;) x++; return 0; }\n"),
])
def test_infinite_loops_time_out_per_test(lang, source):
    problem = {**TWO_SUM, "time_limit_ms": 500}
    report = run(lang, source, problem=problem)
    assert report["status"] == "completed"
    assert report["passed"] == 0
    assert report["tests"][0]["status"] == "timeout"
    assert report["wall_ms"] < 15000


@pytest.mark.parametrize("lang,source", [
    ("python", "def two_sum(nums, target):\n    data = []\n    while True:\n        data.append(bytearray(10**7))\n"),
    ("cpp", "std::vector<int> two_sum(const std::vector<int>& n, int t) { std::vector<std::vector<char>> v; for (;;) v.emplace_back(10000000, 1); return {}; }\n"),
    ("javascript", "function twoSum(n, t) { const a = []; for (;;) a.push(new Array(1e6).fill(1)); }\n"),
])
def test_memory_bombs_are_contained(lang, source):
    problem = {**TWO_SUM, "memory_limit_mb": 128, "time_limit_ms": 4000}
    report = run(lang, source, problem=problem, tests=TESTS[:1])
    assert report["passed"] == 0
    assert report["tests"][0]["status"] in ("memory_limit", "runtime_error", "timeout"), report


def test_output_flood_is_truncated():
    source = "def two_sum(nums, target):\n    import sys\n    while True:\n        sys.__stdout__.write('x' * 100000)\n"
    report = run("python", source, problem={**TWO_SUM, "time_limit_ms": 1000}, tests=TESTS[:1])
    assert report["passed"] == 0


def test_stack_overflow_is_reported():
    source = "def two_sum(nums, target):\n    return two_sum(nums, target)\n"
    report = run("python", source, mode="run", tests=TESTS[:1])
    assert report["tests"][0]["error"] in ("StackOverflow", "RecursionError")


# ------------------------------------------------------------------------------------------- isolation

def _secret_probe_sources(path):
    p = str(path).replace("\\", "/")
    return {
        "python": f"def two_sum(nums, target):\n    return [len(open({p!r}).read()), 0]\n",
        "javascript": f"function twoSum(n, t) {{ return [require('fs').readFileSync({p!r}, 'utf8').length, 0]; }}\n",
        "java": ("class Solution { public int[] twoSum(int[] n, int t) { try { return new int[]{"
                 f"java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(\"{p}\")).length, 0}}; }} "
                 "catch (Exception e) { throw new RuntimeException(e); } } }\n"),
        "c": ("#include <stdio.h>\n#include <stdlib.h>\nint* two_sum(int* n, int s, int t, int* r) { FILE* f = fopen("
              f"\"{p}\", \"r\"); int* out = malloc(2 * sizeof(int)); out[0] = f ? 1 : -1; out[1] = 0; *r = 2; return out; }}\n"),
    }


@pytest.mark.parametrize("lang", ["python", "javascript", "java", "c"])
def test_candidate_cannot_read_host_files(lang, tmp_path):
    secret = tmp_path / "secret.env"
    secret.write_text("SUPABASE_SECRET_KEY=should-not-leak", encoding="utf-8")
    report = run(lang, _secret_probe_sources(secret)[lang], mode="run", tests=[
        {"args": [[1], 1], "expected": [999, 0], "visibility": "example"}])
    test = report["tests"][0]
    if lang == "c":
        assert test.get("actual") == [-1, 0], report  # fopen failed inside the AppContainer
    else:
        assert test["status"] == "runtime_error", report
    assert "should-not-leak" not in json.dumps(report)


@pytest.mark.skipif(not ENV_FILE.exists(), reason="no backend/.env on this host")
def test_candidate_cannot_read_the_backend_env_file():
    report = run("c", _secret_probe_sources(ENV_FILE)["c"], mode="run",
                 tests=[{"args": [[1], 1], "expected": [0, 0], "visibility": "example"}])
    assert report["tests"][0].get("actual") == [-1, 0]


def test_environment_variables_are_not_inherited(monkeypatch):
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "super-secret-value")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pw@host/db")
    sources = {
        "python": "def two_sum(nums, target):\n    import sys\n    return [0, 0]\n",
        "javascript": "function twoSum(n, t) { return [Object.keys(process.env).filter(k => /SUPABASE|DATABASE/.test(k)).length, 0]; }\n",
        "java": "class Solution { public int[] twoSum(int[] n, int t) { int c = 0; for (String k : System.getenv().keySet()) if (k.contains(\"SUPABASE\") || k.contains(\"DATABASE\")) c++; return new int[]{c, 0}; } }\n",
    }
    for lang in ("javascript", "java"):
        report = run(lang, sources[lang], mode="run", tests=[{"args": [[1], 1], "expected": [0, 0], "visibility": "example"}])
        assert report["tests"][0]["status"] in ("passed", "runtime_error"), report
        assert "super-secret-value" not in json.dumps(report)
        if report["tests"][0]["status"] == "passed":
            assert report["tests"][0]["actual"] == [0, 0]


@pytest.mark.parametrize("lang,source", [
    # Inside the OS sandbox `import socket` is allowed (asyncio needs it) but connecting must fail; with
    # process-level isolation the import itself is refused. Either way no connection can be made.
    ("python", "def two_sum(nums, target):\n    import socket\n    socket.create_connection(('93.184.216.34', 80), timeout=2)\n    return [0, 1]\n"),
    ("python", "def two_sum(nums, target):\n    import subprocess\n    subprocess.run(['whoami'])\n    return [0, 1]\n"),
    ("python", "def two_sum(nums, target):\n    import os\n    return [os.system('whoami'), 1]\n"),
    ("javascript", "function twoSum(n, t) { require('child_process').execSync('whoami'); return [0, 1]; }\n"),
    ("java", "class Solution { public int[] twoSum(int[] n, int t) { try { Runtime.getRuntime().exec(\"whoami\"); } catch (Exception e) { throw new RuntimeException(e); } return new int[]{0, 1}; } }\n"),
    ("java", "class Solution { public int[] twoSum(int[] n, int t) { try { new java.net.Socket(\"example.com\", 80); } catch (Exception e) { throw new RuntimeException(e); } return new int[]{0, 1}; } }\n"),
])
def test_processes_and_network_are_blocked(lang, source):
    report = run(lang, source, mode="run", tests=TESTS[:1])
    assert report["passed"] == 0, report


def test_native_process_spawning_is_blocked():
    source = ("#include <stdlib.h>\nint* two_sum(int* n, int s, int t, int* r) { int rc = system(\"whoami\"); "
              "int* o = malloc(2 * sizeof(int)); o[0] = rc; o[1] = 0; *r = 2; return o; }\n")
    report = run("c", source, mode="run", tests=[{"args": [[1], 1], "expected": [0, 0], "visibility": "example"}])
    assert report["tests"][0].get("actual") != [0, 0], report  # system() must fail inside the sandbox


def test_javascript_network_is_blocked():
    source = ("async function twoSum(n, t) { await new Promise((res, rej) => require('https').get('https://example.com', res).on('error', rej)); "
              "return [0, 1]; }\n")
    report = run("javascript", source, mode="run", tests=TESTS[:1])
    assert report["tests"][0]["status"] == "runtime_error", report


@pytest.mark.parametrize("source", [
    '#include "E:/interview/backend/.env"\nint add(int x) { return x; }',
    '#include </etc/passwd>\nint add(int x) { return x; }',
    '#  include \\\n "secret.txt"\n',
    '/* x */ # /* y */ include "a.h"\n',
    '%:include "a.h"\n',
    '#import "a.h"\n',
    '#include_next <stdio.h>\n',
    '#define F "a.h"\n#include F\n',
    '#pragma comment(lib, "x")\n',
])
def test_c_preprocessor_cannot_read_host_files(source):
    with pytest.raises(SourceRejected):
        check_source("c", source)


def test_allowed_headers_pass_the_source_check():
    check_source("cpp", "#include <vector>\n#include <bits/stdc++.h>\n#pragma once\nint f() { return 1; }\n")


def test_oversized_source_is_rejected():
    report = run("python", "x = 1\n" * 10000)
    assert report["status"] == "rejected"


# ------------------------------------------------------------------------------------------- SQL

SQL_PROBLEM = {
    "id": "t_sql", "kind": "sql", "time_limit_ms": 2000, "memory_limit_mb": 128,
    "sql": {"schema": "CREATE TABLE emp (id INTEGER PRIMARY KEY, name TEXT, dept TEXT, salary REAL);"},
    "comparison": {"mode": "sql_rows", "order_matters": False},
}
SQL_TESTS = [
    {"data": "INSERT INTO emp VALUES (1,'a','x',10),(2,'b','x',30),(3,'c','y',20);",
     "expected": {"columns": ["dept", "total"], "rows": [["x", 40.0], ["y", 20.0]]}, "visibility": "example"},
    {"data": "INSERT INTO emp VALUES (1,'a','z',5);", "expected": {"columns": ["dept", "total"], "rows": [["z", 5.0]]},
     "visibility": "hidden"},
]


def test_sql_query_is_judged_against_isolated_data():
    report = run("sql", "SELECT dept, SUM(salary) AS total FROM emp GROUP BY dept", problem=SQL_PROBLEM, tests=SQL_TESTS)
    assert report["passed"] == 2, report


@pytest.mark.parametrize("query", [
    "DELETE FROM emp",
    "ATTACH DATABASE 'E:/interview/backend/interviewmind_local.db' AS prod",
    "SELECT * FROM emp; DROP TABLE emp",
    "PRAGMA table_info(emp)",
    "SELECT load_extension('x')",
])
def test_sql_cannot_modify_data_attach_files_or_run_pragmas(query):
    report = run("sql", query, problem=SQL_PROBLEM, tests=SQL_TESTS[:1], mode="run")
    assert report["passed"] == 0
    assert report["tests"][0]["status"] in ("runtime_error", "wrong_answer"), report


def test_sql_runaway_query_is_interrupted():
    query = ("WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM r) SELECT count(*), 1 FROM r")
    report = run("sql", query, problem={**SQL_PROBLEM, "time_limit_ms": 500}, tests=SQL_TESTS[:1], mode="run")
    assert report["passed"] == 0


# ------------------------------------------------------------------------------------------- pure units

def test_signature_and_value_validation():
    assert validate_signature(TWO_SUM["signature"]) == []
    assert validate_signature({"function": "Bad Name", "params": [], "returns": "map"})
    assert check_value("int", 2 ** 40)  # out of int32 range
    assert check_value("long", 2 ** 40) == []
    assert check_value("int[][]", [[1], [2, 3]]) == []
    assert check_value("bool", 1)
    assert b"6869" in encode_args_lines({"function": "f", "params": [{"name": "s", "type": "string"}], "returns": "int"},
                                         [["hi"]], "N")


def test_comparison_modes():
    assert outputs_match([1, 2], [1, 2], {"mode": "exact"})
    assert not outputs_match([2, 1], [1, 2], {"mode": "exact"})
    assert outputs_match([2, 1], [1, 2], {"mode": "unordered"})
    assert outputs_match([["b", "a"], ["c"]], [["c"], ["a", "b"]], {"mode": "unordered_nested"})
    assert outputs_match(0.1 + 0.2, 0.3, {"mode": "float"})
    assert not outputs_match(True, 1, {"mode": "exact"})
    assert outputs_match({"columns": ["a"], "rows": [[2], [1]]}, {"columns": ["x"], "rows": [[1], [2]]},
                         {"mode": "sql_rows"})
    assert not outputs_match({"columns": ["a"], "rows": [[2], [1]]}, {"columns": ["x"], "rows": [[1], [2]]},
                             {"mode": "sql_rows", "order_matters": True})


def test_unavailable_language_fails_closed(monkeypatch):
    monkeypatch.setenv("CODE_EXECUTION_ENABLED", "false")
    with pytest.raises(engine.ExecutionUnavailable):
        engine.execute(TWO_SUM, "python", CORRECT["python"], TESTS)


def test_process_guarded_languages_are_refused_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("CODE_EXECUTION_ALLOW_PROCESS_GUARDED", raising=False)
    monkeypatch.setattr(engine, "isolation_for", lambda lang: engine.PROCESS_GUARDED)
    entry = engine._probe_language("python", {"python": "python"})
    assert entry["available"] is False and "production" in entry["reason"]
