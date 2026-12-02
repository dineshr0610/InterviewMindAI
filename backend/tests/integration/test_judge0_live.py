"""Live Judge0 integration (real network). Skipped unless JUDGE0_BASE_URL is set.

    # RapidAPI (Judge0 Cloud)
    JUDGE0_BASE_URL=https://judge0-ce.p.rapidapi.com JUDGE0_AUTH_MODE=rapidapi JUDGE0_API_KEY=... \
        python -m pytest tests/integration/test_judge0_live.py -q
    # self-hosted / keyless instance
    JUDGE0_BASE_URL=https://ce.judge0.com JUDGE0_AUTH_MODE=none python -m pytest tests/integration/test_judge0_live.py -q

Each language costs one submission per test case; the whole file uses about 20 submissions.
"""

from __future__ import annotations

import os

import pytest

from app.execution import engine, providers

pytestmark = pytest.mark.skipif(not os.environ.get("JUDGE0_BASE_URL"), reason="JUDGE0_BASE_URL not set")

TWO_SUM = {
    "id": "live_two_sum", "kind": "function", "time_limit_ms": 2000, "memory_limit_mb": 256,
    "signature": {"function": "two_sum", "params": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}],
                  "returns": "int[]"},
    "comparison": {"mode": "exact"},
}
TESTS = [
    {"args": [[2, 7, 11, 15], 9], "expected": [0, 1], "visibility": "example"},
    {"args": [[3, 3], 6], "expected": [0, 1], "visibility": "hidden"},
]
SOURCES = {
    "python": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n",
    "javascript": "function twoSum(nums, target) { for (let i = 0; i < nums.length; i++) for (let j = i + 1; j < nums.length; j++) if (nums[i] + nums[j] === target) return [i, j]; }\n",
    "typescript": "function twoSum(nums: number[], target: number): number[] { for (let i = 0; i < nums.length; i++) for (let j = i + 1; j < nums.length; j++) if (nums[i] + nums[j] === target) return [i, j]; return []; }\n",
    "java": "import java.util.*;\nclass Solution { public int[] twoSum(int[] nums, int target) { for (int i = 0; i < nums.length; i++) for (int j = i + 1; j < nums.length; j++) if (nums[i] + nums[j] == target) return new int[]{i, j}; return new int[0]; } }\n",
    "cpp": "std::vector<int> two_sum(const std::vector<int>& nums, int target) { for (int i = 0; i < (int)nums.size(); i++) for (int j = i + 1; j < (int)nums.size(); j++) if (nums[i] + nums[j] == target) return {i, j}; return {}; }\n",
    "c": "#include <stdlib.h>\nint* two_sum(int* nums, int n, int target, int* rs) { for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (nums[i] + nums[j] == target) { int* r = malloc(2 * sizeof(int)); r[0] = i; r[1] = j; *rs = 2; return r; } *rs = 0; return NULL; }\n",
}


@pytest.fixture(scope="module")
def judge0():
    providers.reset_providers()
    provider = providers.remote_provider("judge0")
    ok, reason = provider.configured()
    if not ok:
        pytest.skip(reason)
    return provider


def test_health(judge0):
    assert judge0.health()["status"] == "ok"


@pytest.mark.parametrize("language", sorted(SOURCES))
def test_language_runs_and_is_judged_by_our_backend(judge0, language):
    report = engine._execute_remote(TWO_SUM, language, SOURCES[language], TESTS, mode="submit", provider=judge0)
    assert report["status"] == "completed", report
    assert report["passed"] == 2, report


def test_sql_problem_via_python_sqlite(judge0):
    problem = {"id": "s", "kind": "sql", "time_limit_ms": 2000, "memory_limit_mb": 128,
               "sql": {"schema": "CREATE TABLE t (x INTEGER);"}, "comparison": {"mode": "sql_rows"}}
    tests = [{"data": "INSERT INTO t VALUES (1),(2);", "expected": {"columns": ["s"], "rows": [[3]]}, "visibility": "example"}]
    report = engine._execute_remote(problem, "sql", "SELECT SUM(x) AS s FROM t", tests, mode="submit", provider=judge0)
    assert report["passed"] == 1, report


def test_compile_error_and_timeout(judge0):
    bad = engine._execute_remote(TWO_SUM, "java", "class Solution { int[] twoSum(int[] n, int t) { return n }",
                                 TESTS[:1], mode="submit", provider=judge0)
    assert bad["status"] == "compile_error"
    slow = engine._execute_remote({**TWO_SUM, "time_limit_ms": 500}, "python",
                                  "def two_sum(nums, target):\n    while True:\n        pass\n", TESTS[:1], mode="submit",
                                  provider=judge0)
    assert slow["tests"][0]["status"] == "timeout"
