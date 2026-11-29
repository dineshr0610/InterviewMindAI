"""Isolate records with unresolved licence / privacy / product decisions (2026-11-29). Reads the QA outputs; does
not modify them. Writes:

    blockers/import_candidates.jsonl   QA-accepted records with no open blocker (still pending_review: a human
                                        reviewer must approve them; automated QA is never human review)
    blockers/isolated_records.jsonl    every held record, with "hold_reason" and "decision_needed"
    blockers/blocker_summary.json      counts per source and reason

Difficulty for the LLM/RAG hubs is NOT set. A heuristic proposal is written to "difficulty_inferred" together with
"difficulty_inference_method"; "difficulty" stays "unknown" (source-provided value) until a reviewer accepts it.

Run: python -I resolve_blockers.py   (from this folder)
"""

from __future__ import annotations

import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "blockers"

REAL_EMAIL = re.compile(r"[\w.+-]+@(?!(?:example|test|domain|email|mail|company|acme)\.)[\w-]+\.[a-z]{2,}\b", re.I)
UPSTREAM_CODE = re.compile(r"(?://|#|\*)\s*(?:openjdk|hotspot|jdk\s*source|postgresql\s+source)|\bGPL\b|"
                           r"Copyright \(c\)|classpath exception", re.I)
DIFF_METHOD = ("heuristic-v1: easy = definition questions ('what is', 'define', 'what does X stand for'); "
               "hard = design/trade-off/failure/optimisation/scaling questions; otherwise medium. Proposal only; "
               "needs reviewer confirmation before it may replace the source value 'unknown'.")
HARD = re.compile(r"\b(design|architect|trade-?offs?|scal(?:e|ing)|optimi[sz]|failure|debug|production|"
                  r"compare|evaluate|why does|how would you)\b", re.I)
EASY = re.compile(r"^\s*(what is|what are|define|what does .{1,20} stand for|name)\b", re.I)


def load(name: str):
    return [json.loads(l) for l in (HERE / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def hold(rec, reason, decision):
    return {**rec, "hold_reason": reason, "decision_needed": decision}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    accepted = load("qa_accepted.jsonl")
    keep, held = [], []
    for r in accepted:
        src, answer = r.get("source_name"), r.get("reference_answer") or ""
        flags = set(r.get("qa_flags") or [])
        if r.get("record_type") in ("skill_extraction", "ontology_entry"):
            held.append(hold(r, "benchmark_or_taxonomy_only", "Use for Stage 1 evaluation / alias enrichment; no "
                                                              "question-bank import path."))
        elif src == "digiklausur_asag":
            held.append(hold(r, "benchmark_only_privacy_and_mpl", "Student consent, pseudonymous IDs and MPL-2.0 "
                                                                  "file-level copyleft to be reviewed."))
        elif src == "java_interview_qa" and ("code_comment_cites_upstream_source" in flags or UPSTREAM_CODE.search(answer)):
            held.append(hold(r, "possible_gpl_or_upstream_code", "Check whether quoted OpenJDK/HotSpot/PostgreSQL "
                                                                 "code is GPL-licensed; rewrite or exclude."))
        elif REAL_EMAIL.search(answer) or REAL_EMAIL.search(r.get("content") or ""):
            held.append(hold(r, "email_address_in_text", "Confirm the address is not personal data; redact or exclude."))
        elif src == "thirty_seconds_of_interviews" and re.search(r"w3c", json.dumps(r, ensure_ascii=False), re.I):
            held.append(hold(r, "third_party_w3c_content", "W3C document licence differs from MIT; rewrite or exclude."))
        elif src == "amazon_leadership_principles":
            held.append(hold(r, "behavioral_category_needs_schema", "Product decision: behavioral bank (role '*') "
                                                                    "needs schema support; do not fan out to roles."))
        elif src in ("llm_interview_hub", "rag_interview_hub"):
            q = r.get("content") or ""
            guess = "hard" if HARD.search(q) else "easy" if EASY.search(q) else "medium"
            held.append(hold({**r, "difficulty_inferred": guess, "difficulty_inference_method": DIFF_METHOD},
                             "difficulty_not_source_provided", "Approve or replace the inferred difficulty."))
        else:
            keep.append(r)

    for name, rows in (("import_candidates.jsonl", keep), ("isolated_records.jsonl", held)):
        with open(OUT / name, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = {
        "qa_accepted_input": len(accepted),
        "import_candidates": len(keep),
        "isolated": len(held),
        "candidates_by_source": dict(collections.Counter(r["source_name"] for r in keep)),
        "isolated_by_source_and_reason": {f"{r['source_name']}|{r['hold_reason']}": n for r, n in
                                          collections.Counter((r["source_name"], r["hold_reason"]) for r in held).items()}
        if False else dict(collections.Counter(f"{r['source_name']}|{r['hold_reason']}" for r in held)),
        "review_status_all_pending": all(r.get("review_status") == "pending_review" for r in keep + held),
        "note": "Import candidates still need human review; automated QA is not human review.",
    }
    (OUT / "blocker_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
