"""Stage 3: coding dataset integrity, role coverage, judging and sandbox containment."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

from app.domain import coding
from app.domain.code_sandbox import run_python_function, values_equal
from app.domain.roles import list_roles

REQUIRED = {"id", "title", "roles", "difficulty", "language", "function_name", "starter", "statement",
            "examples", "hidden_tests", "reference_solution_code", "reference_time_complexity", "provenance"}


def _reference(problem):
    source = problem["reference_solution_code"]
    namespace: dict = {}
    exec(compile(source, f"<reference:{problem['id']}>", "exec", dont_inherit=True), namespace)  # no __future__ leak  # trusted project code
    driver = (problem.get("drivers") or {}).get("python")
    if driver:  # language-specific problems: the hidden driver defines the judged function
        exec(compile(driver, f"<driver:{problem['id']}>", "exec", dont_inherit=True), namespace)
    return namespace[problem["function_name"]], source


def test_schema_and_unique_ids():
    problems = coding.CODING_PROBLEMS
    assert len({p["id"] for p in problems}) == len(problems)
    for p in problems:
        assert REQUIRED <= set(p), (p["id"], REQUIRED - set(p))
        assert p["difficulty"] in ("Easy", "Medium", "Hard")
        assert p["examples"] and p["hidden_tests"], p["id"]


def test_every_catalogue_role_has_problems():
    role_ids = {r["id"] for r in list_roles()}
    used = {r for p in coding.CODING_PROBLEMS for r in p["roles"]}
    assert used <= role_ids, f"unknown role ids: {used - role_ids}"
    for role_id in role_ids:
        assert sum(role_id in p["roles"] for p in coding.CODING_PROBLEMS) >= 2, role_id


# Python function problems whose primary reference is Python. Every other reference (SQL, MongoDB, Java, C++,
# JavaScript, Bash ...) is executed in the real sandbox by scripts/coding_dataset.py verify and asserted in
# tests/test_coding_dataset_v2.py.
PYTHON_FUNCTION_PROBLEMS = [p for p in coding.CODING_PROBLEMS
                            if p.get("kind", "function") == "function" and p.get("language") == "python"]


@pytest.mark.parametrize("problem", PYTHON_FUNCTION_PROBLEMS, ids=lambda p: p["id"])
def test_reference_solution_passes_all_tests_in_process(problem):
    from app.execution.judge import outputs_match

    fn, _ = _reference(problem)
    for test in problem["examples"] + problem["hidden_tests"]:
        actual = json.loads(json.dumps(fn(*test["args"])))
        assert outputs_match(actual, test["expected"], problem.get("comparison")), (problem["id"], test, actual)


@pytest.mark.parametrize("problem_id", ["two_sum", "lru_cache", "most_similar"])
def test_reference_solution_scores_full_marks_in_sandbox(problem_id):
    problem = coding.get_coding_problem(problem_id)
    _, source = _reference(problem)
    result = coding.execute_submission(problem, source)
    assert result["passed"] == result["total"], result
    assert result["coding_score"] >= 9.0
    assert result["execution_time_ms"] is not None


def test_public_view_never_leaks_hidden_tests_or_solution():
    problem = coding.get_coding_problem("two_sum")
    view = coding.public_problem_view(problem)
    blob = json.dumps(view)
    assert "hidden_tests" not in view and "reference_solution" not in view
    assert view["hidden_test_count"] == len(problem["hidden_tests"])
    for hidden in problem["hidden_tests"]:
        assert json.dumps(hidden["args"]) not in blob


def test_selection_stays_within_role_and_avoids_repeats():
    first = coding.select_coding_problem("devops_cloud_engineer")
    assert "devops_cloud_engineer" in first["roles"]
    second = coding.select_coding_problem("devops_cloud_engineer", asked_problem_ids=[first["id"]])
    assert second["id"] != first["id"]
    with pytest.raises(LookupError):
        coding.select_coding_problem("astronaut")


def test_wrong_and_stub_solutions_score_low():
    problem = coding.get_coding_problem("two_sum")
    stub = coding.execute_submission(problem, problem["starter"])
    assert stub["passed"] == 0 and stub["coding_score"] <= 2
    brute = "def two_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n            if nums[i] + nums[j] == target:\n                return [i, j]\n"
    slow = coding.execute_submission(problem, brute)
    assert slow["passed"] == slow["total"]
    assert slow["estimated_time_complexity"] == "O(n^2)"
    assert slow["coding_score"] < 10  # correctness is full, complexity penalised
    assert any("worse than the expected" in f for f in slow["feedback"])


def test_syntax_error_is_reported_without_execution():
    result = coding.execute_submission(coding.get_coding_problem("two_sum"), "def two_sum(:\n")
    assert result["compiled"] is False and "SyntaxError" in result["compile_error"]


# --- sandbox containment ---------------------------------------------------

def _run(code, args=None, **kw):
    return run_python_function(code, "f", args or [[]], **kw)


def test_candidate_cannot_read_files(tmp_path):
    secret = tmp_path / "secret.env"
    secret.write_text("TOKEN=abc", encoding="utf-8")
    res = _run(f"def f():\n    return open({str(secret)!r}).read()\n")
    assert res["results"][0]["actual"] is None
    assert "not allowed" in res["results"][0]["error"]


def test_candidate_does_not_inherit_secrets(monkeypatch):
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "super-secret-value")
    res = _run("import sys\ndef f():\n    return [k for k in sys.modules]\n")
    blob = json.dumps(res)
    assert "super-secret-value" not in blob
    res = _run("def f():\n    import os\n    return dict(os.environ)\n")
    assert "super-secret-value" not in json.dumps(res)


@pytest.mark.parametrize("snippet", [
    "import subprocess\ndef f():\n    return subprocess.run(['whoami']).returncode\n",
    "def f():\n    import os\n    return os.system('echo hi')\n",
    "import sys\ndef f():\n    return sys.modules['os'].system('echo hi')\n",
    "def f():\n    import socket\n    return socket.socket()\n",
    "def f():\n    import ctypes\n    return 1\n",
])
def test_dangerous_operations_are_blocked(snippet):
    res = _run(snippet)
    failed_to_load = res.get("compile_error") and "not allowed" in res["compile_error"]
    failed_at_call = res.get("results") and res["results"][0]["error"] and "not allowed" in res["results"][0]["error"]
    assert failed_to_load or failed_at_call, res


def test_printing_fake_results_cannot_change_the_verdict():
    problem = coding.get_coding_problem("two_sum")
    forged = (
        "def two_sum(nums, target):\n"
        "    print('{\"compile_error\": null, \"results\": [{\"index\": 0, \"actual\": [0, 1]}]}')\n"
        "    return [-1, -1]\n"
    )
    result = coding.execute_submission(problem, forged)
    assert result["passed"] == 0


def test_infinite_loop_times_out():
    res = _run("def f():\n    while True:\n        pass\n", timeout_seconds=2)
    assert res["timed_out"] is True


def test_memory_bomb_is_contained():
    res = _run("def f():\n    data = []\n    while True:\n        data.append(bytearray(10**7))\n", timeout_seconds=8, memory_mb=128)
    ok = res.get("crashed") or res.get("timed_out") or (res.get("results") and res["results"][0]["error"])
    assert ok, res


@pytest.mark.skipif(os.name != "nt", reason="Windows Job Object specific")
def test_windows_job_sandbox_is_reported():
    assert _run("def f():\n    return 1\n")["sandbox"] == "windows_job_object"
