"""Runtime access to the canonical dataset catalogue.

The catalogue is loaded once from the application database (Supabase PostgreSQL in
production) at startup and kept in memory; all four stages read it through
:func:`get_catalog`. There is **no** silent fallback to repository files: if the
catalogue is not loaded, :class:`CatalogUnavailable` is raised and the API answers
503 with instructions.

``Catalog.source`` says where the data came from:
  * ``database``           the configured DATABASE_URL (Supabase in production)
  * ``local_sqlite``       the explicitly-labelled local development database
  * ``source_bundle``      built in-memory from ``data/sources`` (tests and offline dev tools only)
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine


class CatalogUnavailable(RuntimeError):
    """The canonical dataset is not loaded (database unreachable or not imported)."""


@dataclass
class Catalog:
    source: str
    dataset_version: Optional[str]
    loaded_at: str
    roles: Dict[str, Dict[str, Any]]
    skills: Dict[str, Dict[str, Any]]
    role_skills: Dict[str, List[Dict[str, Any]]]
    questions: List[Dict[str, Any]]
    reference_answers: Dict[str, Dict[str, Any]]
    coding_problems: List[Dict[str, Any]]
    training_topics: List[Dict[str, Any]]
    evaluation_cases: List[Dict[str, Any]]
    counts: Dict[str, int] = field(default_factory=dict)
    missing_optional_tables: List[str] = field(default_factory=list)
    # Stage 3 coding taxonomy (migration 010): topic id -> topic, role id -> {topic id -> weight entry}
    coding_topics: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    role_coding_topics: Dict[str, Dict[str, Dict[str, Any]]] = field(default_factory=dict)

    def coding_problem(self, problem_id: str) -> Optional[Dict[str, Any]]:
        return next((p for p in self.coding_problems if p["id"] == problem_id), None)

    def topics_for_skill(self, name: str) -> List[Dict[str, Any]]:
        """Training topics linked to a canonical skill (by name or alias) through training_topic_skills."""
        key = (name or "").strip().lower()
        if not key:
            return []
        sid = next((s["id"] for s in self.skills.values()
                    if s["name"].lower() == key or key in {a.lower() for a in (s.get("aliases") or [])}), None)
        return [tp for tp in self.training_topics if sid and sid in tp.get("skill_ids", ())]

    # -- views in the shapes existing services consume -----------------------
    def role_list(self) -> List[Dict[str, Any]]:
        return [{"id": r["id"], "name": r["name"], "aliases": r.get("aliases", []), **r.get("profile", {})}
                for r in self.roles.values()]

    def technical_roles_view(self) -> Dict[str, Any]:
        """Stage 1 role definitions (technical_roles.json shape), rebuilt from role_skills."""
        out = []
        for rid, role in self.roles.items():
            entry: Dict[str, Any] = {"role_id": rid, "role_name": role["name"]}
            groups: Dict[str, Dict[str, Any]] = {}
            requirements: Dict[str, str] = {}
            for rs in self.role_skills.get(rid, []):
                name = self.skills[rs["skill_id"]]["name"]
                entry.setdefault(rs["category"], []).append(name)
                requirements[name] = "option" if rs.get("alternative_group") else rs.get("requirement", "required")
                if rs.get("alternative_group"):
                    g = groups.setdefault(rs["alternative_group"], {"min": rs.get("group_min") or 1, "members": []})
                    g["members"].append(name)
            entry["_alternative_groups"] = groups
            entry["_requirements"] = requirements
            out.append(entry)
        return {"roles": out}

    def skill_aliases_view(self) -> Dict[str, List[str]]:
        return {s["name"]: list(s.get("aliases") or []) for s in self.skills.values() if s.get("aliases")}

    def role_requirements(self, role_id: str) -> Dict[str, List[str]]:
        """Required / preferred / alternative-option skill names for one role."""
        out = {"required": [], "preferred": [], "options": []}
        for rs in self.role_skills.get(role_id, []):
            name = self.skills[rs["skill_id"]]["name"]
            if rs.get("alternative_group"):
                out["options"].append(name)
            elif rs["requirement"] == "required":
                out["required"].append(name)
            else:
                out["preferred"].append(name)
        return out


_lock = threading.Lock()
_current: Optional[Catalog] = None
_last_error: Optional[str] = None


def set_catalog(catalog: Optional[Catalog], error: Optional[str] = None) -> None:
    global _current, _last_error
    with _lock:
        _current = catalog
        _last_error = error


def get_catalog() -> Catalog:
    with _lock:
        if _current is None:
            raise CatalogUnavailable(
                _last_error or "The canonical dataset is not loaded. Import it with "
                "`python scripts/import_datasets.py --apply` and restart the backend."
            )
        return _current


def catalog_status() -> Dict[str, Any]:
    with _lock:
        if _current is None:
            return {"loaded": False, "error": _last_error}
        return {"loaded": True, "source": _current.source, "dataset_version": _current.dataset_version,
                "loaded_at": _current.loaded_at, "counts": _current.counts,
                "missing_optional_tables": _current.missing_optional_tables}


# ----------------------------------------------------------------------------- builders

def _assemble(source: str, version: Optional[str], t: Dict[str, List[Dict[str, Any]]]) -> Catalog:
    roles = {r["id"]: dict(r) for r in t["job_roles"] if r.get("status", "active") == "active"}
    skills = {s["id"]: dict(s) for s in t["skills"]}
    role_skills: Dict[str, List[Dict[str, Any]]] = {}
    for rs in sorted(t["role_skills"], key=lambda r: (r["role_id"], r.get("position", 0))):
        role_skills.setdefault(rs["role_id"], []).append(dict(rs))
    q_skills: Dict[str, List[str]] = {}
    for qs in t["question_skills"]:
        q_skills.setdefault(qs["question_id"], []).append(skills[qs["skill_id"]]["name"])
    questions = []
    for q in t["technical_questions"]:
        if q.get("status", "active") != "active" or q["role_id"] not in roles:
            continue
        questions.append({
            "id": q["id"], "question": q["question"], "role": roles[q["role_id"]]["name"], "role_id": q["role_id"],
            "difficulty": q["difficulty"], "intent": q["intent"], "topic": q["topic"], "provenance": q["provenance"],
            "verification_status": q.get("verification_status"), "skills": sorted(q_skills.get(q["id"], [])),
            "technology": (q_skills.get(q["id"]) or [None])[0],
        })
    answers = {a["question_id"]: dict(a) for a in t["question_reference_answers"]}
    tests: Dict[str, List[Dict[str, Any]]] = {}
    for tc in sorted(t["coding_test_cases"], key=lambda r: (r["problem_id"], r["ordinal"])):
        tests.setdefault(tc["problem_id"], []).append(tc)
    p_roles: Dict[str, List[str]] = {}
    for pr in t["coding_problem_roles"]:
        p_roles.setdefault(pr["problem_id"], []).append(pr["role_id"])
    p_topics: Dict[str, List[Dict[str, Any]]] = {}
    for pt in t.get("coding_problem_topics", []):
        p_topics.setdefault(pt["problem_id"], []).append(pt)
    problems = []
    for p in t["coding_problems"]:
        if p.get("status", "active") != "active":
            continue
        problems.append(_coding_problem_view(p, tests.get(p["id"], []), p_roles.get(p["id"], []),
                                             p_topics.get(p["id"], [])))
    resources: Dict[str, List[Dict[str, Any]]] = {}
    for r in t["training_resources"]:
        resources.setdefault(r["topic_id"], []).append(
            {"title": r["title"], "url": r["url"], "type": r["resource_type"], "link_status": r.get("link_status")})
    topic_skill_ids: Dict[str, List[str]] = {}
    for ts in t.get("training_topic_skills", []):
        topic_skill_ids.setdefault(ts["topic_id"], []).append(ts["skill_id"])
    problem_skills: Dict[str, List[str]] = {}
    for ps in t.get("coding_problem_skills", []):
        if ps["skill_id"] in skills:
            problem_skills.setdefault(ps["problem_id"], []).append(skills[ps["skill_id"]]["name"])
    for p in problems:
        p["skills"] = sorted(problem_skills.get(p["id"], []))
    topics = [{"id": tp["id"], "category": tp["category"], "aliases": tp["aliases"], "practice": tp["practice"],
               "resources": resources.get(tp["id"], []), "skill_ids": sorted(topic_skill_ids.get(tp["id"], [])),
               "skills": sorted(skills[s]["name"] for s in topic_skill_ids.get(tp["id"], []) if s in skills)}
              for tp in t["training_topics"]]
    catalog = Catalog(
        source=source, dataset_version=version, loaded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        roles=roles, skills=skills, role_skills=role_skills, questions=questions, reference_answers=answers,
        coding_problems=problems, training_topics=topics, evaluation_cases=[dict(e) for e in t["evaluation_cases"]],
    )
    catalog.coding_topics = {ct["id"]: dict(ct) for ct in t.get("coding_topics", [])}
    for rct in t.get("role_coding_topics", []):
        catalog.role_coding_topics.setdefault(rct["role_id"], {})[rct["topic_id"]] = {
            "weight": float(rct["weight"]), "requirement": rct["requirement"], "proficiency": rct["proficiency"],
            "source": rct.get("source")}
    catalog.counts = {"roles": len(roles), "skills": len(skills), "questions": len(questions),
                      "reference_answers": len(answers), "coding_problems": len(problems),
                      "training_topics": len(topics), "evaluation_cases": len(catalog.evaluation_cases)}
    return catalog


def catalog_from_bundle(bundle) -> Catalog:
    """In-memory catalogue from source files. For tests and offline dev tools only."""
    return _assemble("source_bundle", bundle.version, bundle.tables)


def _describe_load_failure(exc: BaseException, source: str) -> str:
    """Say what actually failed: a connection problem is not a missing dataset, and vice versa.

    Only exception types and SQLSTATE-style hints are used; the message never contains the connection URL.
    """
    chain = []
    cur: Optional[BaseException] = exc
    while cur is not None and len(chain) < 5:
        chain.append(cur)
        cur = cur.__cause__ or cur.__context__
    names = " ".join(type(e).__name__.lower() for e in chain)
    text = " ".join(str(getattr(e, "orig", e)).lower() for e in chain)
    label = type(exc).__name__
    if any(k in names for k in ("undefinedtable", "no such table")) or "does not exist" in text or "no such table" in text:
        return (f"The {source} database is reachable but the catalogue tables are missing ({label}). "
                "Run `alembic upgrade head` (PostgreSQL) and `python scripts/import_datasets.py --apply`.")
    if "insufficientprivilege" in names or "permission denied" in text:
        return (f"The {source} database is reachable but this database user may not read the catalogue tables ({label}). "
                "Check the table permissions of the role in DATABASE_URL.")
    if "invalidpassword" in names or "password authentication failed" in text or "invalidauthorization" in names:
        return (f"The {source} database rejected the login ({label}). "
                "Check the user name and password in DATABASE_URL (not shown here).")
    connection_markers = ("timeout", "connectionerror", "connectionrefused", "connectiondoesnotexist", "cannotconnect",
                          "gaierror", "oserror", "interfaceerror", "operationalerror", "connection")
    if any(k in names for k in connection_markers) or any(k in text for k in ("timed out", "connection refused", "could not connect")):
        return (f"Cannot connect to the {source} database ({label}). This is a network or connection problem, "
                "not missing data: check that the PostgreSQL host and port in DATABASE_URL are reachable from this "
                "network (outbound port 5432/6543 may be blocked) and that the database is running.")
    return (f"Could not read the dataset catalogue from the {source} database ({label}). "
            "See the backend log for details; the cause was not recognised as a connection, login, permission or missing-table problem.")


async def load_catalog(engine: AsyncEngine, source: str) -> Catalog:
    """Read every catalogue table from the database. Raises CatalogUnavailable if empty/missing."""
    from app.models import catalog as m

    tables = {
        "job_roles": m.JobRole, "skills": m.Skill, "role_skills": m.RoleSkill,
        "technical_questions": m.TechnicalQuestion, "question_skills": m.QuestionSkill,
        "question_reference_answers": m.QuestionReferenceAnswer, "coding_problems": m.CodingProblem,
        "coding_problem_roles": m.CodingProblemRole, "coding_test_cases": m.CodingTestCase,
        "training_topics": m.TrainingTopic, "training_resources": m.TrainingResource,
        "evaluation_cases": m.EvaluationCase,
    }
    # Relationship tables added by migration 006. A database migrated only to 005 still loads, and the
    # gap is reported in /api/health (``missing_optional_tables``) instead of being hidden.
    optional = {"coding_problem_skills": m.CodingProblemSkill, "training_topic_skills": m.TrainingTopicSkill,
                # Stage 3 (migration 010). Reference solutions are deliberately NOT loaded into memory.
                "coding_topics": m.CodingTopic, "coding_problem_topics": m.CodingProblemTopic,
                "role_coding_topics": m.RoleCodingTopic}
    data: Dict[str, List[Dict[str, Any]]] = {}
    missing_optional: List[str] = []
    try:
        async with engine.connect() as conn:
            for name, model in tables.items():
                rows = (await conn.execute(select(model.__table__))).mappings().all()
                data[name] = [dict(r) for r in rows]
            from sqlalchemy import inspect as sa_inspect

            present = set(await conn.run_sync(lambda c: sa_inspect(c).get_table_names()))
            for name, model in optional.items():
                if name in present:
                    rows = (await conn.execute(select(model.__table__))).mappings().all()
                    data[name] = [dict(r) for r in rows]
                else:
                    data[name] = []
                    missing_optional.append(name)
            version_row = (await conn.execute(
                select(m.DatasetVersion.__table__.c.version).order_by(m.DatasetVersion.__table__.c.id.desc()).limit(1)
            )).first()
    except Exception as exc:  # unreachable DB, missing tables, permissions ...
        raise CatalogUnavailable(_describe_load_failure(exc, source)) from exc
    if not data["job_roles"] or not data["technical_questions"]:
        raise CatalogUnavailable(
            f"The {source} database has no imported dataset. Run `python scripts/import_datasets.py --apply`."
        )
    catalog = _assemble(source, version_row[0] if version_row else None, data)
    catalog.missing_optional_tables = missing_optional
    return catalog


def use_source_bundle_for_tools() -> Catalog:
    """Offline dev tools (evaluation, audits) only: load the catalogue from the versioned
    source files and label it ``source_bundle``. The running application never calls this."""
    from app.data.bundle import build_bundle

    catalog = catalog_from_bundle(build_bundle())
    set_catalog(catalog)
    return catalog



def _legacy_signature(p: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Format-v1 rows (Python-only, untyped): derive a json-typed signature from the starter code."""
    import ast

    try:
        fn = next(n for n in ast.parse(p.get("starter_code") or "").body if isinstance(n, ast.FunctionDef))
    except (SyntaxError, StopIteration):
        return None
    return {"function": p["function_name"], "params": [{"name": a.arg, "type": "json"} for a in fn.args.args],
            "returns": "json"}


def _coding_problem_view(p: Dict[str, Any], cases: List[Dict[str, Any]], roles: List[str],
                         topics: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Runtime shape of a coding problem. Contains hidden tests: never send it to a client as-is
    (use app.domain.coding_round.public_problem)."""
    v2 = (p.get("format_version") or 1) >= 2
    kind = p.get("kind") or "function"
    signature = p.get("signature") if v2 else _legacy_signature(p)
    key = {"sql": "data", "mongo": "data", "stdio": "stdin"}.get(kind, "args")

    def case(c: Dict[str, Any]) -> Dict[str, Any]:
        value = c.get("data_sql") if kind in ("sql", "stdio") else c.get("args")
        out = {key: value, "expected": c["expected"]}
        if c.get("explanation"):
            out["explanation"] = c["explanation"]
        return out

    topic_ids = sorted(tp["topic_id"] for tp in topics)
    primary = p.get("primary_topic") or next((tp["topic_id"] for tp in topics if tp.get("is_primary")), None)
    return {
        "id": p["id"], "title": p["title"], "roles": sorted(roles), "kind": kind, "format_version": 2 if v2 else 1,
        "coding_topic": p["coding_topic"], "problem_type": "algorithms", "difficulty": p["difficulty"].capitalize(),
        "language": p["language"], "function_name": p["function_name"], "starter": p["starter_code"],
        "statement": p["statement"], "description": p.get("description"), "input": p["input_spec"],
        "output": p["output_spec"], "constraints": p["constraints"],
        "reference_time_complexity": p["reference_time_complexity"],
        "reference_space_complexity": p["reference_space_complexity"],
        "reference_solution_code": p["reference_solution"], "provenance": p["provenance"],
        "license": p.get("license"), "verification_status": p.get("verification_status"),
        "examples": [case(c) for c in cases if c["visibility"] == "example"],
        "hidden_tests": [case(c) for c in cases if c["visibility"] == "hidden"],
        # v2 fields (legacy rows get conservative defaults: Python only, exact comparison)
        "signature": signature, "comparison": p.get("comparison") or {"mode": "exact"},
        "sql": {"schema": p.get("sql_schema")} if kind == "sql" else None,
        "languages": p.get("languages") if v2 else ["python"],
        "interview_level": p.get("interview_level") or {"easy": "beginner", "medium": "intermediate",
                                                         "hard": "advanced"}.get(p["difficulty"], "intermediate"),
        "estimated_minutes": p.get("estimated_minutes") or {"easy": 15, "medium": 25, "hard": 40}.get(p["difficulty"], 25),
        "time_limit_ms": min(int(p.get("time_limit_ms") or 2000), 5000) if v2 else 2000,
        "memory_limit_mb": int(p.get("memory_limit_mb") or 256),
        "primary_topic": primary, "topics": topic_ids or ([primary] if primary else []),
        "optimal_approach": p.get("optimal_approach"), "common_mistakes": p.get("common_mistakes") or [],
        "hints": p.get("hints") or [], "source_id": p.get("source_id"), "source_url": p.get("source_url"),
        "attribution": p.get("attribution"), "problem_version": p.get("problem_version"),
        "exercise_type": p.get("exercise_type"), "content_type": p.get("content_type"),
        "starter_overrides": p.get("starter_overrides"), "drivers": p.get("drivers"),
        "runtime_requirements": p.get("runtime_requirements"),
    }
