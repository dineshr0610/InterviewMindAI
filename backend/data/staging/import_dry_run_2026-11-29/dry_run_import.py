"""Dry-run import of staged interview questions (NO database, NO canonical file is written).

Copies backend/data/sources to a temporary folder, appends the staged question candidates to the copy's
questions/canonical_questions.jsonl exactly as an import would have to (one row per role), runs the real
import pipeline validator (app.data.bundle.build_bundle) on the copy, and compares it with the unchanged baseline.

Run from backend/:  python data/staging/import_dry_run_2026-11-29/dry_run_import.py
Writes dry_run_report.json next to this script.
"""

from __future__ import annotations

import collections
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[2]
sys.path.insert(0, str(BACKEND))

from app.data.bundle import LLM_GENERATED_PROVENANCE, SOURCES, build_bundle  # noqa: E402

PHASE1 = BACKEND / "data/staging/dataset_expansion_2026-11-29/merged/candidate_questions.jsonl"
PHASE3 = BACKEND / "data/staging/dataset_collection_phase3/qa_accepted.jsonl"


def load(path: Path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def phase1_rows():
    for r in load(PHASE1):
        yield {"id": r["id"], "role": r["role"], "difficulty": r["difficulty"], "intent": r["intent"],
               "topic": r["topic"], "question": r["question"], "provenance": r["provenance"],
               "license": r.get("license"), "_set": "phase1_" + r["staging_source"]}


def phase3_rows():
    for r in load(PHASE3):
        if r.get("record_type") not in ("technical_question", "behavioral_question"):
            continue
        for role in r.get("job_roles") or []:
            yield {"id": f"{r['record_id']}-{role}", "role": role, "difficulty": r.get("difficulty"),
                   "intent": "behavioral" if r["record_type"] == "behavioral_question" else "concept",
                   "topic": r.get("topic") or "General", "question": r["content"],
                   "provenance": f"external:{r['source_url']}", "license": r.get("license"),
                   "_set": "phase3_" + r["source_name"]}


def main() -> None:
    baseline = build_bundle(SOURCES)
    base_q = {q["id"] for q in baseline.tables["technical_questions"]}
    candidates = list(phase1_rows()) + list(phase3_rows())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "sources"
        shutil.copytree(SOURCES, root)
        with open(root / "questions/canonical_questions.jsonl", "a", encoding="utf-8") as fh:
            for c in candidates:
                fh.write(json.dumps({k: v for k, v in c.items() if k != "_set"}, ensure_ascii=False) + "\n")
        merged = build_bundle(root)

    set_of = {c["id"]: c["_set"] for c in candidates}
    accepted = collections.Counter(set_of[q["id"]] for q in merged.tables["technical_questions"] if q["id"] in set_of)
    rejected = collections.defaultdict(collections.Counter)
    for item in merged.review:
        rid = item.get("record_key")
        if rid in set_of:
            rejected[set_of[rid]][item.get("reason", "?").split(":")[0]] += 1
    ai_labelled = sum(1 for q in merged.tables["technical_questions"]
                      if q["id"] in set_of and q.get("verification_status") == "ai_generated_draft")
    report = {
        "baseline_active_questions": len(base_q),
        "baseline_unchanged_in_merge": base_q <= {q["id"] for q in merged.tables["technical_questions"]},
        "candidate_rows_offered": len(candidates),
        "candidate_rows_by_set": dict(collections.Counter(c["_set"] for c in candidates)),
        "would_be_active_by_set": dict(accepted),
        "would_be_active_total": sum(accepted.values()),
        "rejected_by_set_and_reason": {k: dict(v) for k, v in rejected.items()},
        "merged_active_questions": len(merged.tables["technical_questions"]),
        "ai_generated_candidates_labelled_ai_draft": ai_labelled,
        "llm_generated_provenance_set": sorted(LLM_GENERATED_PROVENANCE),
        "merged_review_queue": len(merged.review),
        "coverage_per_role_after": merged.report.get("coverage") or merged.report.get("per_role"),
    }
    (HERE / "dry_run_report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "coverage_per_role_after"}, indent=1, default=str))


if __name__ == "__main__":
    main()
