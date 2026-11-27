"""End-to-end interview journey against a running backend (uses the same calls as the React app).

Usage (backend must be running, e.g. ``uvicorn main:app --port 8000``)::

    python scripts/e2e_interview_smoke.py --base http://localhost:8000 --resume "../RESUME/3.Backend Developer Resume - Anitha Rajendran.pdf"

Prints each step with timings; exits non-zero if any step fails.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import httpx

ANSWERS = [
    "I would add a composite B-tree index on (user_id, created_at) so the planner can seek to the user and walk the "
    "range in order, and I'd check EXPLAIN ANALYZE to confirm an index scan instead of a sequential scan. For write-heavy "
    "tables I would weigh the extra write cost of the index.",
    "REST endpoints should be resource-oriented, use proper status codes like 201 for creation and 409 for conflicts, "
    "validate input with a schema such as Pydantic, and be idempotent for PUT and DELETE so retries are safe.",
    "Honestly I think caching always makes everything consistent because the cache is the source of truth, so you never "
    "need invalidation once data is cached.",
]


def data(resp: httpx.Response):
    resp.raise_for_status()
    body = resp.json()
    return body.get("data", body) if isinstance(body, dict) else body


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--resume", required=True)
    parser.add_argument("--role", default="Backend Developer")
    parser.add_argument("--answers", type=int, default=len(ANSWERS), help="number of answers to submit (each is a real LLM evaluation)")
    args = parser.parse_args()

    c = httpx.Client(base_url=args.base, timeout=600)
    step = lambda name, t: print(f"[{time.perf_counter() - t:6.1f}s] {name}")

    t = time.perf_counter()
    health = data(c.get("/api/health"))
    step(f"health: status={health.get('status')} ai={health.get('checks', {}).get('ai_provider')}", t)

    t = time.perf_counter()
    pdf = Path(args.resume)
    up = data(c.post("/api/interview/resume/upload", files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")}, data={"role": args.role}))
    resume_text = up.get("resume_text") or up.get("text") or up.get("clean_text") or ""
    step(f"upload: {len(resume_text)} chars extracted", t)
    if not resume_text:
        print("  upload response keys:", list(up)[:20]); return 1

    t = time.perf_counter()
    analysis = data(c.post("/api/interview/resume/analyze", json={"resume_text": resume_text, "role": args.role, "candidate_name": "E2E"}))
    step(f"analyze: source={analysis.get('analysis_source')} score={analysis.get('role_match_score')} "
         f"ai_summary={'yes' if (analysis.get('ai_analysis') or {}).get('summary') else 'no'}", t)

    t = time.perf_counter()
    start = data(c.post("/api/interview/start", json={
        "candidate_name": "E2E", "role": args.role, "topic": "Backend Development", "difficulty": "Medium",
        "resume_text": resume_text,
    }))
    interview_id = start.get("interview_id") or start.get("id")
    question = start.get("question") or start.get("first_question")
    step(f"start: id={interview_id}", t)
    print(f"  Q1: {question}")

    for i, answer in enumerate(ANSWERS[: args.answers], 1):
        t = time.perf_counter()
        res = data(c.post("/api/interview/answer", json={"interview_id": interview_id, "answer": answer}))
        tech = res.get("technical_evaluation") or {}
        state = res.get("assessment_state") or {}
        step(f"answer {i}: score={res.get('score')} source={tech.get('evaluation_source')} "
             f"misconceptions={tech.get('misconceptions')} strategy={state.get('next_strategy')} difficulty={res.get('difficulty')}", t)
        if res.get("next_question"):
            print(f"  Q{i + 1}: {res['next_question']}")

    t = time.perf_counter()
    end = data(c.post(f"/api/interview/{interview_id}/end"))
    fa = end.get("final_assessment") or end
    step(f"end: overall={fa.get('overall_assessment')} answered={fa.get('questions_answered')} "
         f"sources={fa.get('evaluation_sources')} misconceptions={fa.get('misconceptions_detected')} "
         f"difficulty={fa.get('difficulty_progression')}", t)

    # Stage 3: coding test, submitting the dataset's reference solution
    t = time.perf_counter()
    problem = data(c.post(f"/api/interview/{interview_id}/coding/problem", json={}))["problem"]
    step(f"coding problem: {problem['id']} ({problem['difficulty']}), {problem.get('hidden_test_count')} hidden tests", t)
    import json as _json
    dataset = _json.loads((Path(__file__).resolve().parent.parent / "data" / "coding" / "coding_problems.json").read_text(encoding="utf-8"))
    ref = next(p for p in dataset["problems"] if p["id"] == problem["id"])["reference_solution"]
    source = (Path(__file__).resolve().parent.parent / "data" / "coding" / ref).read_text(encoding="utf-8")
    t = time.perf_counter()
    sub = data(c.post(f"/api/interview/{interview_id}/coding/submit", json={"problem_id": problem["id"], "source_code": source}))
    r = sub["result"]
    step(f"coding submit: {r['passed']}/{r['total']} passed, score={r['coding_score']}, exec={r.get('execution_time_ms')} ms, sandbox={r.get('sandbox')}", t)

    # Stage 4: final report from stored results
    t = time.perf_counter()
    fa = data(c.get(f"/api/interview/{interview_id}/assessment"))["final_assessment"]
    stages = {k: v["score"] for k, v in fa["stage_scores"]["stages"].items()}
    step(f"final report: overall={fa['stage_scores']['overall_score']} stages={stages} "
         f"plan_focus={len(fa['training_plan']['focus_areas'])} weeks={len(fa['training_plan']['schedule'])}", t)

    t = time.perf_counter()
    hist = data(c.get(f"/api/interview/{interview_id}/history"))
    step(f"history: {len(hist.get('messages', []))} messages, status={hist.get('status')}", t)
    return 0


if __name__ == "__main__":
    sys.exit(main())
