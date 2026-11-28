# Supabase migration plan

## Status: BLOCKED (external)

`scripts/supabase_check.py` was run on 2026-11-28 against the configured project (no secrets printed):

| Check | Result |
|---|---|
| `.env` | `DATABASE_URL`/`DIRECT_URL` (pooler), `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and `SUPABASE_SECRET_KEY` (`sb_secret_…`, the correct backend key type) are all set; the URL's project ref matches the database user |
| Supabase API host DNS | **FAIL (DNS)**: the project hostname does not resolve |
| REST `/rest/v1/` | **FAIL (NETWORK)**: same cause |
| Postgres via pooler | **FAIL (TENANT_NOT_FOUND)**: the pooler reports `tenant/user postgres.<project-ref> not found` |
| `import_datasets.py --verify` (configured target) | **FAIL**: same tenant-not-found error; nothing was written anywhere else |

**Meaning:** the key was replaced, but `SUPABASE_URL` and `DATABASE_URL` still point to a project that no longer exists
(or is paused). A new key cannot fix that. **What you need to do:** restore or unpause the project, or put the *new*
project's `SUPABASE_URL`, `DATABASE_URL` and `DIRECT_URL` into `backend/.env`, then run the steps below.

No existing Supabase tables or record counts could be inventoried, so the reconciliation below is based on the
repository side plus the schema the project is known to have had (`document_embeddings`, `interviews`, …).

## Inventory and reconciliation (repository side, measured)

| Source | Records | Decision |
|---|---|---|
| Canonical V3 questions | 3,146 (0 duplicate ids or texts) | **Authoritative** → `technical_questions` |
| V3 quarantine | 1,854 | → `dataset_review_queue` (never active) |
| Near-duplicate pairs (word overlap ≥ 0.8, same role) | 754 flags | Active, plus a review-queue entry each |
| Reference answers (sidecar) | 1,209 (995 AI-generated drafts, 214 unverified) | → `question_reference_answers`, none marked verified |
| V1, V2, V2-generated, knowledge base | 1,840 / 413 / 2,142 / 11,680 | Obsolete (V3 was derived from them); archived, not imported |
| Coding problems | 16 (82 test cases, all references pass) | → `coding_*` |
| Role catalogue and requirements | 10 roles, 173 skills, 258 role-skill links | → `job_roles`, `skills`, `role_skills` |
| Training topics and resources | 29 / 36 | → `training_*` |
| Evaluation cases | 10 | → `evaluation_cases` |

Expected Supabase-side legacy data: `document_embeddings`, holding Gemini 1536-d vectors plus content copied
from older banks. It is **not** a source of truth after migration, because it duplicates question text outside
`technical_questions`. Plan: keep it untouched (rollback), re-seed `embedding_ollama` from `technical_questions`
(`scripts/backfill_ollama_embeddings.py --seed-canonical --apply`, which writes `metadata.id = technical_questions.id`),
and mark legacy rows `status=inactive` in a later reviewed step. Do not drop it until the new retrieval is verified.

## Steps, once the project is reachable

```powershell
cd backend
python scripts\supabase_check.py                     # 1. connectivity, extensions, current table counts
pg_dump "<DIRECT_URL>" -Fc -f backup-before-005.dump  # 2. backup (or a dashboard backup)
python -m alembic upgrade head                        # 3. migration 005 (create-only, no ALTER/DROP)
python scripts\import_datasets.py                     # 4. dry run + report
python scripts\import_datasets.py --apply             # 5. import + automatic verification
python scripts\import_datasets.py --apply             # 6. idempotency check: everything "unchanged"
#    optional semantic search:
#    run alembic\pgvector_ollama_migration.sql, then
python scripts\backfill_ollama_embeddings.py --seed-canonical --apply
```

Then restart the backend. `/api/health` must show `"dataset": "database"`, and `run.bat`/`check.bat` print the dataset version.

## Verification checklist (after the migration)

- [ ] `import_datasets.py --verify`: `ok`, 0 duplicate question groups, 0 orphan questions, every role has questions, skills and coding problems.
- [ ] Re-import: all entities `unchanged`.
- [ ] `/api/health` → `checks.dataset = "database"`, the dataset version is shown.
- [ ] Spot-check 5 questions, 2 coding problems (hidden tests never present in `/coding/problem` responses) and 1 role's skills.
- [ ] Stop the database (or point `DATABASE_URL` at a wrong host with `DB_FALLBACK_TO_SQLITE=false`): the API answers `503 DATASET_UNAVAILABLE`, with no silent fallback.

## Rollback

Migration 005 only creates tables: `alembic downgrade 004_assessment_extensions` drops exactly those 15 tables (verified on SQLite).
Restoring the `pg_dump` from step 2 restores everything.

## What was verified without Supabase

- Migration 005: upgrade, downgrade and upgrade on SQLite (PASS); PostgreSQL DDL rendered offline, 15 tables, no ALTER/DROP (PASS, static only).
- Import, idempotency, verification and DB-loaded catalogue: on real SQLite files and on the local development database (PASS).
- **Real PostgreSQL execution: BLOCKED.** No server is available (Docker was uninstalled; no local PostgreSQL; installing an embedded server was not permitted).
