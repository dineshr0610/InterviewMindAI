"""Stage 3 coding assessment: problem selection, sandboxed execution and scoring.

Problems come from the canonical catalogue (source: ``data/sources/coding/``, imported by
``scripts/import_datasets.py``). Each problem has public
examples (shown to the candidate) and hidden tests (never sent to the client).

Execution happens in :mod:`app.domain.code_sandbox`; judging (comparison with
expected outputs) happens here, in the API process.

Scoring is deterministic and explainable:
* 70% test results (examples + hidden tests)
* 15% estimated time complexity vs. the reference solution (static AST analysis)
* 15% code quality heuristics (structure, naming, size)
Complexity and quality are *estimates* and are labelled as such.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.domain.code_sandbox import EXECUTION_ENABLED, run_python_function, values_equal  # noqa: F401
from app.execution.judge import outputs_match

DIFFICULTY_ORDER = ["Easy", "Medium", "Hard"]


def _problems() -> List[Dict[str, Any]]:
    """Coding problems from the canonical catalogue (tables coding_problems / coding_test_cases)."""
    from app.data.catalog import get_catalog

    return [dict(p) for p in get_catalog().coding_problems]


def __getattr__(name: str):  # backwards-compatible CODING_PROBLEMS, always current
    if name == "CODING_PROBLEMS":
        return _problems()
    raise AttributeError(name)


def select_coding_problem(
    role_id: str,
    asked_problem_ids: Optional[List[str]] = None,
    difficulty: Optional[str] = None,
) -> Dict[str, Any]:
    """Pick an unasked problem assigned to ``role_id``, preferring the requested difficulty.

    Never returns a problem from another role (that would make submission fail
    the role check); raises ``LookupError`` if the role has no problems.
    """
    asked = set(asked_problem_ids or [])
    # Legacy single-problem flow (deprecated; the coding round uses app.services.coding_round_service):
    # it can only run plain Python function problems: no hidden test drivers (language-specific problems),
    # no numpy/pandas runtime requirements and no debugging starters. The coding round handles all of those.
    role_problems = [p for p in _problems() if role_id in p["roles"] and p.get("kind", "function") == "function"
                     and (not p.get("languages") or "python" in p["languages"])
                     and not (p.get("drivers") or {}).get("python") and not p.get("runtime_requirements")
                     and p.get("exercise_type") != "debugging"]
    if not role_problems:
        raise LookupError(f"No coding problems are defined for role '{role_id}'.")
    candidates = [p for p in role_problems if p["id"] not in asked] or role_problems
    if difficulty:
        target = difficulty.strip().capitalize()
        exact = [p for p in candidates if p["difficulty"] == target]
        if exact:
            candidates = exact
        elif target in DIFFICULTY_ORDER:
            idx = DIFFICULTY_ORDER.index(target)
            candidates.sort(key=lambda p: abs(DIFFICULTY_ORDER.index(p["difficulty"]) - idx))
    return candidates[0]


def get_coding_problem(problem_id: str) -> Optional[Dict[str, Any]]:
    """Return the internal problem definition, including hidden tests."""
    for problem in _problems():
        if problem["id"] == problem_id:
            return problem
    return None


def public_problem_view(problem: Dict[str, Any]) -> Dict[str, Any]:
    """Client-safe view: public examples only, never hidden tests or the reference solution."""
    examples = problem.get("examples") or []
    return {
        "id": problem.get("id"),
        "title": problem.get("title"),
        "coding_topic": problem.get("coding_topic"),
        "problem_type": problem.get("problem_type"),
        "difficulty": problem.get("difficulty"),
        "language": problem.get("language"),
        "statement": problem.get("statement"),
        "input": problem.get("input"),
        "output": problem.get("output"),
        "constraints": problem.get("constraints"),
        "starter": problem.get("starter"),
        "function_name": problem.get("function_name"),
        "test_cases": [{"input": t["args"], "output": t["expected"]} for t in examples],
        "hidden_test_count": len(problem.get("hidden_tests") or []),
    }


# ---------------------------------------------------------------------------
# Static analysis (estimates)
# ---------------------------------------------------------------------------

_COMPLEXITY_RANK = {"O(1)": 0, "O(log n)": 1, "O(n)": 2, "O(n log n)": 3, "O(n^2)": 4, "O(n^3)": 5, "O(2^n)": 6}


def _reference_rank(reference: str) -> int:
    ref = (reference or "").replace(" ", "").lower()
    if "nlogn" in ref:
        return 3
    if "n^2" in ref or "n*n" in ref or re.search(r"o\(n\*[a-z]\)", ref):
        return 4  # O(n*d): two nested loops are expected
    if "logn" in ref:
        return 1
    if "o(1)" in ref and "per" in (reference or "").lower():
        return 2  # "O(1) per operation" over n operations
    if "o(1)" in ref:
        return 0
    return 2


def analyze_code(source_code: str, function_name: str) -> Dict[str, Any]:
    """Estimate complexity and quality from the AST. Never executes the code."""
    try:
        tree = ast.parse(source_code or "")
    except SyntaxError as exc:
        return {"parse_error": f"SyntaxError: {exc.msg} (line {exc.lineno})", "estimated_time_complexity": "Unknown",
                "quality_score": 0, "quality_notes": ["The code does not parse."]}

    max_depth = 0
    sorts = recursion = False

    class Visitor(ast.NodeVisitor):
        depth = 0

        def _loop(self, node):
            nonlocal max_depth
            self.depth += 1
            max_depth = max(max_depth, self.depth)
            self.generic_visit(node)
            self.depth -= 1

        visit_For = visit_While = visit_AsyncFor = _loop

        def visit_comprehension(self, node):
            self._loop(node)

        def visit_Call(self, node):
            nonlocal sorts, recursion
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in ("sorted", "sort"):
                sorts = True
            if name == function_name:
                recursion = True
            # linear membership test on a list inside a loop is a common hidden O(n^2)
            self.generic_visit(node)

    Visitor().visit(tree)
    if max_depth >= 3:
        estimate = "O(n^3)"
    elif max_depth == 2:
        estimate = "O(n^2)"
    elif sorts:
        estimate = "O(n log n)"
    elif max_depth == 1 or recursion:
        estimate = "O(n)"
    else:
        estimate = "O(1)"

    functions = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    single_letter = [n for n in names if len(n) == 1 and n not in {"i", "j", "k", "n", "x", "y", "_"}]
    lines = [ln for ln in (source_code or "").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    body_is_stub = any(
        isinstance(f, ast.FunctionDef) and f.name == function_name and all(isinstance(b, (ast.Pass, ast.Expr)) for b in f.body)
        for f in functions
    )

    quality = 10
    notes: List[str] = []
    if body_is_stub:
        quality, notes = 0, ["The function body is still a stub."]
    else:
        if not any(f.name == function_name for f in functions):
            quality -= 4
            notes.append(f"Define the required function `{function_name}`.")
        if len(lines) > 60:
            quality -= 2
            notes.append("The solution is long; extract helpers or simplify.")
        if single_letter:
            quality -= 1
            notes.append("Use descriptive variable names (e.g. " + ", ".join(sorted(single_letter)[:3]) + ").")
        if max_depth >= 3:
            quality -= 2
            notes.append("Deeply nested loops are hard to read and usually slow.")
        if re.search(r"except\s*:", source_code or ""):
            quality -= 1
            notes.append("Avoid bare `except:`; catch specific exceptions.")
        if not notes:
            notes.append("Clear structure with no obvious style problems.")
    return {
        "estimated_time_complexity": estimate,
        "max_loop_nesting": max_depth,
        "uses_sorting": sorts,
        "uses_recursion": recursion,
        "quality_score": max(0, min(10, quality)),
        "quality_notes": notes,
    }


# ---------------------------------------------------------------------------
# Execution + scoring
# ---------------------------------------------------------------------------


def execute_submission(problem: Dict[str, Any], source_code: str) -> Dict[str, Any]:
    language = (problem.get("language") or "python").lower()
    examples = problem.get("examples") or []
    hidden = problem.get("hidden_tests") or []
    tests = [("example", t) for t in examples] + [("hidden", t) for t in hidden]
    analysis = analyze_code(source_code, problem.get("function_name") or "solve")

    base = {
        "language": language,
        "total": len(tests),
        "examples_total": len(examples),
        "hidden_total": len(hidden),
        "reference_time_complexity": problem.get("reference_time_complexity"),
        "reference_space_complexity": problem.get("reference_space_complexity"),
        "estimated_time_complexity": analysis.get("estimated_time_complexity"),
        "code_quality": analysis.get("quality_score", 0),
        "quality_notes": analysis.get("quality_notes", []),
        "analysis_method": "static AST analysis (estimate)",
    }

    if language != "python":
        return {**base, "compiled": False, "execution_available": False, "passed": 0, "failed": 0,
                "test_results": [], "runtime_error": None, "compile_error": None, "coding_score": None,
                "missing_dependency": "Only Python execution is available in the local sandbox."}
    if not EXECUTION_ENABLED:
        return {**base, "compiled": None, "execution_available": False, "passed": 0, "failed": 0,
                "test_results": [], "runtime_error": None, "compile_error": None, "coding_score": None,
                "missing_dependency": "Code execution is disabled (CODE_EXECUTION_ENABLED=false)."}
    if analysis.get("parse_error"):
        return {**base, "compiled": False, "execution_available": True, "passed": 0, "failed": len(tests),
                "test_results": [], "runtime_error": None, "compile_error": analysis["parse_error"],
                "coding_score": 0, "feedback": ["Fix the syntax error so the code can run."]}

    run = run_python_function(source_code, problem["function_name"], [t["args"] for _, t in tests])
    if run.get("sandbox_error"):
        return {**base, "compiled": None, "execution_available": False, "passed": 0, "failed": 0,
                "test_results": [], "runtime_error": None, "compile_error": None, "coding_score": None,
                "missing_dependency": run["sandbox_error"]}
    if run.get("timed_out"):
        return {**base, "compiled": True, "execution_available": True, "passed": 0, "failed": len(tests),
                "test_results": [], "runtime_error": "Execution timed out (possible infinite loop or very slow algorithm).",
                "compile_error": None, "coding_score": 0, "execution_time_ms": run.get("wall_ms"),
                "feedback": ["The program exceeded the time limit."]}
    if run.get("crashed"):
        return {**base, "compiled": True, "execution_available": True, "passed": 0, "failed": len(tests),
                "test_results": [], "runtime_error": run["crashed"], "compile_error": None, "coding_score": 0,
                "execution_time_ms": run.get("wall_ms"), "feedback": [run["crashed"]]}
    if run.get("compile_error"):
        return {**base, "compiled": False, "execution_available": True, "passed": 0, "failed": len(tests),
                "test_results": [], "runtime_error": None, "compile_error": run["compile_error"], "coding_score": 0,
                "feedback": ["The code failed to load: " + run["compile_error"]]}

    by_index = {r["index"]: r for r in run.get("results") or []}
    test_results = []
    for index, (kind, test) in enumerate(tests):
        r = by_index.get(index, {"actual": None, "error": "No result", "elapsed_ms": None})
        passed = r.get("error") is None and outputs_match(r.get("actual"), test["expected"], problem.get("comparison"))
        entry = {"index": index, "kind": kind, "passed": passed, "error": r.get("error"), "elapsed_ms": r.get("elapsed_ms")}
        if kind == "example":  # hidden inputs/expected outputs are never revealed
            entry.update({"input": test["args"], "expected": test["expected"], "actual": r.get("actual")})
        test_results.append(entry)

    passed = sum(1 for t in test_results if t["passed"])
    hidden_passed = sum(1 for t in test_results if t["passed"] and t["kind"] == "hidden")
    ratio = passed / max(1, len(tests))
    est_rank = _COMPLEXITY_RANK.get(analysis["estimated_time_complexity"], 2)
    ref_rank = _reference_rank(problem.get("reference_time_complexity", ""))
    complexity_score = 10 if est_rank <= ref_rank else max(0, 10 - 4 * (est_rank - ref_rank))
    coding_score = round(10 * (0.70 * ratio) + 0.15 * complexity_score + 0.15 * analysis["quality_score"], 1)
    if passed == 0:
        coding_score = min(coding_score, 2.0)  # style alone cannot earn a passing score

    feedback: List[str] = []
    if passed == len(tests):
        feedback.append("All example and hidden tests passed.")
    else:
        feedback.append(f"Passed {passed}/{len(tests)} tests ({hidden_passed}/{len(hidden)} hidden).")
        first_error = next((t["error"] for t in test_results if t["error"]), None)
        if first_error:
            feedback.append("First runtime error: " + first_error)
    if est_rank > ref_rank:
        feedback.append(
            f"Estimated complexity {analysis['estimated_time_complexity']} is worse than the expected "
            f"{problem.get('reference_time_complexity')}; consider a more efficient approach."
        )
    feedback.extend(n for n in analysis["quality_notes"] if n not in feedback)

    timings = [t["elapsed_ms"] for t in test_results if t.get("elapsed_ms") is not None]
    runtime_error = next((t["error"] for t in test_results if t["error"]), None)
    return {
        **base,
        "compiled": True,
        "execution_available": True,
        "passed": passed,
        "failed": len(tests) - passed,
        "hidden_passed": hidden_passed,
        "test_results": test_results,
        "runtime_error": runtime_error,
        "compile_error": None,
        "complexity_score": complexity_score,
        "coding_score": coding_score,
        "execution_time_ms": round(sum(timings), 3) if timings else None,
        "max_test_time_ms": max(timings) if timings else None,
        "sandbox": run.get("sandbox"),
        "feedback": feedback,
        # legacy keys used by assessment/recommendations
        "algorithm_quality": complexity_score,
        "time_complexity": analysis["estimated_time_complexity"] + " (estimated)",
        "space_complexity": "Reference: " + (problem.get("reference_space_complexity") or "n/a"),
    }


def review_code(source_code: str, problem: Dict[str, Any], passed_ratio: float) -> Dict[str, Any]:
    """Backwards-compatible static review used by older callers."""
    analysis = analyze_code(source_code, problem.get("function_name") or "solve")
    return {
        "algorithm_quality": 10 if analysis.get("estimated_time_complexity") in ("O(1)", "O(n)") else 5,
        "time_complexity": f"{analysis.get('estimated_time_complexity', 'Unknown')} (estimated)",
        "space_complexity": "Unknown",
        "code_quality": analysis.get("quality_score", 0),
        "coding_score": round(passed_ratio * 7 + analysis.get("quality_score", 0) * 0.3, 1),
    }
