"""InterviewMind AI evaluation benchmark (separate from unit tests; writes benchmarks/results/<date>.json + .md).

What it measures, and on what data (provenance is reported with every number; nothing here is real-world data):

  resume_extraction   skill recall / precision and role separation on the 20 synthetic, author-labelled resumes
                      (tests/fixtures/resume_cases.py) via scripts/evaluate_resume_analysis.py.
  answer_evaluation   agreement of the AI evaluator with expected labels:
                        * canonical evaluation cases (10, author-labelled, NOT expert-validated)
                        * staged AI-generated cases (18, pending review; labelled by their generator, i.e. circular)
                        * optional: DigiKlausur human-graded ML answers (--human N), if Phase 3 normalised them
  insights_grounding  N real resume-insights generations: latency, output tokens, items removed by the validator per rule
                      (a proxy for unsupported-claim rate; the validator cannot catch every subtle overstatement).
  question_fallback   bank fallback question per role: latency and whether the question belongs to the role.

Usage (from backend/):  python benchmarks/run_benchmark.py [--answers N] [--human N] [--insights N]
Real Ollama is required for answer_evaluation and insights_grounding (slow: ~20-60 s per answer, ~90 s per insight).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import statistics
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

LABEL_RANGES = {"excellent": (7, 10), "good": (6, 10), "partial": (3, 6), "weak": (0, 4), "misconception": (0, 3),
                "incorrect": (0, 3)}


def load_jsonl(path: Path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def resume_extraction():
    sys.path.insert(0, str(BACKEND / "scripts"))
    from evaluate_resume_analysis import evaluate

    started = time.perf_counter()
    summary, _ = evaluate()
    return {"data": "20 synthetic author-labelled resumes x 10 roles (tests/fixtures/resume_cases.py)",
            "seconds": round(time.perf_counter() - started, 1), **summary}


def answer_evaluation(limit: int, human_limit: int):
    from ai_engine.services.evaluation_service import EvaluationService

    svc = EvaluationService()
    sets = [
        ("canonical_author_labelled", load_jsonl(BACKEND / "data/sources/evaluation/answer_evaluation_cases.jsonl")),
        ("staged_ai_generated", load_jsonl(BACKEND / "data/staging/dataset_expansion_2026-11-29/answer_evaluation_cases.jsonl")),
    ]
    out = {}
    for name, cases in sets:
        rows = []
        for c in cases[:limit]:
            t = time.perf_counter()
            try:
                r = svc.evaluate(c["question"], c["answer"], topic=c.get("role"), difficulty="Medium")
                score, fallback = r.get("score"), bool(r.get("fallback") or r.get("source") == "heuristic")
            except Exception as exc:  # recorded as a failure, never hidden
                score, fallback = None, True
                r = {"error": type(exc).__name__}
            lo, hi = c.get("expected_score_range") or LABEL_RANGES.get(c.get("label"), (0, 10))
            rows.append({"id": c["id"], "label": c.get("label"), "expected": [lo, hi], "score": score,
                         "agrees": score is not None and lo <= score <= hi, "fallback": fallback,
                         "seconds": round(time.perf_counter() - t, 1)})
        out[name] = _summ(rows)
    if human_limit:
        human = [r for r in load_jsonl(BACKEND / "data/staging/dataset_collection_phase3/normalized/digiklausur_asag.jsonl")
                 if r.get("record_type") == "candidate_response"][:human_limit]
        rows = []
        for c in human:
            q = c.get("question") or c.get("content")
            ans, hs, scale = c.get("student_answer") or c.get("answer"), c.get("human_score"), c.get("score_scale") or 2
            if not (q and ans) or hs is None:
                continue
            t = time.perf_counter()
            try:
                score = svc.evaluate(q, ans, topic="Machine Learning", difficulty="Medium").get("score")
            except Exception:
                score = None
            rows.append({"human_norm": float(hs) / float(scale or 1), "ai_norm": None if score is None else score / 10,
                         "seconds": round(time.perf_counter() - t, 1)})
        ok = [r for r in rows if r["ai_norm"] is not None]
        out["digiklausur_human_graded"] = {
            "n": len(rows), "failed": len(rows) - len(ok),
            "mean_abs_error_0_1": round(statistics.mean(abs(r["ai_norm"] - r["human_norm"]) for r in ok), 3) if ok else None,
            "within_0_25": sum(abs(r["ai_norm"] - r["human_norm"]) <= 0.25 for r in ok),
            "median_seconds": statistics.median(r["seconds"] for r in rows) if rows else None,
            "data": "DigiKlausur graduate ML answers, human scores (MPL-2.0); domain is ML coursework, not interviews"}
    return out


def _summ(rows):
    ok = [r for r in rows if r["score"] is not None]
    return {"n": len(rows), "agreement": f"{sum(r['agrees'] for r in rows)}/{len(rows)}",
            "fallback_or_failed": sum(r["fallback"] for r in rows),
            "median_seconds": statistics.median(r["seconds"] for r in rows) if rows else None,
            "by_label": {l: f"{sum(r['agrees'] for r in rows if r['label'] == l)}/{sum(1 for r in rows if r['label'] == l)}"
                         for l in sorted({r['label'] for r in rows})},
            "scores": [(r["id"], r["label"], r["score"]) for r in ok]}


def insights_grounding(n: int):
    from app.resume_processing.ai_insights import get_insights_service
    from app.resume_processing.service import get_resume_processing_service

    sys.path.insert(0, str(BACKEND / "tests" / "fixtures"))
    from resume_cases import CASES

    os.environ["RESUME_AI_MODE"] = "sync"
    picks = [c for c in CASES if c["id"] in ("strong_backend", "data_analyst", "strong_frontend", "ml_engineer")][:n]
    rows = []
    for c in picks:
        get_insights_service().clear()
        t = time.perf_counter()
        out = get_resume_processing_service().process(resume_data=c["text"], role=c.get("role") or "Backend Developer")
        g = (out.ai_insights or {}).get("grounding") or {}
        rows.append({"case": c["id"], "status": out.ai_analysis_status, "model": out.ai_model,
                     "seconds": round(time.perf_counter() - t, 1), "dropped": g.get("dropped_items"),
                     "reasons": g.get("reasons")})
    return {"data": "synthetic resumes from tests/fixtures (fictional)", "runs": rows}


def question_fallback():
    from ai_engine.services.question_bank_service import bank_fallback_question, normalize_role
    from app.data.catalog import get_catalog

    rows = []
    for role_id, role in get_catalog().roles.items():
        t = time.perf_counter()
        q = bank_fallback_question(role.get("name") or role_id, None, "medium", [])
        rows.append({"role": role_id, "found": bool(q),
                     "role_matches": bool(q) and normalize_role(q.get("role")) == normalize_role(role_id),
                     "ms": round((time.perf_counter() - t) * 1000, 1)})
    return {"roles": len(rows), "found": sum(r["found"] for r in rows),
            "role_matches": sum(r["role_matches"] for r in rows), "max_ms": max(r["ms"] for r in rows), "rows": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", type=int, default=0, help="AI-evaluate up to N cases per labelled set (real Ollama)")
    ap.add_argument("--human", type=int, default=0, help="AI-evaluate N DigiKlausur human-graded answers (real Ollama)")
    ap.add_argument("--insights", type=int, default=0, help="run N real resume-insights generations (real Ollama)")
    args = ap.parse_args()

    from app.data.catalog import use_source_bundle_for_tools

    use_source_bundle_for_tools()
    os.environ.setdefault("RESUME_AI_MODE", "off")
    result = {"date": dt.date.today().isoformat(), "resume_extraction": resume_extraction(),
              "question_fallback": question_fallback()}
    if args.answers or args.human:
        result["answer_evaluation"] = answer_evaluation(args.answers, args.human)
    if args.insights:
        result["insights_grounding"] = insights_grounding(args.insights)
    out_dir = BACKEND / "benchmarks" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"benchmark_{result['date']}.json"
    path.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "question_fallback"} | {
        "question_fallback": {k: v for k, v in result["question_fallback"].items() if k != "rows"}}, indent=1, default=str))
    print("wrote", path)


if __name__ == "__main__":
    main()
