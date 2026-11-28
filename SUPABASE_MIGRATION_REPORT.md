# Supabase migration report

## Connection (verified 2026-11-28, no credentials shown)

| Check | Result |
|---|---|
| Project | `skvcglwldtwfbvqfrmji` (matches `SUPABASE_URL` and the database user in `DATABASE_URL`) |
| API host DNS | OK (it failed earlier in the day: the project was being restored) |
| REST `/rest/v1/` | first 521 (origin starting), later reachable; returns 401 for every table with the publishable key (intended, see security report) |
| Pooler `aws-1-ap-south-1.pooler.supabase.com:5432` (the host in `DATABASE_URL`/`DIRECT_URL`) | **FAIL: `TENANT_NOT_FOUND`**. All 28 `aws-0/aws-1` pooler hosts in 14 regions were probed (read-only); none knows the project |
| Direct host `db.skvcglwldtwfbvqfrmji.supabase.co:5432` (IPv6) | **OK**: user `postgres`, database `postgres`, PostgreSQL 17.6, SSL |
| Supabase schemas present | `auth`, `storage`, `vault`, `realtime`, `graphql`, `extensions` |
| Extensions | `vector 0.8.2`, `pgcrypto`, `uuid-ossp`, `pg_stat_statements`, `supabase_vault` |

**Update (final verification, same day):** the configured pooler in `DATABASE_URL`/`DIRECT_URL` now works too; the
`TENANT_NOT_FOUND` error cleared once the restored project finished registering with the pooler. `backend/.env` was
never changed. The migration and the first import ran through `scripts/with_supabase_direct.py` (direct host, same
credentials, SQLite fallback disabled); the final plan/verify/integration runs used the normal `.env` configuration.
See `SUPABASE_INTEGRATION_TEST_REPORT.md`.

## Pre-migration state and backup

- Snapshot `backups/supabase/pre_migration_snapshot_20261128T091605.json`: Alembic at `004_assessment_extensions`;
  tables `interviews` 147, `interview_messages` 290, `code_submissions` 0, `document_embeddings` 11,886,
  all with RLS enabled and no policies.
- **Process error, disclosed:** my first inspection minutes earlier returned an empty `public` schema (the project was still
  restoring). I chained the snapshot and the migration into one command, so migrations 005–006 ran before I had read the
  snapshot and *before* a row-level backup existed. Both migrations are additive (CREATE TABLE, ADD CHECK on new tables,
  ENABLE RLS, REVOKE from API roles); row counts of the existing tables were unchanged afterwards.
- Full row backup taken immediately after: `backups/supabase/20261128T034706Z/` (JSONL + manifest; interviews 147,
  interview_messages 290, code_submissions 0, document_embeddings 11,886; 104 MB; gitignored). Tool: `scripts/supabase_backup.py`.

## Migrations applied

| Revision | Effect | Data impact |
|---|---|---|
| `005_canonical_dataset_catalog` | 15 catalogue tables | create-only |
| `006_catalog_links_and_security` | `coding_problem_skills`, `training_topic_skills`, `dataset_sources`; verification-status CHECKs; RLS on 22 app tables; REVOKE ALL from `anon`/`authenticated` | additive |
| `007_lock_down_public_schema` | RLS on **every** `public` table; revoke table/sequence privileges from API roles (closes `document_embeddings`); revoke EXECUTE on legacy `SECURITY DEFINER` RPC functions | privileges only |

Validation: offline PostgreSQL DDL render (18 CREATE TABLE, 0 DROP), live `alembic upgrade head` (success), live
integration tests (`tests/test_supabase_integration.py`, 8/8 pass). Rollback: `alembic downgrade 005_canonical_dataset_catalog`
removes 006's tables and constraints and disables RLS; 007 does not re-grant privileges automatically (by design).
Full restore: re-import the JSONL backup.

## Dataset import

```
python scripts/with_supabase_direct.py python scripts/import_datasets.py           # dry run (sources only)
python scripts/with_supabase_direct.py python scripts/import_datasets.py --apply   # import + verify
python scripts/with_supabase_direct.py python scripts/import_datasets.py --plan    # DB-aware dry run, rolled back
```

- Apply: every entity inserted (counts in `DATABASE_STRUCTURE_REPORT.md`), verification OK, 0 duplicate question groups, 0 orphans.
- `--plan` after apply (new: runs the upserts inside a transaction and rolls back): **0 row changes**, so the import is idempotent.
- Resumability: the import is one transaction; an interrupted run leaves nothing partial, and re-running is safe.
- Higher-verified records are never overwritten by lower-verified ones (`VERIFICATION_RANK`); links are never deleted.
- Legacy reconciliation (`scripts/reconcile_legacy_embeddings.py --apply`): 696 records found only in Supabase were queued for review; re-run queued 0.
