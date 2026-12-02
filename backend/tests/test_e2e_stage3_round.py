"""End to end through the real routes: Stage 1 -> Stage 2 -> Stage 3 coding round -> Stage 4 report.

Only the LLM is faked (deterministic structured evaluations, as in test_e2e_four_stages). The database
(temporary SQLite), adaptive interview, coding selection, sandboxed execution, judging, scoring and the
final report all run for real.
"""

from __future__ import annotations

from app.data import coding_dataset as cd
from app.data.catalog import get_catalog
from tests.test_e2e_four_stages import BACKEND_CASE, client, data, make_pdf  # noqa: F401  (fixture re-export)

SOLUTIONS = {p.id: p.solutions for p in cd.load_dataset().problems}


async def test_stage1_to_stage4_with_coding_round(client):  # noqa: F811
    # Stage 1
    up = data(await client.post("/api/interview/resume/upload",
                                files={"file": ("cv.pdf", make_pdf(BACKEND_CASE["text"].splitlines()), "application/pdf")}))
    data(await client.post("/api/interview/resume/analyze",
                           json={"resume_text": up["resume_text"], "role": "Backend Developer", "candidate_name": "E2E"}))
    # Stage 2
    start = data(await client.post("/api/interview/start", json={
        "candidate_name": "E2E", "role": "Backend Developer", "topic": "Backend Development", "difficulty": "Medium",
        "resume_text": up["resume_text"]}))
    iid = start["interview_id"]
    for answer in ["I would add a composite B-tree index and check the plan with EXPLAIN ANALYZE; indexes cost writes.",
                   "A B-tree index hashes keys so lookups are constant time for range queries.",
                   "Use idempotent PUT and DELETE, validate input, return 409 on conflicts and 422 on bad payloads."]:
        data(await client.post("/api/interview/answer", json={"interview_id": iid, "answer": answer}))
    stage2 = data(await client.post(f"/api/interview/{iid}/end"))
    assert stage2["status"] == "completed"

    # Stage 3: context from Stages 1 and 2 drives the round
    started = data(await client.post("/api/coding/sessions", json={"interview_id": iid}))
    sid = started["session"]["session_id"]
    headers = {"X-Coding-Session-Token": started["session_token"]}
    assert started["session"]["role_id"] == "backend_developer" and started["session"]["level_reason"]
    # Stage 1 status comes from the server (the coding page's stage tracker must not depend on client memory)
    view = data(await client.get(f"/api/coding/sessions/{sid}", headers=headers))
    assert view["resume_used"] is True
    weights = get_catalog().role_coding_topics["backend_developer"]
    position = 0
    while position is not None:
        view = data(await client.get(f"/api/coding/sessions/{sid}/problems/{position}", headers=headers))
        problem = get_catalog().coding_problem(view["problem_id"])
        assert set(problem["topics"]) & set(weights), "selected problem unrelated to the role"
        lang = {"sql": "sql", "mongo": "mongodb"}.get(view["kind"]) or (
            "python" if "python" in SOLUTIONS[problem["id"]] else sorted(SOLUTIONS[problem["id"]])[0])
        code = SOLUTIONS[problem["id"]][lang]
        run = data(await client.post(f"/api/coding/sessions/{sid}/problems/{position}/run", headers=headers,
                                     json={"language": lang, "code": code}))
        assert run["execution"]["visible_passed"] == run["execution"]["visible_total"]
        sub = data(await client.post(f"/api/coding/sessions/{sid}/problems/{position}/submit", headers=headers,
                                     json={"language": lang, "code": code}))
        assert sub["execution"]["passed"] == sub["execution"]["total"]  # hidden tests executed and passed
        assert sub["evaluation"]["correctness_score"] == 70
        position = None if sub["next"]["completed"] else sub["next"]["position"]

    results = data(await client.get(f"/api/coding/sessions/{sid}/results", headers=headers))["summary"]
    assert results["problems_fully_solved"] == results["problems_completed"] >= 1
    assert results["test_success_rate"] == 1.0 and results["skill_performance"]

    # Stage 4 consumed the coding evidence
    report = data(await client.get(f"/api/interview/{iid}/assessment"))["final_assessment"]
    assert report["stage_scores"]["stages"]["coding"]["measured"]
    assert report["coding_performance"] is not None
    assert report["strengths"]["coding"], "fully solved problems should appear as coding strengths"
    history = data(await client.get(f"/api/interview/{iid}/history"))
    assert history["coding_result"]["coding_round"]["session_id"] == sid
