"""Idempotent import of a dataset bundle into the canonical database (Supabase in production).

Rules
-----
* Upsert by primary key / natural key. A row whose ``record_hash`` is unchanged is left alone,
  so re-running the same import changes nothing.
* A changed record never overwrites an existing record with a *better* verification status
  (verified > reviewed > ai_generated_draft > unverified); it is counted as ``skipped``.
* Link tables only gain rows; stale links are reported, never deleted (``prune`` is not implemented
  on purpose: removal needs a reviewed migration).
* Every run records a ``dataset_versions`` row (reused when the sources are identical) and one
  ``dataset_import_logs`` row per entity; review/quarantine items go to ``dataset_review_queue``.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Sequence

from sqlalchemy import Table, and_, insert, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.data.bundle import Bundle
from app.models import catalog as m

VERIFICATION_RANK = {"unverified": 0, "ai_generated_draft": 0, "reviewed": 1, "verified": 2}

# (table, key columns, has record/content hash column)
ENTITY_ORDER = [
    ("job_roles", m.JobRole.__table__, ["id"], "content_hash"),
    ("skills", m.Skill.__table__, ["id"], "content_hash"),
    ("role_skills", m.RoleSkill.__table__, ["role_id", "skill_id"], None),
    ("technical_questions", m.TechnicalQuestion.__table__, ["id"], "record_hash"),
    ("question_skills", m.QuestionSkill.__table__, ["question_id", "skill_id"], None),
    ("question_reference_answers", m.QuestionReferenceAnswer.__table__, ["question_id"], "record_hash"),
    ("coding_problems", m.CodingProblem.__table__, ["id"], "record_hash"),
    ("coding_problem_roles", m.CodingProblemRole.__table__, ["problem_id", "role_id"], None),
    ("coding_test_cases", m.CodingTestCase.__table__, ["problem_id", "ordinal"], None),
    ("training_topics", m.TrainingTopic.__table__, ["id"], "record_hash"),
    ("training_resources", m.TrainingResource.__table__, ["topic_id", "url"], None),
    ("evaluation_cases", m.EvaluationCase.__table__, ["id"], "record_hash"),
    ("coding_problem_skills", m.CodingProblemSkill.__table__, ["problem_id", "skill_id"], None),
    ("training_topic_skills", m.TrainingTopicSkill.__table__, ["topic_id", "skill_id"], None),
    ("dataset_sources", m.DatasetSource.__table__, ["id"], "record_hash"),
    ("coding_topics", m.CodingTopic.__table__, ["id"], "record_hash"),
    ("coding_problem_topics", m.CodingProblemTopic.__table__, ["problem_id", "topic_id"], None),
    ("role_coding_topics", m.RoleCodingTopic.__table__, ["role_id", "topic_id"], None),
    ("coding_reference_solutions", m.CodingReferenceSolution.__table__, ["problem_id", "language"], "record_hash"),
]
VERSIONED = {"technical_questions", "coding_problems"}
# Entities written by a coding-only import (Stage 3). Roles and skills must already exist (foreign keys).
CODING_ENTITIES = {"coding_problems", "coding_problem_roles", "coding_test_cases", "coding_problem_skills",
                   "dataset_sources", "coding_topics", "coding_problem_topics", "role_coding_topics",
                   "coding_reference_solutions"}
# Per-problem child tables with *replace* semantics: for every problem in the bundle, rows that are no longer
# in the source are deleted (e.g. a hidden test that was removed must never keep being judged).
OWNED_BY_PROBLEM = {"coding_test_cases", "coding_problem_topics", "coding_problem_roles", "coding_reference_solutions"}


async def ensure_tables(conn: AsyncConnection, create: bool) -> List[str]:
    """Return missing catalog tables; create them only when ``create`` (local SQLite dev DB)."""
    def _missing(sync_conn) -> List[str]:
        from sqlalchemy import inspect

        existing = set(inspect(sync_conn).get_table_names())
        return [t.__tablename__ for t in m.CATALOG_TABLES if t.__tablename__ not in existing]

    missing = await conn.run_sync(_missing)
    if create:
        await conn.run_sync(_sync_sqlite_columns)
    if missing and create:
        await conn.run_sync(lambda c: m.DatasetVersion.metadata.create_all(c, tables=[t.__table__ for t in m.CATALOG_TABLES]))
        return []
    return missing


async def _version_id(conn: AsyncConnection, bundle: Bundle) -> int:
    t = m.DatasetVersion.__table__
    row = (await conn.execute(select(t.c.id).where(and_(
        t.c.dataset == "interviewmind_catalog", t.c.version == bundle.version, t.c.source_sha256 == bundle.source_sha256,
    )))).first()
    if row:
        return row[0]
    result = await conn.execute(insert(t).values(
        dataset="interviewmind_catalog", version=bundle.version, source_sha256=bundle.source_sha256,
        source_files=bundle.source_files, notes="Imported by scripts/import_datasets.py",
    ))
    return result.inserted_primary_key[0]


def _sync_sqlite_columns(sync_conn) -> None:
    """Local SQLite development DB only (PostgreSQL is migrated by Alembic): add catalogue columns that
    newer models define but an older local database lacks."""
    from sqlalchemy import inspect, text

    if sync_conn.dialect.name != "sqlite":
        return
    insp = inspect(sync_conn)
    existing_tables = set(insp.get_table_names())
    for model in m.CATALOG_TABLES:
        table = model.__table__
        if table.name not in existing_tables:
            continue
        have = {c["name"] for c in insp.get_columns(table.name)}
        for column in table.columns:
            if column.name in have:
                continue
            ddl_type = column.type.compile(dialect=sync_conn.dialect)
            default = ""
            if column.server_default is not None:
                default = f" DEFAULT '{column.server_default.arg}'" if isinstance(column.server_default.arg, str) else ""
            sync_conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {ddl_type}{default}'))


async def _prune_owned(conn: AsyncConnection, table: Table, keys: List[str], rows: List[Dict[str, Any]],
                       problem_ids: set) -> int:
    """Delete child rows of imported problems that are not in the incoming rows."""
    from sqlalchemy import delete

    if not problem_ids:
        return 0
    incoming = {_key(r, keys) for r in rows}
    cols = [table.c[k] for k in keys]
    removed = 0
    existing = (await conn.execute(select(*cols).where(table.c.problem_id.in_(sorted(problem_ids))))).all()
    for row in existing:
        k = tuple(row)
        if k not in incoming:
            await conn.execute(delete(table).where(and_(*[c == v for c, v in zip(cols, k)])))
            removed += 1
    return removed


def _key(row: Dict[str, Any], keys: Sequence[str]) -> tuple:
    return tuple(row[k] for k in keys)


async def _upsert(conn: AsyncConnection, table: Table, keys: List[str], hash_col: str | None,
                  rows: List[Dict[str, Any]], extra: Dict[str, Any]) -> Dict[str, Any]:
    stats = {"inserted": 0, "updated": 0, "unchanged": 0, "skipped": 0, "stale_existing": 0, "skipped_keys": []}
    cols = [table.c[k] for k in keys]
    select_cols = list(cols)
    if hash_col:
        select_cols.append(table.c[hash_col])
    has_verification = "verification_status" in table.c
    if has_verification:
        select_cols.append(table.c.verification_status)
    # Tables without a hash column (link tables, test cases) are compared column by column, so a changed
    # requirement / alternative_group / expected value is updated instead of being reported "unchanged".
    compare_cols = [] if hash_col else [c.name for c in table.c if c.name not in keys and c.name != "id"]
    select_cols += [table.c[c] for c in compare_cols]
    existing = {}
    for r in (await conn.execute(select(*select_cols))).all():
        existing[tuple(r[:len(keys)])] = r[len(keys):]
    n_meta = (1 if hash_col else 0) + (1 if has_verification else 0)
    incoming_keys = set()
    to_insert = []
    for row in rows:
        row = {**row, **{k: v for k, v in extra.items() if k in table.c}}
        k = _key(row, keys)
        incoming_keys.add(k)
        if k not in existing:
            to_insert.append(row)
            continue
        old = existing[k]
        if not hash_col:
            current = dict(zip(compare_cols, old[n_meta:]))
            changed = {c: row[c] for c in compare_cols if c in row and current.get(c) != row[c]}
            if not changed:
                stats["unchanged"] += 1
                continue
            await conn.execute(update(table).where(and_(*[c == v for c, v in zip(cols, k)])).values(**changed))
            stats["updated"] += 1
            continue
        if old[0] == row[hash_col]:
            stats["unchanged"] += 1
            continue
        if has_verification and VERIFICATION_RANK.get(old[1], 0) > VERIFICATION_RANK.get(row.get("verification_status"), 0):
            stats["skipped"] += 1
            stats["skipped_keys"].append(list(k))
            continue
        await conn.execute(update(table).where(and_(*[c == v for c, v in zip(cols, k)])).values(
            **{c: v for c, v in row.items() if c in table.c and c not in keys}))
        stats["updated"] += 1
    for start in range(0, len(to_insert), 500):
        chunk = to_insert[start:start + 500]
        await conn.execute(insert(table), [{c: v for c, v in r.items() if c in table.c} for r in chunk])
    stats["inserted"] = len(to_insert)
    stats["stale_existing"] = len(set(existing) - incoming_keys)
    stats["skipped_keys"] = stats["skipped_keys"][:20]
    return stats


class _RollbackPlan(Exception):
    """Raised inside the import transaction to discard it after computing the change plan."""


async def import_bundle(engine: AsyncEngine, bundle: Bundle, *, create_tables: bool = False,
                        commit: bool = True, only: set | None = None) -> Dict[str, Any]:
    """Apply the bundle in one transaction. Returns per-entity statistics.

    With ``commit=False`` the same upserts run against the real database inside a transaction that is
    rolled back: the statistics show exactly what an apply *would* change (a database-aware dry run).
    """
    results: Dict[str, Any] = {}
    try:
        await _import_tx(engine, bundle, create_tables, commit, results, only)
    except _RollbackPlan:
        results["rolled_back"] = True
    return results


async def _import_tx(engine: AsyncEngine, bundle: Bundle, create_tables: bool, commit: bool,
                     results: Dict[str, Any], only: set | None = None) -> None:
    async with engine.begin() as conn:
        missing = await ensure_tables(conn, create_tables)
        if missing:
            raise RuntimeError(
                "Catalog tables are missing: " + ", ".join(missing)
                + ". Run `alembic upgrade head` against this database first."
            )
        version_id = await _version_id(conn, bundle)
        for name, table, keys, hash_col in ENTITY_ORDER:
            if only is not None and name not in only:
                continue
            started = datetime.now(timezone.utc)
            extra = {"dataset_version_id": version_id} if name in VERSIONED else {}
            stats = await _upsert(conn, table, keys, hash_col, bundle.tables.get(name, []), extra)
            if name in OWNED_BY_PROBLEM:
                imported = {p["id"] for p in bundle.tables.get("coding_problems", [])}
                stats["deleted"] = await _prune_owned(conn, table, keys, bundle.tables.get(name, []), imported)
            results[name] = stats
            await conn.execute(insert(m.DatasetImportLog.__table__).values(
                dataset_version_id=version_id, entity=name, inserted=stats["inserted"], updated=stats["updated"],
                unchanged=stats["unchanged"], skipped=stats["skipped"], rejected=0, status="ok",
                details={"stale_existing": stats["stale_existing"], "skipped_keys": stats["skipped_keys"],
                         "deleted": stats.get("deleted", 0)},
                started_at=started, finished_at=datetime.now(timezone.utc),
            ))
        # Legacy problems replaced by a v2 problem are retired (kept for history, never selected again).
        if bundle.retired_coding_problems:
            cp = m.CodingProblem.__table__
            res = await conn.execute(update(cp).where(and_(cp.c.id.in_(bundle.retired_coding_problems),
                                                           cp.c.status != "inactive")).values(status="inactive"))
            results["coding_problems_retired"] = res.rowcount
        # review queue (idempotent on entity+record_key+reason)
        rq = m.DatasetReviewItem.__table__
        have = {(r[0], r[1], r[2]) for r in (await conn.execute(select(rq.c.entity, rq.c.record_key, rq.c.reason))).all()}
        new_items = [
            {**item, "dataset_version_id": version_id, "review_status": "pending"}
            for item in bundle.review if (item["entity"], item["record_key"], item["reason"]) not in have
            and (only is None or item["entity"].startswith("coding"))
        ]
        for start in range(0, len(new_items), 500):
            await conn.execute(insert(rq), new_items[start:start + 500])
        results["dataset_review_queue"] = {"inserted": len(new_items), "unchanged": len(bundle.review) - len(new_items)}
        rejected = len(bundle.review)
        await conn.execute(insert(m.DatasetImportLog.__table__).values(
            dataset_version_id=version_id, entity="dataset_review_queue", inserted=len(new_items), updated=0,
            unchanged=len(bundle.review) - len(new_items), skipped=0, rejected=rejected, status="ok",
            details={"by_reason": bundle.report.get("review_by_reason")},
            started_at=datetime.now(timezone.utc), finished_at=datetime.now(timezone.utc),
        ))
        results["dataset_version_id"] = version_id
        if not commit:
            raise _RollbackPlan()


async def verify_import(engine: AsyncEngine, bundle: Bundle) -> Dict[str, Any]:
    """Post-import checks: counts, foreign keys, per-role coverage, duplicates."""
    from sqlalchemy import func

    checks: Dict[str, Any] = {"counts": {}, "problems": []}
    async with engine.connect() as conn:
        for name, table, _keys, _h in ENTITY_ORDER:
            n = (await conn.execute(select(func.count()).select_from(table))).scalar_one()
            checks["counts"][name] = n
            if n < len(bundle.tables.get(name, [])):
                checks["problems"].append(f"{name}: {n} rows < {len(bundle.tables[name])} in bundle")
        q = m.TechnicalQuestion.__table__
        dup = (await conn.execute(
            select(q.c.role_id, q.c.content_hash, func.count()).group_by(q.c.role_id, q.c.content_hash).having(func.count() > 1)
        )).all()
        checks["duplicate_question_groups"] = len(dup)
        orphans = (await conn.execute(
            select(func.count()).select_from(q).outerjoin(m.JobRole.__table__, q.c.role_id == m.JobRole.__table__.c.id)
            .where(m.JobRole.__table__.c.id.is_(None))
        )).scalar_one()
        checks["orphan_questions"] = orphans
        roles = [r[0] for r in (await conn.execute(select(m.JobRole.__table__.c.id))).all()]
        coverage = {}
        for rid in roles:
            coverage[rid] = {
                "questions": (await conn.execute(select(func.count()).select_from(q).where(q.c.role_id == rid))).scalar_one(),
                "coding_problems": (await conn.execute(select(func.count()).select_from(m.CodingProblemRole.__table__)
                                                        .where(m.CodingProblemRole.__table__.c.role_id == rid))).scalar_one(),
                "skills": (await conn.execute(select(func.count()).select_from(m.RoleSkill.__table__)
                                               .where(m.RoleSkill.__table__.c.role_id == rid))).scalar_one(),
            }
            if not all(coverage[rid].values()):
                checks["problems"].append(f"role {rid} has incomplete coverage: {coverage[rid]}")
        checks["role_coverage"] = coverage
        if dup:
            checks["problems"].append(f"{len(dup)} duplicate question groups")
        if orphans:
            checks["problems"].append(f"{orphans} questions reference unknown roles")
    checks["ok"] = not checks["problems"]
    return checks
