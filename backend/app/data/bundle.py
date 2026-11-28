"""Build the canonical dataset bundle from versioned source files.

Pipeline (this module = steps 1-4; ``importer.py`` = steps 5-6):

1. read the source datasets in ``data/sources/``
2. validate required fields, roles, skills, difficulty values
3. normalise (stable ids, canonical role ids, skill slugs, content hashes)
4. detect exact and near duplicates; route rejected/suspicious records to a review queue
5. idempotent import into the database (Supabase in production)
6. post-import verification

The bundle is plain data (lists of dicts per table) plus a report. Nothing here
touches a database, so it is used by the importer, by tests and by dev tools.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

SOURCES = Path(__file__).resolve().parents[2] / "data" / "sources"
CATALOG_VERSION = "2026.11.1"
DIFFICULTIES = {"easy", "medium", "hard"}

# technical_roles.json categories: which are required, which are interchangeable options.
REQUIRED_CATEGORIES = {
    "core_skills", "programming_languages", "concepts", "core_concepts", "machine_learning", "deep_learning",
    "statistics", "security", "networking", "cloud_platforms", "core_services",
}
ALTERNATIVE_GROUPS = {"programming_languages": 2, "frameworks": 2, "databases": 2, "cloud_platforms": 1, "visualization": 2}
CATEGORY_KIND = {
    "programming_languages": "language", "core_skills": "core_skill", "frameworks": "framework",
    "libraries": "library", "databases": "database", "tools": "tool", "concepts": "concept",
    "core_concepts": "concept", "visualization": "tool", "testing": "tool", "cloud_platforms": "platform",
}
LLM_GENERATED_PROVENANCE = {"Antigravity_Internal_Knowledge"}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def norm_text(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split())


def record_hash(record: Dict[str, Any]) -> str:
    return sha256_text(json.dumps(record, sort_keys=True, ensure_ascii=False, default=str))


def skill_slug(name: str) -> str:
    s = name.strip().lower()
    s = s.replace("c++", "cpp").replace("c#", "csharp").replace("f#", "fsharp")
    s = re.sub(r"^\.", "dot", s)
    s = s.replace("/", "-").replace(".", "-").replace("&", "and").replace("+", "plus")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


@dataclass
class Bundle:
    version: str
    source_sha256: str
    source_files: Dict[str, str]
    tables: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    review: List[Dict[str, Any]] = field(default_factory=list)
    report: Dict[str, Any] = field(default_factory=dict)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            rows.append({**json.loads(line), "_line": n})
    return rows


def _source_files(root: Path) -> Dict[str, str]:
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in {".json", ".jsonl", ".py"})
    return {str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def build_bundle(root: Path = SOURCES, near_duplicate_threshold: float = 0.8) -> Bundle:
    files = _source_files(root)
    combined = sha256_text("\n".join(f"{k}:{v}" for k, v in sorted(files.items())))
    bundle = Bundle(version=CATALOG_VERSION, source_sha256=combined, source_files=files)
    review = bundle.review
    counts: Dict[str, Counter] = defaultdict(Counter)

    def reject(entity: str, key: str, reason: str, source: str, record: Dict[str, Any]) -> None:
        review.append({"entity": entity, "record_key": str(key)[:200], "reason": reason, "source_file": source,
                       "record": {k: v for k, v in record.items() if not k.startswith("_")}})
        counts[entity]["review:" + reason] += 1

    # ---------------------------------------------------------------- roles
    catalog = _read_json(root / "roles" / "role_catalog.json")
    roles: Dict[str, Dict[str, Any]] = {}
    name_to_role: Dict[str, str] = {}
    for r in catalog["roles"]:
        profile = {k: v for k, v in r.items() if k not in ("id", "name", "aliases")}
        roles[r["id"]] = {"id": r["id"], "name": r["name"], "aliases": r.get("aliases", []), "profile": profile,
                          "status": "active", "source": "roles/role_catalog.json"}
        for n in [r["id"], r["name"], *r.get("aliases", [])]:
            name_to_role[norm_text(n)] = r["id"]
    name_to_role.update({norm_text("ML Engineer"): "machine_learning_engineer",
                         norm_text("ml_engineer"): "machine_learning_engineer"})

    def role_id_for(name: str) -> Optional[str]:
        return name_to_role.get(norm_text(name or ""))

    esco = _read_json(root / "roles" / "role_requirements_esco.json")
    for rid, data in (esco.get("roles") or {}).items():
        if rid in roles:
            roles[rid]["profile"]["esco"] = {
                "source": esco.get("source"),
                "core_skills": [{"label": s["label"], "uri": s.get("uri")} for s in data.get("core_skills", [])],
                "supporting_skills": [{"label": s["label"], "uri": s.get("uri")} for s in data.get("supporting_skills", [])],
            }

    # ---------------------------------------------------------------- skills + role_skills
    aliases_src = _read_json(root / "roles" / "skill_aliases.json")
    technical = _read_json(root / "roles" / "technical_roles.json")["roles"]
    skills: Dict[str, Dict[str, Any]] = {}
    by_lower: Dict[str, str] = {}

    def ensure_skill(name: str, kind: str) -> str:
        key = name.strip().lower()
        if key in by_lower:
            return by_lower[key]
        slug = skill_slug(name)
        base, n = slug, 2
        while slug in skills:
            slug, n = f"{base}-{n}", n + 1
        skills[slug] = {"id": slug, "name": name.strip(), "category": kind, "aliases": [], "esco_uri": None}
        by_lower[key] = slug
        return slug

    overrides = _read_json(root / "roles" / "role_requirement_overrides.json")["roles"]
    role_skills: List[Dict[str, Any]] = []
    stage1_roles_seen = set()
    for tr in technical:
        rid = role_id_for(tr.get("role_id")) or role_id_for(tr.get("role_name"))
        if not rid:
            reject("role_skill", tr.get("role_id"), "unknown_role", "roles/technical_roles.json", tr)
            continue
        stage1_roles_seen.add(rid)
        override = overrides.get(rid, {})
        must_have = {n.lower() for n in override.get("required", [])}
        # Optional extras: never part of an alternative group, never required (e.g. TypeScript for frontend).
        nice_to_have = {n.lower() for n in override.get("preferred", [])}
        group_min = {**ALTERNATIVE_GROUPS, **override.get("group_min", {})}
        seen_in_role = set()
        position = 0
        for category, items in tr.items():
            if not isinstance(items, list):
                continue
            for item in items:
                sid = ensure_skill(str(item), CATEGORY_KIND.get(category, category.rstrip("s")))
                if sid in seen_in_role:
                    counts["role_skill"]["duplicate_in_role"] += 1
                    continue
                seen_in_role.add(sid)
                is_must = str(item).lower() in must_have
                is_nice = str(item).lower() in nice_to_have and not is_must
                group = category if (category in group_min and not is_must and not is_nice) else None
                role_skills.append({
                    "role_id": rid, "skill_id": sid,
                    "requirement": "required" if (is_must or (category in REQUIRED_CATEGORIES and not is_nice)) else "preferred",
                    "category": category, "alternative_group": group,
                    "group_min": group_min.get(category) if group else None,
                    "position": position,
                    "source": "roles/technical_roles.json" + (" + role_requirement_overrides.json" if is_must or is_nice or category in override.get("group_min", {}) else ""),
                })
                position += 1
    for canonical, alias_list in aliases_src.items():
        sid = ensure_skill(canonical, skills.get(by_lower.get(canonical.lower(), ""), {}).get("category", "skill"))
        skills[sid]["aliases"] = sorted({a.lower() for a in alias_list} - {skills[sid]["name"].lower()})
    for rid, role in roles.items():
        for s in (role["profile"].get("esco") or {}).get("core_skills", []):
            if s["label"].lower() in by_lower and s.get("uri"):
                skills[by_lower[s["label"].lower()]]["esco_uri"] = s["uri"]
    missing_stage1 = sorted(set(roles) - stage1_roles_seen)
    for rid in missing_stage1:
        reject("job_role", rid, "no_stage1_requirements", "roles/technical_roles.json", {"role_id": rid})

    # ---------------------------------------------------------------- questions
    role_skill_terms: Dict[str, List[Tuple[str, re.Pattern]]] = defaultdict(list)
    for rs in role_skills:
        sk = skills[rs["skill_id"]]
        for term in [sk["name"], *sk["aliases"]]:
            if len(term) >= 2:
                prefix = r"(?<![A-Za-z0-9])" if term[0].isalnum() else ""
                suffix = r"(?![A-Za-z0-9])" if term[-1].isalnum() else ""
                flags = 0 if len(term) <= 2 else re.IGNORECASE   # 'Go', 'R', 'C' only as written
                role_skill_terms[rs["role_id"]].append((rs["skill_id"], re.compile(prefix + re.escape(term) + suffix, flags)))

    questions, question_skills, seen_hash = [], [], {}
    tokens_by_role: Dict[str, List[Tuple[str, set]]] = defaultdict(list)
    for rec in _read_jsonl(root / "questions" / "canonical_questions.jsonl"):
        src = f"questions/canonical_questions.jsonl:{rec['_line']}"
        rid = role_id_for(rec.get("role"))
        text = (rec.get("question") or "").strip()
        diff = str(rec.get("difficulty") or "").lower()
        if not rec.get("id") or not text or len(text) < 15:
            reject("technical_question", rec.get("id") or src, "missing_or_short_text", src, rec); continue
        if not rid:
            reject("technical_question", rec["id"], "unknown_role", src, rec); continue
        if diff not in DIFFICULTIES:
            reject("technical_question", rec["id"], "invalid_difficulty", src, rec); continue
        h = sha256_text(norm_text(text))
        if (rid, h) in seen_hash:
            reject("technical_question", rec["id"], "duplicate_content", src, {**rec, "duplicate_of": seen_hash[(rid, h)]}); continue
        seen_hash[(rid, h)] = rec["id"]
        provenance = rec.get("provenance") or "unknown"
        row = {
            "id": rec["id"], "role_id": rid, "question": text, "content_hash": h,
            "topic": (rec.get("topic") or "General").strip(), "intent": (rec.get("intent") or "explain").lower(),
            "difficulty": diff, "provenance": provenance, "license": rec.get("license"),
            "verification_status": "ai_generated_draft" if provenance in LLM_GENERATED_PROVENANCE else "unverified",
            "status": "active",
        }
        row["record_hash"] = record_hash(row)
        questions.append(row)
        for sid in sorted({sid for sid, pat in role_skill_terms[rid] if pat.search(text)}):
            question_skills.append({"question_id": rec["id"], "skill_id": sid})
        tokens = set(norm_text(text).split())
        for other_id, other_tokens in tokens_by_role[rid]:
            if _jaccard(tokens, other_tokens) >= near_duplicate_threshold:
                # Kept active (not a hard duplicate) but flagged for human review.
                reject("technical_question", rec["id"], "near_duplicate", src, {**rec, "similar_to": other_id})
                break
        tokens_by_role[rid].append((rec["id"], tokens))

    for rec in _read_jsonl(root / "questions" / "quarantine_questions.jsonl"):
        reasons = rec.get("_quarantine_reasons") or ["quarantined_by_v3_pipeline"]
        reject("technical_question", rec.get("id"), "v3_quarantine:" + ",".join(reasons)[:100],
               f"questions/quarantine_questions.jsonl:{rec['_line']}", rec)

    question_ids = {q["id"] for q in questions}
    answers = []
    for rec in _read_jsonl(root / "questions" / "reference_answers.jsonl"):
        if rec["id"] not in question_ids:
            reject("reference_answer", rec["id"], "question_not_active", "questions/reference_answers.jsonl", rec); continue
        prov = str(rec.get("source_provenance") or "unknown")
        row = {
            "question_id": rec["id"], "answer": rec["expected_answer"], "rubric": rec.get("evaluation_rubric"),
            "source": f"{rec.get('source_file')} ({prov})"[:200],
            "verification_status": "ai_generated_draft" if prov in LLM_GENERATED_PROVENANCE else "unverified",
        }
        row["record_hash"] = record_hash(row)
        answers.append(row)

    # ---------------------------------------------------------------- coding
    coding_doc = _read_json(root / "coding" / "coding_problems.json")
    problems, problem_roles, test_cases = [], [], []
    for p in coding_doc["problems"]:
        src = f"coding/coding_problems.json#{p['id']}"
        sol_path = root / "coding" / p["reference_solution"]
        bad_roles = [r for r in p["roles"] if r not in roles]
        if bad_roles:
            reject("coding_problem", p["id"], "unknown_role:" + ",".join(bad_roles), src, p); continue
        if not sol_path.exists():
            reject("coding_problem", p["id"], "missing_reference_solution", src, p); continue
        solution = sol_path.read_text(encoding="utf-8")
        failures = _verify_reference(sol_path, p)
        if failures:
            reject("coding_problem", p["id"], "reference_solution_fails_tests", src, {**p, "failures": failures}); continue
        row = {
            "id": p["id"], "title": p["title"], "statement": p["statement"], "input_spec": p["input"],
            "output_spec": p["output"], "constraints": p["constraints"], "difficulty": p["difficulty"].lower(),
            "language": p["language"], "function_name": p["function_name"], "starter_code": p["starter"],
            "reference_solution": solution, "reference_time_complexity": p["reference_time_complexity"],
            "reference_space_complexity": p["reference_space_complexity"], "coding_topic": p["coding_topic"],
            "provenance": p.get("provenance", "unknown")[:200], "license": p.get("license"),
            "verification_status": "verified", "status": "active",
        }
        row["record_hash"] = record_hash(row)
        problems.append(row)
        problem_roles += [{"problem_id": p["id"], "role_id": r} for r in p["roles"]]
        for i, t in enumerate(p["examples"]):
            test_cases.append({"problem_id": p["id"], "ordinal": i, "visibility": "example", "args": t["args"], "expected": t["expected"]})
        for j, t in enumerate(p["hidden_tests"], start=len(p["examples"])):
            test_cases.append({"problem_id": p["id"], "ordinal": j, "visibility": "hidden", "args": t["args"], "expected": t["expected"]})

    # ---------------------------------------------------------------- training
    training = _read_json(root / "training" / "learning_resources.json")
    topics, resources = [], []
    for t in training["topics"]:
        row = {"id": t["id"], "category": t["category"], "aliases": t["aliases"], "practice": t["practice"]}
        row["record_hash"] = record_hash(row)
        topics.append(row)
        for r in t["resources"]:
            resources.append({"topic_id": t["id"], "title": r["title"], "url": r["url"],
                              "resource_type": r.get("type", "official_docs"),
                              "link_status": str(r["link_status"]) if r.get("link_status") is not None else None,
                              "checked_on": training.get("links_checked_on")})

    # ---------------------------------------------------------------- evaluation cases
    evals = []
    for rec in _read_jsonl(root / "evaluation" / "answer_evaluation_cases.jsonl"):
        if rec["role"] not in roles:
            reject("evaluation_case", rec["id"], "unknown_role", "evaluation/answer_evaluation_cases.jsonl", rec); continue
        lo, hi = rec["expected_score_range"]
        row = {"id": rec["id"], "role_id": rec["role"], "question": rec["question"], "answer": rec["answer"],
               "label": rec["label"], "expected_min": lo, "expected_max": hi,
               "misconception_keywords": rec.get("expected_misconception_keywords", []),
               "provenance": rec["provenance"], "split": rec["split"]}
        row["record_hash"] = record_hash(row)
        evals.append(row)

    for rid, role in roles.items():
        role["content_hash"] = record_hash({k: role[k] for k in ("name", "aliases", "profile")})
    for sk in skills.values():
        sk["content_hash"] = record_hash({k: sk[k] for k in ("name", "category", "aliases", "esco_uri")})

    bundle.tables = {
        "job_roles": list(roles.values()), "skills": list(skills.values()), "role_skills": role_skills,
        "technical_questions": questions, "question_skills": question_skills,
        "question_reference_answers": answers, "coding_problems": problems, "coding_problem_roles": problem_roles,
        "coding_test_cases": test_cases, "training_topics": topics, "training_resources": resources,
        "evaluation_cases": evals,
    }
    bundle.report = _coverage_report(bundle, counts)
    return bundle


def _verify_reference(path: Path, problem: Dict[str, Any]) -> List[str]:
    """Run our own (trusted) reference solution in-process against every test."""
    spec = importlib.util.spec_from_file_location(f"ref_{problem['id']}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn = getattr(module, problem["function_name"])
    failures = []
    for t in problem["examples"] + problem["hidden_tests"]:
        actual = json.loads(json.dumps(fn(*t["args"])))
        if actual != t["expected"]:
            failures.append(f"args={t['args']!r} expected={t['expected']!r} got={actual!r}")
    return failures


def _coverage_report(bundle: Bundle, counts: Dict[str, Counter]) -> Dict[str, Any]:
    t = bundle.tables
    per_role = {}
    for role in t["job_roles"]:
        rid = role["id"]
        qs = [q for q in t["technical_questions"] if q["role_id"] == rid]
        q_ids = {q["id"] for q in qs}
        per_role[rid] = {
            "required_skills": sum(1 for rs in t["role_skills"] if rs["role_id"] == rid and rs["requirement"] == "required"),
            "preferred_skills": sum(1 for rs in t["role_skills"] if rs["role_id"] == rid and rs["requirement"] == "preferred"),
            "questions": len(qs),
            "questions_by_difficulty": dict(Counter(q["difficulty"] for q in qs)),
            "questions_with_skill_links": len({qs_["question_id"] for qs_ in t["question_skills"] if qs_["question_id"] in q_ids}),
            "reference_answers": sum(1 for a in t["question_reference_answers"] if a["question_id"] in q_ids),
            "coding_problems": sum(1 for pr in t["coding_problem_roles"] if pr["role_id"] == rid),
        }
    return {
        "version": bundle.version,
        "source_sha256": bundle.source_sha256,
        "table_counts": {k: len(v) for k, v in t.items()},
        "review_queue": len(bundle.review),
        "review_by_reason": dict(Counter(r["reason"].split(":")[0] for r in bundle.review)),
        "counters": {k: dict(v) for k, v in counts.items()},
        "per_role": per_role,
    }
