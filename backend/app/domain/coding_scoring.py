"""Stage 3 scoring and feedback, computed only from server-side evidence.

Score (0-100) = 70 correctness + 15 efficiency + 15 code quality.

* Correctness: share of ALL tests (visible + hidden) that passed, as judged by the backend.
* Efficiency: evidence first (time-limit failures on hidden tests), then a static estimate of loop nesting
  compared with the reference complexity. It is labelled an *estimate*; when there is no evidence either way
  (e.g. nothing passed) it is not awarded and reported as "not assessed".
* Quality: deterministic checks (stub, function length, nesting depth, naming, swallowed exceptions, very
  long lines). Formatting differences are never penalised.
* No points for style without correctness: if no test passes, efficiency and quality are 0.

Feedback lists only facts derived from the run and the code. Common mistakes / optimal approach of the problem
are returned as *reference material*, never as claims about the candidate's code.
"""

from __future__ import annotations

import ast
import re
from typing import Any, Dict, List, Optional, Tuple

EVALUATOR_VERSION = "stage3-v1"
WEIGHTS = {"correctness": 70.0, "efficiency": 15.0, "quality": 15.0}
COMPLEXITY_RANK = {"O(1)": 0, "O(log n)": 1, "O(n)": 2, "O(n log n)": 3, "O(n^2)": 4, "O(n^3)": 5, "O(2^n)": 6}
_SINGLE_OK = {"i", "j", "k", "n", "m", "x", "y", "_", "a", "b", "c", "s", "t", "e", "r", "l"}


def _single_rank(reference: str) -> int:
    ref = (reference or "").replace(" ", "").lower()
    if "2^n" in ref or "n!" in ref:
        return 6
    if "n^3" in ref:
        return 5
    if "n^2" in ref or "n*n" in ref or re.search(r"o\([a-z]\*[a-z]\)", ref) or "n*m" in ref or "m*n" in ref:
        return 4
    if "nlogn" in ref or "logn)" in ref and "n" in ref.replace("logn", ""):
        return 3
    if "logn" in ref:
        return 1
    if ref.startswith("o(1"):
        return 0
    return 2


def _expression_rank(expr: str) -> int:
    """Rank one O(...) body. Every input size (V, E, D, R, k, "payload size" ...) is treated as one size n -
    the same simplification the static loop-nesting estimate makes - and a sum is ranked by its largest term."""
    expr = re.sub(r"\b(?!log\b|sqrt\b)[a-z][a-z_]*\b", "n", expr).replace(" ", "")
    terms, depth, current = [], 0, ""
    for ch in expr:
        depth += (ch == "(") - (ch == ")")
        if ch == "+" and depth == 0:
            terms.append(current)
            current = ""
        else:
            current += ch
    terms.append(current)
    return max((_single_rank(f"o({t})") for t in terms if t), default=2)


# "O(1) per call", "O(log n) amortised per operation", "O(k) per get/put request" ...
_PER_OPERATION = re.compile(
    r"^\s*(?:amorti[sz]ed\s+)?(?:time\s+)?(?:per|for each|each)\s+(?:[\w/-]+\s+)?"
    r"(?:call|operation|op|query|request|event|message|update|insert|lookup|access|command|item|step|tick|packet)s?\b")
# A per-operation cost applies to each of n operations; the function under test processes all of them, so the
# comparable whole-function cost is one growth class higher (O(1)/call -> O(n), O(log n)/op -> O(n log n)).
_TIMES_N = {0: 2, 1: 3, 2: 4, 3: 4, 4: 5, 5: 5, 6: 6}


def reference_rank(reference: str) -> int:
    """Rank the expected complexity text of a problem for comparison with the whole-function static estimate.

    When it names several O(...) costs (e.g. per query and per build), the largest one counts. A cost stated per
    call / per operation is multiplied by the number of operations, because the estimate measures the function that
    processes every operation (otherwise an optimal O(1)-per-call solution would look "worse" than expected)."""
    low = (reference or "").lower()
    ranks = []
    for match in re.finditer(r"\bo\s*\(", low):
        depth = 0
        for i in range(match.end(), len(low)):
            if low[i] == "(":
                depth += 1
            elif low[i] == ")":
                if depth == 0:
                    rank = _expression_rank(low[match.end():i])
                    if _PER_OPERATION.match(low[i + 1:i + 60]):
                        rank = _TIMES_N[rank]
                    ranks.append(rank)
                    break
                depth -= 1
    return max(ranks) if ranks else _single_rank(low)


# ----------------------------------------------------------------------------- static analysis

def _python_analysis(source: str, function: Optional[str]) -> Dict[str, Any]:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {"parsed": False, "error": f"SyntaxError line {exc.lineno}"}
    max_depth = 0
    sorts = recursion = False
    bare_except = swallowed = 0

    class V(ast.NodeVisitor):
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
            if name in ("sorted", "sort", "heapify", "nlargest", "nsmallest"):
                sorts = True
            if function and name == function:
                recursion = True
            self.generic_visit(node)

        def visit_ExceptHandler(self, node):
            nonlocal bare_except, swallowed
            if node.type is None:
                bare_except += 1
            if all(isinstance(b, ast.Pass) for b in node.body):
                swallowed += 1
            self.generic_visit(node)

    V().visit(tree)
    funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    target = next((f for f in funcs if f.name == function), None)
    stub = target is not None and all(isinstance(b, (ast.Pass, ast.Expr)) for b in target.body)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    longest = max((getattr(f, "end_lineno", f.lineno) - f.lineno + 1 for f in funcs), default=0)
    return {"parsed": True, "max_loop_nesting": max_depth, "sorts": sorts, "recursion": recursion, "stub": stub,
            "bare_except": bare_except, "swallowed_exceptions": swallowed, "longest_function_lines": longest,
            "single_letter_names": sorted(n for n in names if len(n) == 1 and n not in _SINGLE_OK)}


_LOOP = re.compile(r"\b(for|while)\s*\(")
_STRIP_STR = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`')
_STRIP_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)


def _brace_analysis(source: str, function: Optional[str]) -> Dict[str, Any]:
    """C-family estimate: loop nesting via braces. Approximate by design (labelled as an estimate)."""
    code = _STRIP_COMMENT.sub("", _STRIP_STR.sub('""', source))
    depth_stack: List[bool] = []
    max_loops = 0
    pending_loop = False
    for token in re.finditer(r"\b(?:for|while)\s*\(|\.forEach\(|\.map\(|\.filter\(|\.reduce\(|[{}]", code):
        t = token.group(0)
        if t == "{":
            depth_stack.append(pending_loop)
            pending_loop = False
            max_loops = max(max_loops, sum(depth_stack))
        elif t == "}":
            if depth_stack:
                depth_stack.pop()
        else:
            pending_loop = True
    sorts = bool(re.search(r"\b(sort|sorted|Arrays\.sort|Collections\.sort|qsort|std::sort|PriorityQueue|priority_queue)\b", code))
    recursion = bool(function and len(re.findall(rf"\b{re.escape(function)}\s*\(", code)) > 1)
    swallowed = len(re.findall(r"catch\s*\([^)]*\)\s*\{\s*\}", code))
    lines = [ln for ln in source.splitlines() if ln.strip()]
    stub = len(re.findall(r"[;{}]", code)) < 6 and ("return 0;" in code or "return {};" in code or "return null;" in code
                                                     or "Write your solution here" in source)
    names = set(re.findall(r"\b(?:int|long|double|let|const|var|String|auto|char|bool|boolean)\s+([A-Za-z_]\w*)", code))
    return {"parsed": True, "max_loop_nesting": max_loops, "sorts": sorts, "recursion": recursion, "stub": stub,
            "bare_except": 0, "swallowed_exceptions": swallowed, "longest_function_lines": len(lines),
            "single_letter_names": sorted(n for n in names if len(n) == 1 and n not in _SINGLE_OK)}


def analyze(language: str, source: str, function: Optional[str]) -> Dict[str, Any]:
    if language == "sql":
        return {"parsed": True, "sql": True, "longest_function_lines": len(source.splitlines())}
    result = _python_analysis(source, function) if language == "python" else _brace_analysis(source, function)
    if result.get("parsed"):
        depth = result["max_loop_nesting"]
        est = "O(n^3)" if depth >= 3 else "O(n^2)" if depth == 2 else "O(n log n)" if result["sorts"] else \
              "O(n)" if depth == 1 or result["recursion"] else "O(1)"
        result["estimated_time_complexity"] = est
    return result


# ----------------------------------------------------------------------------- scoring

def _quality(analysis: Dict[str, Any], source: str) -> Tuple[float, List[str], List[str]]:
    """(score 0-10, issues, positives)."""
    if not analysis.get("parsed"):
        return 0.0, ["The code could not be parsed for quality analysis."], []
    if analysis.get("stub"):
        return 0.0, ["The function body is still the starter stub."], []
    score = 10.0
    issues: List[str] = []
    positives: List[str] = []
    if analysis.get("longest_function_lines", 0) > 60:
        score -= 2
        issues.append(f"A function is {analysis['longest_function_lines']} lines long; extract helpers to keep it readable.")
    if analysis.get("max_loop_nesting", 0) >= 3:
        score -= 2
        issues.append("Loops are nested three or more levels deep.")
    if analysis.get("single_letter_names"):
        score -= 1
        issues.append("Non-descriptive variable names: " + ", ".join(analysis["single_letter_names"][:4]) + ".")
    if analysis.get("bare_except"):
        score -= 1.5
        issues.append("Bare `except:` catches every exception, including programming errors.")
    if analysis.get("swallowed_exceptions"):
        score -= 1.5
        issues.append("An exception handler silently ignores errors.")
    long_lines = sum(1 for ln in source.splitlines() if len(ln) > 160)
    if long_lines >= 3:
        score -= 0.5
        issues.append(f"{long_lines} lines exceed 160 characters.")
    if not issues:
        positives.append("No structural code-quality issues were detected by the automated checks.")
    return max(0.0, score), issues, positives


def evaluate(problem: Dict[str, Any], language: str, source: str, report: Dict[str, Any]) -> Dict[str, Any]:
    """Score one judged submission. ``report`` is the engine report (server-side truth)."""
    total = report.get("total") or 0
    passed = report.get("passed") or 0
    ratio = passed / total if total else 0.0
    function = (problem.get("signature") or {}).get("function")
    if language in ("javascript", "typescript", "java") and function:
        from app.execution.types import camel

        function = camel(function)
    analysis = analyze(language, source, function)
    tests = report.get("tests") or []
    timeouts = sum(1 for t in tests if t.get("status") == "timeout")
    mem = sum(1 for t in tests if t.get("status") == "memory_limit")
    runtime = sum(1 for t in tests if t.get("status") == "runtime_error")
    wrong = sum(1 for t in tests if t.get("status") == "wrong_answer")
    hidden_failed = sum(1 for t in tests if t.get("visibility") == "hidden" and not t.get("passed"))

    correctness = round(WEIGHTS["correctness"] * ratio, 2)

    # --- efficiency (estimate) ---------------------------------------------------------
    ref = problem.get("reference_time_complexity") or ""
    ref_rank = reference_rank(ref)
    est = analysis.get("estimated_time_complexity")
    eff_notes: List[str] = []
    if report.get("status") != "completed" or passed == 0:
        efficiency: Optional[float] = None
        eff_status = "not_assessed"
        eff_notes.append("Not assessed: no test passed, so there is no evidence about efficiency.")
    elif timeouts or mem:
        efficiency = 0.0 if timeouts + mem >= max(1, total // 3) else 5.0
        eff_status = "measured"
        eff_notes.append(f"{timeouts} test(s) exceeded the time limit and {mem} the memory limit.")
    elif language == "sql":
        efficiency = WEIGHTS["efficiency"]
        eff_status = "measured"
        eff_notes.append("All queries completed within the limits on the provided data.")
    elif est:
        est_rank = COMPLEXITY_RANK.get(est, 2)
        gap = max(0, est_rank - ref_rank)
        # Graded, not all-or-nothing: each growth class above the expected one costs 3 of the 15 points.
        efficiency = max(0.0, WEIGHTS["efficiency"] - 3.0 * gap)
        eff_status = "estimated"
        eff_notes.append(f"Estimated time complexity {est} (static loop analysis) vs expected {ref or 'n/a'}.")
        if gap and passed == total and total:
            # The static estimate is a heuristic (it cannot see early exits, bounded inputs or library calls). When
            # every test, hidden ones included, ran inside the limits, that is real evidence the solution is fast
            # enough, so a correct solution is never scored as if it were inefficient.
            floor = round(0.6 * WEIGHTS["efficiency"], 2)
            if efficiency < floor:
                efficiency = floor
            eff_notes.append("All tests, including the hidden ones, passed within the time and memory limits, so the "
                             "static estimate is not treated as a failure.")
    else:
        efficiency, eff_status = None, "not_assessed"
        eff_notes.append("Not assessed: the code could not be analysed.")
    if efficiency is not None and ratio < 1.0:
        efficiency = round(efficiency * ratio, 2)  # efficiency of a partly wrong solution counts proportionally

    # --- quality --------------------------------------------------------------------------
    q10, q_issues, q_pos = _quality(analysis, source)
    quality = round(q10 / 10 * WEIGHTS["quality"], 2) if passed else 0.0
    if not passed:
        q_pos = []

    score = round(correctness + (efficiency or 0) + quality, 1)
    if passed == 0:
        score = min(score, 10.0)

    # --- evidence-based feedback ---------------------------------------------------------
    strengths: List[str] = []
    weaknesses: List[str] = []
    suggestions: List[str] = []
    status = report.get("status")
    if status == "compile_error":
        weaknesses.append("The code did not compile/load: " + ((report.get("compile") or {}).get("output") or "")[:300])
        suggestions.append("Fix the compilation error first; use Run to check against the visible examples.")
    elif status == "rejected":
        weaknesses.append(report.get("message") or "The submission was rejected before execution.")
    elif status == "completed":
        if passed == total and total:
            strengths.append(f"All {total} tests passed, including {report.get('hidden_total', 0)} hidden tests.")
        elif passed:
            strengths.append(f"{passed} of {total} tests passed.")
        if hidden_failed:
            weaknesses.append(f"{hidden_failed} hidden test(s) failed: check edge cases (empty input, duplicates, "
                              "boundaries, large values) described in the constraints.")
        if wrong:
            weaknesses.append(f"{wrong} test(s) returned a wrong answer.")
        if runtime:
            kinds = sorted({t.get("error") for t in tests if t.get("status") == "runtime_error" and t.get("error")})
            weaknesses.append(f"{runtime} test(s) raised a runtime error ({', '.join(kinds) or 'error'}).")
        if timeouts:
            weaknesses.append(f"{timeouts} test(s) exceeded the time limit: the algorithm is likely too slow for the "
                              "largest inputs.")
            suggestions.append(f"Aim for {ref} time." if ref else "Look for an asymptotically faster approach.")
        if mem:
            weaknesses.append(f"{mem} test(s) exceeded the memory limit.")
        if eff_status == "estimated" and est and COMPLEXITY_RANK.get(est, 2) > ref_rank:
            weaknesses.append(f"Estimated complexity {est} is worse than the expected {ref} (static estimate).")
            suggestions.append(f"Reduce nested iteration; the expected solution runs in {ref}.")
        elif eff_status == "estimated" and est and passed == total:
            strengths.append(f"Estimated complexity {est} meets the expected {ref} (static estimate).")
        weaknesses += [i for i in q_issues if passed]
        strengths += q_pos
    else:
        weaknesses.append(report.get("message") or "The code could not be executed.")
    if passed < total and problem.get("topics"):
        suggestions.append("Practise: " + ", ".join(problem.get("topics_named") or problem["topics"]) + ".")

    return {
        "score": score,
        "correctness_score": correctness,
        "efficiency_score": efficiency,
        "quality_score": quality,
        "correctness_ratio": round(ratio, 4),
        "breakdown": {
            "weights": WEIGHTS,
            "tests": {"passed": passed, "total": total, "hidden_passed": report.get("hidden_passed"),
                      "hidden_total": report.get("hidden_total"), "timeouts": timeouts, "memory_limit": mem,
                      "runtime_errors": runtime, "wrong_answers": wrong},
            "complexity": {"status": eff_status, "estimated_time": est if eff_status == "estimated" else None,
                           "expected_time": ref or None, "expected_space": problem.get("reference_space_complexity"),
                           "method": "static loop-nesting analysis (estimate)" if eff_status == "estimated" else
                           ("time/memory limit evidence" if eff_status == "measured" else None),
                           "notes": eff_notes},
            "quality": {"score_10": q10 if passed else None, "issues": q_issues, "method": "deterministic checks"},
            "execution": {"wall_ms": report.get("wall_ms"), "cpu_ms": report.get("cpu_ms"),
                          "peak_memory_kb": report.get("peak_memory_kb"), "isolation": report.get("isolation")},
        },
        "feedback": {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "suggestions": suggestions,
            "optimal_approach": problem.get("optimal_approach"),
            "common_mistakes_for_this_problem": problem.get("common_mistakes") or [],
            "evidence_note": ("Scores come from the backend's own test execution. Complexity and quality are "
                              "automated estimates, not a human review."),
        },
        "evaluator_version": EVALUATOR_VERSION,
    }
