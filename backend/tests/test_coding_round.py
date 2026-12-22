"""Stage 3 coding round: selection, adaptive difficulty, scoring, sessions/ownership, persistence, Stage 4 hand-off.

Uses the real catalogue (verified dataset), the real sandbox, the real routes and a temporary SQLite database.
"""

from __future__ import annotations

import json
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base
from app.core.dependencies import get_db_session
from app.data import coding_dataset as cd
from app.data.catalog import get_catalog
from app.domain import coding_round as cr
from app.domain.coding_scoring import evaluate
from app.execution import engine
from main import app

DATASET = cd.load_dataset()
SOLUTIONS = {p.id: p.solutions for p in DATASET.problems}


def python_solution(problem_id: str) -> str:
    return SOLUTIONS[problem_id]["python"]


# ============================================================================= domain units

def _context(role_id="backend_developer", score=None, years=None, weak=()):
    catalog = get_catalog()
    return {"role_id": role_id, "role_name": catalog.roles[role_id]["name"], "years_experience": years,
            "claimed_languages": ["python"], "role_languages": ["python"],
            "stage2": {"measured": score is not None, "technical_score": score}, "weak_topics": list(weak)}


def test_catalogue_has_verified_problems_for_every_role():
    catalog = get_catalog()
    assert len(catalog.coding_problems) >= 100
    for role_id in catalog.roles:
        weights = catalog.role_coding_topics.get(role_id)
        assert weights, role_id
        relevant = [p for p in catalog.coding_problems if cr.relevance(p, weights, role_id)[0] >= 0.5]
        assert len(relevant) >= 8, (role_id, len(relevant))
        diffs = {p["difficulty"].lower() for p in relevant}
        assert {"easy", "medium"} <= diffs, (role_id, diffs)


@pytest.mark.parametrize("score,years,expected", [
    (2.0, None, "beginner"), (5.5, None, "intermediate"), (7.0, 5, "advanced"), (9.2, 10, "expert"),
    (9.5, 0.5, "intermediate"),   # performance capped one level above reported experience
    (None, 4, "advanced"), (None, None, "beginner"),
])
def test_initial_level_prefers_measured_performance(score, years, expected):
    level, reason = cr.initial_level(_context(score=score, years=years))
    assert level == expected and reason


def test_adaptive_difficulty_rules():
    assert cr.next_target("medium", {"correctness_ratio": 1.0, "efficiency_score": 15}, [])[0] == "hard"
    assert cr.next_target("medium", {"correctness_ratio": 1.0, "efficiency_score": 5}, [])[0] == "medium"
    assert cr.next_target("medium", {"correctness_ratio": 0.6, "efficiency_score": 10}, [])[0] == "medium"
    hist = [{"target": "medium", "direction": "start"}]
    assert cr.next_target("medium", {"correctness_ratio": 0.1}, hist)[0] == "easy"
    # never more than one step below the start, never two easier steps in a row
    hist = [{"target": "medium", "direction": "start"}, {"target": "easy", "direction": "down"}]
    assert cr.next_target("easy", {"correctness_ratio": 0.0}, hist)[0] == "easy"
    hist = [{"target": "hard", "direction": "down"}, {"target": "medium", "direction": "down"}]
    assert cr.next_target("medium", {"correctness_ratio": 0.0}, hist)[0] == "medium"
    assert cr.next_target("hard", {"correctness_ratio": 1.0, "efficiency_score": 15}, [])[0] == "hard"


@pytest.mark.parametrize("role_id", sorted(get_catalog().roles))
def test_selection_is_role_relevant_deterministic_and_never_repeats(role_id):
    catalog = get_catalog()
    ctx = _context(role_id=role_id)
    history, seen = [], set()
    for _ in range(4):
        problem, reason = cr.select_problem(context=ctx, catalog=catalog, available_languages=engine.available_language_ids(),
                                            target="medium", history=history, seed="s1",
                                            languages_for_problem=engine.languages_for_problem)
        assert problem["id"] not in seen
        assert reason["matched_topics"] and reason["why"]
        weights = catalog.role_coding_topics[role_id]
        assert cr.relevance(problem, weights, role_id)[0] >= 0.5
        seen.add(problem["id"])
        history.append({"problem_id": problem["id"], "topics": problem["topics"], "primary_topic": problem["primary_topic"]})
    again, _ = cr.select_problem(context=ctx, catalog=catalog, available_languages=engine.available_language_ids(),
                                 target="medium", history=[], seed="s1", languages_for_problem=engine.languages_for_problem)
    first = history[0]["problem_id"]
    assert again["id"] == first  # deterministic for the same inputs


def test_selection_targets_weak_topics():
    catalog = get_catalog()
    ctx = _context(role_id="backend_developer", weak=["sql_joins"])
    problem, reason = cr.select_problem(context=ctx, catalog=catalog, available_languages=engine.available_language_ids(),
                                        target="medium", history=[], seed="x",
                                        languages_for_problem=engine.languages_for_problem)
    assert "sql_joins" in problem["topics"] and reason["weak_topics"] == ["sql_joins"]


def test_map_text_to_topics():
    catalog = get_catalog()
    names = {sid: s["name"] for sid, s in catalog.skills.items()}
    assert "sql_joins" in cr.map_text_to_topics("Complex JOINs & subqueries", catalog.coding_topics, names)
    assert cr.map_text_to_topics("", catalog.coding_topics, names) == []


# ---------------------------------------------------------------------------- scoring

TWO_SUM = get_catalog().coding_problem("two_sum")


def _report(problem, source, language="python"):
    from app.data.coding_dataset import runtime_tests

    data = next(p.data for p in DATASET.problems if p.id == problem["id"])
    return engine.execute(cd.runtime_problem(data), language, source, runtime_tests(data))


def test_scoring_full_marks_requires_evidence():
    src = python_solution("two_sum")
    ev = evaluate(TWO_SUM, "python", src, _report(TWO_SUM, src))
    assert ev["correctness_score"] == 70 and ev["score"] >= 90
    assert any("hidden" in s for s in ev["feedback"]["strengths"])
    assert ev["breakdown"]["complexity"]["status"] == "estimated"


def test_stub_scores_low_and_gets_no_invented_praise():
    stub = "def two_sum(nums, target):\n    pass\n"
    ev = evaluate(TWO_SUM, "python", stub, _report(TWO_SUM, stub))
    assert ev["score"] <= 10 and ev["efficiency_score"] is None and ev["quality_score"] == 0
    assert ev["feedback"]["strengths"] == []
    assert "Not assessed" in " ".join(ev["breakdown"]["complexity"]["notes"])


def test_brute_force_loses_efficiency_points_only():
    brute = ("def two_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n"
             "            if nums[i] + nums[j] == target:\n                return [i, j]\n")
    report = _report(TWO_SUM, brute)
    ev = evaluate(TWO_SUM, "python", brute, report)
    if report["passed"] == report["total"]:
        assert ev["correctness_score"] == 70 and ev["efficiency_score"] < 15
        assert any("O(n^2)" in w for w in ev["feedback"]["weaknesses"])


def test_compile_error_feedback_is_factual():
    bad = "def two_sum(nums, target)\n    return []\n"
    ev = evaluate(TWO_SUM, "python", bad, _report(TWO_SUM, bad))
    assert ev["score"] == 0 and any("compile" in w.lower() for w in ev["feedback"]["weaknesses"])


# ============================================================================= API / service

async def _db():
    engine_ = create_async_engine("sqlite+aiosqlite:///:memory:")
    from app.models import CodeSubmission, Interview, InterviewMessage  # noqa: F401
    from app.models import coding_round  # noqa: F401

    async with engine_.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    return engine_, async_sessionmaker(engine_, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
async def api(monkeypatch):
    engine_, factory = await _db()

    async def override():
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = override
    from app.services import coding_round_service as svc

    svc.rate_limiter.events.clear()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        c.factory = factory
        yield c
    app.dependency_overrides.pop(get_db_session, None)
    await engine_.dispose()


async def _completed_interview(factory, role="Backend Developer", stage2_score=6.0, status="completed"):
    from app.domain.roles import resolve_role
    from app.models.interview import Interview, InterviewStatus

    role_cfg = resolve_role(role)
    iid = uuid.uuid4()
    async with factory() as s:
        s.add(Interview(id=iid, candidate_name="Coder", role=role, topic=role, difficulty="Medium",
                        status=InterviewStatus.COMPLETED if status == "completed" else InterviewStatus.ACTIVE,
                        role_snapshot=role_cfg,
                        candidate_profile={"skills": ["Python", "SQL", "REST APIs"], "technologies": ["Python"],
                                           "years_experience": 2},
                        resume_match={"matching_skills": ["Python", "SQL"], "missing_skills": ["Caching"]},
                        assessment_state={"current_difficulty": "Medium", "technical_scores": [stage2_score] * 4},
                        final_assessment={"technical_performance": stage2_score,
                                          "topic_scores": {"Database transactions": 4.0, "API design": 8.0},
                                          "weaknesses": {"technical": ["Database transactions"]}}))
        await s.commit()
    return iid


def ok(resp):
    assert 200 <= resp.status_code < 300, resp.text
    return resp.json()["data"]


async def _start(api, iid):
    data = ok(await api.post("/api/coding/sessions", json={"interview_id": str(iid), "preferred_language": "python"}))
    return data["session"]["session_id"], {"X-Coding-Session-Token": data["session_token"]}


async def test_session_requires_completed_stage2_and_is_unique(api):
    active = await _completed_interview(api.factory, status="active")
    r = await api.post("/api/coding/sessions", json={"interview_id": str(active)})
    assert r.status_code == 409 and r.json()["error_code"] == "interview_not_completed"
    iid = await _completed_interview(api.factory)
    await _start(api, iid)
    r = await api.post("/api/coding/sessions", json={"interview_id": str(iid)})
    assert r.status_code == 409 and r.json()["error_code"] == "active_session_exists"


async def test_ownership_is_enforced(api):
    iid = await _completed_interview(api.factory)
    sid, headers = await _start(api, iid)
    assert (await api.get(f"/api/coding/sessions/{sid}")).status_code == 401
    assert (await api.get(f"/api/coding/sessions/{sid}", headers={"X-Coding-Session-Token": "wrong"})).status_code == 403
    other_iid = await _completed_interview(api.factory)
    _, other_headers = await _start(api, other_iid)
    assert (await api.get(f"/api/coding/sessions/{sid}/problems/0", headers=other_headers)).status_code == 403
    assert ok(await api.get(f"/api/coding/sessions/{sid}", headers=headers))["status"] == "active"


async def test_problem_view_never_contains_hidden_tests_or_solutions(api):
    iid = await _completed_interview(api.factory)
    sid, headers = await _start(api, iid)
    view = ok(await api.get(f"/api/coding/sessions/{sid}/problems/0", headers=headers))
    problem = get_catalog().coding_problem(view["problem_id"])
    blob = json.dumps(view)
    for hidden in problem["hidden_tests"]:
        key = "args" if "args" in hidden else ("data" if "data" in hidden else "stdin")
        assert json.dumps(hidden[key]) not in blob
    for code in SOLUTIONS[problem["id"]].values():
        assert code.strip() not in blob
    assert view["hidden_test_count"] == len(problem["hidden_tests"])
    assert view["languages"] and all(l["starter_code"] for l in view["languages"])
    assert view["selection_reason"]


async def test_full_round_draft_run_submit_adapt_complete_and_stage4(api):
    iid = await _completed_interview(api.factory)
    sid, headers = await _start(api, iid)
    session = ok(await api.get(f"/api/coding/sessions/{sid}", headers=headers))
    assert session["level"] in cr.LEVELS and session["level_reason"]
    total = session["total_problems"]
    scores = []
    for position in range(total):
        view = ok(await api.get(f"/api/coding/sessions/{sid}/problems/{position}", headers=headers))
        pid = view["problem_id"]
        lang = "sql" if view["kind"] == "sql" else ("mongodb" if view["kind"] == "mongo" else
                                                    ("python" if "python" in SOLUTIONS[pid] else sorted(SOLUTIONS[pid])[0]))
        code = SOLUTIONS[pid].get(lang)
        assert code, (pid, lang)
        saved = ok(await api.put(f"/api/coding/sessions/{sid}/problems/{position}/draft", headers=headers,
                                 json={"language": lang, "code": code}))
        assert saved["saved_at"]
        run = ok(await api.post(f"/api/coding/sessions/{sid}/problems/{position}/run", headers=headers,
                                json={"language": lang, "code": code}))
        assert run["execution"]["hidden_total"] == 0 and run["execution"]["passed"] == run["execution"]["total"]
        if position == 0:
            sub = ok(await api.post(f"/api/coding/sessions/{sid}/problems/{position}/submit", headers=headers,
                                    json={"language": lang, "code": code}))
        else:
            # deliberately wrong second/third answers exercise adaptivity and partial scoring
            wrong = {"sql": "SELECT 1", "mongodb": '{"collection": "x", "find": {}}'}.get(lang, code.replace("return", "return None and ", 1))
            sub = ok(await api.post(f"/api/coding/sessions/{sid}/problems/{position}/submit", headers=headers,
                                    json={"language": lang, "code": wrong}))
        ev = sub["evaluation"]
        scores.append(ev["score"])
        assert 0 <= ev["score"] <= 100 and ev["breakdown"]["tests"]["total"] >= 4
        hidden = [t for t in sub["execution"]["tests"] if t["visibility"] == "hidden"]
        assert hidden and all(set(t) <= {"index", "visibility", "status", "passed", "error"} for t in hidden)
        # resubmitting is refused: submissions are final
        again = await api.post(f"/api/coding/sessions/{sid}/problems/{position}/submit", headers=headers,
                               json={"language": lang, "code": code})
        assert again.status_code == 409
        if position < total - 1:
            assert sub["next"]["completed"] is False and sub["next"]["position"] == position + 1
            assert sub["next"]["adaptive_reason"]
        else:
            assert sub["next"]["completed"] is True
    assert scores[0] >= 85
    results = ok(await api.get(f"/api/coding/sessions/{sid}/results", headers=headers))["summary"]
    assert results["problems_completed"] == total and results["coding_score"] is not None
    assert results["skill_performance"] and results["test_success_rate"] is not None
    assert results["weak_areas"] or results["strong_areas"]
    history = ok(await api.get(f"/api/coding/sessions/{sid}/submissions", headers=headers))["submissions"]
    assert {h["kind"] for h in history} == {"run", "submit"}
    # Stage 4 received the evidence
    from app.models.interview import Interview

    async with api.factory() as s:
        interview = await s.get(Interview, iid)
        assert interview.coding_result["source"] == "stage3_coding_round"
        assert interview.coding_result["coding_round"]["session_id"] == sid
        fa = interview.final_assessment
        assert fa["coding_performance"] is not None
        assert fa["stage_scores"]["stages"]["coding"]["measured"]
        assert fa["recommendations"]["coding_practice_areas"]
    # usage was tracked
    from app.models.coding_round import CodeExecutionUsage

    async with api.factory() as s:
        rows = (await s.execute(select(CodeExecutionUsage))).scalars().all()
        assert sum(r.executions for r in rows) >= total * 2


async def test_rate_limit_and_closed_problem(api, monkeypatch):
    from app.services import coding_round_service as svc

    monkeypatch.setattr(svc, "RUN_LIMIT", (2, 60.0))
    iid = await _completed_interview(api.factory)
    sid, headers = await _start(api, iid)
    view = ok(await api.get(f"/api/coding/sessions/{sid}/problems/0", headers=headers))
    lang = view["languages"][0]["id"]
    body = {"language": lang, "code": view["languages"][0]["starter_code"]}
    for _ in range(2):
        assert (await api.post(f"/api/coding/sessions/{sid}/problems/0/run", headers=headers, json=body)).status_code == 200
    r = await api.post(f"/api/coding/sessions/{sid}/problems/0/run", headers=headers, json=body)
    assert r.status_code == 429 and r.json()["error_code"] == "rate_limited"
    ok(await api.post(f"/api/coding/sessions/{sid}/problems/0/skip", headers=headers))
    r = await api.put(f"/api/coding/sessions/{sid}/problems/0/draft", headers=headers, json=body)
    assert r.status_code == 409


async def test_unavailable_execution_is_reported_not_scored(api, monkeypatch):
    iid = await _completed_interview(api.factory)
    sid, headers = await _start(api, iid)
    view = ok(await api.get(f"/api/coding/sessions/{sid}/problems/0", headers=headers))

    def down(*a, **k):
        raise engine.ExecutionUnavailable("provider outage")

    monkeypatch.setattr(engine, "execute", down)
    r = await api.post(f"/api/coding/sessions/{sid}/problems/0/submit", headers=headers,
                       json={"language": view["languages"][0]["id"], "code": "x = 1"})
    assert r.status_code == 503 and r.json()["error_code"] == "execution_unavailable"
    state = ok(await api.get(f"/api/coding/sessions/{sid}", headers=headers))
    assert state["problems"][0]["status"] == "active"  # nothing recorded as a verdict


async def test_expired_session_is_closed_and_handed_to_stage4(api):
    from datetime import datetime, timedelta, timezone

    from app.models.coding_round import CodingSession

    iid = await _completed_interview(api.factory)
    sid, headers = await _start(api, iid)
    async with api.factory() as s:
        row = await s.get(CodingSession, uuid.UUID(sid))
        row.deadline_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        await s.commit()
    state = ok(await api.get(f"/api/coding/sessions/{sid}", headers=headers))
    assert state["status"] == "expired" and state["summary_available"]
    r = await api.post(f"/api/coding/sessions/{sid}/problems/0/run", headers=headers, json={"language": "python", "code": "x"})
    assert r.status_code == 409


async def test_admin_api_is_disabled_without_key_and_requires_it(api, monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    assert (await api.get("/api/admin/coding/execution")).status_code == 503
    monkeypatch.setenv("ADMIN_API_KEY", "x" * 32)
    assert (await api.get("/api/admin/coding/execution")).status_code == 401
    r = await api.get("/api/admin/coding/execution", headers={"X-Admin-Key": "x" * 32})
    assert r.status_code == 200 and "providers" in r.json()["data"]
    assert (await api.get("/api/admin/coding/roles/backend_developer/blueprint",
                          headers={"X-Admin-Key": "x" * 32})).status_code == 200


async def test_languages_endpoint_reports_real_availability(api):
    langs = ok(await api.get("/api/coding/languages"))["languages"]
    ids = {l["id"] for l in langs if l["available"]}
    assert "python" in ids and "sql" in ids
    for l in langs:
        assert set(l) == {"id", "name", "monaco", "version", "available", "reason", "provider", "isolation"}


@pytest.mark.parametrize("text,rank", [
    ("O(n)", 2), ("O(n log n)", 3), ("O(1)", 0), ("O(log n) amortised per operation", 3),
    ("O(V + E)", 2), ("O((V + E) log V)", 3), ("O(m*n)", 4), ("O(n^3)", 5), ("O(2^n)", 6),
    # several input sizes and several O(...) costs: every size counts as n, the largest cost wins
    ("O(D log D + R * k) where k is the size of a tenant", 4), ("O(total payload size * log k)", 3),
    ("O(n) regex scans plus O(n log n) to order the spans", 3),
    # a cost stated per call/operation applies to each of n operations: compare with the whole-function estimate
    ("O(1) per call", 2), ("O(1) amortized per get/put operation", 2), ("O(log n) per query", 3),
    ("O(n) per query", 4),
])
def test_expected_complexity_with_several_input_sizes_is_ranked(text, rank):
    from app.domain.coding_scoring import reference_rank

    assert reference_rank(text) == rank


def test_skipped_problems_count_zero_in_the_round_but_are_not_skill_weaknesses():
    catalog = get_catalog()
    solved, skipped = [p for p in catalog.coding_problems if "backend_developer" in (p.get("roles") or [])][:2]
    problems = [
        {"position": 0, "problem_id": solved["id"], "status": "submitted", "language": "python",
         "evaluation": {"score": 100.0}, "execution": {"passed": 5, "total": 5}},
        {"position": 1, "problem_id": skipped["id"], "status": "skipped", "language": None},
    ]
    summary = cr.build_summary(session={"role_id": "backend_developer"}, problems=problems, catalog=catalog)
    assert summary["coding_score"] == 50.0  # the round still scores the skip as 0
    names = {t["name"] for t in catalog.coding_topics.values()}
    only_skipped = {catalog.coding_topics[t]["name"] for t in set(skipped["topics"]) - set(solved["topics"])}
    assert only_skipped and only_skipped <= set(summary["not_assessed_areas"]) <= names
    assert not only_skipped & set(summary["skill_performance"]) and not only_skipped & set(summary["weak_areas"])



def test_optimal_per_call_solution_gets_full_efficiency():
    """Regression: an O(n) solution to an "O(1) per call" problem used to lose 10 of 15 efficiency points."""
    from app.domain.coding_scoring import COMPLEXITY_RANK, reference_rank

    assert COMPLEXITY_RANK["O(n)"] <= reference_rank("O(1) per call")
    assert COMPLEXITY_RANK["O(n^2)"] > reference_rank("O(1) per call")  # a quadratic scan is still penalised


async def test_session_reports_stage1_status_from_the_server(api):
    """The coding page's stage tracker reads resume_used from the session (it survives refreshes)."""
    iid = await _completed_interview(api.factory)  # interview without a resume: Stage 1 was skipped
    sid, headers = await _start(api, iid)
    assert ok(await api.get(f"/api/coding/sessions/{sid}", headers=headers))["resume_used"] is False
