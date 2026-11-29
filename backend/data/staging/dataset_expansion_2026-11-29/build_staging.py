"""Normalise, validate and stage new dataset records. STAGING ONLY: canonical sources and the database are untouched.

Inputs
    downloads/adithegod/askedbefore_cs_interview_questions.csv   CC-BY-4.0 (HF adithegod/asked_before_cs_interview_questions)
    downloads/grigorev/theory.md, technical.md                   CC-BY-4.0 (GitHub alexeygrigorev/data-science-interviews)
    *.jsonl written by generate_gap_records.py                    AI-generated, pending review
    backend/data/sources/questions/canonical_questions.jsonl      existing bank (read only, for de-duplication)

Outputs (this folder, under merged/)
    candidate_questions.jsonl, candidate_reference_answers.jsonl, candidate_evaluation_cases.jsonl,
    candidate_job_descriptions.jsonl, rejected_records.jsonl, merge_report.json

Run with ``python -I build_staging.py`` from this folder. Every candidate keeps source URL, licence, attribution and
verification_status. Nothing here is "verified": imported questions are third-party text needing review, and
AI-generated records are labelled as such.
"""

from __future__ import annotations

import collections
import csv
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[2]
OUT = HERE / "merged"
ROLES = {"ai_engineer", "backend_developer", "data_analyst", "database_developer", "devops_cloud_engineer",
         "frontend_developer", "full_stack_developer", "java_developer", "machine_learning_engineer",
         "python_developer"}
DEV = ["backend_developer", "full_stack_developer", "java_developer", "python_developer"]

ADITHEGOD = {
    "url": "https://huggingface.co/datasets/adithegod/asked_before_cs_interview_questions",
    "license": "CC-BY-4.0", "author": "adithegod (Hugging Face)",
    "attribution": "AskedBefore CS interview questions by adithegod, CC BY 4.0",
    "collection": "Maintainer-reviewed; dataset card says drafting was AI-assisted. Questions only, no answers.",
}
GRIGOREV = {
    "url": "https://github.com/alexeygrigorev/data-science-interviews",
    "license": "CC-BY-4.0", "author": "Alexey Grigorev and contributors",
    "attribution": "data-science-interviews by Alexey Grigorev and contributors, CC BY 4.0",
    "collection": "Community-written answers via pull requests (README warns to double-check them).",
}
# Subject -> roles. Aptitude, verbal and guesstimate subjects are out of scope for technical roles (rejected).
SUBJECT_ROLES = {
    "DSA": DEV + ["ai_engineer", "machine_learning_engineer"],
    "Operating Systems": ["backend_developer", "devops_cloud_engineer", "java_developer", "python_developer"],
    "DBMS & SQL": ["database_developer", "backend_developer", "data_analyst", "full_stack_developer"],
    "Computer Networks": ["backend_developer", "devops_cloud_engineer", "full_stack_developer"],
    "OOP": ["java_developer", "python_developer", "backend_developer"],
    "System Design": ["backend_developer", "full_stack_developer", "devops_cloud_engineer"],
    "Machine Learning": ["machine_learning_engineer", "ai_engineer"],
    "Statistics & Analytics": ["data_analyst", "machine_learning_engineer"],
    "Behavioral / HR": ["*"],
    "Cloud & Security": ["devops_cloud_engineer"],
    "Programming Fundamentals": DEV,
}
OUT_OF_SCOPE = {"Quantitative Aptitude", "Logical Reasoning", "Verbal Ability", "Guesstimates & Case Studies"}
SUBJECT_INTENT = {"Behavioral / HR": "behavioral", "System Design": "architecture"}


def norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split())


def words(text: str) -> set:
    return set(norm(text).split())


def hid(prefix: str, text: str) -> str:
    return f"{prefix}-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"


class Deduper:
    """Exact (normalised) and near duplicates (word Jaccard >= 0.8, same as the canonical pipeline) per role."""

    def __init__(self) -> None:
        self.exact: dict = collections.defaultdict(set)
        self.bags: dict = collections.defaultdict(list)

    def add(self, role: str, q: str) -> None:
        self.exact[role].add(norm(q))
        self.bags[role].append(words(q))

    def check(self, role: str, q: str):
        n, w = norm(q), words(q)
        pools = [role, "*"] if role != "*" else list(self.exact)
        for r in pools:
            if n in self.exact[r]:
                return "exact_duplicate"
        for r in pools:
            for other in self.bags[r]:
                if w and other and len(w & other) / len(w | other) >= 0.8:
                    return "near_duplicate"
        return None


def load_jsonl(path: Path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def validate_question(rec: dict):
    if not rec.get("question") or len(rec["question"].strip()) < 12:
        return "missing_or_too_short_question"
    if rec.get("role") != "*" and rec.get("role") not in ROLES:
        return "unknown_role"
    if rec.get("difficulty") not in ("easy", "medium", "hard"):
        return "bad_difficulty"
    return None


def adithegod_records():
    rows = list(csv.DictReader(open(HERE / "downloads/adithegod/askedbefore_cs_interview_questions.csv", encoding="utf-8")))
    out, rejected = [], []
    for r in rows:
        subject = r.get("subject", "")
        base = {"source_record_id": r.get("id"), "subject": subject, "source": ADITHEGOD}
        if subject in OUT_OF_SCOPE:
            rejected.append({**base, "question": r.get("question"), "reason": "out_of_scope_subject"})
            continue
        for role in SUBJECT_ROLES.get(subject, []):
            out.append({"id": hid("ab", f"{role}|{r['id']}"), "role": role, "difficulty": (r.get("difficulty") or "").lower(),
                        "intent": SUBJECT_INTENT.get(subject, "fundamentals"), "topic": subject, "question": r["question"].strip(),
                        "provenance": f"external:{ADITHEGOD['url']}", "license": ADITHEGOD["license"],
                        "attribution": ADITHEGOD["attribution"], "source_record_id": r.get("id"),
                        "verification_status": "pending_review", "generated": False, "ai_assisted_at_source": True})
    return out, rejected


DIFF_EMOJI = {"👶": "easy", "⭐": "medium", "🚀": "hard"}


def grigorev_records():
    qs, answers, rejected = [], [], []
    for fname in ("theory.md", "technical.md"):
        text = (HERE / "downloads/grigorev" / fname).read_text(encoding="utf-8")
        blocks = re.split(r"^\*\*(.+?)\*\*\s*$", text, flags=re.M)
        for i in range(1, len(blocks) - 1, 2):
            title, body = blocks[i].strip(), blocks[i + 1]
            body = re.split(r"^#{1,6} |^<br/?>", body, flags=re.M)[0].strip()
            difficulty = next((d for e, d in DIFF_EMOJI.items() if e in title), "medium")
            question = re.sub(r"[👶⭐🚀‍]+", "", title).strip()
            if not question.endswith("?") and len(question) < 15:
                continue
            base = {"question": question, "source": GRIGOREV, "file": fname}
            if not body or "Answer here" in body or len(body) < 40:
                rejected.append({**base, "reason": "no_community_answer"})
                continue
            if "```" in body and fname == "technical.md":
                rejected.append({**base, "reason": "code_exercise_needs_manual_review"})
                continue
            roles = ["data_analyst"] if "SQL" in body[:200] or fname == "technical.md" else \
                ["machine_learning_engineer", "ai_engineer", "data_analyst"]
            for role in roles:
                qid = hid("dsi", f"{role}|{question}")
                rec = {"id": qid, "role": role, "difficulty": difficulty, "intent": "concept",
                       "topic": "Machine Learning" if role != "data_analyst" else "Data Science",
                       "question": question, "provenance": f"external:{GRIGOREV['url']}", "license": GRIGOREV["license"],
                       "attribution": GRIGOREV["attribution"], "verification_status": "pending_review", "generated": False}
                qs.append(rec)
                answers.append({"id": hid("ans", qid), "question_id": qid, "question": question,
                                "expected_answer": re.sub(r"\s+", " ", body)[:1500], "evaluation_rubric": None,
                                "source_provenance": f"external:{GRIGOREV['url']}", "license": GRIGOREV["license"],
                                "attribution": GRIGOREV["attribution"], "answer_origin": "community_written",
                                "verified": False, "verification_status": "pending_review"})
    return qs, answers, rejected


def main() -> None:
    OUT.mkdir(exist_ok=True)
    existing = load_jsonl(BACKEND / "data/sources/questions/canonical_questions.jsonl")
    dedup = Deduper()
    for q in existing:
        dedup.add(q.get("role") or "*", q.get("question") or "")

    ab, ab_rej = adithegod_records()
    gq, ga, g_rej = grigorev_records()
    gen_q = load_jsonl(HERE / "behavioral_questions.jsonl") + load_jsonl(HERE / "fundamentals_questions.jsonl")
    sources = [("ai_generated", gen_q), ("adithegod", ab), ("grigorev", gq)]

    accepted, rejected = [], [dict(r, stage="normalise") for r in ab_rej + g_rej]
    for label, recs in sources:
        for rec in recs:
            why = validate_question(rec) or dedup.check(rec["role"], rec["question"])
            if why:
                rejected.append({"source": label, "id": rec["id"], "role": rec["role"], "question": rec["question"],
                                 "reason": why, "stage": "validate"})
                continue
            dedup.add(rec["role"], rec["question"])
            accepted.append(dict(rec, staging_source=label))
    accepted_ids = {r["id"] for r in accepted}
    answers = [a for a in ga + load_jsonl(HERE / "fundamentals_reference_answers.jsonl") if a["question_id"] in accepted_ids]

    def dump(name, rows):
        with open(OUT / name, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    dump("candidate_questions.jsonl", accepted)
    dump("candidate_reference_answers.jsonl", answers)
    dump("candidate_evaluation_cases.jsonl", load_jsonl(HERE / "answer_evaluation_cases.jsonl"))
    dump("candidate_job_descriptions.jsonl", load_jsonl(HERE / "job_descriptions.jsonl"))
    dump("rejected_records.jsonl", rejected)

    per_role = collections.Counter(r["role"] for r in accepted)
    report = {
        "existing_canonical_questions": len(existing),
        "candidates_by_source": dict(collections.Counter(r["staging_source"] for r in accepted)),
        "ai_generated_candidates": sum(1 for r in accepted if r.get("generated")),
        "candidate_reference_answers": dict(collections.Counter(
            "ai_generated" if a.get("generated") else a.get("answer_origin", "external") for a in answers)),
        "candidate_evaluation_cases": len(load_jsonl(HERE / "answer_evaluation_cases.jsonl")),
        "candidate_job_descriptions": len(load_jsonl(HERE / "job_descriptions.jsonl")),
        "rejected_by_reason": dict(collections.Counter(r["reason"] for r in rejected)),
        "rejected_total": len(rejected),
        "candidates_per_role": dict(sorted(per_role.items())),
        "candidates_by_intent": dict(collections.Counter(r["intent"] for r in accepted)),
        "candidates_by_difficulty": dict(collections.Counter(r["difficulty"] for r in accepted)),
        "verification": "all candidates pending_review; nothing written to data/sources or the database",
    }
    (OUT / "merge_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
