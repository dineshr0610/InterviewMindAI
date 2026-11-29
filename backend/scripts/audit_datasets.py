"""Read-only audit of every dataset in the repository. Writes data/dataset_audit.json.

    python scripts/audit_datasets.py

Reports per dataset: record count, fields, id uniqueness, exact-duplicate text,
role-mapping validity against the role catalogue, provenance/licence fields and
whether the running application reads it.
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from app.data.catalog import use_source_bundle_for_tools  # noqa: E402
from app.domain.roles import list_roles  # noqa: E402

use_source_bundle_for_tools()  # offline tool: role catalogue from data/sources (labelled source_bundle)

CATALOGUE_IDS = {r["id"] for r in list_roles()}
CATALOGUE_NAMES = {r["name"].lower() for r in list_roles()} | {n.lower() for r in list_roles() for n in r.get("aliases", [])}


def norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split())


def load_jsonl(path: Path):
    rows, bad = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            bad += 1
    return rows, bad


def audit_records(name, path, rows, bad=0, text_key="question", role_keys=("role", "primary_role", "role_id"), used_by=None):
    fields = collections.Counter(k for r in rows for k in r)
    ids = collections.Counter(str(r.get("id")) for r in rows if r.get("id") is not None)
    texts = collections.Counter(norm(str(r.get(text_key) or "")) for r in rows if r.get(text_key))
    roles = collections.Counter()
    for r in rows:
        for key in role_keys:
            if r.get(key):
                roles[str(r[key])] += 1
                break
    unmapped_roles = sorted(
        role for role in roles
        if role not in CATALOGUE_IDS and role.lower() not in CATALOGUE_NAMES
        and role.lower().replace(" ", "_") not in CATALOGUE_IDS
    )
    provenance = collections.Counter(
        str(r.get("provenance") or r.get("source") or r.get("source_url") or "none")[:80] for r in rows
    )
    return {
        "name": name,
        "path": str(path.relative_to(ROOT)),
        "records": len(rows),
        "malformed_lines": bad,
        "fields": {k: v for k, v in fields.most_common()},
        "records_missing_id": len(rows) - sum(ids.values()),
        "duplicate_ids": sum(1 for c in ids.values() if c > 1),
        "unique_texts": len(texts),
        "exact_duplicate_texts": sum(c - 1 for c in texts.values() if c > 1),
        "roles": dict(roles.most_common()),
        "roles_not_in_catalogue": unmapped_roles,
        "provenance_top": dict(provenance.most_common(6)),
        "difficulty": dict(collections.Counter(str(r.get("difficulty", "")).lower() for r in rows).most_common()),
        "used_by": used_by or "not read by the running application",
    }


def main() -> None:
    data = BACKEND / "data"
    report = {"role_catalogue": sorted(CATALOGUE_IDS), "datasets": []}

    src = data / "sources"
    legacy = ROOT / "archive" / "legacy_datasets"
    jsonl_sets = [
        ("Question bank V3 (canonical source)", src / "questions" / "canonical_questions.jsonl", "question",
         "import source -> technical_questions (runtime reads the DB)"),
        ("Question bank V3 (quarantine source)", src / "questions" / "quarantine_questions.jsonl", "question",
         "import source -> dataset_review_queue (never active)"),
        ("ARCHIVED Curated question bank V1", legacy / "curated_question_bank_v1.jsonl", "question", "archived; source of reference answers"),
        ("ARCHIVED Interview question bank V2", legacy / "interview_question_bank_v2.jsonl", "question", "archived; source of reference answers"),
        ("ARCHIVED Interview question bank V2 (generated)", legacy / "interview_question_bank_v2_generated.jsonl", "question",
         "archived; source of reference answers"),
        ("ARCHIVED V2 (pre role normalisation)", legacy / "interview_question_bank_v2_generated.pre_role_normalization.jsonl",
         "question", "archived; not used"),
        ("ARCHIVED Knowledge base: real_technical_dataset", legacy / "knowledge_base" / "real_technical_dataset.jsonl",
         "content", "archived; not used"),
        ("ARCHIVED Knowledge base: technical_knowledge_5000", legacy / "knowledge_base" / "technical_knowledge_5000.jsonl",
         "content", "archived; not used"),
    ]
    for name, path, key, used in jsonl_sets:
        if path.exists():
            rows, bad = load_jsonl(path)
            report["datasets"].append(audit_records(name, path, rows, bad, text_key=key, used_by=used))

    coding = json.loads((src / "coding" / "coding_problems.json").read_text(encoding="utf-8"))["problems"]
    entry = audit_records("Coding problems", src / "coding" / "coding_problems.json", coding, text_key="statement",
                          role_keys=(), used_by="Stage 3 (app/domain/coding.py)")
    role_counts = collections.Counter(r for p in coding for r in p["roles"])
    entry.update({
        "roles": dict(role_counts.most_common()),
        "roles_not_in_catalogue": sorted(set(role_counts) - CATALOGUE_IDS),
        "catalogue_roles_without_problems": sorted(CATALOGUE_IDS - set(role_counts)),
        "examples": sum(len(p["examples"]) for p in coding),
        "hidden_tests": sum(len(p["hidden_tests"]) for p in coding),
        "reference_solutions_present": sum((src / "coding" / p["reference_solution"]).exists() for p in coding),
    })
    report["datasets"].append(entry)

    topics = json.loads((src / "training" / "learning_resources.json").read_text(encoding="utf-8"))
    report["datasets"].append({
        "name": "Learning resources (training plans)",
        "path": "backend/data/sources/training/learning_resources.json",
        "records": len(topics["topics"]),
        "resources": sum(len(t["resources"]) for t in topics["topics"]),
        "links_checked_on": topics.get("links_checked_on"),
        "links_not_200": [r["url"] for t in topics["topics"] for r in t["resources"] if r.get("link_status") not in (200, None)],
        "used_by": "Stage 4 training plan (app/domain/training_plan.py)",
    })

    evals = src / "evaluation" / "answer_evaluation_cases.jsonl"
    if evals.exists():
        rows, bad = load_jsonl(evals)
        report["datasets"].append(audit_records("Answer evaluation cases", evals, rows, bad, text_key="answer",
                                                role_keys=("role",), used_by="tests (labelled regression/smoke cases)"))

    rr = json.loads((src / "roles" / "role_requirements_esco.json").read_text(encoding="utf-8"))
    tr = json.loads((src / "roles" / "technical_roles.json").read_text(encoding="utf-8"))
    tr_roles = tr["roles"] if isinstance(tr.get("roles"), (list, dict)) else []
    tr_ids = list(tr_roles) if isinstance(tr_roles, dict) else [r.get("id") or r.get("role_id") for r in tr_roles]
    report["role_data"] = {
        "role_requirements_esco.json (source)": {"roles": sorted(rr.get("roles", {})), "source": rr.get("source"),
                                   "used_by": "attached to job_roles.profile.esco (reference only); Stage 2 ranking now uses role_skills (all 10 roles)",
                                   "catalogue_roles_missing": sorted(CATALOGUE_IDS - set(rr.get("roles", {})))},
        "technical_roles.json (source)": {"roles": tr_ids, "used_by": "import source -> skills / role_skills",
                                 "catalogue_roles_missing": sorted(CATALOGUE_IDS - set(map(str, tr_ids)))},
        "domain role catalogue (app/domain/roles.py)": sorted(CATALOGUE_IDS),
    }
    report["sample_resumes"] = sorted(p.name for p in (ROOT / "RESUME").glob("*.pdf"))

    out = data / "dataset_audit.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for d in report["datasets"]:
        print(f"{d['name']:<55} records={d['records']:>6}  dup_ids={d.get('duplicate_ids', '-')}  "
              f"dup_text={d.get('exact_duplicate_texts', '-')}  unmapped_roles={d.get('roles_not_in_catalogue', '-')}")
    print(json.dumps(report["role_data"], indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
