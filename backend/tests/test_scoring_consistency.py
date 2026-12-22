"""QA regressions: coding scoring must not punish correct solutions, and Stage 3 / Stage 4 scores must agree."""

from __future__ import annotations

from app.domain.coding_scoring import evaluate
from app.domain.training_plan import build_stage_scores

PROBLEM = {"reference_time_complexity": "O(n)", "signature": {"function": "solve"}, "topics": ["arrays"]}

LINEAR = "def solve(xs):\n    total = 0\n    for x in xs:\n        total += x\n    return total\n"
QUADRATIC = "def solve(xs):\n    total = 0\n    for x in xs:\n        for y in xs:\n            total += 1\n    return total\n"


def report(passed: int, total: int, *, timeouts: int = 0, status: str = "completed") -> dict:
    tests = []
    for i in range(total):
        ok = i < passed
        tests.append({"visibility": "hidden" if i >= 2 else "example", "passed": ok,
                      "status": "passed" if ok else ("timeout" if i < passed + timeouts else "wrong_answer")})
    return {"status": status, "passed": passed, "total": total, "tests": tests, "hidden_passed": max(0, passed - 2),
            "hidden_total": max(0, total - 2)}


def test_optimal_solution_gets_full_efficiency():
    r = evaluate(PROBLEM, "python", LINEAR, report(10, 10))
    assert r["correctness_score"] == 70.0 and r["efficiency_score"] == 15.0


def test_correct_but_slower_than_expected_is_not_treated_as_a_failure():
    r = evaluate(PROBLEM, "python", QUADRATIC, report(10, 10))
    assert r["correctness_score"] == 70.0
    assert r["efficiency_score"] >= 9.0          # floor: every test, hidden included, passed within the limits
    assert r["efficiency_score"] < 15.0          # but it is still ranked below the optimal solution
    assert r["score"] >= 85


def test_wrong_slow_solution_still_loses_points():
    r = evaluate(PROBLEM, "python", QUADRATIC, report(5, 10))
    assert r["correctness_score"] == 35.0
    assert r["efficiency_score"] < 9.0           # no floor when tests fail; partial credit scales with correctness


def test_timeouts_are_real_inefficiency_evidence():
    r = evaluate(PROBLEM, "python", QUADRATIC, report(6, 10, timeouts=4))
    assert r["efficiency_score"] <= 5.0


def test_nothing_passed_scores_almost_nothing_and_efficiency_not_assessed():
    r = evaluate(PROBLEM, "python", LINEAR, report(0, 10))
    assert r["score"] <= 10.0 and r["efficiency_score"] is None


def test_compile_error_scores_zero_correctness():
    r = evaluate(PROBLEM, "python", "def solve(:", {"status": "compile_error", "passed": 0, "total": 10, "tests": []})
    assert r["correctness_score"] == 0.0


def _stage(coding_summary_score: float):
    legacy_rounded = round(coding_summary_score / 10, 1)  # the old lossy field
    coding = {"coding_score": legacy_rounded, "passed": 11, "total": 11, "complexity_score": 8.0,
              "coding_round": {"coding_score": coding_summary_score, "problems": [], "problems_completed": 1}}
    return build_stage_scores(resume_match={"resume_strength": 50, "module1_output": {"role_match_score": 60}},
                              messages=[], technical_performance=5.0, communication_performance=6.0, coding=coding)


def test_report_coding_stage_equals_stage3_summary_score_exactly():
    stages = _stage(28.5)["stages"]
    assert stages["coding"]["score"] == 28.5     # was 29.0 (28.5 -> 2.9 -> 29.0)


def test_overall_uses_documented_weights():
    out = _stage(40.0)
    w = out["weights"]
    s = {k: v["score"] for k, v in out["stages"].items() if v["measured"]}
    expected = round(sum(w[k] * s[k] for k in s) / sum(w[k] for k in s), 1)
    assert out["overall_score"] == expected


def test_skipped_coding_is_not_measured_and_excluded_from_overall():
    out = build_stage_scores(resume_match={"resume_strength": 50, "module1_output": {"role_match_score": 60}},
                             messages=[], technical_performance=5.0, communication_performance=6.0, coding=None)
    assert out["stages"]["coding"]["measured"] is False
    assert "coding" not in out["overall_basis"] and out["complete"] is False
