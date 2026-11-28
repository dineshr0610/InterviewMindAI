# Database: schema, connection, security and recovery

**Supabase PostgreSQL is the primary database and the runtime source of every dataset.** The backend reads the
canonical catalogue (roles, skills, questions, answers, coding problems, training resources) from the configured
database at startup and keeps it in memory; sessions, answers, coding submissions and reports are written there too.
The local SQLite file `backend/interviewmind_local.db` is a development database used only on request.

## Connection

`backend/.env` (never committed; template: `backend/.env.example`):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Runtime connection (Supabase *Session pooler* string, port 5432; `@` in the password is `%40`) |
| `DIRECT_URL` | Used by Alembic migrations |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY` | REST access for backend tools only. The secret key is server-side only and never goes into the frontend |
| `DB_FALLBACK_TO_SQLITE` | Default **false**. When true, an unreachable database at startup switches the process to `interviewmind_local.db` (labelled `local_sqlite` everywhere) |

- If the pooler reports `TENANT_NOT_FOUND` but the project exists, prefix any command with
  `python scripts\with_supabase_direct.py`. It targets the direct host `db.<project-ref>.supabase.co` (IPv6-only) with
  the same credentials, never edits `.env`, and disables the SQLite fallback. This happened once, after a project restore;
  the pooler error cleared on its own.
- `python scripts\supabase_check.py`: DNS, REST and Postgres login, extensions, table counts. It never prints secrets.
- Engine: `pool_pre_ping`, `pool_recycle=240`, TCP keepalives (idle connections survived 5-minute gaps), a 10 s connect timeout.

## Failure behaviour

| Situation | Behaviour |
|---|---|
| Database unreachable at startup | Data endpoints answer `503 DATASET_UNAVAILABLE`. The catalogue load is retried by **one** background task with backoff of 5, 10, 20 … 300 s (±10 % jitter) until it succeeds; no restart needed. A failed load never installs a partial catalogue |
| Database lost while running | Requests that need it answer `503 DATABASE_UNAVAILABLE` (also for raw connection-refused and DNS errors); the in-memory catalogue keeps Stage 1 working; it recovers automatically when the database returns |
| Writes | Committed **before** the response is sent (`Depends(get_db_session, scope="function")`), so a client never receives a success for data that failed to commit |
| `/api/health` | Separate checks: `database` (a real `SELECT 1` with latency), `dataset` (`database` / `local_sqlite` / `unavailable` plus version and retry state), `ai_provider`, `resume_ai` |

These behaviours were tested against the live project through a fault-injection proxy (`scripts/tcp_fault_proxy.py`):
a startup outage recovered about 6 s after connectivity returned, and a mid-run outage returned clear 503s and then
recovered, both without a restart.

## Schema (Alembic `backend/alembic/versions/001…007`)

| Table | Rows (2026-11-28) | Purpose |
|---|---:|---|
| `job_roles` | 10 | Roles; `profile` JSON holds Stage 2–4 metadata |
| `skills` | 173 | Canonical skill vocabulary with aliases and category (language, framework, database, tool, concept …) |
| `role_skills` | 258 | Role ↔ skill: `requirement` required/preferred, `alternative_group` + `group_min` ("any N of") |
| `technical_questions` | 3,146 | Questions: role, topic, intent, difficulty, provenance, verification status |
| `question_skills` | 3,998 | Question ↔ skill |
| `question_reference_answers` | 1,209 | Reference answer + rubric (995 AI drafts, 214 pending review, 0 human-verified) |
| `coding_problems` / `coding_problem_roles` / `coding_problem_skills` / `coding_test_cases` | 16 / 44 / 40 / 82 (28 example, 54 hidden) | Stage 3 |
| `training_topics` / `training_resources` / `training_topic_skills` | 29 / 36 / 93 | Stage 4 resources mapped to skills |
| `evaluation_cases` | 10 | Labelled answer-evaluation cases |
| `dataset_sources`, `dataset_versions`, `dataset_import_logs`, `dataset_review_queue` | 10 / 1 / 48 / 3,304 | Provenance, imports, review queue (1,854 V3 quarantine, 754 near-duplicates, 696 legacy-only; none published) |
| `interviews`, `interview_messages`, `code_submissions` | candidate data | Sessions, answers with evaluations, coding results, final reports |
| `document_embeddings` | 11,886 (legacy) | Old Gemini-era RAG store, kept untouched. Not a source of truth. Its Ollama vector column was never created, so pgvector retrieval falls back to the local semantic index |

Constraints: composite primary keys on every link table; unique (role, content hash) on questions;
CHECK constraints for difficulty, requirement, test visibility, verification status and source trust level.
Migrations 005–007 are additive (create, constraints, RLS); `alembic downgrade 005_canonical_dataset_catalog` reverses 006–007.

## Security (Row Level Security)

- RLS is enabled on **every** table in `public`, with no policies. Table and sequence privileges are revoked from `anon`
  and `authenticated` (migrations 006/007), and so is EXECUTE on the legacy `SECURITY DEFINER` RPC functions.
- Verified from outside: with the publishable key, every `/rest/v1/<table>` returns **401**.
- The backend connects as the database owner from the server side; the frontend never talks to Supabase.
- `tests/test_supabase_integration.py` fails if any table lacks RLS, or if the API roles regain privileges.
- **Open issue:** `interviews.resume_text` keeps the raw resume of each session indefinitely. Recommended: clear it once a
  session completes (`resume_match` keeps the structured analysis). This needs a deliberate migration and a purge decision.

## Importing data

See `docs/DATASETS.md`. Commands (run in `backend/`):

```powershell
python scripts\import_datasets.py                          # dry run: validate sources, write a report
python scripts\import_datasets.py --plan                   # run the upserts in a transaction, report changes, roll back
python scripts\import_datasets.py --apply                  # import into DATABASE_URL, then verify
python scripts\import_datasets.py --verify                 # integrity, duplicates, orphans, per-role coverage
python scripts\import_datasets.py --apply --target local   # local SQLite development database
python -m alembic upgrade head                             # schema (Supabase)
```

The import is one transaction and is idempotent (a re-run reports 0 changes). It never overwrites a higher-verified
record and never deletes links; changed link rows (for example a requirement or an alternative group) are updated.
Reports are written to `backend/data/import_reports/` (gitignored).

## Backup and recovery

| What | How |
|---|---|
| Supabase rows | `python scripts\supabase_backup.py [tables…]` writes JSONL plus a manifest to `backups/supabase/<timestamp>/` (gitignored). A full backup taken before migration 005 is kept there (interviews 147, messages 290, legacy embeddings 11,886), together with the pre-migration schema snapshot |
| Supabase schema/data (full) | Dashboard backups, or `pg_dump "<DIRECT_URL>" -Fc -f interviewmind.dump` before risky changes; restore with `pg_restore` |
| Local database | Copy `backend/interviewmind_local.db`; copies taken before each re-import are in `backups/<timestamp>/` |
| Catalogue | Re-import from `backend/data/sources/` (versioned in git); `dataset_versions.source_sha256` identifies the snapshot |
| Code | Git history; the tag `backup/pre-data-repair` marks the state before the data-repair work |

`backups/` contains candidate data. Keep it out of git (it is ignored) and, ideally, outside the project folder.

## Verification

```powershell
cd backend
$env:SUPABASE_INTEGRATION=1; python -m pytest tests/test_supabase_integration.py -v   # 8 tests against the real database
python scripts\import_datasets.py --plan                                              # expect 0 row changes
```

Unit tests never touch a remote database: a per-run SQLite engine replaces the global engine, and `asyncpg.connect`
is blocked unless a test is marked `supabase_integration`.

History: migration 005 was applied before a row-level backup existed (a first inspection had wrongly shown an empty
schema). The backup was taken immediately afterwards; the migration was additive and no rows changed.
