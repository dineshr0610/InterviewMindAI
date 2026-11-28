"""Link canonical V3 questions to expected answers/rubrics already present in the V1/V2 banks.

Writes ``data/sources/questions/reference_answers.jsonl`` (a sidecar; the canonical
file is not modified). Matching is exact on normalised question text only, so no
answer is attached to a different question. Each record keeps the source file and
its original provenance. Most matched answers come from an earlier LLM-generated
bank and are NOT expert-verified; the evaluator treats them as hints.

    python scripts/build_reference_answers.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
LEGACY = Path(__file__).resolve().parents[2] / "archive" / "legacy_datasets"  # V1/V2 banks (archived sources)
SOURCES = [
    "interview_question_bank_v2.jsonl",              # mostly public-repo derived
    "curated_question_bank_v1.jsonl",
    "interview_question_bank_v2_generated.jsonl",    # LLM-generated
]
OUT = DATA / "sources" / "questions" / "reference_answers.jsonl"


def norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split())


def main() -> None:
    refs = {}
    for name in SOURCES:
        for line in (LEGACY / name).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            key = norm(rec.get("question"))
            answer = (rec.get("expected_answer") or "").strip()
            if key and len(answer) >= 40 and key not in refs:
                refs[key] = (name, rec)
    out = []
    for line in (DATA / "sources" / "questions" / "canonical_questions.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        q = json.loads(line)
        hit = refs.get(norm(q["question"]))
        if not hit:
            continue
        name, rec = hit
        out.append({
            "id": q["id"],
            "question": q["question"],
            "expected_answer": rec["expected_answer"].strip()[:1500],
            "evaluation_rubric": rec.get("evaluation_rubric"),
            "source_file": name,
            "source_provenance": rec.get("provenance") or rec.get("source") or rec.get("source_url") or "unknown",
            "match": "exact_normalized_question_text",
            "verified": False,
        })
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    print(f"Linked {len(out)} reference answers -> {OUT}")


if __name__ == "__main__":
    main()
